"""FAgent v3: build a stand-alone factor library (hundreds of factors), like QuantaAlpha and RD-Agent.

Differences from v2 (incremental mining on top of Alpha158):
- the library starts from the 20 Alpha158 factors RD-Agent and QuantaAlpha start from (Alpha20);
- a candidate joins if it is a good factor on its own and not redundant: single-factor Rank IC with the same sign
  in each validation year and mean |Rank IC| >= MIN_IC, and |rank correlation| < MAX_CORR with every factor already
  in the library (QuantaAlpha's 0.7 rule); several can join per round, best first, each checked against the ones
  admitted before it;
- 30 candidates per round (3 expansions x 10) and no model refit inside the loop, so a run can cover thousands
  of candidates; the combiner (LightGBM) is fitted once at the end.
The hypothesis tree, ledger, originality / complexity / over-used sub-formula checks and the equal-budget random and
GP control arms are shared with v2.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np

from . import dsl
from .alpha158 import alpha20
from .pipeline import VALID_BLOCKS
from . import v2
from .v2 import Arm, _subtree_keys, banned_subtrees
from .pipeline import Workspace

EXPANSIONS, FACTORS_PER_EXPANSION = 10, 3          # QuantaAlpha's default: 10 directions x 3 expressions
SLOTS = {"explore": 4, "mutate": 3, "crossover": 3}

# QuantaAlpha's protocol (arXiv 2602.07085, Table 3): train 2016-2020, valid 2021, test 2022-01-01 .. 2025-12-26.
# Screening uses single-factor Rank IC in 2019, 2020 and 2021; the combiner trains on 2016-2020 and early-stops on 2021.
SPLITS_V3 = {
    "train": ("2016-01-01", "2020-12-31"),
    "valid": ("2021-01-01", "2021-12-31"),
    "v2019": ("2019-01-01", "2019-12-31"),
    "v2020": ("2020-01-01", "2020-12-31"),
    "v2021": ("2021-01-01", "2021-12-31"),
    "test": ("2022-01-01", "2025-12-26"),
    "ext": ("2025-12-29", "2026-06-30"),
    "clean": ("2026-07-01", "2026-11-27"),
}
LOCKED_V3 = ("test", "ext", "clean")
CANDIDATES_PER_ROUND = EXPANSIONS * FACTORS_PER_EXPANSION
MIN_IC = 0.015
MAX_CORR = 0.7


def screen(ws, library: dict[str, str], expr: str, banned: set[str], nodes: dict) -> dict:
    r = {"expression": expr}
    try:
        node = dsl.parse(expr)
    except dsl.DSLError as e:
        return r | {"status": "invalid", "reason": str(e)}
    r["expression"] = expr = dsl.to_string(node)
    r["size"], r["depth"] = dsl.size(node), dsl.depth(node)
    if dsl.max_lookback(node) > 252:
        return r | {"status": "invalid", "reason": f"look-back {dsl.max_lookback(node)} > 252 days"}
    if r["size"] > v2.MAX_SIZE or r["depth"] > v2.MAX_DEPTH:
        return r | {"status": "too_complex", "reason": f"size {r['size']} / depth {r['depth']}"}
    hit = [s for s in _subtree_keys(node) if s in banned]
    if hit:
        return r | {"status": "overused", "reason": f"contains over-used sub-formula {hit[0]}"}
    if nodes:
        name, sim = max(((n, dsl.similarity(node, v)) for n, v in nodes.items()), key=lambda kv: kv[1])
        r["struct_sim"], r["struct_sim_with"] = round(sim, 3), name
        if sim >= v2.MAX_STRUCT_SIM or expr in library.values():
            return r | {"status": "unoriginal", "reason": f"structural similarity {sim:.2f} with {name}"}
    try:
        col = ws.column(expr)
    except Exception as e:
        return r | {"status": "invalid", "reason": f"{type(e).__name__}: {e}"}
    tr = ws.segment["train"]
    if np.isnan(col[tr]).mean() > 0.5 or not np.nanstd(col[tr]) > 0:
        return r | {"status": "empty", "reason": "constant or mostly missing on the training period"}
    ics = {b: round(float(ws.daily_ic(np.asarray(col, dtype=float), b, rank=True).mean()), 4) for b in VALID_BLOCKS}
    r["rank_ic"] = ics
    vals = np.array(list(ics.values()))
    r["score"] = round(float(abs(vals.mean())), 5)
    if not (np.all(vals > 0) or np.all(vals < 0)):
        return r | {"status": "unstable", "reason": "Rank IC changes sign across validation years"}
    if abs(vals.mean()) < MIN_IC:
        return r | {"status": "weak", "reason": f"mean |Rank IC| {abs(vals.mean()):.4f} < {MIN_IC}"}
    return r | {"status": "screened"}


def make_workspace(data_dir: str, pool: str, horizon: int, cache: str, threads: int = 1, label: str = "close",
                   start: str = "2005-01-01", end: str | None = None) -> Workspace:
    """``end`` cuts the data (and the splits) at that date. Every operator is causal, so factor values up to ``end``
    are unchanged; screening, which only uses data up to 2021, then gives the same decisions, faster."""
    from . import data
    panel = data.load_qlib(Path(data_dir).expanduser(), pool, start=start, end=end)
    splits = SPLITS_V3 if end is None else {k: (a, min(b, end)) for k, (a, b) in SPLITS_V3.items() if a <= end}
    return Workspace(panel, splits, cache_dir=cache, threads=threads, horizon=horizon, locked=LOCKED_V3, label=label)


def node_reward(n: dict) -> float:
    return n["n_accepted"] + 10 * n["best_score"]


def slots(st: dict, ledger: list[dict]) -> dict:
    """Program-chosen parents for this round's mutation and crossover slots (QuantaAlpha-style evolution)."""
    tree = {k: v for k, v in st["tree"].items() if k != "R"}
    # mutation: near misses - nodes whose candidates showed signal (high |IC|) but were mostly rejected
    near = sorted(tree.items(), key=lambda kv: -(kv[1]["best_score"] * (1 + kv[1]["n"] - kv[1]["n_accepted"]) / (1 + kv[1]["n"])))
    mut = [k for k, _ in near[: SLOTS["mutate"]]]
    # crossover: pairs among the most rewarding nodes
    top = [k for k, _ in sorted(tree.items(), key=lambda kv: -node_reward(kv[1]))[:6]]
    pairs = [(top[i], top[j]) for i in range(len(top)) for j in range(i + 1, len(top))][: SLOTS["crossover"]]
    return {"mutate": mut, "crossover": pairs}


