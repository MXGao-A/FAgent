"""The prompt of one round of study 2 and how the reply is read."""
from __future__ import annotations

import json
import re

from .. import dsl
from ..config import RULES
from .setup import FACTORS_PER_HYPOTHESIS, HYPOTHESES, MIN_RESIDUAL_IC

SCENARIO = """You are a quantitative researcher. A LightGBM model already predicts China A-share returns from the 158
standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position and
price-volume correlations over 5-60 days) plus the factors listed below. Your job is to find what the model is
MISSING: information that explains the returns it gets wrong.

Setting (fixed):
- Universe: {pool} members on each day (point-in-time), daily bars.
- Target: {target}, from data known at the close of day t. The model ranks stocks every day; a long-only portfolio
  holds the top 50.
- Data used for the search: 2016-2019, called Y1..Y4. Later periods exist and are never shown to you or used to make
  any decision of the search.
- The unexplained return: for each year, the model is trained on the other three years and predicts that year; on
  each day, the part of the ranked return that its prediction does not explain is the unexplained return.
- A formula is ACCEPTED if its daily rank correlates with the unexplained return with the same sign in Y1, Y2, Y3 and
  Y4 and with mean magnitude >= {minres} ("residual IC"), it has at most {size} nodes, depth {depth}, look-back
  <= 252 days, and its rank correlation with every factor accepted so far is < 0.7. Accepted formulas are taken
  strongest first, and each one is removed from the unexplained return before the next is tested; after the round
  the model is retrained with them, so the unexplained return of the next round is new.
- An accepted formula may afterwards be tuned (windows, smoothing operator, close/vwap, volume/traded value) if that
  clearly raises its residual IC; the hypothesis stays yours.
"""

TASK = """== Your task (round {round}) ==
Use the diagnostics: they show for which stocks, on which days and along which characteristics the model is wrong.
Propose exactly {k} hypotheses, each a market MECHANISM (who trades, what constraint or behaviour, why prices deviate
and then correct) that would explain part of the unexplained return, and {m} formulas that test it in different ways.
- Say which diagnostic pattern the hypothesis addresses, or "new" if it does not follow from them.
- Do not resubmit a rejected hypothesis with new windows; a formula that the model's features already contain will
  not pass, however good it looks alone. Interactions, conditions (a signal that only matters in some stocks or
  states), event flags, market-relative behaviour and different time scales are where new information usually is.
- Mechanisms of accepted factors can be extended, but a new formula must carry information beyond them.

Reply with a single JSON object and nothing else:
{{
  "hypotheses": [
    {{"id": "H1", "addresses": "which diagnostic pattern, or new", "mechanism": "two or three sentences",
      "direction": "which stocks should do better than the model expects",
      "factors": [{{"name": "UPPER_CASE", "expression": "...", "how": "one sentence: how the formula tests it"}}]}}
  ]
}}"""


def parse_reply(text: str) -> list[dict]:
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        raise ValueError("no JSON object in reply")
    hyps = json.loads(m.group(0)).get("hypotheses")
    if not hyps:
        raise ValueError("reply has no hypotheses")
    return hyps


def library_text(st: dict) -> str:
    if not st["library"]:
        return "  (none yet: the model has only the 158 Alpha158 features)"
    out = []
    for n, e in st["library"].items():
        i = st["info"][n]
        ic = " ".join(f"{v:+.4f}" for v in i["residual_ic"].values())
        out.append(f"  {n} = {e}\n      round {i['round']}, residual IC at acceptance (Y1..Y4) {ic}\n"
                   f"      mechanism: {i['mechanism']}")
    return "\n".join(out)


def previous_round_text(st: dict, ledger: list[dict]) -> str:
    if not st["rounds"]:
        return "  (first round)"
    r = st["rounds"][-1]["round"]
    rows = [c for c in ledger if c["round"] == r]
    out = [f"Round {r}: {sum(c['status'] == 'accepted' for c in rows)} accepted of {len(rows)}."]
    for h in dict.fromkeys(c["hypothesis"] for c in rows):
        hs = [c for c in rows if c["hypothesis"] == h]
        out.append(f"  {h}: {hs[0].get('mechanism', '')[:220]}")
        for c in hs:
            ic = c.get("residual_ic")
            ics = " ".join(f"{v:+.4f}" for v in ic.values()) if ic else "-"
            tuned = f"  (tuned to {c['tuned_to']})" if c.get("tuned_to") else ""
            out.append(f"     {c['status']:12s} {c['expression']}\n                  residual IC {ics}"
                       + (f"  [{c['reason']}]" if c.get("reason") else "") + tuned)
    return "\n".join(out)


def history_text(st: dict, ledger: list[dict], last: int = 4) -> str:
    """Every earlier hypothesis in one line (accepted count), so the search does not repeat itself."""
    if len(st["rounds"]) <= 1:
        return ""
    lines = ["== Earlier hypotheses (round: accepted / formulas, mechanism) =="]
    seen = {}
    for c in ledger:
        if c["round"] == st["rounds"][-1]["round"]:
            continue
        k = (c["round"], c["hypothesis"])
        a = seen.setdefault(k, {"n": 0, "acc": 0, "mech": c.get("mechanism", "")})
        a["n"] += 1
        a["acc"] += c["status"] == "accepted"
    for (r, h), a in seen.items():
        lines.append(f"  R{r}.{h}: {a['acc']}/{a['n']}  {a['mech'][:140]}")
    return "\n".join(lines)


def build(st: dict, ledger: list[dict], diagnostics: str, target: str, pool: str) -> str:
    parts = [SCENARIO.format(pool=pool, target=target, minres=MIN_RESIDUAL_IC, size=RULES.max_size,
                             depth=RULES.max_depth),
             "== Factors accepted so far (in the model besides Alpha158) ==", library_text(st), "",
             "== Diagnostics of the current model (2016-2019, out of sample by year) ==", diagnostics, "",
             "== Previous round ==", previous_round_text(st, ledger), ""]
    h = history_text(st, ledger)
    if h:
        parts += [h, ""]
    parts += ["== Expression language ==", dsl.reference(), "",
              TASK.format(round=len(st["rounds"]) + 1, k=HYPOTHESES, m=FACTORS_PER_HYPOTHESIS)]
    return "\n".join(parts)
