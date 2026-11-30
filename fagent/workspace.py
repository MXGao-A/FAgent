"""The sample table: one row per index member per day, the prediction target, time segments and the test lock.

Factors are evaluated once into (date x stock) frames by ``fagent.dsl`` and flattened onto these rows; columns are
cached in memory and on disk, so a factor is computed only once per universe.

    label "close", horizon h:  close[t+1+h] / close[t+1] - 1   (decide after the close of t)
    label "open",  horizon h:  close[t+h] / open[t+1] - 1
"""
from __future__ import annotations

import hashlib
from collections import OrderedDict
from pathlib import Path

import numpy as np
import pandas as pd

from . import config, dsl
from .data import Panel, load_qlib


class Workspace:
    """The sample table (one row per index member per day) and a cache of factor columns on it."""

    def __init__(self, panel: Panel, splits: dict | None = None, cache_dir: str | Path | None = None, threads: int = 2,
                 horizon: int = 1, locked: tuple[str, ...] = config.LOCKED, label: str = "close"):
        """``splits``: name -> (start, end), default ``config.SPLITS``. ``label`` and ``horizon`` define the target
        (see ``config.Horizon``). Segments listed in ``locked`` can only be read after ``unlock()``."""
        self.panel, self.threads, self.horizon = panel, threads, horizon
        seg = dict(splits or config.SPLITS)
        self.splits = seg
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
        self._cols: dict[str, np.ndarray] = {}
        self._cache_dir = Path(cache_dir) if cache_dir else None
        # persist=False: new columns are kept in a small in-memory LRU instead of the disk cache (a search screens
        # thousands of candidates; only accepted factors are written to disk, with column(expr, persist=True))
        self.persist = True
        self._lru: "OrderedDict[str, np.ndarray]" = OrderedDict()
        self.lru_size = 48
        if self._cache_dir:
            self._cache_dir.mkdir(parents=True, exist_ok=True)

    def unlock(self, *segments: str) -> None:
        """Allow reading locked segments. Only the final evaluation calls this."""
        self.unlocked.update(segments)

    def _take(self, frame: pd.DataFrame) -> np.ndarray:
        return frame.to_numpy(dtype=np.float32)[self._rows][self.day, self.stock]

    def column(self, expr: str, persist: bool | None = None) -> np.ndarray:
        """Values of one factor on the sample table (cached in memory and, optionally, on disk)."""
        if expr.startswith("__raw:"):                                # injected column (used for null experiments)
            return self._cols[expr]
        key = dsl.to_string(dsl.parse(expr))
        persist = self.persist if persist is None else persist
        if key not in self._cols:
            path = self._cache_dir / (hashlib.sha1(f"v{dsl.VERSION}:{key}".encode()).hexdigest()[:16] + ".npy") if self._cache_dir else None
            if path is not None and path.exists():
                arr = np.load(path, mmap_mode="r")                # disk cache: keep memory flat
                if len(arr) == len(self.day):
                    return arr
            if path is not None and not persist:                  # search mode: small in-memory LRU only
                if key in self._lru:
                    self._lru.move_to_end(key)
                    return self._lru[key]
                col = self._take(self.evaluator(key))
                self._lru[key] = col
                while len(self._lru) > self.lru_size:
                    self._lru.popitem(last=False)
                return col
            col = self._lru.pop(key, None)
            if col is None:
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
        return corr_by_day(a, b, day, self.dates)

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


def corr_by_day(a: np.ndarray, b: np.ndarray, day: np.ndarray, dates: pd.DatetimeIndex) -> pd.Series:
    n = np.bincount(day, minlength=len(dates)).astype(float)
    mean = lambda w: np.bincount(day, weights=w, minlength=len(dates)) / np.where(n > 0, n, np.nan)
    ma, mb = mean(a), mean(b)
    cov, va, vb = mean(a * b) - ma * mb, mean(a * a) - ma ** 2, mean(b * b) - mb ** 2
    with np.errstate(invalid="ignore", divide="ignore"):
        c = cov / np.sqrt(va * vb)
    c[~np.isfinite(c) | (n < 10)] = np.nan
    return pd.Series(c, index=dates).dropna()


def make_workspace(pool: str, horizon: config.Horizon, data_dir: str | Path = config.DATA_DIR, end: str | None = None,
                   threads: int = 2, cache: str | Path | None = None) -> Workspace:
    """Workspace for a universe and a target. ``end`` cuts the data (and the periods) at that date: every operator
    is causal, so factor values up to ``end`` are unchanged, and screening, which only uses data up to 2021, gives
    the same decisions faster."""
    start = config.POOL_START[pool]
    panel = load_qlib(Path(data_dir).expanduser(), pool, start=start, end=end)
    last = str(panel.dates[-1].date())
    stop = min(end, last) if end else last
    splits = {k: (a, min(b, stop)) for k, (a, b) in config.SPLITS.items() if a <= stop}
    return Workspace(panel, splits, cache_dir=cache or config.cache_dir(pool, start, end), threads=threads,
                     horizon=horizon.days, label=horizon.label)
