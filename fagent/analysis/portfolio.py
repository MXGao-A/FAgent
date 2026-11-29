"""Portfolio size and score deciles, from saved predictions (no retraining).

For every saved prediction of a setting, on the 2021 validation year and on the test period:

  topk          TopkDropout backtest with the same frictions as the headline numbers, for k = 1 ... 200 holdings;
                the number replaced per rebalance scales with k (k = 50 reproduces the headline result)
  topn_nocost   mean label of the n best-scored stocks minus the universe mean, no costs
  groups        stocks split into 10 equal groups by score; each group's mean label minus the universe mean

    python -m fagent portfolio --pool csi1000 --horizon 1d

Writes results/portfolios/summary.json ({key: {"valid": ..., "test": ...}}) and, per prediction, a CSV of daily
excess returns after costs for each k.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from ..backtest import DAYS_PER_YEAR, risk, topk_dropout
from ..evaluate import PREDS, RESULTS, load_pred, parse_key
from ..workspace import make_workspace

OUT = RESULTS / "portfolios"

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


def analyse(score: pd.DataFrame, label: pd.DataFrame, panel, horizon: config.Horizon, topk=TOPK,
            daily_csv: Path | None = None) -> dict:
    """Top-k TopkDropout backtests (after costs), frictionless top-n excess and score deciles for one prediction."""
    res = {"topk": {}, "topn_nocost": {}, "groups": {}}
    daily = {}
    for k in topk:
        nd = max(1, round(k * horizon.n_drop / 50))
        rep = topk_dropout(score, panel, topk=k, n_drop=nd, deal="open", every=horizon.every)
        ex = rep["return"] - rep["bench"] - rep["cost"]
        daily[f"top{k}"] = ex
        r = risk(ex)
        res["topk"][k] = {"n_drop": nd, "ARR": r["annualized_return"], "IR": r["information_ratio"],
                          "MDD": r["max_drawdown"], "ARR_no_cost": risk(rep["return"] - rep["bench"])["annualized_return"],
                          "turnover": float(rep["turnover"].mean())}
    ann = DAYS_PER_YEAR / horizon.days
    tn = topn_returns(score, label, topk, step=horizon.days)
    res["topn_nocost"] = {int(n): float(tn[n].mean() * ann) for n in tn.columns}
    g = group_returns(score, label, step=horizon.days)
    res["groups"] = {c: float(g[c].mean() * ann) for c in g.columns}
    res["groups"]["G10-G1"] = res["groups"]["G10"] - res["groups"]["G1"]
    if daily_csv is not None:
        pd.DataFrame(daily).to_csv(daily_csv, float_format="%.6g")
    return res


def daily_csv_path(key: str, segment: str = "test") -> Path:
    from ..evaluate import pred_path
    return OUT / (pred_path(key, segment).stem + "_daily.csv")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent portfolio")
    ap.add_argument("--pool", default="csi300", choices=sorted(config.POOL_START))
    ap.add_argument("--horizon", default="1d", choices=sorted(config.HORIZONS))
    ap.add_argument("--libs", nargs="*", default=None, help="default: every library with saved predictions")
    ap.add_argument("--models", nargs="*", default=["lgb"])
    ap.add_argument("--topk", nargs="*", type=int, default=list(TOPK))
    args = ap.parse_args(argv)
    hz = config.HORIZONS[args.horizon]
    preds = []
    for p in sorted(PREDS.glob("*.npz")):
        if ".tmp." in p.name or p.stem.endswith("_valid"):
            continue
        key = str(np.load(p)["key"])
        k = parse_key(key)
        if (k["data"], k["pool"], k["horizon"]) == ("local", args.pool, args.horizon) and k["model"] in args.models \
                and (not args.libs or k["library"] in args.libs):
            preds.append((key, p))
    if not preds:
        raise SystemExit("no saved predictions match")
    ws = make_workspace(args.pool, hz)
    ws.unlock("test")
    labels = {seg: ws.to_frame(ws.label, seg) for seg in ("valid", "test")}
    OUT.mkdir(parents=True, exist_ok=True)
    summary_path = OUT / "summary.json"
    for key, p in preds:
        entry = {}
        for seg in ("valid", "test"):
            sp = p if seg == "test" else p.with_name(p.stem + "_valid.npz")
            if not sp.exists():
                continue
            _, score = load_pred(sp)
            entry[seg] = analyse(score.reindex(columns=ws.panel.stocks), labels[seg], ws.panel, hz, args.topk,
                                 daily_csv=daily_csv_path(key, seg))
        cur = json.loads(summary_path.read_text()) if summary_path.exists() else {}
        cur[key] = entry
        tmp = OUT / f"summary.json.{os.getpid()}"
        tmp.write_text(json.dumps(cur, indent=1, default=float))
        os.replace(tmp, summary_path)
        print(key, " ".join(f"top{k} {v['ARR']:.1%}" for k, v in entry["test"]["topk"].items()), flush=True)


if __name__ == "__main__":
    main()
