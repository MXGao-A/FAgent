import json

import numpy as np
import pytest

from fagent import data, v2, v3
from fagent.pipeline import Workspace

SPL = {"train": ("2012-01-01", "2013-12-31"), "v2019": ("2014-01-01", "2014-04-30"), "v2020": ("2014-05-01", "2014-08-31"),
       "v2021": ("2014-09-01", "2014-12-31"), "gate": ("2015-01-01", "2015-03-31"), "test": ("2015-04-01", "2015-06-30"),
       "clean": ("2015-07-01", "2015-08-31")}


@pytest.fixture(scope="module")
def ws():
    return Workspace(data.synthetic(n_days=950, n_stocks=60), SPL, horizon=1, locked=("gate", "test", "clean"))


def test_library_round(ws, tmp_path, monkeypatch):
    monkeypatch.setattr(v3, "alpha20", lambda: {"KLEN": "(high-low)/open", "STD5": "ts_std(close,5)/close"})
    arm = v2.Arm.open(tmp_path / "a")
    v3.init_arm(arm, "llm", "csi300", 1)
    prompt = v3.build_prompt(arm)
    assert "2023" not in prompt and "2022" not in prompt
    reply = {"notes": [], "expansions": [{"parent": "R", "hypothesis": "reversal", "reason": "x", "factors": [
        {"name": "REV5", "expression": "-ts_sum(returns, 5)"},
        {"name": "REV5B", "expression": "-ts_sum(returns, 5) * 2"},          # same ranks: must be rejected as correlated
        {"name": "BAD", "expression": "ts_mean(close, 0)"}]}]}
    r = v3.llm_round(arm, ws, json.dumps(reply))
    st = {c["name"]: c["status"] for c in arm.ledger}
    assert st["REV5"] == "accepted" and st["BAD"] == "invalid"
    assert st["REV5B"] in ("correlated", "unoriginal")
    assert r["library_size"] == 3
