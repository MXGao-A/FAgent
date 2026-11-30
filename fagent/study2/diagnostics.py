"""Where the model is wrong: clues for the researcher, computed on the mining years only.

Two tables. (1) The model's own out-of-sample Rank IC within groups of stocks and days: low / high terciles of
liquidity, volatility and recent return, and days after a rising or falling market. (2) For simple, generic
descriptors, the correlation with the unexplained return, per year and within those groups. The researcher sees
these numbers, not the formulas behind them.
"""
from __future__ import annotations

import numpy as np

from ..workspace import corr_by_day

GROUPS = {   # name -> (expression, what low / high mean)
    "liquidity": ("ts_mean(dollar_volume, 20)", "20-day average traded value"),
    "volatility": ("ts_std(returns, 20)", "20-day volatility"),
    "recent return": ("ts_sum(returns, 20)", "20-day return"),
}
MARKET = ("ts_sum(mkt_ret, 20)", "20-day return of the pool")

DESCRIPTORS = {
    "1-day return": "returns",
    "5-day return": "ts_sum(returns, 5)",
    "20-day return": "ts_sum(returns, 20)",
    "return from 120 to 20 days ago": "delay(close, 20) / delay(close, 120) - 1",
    "overnight gap, 20-day mean": "ts_mean(open / delay(close, 1) - 1, 20)",
    "intraday return, 20-day mean": "ts_mean(close / open - 1, 20)",
    "daily range, 20-day mean": "ts_mean(high / low - 1, 20)",
    "volatility, 20 days": "ts_std(returns, 20)",
    "volatility relative to the pool, 20 days": "ts_std(returns - mkt_ret, 20)",
    "correlation with the pool, 60 days": "ts_corr(returns, mkt_ret, 60)",
    "volume / 60-day average volume": "volume / ts_mean(volume, 60)",
    "traded value, 20-day mean (size proxy)": "log(ts_mean(dollar_volume, 20))",
    "close location in the day's range, 10-day mean": "ts_mean((close - low) / (high - low + 0.001 * close), 10)",
    "distance to the 250-day high": "close / ts_max(close, 250) - 1",
    "limit-up closes, 60 days": "ts_sum(limit_up, 60)",
}


def _masks(un) -> dict[str, np.ndarray]:
    """Row masks of every group: low and high terciles (within day) of each split variable; market up / down days."""
    ws = un.ws
    out = {}
    for g, (expr, _) in GROUPS.items():
        z = un.z(ws.column(expr))
        out[f"low {g}"], out[f"high {g}"] = z <= -1 / 6, z >= 1 / 6
    m = np.asarray(ws.column(MARKET[0]), dtype=float)[un.rows]
    out["after a rising market"], out["after a falling market"] = m > 0, m <= 0
    return out


def _corr(un, a: np.ndarray, b: np.ndarray, mask: np.ndarray) -> float:
    d = corr_by_day(a[mask], b[mask], un.day[mask], un.ws.dates)
    return float(d.mean())


def tables(un) -> dict:
    masks = _masks(un)
    model = {"all": un.model_ic} | {k: round(_corr(un, un.p, un.y, m), 4) for k, m in masks.items()}
    rows = []
    for label, expr in DESCRIPTORS.items():
        z = un.z(un.ws.column(expr))
        rows.append({"descriptor": label, "by year": un.residual_ic(z),
                     **{k: round(_corr(un, z, un.u, m), 4) for k, m in masks.items()}})
    return {"model": model, "descriptors": rows}


def render(t: dict) -> str:
    m = t["model"]
    years = list(m["all"].keys())
    lines = ["(1) Out-of-sample Rank IC of the current model (higher = the model is better there)",
             f"    all stocks, by year {', '.join(f'Y{i + 1} {v:+.3f}' for i, v in enumerate(m['all'].values()))}"]
    keys = [k for k in m if k != "all"]
    for i in range(0, len(keys), 2):
        a, b = keys[i], keys[i + 1]
        lines.append(f"    {a:28s} {m[a]:+.3f}    {b:28s} {m[b]:+.3f}")
    lines += ["", "(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).",
              "    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.",
              f"    {'descriptor':48s} {'Y1..Y' + str(len(years)):>30s} | " + " | ".join(k.replace('after a ', '') for k in keys)]
    for r in t["descriptors"]:
        yrs = " ".join(f"{v:+.3f}" for v in r["by year"].values())
        lines.append(f"    {r['descriptor']:48s} {yrs:>30s} | " + " | ".join(f"{r[k]:+.3f}" for k in keys))
    lines.append("    These are clues about where the model falls short, not factors to copy: the descriptors themselves are "
                 "already in, or close to, the model's features.")
    return "\n".join(lines)
