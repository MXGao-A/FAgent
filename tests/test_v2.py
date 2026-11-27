import json

import numpy as np
import pytest

from fagent import data, dsl, v2
from fagent.pipeline import Workspace

SPL = {"train": ("2012-01-01", "2013-12-31"), "v2019": ("2014-01-01", "2014-04-30"), "v2020": ("2014-05-01", "2014-08-31"),
       "v2021": ("2014-09-01", "2014-12-31"), "gate": ("2015-01-01", "2015-03-31"), "test": ("2015-04-01", "2015-06-30"),
       "clean": ("2015-07-01", "2015-08-31")}
LIB = {"KLEN": "(high-low)/open", "STD5": "ts_std(close,5)/close", "CORR10": "ts_corr(close,log(volume+1),10)"}


@pytest.fixture(scope="module")
def ws():
    return Workspace(data.synthetic(n_days=950, n_stocks=60), SPL, horizon=1, locked=("gate", "test", "clean"))


def test_locked_periods(ws):
    for seg in ("gate", "test", "clean"):
        with pytest.raises(PermissionError):
            ws.ic(np.zeros(len(ws.day)), seg)


def test_screener_finds_planted_reversal_and_rejects_noise(ws):
    _, pred = v2.block_scores(ws, LIB, seeds=(0,))
    scr = v2.Screener(ws, LIB, pred)
    good = scr.check("-ts_sum(returns, 5)", set())
    assert good["status"] == "screened" and all(v > 0 for v in good["incr"].values())
    assert scr.check("(high - low) / open", set())["status"] == "unoriginal"
    assert scr.check("ts_mean(close, 300)", set())["status"] == "invalid"
    assert scr.check("-ts_sum(returns * volume, 5)", {"ts_sum((returns * volume), 5)"})["status"] == "overused"


def test_round_logs_every_candidate(ws, tmp_path, monkeypatch):
    monkeypatch.setattr(v2, "SEEDS", (0,))
    arm = v2.Arm.open(tmp_path / "arm")
    monkeypatch.setattr(v2, "alpha158_full", lambda: dict(LIB))
    v2.init_arm(arm, "llm", ws, "csi300", 1, noise_seeds=(0, 1), null_draws=2)
    reply = {"notes": [], "expansions": [{"parent": "R", "hypothesis": "reversal", "reason": "x",
             "factors": [{"name": "REV5", "expression": "-ts_sum(returns, 5)"}, {"name": "BAD", "expression": "ts_mean(close, -1)"}]}]}
    prompt = v2.build_prompt_v2(arm)
    assert "2023" not in prompt and "2026" not in prompt and "2022" not in prompt
    r = v2.llm_round_v2(arm, ws, json.dumps(reply))
    assert r["n"] == 2 and len(arm.ledger) == 2
    assert {c["status"] for c in arm.ledger} >= {"invalid"}
    assert "N1" in arm.state["tree"] and arm.state["tree"]["N1"]["n"] == 2


def test_control_arms_make_valid_formulas(tmp_path):
    arm = v2.Arm(tmp_path, {"rounds": []}, [])
    for p in v2.random_proposals(arm):
        dsl.parse(p["expression"])
    arm.ledger = [{"expression": e["expression"], "score": i * 0.001, "status": "weak"} for i, e in enumerate(v2.random_proposals(arm))]
    props = v2.gp_proposals(arm)
    assert len(props) == v2.CANDIDATES_PER_ROUND
    for p in props:
        dsl.parse(p["expression"])
