import json

import numpy as np
import pytest

from fagent import agent, data, experiment
from fagent.demo import REPLY, SEED_LIBRARY, SPLITS
from fagent.pipeline import Splits, Workspace


@pytest.fixture(scope="module")
def ws():
    return Workspace(data.synthetic(n_days=900, n_stocks=60), SPLITS)


def test_test_period_is_locked(ws):
    with pytest.raises(PermissionError):
        ws.ic(np.zeros(len(ws.day)), "test")
    with pytest.raises(PermissionError):
        ws.to_frame(np.zeros(len(ws.day)), "test")


def test_prompt_never_mentions_the_test_period(tmp_path, ws):
    run = agent.Run(tmp_path)
    run.state = {"method": "llm", "library": SEED_LIBRARY, "origin": {k: "seed" for k in SEED_LIBRARY},
                 "best": {"IC": .04, "ICIR": .3, "RankIC": .04, "ARR": .1, "IR": 1., "MDD": -.1},
                 "baseline": {"IC": .04, "ICIR": .3, "RankIC": .04, "ARR": .1, "IR": 1., "MDD": -.1}, "notes": [], "trials": []}
    prompt = agent.build_prompt(run, Splits())
    assert "2017" not in prompt and "2020" not in prompt
    assert "2008-01-01 to 2014-12-31" in prompt


def test_parse_response_tolerates_fences():
    obj = agent.parse_response("Here you go:\n```json\n" + json.dumps(REPLY) + "\n```")
    assert obj["factors"][0]["name"] == "REV5"


def test_experiment_rules(ws):
    lib = dict(SEED_LIBRARY)
    best, _ = experiment.evaluate_library(ws, lib, seeds=(0,))
    cands = [experiment.Candidate("BAD", "ts_mean(close, -1)"), experiment.Candidate("DUP", "(high - low) / open * 2"),
             experiment.Candidate("REV5", "-ts_sum(returns, 5)")]
    res = experiment.run(ws, lib, best, cands, seeds=(0,))
    status = {c.name: c.status for c in res.candidates}
    assert status == {"BAD": "invalid", "DUP": "duplicate", "REV5": "ok"}
    assert list(res.added) == ["REV5"]
    assert res.metrics is not None and res.accepted == experiment.better(res.metrics, best)


def test_random_expressions_are_valid():
    import random
    from fagent import dsl
    rng = random.Random(0)
    for _ in range(50):
        dsl.parse(agent.random_expression(rng))
