"""Daily top-k / dropout portfolio simulation with A-share trading frictions.

This re-implements the behaviour of Qlib's ``TopkDropoutStrategy`` plus its exchange simulator in one
function, so results are directly comparable with RD-Agent / Qlib benchmark numbers:

* the score of day t-1 decides the trades executed at the close of day t;
* hold ``topk`` names, each day replace at most ``n_drop`` of the worst-ranked holdings with the best-ranked
  names not yet held; new positions are equal-sized from 95% of available cash, rounded to board lots;
* a suspended stock cannot trade, and neither can a stock that closed at its daily limit (up or down) -
  Qlib's default ``forbid_all_trade_at_limit=True``;
* costs: 5 bp to buy, 15 bp to sell, at least 5 yuan per order.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .data import Panel

DAYS_PER_YEAR = 238        # Qlib's annualisation convention for China A-shares


def topk_dropout(score: pd.DataFrame, panel: Panel, topk: int = 50, n_drop: int = 5, account: float = 1e8,
                 open_cost: float = 0.0005, close_cost: float = 0.0015, min_cost: float = 5.0,
                 limit: float = 0.095, risk_degree: float = 0.95, trade_unit: int = 100, every: int = 1,
                 deal: str = "close") -> pd.DataFrame:
    """Simulate the strategy over ``score.index``. Returns one row per day: return, cost, bench, turnover, value.

    ``deal`` is the execution price: "close" (default) or "open" of the trade day (QuantaAlpha's setting); holdings
    are always marked at the close.

    ``return`` is the portfolio return before costs and ``cost`` the cost paid, both as a fraction of the
    previous day's value; ``bench`` is the benchmark return.
    """
    dates = score.index
    cols = panel.stocks
    take = lambda f: f.reindex(index=dates, columns=cols).to_numpy(dtype=float)
    close, change, factor = take(panel.fields["close"]), take(panel.change), take(panel.factor)
    px = take(panel.fields["open"]) if deal == "open" else close
    s_all = score.reindex(columns=cols).to_numpy(dtype=float)
    bench = (panel.benchmark / panel.benchmark.shift(1) - 1.0).reindex(dates).to_numpy()

    cash, amount, price = float(account), {}, {}                    # holdings: stock index -> shares / last price
    prev_value, rows = float(account), []
    for i in range(len(dates)):
        cost = traded = 0.0
        s = s_all[i - 1] if i > 0 and i % every == 0 else None      # trade only every `every` days
        if s is not None and np.isfinite(s).any():
            frozen = np.isnan(close[i]) | np.isnan(px[i]) | (np.abs(change[i]) >= limit)
            held = list(amount)
            rank_key = lambda c: (np.isnan(s[c]), -s[c] if np.isfinite(s[c]) else 0.0, c)
            last = sorted(held, key=rank_key)
            is_held = np.zeros(len(cols), dtype=bool)
            is_held[held] = True
            cand = np.flatnonzero(np.isfinite(s) & ~is_held)
            today = list(cand[np.argsort(-s[cand], kind="stable")][: max(n_drop + topk - len(last), 0)])
            comb = sorted(set(last) | set(today), key=rank_key)
            dropped = set(comb[-n_drop:]) if n_drop > 0 else set()
            sell = [c for c in last if c in dropped]
            buy = today[: len(sell) + topk - len(last)]

            for c in held:                                           # sells first
                if c in dropped and not frozen[c]:
                    value = amount.pop(c) * px[i, c]
                    fee = max(value * close_cost, min_cost)
                    cash += value - fee
                    cost += fee
                    traded += value
                    price.pop(c, None)
            budget = cash * risk_degree / len(buy) if buy else 0.0
            for c in buy:
                if frozen[c]:
                    continue
                shares = budget / px[i, c]
                if np.isfinite(factor[i, c]):                         # round down to a board lot of raw shares
                    shares = (shares * factor[i, c] + 0.1) // trade_unit * trade_unit / factor[i, c]
                value = shares * px[i, c]
                fee = max(value * open_cost, min_cost)
                if shares <= 0 or cash < value + fee:
                    continue
                cash -= value + fee
                cost += fee
                traded += value
                amount[c] = amount.get(c, 0.0) + shares

        for c in amount:                                             # mark to market (stale price if suspended)
            if np.isfinite(close[i, c]):
                price[c] = close[i, c]
        value = cash + sum(amount[c] * price[c] for c in amount)
        rows.append(((value - prev_value + cost) / prev_value, cost / prev_value, bench[i], traded / prev_value, value))
        prev_value = value
    return pd.DataFrame(rows, index=dates, columns=["return", "cost", "bench", "turnover", "value"])


def overlapping_topk(score: pd.DataFrame, panel: Panel, topk: int = 50, hold: int = 5, account: float = 1e8,
                     open_cost: float = 0.0005, close_cost: float = 0.0015, min_cost: float = 5.0,
                     limit: float = 0.095, risk_degree: float = 0.95, trade_unit: int = 100,
                     deal: str = "open") -> pd.DataFrame:
    """Overlapping portfolios (Jegadeesh-Titman): the capital is split into ``hold`` sub-accounts; each day one of
    them is rebalanced to the equal-weighted top ``topk`` of the previous day's score and then held for ``hold``
    days. Every name is held for exactly the label's horizon, the start day does not matter, and the score of every
    day is used. Names already held that are again in the top ``topk`` are kept (no round trip); suspended stocks and
    stocks at the daily limit cannot trade; same costs, board lots and output columns as ``topk_dropout``."""
    dates = score.index
    cols = panel.stocks
    take = lambda f: f.reindex(index=dates, columns=cols).to_numpy(dtype=float)
    close, change, factor = take(panel.fields["close"]), take(panel.change), take(panel.factor)
    px = take(panel.fields["open"]) if deal == "open" else close
    s_all = score.reindex(columns=cols).to_numpy(dtype=float)
    bench = (panel.benchmark / panel.benchmark.shift(1) - 1.0).reindex(dates).to_numpy()
    subs = [{"cash": account / hold, "amount": {}} for _ in range(hold)]
    price: dict[int, float] = {}
    prev_value, rows = float(account), []
    for i in range(len(dates)):
        cost = traded = 0.0
        s = s_all[i - 1] if i > 0 else None
        if s is not None and np.isfinite(s).any():
            sub = subs[i % hold]
            frozen = np.isnan(close[i]) | np.isnan(px[i]) | (np.abs(change[i]) >= limit)
            ok = np.flatnonzero(np.isfinite(s))
            target = set(ok[np.argsort(-s[ok], kind="stable")][:topk].tolist())
            amount = sub["amount"]
            for c in list(amount):                                   # sell what left the top k
                if c not in target and not frozen[c]:
                    value = amount.pop(c) * px[i, c]
                    fee = max(value * close_cost, min_cost)
                    sub["cash"] += value - fee
                    cost += fee
                    traded += value
            buy = [c for c in sorted(target, key=lambda c: -s[c]) if c not in amount and not frozen[c]]
            slots = topk - len(amount)
            buy = buy[:max(slots, 0)]
            budget = sub["cash"] * risk_degree / len(buy) if buy else 0.0
            for c in buy:
                shares = budget / px[i, c]
                if np.isfinite(factor[i, c]):
                    shares = (shares * factor[i, c] + 0.1) // trade_unit * trade_unit / factor[i, c]
                value = shares * px[i, c]
                fee = max(value * open_cost, min_cost)
                if shares <= 0 or sub["cash"] < value + fee:
                    continue
                sub["cash"] -= value + fee
                cost += fee
                traded += value
                amount[c] = amount.get(c, 0.0) + shares
        for sub in subs:
            for c in sub["amount"]:
                if np.isfinite(close[i, c]):
                    price[c] = close[i, c]
        value = sum(sub["cash"] + sum(a * price[c] for c, a in sub["amount"].items()) for sub in subs)
        rows.append(((value - prev_value + cost) / prev_value, cost / prev_value, bench[i], traded / prev_value, value))
        prev_value = value
    return pd.DataFrame(rows, index=dates, columns=["return", "cost", "bench", "turnover", "value"])


def risk(r: pd.Series) -> dict[str, float]:
    """Annualised mean, information ratio and max drawdown of a daily (excess) return series, summed not compounded."""
    r = r.dropna()
    mean, std = r.mean(), r.std(ddof=1)
    cum = r.cumsum()
    return {"annualized_return": mean * DAYS_PER_YEAR, "information_ratio": mean / std * np.sqrt(DAYS_PER_YEAR),
            "max_drawdown": (cum - cum.cummax()).min()}


def summarize(report: pd.DataFrame) -> dict[str, float]:
    """The numbers RD-Agent reports: excess return over the benchmark after costs."""
    ex = risk(report["return"] - report["bench"] - report["cost"])
    return {"ARR": ex["annualized_return"], "IR": ex["information_ratio"], "MDD": ex["max_drawdown"],
            "ARR_no_cost": risk(report["return"] - report["bench"])["annualized_return"],
            "turnover": report["turnover"].mean()}
