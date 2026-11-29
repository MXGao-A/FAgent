"""Paired test of daily excess returns between two libraries (top-50 portfolio, test period, mean of 5 LightGBM seeds).

Uses the daily excess-return series saved by `python -m fagent.quantiles` (results/lightgbm/quantiles/*_daily.csv).
The t-statistic uses a Newey-West (Bartlett, 10 lags) standard error because daily returns are autocorrelated.

    python scripts/paired_test.py
"""
import hashlib

import numpy as np
import pandas as pd

Q = "results/lightgbm/quantiles"


def daily(key: str) -> pd.Series:
    return pd.read_csv(f"{Q}/{hashlib.md5(key.encode()).hexdigest()[:16]}_daily.csv", index_col=0, parse_dates=True)["top50"]


def seed_mean(name: str, setting: str = "") -> pd.Series:
    keys = [f"ours|{name}|open{setting}"] + [f"ours|{name}|open{setting}|seed{i}" for i in range(4)]
    return pd.concat([daily(k) for k in keys], axis=1).mean(axis=1)


def newey_west_t(x: pd.Series, lags: int = 10) -> tuple[float, float, int]:
    x = x.dropna().to_numpy()
    n, e = len(x), x - x.mean()
    var = e @ e / n
    for lag in range(1, lags + 1):
        var += 2 * (1 - lag / (lags + 1)) * (e[lag:] @ e[:-lag]) / n
    return x.mean() * 238, x.mean() / np.sqrt(var / n), n


PAIRS = [
    ("CSI 300, 1-day", "", "Alpha158 + v4 LLM", "Alpha158"),
    ("CSI 300, 1-day", "", "Alpha158 + v4 LLM", "Alpha158 + v4 Random"),
    ("CSI 300, 1-day", "", "Alpha158 + v4 LLM", "Alpha158 + v4 GP"),
    ("CSI 1000, 1-day", "|csi1000|close1|every1|drop5", "Alpha158 + v5 LLM close1", "Alpha158"),
    ("CSI 1000, 1-day", "|csi1000|close1|every1|drop5", "Alpha158 + v5 LLM close1", "Alpha158 + v5 GP close1 (1000 cand.)"),
]

if __name__ == "__main__":
    print(f"{'setting':16s} {'difference':58s} {'excess/yr':>10s} {'NW t':>6s} {'days':>5s}")
    for setting, s, a, b in PAIRS:
        diff, t, n = newey_west_t(seed_mean(a, s) - seed_mean(b, s))
        print(f"{setting:16s} {a + '  minus  ' + b:58s} {diff:+10.1%} {t:6.2f} {n:5d}")
