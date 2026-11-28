"""QuantaAlpha's evaluation protocol, re-implemented without Qlib (arXiv 2602.07085; configs/backtest.yaml in
github.com/QuantaAlpha/QuantaAlpha). Used to put FAgent's libraries on exactly the footing of the paper's Table 1.

  sample     CSI 300 members on each day, 2016-01-01 .. 2025-12-26; train 2016-2020, valid 2021, test 2022-2025
  label      close[t+2] / close[t+1] - 1
  features   Fillna(0) -> ProcessInf (inf -> that day's mean) -> CSRankNorm (daily pct rank, centred, x3.46)
  target     train / valid rows without a label dropped, then features and label CSRankNorm'ed again within each day
             (Qlib applies the learn processors on top of the infer processors)
  model      LightGBM, lr 0.1, 500 rounds, early stopping 50 on valid l2, min_child_samples 100, seed 42
  IC         daily Pearson / Spearman correlation of the prediction with the raw label (Qlib SigAnaRecord)
  portfolio  TopkDropout 50 / 5, the score of day t traded at the OPEN of t+1, 5 / 15 bp, min 5 yuan,
             no trade at +-9.5% (close-to-close change of the trade day), excess return over SH000300 after costs,
             annualised with 238 days (Qlib's risk_analysis)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .backtest import summarize, topk_dropout

QA_LGB = dict(objective="mse", learning_rate=0.1, max_depth=8, num_leaves=210, colsample_bytree=0.8879,
              subsample=0.8789, lambda_l1=205.6999, lambda_l2=580.9768, min_child_samples=100,
              feature_fraction_bynode=0.8, seed=42, verbosity=-1)
QA_ROUNDS, QA_EARLY_STOP = 500, 50

# QuantaAlpha's Alpha158(20) seed set (quantaalpha/backtest/factor_loader.py, ALPHA158_20_FACTORS), in FAgent's DSL.
# Not the same 20 as RD-Agent's Alpha20.
QA_ALPHA20 = {
    "ROC0": "(close - open) / open",
    "ROC1": "close / delay(close, 1) - 1",
    "ROC5": "(close - delay(close, 5)) / delay(close, 5)",
    "ROC10": "(close - delay(close, 10)) / delay(close, 10)",
    "ROC20": "(close - delay(close, 20)) / delay(close, 20)",
    "VRATIO5": "volume / ts_mean(volume, 5)",
    "VRATIO10": "volume / ts_mean(volume, 10)",
    "VSTD5_RATIO": "ts_std(volume, 5) / ts_mean(volume, 5)",
    "RANGE": "(high - low) / open",
    "VOLATILITY5": "ts_std(close, 5) / close",
    "VOLATILITY10": "ts_std(close, 10) / close",
    "RET_VOL5": "ts_std(close / delay(close, 1) - 1, 5)",
    "RSV5": "(close - ts_min(low, 5)) / (ts_max(high, 5) - ts_min(low, 5) + 1e-12)",
    "RSV10": "(close - ts_min(low, 10)) / (ts_max(high, 10) - ts_min(low, 10) + 1e-12)",
    "HIGH_RATIO5": "close / ts_max(high, 5) - 1",
    "LOW_RATIO5": "close / ts_min(low, 5) - 1",
    "SHADOW_RATIO": "(high - close) / (close - low + 1e-12)",
    "BODY_RATIO": "(close - open) / (high - low + 1e-12)",
    "MA_RATIO5_10": "ts_mean(close, 5) / ts_mean(close, 10) - 1",
    "MA_RATIO10_20": "ts_mean(close, 10) / ts_mean(close, 20) - 1",
}


def cs_rank_norm(values: np.ndarray, day: np.ndarray) -> np.ndarray:
    """Qlib's CSRankNorm: within-day percentile rank (average ties), minus 0.5, times 3.46. NaN stays NaN."""
    r = pd.Series(values).groupby(day).rank(pct=True).to_numpy()
    return ((r - 0.5) * 3.46).astype(np.float32)


