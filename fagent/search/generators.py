"""Candidate generators for the two control arms: random expressions and genetic programming.

Both draw from the same grammar as the LLM arm and produce the same number of candidates per round, so the three
arms differ only in how candidates are proposed.
"""
from __future__ import annotations

import random
import re

from .. import config, dsl

BASE_FIELDS = ("open", "high", "low", "close", "volume", "vwap", "returns", "dollar_volume")
RANDOM_WINDOWS = (3, 5, 10, 20, 40, 60, 120)
GP_WINDOWS = (3, 5, 10, 20, 30, 40, 60, 120)


def random_expression(rng: random.Random, depth: int = 3, fields: tuple[str, ...] = BASE_FIELDS) -> str:
    """A random well-formed expression: fields, time-series operators, pairwise correlations, arithmetic and
    cross-sectional transforms, nested up to ``depth``."""

    def gen(d: int) -> str:
        if d == 0 or rng.random() < 0.25:
            return rng.choice(fields)
        kind = rng.random()
        if kind < 0.45:
            op = rng.choice(("delta", "pct_change", "ts_mean", "ts_std", "ts_min", "ts_max", "ts_rank", "ts_zscore",
                             "ts_skew", "ts_argmax", "ts_argmin", "decay_linear", "ema", "ts_slope", "ts_rsquare", "ts_resi"))
            return f"{op}({gen(d - 1)}, {rng.choice(RANDOM_WINDOWS)})"
        if kind < 0.6:
            op = rng.choice(("ts_corr", "ts_cov"))
            return f"{op}({gen(d - 1)}, {gen(d - 1)}, {rng.choice(RANDOM_WINDOWS[1:])})"
        if kind < 0.8:
            return f"({gen(d - 1)} {rng.choice('+-*/')} {gen(d - 1)})"
        return f"{rng.choice(('rank', 'zscore', 'abs', 'log', 'sign', 'sqrt'))}({gen(d - 1)})"

    for _ in range(100):
        e = gen(depth)
        try:
            n = dsl.parse(e)
            if dsl.max_lookback(n) <= 252 and dsl.size(n) >= 3:
                return e
        except dsl.DSLError:
            pass
    return "ts_mean(returns, 5)"


def random_proposals(round_no: int, n: int, fields: tuple[str, ...] = BASE_FIELDS, seed: int = 0) -> list[dict]:
    """``n`` independent random expressions (deterministic for a given round and seed)."""
    rng = random.Random(seed * 1_000_003 + round_no)
    return [{"name": f"RND{round_no}_{i}", "expression": random_expression(rng, depth=rng.choice((2, 3, 4)), fields=fields)}
            for i in range(n)]


def _replace(node: dsl.Node, target: int, new: dsl.Node, counter: list) -> dsl.Node:
    """Copy of ``node`` with its ``target``-th sub-tree (pre-order) replaced by ``new``."""
    if counter[0] == target:
        counter[0] += 1
        return new
    counter[0] += 1
    args = tuple(_replace(a, target, new, counter) if isinstance(a, dsl.Node) else a for a in node.args)
    return dsl.Node(node.op, args)


def gp_proposals(ledger: list[dict], round_no: int, n: int, fields: tuple[str, ...] = BASE_FIELDS, seed: int = 0,
                 rules: config.ScreenRules = config.RULES) -> list[dict]:
    """Genetic programming over everything this arm has tried so far (its ledger).

    Parents are picked by tournament (best screening score of 4 random ledger entries). Each child is one of:
    subtree crossover (45%), subtree mutation (25%), window mutation (15%) or a fresh random expression (15%).
    """
    rng = random.Random(seed * 7_919 + round_no)
    pop = [c for c in ledger if c.get("score") is not None and c["status"] not in ("invalid", "too_complex")]
    out, tries = [], 0
    while len(out) < n and tries < 20 * n:
        tries += 1
        u = rng.random()
        if len(pop) < 6 or u < 0.15:
            e = random_expression(rng, depth=rng.choice((2, 3, 4)), fields=fields)
        else:
            pick = lambda: max(rng.sample(pop, min(4, len(pop))), key=lambda c: c["score"])
            a = dsl.parse(pick()["expression"])
            subs = list(dsl.subtrees(a))
            i = rng.randrange(len(subs))
            if u < 0.6:                                              # crossover
                b = dsl.parse(pick()["expression"])
                donor = rng.choice([s for s in dsl.subtrees(b) if s.op != "const"] or [b])
                new = _replace(a, i, donor, [0])
            elif u < 0.85:                                           # subtree mutation
                new = _replace(a, i, dsl.parse(random_expression(rng, depth=2, fields=fields)), [0])
            else:                                                    # window mutation
                s = dsl.to_string(a)
                nums = list(re.finditer(r"(?<=, )\d+(?=\))", s))
                if not nums:
                    continue
                mnum = rng.choice(nums)
                s = s[:mnum.start()] + str(rng.choice(GP_WINDOWS)) + s[mnum.end():]
                new = dsl.parse(s)
            e = dsl.to_string(new)
        try:
            node = dsl.parse(e)
            if dsl.max_lookback(node) > rules.max_lookback or dsl.size(node) > rules.max_size:
                continue
        except dsl.DSLError:
            continue
        out.append({"name": f"GP{round_no}_{len(out)}", "expression": e})
    return out