def init_arm(arm: Arm, method: str, pool: str, horizon: int) -> None:
    lib = alpha20()
    arm.state = {"mode": "library", "method": method, "pool": pool, "horizon": horizon, "library": lib,
                 "origin": {k: "Alpha20" for k in lib},
                 "tree": {"R": {"parent": None, "hypothesis": "Alpha20 seed library (root)", "round": 0, "notes": [],
                                "n": 0, "n_screened": 0, "n_accepted": 0, "best_score": 0.0}},
                 "rounds": []}
    arm.save()


def run_round(arm: Arm, ws, proposals: list[dict], meta: dict) -> dict:
    t0 = time.time()
    st = arm.state
    banned = banned_subtrees(arm.ledger)
    seen = {c["expression"] for c in arm.ledger}
    nodes = {n: dsl.parse(e) for n, e in st["library"].items()}
    results = []
    for p in proposals[:CANDIDATES_PER_ROUND]:
        r = screen(ws, st["library"], str(p.get("expression", "")), banned, nodes)
        if r["status"] == "screened" and r["expression"] in seen:
            r |= {"status": "repeat", "reason": "already tested in an earlier round"}
        r |= {"name": p.get("name", ""), "description": p.get("description", ""), "node": p.get("node", "")}
        results.append(r)
    accepted = []
    for r in sorted([r for r in results if r["status"] == "screened"], key=lambda r: -r["score"]):
        corr = {n: ws.similarity(r["expression"], e) for n, e in st["library"].items()}
        cn, cv = max(corr.items(), key=lambda kv: abs(kv[1]))
        r["max_corr"], r["max_corr_with"] = round(cv, 3), cn
        if abs(cv) >= MAX_CORR:
            r["status"], r["reason"] = "correlated", f"rank correlation {cv:.2f} with {cn}"
            continue
        name = re.sub(r"\W", "_", r["name"] or f"F{arm.round}").upper()[:32] or f"F{arm.round}"
        while name in st["library"]:
            name += "_"
        st["library"][name] = r["expression"]
        st["origin"][name] = f"round {arm.round}"
        r["status"], r["library_name"] = "accepted", name
        accepted.append(name)
    for r in results:
        arm.log({"round": arm.round, "arm": st["method"], **r})
    v2._update_tree(st, results, meta)
    rnd = {"round": arm.round, **meta, "n": len(results), "statuses": dict(Counter(r["status"] for r in results)),
           "accepted": len(accepted), "library_size": len(st["library"]), "seconds": round(time.time() - t0, 1)}
    st["rounds"].append(rnd)
    arm.save()
    return rnd