def qa_feature(col: np.ndarray, day: np.ndarray) -> np.ndarray:
    """Fillna(0) -> ProcessInf (inf replaced by the day's mean of finite values) -> CSRankNorm."""
    x = np.asarray(col, dtype=np.float64).copy()
    x[np.isnan(x)] = 0.0
    inf = np.isinf(x)
    if inf.any():
        fin = np.where(inf, np.nan, x)
        mean = pd.Series(fin).groupby(day).transform("mean").to_numpy()
        x[inf] = mean[inf]
    return cs_rank_norm(x, day)


def qa_predict(ws, lib: dict[str, str], segments=("valid", "test"), params: dict | None = None) -> tuple[np.ndarray, int]:
    """Train on 2016-2020, early-stop on 2021, predict ``segments``. Returns (prediction per sample row, best iteration)."""
    import lightgbm as lgb
    day = ws.day
    lab = ws.label.astype(np.float64)
    ok = np.isfinite(lab)
    exprs = list(lib.values())

    def block(mask: np.ndarray, learn: bool) -> tuple[np.ndarray, np.ndarray]:
        """Features of one segment (segments are disjoint date ranges, so daily ranks are unaffected by building them
        separately). Learn blocks: Qlib's DropnaLabel, then the learn processors re-rank the kept rows each day."""
        rows = np.flatnonzero(mask)
        keep = ok[rows] if learn else np.ones(len(rows), bool)
        x = np.empty((int(keep.sum()), len(exprs)), dtype=np.float32)
        for j, e in enumerate(exprs):
            f = qa_feature(np.asarray(ws.column(e))[rows], day[rows])
            if learn:
                f = cs_rank_norm(f[keep], day[rows][keep])
            x[:, j] = f
        return x, rows[keep]

    p = dict(QA_LGB, num_threads=ws.threads, **(params or {}))
    x, r = block(ws.segment["train"], True)
    dtr = lgb.Dataset(x, cs_rank_norm(lab[r], day[r]), params=p, free_raw_data=True).construct()   # params: same binning as lgb.train
    del x
    x, r = block(ws.segment["valid"], True)
    dva = lgb.Dataset(x, cs_rank_norm(lab[r], day[r]), reference=dtr, params=p, free_raw_data=True).construct()
    del x
    booster = lgb.train(p, dtr, num_boost_round=QA_ROUNDS, valid_sets=[dtr, dva], valid_names=["train", "valid"],
                        callbacks=[lgb.early_stopping(QA_EARLY_STOP, verbose=False)])
    del dtr, dva
    pred = np.full(len(day), np.nan)
    for s in segments:                                  # inference: infer processors only, every row of the day
        x, r = block(ws.segment[s], False)
        pred[r] = booster.predict(x, num_iteration=booster.best_iteration)
        del x
    return pred, int(booster.best_iteration)


def qa_evaluate(ws, pred: np.ndarray, segment: str = "test", deal: str = "open", every: int = 1, n_drop: int = 5) -> dict:
    ws.unlocked.add(segment)
    m = ws.ic(pred, segment)
    # QuantaAlpha's custom-factor path rank-normalises the label before the signal analysis, so the IC it reports for
    # mined factors is the Pearson correlation with the CSRankNorm'ed label; report that too, for a like-for-like row.
    seg = ws.segment[segment] & np.isfinite(ws.label) & np.isfinite(pred)
    rl = np.full(len(ws.day), np.nan)
    rl[seg] = cs_rank_norm(ws.label[seg].astype(float), ws.day[seg])
    from .pipeline import _corr_by_day
    d = _corr_by_day(pred[seg].astype(float), rl[seg], ws.day[seg], ws.dates)
    m["IC_ranklabel"], m["ICIR_ranklabel"] = float(d.mean()), float(d.mean() / d.std())
    rep = topk_dropout(ws.to_frame(pred, segment), ws.panel, topk=50, n_drop=n_drop, deal=deal, every=every)
    m |= summarize(rep)
    d = ws.daily_ic(pred, segment, rank=True)
    m["RankIC_by_year"] = {int(k): round(float(v), 4) for k, v in d.groupby(d.index.year).mean().items()}
    return m


