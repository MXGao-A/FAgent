"""FAgent v4: the v3 library loop, redesigned after the v3 diagnosis and QuantaAlpha's pipeline.

What changed from v3 and why
- Seeds and evaluation follow QuantaAlpha: the library starts from their Alpha158(20) set and the final library is
  evaluated with their protocol (fagent.qa) on our local data.
- Planning: round 1 asks for 10 diversified directions (QuantaAlpha's diversified planning initialisation).
- Mutation is orthogonal (QuantaAlpha): take a high-reward node and propose a direction with a different mechanism,
  instead of v3's local repair of near misses, which drove the model to farm one template.
- Families: every library factor belongs to a family (|rank corr| >= FAMILY_CORR with the family's first member);
  a candidate is rejected as "crowded" when its family already has FAMILY_CAP members. v3's 0.7 rule alone let one
  "conditional move minus its long-run median" template contribute dozens of factors.
- Long-side check: the final portfolio is long-only top-50, so a factor must also pick winners: the sign-adjusted
  top-quintile excess return (top 20% minus the day's mean label) must be positive on average over 2019-2021. v3
  factors with high IC but signal only on the short side did not turn into returns.
- Memory: the prompt shows the whole library as a family table (size, representative, IC, long-side spread) rather
  than the 60 most recent factors, plus the previous round's results with every number the screen used.
Screening data, splits and the no-look-ahead rules are unchanged: decisions use 2019-2021 only.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

from . import dsl, v2, v3
from .qa import QA_ALPHA20
from .v2 import Arm, banned_subtrees

EXPANSIONS, FACTORS_PER_EXPANSION = 10, 3
CANDIDATES_PER_ROUND = EXPANSIONS * FACTORS_PER_EXPANSION
SLOTS = {"explore": 4, "mutate": 3, "crossover": 3}
MIN_IC, MAX_CORR = 0.015, 0.7
FAMILY_CORR, FAMILY_CAP = 0.5, 4
BLOCKS = ("v2019", "v2020", "v2021")


# --------------------------------------------------------------------------- screening
def long_spread(ws, col: np.ndarray, sign: float) -> dict[str, float]:
    """Per validation year: mean over days of (mean label of the top 20% by sign*factor) - (mean label of the day)."""
    out = {}
    for b in BLOCKS:
        m = ws.segment[b] & np.isfinite(col) & np.isfinite(ws.label)
        df = pd.DataFrame({"d": ws.day[m], "f": sign * col[m].astype(float), "y": ws.label[m].astype(float)})
        q = df.groupby("d")["f"].rank(pct=True)
        top = df[q >= 0.8].groupby("d")["y"].mean()
        out[b] = round(float((top - df.groupby("d")["y"].mean()).mean()) * 1e4, 2)      # basis points per day
    return out


def factor_turnover(ws, col: np.ndarray) -> float:
    """1 - average day-to-day rank autocorrelation in 2021 (how much the ranking moves each day)."""
    f = ws.to_frame(np.asarray(col, dtype=float), "v2021").rank(axis=1)
    return round(float(1 - f.corrwith(f.shift(1), axis=1).mean()), 3)


def screen(ws, st: dict, expr: str, banned: set[str], nodes: dict) -> dict:
    r = v3.screen(ws, st["library"], expr, banned, nodes)
    if r["status"] != "screened":
        return r
    sign = 1.0 if np.mean(list(r["rank_ic"].values())) > 0 else -1.0
    col = np.asarray(ws.column(r["expression"]), dtype=float)
    r["long_bp"] = long_spread(ws, col, sign)
    r["turnover"] = factor_turnover(ws, col)
    if np.mean(list(r["long_bp"].values())) <= 0:
        r |= {"status": "short_only", "reason": f"top-quintile excess {r['long_bp']} bp/day: no long-side signal"}
    return r


# --------------------------------------------------------------------------- state
def init_arm(arm: Arm, method: str, pool: str = "csi300", horizon: int = 1, label: str = "close",
             start: str = "2005-01-01") -> None:
    lib = dict(QA_ALPHA20)
    arm.state = {"mode": "library_v4", "method": method, "pool": pool, "horizon": horizon, "label": label,
                 "start": start, "library": lib,
                 "origin": {k: "seed" for k in lib}, "family": {k: k for k in lib}, "stats": {},
                 "tree": {"R": {"parent": None, "hypothesis": "Alpha158(20) seed library (root)", "round": 0, "notes": [],
                                "n": 0, "n_screened": 0, "n_accepted": 0, "best_score": 0.0}},
                 "rounds": []}
    arm.save()


def assign_seed_families(ws, st: dict) -> None:
    """Group the seeds into families once (the seeds are correlated, e.g. RSV5 / RSV10)."""
    fam = {}
    for n, e in st["library"].items():
        best = max(((fam[m], abs(ws.similarity(e, st["library"][m]))) for m in fam if fam[m] == m), key=lambda kv: kv[1], default=(None, 0))
        fam[n] = best[0] if best[1] >= FAMILY_CORR else n
    st["family"] = fam


def run_round(arm: Arm, ws, proposals: list[dict], meta: dict) -> dict:
    t0 = time.time()
    st = arm.state
    if not st.get("families_ready"):
        assign_seed_families(ws, st)
        st["families_ready"] = True
    banned = banned_subtrees(arm.ledger)
    seen = {c["expression"] for c in arm.ledger}
    nodes = {n: dsl.parse(e) for n, e in st["library"].items()}
    results = []
    for p in proposals[:st.get("per_round", CANDIDATES_PER_ROUND)]:
        r = screen(ws, st, str(p.get("expression", "")), banned, nodes)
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
        family = st["family"][cn] if abs(cv) >= FAMILY_CORR else None
        if family is not None:
            size = sum(1 for f in st["family"].values() if f == family)
            if size >= FAMILY_CAP:
                r["status"], r["reason"] = "crowded", f"family {family} already has {size} members (corr {cv:.2f} with {cn})"
                continue
        name = re.sub(r"\W", "_", r["name"] or f"F{arm.round}").upper()[:32] or f"F{arm.round}"
        while name in st["library"]:
            name += "_"
        st["library"][name] = r["expression"]
        st["origin"][name] = f"round {arm.round}"
        st["family"][name] = family or name
        st["stats"][name] = {"rank_ic": r["rank_ic"], "long_bp": r["long_bp"], "turnover": r["turnover"]}
        r["status"], r["library_name"], r["family"] = "accepted", name, family or name
        accepted.append(name)
    for r in results:
        arm.log({"round": arm.round, "arm": st["method"], **r})
    v2._update_tree(st, results, meta)
    rnd = {"round": arm.round, **meta, "n": len(results), "statuses": dict(Counter(r["status"] for r in results)),
           "accepted": len(accepted), "library_size": len(st["library"]),
           "families": len(set(st["family"].values())), "seconds": round(time.time() - t0, 1)}
    st["rounds"].append(rnd)
    arm.save()
    return rnd


# --------------------------------------------------------------------------- prompt
SCENARIO = """You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of {pool}, {rebalance},
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: {pool} members on each day (point-in-time), daily bars.
- Target: {target}, from factors known at the close of day t.
- Data shown to you: up to the end of 2021; Y1, Y2, Y3 are 2019, 2020, 2021. Later periods exist and are never shown
  to you or used to make decisions.
