"""Portfolios of different sizes and quantile groups from saved test predictions (results/lightgbm/preds/*.npz).

For every saved prediction that matches the setting it reports, over the test period:

  topk table   the TopkDropout backtest (same frictions as the headline numbers: trade at the open of t+1, 5 / 15 bp,
               no trade at the price limit) for k = 1, 10, 30, 50, 100, 200 ...; n_drop scales with k
               (n_drop = max(1, round(k * ndrop / 50))), so k = 50 reproduces the headline result
  groups       stocks split into 10 equal groups by score each rebalance day; mean label return of each group minus
               the universe mean, no costs, sampled every `horizon` days so returns do not overlap

    python -m fagent.quantiles --data ~/.qlib/qlib_data/cn_data_recent --pool csi1000 --start 2014-01-01 \
        --label close --horizon 1 --every 1 --ndrop 5 --match "Alpha158 + v5"

Writes <out>/quantiles/summary.json (merged; {key: {"valid": ..., "test": ...}}), and per prediction a CSV of daily excess returns after costs per k.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

from . import data
from .backtest import DAYS_PER_YEAR, risk, topk_dropout
from .pipeline import Workspace
from .report_qa import load_pred
from .v3 import LOCKED_V3, SPLITS_V3

TOPK = (1, 5, 10, 20, 30, 50, 100, 200)


def group_returns(score: pd.DataFrame, label: pd.DataFrame, n_groups: int = 10, step: int = 1) -> pd.DataFrame:
    """Per sampled day, mean label of each score group (1 = lowest, n = highest) minus the day's universe mean."""
    s, y = score.to_numpy(float), label.reindex_like(score).to_numpy(float)
    rows, idx = [], []
    for i in range(0, len(score), step):
        ok = np.isfinite(s[i]) & np.isfinite(y[i])
        if ok.sum() < n_groups * 2:
            continue
        r = pd.Series(s[i, ok]).rank(method="first", pct=True).to_numpy()
        g = np.minimum((r * n_groups).astype(int), n_groups - 1)
        yy = y[i, ok]
        rows.append([yy[g == k].mean() - yy.mean() for k in range(n_groups)])
        idx.append(score.index[i])
    return pd.DataFrame(rows, index=idx, columns=[f"G{k + 1}" for k in range(n_groups)])


