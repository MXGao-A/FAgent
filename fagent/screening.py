"""Single-candidate screening: does a proposed formula qualify for the library?

Checks, in order (the first failure decides the status written to the ledger):

    invalid       does not parse, look-back > 252 days, or cannot be computed
    too_complex   more than 40 nodes or deeper than 8
    overused      contains a sub-formula that the ledger already uses too often
    unoriginal    structurally almost identical (>= 0.9) to a library factor
    empty         constant or mostly missing on the training period
    unstable      single-factor Rank IC changes sign across 2019, 2020, 2021
    weak          mean |Rank IC| over those years below 0.015
    short_only    the top 20% of stocks by the factor do not beat the day's average (no long-side signal)
    screened      passed; the library checks (correlation, family cap) follow in fagent.search.arm

Only the screening years 2019-2021 (and the training period, for coverage) are read here.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd

from . import config, dsl
from .config import ScreenRules


def subtree_keys(node: dsl.Node) -> list[str]:
    """Sub-formulas of at least 4 nodes (candidates for the over-use ban)."""
    return [dsl.to_string(s) for s in dsl.subtrees(node) if s.op not in ("field", "const") and dsl.size(s) >= 4]


def banned_subtrees(ledger: list[dict], rules: ScreenRules = config.RULES) -> set[str]:
    """The most used sub-formulas of the ledger, once they appear in at least ``ban_min_count`` candidates."""
    cnt = Counter()
    for c in ledger:
        try:
            cnt.update(set(subtree_keys(dsl.parse(c["expression"]))))
        except Exception:
            pass
    return {k for k, v in cnt.most_common(rules.ban_top) if v >= rules.ban_min_count}


def long_spread(ws, col: np.ndarray, sign: float, rules: ScreenRules = config.RULES) -> dict[str, float]:
    """Per screening year: mean over days of (mean label of the top 20% by sign*factor) - (mean label of the day),
    in basis points per day."""
    out = {}
    for b in config.SCREEN_YEARS:
        m = ws.segment[b] & np.isfinite(col) & np.isfinite(ws.label)
        df = pd.DataFrame({"d": ws.day[m], "f": sign * col[m].astype(float), "y": ws.label[m].astype(float)})
        q = df.groupby("d")["f"].rank(pct=True)
        top = df[q >= rules.long_quantile].groupby("d")["y"].mean()
        out[b] = round(float((top - df.groupby("d")["y"].mean()).mean()) * 1e4, 2)
    return out


def factor_turnover(ws, col: np.ndarray) -> float:
    """1 - average day-to-day rank autocorrelation in 2021 (how much the ranking moves each day). Reported, not
    used for acceptance."""
    f = ws.to_frame(np.asarray(col, dtype=float), "y2021").rank(axis=1)
    return round(float(1 - f.corrwith(f.shift(1), axis=1).mean()), 3)


def screen(ws, library: dict[str, str], expr: str, banned: set[str], nodes: dict[str, dsl.Node],
           rules: ScreenRules = config.RULES) -> dict:
    """Screen one candidate against the library. ``nodes`` are the parsed library formulas."""
    r = {"expression": expr}
    try:
        node = dsl.parse(expr)
    except dsl.DSLError as e:
        return r | {"status": "invalid", "reason": str(e)}
    r["expression"] = expr = dsl.to_string(node)
    r["size"], r["depth"] = dsl.size(node), dsl.depth(node)
    if dsl.max_lookback(node) > rules.max_lookback:
        return r | {"status": "invalid", "reason": f"look-back {dsl.max_lookback(node)} > {rules.max_lookback} days"}
    if r["size"] > rules.max_size or r["depth"] > rules.max_depth:
        return r | {"status": "too_complex", "reason": f"size {r['size']} / depth {r['depth']}"}
    hit = [s for s in subtree_keys(node) if s in banned]
    if hit:
        return r | {"status": "overused", "reason": f"contains over-used sub-formula {hit[0]}"}
    if nodes:
        name, sim = max(((n, dsl.similarity(node, v)) for n, v in nodes.items()), key=lambda kv: kv[1])
        r["struct_sim"], r["struct_sim_with"] = round(sim, 3), name
        if sim >= rules.max_struct_sim or expr in library.values():
            return r | {"status": "unoriginal", "reason": f"structural similarity {sim:.2f} with {name}"}
    try:
        col = ws.column(expr)
    except Exception as e:
        return r | {"status": "invalid", "reason": f"{type(e).__name__}: {e}"}
    tr = ws.segment["train"]
    if np.isnan(col[tr]).mean() > 0.5 or not np.nanstd(col[tr]) > 0:
        return r | {"status": "empty", "reason": "constant or mostly missing on the training period"}
    ics = {b: round(float(ws.daily_ic(np.asarray(col, dtype=float), b, rank=True).mean()), 4) for b in config.SCREEN_YEARS}
    r["rank_ic"] = ics
    vals = np.array(list(ics.values()))
    r["score"] = round(float(abs(vals.mean())), 5)
    if not (np.all(vals > 0) or np.all(vals < 0)):
        return r | {"status": "unstable", "reason": "Rank IC changes sign across validation years"}
    if abs(vals.mean()) < rules.min_ic:
        return r | {"status": "weak", "reason": f"mean |Rank IC| {abs(vals.mean()):.4f} < {rules.min_ic}"}
    sign = 1.0 if vals.mean() > 0 else -1.0
    col = np.asarray(col, dtype=float)
    r["long_bp"] = long_spread(ws, col, sign, rules)
    r["turnover"] = factor_turnover(ws, col)
    if np.mean(list(r["long_bp"].values())) <= 0:
        return r | {"status": "short_only", "reason": f"top-quintile excess {r['long_bp']} bp/day: no long-side signal"}
    return r | {"status": "screened"}
