"""Tuning an accepted factor: a short genetic search that keeps the hypothesis and changes only its parameters.

The LLM chooses the mechanism and writes a formula, but its windows and smoothing choices are usually round guesses.
Starting from the accepted formula, each generation mutates the best formulas found so far in one place:

    window      a time-series window moves one or two steps on WINDOWS
    smoother    a moving average is swapped for another one (ts_mean, ema, decay_linear, ts_median)
    field       close <-> vwap, volume <-> dollar_volume

A variant is scored by the acceptance criterion (residual IC against the same unexplained return, same sign in every
mining year). It replaces the original only if it keeps the original's sign and its mean residual IC is at least
MIN_GAIN higher (relative), so a factor is changed only when tuning clearly helps.
"""
from __future__ import annotations

import random

import numpy as np

from .. import dsl
from ..config import RULES
from .residual import verdict

WINDOWS = (3, 5, 10, 15, 20, 30, 40, 60, 90, 120, 180, 250)
SMOOTHERS = ("ts_mean", "ema", "decay_linear", "ts_median")
FIELD_SWAPS = {"close": "vwap", "vwap": "close", "volume": "dollar_volume", "dollar_volume": "volume"}
GENERATIONS, CHILDREN, KEEP = 3, 12, 4
MIN_GAIN = 0.10


def degenerate(n: dsl.Node) -> bool:
    """A sub-formula that compares something with itself (x / x, x - x, ts_corr(x, x, d), ...): constant up to
    missing values, so its 'signal' would only be where data are missing."""
    for s in dsl.subtrees(n):
        if s.op in ("div", "sub", "ts_corr", "ts_cov", "gt", "lt", "ge", "le", "max", "min") and len(s.args) >= 2 \
                and isinstance(s.args[1], dsl.Node) and s.args[0] == s.args[1]:
            return True
    return False


def _sites(n: dsl.Node, path=()):
    """(path, kind) of every mutable place: 'window' consts, 'smoother' ops, 'field' leaves."""
    if n.op == "field":
        if n.args[0] in FIELD_SWAPS:
            yield path, "field"
        return
    if n.op == "const":
        return
    if n.op in SMOOTHERS:
        yield path, "smoother"
    sig = dsl.OPS[n.op][0] if n.op in dsl.OPS else ""
    for i, a in enumerate(n.args):
        if isinstance(a, dsl.Node):
            if i < len(sig) and sig[i] == "d" and a.op == "const":
                yield path + (i,), "window"
            else:
                yield from _sites(a, path + (i,))


def _get(n: dsl.Node, path):
    for i in path:
        n = n.args[i]
    return n


def _set(n: dsl.Node, path, new: dsl.Node) -> dsl.Node:
    if not path:
        return new
    i = path[0]
    args = list(n.args)
    args[i] = _set(args[i], path[1:], new)
    return dsl.Node(n.op, tuple(args))


def mutate(expr: str, rng: random.Random) -> str | None:
    node = dsl.parse(expr)
    sites = list(_sites(node))
    if not sites:
        return None
    path, kind = rng.choice(sites)
    cur = _get(node, path)
    if kind == "window":
        w = int(cur.args[0])
        i = min(range(len(WINDOWS)), key=lambda k: abs(WINDOWS[k] - w))
        j = min(max(i + rng.choice((-2, -1, 1, 2)), 0), len(WINDOWS) - 1)
        new = dsl.Node("const", (float(WINDOWS[j]),))
    elif kind == "smoother":
        new = dsl.Node(rng.choice([s for s in SMOOTHERS if s != cur.op]), cur.args)
    else:
        new = dsl.Node("field", (FIELD_SWAPS[cur.args[0]],))
    try:
        out = dsl.parse(dsl.to_string(_set(node, path, new)))
    except dsl.DSLError:
        return None
    if dsl.max_lookback(out) > RULES.max_lookback or dsl.size(out) > RULES.max_size or degenerate(out):
        return None
    return dsl.to_string(out)


def tune(un, expr: str, min_ic: float, seed: int = 0, score=None) -> dict:
    """Best variant of ``expr`` against the current unexplained return. Returns the chosen expression with every
    variant tried (expression, residual IC by year)."""
    ws, rng = un.ws, random.Random(seed)

    def default_score(e: str):
        try:
            col = ws.column(e)
            if not np.nanstd(col[un.rows]) > 0:
                return None, None
            ic = un.residual_ic(un.z(col))
        except Exception:
            return None, None
        ok, mean = verdict(ic, min_ic)
        return (mean if ok else None), ic

    score = score or default_score       # score(expr) -> (signed score or None if the variant fails, details)
    base, base_ic = score(expr)
    if base is None:
        return {"expression": expr, "tried": []}
    sign = 1.0 if base > 0 else -1.0
    pop = [(abs(base), expr)]
    seen, tried = {expr}, []
    for _ in range(GENERATIONS):
        for _ in range(CHILDREN):
            child = mutate(rng.choice(pop)[1], rng)
            if child is None or child in seen:
                continue
            seen.add(child)
            s, ic = score(child)
            tried.append({"expression": child, "residual_ic": ic})
            if s is not None and s * sign > 0:
                pop.append((abs(s), child))
        pop = sorted(pop, reverse=True)[:KEEP]
    best_s, best = pop[0]
    if best != expr and best_s >= abs(base) * (1 + MIN_GAIN):
        return {"expression": best, "from": expr, "gain": round(best_s / abs(base) - 1, 3), "tried": tried}
    return {"expression": expr, "tried": tried}