SCENARIO_V3 = """You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The goal is a large, diverse library of individually predictive, non-redundant factors; a LightGBM model will
later combine the whole library.

Setting (fixed):
- Universe: {pool} index members on each day (point-in-time). Daily data.
- Target: return from the close of day t+1 to the close of day t+{hp1} ({h}-day holding), from factors known at
  the close of day t.
- Data shown to you: up to the end of 2021; Y1, Y2, Y3 are the three consecutive years 2019-2021. Later periods exist
  and are never shown to you or used to make decisions.
- A candidate joins the library if: formula size <= {max_size} nodes and depth <= {max_depth}; structural
  similarity to every library factor < {sim}; no over-used sub-formula (listed below); its single-factor Rank IC
  has the same sign in Y1, Y2 and Y3 with mean magnitude >= {minic}; and its rank correlation with every factor
  already in the library is below {corr}. All candidates that pass join, strongest first.
- Sign does not matter (the model can use negative relationships), but stability across the three years does.
"""

TASK_V3 = """== Your task (round {round}) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly {k} expansions, {m} factors each, filling these slots:
{slot_text}
   - explore: a new mechanism not yet in the tree (parent "R") or a new direction under any node.
   - mutate: take the given node, identify its weakest step (the hypothesis, the choice of fields, the window, the
     normalisation, or a missing condition) using its rejection reasons, and rewrite only that step.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Factors in the library are only useful if they are NOT correlated with what is already there, so prefer new
   mechanisms, new field combinations, new windows and conditional versions over small variants.
3. For every factor, "mechanism" must say in one sentence how the formula tests the expansion's hypothesis.

Reply with a single JSON object and nothing else:
{{
  "notes": [{{"node": "N3", "note": "..."}}],
  "expansions": [
    {{"op": "explore|mutate|crossover", "parent": "R or node id", "second_parent": "node id for crossover, else empty",
      "hypothesis": "one or two sentences", "reason": "why it should predict returns",
      "factors": [{{"name": "UPPER_CASE", "expression": "...", "mechanism": "..."}}]}}
  ]
}}"""


def build_prompt(arm: Arm) -> str:
    st = arm.state
    pool = {"csi300": "CSI 300", "csi500": "CSI 500", "csi1000": "CSI 1000"}[st["pool"]]
    parts = [SCENARIO_V3.format(pool=pool, h=st["horizon"], hp1=st["horizon"] + 1, max_size=v2.MAX_SIZE,
                                max_depth=v2.MAX_DEPTH, sim=v2.MAX_STRUCT_SIM, minic=MIN_IC, corr=MAX_CORR),
             "== Factor expression language ==\n" + dsl.reference()]
    lib = st["library"]
    led = {c.get("library_name"): c for c in arm.ledger if c.get("library_name")}
    lines = [f"  {n} = {e}" + (f"   Rank IC {list(led[n]['rank_ic'].values())}" if n in led else "  (seed)")
             for n, e in list(lib.items())[-60:]]
    parts.append(f"== Library: {len(lib)} factors (20 seed + {len(lib) - 20} mined); most recent 60 shown ==\n" + "\n".join(lines))
    tree_lines = []
    for nid, n in st["tree"].items():
        line = (f"  {nid} ({n.get('op', 'root')}, parent {n['parent']}, round {n['round']}): {n['hypothesis'][:120]} | tried {n['n']}, "
                f"accepted {n['n_accepted']}, best |IC| {n['best_score']:.4f}")
        if n["notes"]:
            line += "\n      notes: " + " / ".join(n["notes"][-2:])
        tree_lines.append(line)
    parts.append("== Hypothesis tree (most recent 40 nodes) ==\n" + "\n".join(tree_lines[-40:]))
    parts.append("UCB suggestions (node, score): " + ", ".join(f"{a} {v:.4f}" for a, v in v2.ucb(st)[:8]))
    banned = banned_subtrees(arm.ledger)
    if banned:
        parts.append("== Over-used sub-formulas (rejected) ==\n" + "\n".join(f"  {s}" for s in sorted(banned)))
    if arm.ledger:
        cnt = Counter(c["status"] for c in arm.ledger)
        parts.append(f"== Ledger: {len(arm.ledger)} candidates: " + ", ".join(f"{k} {v}" for k, v in cnt.most_common()) + " ==")
        last = [c for c in arm.ledger if c["round"] == arm.round - 1]
        lines = []
        for c in last:
            s = f"  [{c['node']}] {c.get('name', '')} = {c['expression']}  -> {c['status']}"
            if c.get("reason"):
                s += f" ({c['reason']})"
            if c.get("rank_ic"):
                s += f"; Rank IC Y1-Y3 {list(c['rank_ic'].values())}"
            lines.append(s)
        parts.append(f"== Previous round ({arm.round - 1}) ==\n" + "\n".join(lines))
    sl = slots(st, arm.ledger)
    n_explore = EXPANSIONS - len(sl["mutate"]) - len(sl["crossover"])
    slot_lines = [f"   - {n_explore} x explore"]
    tree = st["tree"]
    rej = lambda nid: Counter(c["status"] for c in arm.ledger if c.get("node") == nid).most_common(3)
    for nid in sl["mutate"]:
        n = tree[nid]
        slot_lines.append(f"   - 1 x mutate {nid}: {n['hypothesis'][:120]} (tried {n['n']}, accepted {n['n_accepted']}, rejections {rej(nid)})")
    for a, b in sl["crossover"]:
        slot_lines.append(f"   - 1 x crossover {a} x {b}: [{tree[a]['hypothesis'][:90]}] x [{tree[b]['hypothesis'][:90]}]")
    parts.append(TASK_V3.format(round=arm.round, k=EXPANSIONS, m=FACTORS_PER_EXPANSION, slot_text="\n".join(slot_lines)))
    return "\n\n".join(parts) + "\n"


