"""Study 3 search.

    python -m fagent study3 init    --pool csi300 --horizon 1d      ->  runs3/csi300_1d/, prompt of round 1
    python -m fagent study3 respond --run runs3/csi300_1d --file reply.txt
    python -m fagent study3 status  --run runs3/csi300_1d

Statuses: invalid, too_complex, unoriginal, empty (formula checks), unstable (single-factor Rank IC fails: sign or
size), redundant (cluster correlation), family_full, accepted.
"""
from __future__ import annotations

import argparse
import gc
import json
import shutil
import time
from pathlib import Path

import numpy as np

from .. import config, dsl
from ..factor_sets import alpha158_full
from ..study2 import diagnostics
from ..study2.refine import tune
from ..study2.residual import Unexplained, choose_rounds, verdict
from ..study2.search import _check
from . import prompt
from .clusters import Clusters
from .setup import (FAMILY_CAP, FAMILY_CORR, MAX_CLUSTER_CORR, MAX_ROUNDS, MIN_IC, STOP_AFTER, TUNE_MIN_GAIN, YEARS,
                    mining_workspace)

RUNS = Path("runs3")


def _load(run: Path):
    st = json.loads((run / "state.json").read_text())
    led = [json.loads(l) for l in (run / "ledger.jsonl").read_text().splitlines() if l.strip()] \
        if (run / "ledger.jsonl").exists() else []
    return st, led


def _save(run: Path, st: dict) -> None:
    (run / "state.json").write_text(json.dumps(st, indent=1, default=float))


def _lib(st: dict) -> dict[str, str]:
    return alpha158_full() | st["library"]


def rank_ic(ws, col) -> dict[str, float]:
    col = np.asarray(col, dtype=float)
    return {y: round(float(ws.daily_ic(col, y, rank=True).mean()), 4) for y in YEARS}


def _unexplained(ws, st, hz):
    return Unexplained(ws, _lib(st), st["lgb_rounds"], hz.days + 1, years=YEARS)


def _write_prompt(run: Path, st: dict, led: list[dict], un, hz) -> None:
    t = diagnostics.tables(un)
    n = len(st["rounds"]) + 1
    (run / "diagnostics").mkdir(exist_ok=True)
    (run / "diagnostics" / f"round_{n:02d}.json").write_text(json.dumps(t, indent=1, default=float))
    (run / "prompts").mkdir(exist_ok=True)
    (run / "prompts" / f"round_{n:02d}.md").write_text(
        prompt.build(st, led, diagnostics.render(t), hz.describe(), config.POOL_NAME[st["pool"]]))


def update_best(st: dict) -> bool:
    """Best round by mean cross-fitted model Rank IC (model_ic[i]: library after round i; 0 = Alpha158 alone)."""
    means = [float(np.mean(list(m.values()))) for m in st["model_ic"]]
    best = int(np.argmax(means))
    st["best"] = {"round": best, "mean_model_ic": round(means[best], 4)}
    st["final_library"] = {k: v for k, v in st["library"].items() if st["info"][k]["round"] <= best}
    return len(means) - 1 - best >= STOP_AFTER


def init(pool: str, horizon: str, run: Path) -> None:
    if (run / "state.json").exists():
        raise SystemExit(f"{run} exists")
    run.mkdir(parents=True)
    st = {"pool": pool, "horizon": horizon, "library": {}, "info": {}, "family": {}, "rounds": [], "empty_streak": 0,
          "done": False, "rules": {"min_ic": MIN_IC, "max_cluster_corr": MAX_CLUSTER_CORR, "family_cap": FAMILY_CAP,
                                   "stop_after": STOP_AFTER, "max_rounds": MAX_ROUNDS, "years": YEARS}}
    hz = config.HORIZONS[horizon]
    ws = mining_workspace(pool, hz)
    t0 = time.time()
    st["lgb_rounds"] = choose_rounds(ws, _lib(st), hz.days + 1, years=YEARS)
    un = _unexplained(ws, st, hz)
    st["model_ic"] = [un.model_ic]
    update_best(st)
    _save(run, st)
    _write_prompt(run, st, [], un, hz)
    print(f"{run}: LightGBM rounds {st['lgb_rounds']}, model Rank IC by year {un.model_ic} ({time.time() - t0:.0f}s)")


