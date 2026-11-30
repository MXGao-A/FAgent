"""Periods, thresholds and workspaces of study 3 (fixed before the search starts)."""
from __future__ import annotations

from pathlib import Path

from .. import config
from ..data import load_qlib
from ..workspace import Workspace

MINE = ("2016-01-01", "2021-12-31")
TEST = ("2022-01-01", "2025-12-26")
YEARS = tuple(f"y{y}" for y in range(2016, 2022))

MIN_IC = 0.015              # single-factor Rank IC: one sign in all six years, mean magnitude at least this
MAX_CLUSTER_CORR = 0.7      # |corr| with every cluster representative below this
CLUSTER_LINK = 0.5          # clusters: average-linkage on 1 - |corr|, cut where average |corr| falls below 0.5
FAMILY_CORR, FAMILY_CAP = 0.5, 4
STOP_AFTER, MAX_ROUNDS = 5, 50
HYPOTHESES, FACTORS_PER_HYPOTHESIS = 10, 3
TUNE_MIN_GAIN = 0.10


def splits() -> dict[str, tuple[str, str]]:
    s = {"train": MINE}
    s.update({y: (f"{y[1:]}-01-01", f"{y[1:]}-12-31") for y in YEARS})
    return s


def mining_workspace(pool: str, horizon: config.Horizon, data_dir=config.DATA_DIR, threads: int = 4) -> Workspace:
    """Workspace whose data end on 2021-12-31: the search cannot read the test period."""
    start = config.POOL_START[pool]
    panel = load_qlib(Path(data_dir).expanduser(), pool, start=start, end=MINE[1])
    return Workspace(panel, splits(), cache_dir=config.cache_dir(pool, start, MINE[1]), threads=threads,
                     horizon=horizon.days, label=horizon.label, locked=())


def final_workspace(pool: str, horizon: config.Horizon, data_dir=config.DATA_DIR, threads: int = 4) -> Workspace:
    start = config.POOL_START[pool]
    panel = load_qlib(Path(data_dir).expanduser(), pool, start=start, end=TEST[1])
    s = splits() | {"test": TEST}
    return Workspace(panel, s, cache_dir=config.cache_dir(pool, start), threads=threads,
                     horizon=horizon.days, label=horizon.label, locked=("test",))
