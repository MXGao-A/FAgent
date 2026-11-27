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


@dataclass
class Fit:
    pred: np.ndarray                     # one prediction per sample row (all segments)
    best_iteration: int
    importance: dict[str, float] = field(default_factory=dict)


class Workspace:
    """The sample table (one row per index member per day) and a cache of factor columns on it."""

    def __init__(self, panel: Panel, splits: Splits = Splits(), cache_dir: str | Path | None = None, threads: int = 2):
        self.panel, self.splits, self.threads = panel, splits, threads
        self.test_unlocked = False                                  # set True only by the final report
        self._zr: dict[str, np.ndarray] = {}
        self.evaluator = dsl.Evaluator(panel.fields, panel.universe)
        dates = panel.dates
        lo, hi = dates.searchsorted(pd.Timestamp(splits.train[0])), dates.searchsorted(pd.Timestamp(splits.test[1]), "right")
        self._rows = slice(lo, hi)
        self.dates = dates[lo:hi]
        member = panel.universe.to_numpy()[lo:hi]
        self.day, self.stock = np.nonzero(member)                  # sample row -> (day index, stock index)
        close = panel.fields["close"]
        self.label = self._take(close.shift(-2) / close.shift(-1) - 1.0)
        d = self.dates[self.day]
        self.segment = {k: np.asarray((d >= pd.Timestamp(a)) & (d <= pd.Timestamp(b)))
                        for k, (a, b) in (("train", splits.train), ("valid", splits.valid), ("test", splits.test))}
        self._cols: dict[str, np.ndarray] = {}
        self._cache_dir = Path(cache_dir) if cache_dir else None
        if self._cache_dir:
            self._cache_dir.mkdir(parents=True, exist_ok=True)

    def _take(self, frame: pd.DataFrame) -> np.ndarray:
        return frame.to_numpy(dtype=np.float32)[self._rows][self.day, self.stock]

    def column(self, expr: str) -> np.ndarray:
        """Values of one factor on the sample table (cached in memory and, optionally, on disk)."""
        key = dsl.to_string(dsl.parse(expr))
        if key not in self._cols:
            path = self._cache_dir / (hashlib.sha1(f"v{dsl.VERSION}:{key}".encode()).hexdigest()[:16] + ".npy") if self._cache_dir else None
            if path is not None and path.exists():
                col = np.load(path)
            else:
                col = self._take(self.evaluator(key))
                if path is not None:
                    np.save(path, col)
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
    def fit(self, exprs: list[str], names: list[str] | None = None, seed: int = 0) -> Fit:
        tr, va = self.segment["train"], self.segment["valid"]
        x = np.empty((len(self.day), len(exprs)), dtype=np.float32)
        for j, e in enumerate(exprs):                                # column by column keeps memory flat
            col = self.column(e)
            med = np.nanmedian(col[tr])
            mad = (np.nanmedian(np.abs(col[tr] - med)) + 1e-12) * 1.4826
            x[:, j] = np.nan_to_num(np.clip((col - med) / mad, -3, 3), nan=0.0)

        y = _zscore_by_day(self.label, self.day)
        ok = np.isfinite(y)
        params = dict(LGB_PARAMS, num_threads=self.threads, seed=seed)
        d_train = lgb.Dataset(x[tr & ok], y[tr & ok])
        d_valid = lgb.Dataset(x[va & ok], y[va & ok], reference=d_train)
        booster = lgb.train(params, d_train, num_boost_round=1000, valid_sets=[d_valid],
                            callbacks=[lgb.early_stopping(50, verbose=False)])
        gain = booster.feature_importance("gain")
        names = names or exprs
        return Fit(booster.predict(x), booster.best_iteration, dict(zip(names, (gain / max(gain.sum(), 1e-12)).round(5))))

    # ------------------------------------------------------------------ information coefficients
    def _check(self, segment: str) -> None:
        if segment == "test" and not self.test_unlocked:
            raise PermissionError("the test period is locked; only the final report may unlock it")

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
