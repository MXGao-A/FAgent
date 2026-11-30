import json

import numpy as np
import pytest

from fagent import config, data, dsl
from fagent.evaluate import libraries, parse_key, result_key
from fagent.screening import screen
from fagent.search import Arm, build_prompt, gp_proposals, llm_round, new_state, random_proposals, run_round
from fagent.workspace import Workspace

SPL = {"train": ("2012-01-01", "2013-12-31"), "valid": ("2014-01-01", "2014-06-30"),
       "y2019": ("2014-01-01", "2014-04-30"), "y2020": ("2014-05-01", "2014-08-31"), "y2021": ("2014-09-01", "2014-12-31"),
       "test": ("2015-04-01", "2015-06-30")}
LIB = {"KLEN": "(high-low)/open", "STD5": "ts_std(close,5)/close"}


@pytest.fixture(scope="module")
def ws():
    return Workspace(data.synthetic(n_days=950, n_stocks=60), SPL, horizon=1, locked=("test",))


def test_test_period_is_locked(ws):
    with pytest.raises(PermissionError):
        ws.ic(np.zeros(len(ws.day)), "test")
    ws2 = Workspace(ws.panel, SPL, horizon=1, locked=("test",))
    ws2.unlock("test")
    ws2.ic(np.random.default_rng(0).normal(size=len(ws2.day)), "test")


def test_screen_statuses(ws):
    nodes = {k: dsl.parse(v) for k, v in LIB.items()}
    assert screen(ws, LIB, "ts_mean(close, 300)", set(), nodes)["status"] == "invalid"
    assert screen(ws, LIB, "(high - low) / open", set(), nodes)["status"] == "unoriginal"
    assert screen(ws, LIB, "-ts_sum(returns * volume, 5)", {"ts_sum((returns * volume), 5)"}, nodes)["status"] == "overused"
    good = screen(ws, LIB, "-ts_sum(returns, 5)", set(), nodes)      # the planted reversal
    assert good["status"] == "screened" and all(v > 0 for v in good["rank_ic"].values())
    assert set(good["long_bp"]) == set(config.SCREEN_YEARS)


def test_llm_round(ws, tmp_path):
    st = new_state("llm", "csi300", config.HORIZONS["1d"], rule="correlation")
    st["library"], st["origin"], st["family"] = dict(LIB), {k: "seed" for k in LIB}, {k: k for k in LIB}
    arm = Arm(tmp_path / "a", st)
    prompt = build_prompt(arm)
    assert "2022" not in prompt and "2023" not in prompt              # the test period is never shown to the model
    reply = {"notes": [], "expansions": [{"op": "explore", "parent": "R", "hypothesis": "reversal", "reason": "x", "factors": [
        {"name": "REV5", "expression": "-ts_sum(returns, 5)"},
        {"name": "REV5B", "expression": "-ts_sum(returns, 5) * 2"},  # same ranks: must not join
        {"name": "BAD", "expression": "ts_mean(close, 0)"}]}]}
    r = llm_round(arm, ws, json.dumps(reply))
    status = {c["name"]: c["status"] for c in arm.ledger}
    assert status["REV5"] == "accepted" and status["BAD"] == "invalid"
    assert status["REV5B"] in ("correlated", "unoriginal")
    assert r["library_size"] == 3 and arm.state["tree"]["N1"]["n"] == 3
    assert "REV5" in Arm.open(tmp_path / "a").state["library"]                  # saved to disk


def test_control_generators_are_valid_and_deterministic():
    props = random_proposals(3, 30)
    assert len(props) == 30 and props == random_proposals(3, 30)
    for p in props:
        dsl.parse(p["expression"])
    ledger = [{"expression": p["expression"], "score": i * 0.001, "status": "weak"} for i, p in enumerate(props)]
    gp = gp_proposals(ledger, 4, 30)
    assert len(gp) == 30 and gp == gp_proposals(ledger, 4, 30)
    for p in gp:
        assert dsl.size(dsl.parse(p["expression"])) <= config.RULES.max_size


def test_control_round(ws, tmp_path):
    arm = Arm(tmp_path / "r", new_state("random", "csi300", config.HORIZONS["1d"], rule="correlation"))
    r = run_round(arm, ws, random_proposals(arm.round, arm.per_round), {})
    assert r["n"] == config.SIZE.candidates and len(arm.ledger) == config.SIZE.candidates


def test_result_keys_round_trip():
    k = result_key("local", "csi1000", "1d", "Alpha158 + LLM", "lgb", 3)
    assert parse_key(k) == {"data": "local", "pool": "csi1000", "horizon": "1d", "library": "Alpha158 + LLM",
                            "model": "lgb", "seed": 3}
    assert parse_key(result_key("local", "csi300", "5d", "LLM", "ridge"))["seed"] is None


def test_library_registry_uses_the_shipped_runs():
    libs = libraries("csi300", "1d")
    assert {"Alpha158", "QuantaAlpha seeds", "LLM", "GP", "Alpha158 + LLM", "LLM (mined on 5d)"} <= set(libs)
    assert len(libs["Alpha158"]) == 158 and len(libs["QuantaAlpha seeds"]) == 20
    assert set(libs["Alpha158"]) <= set(libs["Alpha158 + LLM"])
    c = libraries("csi1000", "1d")
    assert "GP" in c and "LLM (mined on 5d)" in c
