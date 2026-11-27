import numpy as np
import pandas as pd
import pytest

from fagent import data, dsl


@pytest.fixture(scope="module")
def panel():
    return data.synthetic(n_days=260, n_stocks=25, seed=3)


@pytest.mark.parametrize("bad", ["ts_mean(close, -5)", "ts_mean(close, 0)", "ts_mean(close, 300)", "ts_mean(close, volume)",
                                 "foo(close)", "close.shift(-1)", "__import__('os')", "1 + 2", "ts_mean(close, 2.5)",
                                 "lambda: close", "close[0]", "ts_corr(close, volume, 2)"])
def test_rejects_anything_outside_the_language(bad):
    with pytest.raises(dsl.DSLError):
        dsl.parse(bad)


def test_canonical_form_and_inspection():
    n = dsl.parse("rank( ts_mean(returns,5) ) - 2*0.5")
    assert dsl.to_string(n) == "(rank(ts_mean(returns, 5)) - 1)"
    assert dsl.max_lookback(dsl.parse("ts_mean(delay(close, 10), 20)")) == 30
    assert dsl.fields_used(n) == {"returns"}
    assert dsl.similarity(dsl.parse("rank(ts_mean(returns,5))"), dsl.parse("-rank(ts_mean(returns,5))")) == 1.0


EXPRS = ["ts_mean(returns, 5)", "ts_rank(close, 10)", "ts_corr(close, volume, 10)", "decay_linear(returns, 8)",
         "ts_slope(close, 10) / close", "ts_resi(close, 5)", "ts_rsquare(close, 20)", "ts_argmax(high, 10)",
         "ema(volume, 10)", "rank(delta(close, 3))", "ts_zscore(dollar_volume, 20)", "ts_quantile(close, 10, 0.8)",
         "where(returns > 0, volume, 0)", "ts_skew(returns, 20)"]


@pytest.mark.parametrize("expr", EXPRS)
def test_no_look_ahead(panel, expr):
    """Scrambling everything after day t must not change any value up to day t."""
    t = 180
    ev = dsl.Evaluator(panel.fields, panel.universe)
    base = ev(expr)
    rng = np.random.default_rng(0)
    scrambled = {}
    for k, v in panel.fields.items():
        arr = v.to_numpy().copy()
        arr[t + 1:] *= rng.uniform(0.5, 1.5, arr[t + 1:].shape).astype(arr.dtype)
        scrambled[k] = pd.DataFrame(arr, index=v.index, columns=v.columns)
    after = dsl.Evaluator(scrambled, panel.universe)(expr)
    pd.testing.assert_frame_equal(base.iloc[: t + 1], after.iloc[: t + 1])


def test_rolling_regression_matches_polyfit(panel):
    ev = dsl.Evaluator(panel.fields, panel.universe)
    w = panel.fields["close"].iloc[100:110, 4].to_numpy(float)
    b, a = np.polyfit(np.arange(10), w, 1)
    assert ev("ts_slope(close, 10)").iloc[109, 4] == pytest.approx(b, rel=1e-9)
    assert ev("ts_resi(close, 10)").iloc[109, 4] == pytest.approx(w[-1] - (a + 9 * b), abs=1e-9)
    assert ev("ts_rsquare(close, 10)").iloc[109, 4] == pytest.approx(np.corrcoef(np.arange(10), w)[0, 1] ** 2, rel=1e-6)


def test_missing_days_are_skipped_like_qlib(panel):
    f = {k: v.copy() for k, v in panel.fields.items()}
    f["close"].iloc[50, 0] = np.nan                               # a suspension day
    ev = dsl.Evaluator(f, panel.universe)
    window = f["close"].iloc[46:56, 0]
    assert ev("ts_mean(close, 10)").iloc[55, 0] == pytest.approx(window.mean())
    assert ev("ts_argmax(close, 10)").iloc[55, 0] == pytest.approx((np.nanargmax(window.to_numpy()) + 1) / 10)


def test_cross_section_only_sees_index_members(panel):
    ev = dsl.Evaluator(panel.fields, panel.universe)
    r = ev("rank(close)")
    assert r.where(~panel.universe).isna().all().all()


def test_skew_survives_long_suspension(panel):
    f = {k: v.copy() for k, v in panel.fields.items()}
    f["returns"] = f["returns"].astype(float)
    f["returns"].iloc[60:120, 2] = np.nan                       # three-month suspension
    ev = dsl.Evaluator(f, panel.universe)
    sk = ev("ts_skew(returns, 20)")
    assert sk.iloc[150:, 2].notna().all()
    w = f["returns"].iloc[181:201, 2]
    assert sk.iloc[200, 2] == pytest.approx(w.skew(), rel=1e-6)
