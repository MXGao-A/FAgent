"""How well do validation-year (2021) portfolio metrics predict the test period (2022-2025), and which portfolio
size k would a robust rule pick from validation alone?  Reads results/lightgbm/quantiles/summary.json.

Selection rule (fixed before looking at the test numbers):
  score(k) = mean over seeds of the validation information ratio, smoothed over neighbouring k in the grid
             (average of the k below, k and the k above), minus 0.5 x its standard deviation across seeds.
  The k with the highest score is chosen, per library and also once per setting for all libraries together.
  Smoothing and the seed penalty favour sizes that are good across neighbours and seeds, not one lucky cell.

    python -m fagent.select_k [--summary results/lightgbm/quantiles/summary.json] [--md results/lightgbm/quantiles/selection.md]
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd


def parse(key: str) -> dict:
    parts = key.split("|")
    lib = parts[1]
    rest = parts[3:]
    seed = 42
    if rest and rest[-1].startswith("seed"):
        seed = int(rest[-1][4:])
        rest = rest[:-1]
    if not rest:
        pool, setting = "csi300", "close1"
    else:
        pool, setting = rest[0], rest[1]
    lib = re.sub(r" (close1|open5)(?= |$)", "", lib)            # same library name for both labels
    return {"pool": pool, "label": "1d" if setting.startswith("close1") else "5d", "lib": lib, "seed": seed}


def table(summary: dict) -> pd.DataFrame:
    rows = []
    for key, e in summary.items():
        if "valid" not in e or "test" not in e:
            continue
        info = parse(key)
        for k in e["test"]["topk"]:
            v, t = e["valid"]["topk"][k], e["test"]["topk"][k]
            rows.append(info | {"k": int(k), "v_ARR": v["ARR"], "v_IR": v["IR"], "v_MDD": v["MDD"],
                                "t_ARR": t["ARR"], "t_IR": t["IR"], "t_MDD": t["MDD"]})
    return pd.DataFrame(rows)


def robust_pick(df: pd.DataFrame, penalty: float = 0.5) -> tuple[int, pd.Series]:
    """df: rows of one group (several seeds and libraries allowed). Returns the chosen k and the score per k."""
    ks = sorted(df["k"].unique())
    piv = df.pivot_table(index=["lib", "seed"], columns="k", values="v_IR")[ks]
    sm = piv.T.rolling(3, center=True, min_periods=1).mean().T      # neighbours in the k grid
    score = sm.mean() - penalty * sm.std(ddof=0).fillna(0)
    return int(score.idxmax()), score


def corr(a, b) -> tuple[float, float]:
    a, b = pd.Series(a), pd.Series(b)
    return float(a.corr(b)), float(a.corr(b, method="spearman"))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", default="results/lightgbm/quantiles/summary.json")
    ap.add_argument("--md", default="results/lightgbm/quantiles/selection.md")
    ap.add_argument("--min-k", type=int, default=1)
    args = ap.parse_args(argv)
    df = table(json.loads(Path(args.summary).read_text()))
    df = df[df["k"] >= args.min_k]
    out = ["# Validation vs test, and robust choice of portfolio size", "",
           "Validation = 2021, test = 2022-01 .. 2025-12. Excess return after costs, TopkDropout.", ""]

    out += ["## Correlation of validation and test metrics", "",
            "| pool | label | cells | ARR Pearson | ARR Spearman | IR Pearson | IR Spearman | IR Spearman (seed-avg) |",
            "|---|---|---|---|---|---|---|---|"]
    for (pool, lab), g in df.groupby(["pool", "label"]):
        avg = g.groupby(["lib", "k"])[["v_IR", "t_IR"]].mean()
        a, b = corr(g.v_ARR, g.t_ARR), corr(g.v_IR, g.t_IR)
        out.append(f"| {pool} | {lab} | {len(g)} | {a[0]:.2f} | {a[1]:.2f} | {b[0]:.2f} | {b[1]:.2f} | "
                   f"{corr(avg.v_IR, avg.t_IR)[1]:.2f} |")
    out += ["", "Per k (Spearman of validation vs test IR across libraries and seeds):", "",
            "| pool | label | " + " | ".join(f"k={k}" for k in sorted(df.k.unique())) + " |",
            "|---|---|" + "---|" * df.k.nunique()]
    for (pool, lab), g in df.groupby(["pool", "label"]):
        cells = [f"{corr(h.v_IR, h.t_IR)[1]:.2f}" if len(h) > 2 else "-" for _, h in g.groupby("k")]
        out.append(f"| {pool} | {lab} | " + " | ".join(cells) + " |")

    out += ["", "## Robust choice of k from validation", "",
            "| pool | label | library | chosen k | test ARR (seed-avg) | test IR | k=50 test ARR | k=50 test IR | "
            "best k in hindsight | its test ARR |", "|---|---|---|---|---|---|---|---|---|---|"]
    for (pool, lab), g in df.groupby(["pool", "label"]):
        groups = [("all libraries (one k)", g)] + list(g.groupby("lib"))
        for name, h in groups:
            k, _ = robust_pick(h)
            tm = h.groupby("k")[["t_ARR", "t_IR"]].mean()
            best = int(tm.t_ARR.idxmax())
            out.append(f"| {pool} | {lab} | {name} | {k} | {tm.t_ARR[k]:.1%} | {tm.t_IR[k]:.2f} | "
                       f"{tm.t_ARR.get(50, np.nan):.1%} | {tm.t_IR.get(50, np.nan):.2f} | {best} | {tm.t_ARR[best]:.1%} |")
    text = "\n".join(out) + "\n"
    Path(args.md).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
