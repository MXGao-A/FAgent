"""The prompt of one round of study 3."""
from __future__ import annotations

from .. import dsl
from ..config import RULES
from ..study2.prompt import TASK, parse_reply  # noqa: F401  (same reply format)
from .setup import FACTORS_PER_HYPOTHESIS, FAMILY_CAP, HYPOTHESES, MAX_CLUSTER_CORR, MIN_IC

SCENARIO = """You are a quantitative researcher. A LightGBM model already predicts China A-share returns from the 158
standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position and
price-volume correlations over 5-60 days) plus the factors listed below. Your job is to find what the model is
MISSING: information that explains the returns it gets wrong.

Setting (fixed):
- Universe: {pool} members on each day (point-in-time), daily bars.
- Target: {target}, from data known at the close of day t. The model ranks stocks every day; a long-only portfolio
  holds the top 50.
- Data used for the search: 2016-2021, called Y1..Y6. Later periods exist and are never shown to you or used to make
  any decision of the search.
- The unexplained return: for each year, the model is trained on the other five years and predicts that year; on
  each day, the part of the ranked return that its prediction does not explain is the unexplained return. The
  diagnostics below describe it.
- A formula is ACCEPTED if
  * its single-factor daily Rank IC has the same sign in all six years Y1..Y6 and mean magnitude >= {minic};
  * it is not a copy of a group of existing features: the model's features (Alpha158 + accepted factors) are grouped
    into clusters of mutually correlated features, and the formula's rank correlation with every cluster's common
    component must be below {maxc};
  * at most {cap} accepted factors per family (|rank correlation| >= 0.5); size <= {size} nodes, depth <= {depth},
    look-back <= 252 days.
  Formulas that pass join in the order of their correlation with the unexplained return ("residual IC"), highest
  first. After the round the model is retrained, and the search ends when the retrained model stops improving.
- An accepted formula may afterwards be tuned (windows, smoothing operator, close/vwap, volume/traded value) if that
  clearly raises its residual IC; the hypothesis stays yours.
"""


def library_text(st: dict) -> str:
    if not st["library"]:
        return "  (none yet: the model has only the 158 Alpha158 features)"
    out = []
    for n, e in st["library"].items():
        i = st["info"][n]
        out.append(f"  {n} = {e}\n      round {i['round']}, Rank IC (Y1..Y6) {' '.join(f'{v:+.3f}' for v in i['rank_ic'].values())}"
                   f", residual IC {' '.join(f'{v:+.3f}' for v in i['residual_ic'].values())}\n      mechanism: {i['mechanism'][:200]}")
    return "\n".join(out)


def previous_round_text(st: dict, ledger: list[dict]) -> str:
    if not st["rounds"]:
        return "  (first round)"
    r = st["rounds"][-1]["round"]
    rows = [c for c in ledger if c["round"] == r]
    out = [f"Round {r}: {sum(c['status'] == 'accepted' for c in rows)} accepted of {len(rows)}; model Rank IC by year "
           f"after retraining: {' '.join(f'{v:+.4f}' for v in st['model_ic'][-1].values())}"]
    for h in dict.fromkeys(c["hypothesis"] for c in rows):
        hs = [c for c in rows if c["hypothesis"] == h]
        out.append(f"  {h}: {hs[0].get('mechanism', '')[:220]}")
        for c in hs:
            ric = " ".join(f"{v:+.3f}" for v in c["rank_ic"].values()) if c.get("rank_ic") else "-"
            res = " ".join(f"{v:+.3f}" for v in c["residual_ic"].values()) if c.get("residual_ic") else "-"
            tuned = f"  (tuned to {c['tuned_to']})" if c.get("tuned_to") else ""
            out.append(f"     {c['status']:12s} {c['expression']}\n                  Rank IC {ric} | residual IC {res}"
                       + (f"  [{c['reason']}]" if c.get("reason") else "") + tuned)
    return "\n".join(out)


def history_text(st: dict, ledger: list[dict]) -> str:
    if len(st["rounds"]) <= 1:
        return ""
    lines = ["== Earlier hypotheses (round: accepted / formulas, mechanism) =="]
    seen = {}
    for c in ledger:
        if c["round"] == st["rounds"][-1]["round"]:
            continue
        a = seen.setdefault((c["round"], c["hypothesis"]), {"n": 0, "acc": 0, "mech": c.get("mechanism", "")})
        a["n"] += 1
        a["acc"] += c["status"] == "accepted"
    lines += [f"  R{r}.{h}: {a['acc']}/{a['n']}  {a['mech'][:140]}" for (r, h), a in seen.items()]
    return "\n".join(lines)


def build(st: dict, ledger: list[dict], diagnostics: str, target: str, pool: str) -> str:
    parts = [SCENARIO.format(pool=pool, target=target, minic=MIN_IC, maxc=MAX_CLUSTER_CORR, cap=FAMILY_CAP,
                             size=RULES.max_size, depth=RULES.max_depth),
             "== Factors accepted so far (in the model besides Alpha158) ==", library_text(st), "",
             "== Diagnostics of the current model (2016-2021, out of sample by year) ==", diagnostics, "",
             "== Previous round ==", previous_round_text(st, ledger), ""]
    h = history_text(st, ledger)
    if h:
        parts += [h, ""]
    parts += ["== Expression language ==", dsl.reference(), "",
              TASK.format(round=len(st["rounds"]) + 1, k=HYPOTHESES, m=FACTORS_PER_HYPOTHESIS)]
    return "\n".join(parts)
