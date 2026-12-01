import numpy as np
import pandas as pd

from fagent import data
from fagent.backtest import risk, topk_dropout


def _flat_panel(n_days=6, n_stocks=4):
    p = data.synthetic(n_days=40, n_stocks=n_stocks)
    idx = p.dates[:n_days]
    const = lambda v: pd.DataFrame(v, index=idx, columns=p.stocks, dtype=float)
    p.fields["close"] = const(10.0)
    p.change = const(0.0)
    p.factor = const(1.0)
    p.benchmark = pd.Series(100.0, index=idx)
    return p, idx


def test_costs_and_lot_rounding():
    p, idx = _flat_panel()
    score = pd.DataFrame([[4, 3, 2, 1]] * len(idx), index=idx, columns=p.stocks, dtype=float)
    rep = topk_dropout(score, p, topk=2, n_drop=1, account=1e6)
    # day 0: nothing (no score yet); day 1: buy 2 names with 95% of cash, 5 bp each
    assert rep["cost"].iloc[0] == 0
    bought = 2 * (1e6 * 0.95 / 2 // 1000 * 1000)                 # board lots of 100 shares at 10 yuan
    assert np.isclose(rep["cost"].iloc[1] * 1e6, bought * 0.0005)
    assert np.isclose(rep["return"].iloc[1:].abs().max(), 0)     # flat prices -> no gross P&L
    assert rep["cost"].iloc[2:].sum() == 0                       # ranking never changes -> no further trades


def test_no_trading_at_the_price_limit():
    p, idx = _flat_panel()
    p.change.iloc[1, 0] = 0.1                                     # best-ranked stock is limit-up on day 1
    score = pd.DataFrame([[4, 3, 2, 1]] * len(idx), index=idx, columns=p.stocks, dtype=float)
    rep = topk_dropout(score, p, topk=1, n_drop=1, account=1e6)
    assert rep["turnover"].iloc[1] == 0                           # could not buy it, and only 1 slot was offered
    assert rep["turnover"].iloc[2] > 0                            # bought next day


def test_risk_annualisation():
    r = pd.Series([0.001, -0.0005] * 119)
    out = risk(r)
    assert np.isclose(out["annualized_return"], r.mean() * 238)
    assert out["max_drawdown"] <= 0


def test_overlapping_portfolios_run_and_use_the_signal():
    import numpy as np
    from fagent import data
    from fagent.backtest import overlapping_topk, summarize
    p = data.synthetic(n_days=300, n_stocks=80)
    close = p.fields["close"]
    fwd = (close.shift(-5) / p.fields["open"].shift(-1) - 1).iloc[50:250]
    rep_good = overlapping_topk(fwd, p, topk=10, hold=5)
    rep_bad = overlapping_topk(-fwd, p, topk=10, hold=5)
    assert len(rep_good) == len(fwd) and np.isfinite(rep_good["value"]).all()
    assert summarize(rep_good)["ARR"] > summarize(rep_bad)["ARR"]
    assert (rep_good["turnover"] < 0.5).all()
