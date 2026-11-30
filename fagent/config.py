"""Every fixed setting of the study in one place: time periods, prediction targets, screening rules, search sizes.

Nothing in the package changes these at run time; functions that need a different value take it as an argument.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

DATA_DIR = Path("~/.qlib/qlib_data/cn_data_recent").expanduser()

# Time periods (inclusive). Factor screening sees only the three yearly blocks; the final model is trained on
# "train" and early-stopped on "valid". "test", "ext" and "clean" are locked: Workspace refuses to return them
# unless the caller unlocks them explicitly, which only the final evaluation does.
SPLITS = {
    "train": ("2016-01-01", "2020-12-31"),
    "valid": ("2021-01-01", "2021-12-31"),
    "y2019": ("2019-01-01", "2019-12-31"),
    "y2020": ("2020-01-01", "2020-12-31"),
    "y2021": ("2021-01-01", "2021-12-31"),
    "test": ("2022-01-01", "2025-12-26"),
    "ext": ("2025-12-29", "2026-06-30"),
    "clean": ("2026-07-01", "2026-11-27"),
}
SCREEN_YEARS = ("y2019", "y2020", "y2021")
LOCKED = ("test", "ext", "clean")

# First date loaded for each universe (CSI 1000 history before 2014 is thin).
POOL_START = {"csi300": "2005-01-01", "csi1000": "2014-01-01"}
POOL_NAME = {"csi300": "CSI 300", "csi1000": "CSI 1000"}


@dataclass(frozen=True)
class Horizon:
    """What is predicted and how the portfolio trades it."""
    name: str
    label: str            # "close": close(t+1) -> close(t+1+days); "open": open(t+1) -> close(t+days)
    days: int
    every: int            # rebalance every k trading days
    n_drop: int           # at most this many holdings replaced per rebalance

    def describe(self) -> str:
        if self.label == "close":
            return f"return from the close of day t+1 to the close of day t+{1 + self.days}"
        return f"return from the OPEN of day t+1 to the close of day t+{self.days} ({self.days} trading days held)"


HORIZONS = {
    "1d": Horizon("1d", "close", 1, every=1, n_drop=5),
    "5d": Horizon("5d", "open", 5, every=5, n_drop=10),
}


@dataclass(frozen=True)
class ScreenRules:
    """When a candidate factor may join the library (see fagent.screening)."""
    max_lookback: int = 252
    max_size: int = 40                  # formula nodes
    max_depth: int = 8
    max_struct_sim: float = 0.9         # structural similarity to any library factor
    min_ic: float = 0.015               # mean |Rank IC| over the three screening years, same sign each year
    long_quantile: float = 0.8          # long-side check: top 20% by the factor must beat the day's mean
    max_corr: float = 0.7               # rank correlation with any library factor
    family_corr: float = 0.5            # |corr| at or above this puts a factor in the other factor's family
    family_cap: int = 4                 # at most this many factors per family
    min_residual_ic: float = 0.005      # marginal rule: residual IC vs Alpha158's principal components + library
    ban_min_count: int = 8              # a sub-formula used this often in the ledger ...
    ban_top: int = 15                   # ... and among the 15 most used is banned


@dataclass(frozen=True)
class SearchSize:
    """How many candidates one round produces."""
    expansions: int = 10                # LLM: research directions per round
    factors_per_expansion: int = 3
    slots: dict = field(default_factory=lambda: {"explore": 4, "mutate": 3, "crossover": 3})

    @property
    def candidates(self) -> int:
        return self.expansions * self.factors_per_expansion


RULES = ScreenRules()
SIZE = SearchSize()


def cache_dir(pool: str, start: str, end: str | None = None) -> Path:
    """Disk cache for factor columns; the sample rows depend on the universe, the first date and the cut-off."""
    return Path(".cache") / (f"factors_{pool}_{start[:4]}" + (f"_to{end[:4]}" if end else ""))
