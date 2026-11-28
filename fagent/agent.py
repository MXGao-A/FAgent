"""The research loop: propose -> implement -> evaluate -> reflect, repeated.

The structure follows RD-Agent's factor loop (hypothesis generation, implementation, backtest, feedback,
SOTA library) with two ideas from FinCon kept from the original version of this repository: the agent writes
an explicit feedback on its previous experiment before it proposes the next one, and it keeps a short list of
*research notes* (FinCon's "conceptual verbal reinforcement") that is carried from round to round and that it
may rewrite as evidence accumulates.

Each round is one stateless LLM call. Everything the model knows about the run is in the prompt, which is
saved verbatim with the raw response (``runs/<name>/prompts``, ``runs/<name>/responses``), so a run can be
audited and replayed without the model.

Search methods:
  ``llm``     the agent above
  ``random``  random expressions from the same grammar, same budget, same acceptance rule (control arm)
"""
from __future__ import annotations

import json
import random
import re
from pathlib import Path

from . import dsl, experiment
from .alpha158 import alpha20
from .experiment import Candidate
from .pipeline import Splits, Workspace

FACTORS_PER_ROUND = 3


# --------------------------------------------------------------------------- run state
class Run:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.file = self.path / "state.json"
        self.state = json.loads(self.file.read_text()) if self.file.exists() else None

    def init(self, method: str, ws: Workspace, seed_library: dict[str, str] | None = None) -> None:
        library = dict(seed_library or alpha20())
        metrics, _ = experiment.evaluate_library(ws, library)
        self.state = {"method": method, "library": library, "origin": {k: "Alpha20" for k in library},
                      "best": metrics, "baseline": metrics, "notes": [], "trials": []}
        self.save()

    def save(self) -> None:
        self.path.mkdir(parents=True, exist_ok=True)
        self.file.write_text(json.dumps(self.state, indent=1, default=float))

    @property
    def round(self) -> int:
        return len(self.state["trials"]) + 1

    def record(self, hypothesis: dict, result: experiment.Result) -> dict:
        trial = {"round": self.round, **hypothesis,
                 "candidates": [c.brief() for c in result.candidates],
                 "metrics": result.metrics, "best_before": dict(self.state["best"]),
                 "accepted": result.accepted, "seconds": round(result.seconds, 1)}
        if result.accepted:
            for name, expr in result.added.items():
                self.state["library"][name] = expr
                self.state["origin"][name] = f"round {self.round}"
            self.state["best"] = result.metrics
        self.state["trials"].append(trial)
        self.save()
        return trial


# --------------------------------------------------------------------------- prompt
SCENARIO = """You are a quantitative researcher mining formulaic alpha factors for China A-shares.

Setting (fixed; you cannot change it):
- Universe: CSI 300 index members on each day (point-in-time membership). Daily data.
- Target: the return from the close of day t+1 to the close of day t+2, i.e. factors computed after the
  close of day t predict the next day's return of a position opened at the next close.
- Model: LightGBM with fixed hyper-parameters, trained on all factors in the library at once. Each factor is
  robust-z-scored on the training period; missing values become 0.
- Portfolio: hold the 50 highest-scored stocks, replace at most 5 per day; 5 bp buy / 15 bp sell costs;
  stocks at the daily price limit or suspended cannot trade. Benchmark: CSI 300 index.
- Periods: train {train}, validation {valid}. A later test period exists but is never shown to you.
- Results you receive are validation-period numbers: IC / Rank IC of the model's score against the target, and
  the portfolio's annualised excess return over the benchmark after costs (ARR), its information ratio (IR)
  and maximum drawdown (MDD).
- New factors are added to the library only if validation IC AND validation ARR both improve on the best so
  far. Factors with an average daily rank correlation of 0.99 or more with an existing factor are rejected as
  duplicates.
"""

TASK = """Your task this round:
1. If there is a previous round, write feedback on it: what the numbers show, whether they support the
   hypothesis, and what follows.
2. Update your research notes: at most 8 short, concrete statements you believe are supported by the
   evidence so far (what works, what does not, what to try). They are shown to you again next round; you
   may keep, edit, merge or delete notes. Do not record things you have not seen evidence for.
3. Propose ONE hypothesis and 1-{k} factors that test it. Prefer simple, economically motivated factors
   first; increase complexity only when the evidence suggests it. Do not re-propose factors that are already
   in the library or were already rejected, and switch direction after repeated failures.

Write every factor as one expression in the factor expression language above. Give each a short UPPER_CASE name.

Reply with a single JSON object and nothing else:
{{
  "feedback": "feedback on the previous round (empty string in round 1)",
  "notes": ["note 1", "note 2"],
  "hypothesis": "one or two sentences",
  "reason": "why you expect this to work, two or three sentences",
  "factors": [{{"name": "NAME", "description": "what it measures", "expression": "..."}}]
}}"""


def _fmt(m: dict | None) -> str:
    if not m:
        return "not evaluated"
    return (f"IC {m['IC']:.4f}, ICIR {m['ICIR']:.3f}, Rank IC {m['RankIC']:.4f}, ARR {m['ARR']:+.2%}, "
            f"IR {m['IR']:.2f}, MDD {m['MDD']:.2%}")