# --------------------------------------------------------------------------- linear combiners on the same features
RIDGE_GRID = (1e-3, 1e-2, 1e-1, 1.0, 10.0, 100.0, 1000.0)     # penalty on the (per-row) Gram matrix
LASSO_GRID = (1e-5, 3e-5, 1e-4, 3e-4, 1e-3, 3e-3, 1e-2)


def _block(ws, exprs: list[str], mask: np.ndarray, learn: bool) -> tuple[np.ndarray, np.ndarray]:
    """Same feature processing as qa_predict (infer processors; learn blocks also drop unlabeled rows and re-rank)."""
    day, ok = ws.day, np.isfinite(ws.label)
    rows = np.flatnonzero(mask)
    keep = ok[rows] if learn else np.ones(len(rows), bool)
    x = np.empty((int(keep.sum()), len(exprs)), dtype=np.float32)
    for j, e in enumerate(exprs):
        f = qa_feature(np.asarray(ws.column(e))[rows], day[rows])
        x[:, j] = cs_rank_norm(f[keep], day[rows][keep]) if learn else f
    return x, rows[keep]


def _lasso_cd(G: np.ndarray, b: np.ndarray, alpha: float, w0: np.ndarray | None = None, iters: int = 2000,
              tol: float = 1e-9) -> np.ndarray:
    """Coordinate descent for min 1/2 w'Gw - b'w + alpha |w|_1 (G, b from centred data, divided by n)."""
    w = np.zeros(len(b)) if w0 is None else w0.copy()
    d = np.diag(G).copy()
    d[d <= 0] = 1e-12
    r = b - G @ w                          # gradient residual: b - Gw
    for _ in range(iters):
        delta = 0.0
        for j in range(len(b)):
            rho = r[j] + d[j] * w[j]
            new = np.sign(rho) * max(abs(rho) - alpha, 0.0) / d[j]
            if new != w[j]:
                r -= G[:, j] * (new - w[j])
                delta = max(delta, abs(new - w[j]))
                w[j] = new
        if delta < tol:
            break
    return w


def linear_predict(ws, lib: dict[str, str], model: str, segments=("valid", "test")) -> tuple[np.ndarray, dict]:
    """Ridge or Lasso on QuantaAlpha's features and rank-normalised label, fitted on 2016-2020; the penalty is
    chosen by Rank IC on the 2021 validation year only."""
    exprs = list(lib.values())
    x, r = _block(ws, exprs, ws.segment["train"], True)
    y = cs_rank_norm(ws.label[r].astype(float), ws.day[r]).astype(np.float64)
    n = len(y)
    mu = x.mean(axis=0, dtype=np.float64)
    G = (x.T @ x).astype(np.float64) / n - np.outer(mu, mu)
    b = (x.T @ y) / n - mu * y.mean()
    del x
    xv, rv = _block(ws, exprs, ws.segment["valid"], False)       # only the validation block while scanning
    grid = RIDGE_GRID if model == "ridge" else LASSO_GRID
    scan, best, w_prev = {}, None, None
    for a in grid:
        if model == "ridge":
            w = np.linalg.solve(G + a * np.eye(len(b)), b)
        else:
            w = w_prev = _lasso_cd(G, b, a, w_prev)
        pred = np.full(len(ws.day), np.nan)
        pred[rv] = (xv - mu.astype(np.float32)) @ w.astype(np.float32)
        scan[str(a)] = float(ws.ic(pred, "valid")["RankIC"])
        if best is None or scan[str(a)] > scan[str(best[0])]:
            best = (a, w)
    del xv
    a, w = best
    pred = np.full(len(ws.day), np.nan)
    for s in segments:
        xs, rs = _block(ws, exprs, ws.segment[s], False)
        pred[rs] = (xs - mu.astype(np.float32)) @ w.astype(np.float32)
        del xs
    return pred, {"penalty": a, "scan": scan, "nonzero": int((np.abs(w) > 0).sum())}