- A candidate joins the library if ALL hold:
  * formula size <= {max_size} nodes, depth <= {max_depth}, look-back <= 252 days, no over-used sub-formula (listed);
  * structural similarity to every library factor < {sim} (no re-parameterised copies);
  * single-factor Rank IC has the same sign in Y1, Y2, Y3 and mean magnitude >= {minic};
  * long side works: after flipping the factor to its predictive sign, the top 20% of stocks beat the day's average on
    average over Y1-Y3 (reported as "long bp", basis points per day);
  * rank correlation with every library factor < {corr};
  * its family is not full: a family is a group of factors with |rank correlation| >= {fcorr}; at most {fcap} per family.
  Candidates that pass join strongest first.
"""

TASK = """== Your task (round {round}) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly {k} expansions, {m} factors each, filling these slots:
{slot_text}
   - explore: a new mechanism that no family in the library covers (parent "R").{plan}
   - mutate (orthogonal): read the given node's hypothesis and factors, then propose a DIFFERENT market mechanism
     that uses different fields or a different time scale, so that its factors are unlikely to correlate with the
     parent's. Do not re-parameterise the parent.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Look at the family table: full families are closed; under-represented themes (for example volume-price
   interaction, intraday structure open/high/low/close, liquidity, volatility regimes, gaps, trend quality,
   cross-sectional relative strength) are where new factors can still join.
3. For every factor, "mechanism" must say in one sentence how the formula tests the hypothesis and why the
   top-ranked stocks should outperform.