def llm_round(arm: Arm, ws, text: str) -> dict:
    st = arm.state
    obj = v2.parse_reply_v2(text)
    for n in obj.get("notes", []) or []:
        if n.get("node") in st["tree"] and n.get("note"):
            st["tree"][n["node"]]["notes"].append(str(n["note"])[:300])
    proposals, created = [], []
    for e in obj["expansions"][:EXPANSIONS]:
        parent = e.get("parent") if e.get("parent") in st["tree"] else "R"
        nid = f"N{len(st['tree'])}"
        st["tree"][nid] = {"parent": parent, "second_parent": str(e.get("second_parent", "") or ""), "op": str(e.get("op", "explore")),
                           "hypothesis": str(e.get("hypothesis", ""))[:400], "reason": str(e.get("reason", ""))[:400],
                           "round": arm.round, "notes": [], "n": 0, "n_screened": 0, "n_accepted": 0, "best_score": 0.0}
        created.append(nid)
        for f in (e.get("factors") or [])[:FACTORS_PER_EXPANSION]:
            proposals.append({"name": str(f.get("name", "")), "expression": str(f.get("expression", "")),
                              "description": str(f.get("mechanism", f.get("description", ""))), "node": nid})
    return run_round(arm, ws, proposals, {"expanded": created,
                                          "ops": dict(Counter(st["tree"][n]["op"] for n in created))})


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent.v3")
    ap.add_argument("command", choices=["init", "prompt", "respond", "random", "gp"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--pool", default="csi300")
    ap.add_argument("--horizon", type=int, default=1)
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--file")
    ap.add_argument("--data", default="~/.qlib/qlib_data/cn_data_recent")
    ap.add_argument("--cache", default=".cache/factors_v3")   # rows differ from v2: separate cache
    args = ap.parse_args(argv)
    arm = Arm.open(args.run)
    if not arm.state:
        init_arm(arm, {"random": "random", "gp": "gp"}.get(args.command, "llm"), args.pool, args.horizon)
        if args.command == "init":
            print("initialised", args.run)
            return
    if args.command == "prompt":
        p = arm.path / "prompts" / f"round_{arm.round:02d}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(build_prompt(arm))
        print(p)
        return
    ws = make_workspace(args.data, arm.state["pool"], arm.state["horizon"], args.cache, 1)
    show = lambda r: print(f"round {r['round']}: {r['statuses']} accepted={r['accepted']} library={r['library_size']} ({r['seconds']}s)", flush=True)
    if args.command == "respond":
        text = Path(args.file).read_text()
        rp = arm.path / "responses" / f"round_{arm.round:02d}.txt"
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(text)
        show(llm_round(arm, ws, text))
    else:
        old = v2.CANDIDATES_PER_ROUND
        v2.CANDIDATES_PER_ROUND = CANDIDATES_PER_ROUND
        gen = v2.random_proposals if args.command == "random" else v2.gp_proposals
        try:
            for _ in range(args.rounds):
                show(run_round(arm, ws, gen(arm), {}))
        finally:
            v2.CANDIDATES_PER_ROUND = old


if __name__ == "__main__":
    main()
