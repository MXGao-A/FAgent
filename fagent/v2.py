"""FAgent v2: incremental factor mining on top of Alpha158, with a hypothesis tree, two-stage screening,
multi-window acceptance and equal-budget random / genetic-programming control arms.

One round, for every arm:
  1. propose up to 18 candidate formulas (LLM: 3 expansions of the hypothesis tree x up to 6 factors;
     random: 18 random formulas; GP: 18 offspring of the best formulas found so far by this arm)
  2. cheap screen (all candidates): syntax, complexity, structural originality, over-used sub-formulas,
     coverage, rank correlation with the library, and *incremental* Rank IC - the factor's correlation with
     the part of the label the current model does not already predict - in each validation year
  3. full check (best 4 that pass the screen): refit a ridge combiner on library + factor and compare validation
     Rank IC per year with the current library; accept if the mean gain exceeds a threshold set from pure-noise
     factors and the gain is positive in at least 2 of the 3 years. Up to 3 factors join per round, accepted greedily (from round 4 of the LLM arms on; rounds 1-3 allowed one).
     (A LightGBM check was tried first: with the benchmark parameters it stops after 2-16 trees and adding one
     factor to 158 changed validation IC by less than its seed noise, so it could not tell factors apart.)
Every candidate and its numbers are appended to ledger.jsonl, whatever happens to it.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import re
import time
import warnings
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from . import dsl
from .agent import random_expression
from .alpha158 import alpha158_full
from .pipeline import LOCKED_V2, SPLITS_V2, VALID_BLOCKS, Workspace

warnings.filterwarnings("ignore", category=RuntimeWarning)

CANDIDATES_PER_ROUND = 18
EXPANSIONS = 3
FACTORS_PER_EXPANSION = 6
FULL_CHECKS = 4
MAX_ACCEPT = 3                     # per round, accepted greedily (each re-checked on top of the previous)
SEEDS = (0, 1, 2)
TRAIN_DAY_STEP = 2
MAX_SIZE, MAX_DEPTH = 40, 8
MAX_STRUCT_SIM = 0.9
MAX_RANK_CORR = 0.8
MIN_INCR = 0.003                    # mean |incremental Rank IC| over the validation years
BAN_MIN_COUNT, BAN_TOP = 8, 15


# =========================================================================== screening
def _rank_by_day(x: np.ndarray, day: np.ndarray) -> np.ndarray:
    return pd.Series(x).groupby(day).rank().to_numpy()


def _demean_by_day(x: np.ndarray, day: np.ndarray) -> np.ndarray:
    s = pd.Series(x)
    return (s - s.groupby(day).transform("mean")).to_numpy()


class Screener:
    """Cheap per-candidate checks against the current library and model."""

    def __init__(self, ws: Workspace, library: dict[str, str], base_pred: np.ndarray):
        self.ws = ws
        self.library = dict(library)
        self.nodes = {n: dsl.parse(e) for n, e in library.items()}
        self.blocks = {}
        for b in VALID_BLOCKS:
            m = ws.segment[b] & np.isfinite(ws.label) & np.isfinite(base_pred)
            day = ws.day[m]
            y = _demean_by_day(_rank_by_day(ws.label[m], day), day)
            p = _demean_by_day(_rank_by_day(base_pred[m], day), day)
            n = np.bincount(day)
            beta = np.bincount(day, y * p) / np.where(n > 0, np.bincount(day, p * p), np.nan)
            resid = y - np.nan_to_num(beta[day]) * p                    # label rank not explained by the model
            self.blocks[b] = (m, day, resid, y)

    def incremental(self, col: np.ndarray) -> dict[str, tuple[float, float]]:
        """Per validation year: (incremental Rank IC, raw Rank IC), averaged over days."""
        out = {}
        for b, (m, day, resid, y) in self.blocks.items():
            x = col[m].astype(float)
            ok = np.isfinite(x)
            xr = np.zeros(len(x))
            if ok.sum() == 0:
                out[b] = (0.0, 0.0)
                continue
            r = _rank_by_day(x[ok], day[ok])
            cnt = np.bincount(day[ok], minlength=day.max() + 1)
            mean = np.bincount(day[ok], r, minlength=day.max() + 1) / np.maximum(cnt, 1)
            xr[ok] = r - mean[day[ok]]
            n = np.bincount(day).astype(float)
            sxx, srr, syy = np.bincount(day, xr * xr), np.bincount(day, resid * resid), np.bincount(day, y * y)
            with np.errstate(invalid="ignore", divide="ignore"):
                inc = np.bincount(day, xr * resid) / np.sqrt(sxx * srr)
                raw = np.bincount(day, xr * y) / np.sqrt(sxx * syy)
            keep = (n >= 30) & np.isfinite(inc) & np.isfinite(raw)
            out[b] = (float(np.mean(inc[keep])) if keep.any() else 0.0, float(np.mean(raw[keep])) if keep.any() else 0.0)
        return out

    def check(self, expr: str, banned: set[str]) -> dict:
        r = {"expression": expr}
        try:
            node = dsl.parse(expr)
        except dsl.DSLError as e:
            return r | {"status": "invalid", "reason": str(e)}
        r["expression"] = expr = dsl.to_string(node)
        r["size"], r["depth"] = dsl.size(node), dsl.depth(node)
        if dsl.max_lookback(node) > 252:
            return r | {"status": "invalid", "reason": f"look-back {dsl.max_lookback(node)} > 252 days"}
        if r["size"] > MAX_SIZE or r["depth"] > MAX_DEPTH:
            return r | {"status": "too_complex", "reason": f"size {r['size']} / depth {r['depth']} (max {MAX_SIZE} / {MAX_DEPTH})"}
        hit = [s for s in _subtree_keys(node) if s in banned]
        if hit:
            return r | {"status": "overused", "reason": f"contains over-used sub-formula {hit[0]}"}
        name, sim = max(((n, dsl.similarity(node, v)) for n, v in self.nodes.items()), key=lambda kv: kv[1])
        r["struct_sim"], r["struct_sim_with"] = round(sim, 3), name
        if sim >= MAX_STRUCT_SIM or expr in self.library.values():
            return r | {"status": "unoriginal", "reason": f"structural similarity {sim:.2f} with {name}"}
        try:
            col = self.ws.column(expr)
        except Exception as e:
            return r | {"status": "invalid", "reason": f"{type(e).__name__}: {e}"}
        tr = self.ws.segment["train"]
        if np.isnan(col[tr]).mean() > 0.5 or not np.nanstd(col[tr]) > 0:
            return r | {"status": "empty", "reason": "constant or mostly missing on the training period"}
        corr = {n: self.ws.similarity(expr, e) for n, e in self.library.items()}
        cn, cv = max(corr.items(), key=lambda kv: abs(kv[1]))
        r["max_corr"], r["max_corr_with"] = round(cv, 3), cn
        inc = self.incremental(col)
        r["incr"] = {b: round(v[0], 4) for b, v in inc.items()}
        r["raw_rank_ic"] = {b: round(v[1], 4) for b, v in inc.items()}
        vals = np.array([v[0] for v in inc.values()])
        r["score"] = round(float(abs(vals.mean())), 5)
        if abs(cv) >= MAX_RANK_CORR:
            return r | {"status": "correlated", "reason": f"rank correlation {cv:.2f} with {cn}"}
        if not (np.all(vals > 0) or np.all(vals < 0)):
            return r | {"status": "unstable", "reason": "incremental Rank IC changes sign across validation years"}
        if abs(vals.mean()) < MIN_INCR:
            return r | {"status": "weak", "reason": f"mean |incremental Rank IC| {abs(vals.mean()):.4f} < {MIN_INCR}"}
        return r | {"status": "screened"}


def _subtree_keys(node: dsl.Node) -> list[str]:
    return [dsl.to_string(s) for s in dsl.subtrees(node) if s.op not in ("field", "const") and dsl.size(s) >= 4]


def banned_subtrees(ledger: list[dict]) -> set[str]:
    cnt = Counter()
    for c in ledger:
        try:
            cnt.update(set(_subtree_keys(dsl.parse(c["expression"]))))
        except Exception:
            pass
    return {k for k, v in cnt.most_common(BAN_TOP) if v >= BAN_MIN_COUNT}


# =========================================================================== full check
RIDGE_LAMBDAS = (1e1, 1e3, 1e4, 1e5)


def _design(ws: Workspace, lib: dict[str, str], rows: np.ndarray) -> np.ndarray:
    tr = ws.segment["train"]
    x = np.empty((len(rows), len(lib)), dtype=np.float32)
    for j, e in enumerate(lib.values()):
        col = ws.column(e)
        med = np.nanmedian(col[tr][::4])
        mad = (np.nanmedian(np.abs(col[tr][::4] - med)) + 1e-12) * 1.4826
        x[:, j] = np.nan_to_num(np.clip((np.asarray(col[rows], dtype=np.float32) - med) / mad, -3, 3), nan=0.0)
    return x


def ridge_scores(ws: Workspace, lib: dict[str, str], lam: float) -> tuple[np.ndarray, np.ndarray]:
    """Pool-level check with a linear combiner: ridge regression of the day-standardised label on all library
    factors, fitted on training days (every 2nd day), scored by Rank IC in each validation year. Deterministic,
    so a single factor's contribution is not buried in seed noise."""
    from .pipeline import _zscore_by_day
    tr = ws.segment["train"] & (ws.day % TRAIN_DAY_STEP == 0)
    va = ws.segment["valid"]
    y = _zscore_by_day(ws.label, ws.day)
    trr = np.flatnonzero(tr & np.isfinite(y))
    xt = _design(ws, lib, trr)
    xt_mean = xt.mean(axis=0, dtype=np.float64).astype(np.float32)
    xt -= xt_mean                                                    # in place: one copy of the design in memory
    yt = (y[trr] - y[trr].mean()).astype(np.float32)
    gram = (xt.T @ xt).astype(np.float64)
    w = np.linalg.solve(gram + lam * np.eye(gram.shape[0]), (xt.T @ yt).astype(np.float64))
    del xt
    vr = np.flatnonzero(va)
    pred = np.full(len(ws.day), np.nan)
    pred[vr] = (_design(ws, lib, vr) - xt_mean) @ w.astype(np.float32)
    return np.array([[ws.ic(pred, b)["RankIC"] for b in VALID_BLOCKS]]), pred