Reply with a single JSON object and nothing else:
{{
  "notes": [{{"node": "N3", "note": "..."}}],
  "expansions": [
    {{"op": "explore|mutate|crossover", "parent": "R or node id", "second_parent": "node id for crossover, else empty",
      "hypothesis": "one or two sentences", "reason": "why it should predict returns",
      "factors": [{{"name": "UPPER_CASE", "expression": "...", "mechanism": "..."}}]}}
  ]
}}"""


def slots(st: dict) -> dict:
    tree = {k: v for k, v in st["tree"].items() if k != "R"}
    if not tree:
        return {"mutate": [], "crossover": []}
    reward = lambda kv: kv[1]["n_accepted"] + 10 * kv[1]["best_score"]
    top = [k for k, _ in sorted(tree.items(), key=lambda kv: -reward(kv))]
    mut = top[: SLOTS["mutate"]]
    best = top[:6]
    pairs = [(best[i], best[j]) for i in range(len(best)) for j in range(i + 1, len(best))]
    rng = np.random.default_rng(len(st["rounds"]))
    pairs = [pairs[i] for i in rng.permutation(len(pairs))[: SLOTS["crossover"]]] if pairs else []
    return {"mutate": mut, "crossover": pairs}


def family_table(st: dict) -> str:
    fams: dict[str, list[str]] = {}
    for n, f in st["family"].items():
        fams.setdefault(f, []).append(n)
    lines = []
    for f, members in sorted(fams.items(), key=lambda kv: -len(kv[1])):
        rep = members[0]
        s = st["stats"].get(rep, {})
        ic = s.get("rank_ic")
        extra = (f" | Rank IC {list(ic.values())} | long bp {list(s['long_bp'].values())} | turnover {s['turnover']}"
                 if ic else " | seed")
        full = " FULL" if len(members) >= FAMILY_CAP else ""
        lines.append(f"  [{len(members)}{full}] {rep} = {st['library'][rep]}{extra}"
                     + (f"\n        also: {', '.join(members[1:6])}{' ...' if len(members) > 6 else ''}" if len(members) > 1 else ""))
    return "\n".join(lines)


def build_prompt(arm: Arm) -> str:
    st = arm.state
    pool = {"csi300": "CSI 300", "csi500": "CSI 500", "csi1000": "CSI 1000"}[st["pool"]]
    h, lab = st.get("horizon", 1), st.get("label", "close")
    target = (f"return from the close of day t+1 to the close of day t+{1 + h}" if lab == "close" else
              f"return from the OPEN of day t+1 to the close of day t+{h} ({h} trading days held)")
    rebalance = "replace up to 5 names a day" if h == 1 else f"rebalance every {h} days, replacing up to 10 names"
    parts = [SCENARIO.format(pool=pool, target=target, rebalance=rebalance, max_size=v2.MAX_SIZE, max_depth=v2.MAX_DEPTH, sim=v2.MAX_STRUCT_SIM,
                             minic=MIN_IC, corr=MAX_CORR, fcorr=FAMILY_CORR, fcap=FAMILY_CAP),
             "== Factor expression language ==\n" + dsl.reference()]
    n_fam = len(set(st["family"].values()))
    parts.append(f"== Library: {len(st['library'])} factors in {n_fam} families (family size, representative, stats) ==\n"
                 + family_table(st))
    tree_lines = []
    for nid, n in list(st["tree"].items())[-40:]:
        line = (f"  {nid} ({n.get('op', 'root')}, parent {n['parent']}, round {n['round']}): {n['hypothesis'][:120]} | "
                f"tried {n['n']}, accepted {n['n_accepted']}, best |IC| {n['best_score']:.4f}")
        if n["notes"]:
            line += "\n      notes: " + " / ".join(n["notes"][-2:])
        tree_lines.append(line)
    parts.append("== Hypothesis tree (most recent 40 nodes) ==\n" + "\n".join(tree_lines))
    banned = banned_subtrees(arm.ledger)
    if banned:
        parts.append("== Over-used sub-formulas (rejected) ==\n" + "\n".join(f"  {s}" for s in sorted(banned)))
    if arm.ledger:
        cnt = Counter(c["status"] for c in arm.ledger)
        parts.append(f"== Ledger: {len(arm.ledger)} candidates: " + ", ".join(f"{k} {v}" for k, v in cnt.most_common()) + " ==")
        lines = []
        for c in [c for c in arm.ledger if c["round"] == arm.round - 1]:
            s = f"  [{c['node']}] {c.get('name', '')} = {c['expression']}  -> {c['status']}"
            if c.get("reason"):
                s += f" ({c['reason']})"
            if c.get("rank_ic"):
                s += f"; Rank IC {list(c['rank_ic'].values())}"
            if c.get("long_bp"):
                s += f"; long bp {list(c['long_bp'].values())}; turnover {c.get('turnover')}"
            lines.append(s)
        parts.append(f"== Previous round ({arm.round - 1}) ==\n" + "\n".join(lines))
    sl = slots(st)
    n_explore = EXPANSIONS - len(sl["mutate"]) - len(sl["crossover"])
    slot_lines = [f"   - {n_explore} x explore"]
    tree = st["tree"]
    for nid in sl["mutate"]:
        n = tree[nid]
        exprs = [c["expression"] for c in arm.ledger if c.get("node") == nid][:3]
        slot_lines.append(f"   - 1 x mutate {nid}: {n['hypothesis'][:140]} | factors: {exprs}")
    for a, b in sl["crossover"]:
        slot_lines.append(f"   - 1 x crossover {a} x {b}: [{tree[a]['hypothesis'][:90]}] x [{tree[b]['hypothesis'][:90]}]")
    plan = ("\n     This is the first round: the 10 explore slots must be 10 DIVERSIFIED directions that differ in data"
            " signal (price, volume, range, gaps, liquidity), time scale and mechanism type." if not arm.ledger else "")
    parts.append(TASK.format(round=arm.round, k=EXPANSIONS, m=FACTORS_PER_EXPANSION, slot_text="\n".join(slot_lines), plan=plan))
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
                              "description": str(f.get("mechanism", "")), "node": nid})
    return run_round(arm, ws, proposals, {"expanded": created, "ops": dict(Counter(st["tree"][n]["op"] for n in created))})


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent.v4")
    ap.add_argument("command", choices=["init", "prompt", "respond", "random", "gp"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--pool", default="csi300")
    ap.add_argument("--horizon", type=int, default=1)
    ap.add_argument("--label", default="close")
    ap.add_argument("--start", default="2005-01-01")
    ap.add_argument("--per-round", type=int, default=None, help="random / gp: candidates per round (default 30)")
    ap.add_argument("--all-fields", action="store_true", help="random / gp: also generate from the context fields")
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--file")
    ap.add_argument("--data", default="~/.qlib/qlib_data/cn_data_recent")
    ap.add_argument("--cache", default=None)        # default: .cache/factors_v3 for CSI 300 (same rows as v3)
    args = ap.parse_args(argv)
    arm = Arm.open(args.run)
    if not arm.state:
        init_arm(arm, {"random": "random", "gp": "gp"}.get(args.command, "llm"), args.pool, args.horizon, args.label, args.start)
        arm.state["all_fields"] = bool(args.all_fields)
        if args.per_round:
            arm.state["per_round"] = args.per_round
        arm.save()
        if args.command == "init":
            print("initialised", args.run)
            return
    if args.command == "prompt":
        p = arm.path / "prompts" / f"round_{arm.round:02d}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(build_prompt(arm))
        print(p)
        return
    st = arm.state
    cache = args.cache or (".cache/factors_v3" if st["pool"] == "csi300" and st.get("start", "2005-01-01") == "2005-01-01"
                           else f".cache/factors_{st['pool']}_{st.get('start', '2005-01-01')[:4]}")
    end = st.get("screen_end")
    if end:
        cache = args.cache or f".cache/factors_{st['pool']}_{st.get('start', '2005-01-01')[:4]}_to{end[:4]}"
    ws = v3.make_workspace(args.data, st["pool"], st.get("horizon", 1), cache, 1, label=st.get("label", "close"),
                           start=st.get("start", "2005-01-01"), end=end)
    show = lambda r: print(f"round {r['round']}: {r['statuses']} accepted={r['accepted']} library={r['library_size']} "
                           f"families={r['families']} ({r['seconds']}s)", flush=True)
    if args.command == "respond":
        text = Path(args.file).read_text()
        rp = arm.path / "responses" / f"round_{arm.round:02d}.txt"
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(text)
        show(llm_round(arm, ws, text))
    else:
        from . import agent
        if st.get("all_fields"):
            agent.GEN_FIELDS = dsl.FIELDS
        old = v2.CANDIDATES_PER_ROUND
        v2.CANDIDATES_PER_ROUND = st.get("per_round", CANDIDATES_PER_ROUND)
        gen = v2.random_proposals if args.command == "random" else v2.gp_proposals
        try:
            for _ in range(args.rounds):
                show(run_round(arm, ws, gen(arm), {}))
        finally:
            v2.CANDIDATES_PER_ROUND = old


if __name__ == "__main__":
    main()