def topn_returns(score: pd.DataFrame, label: pd.DataFrame, ns, step: int = 1) -> pd.DataFrame:
    """Frictionless: mean label of the n best-scored stocks minus the universe mean, per sampled day."""
    s, y = score.to_numpy(float), label.reindex_like(score).to_numpy(float)
    out = {n: [] for n in ns}
    idx = []
    for i in range(0, len(score), step):
        ok = np.flatnonzero(np.isfinite(s[i]) & np.isfinite(y[i]))
        if len(ok) < max(ns):
            continue
        order = ok[np.argsort(-s[i, ok], kind="stable")]
        mu = y[i, ok].mean()
        for n in ns:
            out[n].append(y[i, order[:n]].mean() - mu)
        idx.append(score.index[i])
    return pd.DataFrame(out, index=idx)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", default="results/lightgbm")
    ap.add_argument("--pool", default="csi300")
    ap.add_argument("--start", default="2005-01-01")
    ap.add_argument("--label", default="close")
    ap.add_argument("--horizon", type=int, default=1)
    ap.add_argument("--every", type=int, default=1)
    ap.add_argument("--ndrop", type=int, default=5)
    ap.add_argument("--topk", nargs="*", type=int, default=list(TOPK))
    ap.add_argument("--match", nargs="*", default=None, help="only keys containing one of these substrings")
    ap.add_argument("--deal", default="open")
    ap.add_argument("--all-seeds", action="store_true", help="also the extra LightGBM seeds (default: seed 42 only)")
    args = ap.parse_args(argv)
    out = Path(args.out)
    setting = "" if (args.pool, args.label, args.horizon, args.every, args.ndrop) == ("csi300", "close", 1, 1, 5) else \
        f"|{args.pool}|{args.label}{args.horizon}|every{args.every}|drop{args.ndrop}"

    preds = []
    for p in sorted((out / "preds").glob("*.npz")):
        if ".tmp." in p.name or p.stem.endswith("_valid"):
            continue
        key = str(np.load(p)["key"])
        base = re.sub(r"(\|seed\d+)?(\|ridge|\|lasso)?$", "", key)
        if not args.all_seeds and re.search(r"\|seed\d+", key):
            continue
        has_setting = base.endswith(setting) if setting else base.count("|") == 2
        if has_setting and (not args.match or any(m in key for m in args.match)):
            preds.append(p)
    if not preds:
        raise SystemExit("no saved predictions match")

    root = Path(args.data).expanduser()
    last = (root / "calendars" / "day.txt").read_text().split()[-1]
    splits = {k: (a, min(b, last)) for k, (a, b) in SPLITS_V3.items() if a <= last}
    ws = Workspace(data.load_qlib(root, args.pool, start=args.start), splits, cache_dir=f".cache/quantiles_{args.pool}",
                   threads=2, horizon=args.horizon, locked=LOCKED_V3, label=args.label)
    ws.unlocked.add("test")
    labels = {seg: ws.to_frame(ws.label, seg) for seg in ("valid", "test")}

    qdir = out / "quantiles"
    qdir.mkdir(parents=True, exist_ok=True)
    summary_path = qdir / "summary.json"
    for p in preds:
        entry = {}
        for seg in ("valid", "test"):
            sp = p if seg == "test" else p.with_name(p.stem + "_valid.npz")
            if not sp.exists():
                continue
            key, score = load_pred(sp)
            entry[seg] = analyse(score.reindex(columns=ws.panel.stocks), labels[seg], ws.panel, args,
                                 daily_csv=qdir / f"{p.stem}{'' if seg == 'test' else '_valid'}_daily.csv")
        cur = json.loads(summary_path.read_text()) if summary_path.exists() else {}
        cur[key] = entry
        tmp = qdir / f"summary.json.{os.getpid()}"
        tmp.write_text(json.dumps(cur, indent=1, default=float))
        os.replace(tmp, summary_path)
        print(key)
        for seg, res in entry.items():
            print(f"  {seg:5s} TopkDropout ARR:", "  ".join(f"top{k} {v['ARR']:.1%}" for k, v in res["topk"].items()),
                  flush=True)


def analyse(score: pd.DataFrame, label: pd.DataFrame, panel, args, daily_csv: Path | None = None) -> dict:
    res = {"topk": {}, "topn_nocost": {}, "groups": {}}
    daily = {}
    for k in args.topk:
        nd = max(1, round(k * args.ndrop / 50))
        rep = topk_dropout(score, panel, topk=k, n_drop=nd, deal=args.deal, every=args.every)
        ex = rep["return"] - rep["bench"] - rep["cost"]
        daily[f"top{k}"] = ex
        r = risk(ex)
        res["topk"][k] = {"n_drop": nd, "ARR": r["annualized_return"], "IR": r["information_ratio"],
                          "MDD": r["max_drawdown"], "ARR_no_cost": risk(rep["return"] - rep["bench"])["annualized_return"],
                          "turnover": float(rep["turnover"].mean())}
    ann = DAYS_PER_YEAR / args.horizon
    tn = topn_returns(score, label, args.topk, step=args.horizon)
    res["topn_nocost"] = {int(n): float(tn[n].mean() * ann) for n in tn.columns}
    g = group_returns(score, label, step=args.horizon)
    res["groups"] = {c: float(g[c].mean() * ann) for c in g.columns}
    res["groups"]["G10-G1"] = res["groups"]["G10"] - res["groups"]["G1"]
    if daily_csv is not None:
        pd.DataFrame(daily).to_csv(daily_csv, float_format="%.6g")
    return res


if __name__ == "__main__":
    main()
