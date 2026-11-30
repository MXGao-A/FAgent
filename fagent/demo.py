"""Offline end-to-end run on a small synthetic market: search (random, GP and one canned LLM reply), then the final
evaluation with LightGBM and the portfolio backtest. Takes a few seconds; the numbers say nothing about real markets.

    python -m fagent demo
"""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from . import config, data
from .evaluate import evaluate_library
from .search import Arm, build_prompt, gp_proposals, llm_round, new_state, random_proposals, run_round
from .workspace import Workspace

# The synthetic market covers 2012-01 .. 2015-06; the real periods are mapped onto it.
DEMO_SPLITS = {
    "train": ("2012-01-02", "2013-12-31"), "valid": ("2014-01-01", "2014-06-30"),
    "y2019": ("2012-07-01", "2012-12-31"), "y2020": ("2013-01-01", "2013-06-30"), "y2021": ("2013-07-01", "2013-12-31"),
    "test": ("2014-07-01", "2015-06-30"),
}

CANNED_REPLY = json.dumps({"notes": [], "expansions": [
    {"op": "explore", "parent": "R", "second_parent": "", "hypothesis": "Short-term losers rebound.",
     "reason": "Liquidity providers are paid for absorbing selling pressure.",
     "factors": [{"name": "REV5", "expression": "-ts_sum(returns, 5)", "mechanism": "recent losers rank top"},
                 {"name": "REV10", "expression": "-ts_mean(returns, 10)", "mechanism": "slower variant"}]},
    {"op": "explore", "parent": "R", "second_parent": "", "hypothesis": "Calm stocks earn more per unit of risk.",
     "reason": "Low-volatility anomaly.",
     "factors": [{"name": "LOWVOL20", "expression": "-ts_std(returns, 20)", "mechanism": "lowest volatility ranks top"}]},
]})


def main() -> None:
    panel = data.synthetic()
    ws = Workspace(panel, DEMO_SPLITS, horizon=1, label="close", locked=("test",))
    hz = config.HORIZONS["1d"]
    with tempfile.TemporaryDirectory() as tmp:
        llm = Arm(Path(tmp) / "llm", new_state("llm", "csi300", hz, rule="correlation"))
        prompt = build_prompt(llm)
        print(f"LLM prompt for round 1: {len(prompt):,} characters")
        r = llm_round(llm, ws, CANNED_REPLY)
        print(f"LLM round (canned reply): {r['statuses']} -> library {r['library_size']}")

        rnd = Arm(Path(tmp) / "random", new_state("random", "csi300", hz, rule="correlation"))
        for _ in range(2):
            r = run_round(rnd, ws, random_proposals(rnd.round, rnd.per_round), {})
            print(f"random round {r['round']}: {r['statuses']} -> library {r['library_size']}")
        gp = Arm(Path(tmp) / "gp", new_state("gp", "csi300", hz, rule="correlation"))
        for _ in range(2):
            r = run_round(gp, ws, gp_proposals(gp.ledger, gp.round, gp.per_round), {})
            print(f"GP round {r['round']}: {r['statuses']} -> library {r['library_size']}")

        for name, arm in (("LLM", llm), ("random", rnd), ("GP", gp)):
            _, res = evaluate_library(ws, arm.state["library"], hz)
            m = res["test"]
            print(f"final evaluation, {name:6s} library ({len(arm.state['library'])} factors): "
                  f"test Rank IC {m['RankIC']:.3f}, excess {m['ARR']:.1%}/yr")
    print("demo finished; synthetic numbers carry no information about real markets")


if __name__ == "__main__":
    main()
