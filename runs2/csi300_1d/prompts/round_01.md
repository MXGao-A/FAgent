You are a quantitative researcher. A LightGBM model already predicts China A-share returns from the 158
standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position and
price-volume correlations over 5-60 days) plus the factors listed below. Your job is to find what the model is
MISSING: information that explains the returns it gets wrong.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
- Target: return from the close of day t+1 to the close of day t+2, from data known at the close of day t. The model ranks stocks every day; a long-only portfolio
  holds the top 50.
- Data used for the search: 2016-2019, called Y1..Y4. Later periods exist and are never shown to you or used to make
  any decision of the search.
- The unexplained return: for each year, the model is trained on the other three years and predicts that year; on
  each day, the part of the ranked return that its prediction does not explain is the unexplained return.
- A formula is ACCEPTED if its daily rank correlates with the unexplained return with the same sign in Y1, Y2, Y3 and
  Y4 and with mean magnitude >= 0.005 ("residual IC"), it has at most 40 nodes, depth 8, look-back
  <= 252 days, and its rank correlation with every factor accepted so far is < 0.7. Accepted formulas are taken
  strongest first, and each one is removed from the unexplained return before the next is tested; after the round
  the model is retrained with them, so the unexplained return of the next round is new.
- An accepted formula may afterwards be tuned (windows, smoothing operator, close/vwap, volume/traded value) if that
  clearly raises its residual IC; the hypothesis stays yours.

== Factors accepted so far (in the model besides Alpha158) ==
  (none yet: the model has only the 158 Alpha158 features)

== Diagnostics of the current model (2016-2019, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.072, Y2 +0.048, Y3 +0.042, Y4 +0.038
    low liquidity                +0.044    high liquidity               +0.058
    low volatility               +0.041    high volatility              +0.049
    low recent return            +0.051    high recent return           +0.043
    after a rising market        +0.048    after a falling market       +0.052

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y4 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                        -0.008 -0.018 +0.010 +0.006 | +0.009 | -0.014 | +0.006 | -0.006 | -0.004 | -0.005 | -0.009 | +0.005
    5-day return                                        -0.019 -0.002 +0.000 +0.001 | +0.004 | -0.014 | +0.013 | -0.007 | -0.007 | -0.005 | -0.000 | -0.010
    20-day return                                       -0.024 +0.015 +0.008 -0.011 | -0.004 | -0.001 | +0.015 | -0.005 | +0.006 | -0.011 | +0.001 | -0.007
    return from 120 to 20 days ago                      -0.003 +0.031 +0.018 +0.002 | +0.009 | +0.011 | +0.021 | +0.018 | +0.014 | +0.017 | +0.001 | +0.025
    overnight gap, 20-day mean                          -0.004 +0.010 +0.010 +0.002 | +0.004 | +0.010 | +0.013 | +0.002 | +0.005 | +0.009 | +0.002 | +0.007
    intraday return, 20-day mean                        -0.021 +0.012 +0.001 -0.015 | -0.007 | -0.006 | +0.005 | -0.007 | -0.009 | -0.011 | -0.002 | -0.011
    daily range, 20-day mean                            -0.020 +0.003 -0.009 -0.016 | -0.007 | -0.018 | -0.017 | -0.010 | -0.004 | -0.021 | -0.028 | +0.008
    volatility, 20 days                                 -0.013 +0.004 -0.003 -0.013 | -0.004 | -0.013 | -0.005 | -0.009 | -0.000 | -0.015 | -0.019 | +0.009
    volatility relative to the pool, 20 days            -0.034 +0.007 -0.006 -0.018 | -0.016 | -0.016 | -0.007 | -0.017 | -0.009 | -0.020 | -0.026 | +0.003
    correlation with the pool, 60 days                  +0.027 -0.014 +0.002 +0.018 | +0.014 | +0.008 | -0.001 | +0.014 | +0.009 | +0.007 | +0.014 | +0.002
    volume / 60-day average volume                      -0.002 +0.009 +0.011 -0.015 | -0.006 | +0.004 | +0.004 | -0.000 | +0.001 | -0.003 | +0.003 | -0.002
    traded value, 20-day mean (size proxy)              -0.017 +0.015 +0.002 +0.008 | +0.004 | -0.003 | +0.016 | +0.003 | +0.001 | +0.003 | -0.006 | +0.010
    close location in the day's range, 10-day mean      -0.011 +0.005 +0.005 -0.002 | +0.006 | -0.007 | +0.011 | -0.007 | +0.003 | -0.006 | -0.001 | +0.000
    distance to the 250-day high                        -0.008 +0.038 +0.021 +0.010 | +0.011 | +0.015 | +0.028 | +0.014 | +0.018 | +0.022 | +0.015 | +0.016
    limit-up closes, 60 days                            -0.017 -0.006 -0.008 -0.010 | -0.001 | -0.010 | -0.006 | -0.011 | -0.007 | -0.015 | -0.020 | +0.001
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