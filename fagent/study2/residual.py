"""The unexplained return: what LightGBM on the current library does not predict, out of sample, in 2016-2019.

For each mining year Y, LightGBM (the study's parameters, a fixed number of rounds) is trained on the other three
mining years, without the ``days + 1`` trading days just before Y, and predicts Y. On each day the ranked return is
regressed on the ranked prediction; the residual is the unexplained return u. A candidate's *residual IC* in a year
is the mean over days of corr(rank of candidate, u).

The number of rounds is fixed once per search, before any candidate is seen: Alpha158 trained on 2016-2018 (minus
the embargo) and early-stopped on 2019.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..model import cs_rank_norm, lgb_fit_predict
from ..workspace import corr_by_day
from .setup import MINE_YEARS, SEED, before, embargoed


def choose_rounds(ws, lib: dict[str, str], days: int, years: tuple[str, ...] = MINE_YEARS) -> int:
    """Early-stopping point of LightGBM trained on every mining year but the last and validated on the last (set
    once per search; study 2: 2016-2018 / 2019)."""
    train = np.zeros(len(ws.day), bool)
    for y in years[:-1]:
        train |= ws.segment[y]
    _, it = lgb_fit_predict(ws, lib, embargoed(ws, train, days), ws.segment[years[-1]], [], params=dict(seed=SEED))
    return max(int(it), 10)


def demean_by_day(x: np.ndarray, day: np.ndarray) -> np.ndarray:
    return x - pd.Series(x).groupby(day).transform("mean").to_numpy()


class Unexplained:
    """Cross-fitted predictions of a library and the unexplained return on the mining rows."""

    def __init__(self, ws, lib: dict[str, str], rounds: int, days: int, years: tuple[str, ...] = MINE_YEARS):
        self.ws, self.years = ws, years
        pred = np.full(len(ws.day), np.nan)
        for y in years:
            hold = ws.segment[y]
            train = ws.segment["train"] & ~hold & ~before(ws, ws.splits[y][0], days)
            p, _ = lgb_fit_predict(ws, lib, train, None, [hold], params=dict(num_boost_round=rounds, seed=SEED))
            pred[hold] = p[hold]
        ok = ws.segment["train"] & np.isfinite(pred) & np.isfinite(ws.label)
        self.rows = np.flatnonzero(ok)
        self.day = ws.day[self.rows]
        self.year = ws.dates[self.day].year.to_numpy()
        y = demean_by_day(cs_rank_norm(ws.label[self.rows].astype(float), self.day).astype(float), self.day)
        p = demean_by_day(cs_rank_norm(pred[self.rows], self.day).astype(float), self.day)
        b = self._sum(y * p) / np.maximum(self._sum(p * p), 1e-12)
        self.y, self.p = y, p
        self.u = y - b[self.day] * p
        self.model_ic = self.by_year(corr_by_day(p, y, self.day, ws.dates))

    def _sum(self, x: np.ndarray) -> np.ndarray:
        return np.bincount(self.day, weights=x, minlength=len(self.ws.dates))

    def by_year(self, daily: pd.Series) -> dict[str, float]:
        return {f"y{y}": round(float(v), 4) for y, v in daily.groupby(daily.index.year).mean().items()}

    def z(self, col: np.ndarray) -> np.ndarray:
        """Within-day rank of a factor on the mining rows, centred; missing values at the centre."""
        x = pd.Series(np.asarray(col, dtype=float)[self.rows])
        r = x.groupby(self.day).rank(pct=True).to_numpy() - 0.5
        r = np.nan_to_num(r, nan=0.0)
        return demean_by_day(r, self.day)

    def residual_ic(self, z: np.ndarray) -> dict[str, float]:
        return self.by_year(corr_by_day(z, self.u, self.day, self.ws.dates))

    def remove(self, z: np.ndarray) -> None:
        """Take a factor's part out of the unexplained return (used inside a round after each acceptance)."""
        b = self._sum(z * self.u) / np.maximum(self._sum(z * z), 1e-12)
        self.u = self.u - b[self.day] * z


def verdict(ic: dict[str, float], min_ic: float, n_years: int = len(MINE_YEARS)) -> tuple[bool, float]:
    """Same sign in every mining year and mean magnitude >= ``min_ic``. Returns (passes, signed mean)."""
    v = np.array(list(ic.values()))
    if len(v) < n_years or not np.all(np.isfinite(v)):
        return False, float("nan")
    mean = float(v.mean())
    return bool((np.all(v > 0) or np.all(v < 0)) and abs(mean) >= min_ic), mean
