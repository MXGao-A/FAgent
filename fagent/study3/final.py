"""Study 3: the one evaluation of the test period.

    python -m fagent study3-final --run runs3/csi300_1d

For each library (Alpha158; Alpha158 + the final library) and seed: the number of rounds is found by early stopping
on 2021 with training on 2016-2020; the model is then trained on 2016-2021 with that many rounds and predicts
2022-2025. Refused before the search has stopped and when the test period has already been evaluated.

Portfolios: the top-50 TopkDropout of studies 1 and 2 ("topk_dropout"), and for multi-day labels the overlapping
portfolios of fagent.backtest.overlapping_topk ("overlap": one fifth of the capital rebalanced each day to the
equal-weighted top 50, every name held exactly the label's horizon). For a multi-day label "overlap" is the primary
result; this was fixed before the test evaluation of CSI 300 5-day. A concentrated variant, the same overlapping
portfolios with only the top 5 ("overlap_top5"), is reported as a secondary result; it was added before the test
evaluation of either 5-day setting, and no other portfolio size is evaluated.

Models: "static" (one model trained on 2016-2021, as for CSI 300 1-day) and "rolling" (retrained every test year on
all data up to the year before, the factor library unchanged). For the 5-day settings "rolling" + "overlap" is the
primary result; both were fixed before their test evaluation. "tuned" is the rolling model with LightGBM's
hyper-parameters chosen each year on the previous year (TUNE_GRID, highest validation Rank IC); requested after the
CSI 300 1-day test and added before either 5-day test, it is reported as a third model, not as the primary one.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from ..analysis.significance import newey_west, p_value
from ..backtest import overlapping_topk, summarize
from ..factor_sets import alpha158_full
from ..model import evaluate_prediction, lgb_fit_predict
from ..study2.final import daily
from ..study2.setup import embargoed
from .setup import YEARS, final_workspace

SEEDS = (42, 0, 1, 2, 3)

# Hyper-parameter grid for the tuned walk-forward model: 12 configurations drawn once (numpy seed 0) around the
# study's defaults. Fixed before any 5-day test evaluation.
_rng = np.random.default_rng(0)
TUNE_GRID = [{"learning_rate": float(_rng.choice([0.05, 0.1])), "num_leaves": int(_rng.choice([31, 63, 127, 210])),
              "max_depth": int(_rng.choice([6, 8, -1])), "min_child_samples": int(_rng.choice([50, 100, 300, 1000])),
              "colsample_bytree": float(_rng.choice([0.5, 0.7, 0.9])), "subsample": float(_rng.choice([0.6, 0.8, 1.0])),
              "lambda_l1": float(_rng.choice([0.0, 10.0, 200.0])), "lambda_l2": float(_rng.choice([0.0, 100.0, 600.0]))}
             for _ in range(11)] + [{}]                     # the last entry is the study's default configuration


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent study3-final")
    ap.add_argument("--run", required=True)
    args = ap.parse_args(argv)
    run = Path(args.run)
    st = json.loads((run / "state.json").read_text())
    out_path = run / "final.json"
    if not st["done"]:
        raise SystemExit("the search has not stopped")
    if out_path.exists():
        raise SystemExit("the test period has already been evaluated")
    hz = config.HORIZONS[st["horizon"]]
    ws = final_workspace(st["pool"], hz)
    gap = hz.days + 1
    seg = ws.segment
    early_train = embargoed(ws, np.logical_or.reduce([seg[y] for y in YEARS[:-1]]), gap)
    early_valid = embargoed(ws, seg[YEARS[-1]], gap)
    train = embargoed(ws, seg["train"], gap)
    ws.unlock("test")
    libs = {"Alpha158": alpha158_full(), "Alpha158 + study 3": alpha158_full() | st["final_library"]}
    dates = ws.dates[ws.day]
    test_years = sorted(set(dates[seg["test"]].year))

    def block(first: str, last_year: int) -> np.ndarray:
        return embargoed(ws, (dates >= pd.Timestamp(first)) & (dates <= pd.Timestamp(f"{last_year}-12-31")), gap)

    def valid_mask(y: int) -> np.ndarray:
        return embargoed(ws, np.asarray(dates.year == y - 1), gap)

    def tuned(name: str, lib: dict, y: int) -> dict:
        """Hyper-parameters for test year Y: the TUNE_GRID configuration with the highest Rank IC on year Y-1, trained on
        2016..Y-2 (seed 42). Chosen once per library and year, then used for every seed."""
        key = (name, y)
        if key not in tune_cache:
            best = None
            for i, cfg in enumerate(TUNE_GRID):
                p, it = lgb_fit_predict(ws, lib, block("2016-01-01", y - 2), valid_mask(y), [valid_mask(y)],
                                        params=dict(cfg, seed=42))
                ic = float(ws.daily_ic(p, "train" if y - 1 <= 2021 else "test", rank=True)
                           .loc[str(y - 1)].mean())
                if best is None or ic > best[0]:
                    best = (ic, i)
            tune_cache[key] = {"config": best[1], "valid_rank_ic": round(best[0], 4)}
            print(f"  tuned {name} {y}: config {best[1]} {TUNE_GRID[best[1]]} valid Rank IC {best[0]:.4f}", flush=True)
        return TUNE_GRID[tune_cache[key]["config"]]

    def rolling(name: str, lib: dict, seed: int, tune: bool) -> np.ndarray:
        """Walk-forward: for each test year Y, rounds from early stopping on Y-1 (trained 2016..Y-2), then trained on
        2016..Y-1 and predicting Y; with ``tune`` the hyper-parameters are chosen on Y-1 too. The factor library stays
        the one mined on 2016-2021."""
        pred = np.full(len(ws.day), np.nan)
        for y in test_years:
            cfg = tuned(name, lib, y) if tune else {}
            _, it = lgb_fit_predict(ws, lib, block("2016-01-01", y - 2), valid_mask(y), [], params=dict(cfg, seed=seed))
            hold = seg["test"] & np.asarray(dates.year == y)
            p, _ = lgb_fit_predict(ws, lib, block("2016-01-01", y - 1), None, [hold],
                                   params=dict(cfg, seed=seed, num_boost_round=max(it, 10)))
            pred[hold] = p[hold]
        return pred

    def portfolios(pred: np.ndarray) -> tuple[dict, pd.DataFrame]:
        out = {"topk_dropout": evaluate_prediction(ws, pred, "test", "open", every=hz.every, n_drop=hz.n_drop)}
        dd = daily(ws, pred, "test", hz)
        if hz.days > 1:
            frame = ws.to_frame(pred, "test")
            for k, tag in ((50, "overlap"), (5, "overlap_top5")):
                rep = overlapping_topk(frame, ws.panel, topk=k, hold=hz.days, deal="open")
                out[tag] = summarize(rep) | {"turnover": float(rep["turnover"].mean())}
                dd[f"excess_{tag}"] = rep["return"] - rep["bench"] - rep["cost"]
        return out, dd

    import pickle
    part_path = run / "final_partial.pkl"            # resumable: one (library, seed) at a time; the same single evaluation
    res, series, tune_cache = pickle.loads(part_path.read_bytes()) if part_path.exists() else ({}, {}, {})
    for name, lib in libs.items():
        for seed in SEEDS:
            if f"{name}|seed{seed}" in res:
                continue
            _, it = lgb_fit_predict(ws, lib, early_train, early_valid, [], params=dict(seed=seed))
            static, _ = lgb_fit_predict(ws, lib, train, None, [seg["test"]], params=dict(seed=seed, num_boost_round=max(it, 10)))
            r = {"n_factors": len(lib), "rounds": it}
            for mode, pred in (("static", static), ("rolling", rolling(name, lib, seed, False)),
                               ("tuned", rolling(name, lib, seed, True))):
                r[mode], dd = portfolios(pred)
                series.setdefault((mode, name), []).append(dd)
                line = "  ".join(f"{t} {v['ARR']:.2%}/IR {v['IR']:.2f}" for t, v in r[mode].items())
                print(f"{name:20s} seed {seed} {mode:7s}: Rank IC {r[mode]['topk_dropout']['RankIC']:.4f}  {line}", flush=True)
            res[f"{name}|seed{seed}"] = r
            part_path.write_bytes(pickle.dumps((res, series, tune_cache)))
    summary, tests = {}, {}
    for mode in ("static", "rolling", "tuned"):
        for name in libs:
            runs = [res[f"{name}|seed{s}"][mode] for s in SEEDS]
            d = {"RankIC": round(float(np.mean([x["topk_dropout"]["RankIC"] for x in runs])), 4),
                 "IC_ranklabel": round(float(np.mean([x["topk_dropout"]["IC_ranklabel"] for x in runs])), 4)}
            for tag in runs[0]:
                d[tag] = {k: round(float(np.mean([x[tag][k] for x in runs])), 4) for k in ("ARR", "IR", "MDD")} | \
                         {"ARR_std": round(float(np.std([x[tag]["ARR"] for x in runs])), 4)}
            summary[f"{mode}|{name}"] = d
        a = {k[1]: pd.concat(v).groupby(level=0).mean() for k, v in series.items() if k[0] == mode}
        diff = a["Alpha158 + study 3"] - a["Alpha158"]
        for col in diff.columns:
            mu, t, n = newey_west(diff[col])
            tests[f"{mode}|{col}"] = {"difference": round(mu * (1.0 if col == "rank_ic" else 238.0), 5), "t": round(t, 2),
                                      "p": round(p_value(t), 4), "days": n}
        pd.concat(a, axis=1).to_csv(run / f"test_daily_{mode}.csv")
    out_path.write_text(json.dumps({"test": {"summary": summary, "paired_tests": tests, "runs": res,
                                             "tuning": {f"{k[0]}|{k[1]}": v for k, v in tune_cache.items()}}},
                                   indent=1, default=float))
    print(json.dumps({"summary": summary, "paired_tests": tests}, indent=1))


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    main()
