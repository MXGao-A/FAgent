"""v3 final evaluation on QuantaAlpha's protocol (CSI 300, 1-day label, train 2016-2020, valid 2021, test 2022-2025).

Libraries: Alpha20 (seed), Alpha158, and the libraries built by the LLM, random and GP arms (Alpha20 + mined).
Combiners:
  lgb_qlib   LightGBM with Qlib / RD-Agent / QuantaAlpha benchmark parameters (5 seeds averaged)
  lgb_tuned  LightGBM with learning rate and leaves chosen on the 2021 validation year only (RD-Agent(Q)-style
             model-side optimisation; 5 seeds)
  rolling    AlphaForge-style dynamic linear combination: every 20 trading days, keep the K factors with the best
             trailing 120-day Rank IC (sign-adjusted) and weight them by that IC; uses only past data
Portfolio: top-50 / drop-5 daily, 5 / 15 bp, executed at the close of t+1 (main) and, for comparison with
QuantaAlpha, at the open of t+1.

    python -m fagent.report_v3 --out archive/v3/results
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import pipeline
from .alpha158 import alpha20, alpha158_full
from .backtest import summarize, topk_dropout
from .v2 import Arm
from .v3 import LOCKED_V3, make_workspace

EVAL = ("valid", "test", "ext", "clean")
SEEDS = (0, 1, 2, 3, 4)
GRID = [dict(learning_rate=lr, num_leaves=nl) for lr in (0.2, 0.05, 0.02) for nl in (210, 64)]


def lgb_predict(ws, lib: dict[str, str], params: dict | None = None, seeds=SEEDS, segments=EVAL) -> np.ndarray:
    old = dict(pipeline.LGB_PARAMS)
    pipeline.LGB_PARAMS.update(params or {})
    try:
        preds = [ws.fit(list(lib.values()), list(lib), seed=s, predict=segments).pred for s in seeds]
    finally:
        pipeline.LGB_PARAMS.clear()
        pipeline.LGB_PARAMS.update(old)
    return np.nanmean(preds, axis=0)


def tune(ws, lib: dict[str, str]) -> tuple[dict, dict]:
    """Choose LightGBM parameters on the 2021 validation year only (2 seeds per setting)."""
    scores = {}
    for g in GRID:
        p = lgb_predict(ws, lib, g, seeds=(0, 1), segments=("valid",))
        scores[json.dumps(g)] = float(ws.ic(p, "valid")["RankIC"])
    best = max(scores, key=scores.get)
    return json.loads(best), scores


def rolling_combo(ws, lib: dict[str, str], k: int = 50, lookback: int = 120, every: int = 20) -> np.ndarray:
    """Dynamic linear combination of daily-ranked factors using only trailing Rank IC (no look-ahead: the IC of
    day d uses the label of day d, which is known at d+2, so weights for day t use ICs up to t-2)."""
    names = list(lib)
    day = ws.day
    n_days = len(ws.dates)
    ics = np.full((n_days, len(names)), np.nan)
    ranks = {}
    lab = ws.label
    for j, (n, e) in enumerate(lib.items()):
        col = np.asarray(ws.column(e), dtype=float)
        r = pd.Series(col).groupby(day).rank(pct=True).to_numpy() - 0.5
        ranks[n] = np.nan_to_num(r)
        d = ws.daily_ic(col, "train", rank=True)
        for seg in ("valid", "test", "ext", "clean"):
            ws.unlocked.add(seg) if seg in LOCKED_V3 else None
            d = pd.concat([d, ws.daily_ic(col, seg, rank=True)])
        idx = ws.dates.get_indexer(d.index)
        ics[idx[idx >= 0], j] = d.to_numpy()[idx >= 0]
    ic_df = pd.DataFrame(ics, index=ws.dates)
    trailing = ic_df.shift(2).rolling(lookback, min_periods=lookback // 2).mean()   # known at t
    weights = np.zeros_like(ics)
    w = np.zeros(len(names))
    for t in range(n_days):
        if t % every == 0:
            row = trailing.iloc[t].to_numpy()
            w = np.zeros(len(names))
            ok = np.isfinite(row)
            if ok.any():
                top = np.argsort(-np.abs(np.where(ok, row, 0)))[:k]
                w[top] = row[top]
                w /= max(np.abs(w).sum(), 1e-12)
        weights[t] = w
    pred = np.zeros(len(day))
    for j, n in enumerate(names):
        pred += weights[day, j] * ranks[n]
    return pred


RIDGE_LAMBDAS = (1e2, 1e3, 1e4, 1e5, 1e6)


def ridge_predict(ws, lib: dict[str, str], segments=EVAL) -> tuple[np.ndarray, dict]:
    """Ridge regression of the day-standardised label on all factors (robust z-scores), fitted on the training
    period; the penalty is chosen by Rank IC on the 2021 validation year only. Normal equations are accumulated in
    chunks so memory stays flat."""
    from .pipeline import _zscore_by_day
    from .v2 import _design
    y = _zscore_by_day(ws.label, ws.day)
    trr = np.flatnonzero(ws.segment["train"] & np.isfinite(y))
    k = len(lib)
    xtx, xty, sx, n = np.zeros((k, k)), np.zeros(k), np.zeros(k), 0
    for chunk in np.array_split(trr, max(1, len(trr) // 150_000)):
        x = _design(ws, lib, chunk).astype(np.float64)
        xtx += x.T @ x
        xty += x.T @ y[chunk]
        sx += x.sum(axis=0)
        n += len(chunk)
    mu, ym = sx / n, y[trr].mean()
    cxx, cxy = xtx - n * np.outer(mu, mu), xty - n * mu * ym
    rows = np.flatnonzero(np.logical_or.reduce([ws.segment[s] for s in segments]))
    xs = [(c, _design(ws, lib, c) - mu.astype(np.float32)) for c in np.array_split(rows, max(1, len(rows) // 150_000))]
    best, scan, out = None, {}, None
    for lam in RIDGE_LAMBDAS:
        w = np.linalg.solve(cxx + lam * np.eye(k), cxy).astype(np.float32)
        pred = np.full(len(ws.day), np.nan)
        for c, x in xs:
            pred[c] = x @ w
        scan[str(lam)] = float(ws.ic(pred, "valid")["RankIC"])
        if best is None or scan[str(lam)] > scan[str(best)]:
            best, out = lam, pred
    return out, {"lambda": best, "scan": scan}


def evaluate(ws, pred: np.ndarray) -> dict:
    ws.unlocked |= set(LOCKED_V3)
    out = {}
    for seg in EVAL:
        m = ws.ic(pred, seg)
        m["n_days"] = int(len(ws.daily_ic(pred, seg)))
        if seg != "valid":
            rep = topk_dropout(ws.to_frame(pred, seg), ws.panel)
            m |= summarize(rep)
        out[seg] = m
    d = ws.daily_ic(pred, "test", rank=True)
    out["test"]["RankIC_by_year"] = {int(k): round(v, 4) for k, v in d.groupby(d.index.year).mean().items()}
    return out


def libraries() -> dict[str, dict[str, str]]:
    libs = {"Alpha20": alpha20(), "Alpha158": alpha158_full()}
    a158 = alpha158_full()
    for k, a in (("FAgent (LLM)", "llm"), ("Random", "random"), ("GP", "gp")):
        p = Path(f"archive/v3/runs/csi300_h1_{a}/state.json")
        if p.exists():
            st = json.loads(p.read_text())
            libs[k] = st["library"]
            # practical use: the mined factors added to an existing factor set (Alpha20 seeds are already in Alpha158)
            mined = {n: e for n, e in st["library"].items() if st["origin"][n] != "Alpha20"}
            libs[f"Alpha158 + {k}"] = a158 | {n: e for n, e in mined.items() if n not in a158}
    return libs


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="archive/v3/results")
    ap.add_argument("--data", default="~/.qlib/qlib_data/cn_data_recent")
    ap.add_argument("--cache", default=".cache/factors_v3")
    ap.add_argument("--combiners", nargs="*", default=["lgb_qlib", "lgb_tuned", "rolling", "ridge"])
    ap.add_argument("--train-start", default=None, help="robustness check: start the training period earlier")
    ap.add_argument("--libs", nargs="*", default=None, help="evaluate only these libraries (default: all)")
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res = json.loads((out / "results.json").read_text()) if (out / "results.json").exists() else {}
    if args.train_start:
        from . import data
        from .pipeline import Workspace
        from .v3 import SPLITS_V3
        splits = dict(SPLITS_V3, train=(args.train_start, SPLITS_V3["train"][1]))
        ws = Workspace(data.load_qlib(Path(args.data).expanduser(), "csi300"), splits, cache_dir=args.cache, threads=2,
                       horizon=1, locked=LOCKED_V3)
    else:
        ws = make_workspace(args.data, "csi300", 1, args.cache, threads=2)
    for name, lib in libraries().items():
        if args.libs and name not in args.libs:
            continue
        for comb in args.combiners:
            key = f"{name}|{comb}"
            if key in res:
                continue
            extra = {}
            if comb == "lgb_qlib":
                pred = lgb_predict(ws, lib)
            elif comb == "lgb_tuned":
                params, scan = tune(ws, lib)
                extra = {"params": params, "scan": scan}
                pred = lgb_predict(ws, lib, params)
            elif comb == "ridge":
                pred, extra = ridge_predict(ws, lib)
            else:
                pred = rolling_combo(ws, lib)
            res[key] = {"n_factors": len(lib), **extra, **evaluate(ws, pred)}
            np.save(out / f"pred_{key.replace('|', '_').replace(' ', '').replace('(', '').replace(')', '')}.npy", pred.astype(np.float32))
            (out / "results.json").write_text(json.dumps(res, indent=1, default=float))
            t = res[key]["test"]
            print(key, len(lib), "valid RankIC", round(res[key]["valid"]["RankIC"], 4), "test IC", round(t["IC"], 4),
                  "RankIC", round(t["RankIC"], 4), "ARR", round(t["ARR"], 4), flush=True)


if __name__ == "__main__":
    main()
