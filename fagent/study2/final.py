"""Study 2, step 7: validation, then the one evaluation of the test period.

    python -m fagent study2-final --run runs2/csi300_1d            validation 2020-2021 only
    python -m fagent study2-final --run runs2/csi300_1d --test     the test period, once

Both libraries (Alpha158, and Alpha158 + the final library of the search: the factors accepted up to the round
with the best mining-period model IC) are trained on 2016-2019 and early-stopped on
2020-2021, with the last ``days + 1`` trading days of each block left out of fitting; five LightGBM seeds. The test
run is refused before the search has stopped, before validation has been run, and when it has already been run, so
the number reported is the first and only one.

Writes <run>/final.json: per library and seed the validation and (after --test) test metrics, and the daily series
of the test period (seed mean) with paired Newey-West tests of the difference.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .. import config
from ..analysis.significance import newey_west, p_value
from ..backtest import topk_dropout
from ..factor_sets import alpha158_full
from ..model import evaluate_prediction, lgb_fit_predict
from .setup import embargoed, final_workspace

SEEDS = (42, 0, 1, 2, 3)


def daily(ws, pred: np.ndarray, segment: str, hz) -> pd.DataFrame:
    """Daily Rank IC and daily excess return after costs of the top-50 portfolio."""
    ric = ws.daily_ic(pred, segment, rank=True)
    rep = topk_dropout(ws.to_frame(pred, segment), ws.panel, topk=50, n_drop=hz.n_drop, deal="open", every=hz.every)
    ex = rep["return"] - rep["bench"] - rep["cost"]
    return pd.DataFrame({"rank_ic": ric, "excess": ex})


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent study2-final")
    ap.add_argument("--run", required=True)
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args(argv)
    run = Path(args.run)
    st = json.loads((run / "state.json").read_text())
    out_path = run / "final.json"
    out = json.loads(out_path.read_text()) if out_path.exists() else {}
    if args.test:
        if not st["done"]:
            raise SystemExit("the search has not stopped")
        if "valid" not in out:
            raise SystemExit("run validation first")
        if "test" in out:
            raise SystemExit("the test period has already been evaluated")
    hz = config.HORIZONS[st["horizon"]]
    ws = final_workspace(st["pool"], hz)
    gap = hz.days + 1
    train, valid = embargoed(ws, ws.segment["train"], gap), embargoed(ws, ws.segment["valid"], gap)
    libs = {"Alpha158": alpha158_full(), "Alpha158 + study 2": alpha158_full() | st["final_library"]}
    segs = [ws.segment["valid"]] + ([ws.segment["test"]] if args.test else [])
    if args.test:
        ws.unlock("test")
    res, series = {}, {}
    for name, lib in libs.items():
        for seed in SEEDS:
            pred, it = lgb_fit_predict(ws, lib, train, valid, segs, params=dict(seed=seed))
            r = {"n_factors": len(lib), "best_iteration": it,
                 "valid": evaluate_prediction(ws, pred, "valid", "open", every=hz.every, n_drop=hz.n_drop)}
            if args.test:
                r["test"] = evaluate_prediction(ws, pred, "test", "open", every=hz.every, n_drop=hz.n_drop)
                series.setdefault(name, []).append(daily(ws, pred, "test", hz))
            res[f"{name}|seed{seed}"] = r
            seg = "test" if args.test else "valid"
            print(f"{name:20s} seed {seed}: {seg} Rank IC {r[seg]['RankIC']:.4f}  excess {r[seg]['ARR']:.2%}  "
                  f"IR {r[seg]['IR']:.2f}", flush=True)
    key = "test" if args.test else "valid"
    summary = {}
    for name in libs:
        v = [res[f"{name}|seed{s}"][key] for s in SEEDS]
        summary[name] = {m: round(float(np.mean([x[m] for x in v])), 4) for m in ("RankIC", "IC_ranklabel", "ARR", "IR", "MDD")} | \
                        {"ARR_std": round(float(np.std([x["ARR"] for x in v])), 4)}
    out[key] = {"summary": summary, "runs": res}
    if args.test:
        a = {k: pd.concat(v).groupby(level=0).mean() for k, v in series.items()}
        d = a["Alpha158 + study 2"] - a["Alpha158"]
        tests = {}
        for col, scale in (("rank_ic", 1.0), ("excess", 238.0)):
            m, t, n = newey_west(d[col])
            tests[col] = {"difference": round(m * scale, 5), "t": round(t, 2), "p": round(p_value(t), 4), "days": n}
        out["test"]["paired_tests"] = tests
        pd.concat({k: v for k, v in a.items()}, axis=1).to_csv(run / "test_daily.csv")
    out_path.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({key: summary} | ({"paired_tests": out["test"]["paired_tests"]} if args.test else {}), indent=1))


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    main()
