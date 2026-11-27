"""One research experiment: test candidate factors on top of the current factor library.

Shared by every search method (LLM agent, random search), so they are judged by exactly the same rules:

1. *Implement*: parse each expression; reject syntax errors, mostly-empty factors and near-duplicates
   (average daily rank correlation >= 0.99 with a library factor - RD-Agent's de-duplication threshold).
2. *Single-factor check*: Rank IC of the raw factor on the training and validation periods.
3. *Combined check*: retrain LightGBM on library + new factors (four seeds, averaged) and backtest the top-50 / drop-5
   portfolio on the validation period.
4. *Decision*: the new factors join the library only if the validation IC **and** the validation excess return
   after costs both beat the current best. (RD-Agent accepts any gain in annualised return; requiring both is
   stricter and accepts fewer changes that are just model noise.)

Only training and validation data are touched here. The test period stays locked until the final report.
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

import numpy as np

from . import dsl
from .backtest import summarize, topk_dropout
from .pipeline import Workspace

SEEDS = (0, 1, 2, 3)
DEDUP = 0.99
MAX_NAN = 0.5


@dataclass
class Candidate:
    name: str
    expression: str
    description: str = ""
    status: str = "pending"             # ok | invalid | empty | duplicate
    error: str = ""
    train_rank_ic: float | None = None
    valid_rank_ic: float | None = None
    max_corr: float | None = None       # with the library (signed average daily rank correlation)
    max_corr_with: str = ""

    def brief(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v not in ("", None)}


@dataclass
class Result:
    candidates: list[Candidate]
    metrics: dict | None = None         # validation metrics of library + accepted candidates
    accepted: bool = False
    seconds: float = 0.0
    importance: dict = field(default_factory=dict)
    added: dict = field(default_factory=dict)          # name -> expression of the factors that were tested


def evaluate_library(ws: Workspace, library: dict[str, str], seeds=SEEDS) -> tuple[dict, dict]:
    """Validation metrics of a library (averaged over seeds) and gain importance from the first seed."""
    rows, importance = [], {}
    for s in seeds:
        fit = ws.fit(list(library.values()), list(library), seed=s)
        m = ws.ic(fit.pred, "valid") | summarize(topk_dropout(ws.to_frame(fit.pred, "valid"), ws.panel))
        m["best_iteration"] = fit.best_iteration
        rows.append(m)
        importance = importance or fit.importance
    return {k: float(np.mean([r[k] for r in rows])) for k in rows[0]}, importance


def better(new: dict, best: dict) -> bool:
    return new["IC"] > best["IC"] and new["ARR"] > best["ARR"]


def run(ws: Workspace, library: dict[str, str], best: dict, candidates: list[Candidate], seeds=SEEDS) -> Result:
    t0 = time.time()
    keep: dict[str, str] = {}
    for c in candidates:
        try:
            node = dsl.parse(c.expression)
            c.expression = dsl.to_string(node)
            if dsl.max_lookback(node) > 252:
                raise dsl.DSLError(f"look-back of {dsl.max_lookback(node)} days exceeds 252")
            col = ws.column(c.expression)
        except dsl.DSLError as e:
            c.status, c.error = "invalid", str(e)
            continue
        except Exception as e:                                   # numerical failure inside an operator
            c.status, c.error = "invalid", f"{type(e).__name__}: {e}"
            continue
        tr = ws.segment["train"]
        if np.isnan(col[tr]).mean() > MAX_NAN or np.nanstd(col[tr]) == 0:
            c.status, c.error = "empty", "factor is constant or mostly missing on the training period"
            continue
        c.train_rank_ic = round(ws.ic(col, "train")["RankIC"], 5)
        c.valid_rank_ic = round(ws.ic(col, "valid")["RankIC"], 5)
        pool = {**library, **keep}
        corr = {n: ws.similarity(c.expression, e) for n, e in pool.items()}
        name, val = max(corr.items(), key=lambda kv: abs(kv[1]))
        c.max_corr, c.max_corr_with = round(val, 4), name
        if abs(val) >= DEDUP or c.expression in pool.values():
            c.status, c.error = "duplicate", f"rank correlation {val:.3f} with {name}"
            continue
        c.status = "ok"
        base = c.name if c.name not in pool else f"{c.name}_{len(pool)}"
        keep[base] = c.expression
    if not keep:
        return Result(candidates, None, False, time.time() - t0)
    metrics, importance = evaluate_library(ws, {**library, **keep}, seeds)
    return Result(candidates, metrics, better(metrics, best), time.time() - t0, importance, keep)
