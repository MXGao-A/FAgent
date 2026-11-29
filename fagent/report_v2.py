"""v2 final evaluation, exactly as pre-registered in PREREGISTRATION.md. Opens the gate, test and clean windows.

    python -m fagent.report_v2 --out archive/v2/results
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from . import pipeline
from .backtest import summarize, topk_dropout
from .pipeline import VALID_BLOCKS, _zscore_by_day
from .v2 import Arm, _design, make_workspace

EVAL = ("gate", "test", "clean")
LGB_LR = 0.05
LGB_SEEDS = (0, 1, 2, 3, 4)
COLORS = {"Alpha158": "#8c8c8c", "+ LLM": "#1f6f78", "+ Random": "#c9a227", "+ GP": "#1f3f6e", "LLM only": "#7fb8bf"}


# --------------------------------------------------------------------------- combiners
def ridge_predict(ws, lib: dict[str, str], lam: float) -> np.ndarray:
    tr = ws.segment["train"]
    y = _zscore_by_day(ws.label, ws.day)
    trr = np.flatnonzero(tr & np.isfinite(y))
    xt = _design(ws, lib, trr)
    mu = xt.mean(axis=0, dtype=np.float64).astype(np.float32)
    xt -= mu
    yt = (y[trr] - y[trr].mean()).astype(np.float32)
    w = np.linalg.solve((xt.T @ xt).astype(np.float64) + lam * np.eye(xt.shape[1]), (xt.T @ yt).astype(np.float64))
    del xt
    pred = np.full(len(ws.day), np.nan)
    rows = np.flatnonzero(np.logical_or.reduce([ws.segment[k] for k in ("valid",) + EVAL]))
    for chunk in np.array_split(rows, max(1, len(rows) // 200_000)):
        pred[chunk] = (_design(ws, lib, chunk) - mu) @ w.astype(np.float32)
    return pred


def lgb_predict(ws, lib: dict[str, str]) -> np.ndarray:
    old = pipeline.LGB_PARAMS["learning_rate"]
    pipeline.LGB_PARAMS["learning_rate"] = LGB_LR
    try:
        preds = [ws.fit(list(lib.values()), list(lib), seed=s, predict=("valid",) + EVAL).pred for s in LGB_SEEDS]
    finally:
        pipeline.LGB_PARAMS["learning_rate"] = old
    return np.nanmean(preds, axis=0)


# --------------------------------------------------------------------------- metrics
def size_rank(ws) -> np.ndarray:
    dv = ws.panel.fields["dollar_volume"].rolling(20, min_periods=5).mean()
    col = ws._take(np.log(dv.where(dv > 0)))
    return pd.Series(col).groupby(ws.day).rank().to_numpy()


def neutral(ws, pred: np.ndarray, size: np.ndarray) -> np.ndarray:
    """Residual of the score's daily rank on the daily rank of size (traded value)."""
    df = pd.DataFrame({"d": ws.day, "p": pred, "s": size})
    ok = df.p.notna() & df.s.notna()
    out = np.full(len(df), np.nan)
    g = df[ok].groupby("d")
    pr, sr = g.p.rank(), g.s.rank()
    pr, sr = pr - pr.groupby(df.d[ok]).transform("mean"), sr - sr.groupby(df.d[ok]).transform("mean")
    beta = (pr * sr).groupby(df.d[ok]).transform("sum") / (sr * sr).groupby(df.d[ok]).transform("sum")
    out[np.flatnonzero(ok)] = (pr - beta * sr).to_numpy()
    return out


def nw_t(x: pd.Series, lags: int = 10) -> tuple[float, float]:
    """Newey-West t-statistic of the mean and the one-sided p-value (mean > 0)."""
    x = x.dropna().to_numpy()
    n = len(x)
    if n < 20:
        return float("nan"), float("nan")
    e = x - x.mean()
    s = e @ e / n
    for L in range(1, lags + 1):
        s += 2 * (1 - L / (lags + 1)) * (e[L:] @ e[:-L]) / n
    t = x.mean() / math.sqrt(s / n)
    return float(t), float(0.5 * math.erfc(t / math.sqrt(2)))


def deflated_sharpe(r: pd.Series, trials: int, sr_trials_sd: float) -> float:
    """Bailey & Lopez de Prado deflated Sharpe ratio (daily returns), as a probability."""
    r = r.dropna()
    n = len(r)
    sr = r.mean() / r.std()
    g3, g4 = float(((r - r.mean()) ** 3).mean() / r.std() ** 3), float(((r - r.mean()) ** 4).mean() / r.std() ** 4)
    emc = 0.5772156649
    from statistics import NormalDist
    nd = NormalDist()
    sr0 = sr_trials_sd * ((1 - emc) * nd.inv_cdf(1 - 1 / trials) + emc * nd.inv_cdf(1 - 1 / (trials * math.e)))
    z = (sr - sr0) * math.sqrt(n - 1) / math.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2)
    return float(nd.cdf(z))