def block_scores(ws: Workspace, lib: dict[str, str], seeds=SEEDS, lam: float | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Per-seed per-year validation Rank IC and the validation prediction of the full-check model.

    With ``lam`` set (the v2 default) the model is the ridge combiner; otherwise LightGBM over ``seeds``."""
    if lam is not None:
        return ridge_scores(ws, lib, lam)
    out, preds = [], []
    for s in seeds:
        f = ws.fit(list(lib.values()), list(lib), seed=s, train_day_step=TRAIN_DAY_STEP, predict=VALID_BLOCKS)
        out.append([ws.ic(f.pred, b)["RankIC"] for b in VALID_BLOCKS])
        preds.append(f.pred)
    return np.array(out), np.nanmean(preds, axis=0)


# =========================================================================== arm state
@dataclass
class Arm:
    path: Path
    state: dict = field(default_factory=dict)
    ledger: list = field(default_factory=list)

    @classmethod
    def open(cls, path) -> "Arm":
        path = Path(path)
        a = cls(path)
        if (path / "state.json").exists():
            a.state = json.loads((path / "state.json").read_text())
            if (path / "ledger.jsonl").exists():
                a.ledger = [json.loads(l) for l in (path / "ledger.jsonl").read_text().splitlines() if l.strip()]
        return a

    def save(self) -> None:
        self.path.mkdir(parents=True, exist_ok=True)
        (self.path / "state.json").write_text(json.dumps(self.state, indent=1, default=float))

    def log(self, rec: dict) -> None:
        self.ledger.append(rec)
        self.path.mkdir(parents=True, exist_ok=True)
        with open(self.path / "ledger.jsonl", "a") as fh:
            fh.write(json.dumps(rec, default=float) + "\n")

    @property
    def round(self) -> int:
        return len(self.state["rounds"]) + 1


def make_workspace(data_dir: str, pool: str, horizon: int, cache: str, threads: int = 1) -> Workspace:
    from . import data
    panel = data.load_qlib(Path(data_dir), pool)
    return Workspace(panel, SPLITS_V2, cache_dir=cache, threads=threads, horizon=horizon, locked=LOCKED_V2)


def null_deltas(ws: Workspace, lib: dict[str, str], base: np.ndarray, lam: float, draws: int = 6) -> np.ndarray:
    """Validation gain from adding a pure-noise column; the acceptance threshold is set from these."""
    out = []
    for k in range(draws):
        key = f"__raw:noise{k}"
        ws._cols[key] = np.random.default_rng(1000 + k).standard_normal(len(ws.day)).astype(np.float32)
        sc, _ = block_scores(ws, {**lib, f"NOISE{k}": key}, lam=lam)
        out.append(sc.mean(axis=0) - base)
        del ws._cols[key]
    return np.array(out)


def init_arm(arm: Arm, method: str, ws: Workspace, pool: str, horizon: int, null_draws: int = 6, **_) -> None:
    lib = alpha158_full()
    fits = {lam: block_scores(ws, lib, lam=lam) for lam in RIDGE_LAMBDAS}
    lam = max(fits, key=lambda l: fits[l][0].mean())                 # chosen once, on validation
    scores, pred = fits[lam]
    base = scores.mean(axis=0)
    nulls = null_deltas(ws, lib, base, lam, null_draws) if null_draws else np.zeros((1, len(VALID_BLOCKS)))
    null_sd = float(nulls.mean(axis=1).std(ddof=1)) if len(nulls) > 1 else 0.0
    arm.state = {"method": method, "pool": pool, "horizon": horizon, "library": lib, "origin": {k: "Alpha158" for k in lib},
                 "model": "ridge", "lambda": lam, "lambda_scan": {str(l): float(f[0].mean()) for l, f in fits.items()},
                 "base_blocks": base.tolist(), "null_deltas": nulls.tolist(), "null_sd": null_sd,
                 "threshold": max(float(nulls.mean() + 2 * null_sd), 0.0005),
                 "tree": {"R": {"parent": None, "hypothesis": "Alpha158 baseline (root)", "round": 0, "notes": [],
                                "n": 0, "n_screened": 0, "n_accepted": 0, "best_score": 0.0}},
                 "rounds": []}
    arm.path.mkdir(parents=True, exist_ok=True)
    np.save(arm.path / "base_pred.npy", pred)
    arm.save()


def _base_pred(arm: Arm, ws: Workspace) -> np.ndarray:
    p = arm.path / "base_pred.npy"
    if p.exists() and len(np.load(p, mmap_mode="r")) == len(ws.day):
        return np.load(p)
    _, pred = block_scores(ws, arm.state["library"], lam=arm.state.get("lambda"))
    np.save(p, pred)
    return pred


def run_round(arm: Arm, ws: Workspace, proposals: list[dict], meta: dict) -> dict:
    """proposals: [{"name", "expression", "description", "node"}]; screens, checks, accepts, logs."""
    t0 = time.time()
    st = arm.state
    scr = Screener(ws, st["library"], _base_pred(arm, ws))
    banned = banned_subtrees(arm.ledger)
    seen = {c["expression"] for c in arm.ledger}
    results = []
    for p in proposals[:CANDIDATES_PER_ROUND]:
        r = scr.check(str(p.get("expression", "")), banned)
        if r.get("status") == "screened" and r["expression"] in seen:
            r |= {"status": "repeat", "reason": "already tested in an earlier round"}
        r |= {"name": p.get("name", ""), "description": p.get("description", ""), "node": p.get("node", "")}
        results.append(r)
    passed = sorted([r for r in results if r["status"] == "screened"], key=lambda r: -r["score"])[:FULL_CHECKS]
    lam = st.get("lambda")
    base = np.array(st["base_blocks"])
    for r in passed:                                     # every full check is against the library as it stood
        sc, _ = block_scores(ws, {**st["library"], "_cand": r["expression"]}, lam=lam)
        delta = sc.mean(axis=0) - base
        r["delta"] = [round(float(d), 5) for d in delta]
        r["delta_mean"] = round(float(delta.mean()), 5)
        r["passed_full"] = bool(delta.mean() > st["threshold"] and (delta > 0).sum() >= 2)
        r["status"] = "checked_pass" if r["passed_full"] else "checked_fail"
    # greedy acceptance: best gain first, then re-check the others on top of the enlarged library
    queue = sorted([r for r in passed if r["passed_full"]], key=lambda r: -r["delta_mean"])
    accepted = []
    for i, r in enumerate(queue[:MAX_ACCEPT]):
        if i > 0:
            sc, _ = block_scores(ws, {**st["library"], "_cand": r["expression"]}, lam=lam)
            delta = sc.mean(axis=0) - np.array(st["base_blocks"])
            r["delta_after_earlier"] = [round(float(d), 5) for d in delta]
            if not (delta.mean() > st["threshold"] and (delta > 0).sum() >= 2):
                r["status"] = "checked_redundant"
                continue
            blocks = sc.mean(axis=0).tolist()
        else:
            blocks = (base + np.array(r["delta"])).tolist()
        name = re.sub(r"\W", "_", r["name"] or f"M{arm.round}").upper()[:32] or f"M{arm.round}"
        if name in st["library"]:
            name = f"{name}_{arm.round}"
        st["library"][name] = r["expression"]
        st["origin"][name] = f"round {arm.round}"
        st["base_blocks"] = blocks
        r["status"], r["library_name"] = "accepted", name
        accepted.append(name)
    if accepted:
        _, pred = block_scores(ws, st["library"], lam=lam)
        np.save(arm.path / "base_pred.npy", pred)
    accepted = ", ".join(accepted) or None
    for r in results:
        arm.log({"round": arm.round, "arm": st["method"], **r})
    rnd = {"round": arm.round, **meta, "n": len(results), "statuses": dict(Counter(r["status"] for r in results)),
           "accepted": accepted, "base_blocks": st["base_blocks"], "seconds": round(time.time() - t0, 1)}
    _update_tree(st, results, meta)
    st["rounds"].append(rnd)
    arm.save()
    return rnd


def _update_tree(st: dict, results: list[dict], meta: dict) -> None:
    tree = st["tree"]
    for r in results:
        nid = r.get("node")
        if nid not in tree:
            continue
        node = tree[nid]
        node["n"] += 1
        node["n_screened"] += r["status"] in ("screened", "checked_pass", "checked_fail", "checked_redundant", "accepted")
        node["n_accepted"] += r["status"] == "accepted"
        node["best_score"] = max(node["best_score"], r.get("score") or 0.0)
        if r.get("delta_mean") is not None:
            node["best_delta"] = max(node.get("best_delta", -1), r["delta_mean"])


# =========================================================================== LLM arm: tree + prompt
def ucb(st: dict, c: float = 0.004) -> list[tuple[str, float]]:
    tree = st["tree"]
    total = sum(n["n"] for n in tree.values()) + 1
    out = []
    for nid, n in tree.items():
        value = n["best_score"] + 0.02 * n["n_accepted"]
        out.append((nid, value + c * math.sqrt(math.log(total) / (n["n"] + 1))))
    return sorted(out, key=lambda kv: -kv[1])


SCENARIO_V2 = """You are a quantitative researcher mining formulaic alpha factors for China A-shares. The model already
uses all 158 Alpha158 factors; your job is to find factors that add information ON TOP of them.

Setting (fixed):
- Universe: {pool} index members on each day (point-in-time). Daily data.
- Target: return from the close of day t+1 to the close of day t+{hp1} ({h}-day holding), from factors known at
  the close of day t.
- Model used for decisions: a ridge regression on the whole library (Alpha158 + factors accepted so far), refitted
  for every check (fast and deterministic, so one factor's contribution is measurable). The final evaluation also
  reports LightGBM.
- Data shown to you: training 2008-2018 and three validation years (Y1, Y2, Y3, consecutive). Later periods exist
  and are never shown to you or used to make decisions.
- Screen (every candidate): formula size <= {max_size} nodes and depth <= {max_depth}; structural similarity to every
  library factor < {sim}; no over-used sub-formula (listed below); rank correlation with every library factor
  < {corr}; and *incremental Rank IC* - correlation with the part of the target the current model does not already
  predict - must have the same sign in Y1, Y2 and Y3 with a mean magnitude >= {minc}.
- Full check (best {fc} screened candidates per round): refit with the factor; accepted only if validation Rank IC
  rises by more than {thr:.4f} on average (set from adding pure-noise factors) and rises in at least 2 of the 3
  years. Up to {ma} factors can join per round: the best first, each further one re-checked on top of it.
"""

TASK_V2 = """== Your task (round {round}) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note (what the
   numbers showed). Notes are stored on the node permanently.
2. Expand exactly {k} nodes of the hypothesis tree (any node, including R for a new direction; you may expand
   the same node more than once). Use the UCB suggestions as a guide, not a rule; keep at least one expansion
   exploratory when recent rounds failed. Each expansion is a refined or new hypothesis with up to {m} factors that
   test it. Avoid re-testing formulas or close variants listed in the ledger, and avoid the over-used sub-formulas.

Reply with a single JSON object and nothing else:
{{
  "notes": [{{"node": "N3", "note": "..."}}],
  "expansions": [
    {{"parent": "R", "hypothesis": "one or two sentences", "reason": "why it should add to Alpha158",
      "factors": [{{"name": "UPPER_CASE", "description": "...", "expression": "..."}}]}}
  ]
}}"""


def alpha158_summary() -> str:
    return ("Alpha158 = 9 candlestick shapes (KMID, KLEN, KMID2, KUP, KUP2, KLOW, KLOW2, KSFT, KSFT2), 4 price ratios "
            "(OPEN0, HIGH0, LOW0, VWAP0) and 29 rolling features at windows 5/10/20/30/60: ROC, MA, STD, BETA (slope), "
            "RSQR, RESI, MAX, MIN, QTLU, QTLD, RANK, RSV, IMAX, IMIN, IMXD, CORR (close vs log volume), CORD (returns vs "
            "volume change), CNTP, CNTN, CNTD, SUMP, SUMN, SUMD, VMA, VSTD, WVMA, VSUMP, VSUMN, VSUMD.")


def build_prompt_v2(arm: Arm) -> str:
    st = arm.state
    pool = {"csi300": "CSI 300", "csi500": "CSI 500", "csi1000": "CSI 1000"}[st["pool"]]
    parts = [SCENARIO_V2.format(pool=pool, h=st["horizon"], hp1=st["horizon"] + 1, max_size=MAX_SIZE, max_depth=MAX_DEPTH,
                                sim=MAX_STRUCT_SIM, corr=MAX_RANK_CORR, minc=MIN_INCR, thr=st["threshold"], fc=FULL_CHECKS, ma=MAX_ACCEPT),
             "== Factor expression language ==\n" + dsl.reference(),
             "== Library ==\n" + alpha158_summary()]
    mined = [(n, e, o) for n, e in st["library"].items() if (o := st["origin"][n]) != "Alpha158"]
    if mined:
        led = {c.get("library_name"): c for c in arm.ledger if c.get("library_name")}
        parts[-1] += "\nAccepted so far:\n" + "\n".join(
            f"  {n} = {e}  ({o}; gain per year {led.get(n, {}).get('delta')})" for n, e, o in mined)
    b = st["base_blocks"]
    parts.append(f"Current validation Rank IC per year (Y1, Y2, Y3): {b[0]:.4f}, {b[1]:.4f}, {b[2]:.4f}; mean {np.mean(b):.4f}. "
                 f"Acceptance threshold: {st['threshold']:.4f}.")
    tree_lines = []
    for nid, n in st["tree"].items():
        line = (f"  {nid} (parent {n['parent']}, round {n['round']}): {n['hypothesis'][:140]} | tried {n['n']}, screened "
                f"{n['n_screened']}, accepted {n['n_accepted']}, best |incr| {n['best_score']:.4f}")
        if n.get("best_delta") is not None:
            line += f", best gain {n['best_delta']:+.4f}"
        if n["notes"]:
            line += "\n      notes: " + " / ".join(n["notes"][-3:])
        tree_lines.append(line)
    parts.append("== Hypothesis tree ==\n" + "\n".join(tree_lines))
    parts.append("UCB suggestions (node, score): " + ", ".join(f"{a} {v:.4f}" for a, v in ucb(st)[:6]))
    banned = banned_subtrees(arm.ledger)
    if banned:
        parts.append("== Over-used sub-formulas (any candidate containing one is rejected) ==\n" + "\n".join(f"  {s}" for s in sorted(banned)))
    if arm.ledger:
        cnt = Counter(c["status"] for c in arm.ledger)
        parts.append(f"== Ledger: {len(arm.ledger)} candidates so far: " + ", ".join(f"{k} {v}" for k, v in cnt.most_common()) + " ==")
        best = sorted([c for c in arm.ledger if c.get("score") is not None], key=lambda c: -c["score"])[:8]
        if best:
            parts.append("Strongest incremental signals so far:\n" + "\n".join(
                f"  {c['expression']}  incr {c.get('incr')}  [{c['status']}]" for c in best))
        last = [c for c in arm.ledger if c["round"] == arm.round - 1]
        lines = []
        for c in last:
            s = f"  [{c['node']}] {c.get('name', '')} = {c['expression']}  -> {c['status']}"
            if c.get("reason"):
                s += f" ({c['reason']})"
            if c.get("incr"):
                s += f"; incr Y1-Y3 {list(c['incr'].values())}"
            if c.get("delta"):
                s += f"; full-check gain per year {c['delta']}"
            lines.append(s)
        parts.append(f"== Previous round ({arm.round - 1}) ==\n" + "\n".join(lines))
    parts.append(TASK_V2.format(round=arm.round, k=EXPANSIONS, m=FACTORS_PER_EXPANSION))
    return "\n\n".join(parts) + "\n"


def parse_reply_v2(text: str) -> dict:
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        raise ValueError("no JSON object in reply")
    obj = json.loads(m.group(0))
    if not obj.get("expansions"):
        raise ValueError("reply has no expansions")
    return obj


def llm_round_v2(arm: Arm, ws: Workspace, text: str) -> dict:
    st = arm.state
    obj = parse_reply_v2(text)
    for n in obj.get("notes", []) or []:
        if n.get("node") in st["tree"] and n.get("note"):
            st["tree"][n["node"]]["notes"].append(str(n["note"])[:300])
    proposals, created = [], []
    for e in obj["expansions"][:EXPANSIONS]:
        parent = e.get("parent") if e.get("parent") in st["tree"] else "R"
        nid = f"N{len(st['tree'])}"
        st["tree"][nid] = {"parent": parent, "hypothesis": str(e.get("hypothesis", ""))[:400], "reason": str(e.get("reason", ""))[:400],
                           "round": arm.round, "notes": [], "n": 0, "n_screened": 0, "n_accepted": 0, "best_score": 0.0}
        created.append(nid)
        for f in (e.get("factors") or [])[:FACTORS_PER_EXPANSION]:
            proposals.append({"name": str(f.get("name", "")), "expression": str(f.get("expression", "")),
                              "description": str(f.get("description", "")), "node": nid})
    return run_round(arm, ws, proposals, {"expanded": created})


# =========================================================================== control arms
def random_proposals(arm: Arm, seed: int = 0) -> list[dict]:
    rng = random.Random(seed * 1_000_003 + arm.round)
    return [{"name": f"RND{arm.round}_{i}", "expression": random_expression(rng, depth=rng.choice((2, 3, 4)))}
            for i in range(CANDIDATES_PER_ROUND)]


WINDOWS = (3, 5, 10, 20, 30, 40, 60, 120)


def _replace(node: dsl.Node, target: int, new: dsl.Node, counter: list) -> dsl.Node:
    if counter[0] == target:
        counter[0] += 1
        return new
    counter[0] += 1
    args = tuple(_replace(a, target, new, counter) if isinstance(a, dsl.Node) else a for a in node.args)
    return dsl.Node(node.op, args)


def _subtree_list(node: dsl.Node) -> list[dsl.Node]:
    return list(dsl.subtrees(node))


def gp_proposals(arm: Arm, seed: int = 0) -> list[dict]:
    """Tournament selection on screen score; subtree crossover, subtree/window mutation, some fresh random."""
    rng = random.Random(seed * 7_919 + arm.round)
    pop = [c for c in arm.ledger if c.get("score") is not None and c["status"] not in ("invalid", "too_complex")]
    out, tries = [], 0
    while len(out) < CANDIDATES_PER_ROUND and tries < 20 * CANDIDATES_PER_ROUND:
        tries += 1
        u = rng.random()
        if len(pop) < 6 or u < 0.15:
            e = random_expression(rng, depth=rng.choice((2, 3, 4)))
        else:
            pick = lambda: max(rng.sample(pop, min(4, len(pop))), key=lambda c: c["score"])
            a = dsl.parse(pick()["expression"])
            subs = _subtree_list(a)
            i = rng.randrange(len(subs))
            if u < 0.6:
                b = dsl.parse(pick()["expression"])
                donor = rng.choice([s for s in _subtree_list(b) if s.op != "const"] or [b])
                new = _replace(a, i, donor, [0])
            elif u < 0.85:
                new = _replace(a, i, dsl.parse(random_expression(rng, depth=2)), [0])
            else:
                s = dsl.to_string(a)
                nums = list(re.finditer(r"(?<=, )\d+(?=\))", s))
                if not nums:
                    continue
                mnum = rng.choice(nums)
                s = s[:mnum.start()] + str(rng.choice(WINDOWS)) + s[mnum.end():]
                new = dsl.parse(s)
            e = dsl.to_string(new)
        try:
            n = dsl.parse(e)
            if dsl.max_lookback(n) > 252 or dsl.size(n) > MAX_SIZE:
                continue
        except dsl.DSLError:
            continue
        out.append({"name": f"GP{arm.round}_{len(out)}", "expression": e})
    return out


# =========================================================================== CLI
def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="python -m fagent.v2")
    ap.add_argument("command", choices=["init", "prompt", "respond", "random", "gp"])
    ap.add_argument("--run", required=True)
    ap.add_argument("--pool", default="csi300")
    ap.add_argument("--horizon", type=int, default=1)
    ap.add_argument("--rounds", type=int, default=1)
    ap.add_argument("--file")
    ap.add_argument("--data", default="~/.qlib/qlib_data/cn_data_recent", help="recent community dataset (see data.RECENT_URL)")
    ap.add_argument("--cache", default=".cache/factors_v2")
    ap.add_argument("--threads", type=int, default=1)
    args = ap.parse_args(argv)
    arm = Arm.open(args.run)
    ws = make_workspace(args.data, arm.state.get("pool", args.pool), arm.state.get("horizon", args.horizon), args.cache, args.threads)
    if not arm.state:
        method = {"random": "random", "gp": "gp"}.get(args.command, "llm")
        init_arm(arm, method, ws, args.pool, args.horizon)
        print("initialised", args.run, "base", np.round(arm.state["base_blocks"], 4), "threshold", round(arm.state["threshold"], 5))
        if args.command == "init":
            return
    show = lambda r: print(f"round {r['round']}: {r['statuses']} accepted={r['accepted']} base={np.round(r['base_blocks'], 4)} ({r['seconds']}s)", flush=True)
    if args.command == "prompt":
        p = arm.path / "prompts" / f"round_{arm.round:02d}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(build_prompt_v2(arm))
        print(p)
    elif args.command == "respond":
        text = Path(args.file).read_text()
        rp = arm.path / "responses" / f"round_{arm.round:02d}.txt"
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(text)
        show(llm_round_v2(arm, ws, text))
    else:
        gen = random_proposals if args.command == "random" else gp_proposals
        for _ in range(args.rounds):
            show(run_round(arm, ws, gen(arm), {}))


if __name__ == "__main__":
    main()
