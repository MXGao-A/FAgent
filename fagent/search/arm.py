"""One search arm (LLM, random or GP): its factor library, its ledger of every candidate, and one round of screening.

On disk an arm is a folder:

    state.json      library, where each factor came from, its family, per-round statistics, the hypothesis tree
    ledger.jsonl    one line per candidate ever proposed, with every number the screen computed and its status

A round takes a list of proposals, screens each one (fagent.screening), then adds the survivors strongest first,
rejecting any that is too correlated with the library or whose family is already full.
"""
from __future__ import annotations

import json
import re
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from .. import config, dsl
from ..factor_sets import ALPHA158_20
from ..screening import banned_subtrees, screen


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

    @property
    def per_round(self) -> int:
        return self.state.get("per_round") or config.SIZE.candidates


def new_state(method: str, pool: str, horizon: config.Horizon, screen_end: str | None = None,
              per_round: int | None = None, all_fields: bool = False) -> dict:
    """A fresh arm: QuantaAlpha's 20 seed factors, each its own family until families are assigned."""
    lib = dict(ALPHA158_20)
    return {"method": method, "pool": pool, "horizon": horizon.days, "label": horizon.label,
            "start": config.POOL_START[pool], "screen_end": screen_end, "per_round": per_round, "all_fields": all_fields,
            "library": lib, "origin": {k: "seed" for k in lib}, "family": {k: k for k in lib}, "stats": {},
            "tree": {"R": {"parent": None, "hypothesis": "Alpha158(20) seed library (root)", "round": 0, "notes": [],
                           "n": 0, "n_screened": 0, "n_accepted": 0, "best_score": 0.0}},
            "rounds": []}


def assign_seed_families(ws, st: dict, rules: config.ScreenRules = config.RULES) -> None:
    """Group the seeds into families once (the seeds are correlated, e.g. RSV5 / RSV10)."""
    fam = {}
    for n, e in st["library"].items():
        best = max(((fam[m], abs(ws.similarity(e, st["library"][m]))) for m in fam if fam[m] == m),
                   key=lambda kv: kv[1], default=(None, 0))
        fam[n] = best[0] if best[1] >= rules.family_corr else n
    st["family"] = fam


def update_tree(st: dict, results: list[dict]) -> None:
    """Credit each hypothesis node with how its factors fared (used to pick nodes to mutate and cross)."""
    tree = st["tree"]
    for r in results:
        node = tree.get(r.get("node"))
        if node is None:
            continue
        node["n"] += 1
        node["n_screened"] += r["status"] in ("screened", "accepted")
        node["n_accepted"] += r["status"] == "accepted"
        node["best_score"] = max(node["best_score"], r.get("score") or 0.0)


def run_round(arm: Arm, ws, proposals: list[dict], meta: dict, rules: config.ScreenRules = config.RULES) -> dict:
    """Screen ``proposals``, add the qualifying ones to the library, log everything, save the arm."""
    t0 = time.time()
    st = arm.state
    if not st.get("families_ready"):
        assign_seed_families(ws, st, rules)
        st["families_ready"] = True
    banned = banned_subtrees(arm.ledger, rules)
    seen = {c["expression"] for c in arm.ledger}
    nodes = {n: dsl.parse(e) for n, e in st["library"].items()}
    results = []
    for p in proposals[:arm.per_round]:
        r = screen(ws, st["library"], str(p.get("expression", "")), banned, nodes, rules)
        if r["status"] == "screened" and r["expression"] in seen:
            r |= {"status": "repeat", "reason": "already tested in an earlier round"}
        r |= {"name": p.get("name", ""), "description": p.get("description", ""), "node": p.get("node", "")}
        results.append(r)

    accepted = []
    for r in sorted([r for r in results if r["status"] == "screened"], key=lambda r: -r["score"]):
        corr = {n: ws.similarity(r["expression"], e) for n, e in st["library"].items()}
        cn, cv = max(corr.items(), key=lambda kv: abs(kv[1]))
        r["max_corr"], r["max_corr_with"] = round(cv, 3), cn
        if abs(cv) >= rules.max_corr:
            r["status"], r["reason"] = "correlated", f"rank correlation {cv:.2f} with {cn}"
            continue
        family = st["family"][cn] if abs(cv) >= rules.family_corr else None
        if family is not None:
            size = sum(1 for f in st["family"].values() if f == family)
            if size >= rules.family_cap:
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
    update_tree(st, results)
    rnd = {"round": arm.round, **meta, "n": len(results), "statuses": dict(Counter(r["status"] for r in results)),
           "accepted": len(accepted), "library_size": len(st["library"]),
           "families": len(set(st["family"].values())), "seconds": round(time.time() - t0, 1)}
    st["rounds"].append(rnd)
    arm.save()
    return rnd
