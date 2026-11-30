"""Are the differences between libraries larger than noise?

For each pair of libraries (same universe, horizon and model) the test compares their daily series over the test
period, each averaged over the 5 LightGBM seeds:

  excess   daily excess return of the top-50 portfolio after costs (from results/portfolios/*_daily.csv)
  rank IC  daily Rank IC of the prediction (from the saved predictions in results/preds/)

The mean daily difference is tested with a Newey-West (Bartlett, 10 lags) standard error, because daily returns
and ICs are autocorrelated. Holm's correction adjusts the p-values for running all the comparisons together.

    python -m fagent significance             ->  results/significance.md
    python -m fagent significance --marginal  ->  results/significance_marginal.md
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from ..evaluate import RESULTS, SEEDS, load_pred, pred_path, result_key
from ..workspace import make_workspace
from .portfolio import daily_csv_path

PAIRS = {   # (library, baseline) per universe
    "csi300": [("Alpha158 + LLM", "Alpha158"), ("Alpha158 + LLM", "Alpha158 + Random"), ("Alpha158 + LLM", "Alpha158 + GP"),
               ("Alpha158 + Random", "Alpha158"), ("Alpha158 + GP", "Alpha158")],
    "csi1000": [("Alpha158 + LLM", "Alpha158"), ("Alpha158 + LLM", "Alpha158 + GP"), ("Alpha158 + GP", "Alpha158")],
}
MARGINAL_PAIRS = {   # libraries rebuilt with the marginal-value rule (fagent.marginal)
    "csi300": [("Alpha158 + LLM (marginal)", "Alpha158"), ("Alpha158 + LLM (marginal)", "Alpha158 + Random (marginal)"),
               ("Alpha158 + LLM (marginal)", "Alpha158 + GP (marginal)"), ("Alpha158 + LLM (marginal, strict)", "Alpha158")],
    "csi1000": [("Alpha158 + LLM (marginal)", "Alpha158"), ("Alpha158 + LLM (marginal)", "Alpha158 + GP (marginal)"),
                ("Alpha158 + LLM (marginal, strict)", "Alpha158"),
                ("Alpha158 + LLM (marginal, strict)", "Alpha158 + GP (marginal, strict)")],
}


def newey_west(x: pd.Series, lags: int = 10) -> tuple[float, float, int]:
    """Mean, Newey-West t-statistic and number of observations of a daily series."""
    x = x.dropna().to_numpy(dtype=float)
    n, e = len(x), x - x.mean()
    var = e @ e / n
    for lag in range(1, lags + 1):
        var += 2 * (1 - lag / (lags + 1)) * (e[lag:] @ e[:-lag]) / n
    return float(x.mean()), float(x.mean() / math.sqrt(var / n)), n


def p_value(t: float) -> float:
    """Two-sided p-value from the normal approximation (n is about 1,000 days)."""
    return math.erfc(abs(t) / math.sqrt(2))


def holm(p: list[float]) -> list[float]:
    order = np.argsort(p)
    adj, running = [0.0] * len(p), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(p) - rank) * p[i]))
        adj[i] = running
    return adj


def seed_mean_excess(pool: str, horizon: str, library: str, k: int = 50) -> pd.Series:
    cols = [pd.read_csv(daily_csv_path(result_key("local", pool, horizon, library, "lgb", s)), index_col=0,
                        parse_dates=True)[f"top{k}"] for s in SEEDS]
    return pd.concat(cols, axis=1).mean(axis=1)


def seed_mean_rank_ic(ws, label: pd.DataFrame, pool: str, horizon: str, library: str) -> pd.Series:
    out = []
    for s in SEEDS:
        _, score = load_pred(pred_path(result_key("local", pool, horizon, library, "lgb", s)))
        score = score.reindex(index=label.index, columns=label.columns)
        m = score.notna() & label.notna()
        out.append(score.where(m).rank(axis=1).corrwith(label.where(m).rank(axis=1), axis=1))
    return pd.concat(out, axis=1).mean(axis=1)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent significance")
    ap.add_argument("--out", default=str(RESULTS / "significance.md"))
    ap.add_argument("--no-ic", action="store_true", help="skip the Rank IC tests (they load the market data)")
    ap.add_argument("--marginal", action="store_true", help="test the marginal-value libraries instead")
    args = ap.parse_args(argv)
    rows = []
    if args.marginal and args.out == str(RESULTS / "significance.md"):
        args.out = str(RESULTS / "significance_marginal.md")
    for pool, pairs in (MARGINAL_PAIRS if args.marginal else PAIRS).items():
        for h, hz in config.HORIZONS.items():
            if not args.no_ic:
                ws = make_workspace(pool, hz)
                ws.unlock("test")
                label = ws.to_frame(ws.label, "test")
            for a, b in pairs:
                d, t, n = newey_west(seed_mean_excess(pool, h, a) - seed_mean_excess(pool, h, b))
                rows.append({"pool": pool, "horizon": h, "comparison": f"{a} − {b}", "metric": "excess / yr",
                             "difference": d * 238, "t": t, "p": p_value(t), "days": n})
                if not args.no_ic:
                    d, t, n = newey_west(seed_mean_rank_ic(ws, label, pool, h, a) - seed_mean_rank_ic(ws, label, pool, h, b))
                    rows.append({"pool": pool, "horizon": h, "comparison": f"{a} − {b}", "metric": "Rank IC",
                                 "difference": d, "t": t, "p": p_value(t), "days": n})
    df = pd.DataFrame(rows)
    df["p_holm"] = holm(df["p"].tolist())
    lines = ["# Paired significance tests (test period, mean of 5 LightGBM seeds)", "",
             "Newey-West t-statistics (10 lags) of the mean daily difference; Holm-adjusted p-values over all rows.", "",
             "| universe | horizon | comparison | metric | difference | t | p | p (Holm) |", "|---|---|---|---|---:|---:|---:|---:|"]
    for r in df.itertuples():
        diff = f"{r.difference:+.1%}" if r.metric.startswith("excess") else f"{r.difference:+.4f}"
        lines.append(f"| {r.pool} | {r.horizon} | {r.comparison} | {r.metric} | {diff} | {r.t:.2f} | {r.p:.3f} | {r.p_holm:.3f} |")
    text = "\n".join(lines) + "\n"
    Path(args.out).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
