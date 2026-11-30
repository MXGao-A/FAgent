"""The LLM arm: the prompt sent each round and how the model's reply becomes proposals.

The prompt states the fixed setting and the acceptance rules, the expression language, the current library grouped
into families, the hypothesis tree, over-used sub-formulas and every result of the previous round. Round 1 asks for
10 diversified directions; later rounds fill 4 explore, 3 mutate and 3 crossover slots, 3 factors each.
The reply is a JSON object (see ``TASK``); ``llm_round`` turns it into tree nodes and proposals and runs the round.
"""
from __future__ import annotations

import json
import re
from collections import Counter

import numpy as np

from .. import config, dsl
from ..config import RULES, SIZE
from ..screening import banned_subtrees
from .arm import Arm, run_round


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
{library_rule}
"""

RULE_CORRELATION = """  * rank correlation with every library factor < {corr};
  * its family is not full: a family is a group of factors with |rank correlation| >= {fcorr}; at most {fcap} per family.
  Candidates that pass join strongest first."""

RULE_MARGINAL = """  * it adds information beyond what the model already has: its daily rank is regressed on the principal components of
    the 158 standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position,
    price-volume correlations over 5-60 days) and on every factor already in the library; the residual's Rank IC
    ("residual IC") must have the factor's sign in Y1, Y2 and Y3 and average >= {minres}.
  Candidates that pass join strongest residual first, each one entering the regression before the next is tested.
  Most formulas that look good on their own fail here because the standard features already contain them: aim for
  information those features do not represent (other time scales, event flags, market-relative behaviour, interactions)."""

TASK = """== Your task (round {round}) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly {k} expansions, {m} factors each, filling these slots:
{slot_text}
   - explore: a new mechanism that no family in the library covers (parent "R").{plan}
   - mutate (orthogonal): read the given node's hypothesis and factors, then propose a DIFFERENT market mechanism
     that uses different fields or a different time scale, so that its factors are unlikely to correlate with the
     parent's. Do not re-parameterise the parent.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Look at the library table: full families (original rule) are closed; under-represented themes (for example volume-price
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


def parse_reply(text: str) -> dict:
    """The JSON object in the model's reply (anything around it is ignored)."""
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        raise ValueError("no JSON object in reply")
    obj = json.loads(m.group(0))
    if not obj.get("expansions"):
        raise ValueError("reply has no expansions")
    return obj


def slots(st: dict) -> dict:
    tree = {k: v for k, v in st["tree"].items() if k != "R"}
    if not tree:
        return {"mutate": [], "crossover": []}
    reward = lambda kv: kv[1]["n_accepted"] + 10 * kv[1]["best_score"]
    top = [k for k, _ in sorted(tree.items(), key=lambda kv: -reward(kv))]
    mut = top[: SIZE.slots["mutate"]]
    best = top[:6]
    pairs = [(best[i], best[j]) for i in range(len(best)) for j in range(i + 1, len(best))]
    rng = np.random.default_rng(len(st["rounds"]))
    pairs = [pairs[i] for i in rng.permutation(len(pairs))[: SIZE.slots["crossover"]]] if pairs else []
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
                 + (f" | residual IC {list(s['residual_ic'].values())}" if s.get("residual_ic") else "")
                 if ic else " | seed")
        full = " FULL" if len(members) >= RULES.family_cap else ""
        lines.append(f"  [{len(members)}{full}] {rep} = {st['library'][rep]}{extra}"
                     + (f"\n        also: {', '.join(members[1:6])}{' ...' if len(members) > 6 else ''}" if len(members) > 1 else ""))
    return "\n".join(lines)


def build_prompt(arm: Arm) -> str:
    st = arm.state
    pool = config.POOL_NAME[st["pool"]]
    h, lab = st.get("horizon", 1), st.get("label") or "close"
    target = config.Horizon("", lab, h, 1, 0).describe()
    rebalance = "replace up to 5 names a day" if h == 1 else f"rebalance every {h} days, replacing up to 10 names"
    marginal = st.get("rule", "correlation") == "marginal"
    rule_text = (RULE_MARGINAL.format(minres=RULES.min_residual_ic) if marginal else
                 RULE_CORRELATION.format(corr=RULES.max_corr, fcorr=RULES.family_corr, fcap=RULES.family_cap))
    parts = [SCENARIO.format(pool=pool, target=target, rebalance=rebalance, max_size=RULES.max_size, max_depth=RULES.max_depth,
                             sim=RULES.max_struct_sim, minic=RULES.min_ic, library_rule=rule_text),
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
            if c.get("residual_ic") and c["status"] == "accepted":
                s += f"; residual IC {list(c['residual_ic'].values())}"
            lines.append(s)
        parts.append(f"== Previous round ({arm.round - 1}) ==\n" + "\n".join(lines))
    sl = slots(st)
    n_explore = SIZE.expansions - len(sl["mutate"]) - len(sl["crossover"])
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
    parts.append(TASK.format(round=arm.round, k=SIZE.expansions, m=SIZE.factors_per_expansion, slot_text="\n".join(slot_lines), plan=plan))
    return "\n\n".join(parts) + "\n"


def llm_round(arm: Arm, ws, text: str) -> dict:
    st = arm.state
    obj = parse_reply(text)
    for n in obj.get("notes", []) or []:
        if n.get("node") in st["tree"] and n.get("note"):
            st["tree"][n["node"]]["notes"].append(str(n["note"])[:300])
    proposals, created = [], []
    for e in obj["expansions"][:SIZE.expansions]:
        parent = e.get("parent") if e.get("parent") in st["tree"] else "R"
        nid = f"N{len(st['tree'])}"
        st["tree"][nid] = {"parent": parent, "second_parent": str(e.get("second_parent", "") or ""), "op": str(e.get("op", "explore")),
                           "hypothesis": str(e.get("hypothesis", ""))[:400], "reason": str(e.get("reason", ""))[:400],
                           "round": arm.round, "notes": [], "n": 0, "n_screened": 0, "n_accepted": 0, "best_score": 0.0}
        created.append(nid)
        for f in (e.get("factors") or [])[:SIZE.factors_per_expansion]:
            proposals.append({"name": str(f.get("name", "")), "expression": str(f.get("expression", "")),
                              "description": str(f.get("mechanism", "")), "node": nid})
    return run_round(arm, ws, proposals, {"expanded": created, "ops": dict(Counter(st["tree"][n]["op"] for n in created))})
