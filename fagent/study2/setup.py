"""Periods, fixed rules and workspaces of study 2.

    mining      2016-01-01 .. 2019-12-31   factor search, model behind the unexplained return
    validation  2020-01-01 .. 2021-12-31   early stopping of the final model, confirmation against Alpha158
    test        2022-01-01 .. 2025-12-26   evaluated once, at the end
    clean       2026 onwards                not used

Between blocks the last ``days + 1`` trading days of the earlier block are dropped from fitting (their labels reach
into the next block).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from ..data import load_qlib
from ..workspace import Workspace

MINE = ("2016-01-01", "2019-12-31")
VALID = ("2020-01-01", "2021-12-31")
TEST = ("2022-01-01", "2025-12-26")
MINE_YEARS = ("y2016", "y2017", "y2018", "y2019")

MIN_RESIDUAL_IC = 0.005     # mean correlation with the unexplained return, same sign in all four mining years
MAX_CORR = 0.7              # with every factor accepted in this study
STOP_AFTER = 5              # rounds without an acceptance, or without a new best mining-period model IC
MAX_ROUNDS = 50
HYPOTHESES, FACTORS_PER_HYPOTHESIS = 10, 3
SEED = 42


def mining_splits() -> dict[str, tuple[str, str]]:
    s = {"train": MINE}
    s.update({y: (f"{y[1:]}-01-01", f"{y[1:]}-12-31") for y in MINE_YEARS})
    return s


def mining_workspace(pool: str, horizon: config.Horizon, data_dir=config.DATA_DIR, threads: int = 4) -> Workspace:
    """Workspace whose data end on 2019-12-31: the search cannot read anything later."""
    start = config.POOL_START[pool]
    panel = load_qlib(Path(data_dir).expanduser(), pool, start=start, end=MINE[1])
    return Workspace(panel, mining_splits(), cache_dir=config.cache_dir(pool, start, MINE[1]), threads=threads,
                     horizon=horizon.days, label=horizon.label, locked=())


def final_workspace(pool: str, horizon: config.Horizon, data_dir=config.DATA_DIR, threads: int = 4) -> Workspace:
    """Workspace for the final model: mining block for training, validation, and the locked test period."""
    start = config.POOL_START[pool]
    panel = load_qlib(Path(data_dir).expanduser(), pool, start=start, end=TEST[1])
    splits = {"train": MINE, "valid": VALID, "test": TEST}
    return Workspace(panel, splits, cache_dir=config.cache_dir(pool, start), threads=threads,
                     horizon=horizon.days, label=horizon.label, locked=("test",))


def embargoed(ws: Workspace, mask: np.ndarray, days: int) -> np.ndarray:
    """``mask`` without its last ``days`` trading days."""
    d = np.unique(ws.day[mask])
    if len(d) <= days:
        return np.zeros_like(mask)
    return mask & (ws.day <= d[-days - 1])


def before(ws: Workspace, start: str, days: int) -> np.ndarray:
    """Rows within ``days`` trading days before ``start`` (their labels reach past ``start``)."""
    i = ws.dates.searchsorted(pd.Timestamp(start))
    return (ws.day >= i - days) & (ws.day < i)
