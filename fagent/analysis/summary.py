"""Result tables from results/metrics.json: one row per library, mean ± s.d. over the LightGBM seeds.

    python -m fagent summary                    # every setting
    python -m fagent summary --pool csi1000 --horizon 5d
"""
from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from .. import config
from ..evaluate import load_metrics, parse_key


def table(metrics: dict, data: str = "local") -> pd.DataFrame:
    """One row per (pool, horizon, library, model) with the test metrics averaged over seeds."""
    rows = []
    for key, v in metrics.items():
        k = parse_key(key)
        if k["data"] != data:
            continue
        t = v["test"]
        rows.append({"pool": k["pool"], "horizon": k["horizon"], "library": k["library"], "model": k["model"],
                     "factors": v["n_factors"], "rank_ic": t["RankIC"], "ic_ranklabel": t.get("IC_ranklabel", np.nan),
                     "excess": t["ARR"], "ir": t["IR"], "mdd": t["MDD"]})
    df = pd.DataFrame(rows)
    g = df.groupby(["pool", "horizon", "model", "library"], sort=False)
    out = g.agg(factors=("factors", "first"), seeds=("excess", "size"), rank_ic=("rank_ic", "mean"),
                excess=("excess", "mean"), excess_sd=("excess", "std"), ir=("ir", "mean"), mdd=("mdd", "mean"))
    out = out.reset_index()
    out["_order"] = out["library"].map(_order)
    return out.sort_values(["pool", "horizon", "model", "_order"]).drop(columns="_order")


ORDER = ["QuantaAlpha seeds", "Alpha158", "LLM", "LLM (round 11)", "Random", "GP"]


def _order(name: str) -> tuple:
    plus = name.startswith("Alpha158 + ")
    base = name[len("Alpha158 + "):] if plus else name
    return (plus, ORDER.index(base) if base in ORDER else len(ORDER), base)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent summary")
    ap.add_argument("--pool", choices=sorted(config.POOL_START))
    ap.add_argument("--horizon", choices=sorted(config.HORIZONS))
    ap.add_argument("--model", default=None, choices=["lgb", "lgb_rolling", "ridge", "lasso", "ridge_rolling", "lasso_rolling"])
    ap.add_argument("--data", default="local")
    args = ap.parse_args(argv)
    df = table(load_metrics(), args.data)
    for col, val in (("pool", args.pool), ("horizon", args.horizon), ("model", args.model)):
        if val:
            df = df[df[col] == val]
    for (pool, h, model), g in df.groupby(["pool", "horizon", "model"], sort=False):
        print(f"\n== {config.POOL_NAME.get(pool, pool)}, {h} label, {model}")
        print(f"{'library':32s} {'factors':>7} {'seeds':>5} {'Rank IC':>8} {'excess/yr':>16} {'IR':>6} {'MDD':>7}")
        for r in g.itertuples():
            sd = f" ± {r.excess_sd:.1%}" if r.seeds > 1 else ""
            print(f"{r.library:32s} {r.factors:7d} {r.seeds:5d} {r.rank_ic:8.4f} {r.excess:>8.1%}{sd:>8} {r.ir:6.2f} {r.mdd:7.1%}")


if __name__ == "__main__":
    main()