def _fmt_candidate(c: dict) -> str:
    s = f"  - {c['name']} = {c['expression']}  [{c['status']}]"
    if c.get("error"):
        s += f" {c['error']}"
    if c.get("train_rank_ic") is not None:
        s += f"; single-factor Rank IC train {c['train_rank_ic']:+.4f}, valid {c['valid_rank_ic']:+.4f}"
    if c.get("max_corr") is not None and c["status"] != "duplicate":
        s += f"; max corr {c['max_corr']:+.2f} with {c['max_corr_with']}"
    return s


def build_prompt(run: Run, splits: Splits = Splits()) -> str:
    st = run.state
    parts = [SCENARIO.format(train=" to ".join(splits.train), valid=" to ".join(splits.valid)),
             "== Factor expression language ==\n" + dsl.reference()]
    lib = "\n".join(f"  {n} = {e}   ({st['origin'][n]})" for n, e in st["library"].items())
    parts.append(f"== Current factor library ({len(st['library'])} factors) ==\n{lib}\n\n"
                 f"Best validation result so far: {_fmt(st['best'])}\n"
                 f"Starting point (Alpha20 library): {_fmt(st['baseline'])}")
    if st["notes"]:
        parts.append("== Your research notes from the previous round ==\n" + "\n".join(f"- {n}" for n in st["notes"]))
    if st["trials"]:
        hist = []
        for t in st["trials"]:
            verdict = "ACCEPTED into the library" if t["accepted"] else "not accepted"
            hist.append(f"Round {t['round']}: {t['hypothesis']}\n" + "\n".join(_fmt_candidate(c) for c in t["candidates"])
                        + f"\n  library + new factors: {_fmt(t['metrics'])} -> {verdict}")
        parts.append("== Experiment history (oldest first) ==\n" + "\n\n".join(hist))
        last = st["trials"][-1]
        parts.append(f"== Previous round (round {last['round']}) in detail ==\nHypothesis: {last['hypothesis']}\n"
                     f"Reason: {last.get('reason', '')}\nBest before it: {_fmt(last['best_before'])}\n"
                     f"Result: {_fmt(last['metrics'])}\nDecision: {'accepted' if last['accepted'] else 'not accepted'}")
    parts.append(f"== This is round {run.round} ==\n" + TASK.format(k=FACTORS_PER_ROUND))
    return "\n\n".join(parts) + "\n"


def parse_response(text: str) -> dict:
    """Extract the JSON object from a model reply (tolerates code fences and surrounding prose)."""
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        raise ValueError("no JSON object in the response")
    obj = json.loads(m.group(0))
    factors = obj.get("factors") or []
    if not isinstance(factors, list) or not factors:
        raise ValueError("response has no factors")
    obj["factors"] = factors[:FACTORS_PER_ROUND]
    obj["notes"] = [str(n) for n in (obj.get("notes") or [])][:8]
    return obj


# --------------------------------------------------------------------------- one round per method
def llm_round(run: Run, ws: Workspace, response_text: str) -> dict:
    """Ingest the model's reply to the current prompt, run the experiment and record it."""
    obj = parse_response(response_text)
    run.state["notes"] = obj["notes"]
    cands = [Candidate(re.sub(r"\W", "_", str(f.get("name", f"F{i}"))).upper()[:40] or f"F{i}",
                       str(f.get("expression", "")), str(f.get("description", ""))) for i, f in enumerate(obj["factors"])]
    result = experiment.run(ws, run.state["library"], run.state["best"], cands)
    hyp = {"hypothesis": obj.get("hypothesis", ""), "reason": obj.get("reason", ""), "feedback": obj.get("feedback", "")}
    return run.record(hyp, result)


BASE_FIELDS = ("open", "high", "low", "close", "volume", "vwap", "returns", "dollar_volume")
GEN_FIELDS = BASE_FIELDS          # set to dsl.FIELDS for runs that give the LLM the context fields too


def random_expression(rng: random.Random, depth: int = 3) -> str:
    """A random well-formed expression from the same grammar the agent uses."""
    windows = (3, 5, 10, 20, 40, 60, 120)
    fields = GEN_FIELDS

    def gen(d: int) -> str:
        if d == 0 or rng.random() < 0.25:
            return rng.choice(fields)
        kind = rng.random()
        if kind < 0.45:
            op = rng.choice(("delta", "pct_change", "ts_mean", "ts_std", "ts_min", "ts_max", "ts_rank", "ts_zscore",
                             "ts_skew", "ts_argmax", "ts_argmin", "decay_linear", "ema", "ts_slope", "ts_rsquare", "ts_resi"))
            return f"{op}({gen(d - 1)}, {rng.choice(windows)})"
        if kind < 0.6:
            op = rng.choice(("ts_corr", "ts_cov"))
            return f"{op}({gen(d - 1)}, {gen(d - 1)}, {rng.choice(windows[1:])})"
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


def random_round(run: Run, ws: Workspace, seed: int = 0) -> dict:
    rng = random.Random(seed * 100003 + run.round)
    cands = [Candidate(f"RND{run.round}_{i}", random_expression(rng)) for i in range(FACTORS_PER_ROUND)]
    result = experiment.run(ws, run.state["library"], run.state["best"], cands)
    return run.record({"hypothesis": "random expressions", "reason": "", "feedback": ""}, result)

