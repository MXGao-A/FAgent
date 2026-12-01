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
  S3_01_01 = (-(rank(ts_mean(((high - low) / vwap), 40))) * where((ts_mean(mkt_ret, 15) > 0), 1, -1))
      round 1, Rank IC (Y1..Y6) +0.093 +0.046 +0.051 +0.016 +0.062 +0.041, residual IC +0.088 +0.037 +0.050 +0.011 +0.052 +0.039
      mechanism: Wide intraday ranges signal disagreement; with short-sale constraints the optimists set the price, so dispersed-opinion stocks are overpriced, most in rising markets when optimists have capital. Risin
  S3_01_02 = (-((ts_cov(returns, mkt_ret, 60) / (ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)))) * sign(ts_sum(mkt_ret, 20)))
      round 1, Rank IC (Y1..Y6) +0.046 +0.004 +0.045 +0.018 +0.068 +0.022, residual IC +0.038 -0.002 +0.038 +0.011 +0.059 +0.020
      mechanism: In rising markets retail leverage and benchmark-hugging institutions bid up high-beta, high-volatility stocks beyond fair value; in falling markets these stocks are dumped too far by deleveraging. The

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.099, Y2 +0.065, Y3 +0.065, Y4 +0.044, Y5 +0.069, Y6 +0.029
    low liquidity                +0.058    high liquidity               +0.060
    low volatility               +0.050    high volatility              +0.049
    low recent return            +0.064    high recent return           +0.044
    after a rising market        +0.072    after a falling market       +0.048

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.004 +0.004 +0.002 -0.008 +0.000 -0.015 | +0.004 | -0.012 | +0.009 | -0.009 | -0.009 | -0.010 | -0.003 | -0.003
    5-day return                                     -0.040 -0.004 +0.008 -0.013 +0.007 -0.012 | -0.002 | -0.018 | +0.007 | -0.013 | -0.013 | -0.010 | -0.003 | -0.017
    20-day return                                    -0.037 +0.025 +0.014 -0.030 +0.018 -0.011 | -0.010 | -0.001 | +0.016 | -0.012 | +0.003 | -0.012 | +0.003 | -0.011
    return from 120 to 20 days ago                   +0.006 +0.056 +0.015 +0.006 +0.068 -0.009 | +0.021 | +0.017 | +0.035 | +0.026 | +0.021 | +0.032 | +0.017 | +0.033
    overnight gap, 20-day mean                       -0.017 -0.000 +0.019 -0.006 +0.009 -0.023 | -0.000 | +0.001 | +0.001 | -0.004 | -0.002 | +0.002 | +0.001 | -0.008
    intraday return, 20-day mean                     -0.028 +0.029 +0.001 -0.030 +0.022 -0.002 | -0.010 | -0.000 | +0.015 | -0.009 | -0.001 | -0.004 | +0.002 | -0.005
    daily range, 20-day mean                         -0.039 +0.012 -0.040 -0.007 +0.040 -0.023 | -0.007 | -0.016 | -0.018 | -0.014 | +0.004 | -0.025 | -0.014 | -0.003
    volatility, 20 days                              -0.028 +0.010 -0.023 -0.003 +0.033 -0.021 | -0.005 | -0.011 | -0.009 | -0.017 | +0.005 | -0.020 | -0.010 | +0.000
    volatility relative to the pool, 20 days         -0.059 +0.014 -0.030 -0.014 +0.030 -0.024 | -0.022 | -0.017 | -0.013 | -0.027 | -0.008 | -0.024 | -0.018 | -0.009
    correlation with the pool, 60 days               +0.038 -0.026 +0.001 +0.021 -0.011 +0.025 | +0.010 | +0.014 | -0.004 | +0.022 | +0.008 | +0.011 | +0.010 | +0.006
    volume / 60-day average volume                   -0.012 +0.017 +0.019 -0.018 -0.002 -0.008 | -0.010 | -0.003 | -0.003 | -0.004 | -0.006 | +0.000 | +0.002 | -0.004
    traded value, 20-day mean (size proxy)           -0.029 +0.028 -0.016 +0.022 +0.036 -0.021 | +0.005 | -0.000 | +0.016 | +0.001 | -0.000 | +0.006 | -0.004 | +0.012
    close location in the day's range, 10-day mean   -0.010 +0.031 +0.004 -0.005 +0.017 -0.022 | +0.004 | -0.008 | +0.016 | -0.007 | +0.006 | +0.002 | +0.009 | -0.005
    distance to the 250-day high                     +0.001 +0.069 +0.024 +0.004 +0.054 -0.013 | +0.015 | +0.018 | +0.034 | +0.017 | +0.019 | +0.041 | +0.027 | +0.019
    limit-up closes, 60 days                         -0.031 -0.019 -0.017 -0.008 +0.003 -0.000 | -0.004 | -0.008 | -0.002 | -0.016 | -0.004 | -0.021 | -0.020 | -0.002
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 1: 2 accepted of 30; model Rank IC by year after retraining: +0.0985 +0.0652 +0.0645 +0.0438 +0.0686 +0.0287
  H1: Investors anchor on the 52-week high and are reluctant to bid a stock through it, so good news for stocks near their high is absorbed slowly and the price drifts up later. The effect is cleanest in calm stocks where the 
     unstable     (rank((close / ts_max(high, 252))) - rank(ts_std(returns, 60)))
                  Rank IC +0.050 +0.065 +0.037 -0.002 +0.022 +0.010 | residual IC +0.035 +0.064 +0.040 -0.011 +0.017 +0.009
     unstable     (where(((close / ts_max(high, 252)) > 0.9), 1, 0) * rank(-(ts_std(returns, 20))))
                  Rank IC +0.034 -0.005 +0.013 -0.000 -0.011 +0.022 | residual IC +0.027 -0.019 +0.011 -0.009 -0.021 +0.019
     unstable     ts_rank(close, 252)
                  Rank IC -0.020 +0.061 +0.021 +0.005 +0.043 -0.015 | residual IC -0.015 +0.080 +0.032 +0.008 +0.052 -0.015
  H2: Medium-term information (earnings revisions, industry trends) diffuses slowly because investors underreact to gradual news; the last month is dominated by short-term reversal and hides it. Momentum built from many small 
     unstable     ((delay(close, 20) / delay(close, 120)) - 1)
                  Rank IC +0.009 +0.057 +0.022 +0.006 +0.064 -0.008 | residual IC +0.004 +0.058 +0.017 +0.005 +0.063 -0.009
     unstable     (ts_sum(delay((returns - mkt_ret), 20), 100) / ts_std(delay((returns - mkt_ret), 20), 100))
                  Rank IC +0.009 +0.058 +0.021 +0.008 +0.063 -0.012 | residual IC +0.005 +0.061 +0.018 +0.007 +0.063 -0.013
     unstable     (ts_mean(sign(delay(returns, 20)), 100) * sign(((delay(close, 20) / delay(close, 120)) - 1)))
                  Rank IC +0.002 +0.014 +0.008 +0.012 -0.003 -0.011 | residual IC +0.000 +0.010 +0.006 +0.011 -0.006 -0.011
  H3: Retail investors in A-shares prefer lottery-like stocks with extreme up days and positive skew; their demand overprices these stocks, especially in hot markets, and the overpricing unwinds over the following week.
     unstable     -(ts_max(returns, 20))
                  Rank IC +0.061 +0.015 +0.018 +0.006 -0.004 +0.022 | residual IC +0.036 -0.013 +0.005 -0.009 -0.021 +0.020
     unstable     -(ts_skew(returns, 60))
                  Rank IC +0.021 +0.009 +0.007 +0.005 +0.011 +0.008 | residual IC +0.005 -0.012 -0.006 -0.005 -0.001 +0.005
     unstable     (-(ts_sum(limit_up, 60)) * rank((ts_mean(volume, 5) / ts_mean(volume, 60))))
                  Rank IC +0.016 +0.011 +0.015 +0.007 +0.010 +0.009 | residual IC +0.009 -0.000 +0.011 +0.002 +0.004 +0.008
  H4: In rising markets retail leverage and benchmark-hugging institutions bid up high-beta, high-volatility stocks beyond fair value; in falling markets these stocks are dumped too far by deleveraging. The model treats volati
     unstable     ((-(rank(ts_std((returns - mkt_ret), 20))) * ts_mean(mkt_ret, 20)) / ts_std(mkt_ret, 60))
                  Rank IC +0.062 +0.025 -0.002 +0.031 +0.038 +0.031 | residual IC +0.051 +0.014 +0.006 +0.024 +0.025 +0.030
     accepted     (-((ts_cov(returns, mkt_ret, 60) / (ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)))) * sign(ts_sum(mkt_ret, 20)))
                  Rank IC +0.046 +0.004 +0.045 +0.018 +0.068 +0.022 | residual IC +0.038 -0.002 +0.038 +0.011 +0.059 +0.020
     too_complex  -(rank(ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / (ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60))) * mkt_ret)), 60)))
                  Rank IC - | residual IC -  [size 20 / depth 9]
  H5: Market-wide news reaches less-followed stocks with a delay because attention and arbitrage capital are limited; stocks that respond to the market with a lag catch up over the next days. Stocks that underreacted to a rece
     unstable     (ts_corr(returns, delay(mkt_ret, 1), 60) * ts_sum(mkt_ret, 5))
                  Rank IC -0.025 +0.004 +0.007 -0.018 +0.003 +0.013 | residual IC -0.021 +0.004 +0.008 -0.018 +0.005 +0.010
     redundant    (((ts_cov(returns, mkt_ret, 60) / (ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60))) * ts_sum(mkt_ret, 5)) - ts_sum(returns, 5))
                  Rank IC +0.043 +0.020 +0.000 +0.020 +0.004 +0.005 | residual IC +0.029 -0.000 -0.022 +0.011 -0.010 +0.003  [|corr| 0.88 with the cluster of ROC5, MA5, MA10, BETA5]
     unstable     ts_corr(returns, index_ret, 60)
                  Rank IC +0.049 -0.004 +0.017 +0.037 +0.008 +0.017 | residual IC +0.046 -0.012 +0.006 +0.033 +0.003 +0.020
  H6: Retail orders concentrate at the open and push overnight prices, while institutions trade during the day and lean against them (tug of war). Stocks whose gains come overnight are overpriced by retail sentiment; stocks wh
     unstable     (rank(ts_mean(((close / open) - 1), 20)) - rank(ts_mean(((open / delay(close, 1)) - 1), 20)))
                  Rank IC -0.026 +0.002 -0.021 -0.018 -0.006 +0.011 | residual IC -0.013 +0.023 -0.004 -0.013 +0.000 +0.013
     unstable     (-(ts_sum(((open / delay(close, 1)) - 1), 60)) / ts_sum(abs(returns), 60))
                  Rank IC +0.016 -0.029 -0.014 -0.007 -0.011 +0.013 | residual IC +0.015 -0.028 -0.008 -0.003 -0.016 +0.015
     unstable     -(ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 20))
                  Rank IC -0.024 -0.012 -0.022 -0.018 -0.022 +0.000 | residual IC -0.032 -0.016 -0.020 -0.018 -0.022 +0.001
  H7: When a stock's liquidity deteriorates, holders demand a higher return and the price falls on the shock, then earns a premium afterward; unstable liquidity is priced as risk. Alpha158 sees volume levels but not price impa
     unstable     (ts_mean((abs(returns) / dollar_volume), 20) / ts_mean((abs(returns) / dollar_volume), 120))
                  Rank IC +0.045 -0.003 +0.044 +0.009 +0.017 +0.035 | residual IC +0.040 -0.023 +0.032 +0.002 +0.006 +0.035
     unstable     rank(ts_mean((abs(returns) / dollar_volume), 60))
                  Rank IC +0.005 -0.036 -0.008 -0.036 -0.032 +0.002 | residual IC +0.008 -0.039 -0.005 -0.032 -0.028 +0.003
     unstable     (-(ts_std(dollar_volume, 20)) / ts_mean(dollar_volume, 20))
                  Rank IC +0.044 +0.053 -0.004 +0.056 +0.060 +0.002 | residual IC +0.013 +0.024 -0.025 +0.035 +0.041 -0.002
  H8: Late-session buying by retail and window dressing pushes the close above the day's average traded price; this temporary pressure reverses over the following days. When it happens in down markets it is more likely informe
     unstable     -(ts_mean(((close / vwap) - 1), 10))
                  Rank IC +0.043 -0.014 +0.026 +0.004 +0.001 +0.017 | residual IC +0.036 -0.023 +0.013 +0.004 -0.006 +0.017
     unstable     -(ts_mean((((close / vwap) - 1) * (mkt_ret > 0)), 20))
                  Rank IC -0.000 +0.016 +0.037 +0.005 -0.007 +0.005 | residual IC -0.013 +0.007 +0.028 -0.001 -0.014 +0.004
     unstable     -(ts_corr((close / vwap), volume, 20))
                  Rank IC +0.017 +0.005 +0.007 -0.002 +0.001 +0.006 | residual IC +0.009 -0.006 -0.007 -0.010 -0.009 +0.004
  H9: Wide intraday ranges signal disagreement; with short-sale constraints the optimists set the price, so dispersed-opinion stocks are overpriced, most in rising markets when optimists have capital. Rising disagreement is th
     unstable     (-(ts_mean(((high - low) / close), 20)) / ts_std(returns, 20))
                  Rank IC +0.000 -0.014 +0.017 +0.007 -0.007 -0.011 | residual IC +0.014 -0.008 +0.017 +0.014 +0.000 -0.010
     accepted     (-(rank(ts_mean(((high - low) / close), 20))) * where((ts_mean(mkt_ret, 20) > 0), 1, -1))
                  Rank IC +0.064 +0.023 +0.015 +0.032 +0.054 +0.036 | residual IC +0.054 +0.012 +0.017 +0.026 +0.043 +0.035  (tuned to (-(rank(ts_mean(((high - low) / vwap), 40))) * where((ts_mean(mkt_ret, 15) > 0), 1, -1)))
     unstable     (-(ts_slope(((high - low) / close), 20)) / ts_mean(((high - low) / close), 60))
                  Rank IC +0.010 -0.013 -0.028 +0.010 +0.013 -0.011 | residual IC +0.002 -0.020 -0.023 +0.011 +0.010 -0.012
  H10: Style rotation between large index heavyweights and the equal-weighted pool is driven by slow institutional flows (fund inflows, northbound money) and persists over weeks. Stocks exposed to the currently winning style ke
     unstable     (ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 60) * ts_sum((index_ret - mkt_ret), 20))
                  Rank IC -0.054 +0.003 +0.005 +0.007 -0.010 +0.005 | residual IC -0.053 +0.012 +0.014 +0.003 -0.011 +0.006
     unstable     (rank(ts_mean(dollar_volume, 20)) * ts_sum((index_ret - mkt_ret), 20))
                  Rank IC +0.010 +0.020 +0.005 +0.015 +0.026 +0.013 | residual IC +0.010 +0.028 +0.011 +0.011 +0.022 +0.015
     unstable     (ts_corr(returns, mkt_breadth, 60) * (ts_mean(mkt_breadth, 10) - 0.5))
                  Rank IC -0.004 +0.045 -0.020 -0.011 +0.007 -0.016 | residual IC -0.004 +0.051 -0.013 -0.010 +0.010 -0.017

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

== Your task (round 2) ==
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