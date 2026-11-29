"""From factor expressions to out-of-sample predictions.

The setup mirrors RD-Agent's Qlib factor scenario step by step, without the framework:

  universe   index members on each day (point-in-time)
  label      close[t+2] / close[t+1] - 1    (decide after the close of t, trade at the close of t+1)
  features   robust z-score (median / MAD fitted on the training period), clipped to +-3, NaN -> 0
  target     label z-scored within each day; rows without a label dropped (training and validation only)
  model      LightGBM with fixed hyper-parameters, early stopping on the validation period
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

from . import dsl
from .data import Panel

# Hyper-parameters of RD-Agent's (and Qlib's benchmark) LightGBM configuration. Never tuned here.
LGB_PARAMS = dict(objective="mse", colsample_bytree=0.8879, learning_rate=0.2, subsample=0.8789, lambda_l1=205.6999,
                  lambda_l2=580.9768, max_depth=8, num_leaves=210, verbosity=-1)


@dataclass(frozen=True)
class Splits:
    train: tuple[str, str] = ("2008-01-01", "2014-12-31")
    valid: tuple[str, str] = ("2015-01-01", "2016-12-31")
    test: tuple[str, str] = ("2017-01-01", "2020-08-01")


# v2: yearly validation blocks shown to the agent, a hidden gate year, a main test and a post-cutoff window.
SPLITS_V2 = {
    "train": ("2008-01-01", "2018-12-31"),
    "v2019": ("2019-01-01", "2019-12-31"),
    "v2020": ("2020-01-01", "2020-12-31"),
    "v2021": ("2021-01-01", "2021-12-31"),
    "gate": ("2022-01-01", "2022-12-31"),
    "test": ("2023-01-01", "2026-06-30"),
    "clean": ("2026-07-01", "2026-11-27"),
}
VALID_BLOCKS = ("v2019", "v2020", "v2021")
LOCKED_V2 = ("gate", "test", "clean")


@dataclass
class Fit:
    pred: np.ndarray                     # one prediction per sample row (all segments)
    best_iteration: int
    importance: dict[str, float] = field(default_factory=dict)


class Workspace:
    """The sample table (one row per index member per day) and a cache of factor columns on it."""

    def __init__(self, panel: Panel, splits: Splits | dict = Splits(), cache_dir: str | Path | None = None, threads: int = 2,
                 horizon: int = 1, locked: tuple[str, ...] = ("test",), label: str = "close"):
        """``splits`` is the v1 ``Splits`` or a dict name -> (start, end) that contains "train" and either "valid" or
        the v2 validation blocks; ``horizon`` is the label length in days (decide at t, trade at t+1 close, hold h)."""
        self.panel, self.threads, self.horizon = panel, threads, horizon
        seg = dict(splits) if isinstance(splits, dict) else {"train": splits.train, "valid": splits.valid, "test": splits.test}
        self.splits = splits
        self.locked, self.unlocked = set(locked), set()
        self._zr: dict[str, np.ndarray] = {}
        self.evaluator = dsl.Evaluator(panel.fields, panel.universe)
        dates = panel.dates
        first = min(a for a, _ in seg.values())
        last = max(b for _, b in seg.values())
        lo, hi = dates.searchsorted(pd.Timestamp(first)), dates.searchsorted(pd.Timestamp(last), "right")
        self._rows = slice(lo, hi)
        self.dates = dates[lo:hi]
        member = panel.universe.to_numpy()[lo:hi]
        self.day, self.stock = np.nonzero(member)                  # sample row -> (day index, stock index)
        close = panel.fields["close"]
        if label == "close":        # buy at the close of t+1, sell at the close of t+1+h
            self.label = self._take(close.shift(-(1 + horizon)) / close.shift(-1) - 1.0)
        elif label == "open":       # buy at the open of t+1, sell at the close of t+h (h trading days held)
            opn = panel.fields["open"]
            self.label = self._take(close.shift(-horizon) / opn.shift(-1) - 1.0)
        else:
            raise ValueError(f"unknown label {label!r}")
        self.label_kind = label
        d = self.dates[self.day]
        self.segment = {k: np.asarray((d >= pd.Timestamp(a)) & (d <= pd.Timestamp(b))) for k, (a, b) in seg.items()}
        if "valid" not in self.segment:
            self.segment["valid"] = np.logical_or.reduce([self.segment[b] for b in VALID_BLOCKS if b in self.segment])
        self._cols: dict[str, np.ndarray] = {}
        self._cache_dir = Path(cache_dir) if cache_dir else None
        if self._cache_dir:
            self._cache_dir.mkdir(parents=True, exist_ok=True)

    @property
    def test_unlocked(self) -> bool:
        return "test" in self.unlocked

    @test_unlocked.setter
    def test_unlocked(self, value: bool) -> None:
        (self.unlocked.add if value else self.unlocked.discard)("test")

    def _take(self, frame: pd.DataFrame) -> np.ndarray:
        return frame.to_numpy(dtype=np.float32)[self._rows][self.day, self.stock]

    def column(self, expr: str) -> np.ndarray:
        """Values of one factor on the sample table (cached in memory and, optionally, on disk)."""
        if expr.startswith("__raw:"):                                # injected column (used for null experiments)
            return self._cols[expr]
        key = dsl.to_string(dsl.parse(expr))
        if key not in self._cols:
            path = self._cache_dir / (hashlib.sha1(f"v{dsl.VERSION}:{key}".encode()).hexdigest()[:16] + ".npy") if self._cache_dir else None
            if path is not None and path.exists():
                arr = np.load(path, mmap_mode="r")                # disk cache: keep memory flat
                if len(arr) == len(self.day):
                    return arr
            col = self._take(self.evaluator(key))
            if path is not None:
                np.save(path, col)
                return np.load(path, mmap_mode="r")
            self._cols[key] = col
        return self._cols[key]

    def matrix(self, exprs: list[str]) -> np.ndarray:
        return np.column_stack([self.column(e) for e in exprs])

    def to_frame(self, values: np.ndarray, segment: str) -> pd.DataFrame:
        """Sample-row vector -> (date x stock) frame for one segment; non-members are NaN."""
        self._check(segment)
        m = self.segment[segment]
        days = np.unique(self.day[m])
        out = np.full((len(days), len(self.panel.stocks)), np.nan)
        out[self.day[m] - days[0], self.stock[m]] = values[m]
        return pd.DataFrame(out, index=self.dates[days], columns=self.panel.stocks)

    # ------------------------------------------------------------------ model
    def fit(self, exprs: list[str], names: list[str] | None = None, seed: int = 0, train_day_step: int = 1,
            predict: tuple[str, ...] | None = None) -> Fit:
        """Train on "train", early-stop on "valid". ``predict`` limits which segments get predictions (others NaN),
        and ``train_day_step`` > 1 keeps every k-th training day, both to bound memory on large universes."""
        tr, va = self.segment["train"].copy(), self.segment["valid"]
        if train_day_step > 1:
            tr &= (self.day % train_day_step == 0)
        out_rows = np.ones(len(self.day), bool) if predict is None else np.logical_or.reduce([self.segment[k] for k in predict])
        rows = np.flatnonzero(tr | va | out_rows)
        pos = np.full(len(self.day), -1)
        pos[rows] = np.arange(len(rows))
        x = np.empty((len(rows), len(exprs)), dtype=np.float32)
        trr = self.segment["train"]
        for j, e in enumerate(exprs):                                # column by column keeps memory flat
            col = self.column(e)
            med = np.nanmedian(col[trr])
            mad = (np.nanmedian(np.abs(col[trr] - med)) + 1e-12) * 1.4826
            x[:, j] = np.nan_to_num(np.clip((col[rows] - med) / mad, -3, 3), nan=0.0)

        y = _zscore_by_day(self.label, self.day)
        ok = np.isfinite(y)
        params = dict(LGB_PARAMS, num_threads=self.threads, seed=seed)
        d_train = lgb.Dataset(x[pos[tr & ok]], y[tr & ok])
        d_valid = lgb.Dataset(x[pos[va & ok]], y[va & ok], reference=d_train)
        booster = lgb.train(params, d_train, num_boost_round=1000, valid_sets=[d_valid],
                            callbacks=[lgb.early_stopping(50, verbose=False)])
        pred = np.full(len(self.day), np.nan)
        idx = np.flatnonzero(out_rows)
        pred[idx] = booster.predict(x[pos[idx]])
        gain = booster.feature_importance("gain")
        names = names or exprs
        return Fit(pred, booster.best_iteration, dict(zip(names, (gain / max(gain.sum(), 1e-12)).round(5))))

    # ------------------------------------------------------------------ information coefficients
    def _check(self, segment: str) -> None:
        if segment in self.locked and segment not in self.unlocked:
            raise PermissionError(f"the {segment} period is locked; only the final report may unlock it")

    def daily_ic(self, values: np.ndarray, segment: str, rank: bool = False) -> pd.Series:
        """Per-day cross-sectional correlation between a score and the raw label."""
        self._check(segment)
        m = self.segment[segment] & np.isfinite(values) & np.isfinite(self.label)
        day, a, b = self.day[m], values[m].astype(float), self.label[m].astype(float)
        if rank:
            g = pd.DataFrame({"a": a, "b": b}).groupby(day)
            a, b = g["a"].rank().to_numpy(), g["b"].rank().to_numpy()
        return _corr_by_day(a, b, day, self.dates)

    def ic(self, values: np.ndarray, segment: str) -> dict[str, float]:
        """IC, ICIR, Rank IC and Rank ICIR of a score on one segment (as in Qlib's signal analysis)."""
        p, r = self.daily_ic(values, segment), self.daily_ic(values, segment, rank=True)
        return {"IC": float(p.mean()), "ICIR": float(p.mean() / p.std()),
                "RankIC": float(r.mean()), "RankICIR": float(r.mean() / r.std())}

    def zrank(self, expr: str) -> np.ndarray:
        """Within-day standardised ranks of a factor on every 4th training day (for fast similarity checks)."""
        key = dsl.to_string(dsl.parse(expr))
        if key not in self._zr:
            if not hasattr(self, "_sub"):
                self._sub = self.segment["train"] & (self.day % 4 == 0)
            col = pd.Series(self.column(key)[self._sub].astype(float))
            g = col.groupby(self.day[self._sub])
            r = g.rank()
            z = (r - g.transform("count").add(1) / 2) / r.groupby(self.day[self._sub]).transform("std")
            self._zr[key] = np.nan_to_num(z.to_numpy(), nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
        return self._zr[key]

    def similarity(self, a: str, b: str) -> float:
        """Approximate average daily rank correlation between two factors (training period)."""
        za, zb = self.zrank(a), self.zrank(b)
        return float(np.dot(za, zb) / max(np.sqrt(np.dot(za, za) * np.dot(zb, zb)), 1e-12))


def _corr_by_day(a: np.ndarray, b: np.ndarray, day: np.ndarray, dates: pd.DatetimeIndex) -> pd.Series:
    n = np.bincount(day, minlength=len(dates)).astype(float)
    mean = lambda w: np.bincount(day, weights=w, minlength=len(dates)) / np.where(n > 0, n, np.nan)
    ma, mb = mean(a), mean(b)
    cov, va, vb = mean(a * b) - ma * mb, mean(a * a) - ma ** 2, mean(b * b) - mb ** 2
    with np.errstate(invalid="ignore", divide="ignore"):
        c = cov / np.sqrt(va * vb)
    c[~np.isfinite(c) | (n < 10)] = np.nan
    return pd.Series(c, index=dates).dropna()


def _zscore_by_day(y: np.ndarray, day: np.ndarray) -> np.ndarray:
    s = pd.Series(y, dtype=float)
    g = s.groupby(day)
    return ((s - g.transform("mean")) / g.transform("std")).to_numpy()
