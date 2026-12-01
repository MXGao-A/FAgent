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
    res, series = {}, {}
    for name, lib in libs.items():
        for seed in SEEDS:
            _, it = lgb_fit_predict(ws, lib, early_train, early_valid, [], params=dict(seed=seed))
            pred, _ = lgb_fit_predict(ws, lib, train, None, [seg["test"]],
                                      params=dict(seed=seed, num_boost_round=max(it, 10)))
            m = evaluate_prediction(ws, pred, "test", "open", every=hz.every, n_drop=hz.n_drop)
            res[f"{name}|seed{seed}"] = {"n_factors": len(lib), "rounds": it, "test": m}
            dd = daily(ws, pred, "test", hz)
            if hz.days > 1:
                frame = ws.to_frame(pred, "test")
                for k, tag in ((50, "overlap"), (5, "overlap_top5")):
                    rep = overlapping_topk(frame, ws.panel, topk=k, hold=hz.days, deal="open")
                    res[f"{name}|seed{seed}"][f"test_{tag}"] = summarize(rep) | {"turnover": float(rep["turnover"].mean())}
                    dd[f"excess_{tag}"] = rep["return"] - rep["bench"] - rep["cost"]
                    print(f"{'':20s}         {tag}: excess {summarize(rep)['ARR']:.2%}  IR {summarize(rep)['IR']:.2f}  "
                          f"MDD {summarize(rep)['MDD']:.2%}")
            series.setdefault(name, []).append(dd)
            print(f"{name:20s} seed {seed}: rounds {it}, test Rank IC {m['RankIC']:.4f}  excess {m['ARR']:.2%}  "
                  f"IR {m['IR']:.2f}", flush=True)
    summary = {}
    for name in libs:
        v = [res[f"{name}|seed{s}"]["test"] for s in SEEDS]
        summary[name] = {k: round(float(np.mean([x[k] for x in v])), 4) for k in ("RankIC", "IC_ranklabel", "ARR", "IR", "MDD")} | \
                        {"ARR_std": round(float(np.std([x["ARR"] for x in v])), 4)}
        if hz.days > 1:
            for tag in ("overlap", "overlap_top5"):
                o = [res[f"{name}|seed{s}"][f"test_{tag}"] for s in SEEDS]
                summary[name][tag] = {k: round(float(np.mean([x[k] for x in o])), 4) for k in ("ARR", "IR", "MDD", "turnover")} | \
                                     {"ARR_std": round(float(np.std([x["ARR"] for x in o])), 4)}
    a = {k: pd.concat(v).groupby(level=0).mean() for k, v in series.items()}
    d = a["Alpha158 + study 3"] - a["Alpha158"]
    tests = {}
    for col, scale in (("rank_ic", 1.0), ("excess", 238.0)) + ((("excess_overlap", 238.0), ("excess_overlap_top5", 238.0)) if hz.days > 1 else ()):
        mu, t, n = newey_west(d[col])
        tests[col] = {"difference": round(mu * scale, 5), "t": round(t, 2), "p": round(p_value(t), 4), "days": n}
    out_path.write_text(json.dumps({"test": {"summary": summary, "paired_tests": tests, "runs": res}}, indent=1, default=float))
    pd.concat(a, axis=1).to_csv(run / "test_daily.csv")
    print(json.dumps({"summary": summary, "paired_tests": tests}, indent=1))


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    main()
