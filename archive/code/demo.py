"""Offline end-to-end check on a synthetic market (no download, no LLM, about a minute).

Runs the whole pipeline - expression language, LightGBM, top-k backtest, one research round with a scripted
"reply" and one random-search round - on random data with a planted short-term reversal. The numbers are not
evidence of anything; the demo only shows that every piece runs.
"""
from __future__ import annotations

import json
import tempfile

from . import agent, data, experiment
from .pipeline import Splits, Workspace

SPLITS = Splits(train=("2012-01-01", "2013-12-31"), valid=("2014-01-01", "2014-06-30"), test=("2014-07-01", "2015-06-30"))
SEED_LIBRARY = {"KLEN": "(high-low)/open", "STD5": "ts_std(close,5)/close", "CORR10": "ts_corr(close,log(volume+1),10)"}
REPLY = {"feedback": "", "notes": ["demo"], "hypothesis": "Short-term returns reverse.", "reason": "planted in the data",
         "factors": [{"name": "REV5", "description": "5-day reversal", "expression": "-ts_sum(returns, 5)"},
                     {"name": "BAD", "description": "invalid on purpose", "expression": "ts_mean(close, -3)"}]}


def main() -> None:
    panel = data.synthetic(n_days=900, n_stocks=80)
    ws = Workspace(panel, SPLITS)
    with tempfile.TemporaryDirectory() as tmp:
        run = agent.Run(tmp)
        run.init("llm", ws, SEED_LIBRARY)
        print("seed library   ", agent._fmt(run.state["best"]))
        prompt = agent.build_prompt(run, SPLITS)
        print(f"prompt         {len(prompt):,} characters")
        trial = agent.llm_round(run, ws, json.dumps(REPLY))
        for c in trial["candidates"]:
            print(f"  {c['name']:5s} {c['status']:8s} {c.get('error', '')}{'' if c.get('valid_rank_ic') is None else 'valid Rank IC %+.3f' % c['valid_rank_ic']}")
        print("with REV5      ", agent._fmt(trial["metrics"]), "->", "accepted" if trial["accepted"] else "rejected")
        rnd = agent.Run(tmp + "/random")
        rnd.init("random", ws, SEED_LIBRARY)
        t = agent.random_round(rnd, ws)
        print("random round   ", [c["status"] for c in t["candidates"]], "->", "accepted" if t["accepted"] else "rejected")
    print("demo finished; synthetic numbers carry no information about real markets")


if __name__ == "__main__":
    main()
