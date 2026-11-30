"""From a factor library to predictions and test metrics: QuantaAlpha's evaluation protocol, re-implemented without
Qlib (arXiv 2602.07085; configs/backtest.yaml in github.com/QuantaAlpha/QuantaAlpha).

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
from .workspace import corr_by_day

LGB_PARAMS = dict(objective="mse", learning_rate=0.1, max_depth=8, num_leaves=210, colsample_bytree=0.8879,
              subsample=0.8789, lambda_l1=205.6999, lambda_l2=580.9768, min_child_samples=100,
              feature_fraction_bynode=0.8, seed=42, verbosity=-1)
LGB_ROUNDS, LGB_EARLY_STOP = 500, 50

def cs_rank_norm(values: np.ndarray, day: np.ndarray) -> np.ndarray:
    """Qlib's CSRankNorm: within-day percentile rank (average ties), minus 0.5, times 3.46. NaN stays NaN."""
    r = pd.Series(values).groupby(day).rank(pct=True).to_numpy()
    return ((r - 0.5) * 3.46).astype(np.float32)


def feature(col: np.ndarray, day: np.ndarray) -> np.ndarray:
    """Fillna(0) -> ProcessInf (inf replaced by the day's mean of finite values) -> CSRankNorm."""
    x = np.asarray(col, dtype=np.float64).copy()
    x[np.isnan(x)] = 0.0
    inf = np.isinf(x)
    if inf.any():
        fin = np.where(inf, np.nan, x)
        mean = pd.Series(fin).groupby(day).transform("mean").to_numpy()
        x[inf] = mean[inf]
    return cs_rank_norm(x, day)


def lgb_predict(ws, lib: dict[str, str], segments=("valid", "test"), params: dict | None = None) -> tuple[np.ndarray, int]:
    """Train on 2016-2020, early-stop on 2021, predict ``segments``. Returns (prediction per sample row, best iteration)."""
    return lgb_fit_predict(ws, lib, ws.segment["train"], ws.segment["valid"], [ws.segment[s] for s in segments], params)


def lgb_fit_predict(ws, lib: dict[str, str], train: np.ndarray, valid: np.ndarray | None, predict: list[np.ndarray],
                    params: dict | None = None) -> tuple[np.ndarray, int]:
    """Fit LightGBM on the ``train`` rows, early-stop on the ``valid`` rows, predict the rows in each ``predict`` mask.
    With ``valid=None`` the model is trained for exactly ``params["num_boost_round"]`` rounds."""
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
            f = feature(np.asarray(ws.column(e))[rows], day[rows])
            if learn:
                f = cs_rank_norm(f[keep], day[rows][keep])
            x[:, j] = f
        return x, rows[keep]

    p = dict(LGB_PARAMS, num_threads=ws.threads, **(params or {}))
    rounds = int(p.pop("num_boost_round", LGB_ROUNDS))        # optional override
    x, r = block(train, True)
    dtr = lgb.Dataset(x, cs_rank_norm(lab[r], day[r]), params=p, free_raw_data=True).construct()   # params: same binning as lgb.train
    del x
    if valid is None:                                   # fixed number of rounds, no early stopping
        booster = lgb.train(p, dtr, num_boost_round=rounds)
        del dtr
        pred = np.full(len(day), np.nan)
        for m in predict:
            x, r = block(m, False)
            pred[r] = booster.predict(x)
            del x
        return pred, rounds
    x, r = block(valid, True)
    dva = lgb.Dataset(x, cs_rank_norm(lab[r], day[r]), reference=dtr, params=p, free_raw_data=True).construct()
    del x
    booster = lgb.train(p, dtr, num_boost_round=rounds, valid_sets=[dtr, dva], valid_names=["train", "valid"],
                        callbacks=[lgb.early_stopping(LGB_EARLY_STOP, verbose=False)])
    del dtr, dva
    pred = np.full(len(day), np.nan)
    for m in predict:                                   # inference: infer processors only, every row of the day
        x, r = block(m, False)
        pred[r] = booster.predict(x, num_iteration=booster.best_iteration)
        del x
    return pred, int(booster.best_iteration)


def rolling_masks(ws, embargo: int, first_train: str = "2016-01-01") -> list[tuple[int, np.ndarray, np.ndarray, np.ndarray]]:
    """Walk-forward plan over the test period: for each test year Y, train on [first_train, end of Y-2], early-stop on
    year Y-1, predict year Y. The last ``embargo`` trading days of the training and of the validation block are
    dropped, so no label used for fitting reaches into the next block."""
    dates = ws.dates[ws.day]
    test = ws.segment["test"]
    years = sorted(set(dates[test].year))
    tdays = ws.dates

    def upto(end: pd.Timestamp) -> pd.Timestamp:          # the trading day `embargo` days before the first day after `end`
        i = tdays.searchsorted(end, "right") - embargo
        return tdays[max(i - 1, 0)]

    plan = []
    for y in years:
        tr_end, va_end = pd.Timestamp(f"{y - 2}-12-31"), pd.Timestamp(f"{y - 1}-12-31")
        train = (dates >= pd.Timestamp(first_train)) & (dates <= upto(tr_end))
        valid = (dates >= pd.Timestamp(f"{y - 1}-01-01")) & (dates <= upto(va_end))
        pred = test & (dates.year == y)
        plan.append((y, np.asarray(train), np.asarray(valid), np.asarray(pred)))
    return plan