def evaluate(ws, pred: np.ndarray, size: np.ndarray, horizon: int) -> tuple[dict, dict, pd.Series, pd.DataFrame]:
    ws.unlocked |= set(EVAL)
    out, daily, rep_test = {}, {}, None
    neu = neutral(ws, pred, size)
    for seg in ("valid",) + EVAL:
        m = ws.ic(pred, seg)
        r = ws.daily_ic(pred, seg, rank=True)
        daily[seg] = r
        m["RankIC_neutral"] = float(ws.daily_ic(neu, seg).mean())
        m["n_days"] = int(len(r))
        if seg != "valid":
            rep = topk_dropout(ws.to_frame(pred, seg), ws.panel, topk=50, n_drop=5 if horizon == 1 else 10,
                               every=1 if horizon == 1 else 5)
            m |= summarize(rep)
            if seg == "test":
                rep_test = rep
        out[seg] = m
    years = daily["test"].groupby(daily["test"].index.year).mean().round(4).to_dict()
    out["test"]["RankIC_by_year"] = {int(k): v for k, v in years.items()}
    return out, daily, daily["test"], rep_test


# --------------------------------------------------------------------------- main
def libraries(h: int) -> dict[str, dict[str, str]]:
    arms = {k: Arm.open(f"archive/v2/runs/csi300_h{h}_{a}") for k, a in (("+ LLM", "llm"), ("+ Random", "random"), ("+ GP", "gp"))}
    base = {n: e for n, e in arms["+ LLM"].state["library"].items() if arms["+ LLM"].state["origin"][n] == "Alpha158"}
    libs = {"Alpha158": base}
    for k, a in arms.items():
        libs[k] = a.state["library"]
    libs["LLM only"] = {n: e for n, e in arms["+ LLM"].state["library"].items() if arms["+ LLM"].state["origin"][n] != "Alpha158"}
    return libs, arms["+ LLM"].state["lambda"]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="archive/v2/results")
    ap.add_argument("--data", default="~/.qlib/qlib_data/cn_data_recent")
    ap.add_argument("--cache", default=".cache/factors_v2")
    ap.add_argument("--horizons", nargs="*", type=int, default=[1, 5])
    ap.add_argument("--combiners", nargs="*", default=["ridge", "lgb"])
    ap.add_argument("--transfer", nargs="*", default=["csi500", "csi1000"])
    args = ap.parse_args(argv)
    out = Path(args.out)
    (out / "daily").mkdir(parents=True, exist_ok=True)
    results = json.loads((out / "results.json").read_text()) if (out / "results.json").exists() else {}

    def save():
        (out / "results.json").write_text(json.dumps(results, indent=1, default=float))

    for h in args.horizons:
        libs, lam = libraries(h)
        ws = make_workspace(args.data, "csi300", h, args.cache, threads=2)
        size = size_rank(ws)
        for comb in args.combiners:
            for name, lib in libs.items():
                key = f"csi300|h{h}|{comb}|{name}"
                if key in results:
                    continue
                pred = ridge_predict(ws, lib, lam) if comb == "ridge" else lgb_predict(ws, lib)
                m, daily, _, rep = evaluate(ws, pred, size, h)
                results[key] = {"n_factors": len(lib), **m}
                pd.DataFrame(daily["test"]).to_csv(out / "daily" / f"rankic_{key.replace('|', '_').replace(' ', '').replace('+', 'plus')}.csv")
                if rep is not None:
                    rep.to_csv(out / "daily" / f"portfolio_{key.replace('|', '_').replace(' ', '').replace('+', 'plus')}.csv")
                save()
                print(key, {s: round(m[s]["RankIC"], 4) for s in ("valid",) + EVAL}, "ARR", round(m["test"].get("ARR", float("nan")), 4), flush=True)
        del ws
    for pool in args.transfer:
        for h in args.horizons:
            libs, lam = libraries(h)
            ws = make_workspace(args.data, pool, h, args.cache, threads=2)
            size = size_rank(ws)
            for name in ("Alpha158", "+ LLM", "+ Random", "+ GP"):
                key = f"{pool}|h{h}|ridge|{name}"
                if key in results:
                    continue
                pred = ridge_predict(ws, libs[name], lam)
                m, daily, _, rep = evaluate(ws, pred, size, h)
                results[key] = {"n_factors": len(libs[name]), **m}
                pd.DataFrame(daily["test"]).to_csv(out / "daily" / f"rankic_{key.replace('|', '_').replace(' ', '').replace('+', 'plus')}.csv")
                save()
                print(key, {s: round(m[s]["RankIC"], 4) for s in ("valid",) + EVAL}, "ARR", round(m["test"].get("ARR", float("nan")), 4), flush=True)
            del ws


if __name__ == "__main__":
    main()
