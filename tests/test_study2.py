import random

import numpy as np
import pytest

from fagent import data, dsl
from fagent.study2 import diagnostics
from fagent.study2.refine import mutate, tune
from fagent.study2.residual import Unexplained, verdict
from fagent.workspace import Workspace

# synthetic data cover 2012-2015; the four "mining years" are mapped onto them
SPL = {"train": ("2012-01-01", "2015-06-30"), "y2016": ("2012-01-01", "2012-12-31"), "y2017": ("2013-01-01", "2013-12-31"),
       "y2018": ("2014-01-01", "2014-12-31"), "y2019": ("2015-01-01", "2015-06-30")}
LIB = {"KLEN": "(high-low)/open", "STD5": "ts_std(close,5)/close", "ROC5": "close/delay(close,5)-1"}


@pytest.fixture(scope="module")
def un():
    ws = Workspace(data.synthetic(n_days=950, n_stocks=60), SPL, horizon=1, locked=())
    return Unexplained(ws, LIB, rounds=10, days=2)


def test_unexplained_is_orthogonal_to_the_prediction(un):
    for d in np.unique(un.day)[:20]:
        m = un.day == d
        assert abs(un.u[m] @ un.p[m]) < 1e-6 * max(1.0, float(un.p[m] @ un.p[m]))
    assert set(un.model_ic) == {"y2012", "y2013", "y2014", "y2015"}


def test_remove_makes_a_factor_uninformative(un):
    z = un.z(un.ws.column("ts_mean(returns, 10)"))
    u0 = un.u.copy()
    un.remove(z)
    assert all(abs(v) < 1e-6 for v in un.residual_ic(z).values())
    un.u = u0


def test_verdict():
    ok, mean = verdict({"a": 0.01, "b": 0.006, "c": 0.02, "d": 0.004}, 0.005)
    assert ok and mean == pytest.approx(0.01)
    assert not verdict({"a": 0.01, "b": -0.006, "c": 0.02, "d": 0.004}, 0.005)[0]
    assert not verdict({"a": 0.001, "b": 0.002, "c": 0.002, "d": 0.003}, 0.005)[0]
    assert not verdict({"a": 0.01, "b": 0.01, "c": 0.01}, 0.005)[0]


def test_mutations_stay_in_the_language():
    rng = random.Random(0)
    e = "-ts_mean(close / delay(close, 1) - 1, 20) * ts_corr(volume, vwap, 10)"
    out = {mutate(e, rng) for _ in range(50)} - {None}
    assert len(out) > 5
    for m in out:
        n = dsl.parse(m)
        assert dsl.max_lookback(n) <= 252 and dsl.size(n) == dsl.size(dsl.parse(e))


def test_tune_never_returns_a_worse_formula(un):
    t = tune(un, "ts_mean(returns, 20)", min_ic=0.0, seed=1)
    assert dsl.parse(t["expression"])
    if t["expression"] != "ts_mean(returns, 20)":
        assert t["gain"] >= 0.1


def test_diagnostics_render(un):
    t = diagnostics.tables(un)
    assert len(t["descriptors"]) == len(diagnostics.DESCRIPTORS)
    assert "UNEXPLAINED" in diagnostics.render(t)


def test_degenerate_formulas_are_caught():
    from fagent.study2.refine import degenerate
    assert degenerate(dsl.parse("-ts_mean(log(vwap / vwap), 10)"))
    assert degenerate(dsl.parse("ts_corr(close, close, 10)"))
    assert not degenerate(dsl.parse("-ts_mean(log(close / vwap), 10)"))


def test_clusters_catch_a_copy_of_a_group(un):
    from fagent.study3.clusters import Clusters
    lib = {"a": "ts_mean(returns, 5)", "b": "ts_mean(returns, 10)", "c": "ts_std(returns, 20)"}
    cl = Clusters(un, lib, step=1)
    c, members = cl.max_corr(cl.zsub(un.ws.column("ts_mean(returns, 7)")))
    assert c > 0.8 and set(members) & {"a", "b"}
    c2, _ = cl.max_corr(cl.zsub(un.ws.column("volume / ts_mean(volume, 60)")))
    assert c2 < c