def lgb_rolling_predict(ws, lib: dict[str, str], embargo: int, params: dict | None = None) -> tuple[np.ndarray, dict]:
    """Walk-forward LightGBM: one model per test year (see ``rolling_masks``). Returns the stitched test prediction and
    the best iteration of each yearly model."""
    pred = np.full(len(ws.day), np.nan)
    iters = {}
    for y, train, valid, test in rolling_masks(ws, embargo):
        p, it = lgb_fit_predict(ws, lib, train, valid, [test], params)
        pred[test] = p[test]
        iters[y] = it
    return pred, iters


def evaluate_prediction(ws, pred: np.ndarray, segment: str = "test", deal: str = "open", every: int = 1, n_drop: int = 5) -> dict:
    ws.unlock(segment)
    m = ws.ic(pred, segment)
    # QuantaAlpha's custom-factor path rank-normalises the label before the signal analysis, so the IC it reports for
    # mined factors is the Pearson correlation with the CSRankNorm'ed label; report that too, for a like-for-like row.
    seg = ws.segment[segment] & np.isfinite(ws.label) & np.isfinite(pred)
    rl = np.full(len(ws.day), np.nan)
    rl[seg] = cs_rank_norm(ws.label[seg].astype(float), ws.day[seg])
    d = corr_by_day(pred[seg].astype(float), rl[seg], ws.day[seg], ws.dates)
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
    """Same feature processing as lgb_predict (infer processors; learn blocks also drop unlabeled rows and re-rank)."""
    day, ok = ws.day, np.isfinite(ws.label)
    rows = np.flatnonzero(mask)
    keep = ok[rows] if learn else np.ones(len(rows), bool)
    x = np.empty((int(keep.sum()), len(exprs)), dtype=np.float32)
    for j, e in enumerate(exprs):
        f = feature(np.asarray(ws.column(e))[rows], day[rows])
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


def _rank_ic(ws, pred: np.ndarray, mask: np.ndarray) -> float:
    """Mean daily Rank IC of ``pred`` over the rows in ``mask`` (same computation as Workspace.daily_ic)."""
    m = mask & np.isfinite(pred) & np.isfinite(ws.label)
    day = ws.day[m]
    g = pd.DataFrame({"a": pred[m].astype(float), "b": ws.label[m].astype(float)}).groupby(day)
    return float(corr_by_day(g["a"].rank().to_numpy(), g["b"].rank().to_numpy(), day, ws.dates).mean())


def _moments(ws, exprs: list[str], mask: np.ndarray, chunk_days: int = 250) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Centred second moments G = cov(x), b = cov(x, y) and the feature means of a learn block, accumulated over
    chunks of whole days so the full (rows x factors) matrix is never held in memory. Features are ranked within
    each day, so chunking by day gives the same features as one big block."""
    days = np.unique(ws.day[mask])
    k = len(exprs)
    xx, xy, sx = np.zeros((k, k)), np.zeros(k), np.zeros(k)
    sy, n = 0.0, 0
    for i in range(0, len(days), chunk_days):
        part = mask & (ws.day >= days[i]) & (ws.day <= days[min(i + chunk_days, len(days)) - 1])
        x, r = _block(ws, exprs, part, True)
        y = cs_rank_norm(ws.label[r].astype(float), ws.day[r]).astype(np.float64)
        xx += (x.T @ x).astype(np.float64)
        xy += x.T.astype(np.float64) @ y
        sx += x.sum(axis=0, dtype=np.float64)
        sy += y.sum()
        n += len(y)
        del x
    mu = sx / n
    return xx / n - np.outer(mu, mu), xy / n - mu * (sy / n), mu


def linear_rolling_predict(ws, lib: dict[str, str], model: str, embargo: int) -> tuple[np.ndarray, dict]:
    """Walk-forward Ridge / Lasso: per test year, fit on the training block, choose the penalty by Rank IC on the
    validation year, predict the test year (blocks as in ``rolling_masks``)."""
    exprs = list(lib.values())
    out = np.full(len(ws.day), np.nan)
    info = {}
    for yr, train, valid, test in rolling_masks(ws, embargo):
        G, b, mu = _moments(ws, exprs, train)          # chunked: a CSI 1000 training block does not fit in memory
        xv, rv = _block(ws, exprs, valid, False)
        grid = RIDGE_GRID if model == "ridge" else LASSO_GRID
        best, w_prev = None, None
        for a in grid:
            w = np.linalg.solve(G + a * np.eye(len(b)), b) if model == "ridge" else (w_prev := _lasso_cd(G, b, a, w_prev))
            pred = np.full(len(ws.day), np.nan)
            pred[rv] = (xv - mu.astype(np.float32)) @ w.astype(np.float32)
            ic = _rank_ic(ws, pred, valid)
            if best is None or ic > best[1]:
                best = (a, ic, w)
        del xv
        a, _, w = best
        xs, rs = _block(ws, exprs, test, False)
        out[rs] = (xs - mu.astype(np.float32)) @ w.astype(np.float32)
        info[yr] = {"penalty": a, "nonzero": int((np.abs(w) > 0).sum())}
    return out, info