def respond(run: Path, reply_file: Path) -> None:
    st, led = _load(run)
    if st["done"]:
        raise SystemExit("search already stopped")
    n = len(st["rounds"]) + 1
    hyps = prompt.parse_reply(reply_file.read_text())
    (run / "responses").mkdir(exist_ok=True)
    shutil.copy(reply_file, run / "responses" / f"round_{n:02d}.txt")
    hz = config.HORIZONS[st["horizon"]]
    ws = mining_workspace(st["pool"], hz)
    ws.persist = False
    t0 = time.time()
    un = _unexplained(ws, st, hz)
    cl = Clusters(un, _lib(st))
    nodes = {k: dsl.parse(v) for k, v in _lib(st).items()}

    def gates(col) -> tuple[str | None, dict]:
        """None if the formula passes the predictive and cluster checks, else the failing status."""
        ric = rank_ic(ws, col)
        ok, _ = verdict(ric, MIN_IC, len(YEARS))
        if not ok:
            return "unstable", {"rank_ic": ric}
        zs = cl.zsub(col)
        c, members = cl.max_corr(zs)
        if c >= MAX_CLUSTER_CORR:
            return "redundant", {"rank_ic": ric, "cluster_corr": round(c, 3),
                                 "reason": f"|corr| {c:.2f} with the cluster of {', '.join(members[:4])}"}
        return None, {"rank_ic": ric, "cluster_corr": round(c, 3)}

    recs, cand = [], []
    for h in hyps:
        for f in h.get("factors", [])[:4]:
            r, col = _check(str(f.get("expression", "")), nodes, ws)
            r |= {"round": n, "hypothesis": h.get("id", "H?"), "name": f.get("name", ""),
                  "mechanism": h.get("mechanism", ""), "addresses": h.get("addresses", "")}
            if col is not None:
                status, info = gates(col)
                r |= info
                r["residual_ic"] = un.residual_ic(un.z(col))
                r["status"] = status or "pending"
                if status is None:
                    cand.append((abs(float(np.mean(list(r["residual_ic"].values())))), len(recs)))
            recs.append(r)
    for _, i in sorted(cand, reverse=True):
        r = recs[i]
        col = np.asarray(ws.column(r["expression"]), dtype=float)
        status, info = gates(col)                       # clusters may have changed after earlier acceptances
        if status:
            recs[i] |= info | {"status": status}
            continue
        sign = 1.0 if np.mean(list(r["residual_ic"].values())) >= 0 else -1.0

        def score(e: str):
            try:
                c = np.asarray(ws.column(e), dtype=float)
                if not np.nanstd(c[un.rows]) > 0 or gates(c)[0]:
                    return None, None
                res = un.residual_ic(un.z(c))
                m = float(np.mean(list(res.values())))
                return (m if m * sign > 0 else None), res
            except Exception:
                return None, None

        t = tune(un, r["expression"], 0.0, seed=n * 100 + i, score=score)
        expr = t["expression"]
        if expr != r["expression"]:
            if t.get("gain", 0) < TUNE_MIN_GAIN:
                expr = r["expression"]
            else:
                r["tuned_to"], r["tune_gain"] = expr, t["gain"]
                col = np.asarray(ws.column(expr), dtype=float)
        r["n_variants"] = len(t["tried"])
        zs = cl.zsub(col)
        acc = [k for k in st["library"] if k in cl.names]
        fam = None
        if acc:
            xs = cl.x[:, [cl.names.index(k) for k in acc]]
            cs = np.abs(xs.T @ (zs / max(np.linalg.norm(zs), 1e-12)))
            j = int(np.argmax(cs))
            if cs[j] >= FAMILY_CORR:
                fam = st["family"][acc[j]]
        if fam and sum(v == fam for v in st["family"].values()) >= FAMILY_CAP:
            recs[i] |= {"status": "family_full", "reason": f"family of {fam} has {FAMILY_CAP} factors"}
            continue
        name = f"S3_{n:02d}_{len(st['library']) + 1:02d}"
        ws.column(expr, persist=True)
        st["library"][name] = expr
        st["family"][name] = fam or name
        st["info"][name] = {"round": n, "hypothesis": r["hypothesis"], "mechanism": r["mechanism"],
                            "proposed": r["expression"], "rank_ic": rank_ic(ws, col),
                            "residual_ic": un.residual_ic(un.z(col))}
        recs[i] |= {"status": "accepted", "factor": name}
        cl.add(name, zs)
    for r in recs:
        if r.get("status") == "pending":
            r["status"] = "unstable"
    with open(run / "ledger.jsonl", "a") as fh:
        for r in recs:
            fh.write(json.dumps(r, default=float) + "\n")
    led += recs
    n_acc = sum(r["status"] == "accepted" for r in recs)
    st["empty_streak"] = 0 if n_acc else st["empty_streak"] + 1
    counts = {}
    for r in recs:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    n_clusters = cl.n_clusters
    if n_acc:
        del cl, un                     # the cluster z-matrix is the largest object: free it before refitting (CSI 1000 OOM)
        gc.collect()
        un = _unexplained(ws, st, hz)
    st["model_ic"].append(un.model_ic)
    st["rounds"].append({"round": n, "candidates": len(recs), "accepted": n_acc, "status": counts,
                         "clusters": n_clusters, "seconds": round(time.time() - t0)})
    plateau = update_best(st)
    stop = [why for why, hit in ((f"model IC not above its best for {STOP_AFTER} rounds", plateau),
                                 (f"{STOP_AFTER} rounds without an acceptance", st["empty_streak"] >= STOP_AFTER),
                                 (f"{MAX_ROUNDS} rounds", n >= MAX_ROUNDS)) if hit]
    mean_ic = np.mean(list(un.model_ic.values()))
    if stop:
        st["done"], st["stop_reason"] = True, stop[0]
        _save(run, st)
        print(f"round {n}: {n_acc}/{len(recs)} accepted {counts}, mean model IC {mean_ic:.4f}; STOPPED: {stop[0]}; "
              f"final library {len(st['final_library'])} factors (round {st['best']['round']})")
        return
    _save(run, st)
    _write_prompt(run, st, led, un, hz)
    print(f"round {n}: {n_acc}/{len(recs)} accepted {counts}, library {len(st['library'])}, mean model IC "
          f"{mean_ic:.4f} (best {st['best']['mean_model_ic']} at round {st['best']['round']}) ({time.time() - t0:.0f}s)")


def status(run: Path) -> None:
    st, _ = _load(run)
    for r, m in zip(st["rounds"], st["model_ic"][1:]):
        print(f"round {r['round']:2d}: {r['accepted']}/{r['candidates']} mean model IC {np.mean(list(m.values())):.4f} {r['status']}")
    print(f"library {len(st['library'])}, best {st['best']}, done {st['done']}")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent study3")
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
