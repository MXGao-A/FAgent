You are a quantitative researcher. A LightGBM model already predicts China A-share returns from the 158
standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position and
price-volume correlations over 5-60 days) plus the factors listed below. Your job is to find what the model is
MISSING: information that explains the returns it gets wrong.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
- Target: return from the OPEN of day t+1 to the close of day t+5 (5 trading days held), from data known at the close of day t. The model ranks stocks every day; a long-only portfolio
  holds the top 50.
- Data used for the search: 2016-2021, called Y1..Y6. Later periods exist and are never shown to you or used to make
  any decision of the search.
- The unexplained return: for each year, the model is trained on the other five years and predicts that year; on
  each day, the part of the ranked return that its prediction does not explain is the unexplained return. The
  diagnostics below describe it.
- A formula is ACCEPTED if
  * its single-factor daily Rank IC has the same sign in all six years Y1..Y6 and mean magnitude >= 0.015;
  * it is not a copy of a group of existing features: the model's features (Alpha158 + accepted factors) are grouped
    into clusters of mutually correlated features, and the formula's rank correlation with every cluster's common
    component must be below 0.7;
  * at most 4 accepted factors per family (|rank correlation| >= 0.5); size <= 40 nodes, depth <= 8,
    look-back <= 252 days.
  Formulas that pass join in the order of their correlation with the unexplained return ("residual IC"), highest
  first. After the round the model is retrained, and the search ends when the retrained model stops improving.
- An accepted formula may afterwards be tuned (windows, smoothing operator, close/vwap, volume/traded value) if that
  clearly raises its residual IC; the hypothesis stays yours.

== Factors accepted so far (in the model besides Alpha158) ==
  (none yet: the model has only the 158 Alpha158 features)

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.078, Y2 +0.074, Y3 +0.059, Y4 +0.059, Y5 +0.056, Y6 +0.013
    low liquidity                +0.051    high liquidity               +0.063
    low volatility               +0.052    high volatility              +0.055
    low recent return            +0.062    high recent return           +0.044
    after a rising market        +0.058    after a falling market       +0.055

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.007 +0.002 +0.004 -0.007 +0.001 -0.017 | +0.002 | -0.012 | +0.006 | -0.007 | -0.009 | -0.009 | -0.004 | -0.004
    5-day return                                     -0.045 -0.002 +0.008 -0.010 +0.004 -0.015 | -0.004 | -0.018 | +0.005 | -0.010 | -0.012 | -0.010 | -0.004 | -0.018
    20-day return                                    -0.049 +0.034 +0.013 -0.029 +0.011 -0.014 | -0.014 | -0.001 | +0.013 | -0.008 | +0.005 | -0.009 | -0.002 | -0.011
    return from 120 to 20 days ago                   +0.004 +0.058 +0.017 +0.005 +0.063 -0.009 | +0.022 | +0.015 | +0.036 | +0.025 | +0.018 | +0.033 | +0.009 | +0.041
    overnight gap, 20-day mean                       -0.018 +0.001 +0.014 -0.009 +0.010 -0.025 | -0.002 | +0.001 | -0.001 | -0.003 | -0.002 | +0.001 | +0.001 | -0.012
    intraday return, 20-day mean                     -0.038 +0.037 +0.003 -0.027 +0.013 -0.005 | -0.013 | +0.000 | +0.013 | -0.005 | +0.000 | -0.002 | -0.002 | -0.004
    daily range, 20-day mean                         -0.050 +0.007 -0.032 +0.002 +0.030 -0.030 | -0.010 | -0.018 | -0.020 | -0.014 | -0.006 | -0.023 | -0.038 | +0.021
    volatility, 20 days                              -0.037 +0.004 -0.017 +0.007 +0.026 -0.029 | -0.008 | -0.013 | -0.011 | -0.015 | -0.003 | -0.017 | -0.031 | +0.023
    volatility relative to the pool, 20 days         -0.068 +0.013 -0.022 -0.003 +0.023 -0.032 | -0.023 | -0.017 | -0.012 | -0.026 | -0.015 | -0.020 | -0.036 | +0.012
    correlation with the pool, 60 days               +0.036 -0.038 -0.002 +0.018 -0.006 +0.028 | +0.007 | +0.013 | -0.009 | +0.021 | +0.008 | +0.009 | +0.010 | +0.001
    volume / 60-day average volume                   -0.013 +0.020 +0.016 -0.015 -0.004 -0.008 | -0.011 | -0.002 | -0.004 | -0.004 | -0.005 | +0.001 | +0.001 | -0.003
    traded value, 20-day mean (size proxy)           -0.034 +0.033 -0.013 +0.026 +0.031 -0.025 | +0.004 | -0.001 | +0.018 | +0.002 | -0.002 | +0.008 | -0.013 | +0.024
    close location in the day's range, 10-day mean   -0.009 +0.032 +0.008 -0.007 +0.017 -0.024 | +0.003 | -0.008 | +0.013 | -0.005 | +0.006 | +0.004 | +0.007 | -0.003
    distance to the 250-day high                     +0.001 +0.078 +0.025 +0.003 +0.049 -0.014 | +0.016 | +0.019 | +0.036 | +0.020 | +0.023 | +0.041 | +0.029 | +0.018
    limit-up closes, 60 days                         -0.038 -0.019 -0.016 -0.003 -0.004 -0.007 | -0.006 | -0.010 | -0.003 | -0.016 | -0.010 | -0.019 | -0.033 | +0.009
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
  (first round)

