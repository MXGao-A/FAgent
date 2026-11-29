"""Evaluate factor libraries with QuantaAlpha's protocol (fagent.qa) and write results/lightgbm/results.json (results/linear/ for Ridge and Lasso).

    python -m fagent.report_qa --data ~/.qlib/qlib_data/cn_data_recent --tag ours --libs "QA Alpha158(20)" Alpha158
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from . import data
from .alpha158 import alpha158_full
from .pipeline import Workspace
from .qa import QA_ALPHA20, linear_predict, qa_evaluate, qa_predict
from .report_v3 import libraries
from .v3 import LOCKED_V3, SPLITS_V3


HORIZON = {"close1": "1d", "open5": "5d"}          # v5 label name -> runs/csi1000_<horizon>/


def all_libraries() -> dict[str, dict[str, str]]:
    libs = {"QA Alpha158(20)": QA_ALPHA20}
    libs.update(libraries())
    a158 = alpha158_full()
    for k, a in (("v4 LLM", "llm"), ("v4 Random", "random"), ("v4 GP", "gp")):
        p = Path(f"runs/csi300_1d/{a}/state.json")
        if p.exists():
            st = json.loads(p.read_text())
            libs[k] = st["library"]                                   # Alpha158(20) seeds + mined (QuantaAlpha's set-up)
            mined = {n: e for n, e in st["library"].items() if st["origin"][n] != "seed"}
            libs[f"Alpha158 + {k}"] = a158 | {n: e for n, e in mined.items() if n not in a158}
    snap = Path("runs/csi300_1d/llm/state_round11.json")              # QuantaAlpha-equal budget: 11 rounds x 30
    if snap.exists():
        st = json.loads(snap.read_text())
        libs["v4 LLM (round 11)"] = st["library"]
        mined = {n: e for n, e in st["library"].items() if st["origin"][n] != "seed"}
        libs["Alpha158 + v4 LLM (round 11)"] = a158 | {n: e for n, e in mined.items() if n not in a158}
    # v5: CSI 1000 (LLM 30 rounds x 30; GP 100 rounds x 200, also cut at 5 rounds = 1,000 candidates)
    for lab in ("close1", "open5"):
        for k, run in ((f"v5 LLM {lab}", f"runs/csi1000_{HORIZON[lab]}/llm"), (f"v5 GP {lab}", f"runs/csi1000_{HORIZON[lab]}/gp")):
            p = Path(run) / "state.json"
            if not p.exists():
                continue
            st = json.loads(p.read_text())
            lib = st["library"]
            libs[k] = lib
            libs[f"Alpha158 + {k}"] = a158 | {n: e for n, e in lib.items() if st["origin"][n] != "seed" and n not in a158}
            if "GP" in k:
                early = {n: e for n, e in lib.items() if st["origin"][n] == "seed" or int(st["origin"][n].split()[-1]) <= 5}
                libs[f"{k} (1000 cand.)"] = early
                libs[f"Alpha158 + {k} (1000 cand.)"] = a158 | {n: e for n, e in early.items() if st["origin"][n] != "seed" and n not in a158}
            snap = Path(run) / "state_round11.json"
            if snap.exists():
                st11 = json.loads(snap.read_text())
                libs[f"{k} (round 11)"] = st11["library"]
    return libs


def pred_path(out: Path, key: str, segment: str = "test") -> Path:
    """Predictions of one result key: <out>/preds/<md5 of key>.npz for the test period, <md5>_valid.npz for the
    validation year (the key is stored inside)."""
    return out / "preds" / (hashlib.md5(key.encode()).hexdigest()[:16] + ("" if segment == "test" else f"_{segment}") + ".npz")


def save_pred(out: Path, key: str, ws, pred: np.ndarray, segment: str = "test") -> Path:
    f = ws.to_frame(pred, segment)
    p = pred_path(out, key, segment)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.parent / f"{p.stem}.{os.getpid()}.tmp.npz"
    np.savez_compressed(tmp, key=key, score=f.to_numpy(np.float32),
                        dates=np.asarray(f.index.strftime("%Y-%m-%d"), dtype=str), stocks=np.asarray(f.columns, dtype=str))
    os.replace(tmp, p)
    return p


def load_pred(path: Path) -> tuple[str, pd.DataFrame]:
    z = np.load(path, allow_pickle=False)
    return str(z["key"]), pd.DataFrame(z["score"], index=pd.to_datetime(z["dates"]), columns=z["stocks"])


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--tag", required=True, help="name of the dataset in the results")
    ap.add_argument("--cache", default=None)
    ap.add_argument("--libs", nargs="*", default=None)
    ap.add_argument("--deal", default="open")
    ap.add_argument("--out", default="results/lightgbm")
    ap.add_argument("--seeds", nargs="*", type=int, default=[42])
    ap.add_argument("--pool", default="csi300")
    ap.add_argument("--start", default="2005-01-01")
    ap.add_argument("--label", default="close", help="close: close t+1 -> close t+1+h; open: open t+1 -> close t+h")
    ap.add_argument("--horizon", type=int, default=1)
    ap.add_argument("--every", type=int, default=1, help="rebalance every k days")
    ap.add_argument("--ndrop", type=int, default=5)
    ap.add_argument("--model", default="lgb", choices=["lgb", "ridge", "lasso"])
    ap.add_argument("--backfill-preds", action="store_true",
                    help="re-predict finished results whose saved test or validation prediction is missing")
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res = json.loads((out / "results.json").read_text()) if (out / "results.json").exists() else {}
    root = Path(args.data).expanduser()
    last = (root / "calendars" / "day.txt").read_text().split()[-1]
    splits = {k: v for k, v in SPLITS_V3.items() if v[0] <= last}
    splits = {k: (a, min(b, last)) for k, (a, b) in splits.items()}
    ws = Workspace(data.load_qlib(root, args.pool, start=args.start), splits, cache_dir=args.cache or f".cache/qa_{args.tag}_{args.pool}",
                   threads=2, horizon=args.horizon, locked=LOCKED_V3, label=args.label)
    setting = "" if (args.pool, args.label, args.horizon, args.every, args.ndrop) == ("csi300", "close", 1, 1, 5) else \
        f"|{args.pool}|{args.label}{args.horizon}|every{args.every}|drop{args.ndrop}"
    for name, lib in all_libraries().items():
        if args.libs and name not in args.libs:
            continue
        for seed in (args.seeds if args.model == "lgb" else [42]):     # linear models are deterministic
            key = f"{args.tag}|{name}|{args.deal}" + setting + ("" if seed == 42 else f"|seed{seed}") + \
                ("" if args.model == "lgb" else f"|{args.model}")
            done = key in res and "IC_ranklabel" in res[key]["test"]
            if done and (not args.backfill_preds or (pred_path(out, key).exists() and pred_path(out, key, "valid").exists())):
                continue
            if args.model == "lgb":
                pred, it = qa_predict(ws, lib, params=dict(seed=seed))
            else:
                pred, it = linear_predict(ws, lib, args.model)
            ws.unlocked.add("test")                      # this is the final report: the test period is read here
            save_pred(out, key, ws, pred)
            save_pred(out, key, ws, pred, "valid")
            if done:                                     # backfill of the predictions only; the metrics are unchanged
                print(key, "prediction saved", flush=True)
                continue
            m = qa_evaluate(ws, pred, "test", args.deal, every=args.every, n_drop=args.ndrop)
            res[key] = {"n_factors": len(lib), "best_iteration": it, "valid": ws.ic(pred, "valid"), "test": m}
            # merge with the file as it is now (several evaluations may run at once), then write atomically
            cur = json.loads((out / "results.json").read_text()) if (out / "results.json").exists() else {}
            cur[key] = res[key]
            tmp = out / f"results.json.{os.getpid()}"
            tmp.write_text(json.dumps(cur, indent=1, default=float))
            os.replace(tmp, out / "results.json")
            print(key, len(lib), "iter", it, "test IC %.4f RankIC %.4f ARR %.4f IR %.3f MDD %.3f" %
                  (m["IC"], m["RankIC"], m["ARR"], m["IR"], m["MDD"]), flush=True)


if __name__ == "__main__":
    main()
