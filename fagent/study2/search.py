"""Study 2 search: one round = read the LLM's hypotheses, accept what the model is missing, tune, retrain, diagnose.

    python -m fagent study2 init    --pool csi300 --horizon 1d      ->  runs2/csi300_1d/, prompt of round 1
    python -m fagent study2 respond --run runs2/csi300_1d --file reply.txt
    python -m fagent study2 status  --run runs2/csi300_1d

On disk: state.json (library, where each factor came from, per-round numbers, stop state), ledger.jsonl (every
candidate with its residual IC and status), prompts/round_NN.md, responses/round_NN.txt, diagnostics/round_NN.json.
Statuses: invalid, too_complex, unoriginal, empty, inconsistent (residual IC fails the rule), absorbed (failed once
stronger candidates of the same round were removed), redundant (correlation >= MAX_CORR with an accepted factor),
accepted.
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

import numpy as np

from .. import config, dsl
from ..config import RULES
from ..factor_sets import alpha158_full
from . import diagnostics, prompt
from .refine import degenerate, tune
from .residual import Unexplained, choose_rounds, verdict
from .setup import MAX_CORR, MAX_ROUNDS, MIN_RESIDUAL_IC, STOP_AFTER, mining_workspace

RUNS = Path("runs2")


def _load(run: Path) -> tuple[dict, list[dict]]:
    st = json.loads((run / "state.json").read_text())
    led = [json.loads(l) for l in (run / "ledger.jsonl").read_text().splitlines() if l.strip()] \
        if (run / "ledger.jsonl").exists() else []
    return st, led


def _save(run: Path, st: dict) -> None:
    (run / "state.json").write_text(json.dumps(st, indent=1, default=float))


def _setup(st: dict):
    hz = config.HORIZONS[st["horizon"]]
    ws = mining_workspace(st["pool"], hz)
    return hz, ws


def _model_lib(st: dict) -> dict[str, str]:
    return alpha158_full() | st["library"]


def _write_prompt(run: Path, st: dict, led: list[dict], un, hz) -> None:
    t = diagnostics.tables(un)
    n = len(st["rounds"]) + 1
    (run / "diagnostics").mkdir(exist_ok=True)
    (run / "diagnostics" / f"round_{n:02d}.json").write_text(json.dumps(t, indent=1, default=float))
    text = prompt.build(st, led, diagnostics.render(t), hz.describe(), config.POOL_NAME[st["pool"]])
    (run / "prompts").mkdir(exist_ok=True)
    (run / "prompts" / f"round_{n:02d}.md").write_text(text)


def init(pool: str, horizon: str, run: Path) -> None:
    if (run / "state.json").exists():
        raise SystemExit(f"{run} exists")
    run.mkdir(parents=True)
    st = {"pool": pool, "horizon": horizon, "library": {}, "info": {}, "rounds": [], "empty_streak": 0,
          "done": False, "rules": {"min_residual_ic": MIN_RESIDUAL_IC, "max_corr": MAX_CORR, "stop_after": STOP_AFTER,
                                   "max_rounds": MAX_ROUNDS}}
    hz, ws = _setup(st)
    t0 = time.time()
    st["lgb_rounds"] = choose_rounds(ws, _model_lib(st), hz.days + 1)
    un = Unexplained(ws, _model_lib(st), st["lgb_rounds"], hz.days + 1)
    st["model_ic"] = [un.model_ic]
    _save(run, st)
    _write_prompt(run, st, [], un, hz)
    print(f"{run}: LightGBM rounds {st['lgb_rounds']}, model Rank IC by year {un.model_ic} ({time.time() - t0:.0f}s)")


def _check(expr: str, nodes: dict[str, dsl.Node], ws) -> tuple[dict, np.ndarray | None]:
    """Validity checks of one formula; returns (record, column or None)."""
    r = {"expression": expr}
    try:
        node = dsl.parse(expr)
    except dsl.DSLError as e:
        return r | {"status": "invalid", "reason": str(e)}, None
    r["expression"] = expr = dsl.to_string(node)
    if dsl.max_lookback(node) > RULES.max_lookback:
        return r | {"status": "invalid", "reason": f"look-back {dsl.max_lookback(node)} days"}, None
    if degenerate(node):
        return r | {"status": "invalid", "reason": "compares a sub-formula with itself"}, None
    if dsl.size(node) > RULES.max_size or dsl.depth(node) > RULES.max_depth:
        return r | {"status": "too_complex", "reason": f"size {dsl.size(node)} / depth {dsl.depth(node)}"}, None
    if nodes:
        name, sim = max(((n, dsl.similarity(node, v)) for n, v in nodes.items()), key=lambda kv: kv[1])
        if sim >= RULES.max_struct_sim:
            return r | {"status": "unoriginal", "reason": f"structural similarity {sim:.2f} with {name}"}, None
    try:
        col = np.asarray(ws.column(expr), dtype=float)
    except Exception as e:
        return r | {"status": "invalid", "reason": f"{type(e).__name__}: {e}"}, None
    tr = ws.segment["train"]
    if np.isnan(col[tr]).mean() > 0.5 or not np.nanstd(col[tr]) > 0:
        return r | {"status": "empty", "reason": "constant or mostly missing"}, None
    return r, col


def update_best(st: dict) -> bool:
    """Track the round whose library gives the highest mean out-of-sample model Rank IC over the mining years
    (model_ic[i] belongs to the library after round i; index 0 is Alpha158 alone). The final library is that round's
    snapshot: factors accepted later did not make the model better on the mining data. Returns True when the last
    STOP_AFTER rounds did not raise the best."""
    means = [float(np.mean(list(m.values()))) for m in st["model_ic"]]
    best = int(np.argmax(means))
    st["best"] = {"round": best, "mean_model_ic": round(means[best], 4)}
    st["final_library"] = {k: v for k, v in st["library"].items() if st["info"][k]["round"] <= best}
    return len(means) - 1 - best >= STOP_AFTER


def _pooled_corr(a: np.ndarray, b: np.ndarray) -> float:
    return float(a @ b / max(np.sqrt((a @ a) * (b @ b)), 1e-12))


def respond(run: Path, reply_file: Path) -> None:
    st, led = _load(run)
    if st["done"]:
        raise SystemExit("search already stopped")
    n = len(st["rounds"]) + 1
    text = reply_file.read_text()
    hyps = prompt.parse_reply(text)
    (run / "responses").mkdir(exist_ok=True)
    shutil.copy(reply_file, run / "responses" / f"round_{n:02d}.txt")
    hz, ws = _setup(st)
    ws.persist = False
    t0 = time.time()
    un = Unexplained(ws, _model_lib(st), st["lgb_rounds"], hz.days + 1)
    nodes = {k: dsl.parse(v) for k, v in _model_lib(st).items()}
    recs, cand = [], []
    for h in hyps:
        for f in h.get("factors", [])[:4]:
            r, col = _check(str(f.get("expression", "")), nodes, ws)
            r |= {"round": n, "hypothesis": h.get("id", "H?"), "name": f.get("name", ""),
                  "mechanism": h.get("mechanism", ""), "addresses": h.get("addresses", "")}
            if col is not None:
                z = un.z(col)
                r["residual_ic"] = un.residual_ic(z)
                ok, mean = verdict(r["residual_ic"], MIN_RESIDUAL_IC)
                r["status"] = "pending" if ok else "inconsistent"
                if ok:
                    cand.append((abs(mean), len(recs), z))
            recs.append(r)
    accepted_z = [un.z(np.asarray(ws.column(e), dtype=float)) for e in st["library"].values()]
    for _, i, z in sorted(cand, key=lambda c: -c[0]):
        r = recs[i]
        ic = un.residual_ic(z)
        ok, _ = verdict(ic, MIN_RESIDUAL_IC)
        if not ok:
            recs[i] |= {"status": "absorbed", "residual_ic_after": ic}
            continue
        t = tune(un, r["expression"], MIN_RESIDUAL_IC, seed=n * 100 + i)
        expr = t["expression"]
        if expr != r["expression"]:
            z = un.z(np.asarray(ws.column(expr), dtype=float))
            r["tuned_to"], r["tune_gain"] = expr, t["gain"]
        r["n_variants"] = len(t["tried"])
        c = max((abs(_pooled_corr(z, a)) for a in accepted_z), default=0.0)
        if c >= MAX_CORR:
            recs[i] |= {"status": "redundant", "reason": f"correlation {c:.2f} with an accepted factor"}
            continue
        name = f"S2_{n:02d}_{len(st['library']) + 1:02d}"
        ws.column(expr, persist=True)
        st["library"][name] = expr
        st["info"][name] = {"round": n, "hypothesis": r["hypothesis"], "mechanism": r["mechanism"],
                            "proposed": r["expression"], "residual_ic": un.residual_ic(z)}
        recs[i] |= {"status": "accepted", "factor": name}
        accepted_z.append(z)
        un.remove(z)
    for r in recs:
        if r.get("status") == "pending":
            r["status"] = "absorbed"
    with open(run / "ledger.jsonl", "a") as fh:
        for r in recs:
            fh.write(json.dumps(r, default=float) + "\n")
    led += recs
    n_acc = sum(r["status"] == "accepted" for r in recs)
    st["empty_streak"] = 0 if n_acc else st["empty_streak"] + 1
    counts = {}
    for r in recs:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    st["rounds"].append({"round": n, "candidates": len(recs), "accepted": n_acc, "status": counts,
                         "seconds": round(time.time() - t0)})
    if n_acc:
        un = Unexplained(ws, _model_lib(st), st["lgb_rounds"], hz.days + 1)
    st.setdefault("model_ic", []).append(un.model_ic)
    plateau = update_best(st)
    stop = [why for why, hit in ((f"{STOP_AFTER} rounds without an acceptance", st["empty_streak"] >= STOP_AFTER),
                                 (f"model IC not above its best for {STOP_AFTER} rounds", plateau),
                                 (f"{MAX_ROUNDS} rounds", n >= MAX_ROUNDS)) if hit]
    if stop:
        st["done"], st["stop_reason"] = True, stop[0]
        _save(run, st)
        print(f"round {n}: {n_acc}/{len(recs)} accepted, library {len(st['library'])}; search stopped: {st['stop_reason']}; "
              f"final library: {len(st['final_library'])} factors (round {st['best']['round']})")
        return
    _save(run, st)
    _write_prompt(run, st, led, un, hz)
    print(f"round {n}: {n_acc}/{len(recs)} accepted {counts}, library {len(st['library'])}, "
          f"streak {st['empty_streak']}, model IC {un.model_ic} ({time.time() - t0:.0f}s)")


def status(run: Path) -> None:
    st, led = _load(run)
    for r in st["rounds"]:
        print(f"round {r['round']:2d}: {r['accepted']}/{r['candidates']} {r['status']}")
    print(f"library {len(st['library'])}, streak {st['empty_streak']}, done {st['done']}")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent study2")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("init")
    a.add_argument("--pool", required=True, choices=list(config.POOL_START))
    a.add_argument("--horizon", required=True, choices=list(config.HORIZONS))
    a.add_argument("--run")
    b = sub.add_parser("respond")
    b.add_argument("--run", required=True)
    b.add_argument("--file", required=True)
    c = sub.add_parser("status")
    c.add_argument("--run", required=True)
    args = ap.parse_args(argv)
    if args.cmd == "init":
        init(args.pool, args.horizon, Path(args.run or RUNS / f"{args.pool}_{args.horizon}"))
    elif args.cmd == "respond":
        respond(Path(args.run), Path(args.file))
    else:
        status(Path(args.run))


if __name__ == "__main__":
    import warnings
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    main()
