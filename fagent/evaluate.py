"""Final evaluation: every factor library, fitted on 2016-2020, early-stopped on 2021, tested on 2022-2025.

This is the only code that unlocks the test period. Each result is stored in results/metrics.json under a key

    <data>|<pool>|<horizon>|<library>|<model>[|seed<n>]       e.g.  local|csi1000|1d|Alpha158 + LLM|lgb|seed3

and the predictions of the validation year and the test period are saved in results/preds/ (git-ignored), so the
portfolio analyses (fagent.analysis) never need to retrain.

    python -m fagent evaluate --pool csi1000 --horizon 1d --libs Alpha158 "Alpha158 + LLM" --seeds 42 0 1 2 3
    python -m fagent evaluate --pool csi300 --horizon 5d --model ridge
    python -m fagent evaluate --pool csi1000 --horizon 1d --model lgb_rolling --libs "Alpha158 + LLM"   # walk-forward
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

from . import config
from .factor_sets import ALPHA158_20, alpha158_full
from .model import evaluate_prediction, lgb_predict, lgb_rolling_predict, linear_predict, linear_rolling_predict
from .workspace import make_workspace

RESULTS = Path("results")
METRICS = RESULTS / "metrics.json"
PREDS = RESULTS / "preds"
SEEDS = (42, 0, 1, 2, 3)
DATA_SOURCES = {"local": config.DATA_DIR,                                  # QuantaAlpha's own CSI 300 data, for the replication row
                "quantaalpha": Path(os.environ.get("FAGENT_QA_DATA", "~/.qlib/qlib_data/cn_data_quantaalpha")).expanduser()}


# --------------------------------------------------------------------------- libraries
def _arm_library(path: Path, max_round: int | None = None, snapshot: str = "state.json") -> dict[str, str] | None:
    p = path / snapshot
    if not p.exists():
        return None
    st = json.loads(p.read_text())
    lib = st["library"]
    if max_round is not None:
        lib = {n: e for n, e in lib.items() if st["origin"][n] == "seed" or int(st["origin"][n].split()[-1]) <= max_round}
    return lib


def _mined(lib: dict[str, str]) -> dict[str, str]:
    return {n: e for n, e in lib.items() if n not in ALPHA158_20}


def libraries(pool: str, horizon: str, runs: Path = Path("runs")) -> dict[str, dict[str, str]]:
    """Every library evaluated for a universe and a horizon, name -> {factor name: expression}.

    LLM / Random / GP are the searched libraries (QuantaAlpha's 20 seeds plus the factors that arm accepted);
    "Alpha158 + X" adds X's mined factors to Alpha158. On CSI 300 all searches used the 1-day label, and their
    libraries are evaluated on both horizons. On CSI 1000 each horizon has its own searches; the GP library is
    cut at 5 rounds (1,000 candidates), the budget that matches the LLM's 900. "(round 11)" is the LLM library after
    11 rounds, QuantaAlpha's budget.
    """
    a158 = alpha158_full()
    libs = {"QuantaAlpha seeds": dict(ALPHA158_20), "Alpha158": a158}

    def add(name: str, lib: dict[str, str] | None) -> None:
        if lib is None:
            return
        libs[name] = lib
        libs[f"Alpha158 + {name}"] = a158 | {n: e for n, e in _mined(lib).items() if n not in a158}

    if pool == "csi300":
        base = runs / "csi300_1d"
        add("LLM", _arm_library(base / "llm"))
        add("Random", _arm_library(base / "random"))
        add("GP", _arm_library(base / "gp"))
        add("LLM (round 11)", _arm_library(base / "llm", snapshot="state_round11.json"))
        for arm in ("LLM", "Random", "GP"):                 # marginal-value rule (fagent.marginal)
            add(f"{arm} (marginal)", _arm_library(base / arm.lower(), snapshot="state_marginal.json"))
            add(f"{arm} (marginal, strict)", _arm_library(base / arm.lower(), snapshot="state_marginal_strict.json"))
    else:
        for h in config.HORIZONS:
            base = runs / f"{pool}_{h}"
            tag = "" if h == horizon else f" (mined on {h})"
            add(f"LLM{tag}", _arm_library(base / "llm"))
            add(f"GP{tag}", _arm_library(base / "gp", max_round=5))
            if h == horizon:
                add("LLM (round 11)", _arm_library(base / "llm", snapshot="state_round11.json"))
                for arm in ("LLM", "GP"):                   # marginal-value rule; GP already cut at 5 rounds
                    add(f"{arm} (marginal)", _arm_library(base / arm.lower(), snapshot="state_marginal.json"))
                    add(f"{arm} (marginal, strict)", _arm_library(base / arm.lower(), snapshot="state_marginal_strict.json"))
    return libs


# --------------------------------------------------------------------------- keys and stored predictions
def result_key(data: str, pool: str, horizon: str, library: str, model: str, seed: int | None = None) -> str:
    return f"{data}|{pool}|{horizon}|{library}|{model}" + (f"|seed{seed}" if model.startswith("lgb") else "")


def parse_key(key: str) -> dict:
    data, pool, horizon, library, model, *rest = key.split("|")
    return {"data": data, "pool": pool, "horizon": horizon, "library": library, "model": model,
            "seed": int(rest[0][4:]) if rest else None}


def pred_path(key: str, segment: str = "test", root: Path = PREDS) -> Path:
    """<root>/<md5 of key>.npz for the test period, <md5>_valid.npz for the validation year."""
    return root / (hashlib.md5(key.encode()).hexdigest()[:16] + ("" if segment == "test" else f"_{segment}") + ".npz")


def save_pred(key: str, ws, pred: np.ndarray, segment: str = "test", root: Path = PREDS) -> Path:
    f = ws.to_frame(pred, segment)
    p = pred_path(key, segment, root)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.parent / f"{p.stem}.{os.getpid()}.tmp.npz"
    np.savez_compressed(tmp, key=key, score=f.to_numpy(np.float32),
                        dates=np.asarray(f.index.strftime("%Y-%m-%d"), dtype=str), stocks=np.asarray(f.columns, dtype=str))
    os.replace(tmp, p)
    return p


def load_pred(path: Path) -> tuple[str, pd.DataFrame]:
    z = np.load(path, allow_pickle=False)
    return str(z["key"]), pd.DataFrame(z["score"], index=pd.to_datetime(z["dates"]), columns=z["stocks"])


def load_metrics(path: Path = METRICS) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def store_metrics(key: str, value: dict, path: Path = METRICS) -> None:
    """Merge one result into the file as it is now (several evaluations may run at once), atomically."""
    cur = load_metrics(path)
    cur[key] = value
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f"{path.name}.{os.getpid()}"
    tmp.write_text(json.dumps(cur, indent=1, default=float))
    os.replace(tmp, path)


# --------------------------------------------------------------------------- one evaluation
def evaluate_library(ws, lib: dict[str, str], horizon: config.Horizon, model: str = "lgb", seed: int = 42) -> tuple[np.ndarray, dict]:
    """Fit, predict validation and test, and compute the test metrics (unlocks the test period)."""
    ws.unlock("test")
    if model == "lgb_rolling":                  # walk-forward: one model per test year, embargo between blocks
        pred, it = lgb_rolling_predict(ws, lib, embargo=horizon.days + 1, params=dict(seed=seed))
        valid = None
    elif model in ("ridge_rolling", "lasso_rolling"):
        pred, it = linear_rolling_predict(ws, lib, model.split("_")[0], embargo=horizon.days + 1)
        valid = None
    else:
        if model == "lgb":
            pred, it = lgb_predict(ws, lib, params=dict(seed=seed))
        else:
            pred, it = linear_predict(ws, lib, model)
        valid = ws.ic(pred, "valid")
    m = evaluate_prediction(ws, pred, "test", "open", every=horizon.every, n_drop=horizon.n_drop)
    return pred, {"n_factors": len(lib), "best_iteration": it, "valid": valid, "test": m}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent evaluate")
    ap.add_argument("--pool", default="csi300", choices=sorted(config.POOL_START))
    ap.add_argument("--horizon", default="1d", choices=sorted(config.HORIZONS))
    ap.add_argument("--libs", nargs="*", default=None, help="default: every library")
    ap.add_argument("--model", default="lgb", choices=["lgb", "lgb_rolling", "ridge", "lasso", "ridge_rolling", "lasso_rolling"])
    ap.add_argument("--seeds", nargs="*", type=int, default=list(SEEDS))
    ap.add_argument("--data", default="local", choices=sorted(DATA_SOURCES))
    ap.add_argument("--redo", action="store_true", help="recompute results that already exist")
    args = ap.parse_args(argv)
    hz = config.HORIZONS[args.horizon]
    start = config.POOL_START[args.pool]
    cache = config.cache_dir(args.pool, start) if args.data == "local" else Path(".cache") / f"factors_{args.data}_{args.pool}"
    ws = make_workspace(args.pool, hz, DATA_SOURCES[args.data], cache=cache)
    done = load_metrics()
    for name, lib in libraries(args.pool, args.horizon).items():
        if args.libs and name not in args.libs:
            continue
        for seed in (args.seeds if args.model.startswith("lgb") else [None]):
            key = result_key(args.data, args.pool, args.horizon, name, args.model, seed)
            if key in done and not args.redo:
                continue
            pred, res = evaluate_library(ws, lib, hz, args.model, seed if seed is not None else 42)
            save_pred(key, ws, pred)
            if not args.model.endswith("_rolling"):
                save_pred(key, ws, pred, "valid")
            store_metrics(key, res)
            m = res["test"]
            print(f"{key}  factors={len(lib)}  test Rank IC {m['RankIC']:.4f}  excess {m['ARR']:.2%}/yr  IR {m['IR']:.2f}",
                  flush=True)


if __name__ == "__main__":
    main()