== Expression language ==
FIELDS (daily, per stock; prices and volume are split- and dividend-adjusted)
  open, high, low, close, volume, returns (close-to-close), vwap (volume-weighted average price),
  dollar_volume (traded value)
  limit_up, limit_down   1 if the stock closed at its daily price limit (10%, 20% for ChiNext / STAR), else 0
  suspended              1 if the stock did not trade that day, else 0
  age                    trading days since the stock's first trade
MARKET FIELDS (one value per day, the same for every stock; combine with stock fields, e.g. ts_corr)
  mkt_ret                equal-weighted average return of the pool's members
  mkt_breadth            fraction of the pool's members that rose
  index_ret              return of the pool's benchmark index

OPERATORS  (x, y = expressions; d = integer window in trading days, at most 252; c = numeric constant)
  arithmetic      x + y, x - y, x * y, x / y, -x, comparisons x > y, x < y (give 1 or 0)
  element-wise    abs(x) sign(x) log(x) sqrt(x) signed_power(x, c) max(x, y) min(x, y) clip(x, c_lo, c_hi)
                  where(cond, x, y)
  time series     delay(x, d) delta(x, d) pct_change(x, d)
                  ts_mean(x, d) ts_sum(x, d) ts_std(x, d) ts_min(x, d) ts_max(x, d) ts_median(x, d)
                  ts_rank(x, d) ts_zscore(x, d) ts_skew(x, d) ts_quantile(x, d, c) ts_argmax(x, d) ts_argmin(x, d)
                  ts_slope(x, d) ts_rsquare(x, d) ts_resi(x, d)      (rolling regression of x on time)
                  ts_corr(x, y, d) ts_cov(x, y, d) decay_linear(x, d) ema(x, d)
  cross-section   rank(x) zscore(x) demean(x) scale(x)      (across index members within each day)

All time-series operators use only the current day and the d-1 days before it; there is no way to
reference future data. Missing days (suspensions) inside a window are skipped. Windows and constants
must be literals.

== Your task (round 1) ==
Use the diagnostics: they show for which stocks, on which days and along which characteristics the model is wrong.
Propose exactly 10 hypotheses, each a market MECHANISM (who trades, what constraint or behaviour, why prices deviate
and then correct) that would explain part of the unexplained return, and 3 formulas that test it in different ways.
- Say which diagnostic pattern the hypothesis addresses, or "new" if it does not follow from them.
- Do not resubmit a rejected hypothesis with new windows; a formula that the model's features already contain will
  not pass, however good it looks alone. Interactions, conditions (a signal that only matters in some stocks or
  states), event flags, market-relative behaviour and different time scales are where new information usually is.
- Mechanisms of accepted factors can be extended, but a new formula must carry information beyond them.

Reply with a single JSON object and nothing else:
{
  "hypotheses": [
    {"id": "H1", "addresses": "which diagnostic pattern, or new", "mechanism": "two or three sentences",
      "direction": "which stocks should do better than the model expects",
      "factors": [{"name": "UPPER_CASE", "expression": "...", "how": "one sentence: how the formula tests it"}]}
  ]
}