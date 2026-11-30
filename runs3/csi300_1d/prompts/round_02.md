You are a quantitative researcher. A LightGBM model already predicts China A-share returns from the 158
standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position and
price-volume correlations over 5-60 days) plus the factors listed below. Your job is to find what the model is
MISSING: information that explains the returns it gets wrong.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
- Target: return from the close of day t+1 to the close of day t+2, from data known at the close of day t. The model ranks stocks every day; a long-only portfolio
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
  S3_01_01 = where((ts_sum(mkt_ret, 5) > 0), -(rank(ts_mean((high / low), 20))), rank(ts_mean((high / low), 20)))
      round 1, Rank IC (Y1..Y6) +0.035 +0.014 +0.028 +0.024 +0.020 +0.022, residual IC +0.033 +0.009 +0.026 +0.020 +0.016 +0.014
      mechanism: After market rallies, speculative high-volatility stocks have already absorbed retail inflows and mean-revert, while after selloffs they were forced-sold (margin calls, redemptions) and rebound hardes
  S3_01_02 = ts_mean(sign((delay(returns, 20) - delay(mkt_ret, 20))), 100)
      round 1, Rank IC (Y1..Y6) +0.009 +0.030 +0.015 +0.017 +0.035 +0.011, residual IC +0.007 +0.032 +0.016 +0.015 +0.036 +0.006
      mechanism: Investors under-react to information that arrives in many small pieces (continuous information) and over-react to a few large jumps. Momentum built from many small same-sign days continues, momentum b
  S3_01_03 = (ts_slope(log(delay(close, 20)), 180) * ts_rsquare(log(delay(vwap, 20)), 120))
      round 1, Rank IC (Y1..Y6) +0.008 +0.031 +0.019 +0.010 +0.028 +0.010, residual IC +0.007 +0.034 +0.020 +0.010 +0.029 +0.007
      mechanism: Institutional investors in large A-shares build positions slowly over months as fundamental news diffuses, so intermediate-horizon trends persist while Alpha158 short windows mostly capture short-term
  S3_01_04 = ((0.5 - ts_mean(mkt_breadth, 5)) * zscore(ts_std(returns, 20)))
      round 1, Rank IC (Y1..Y6) +0.024 +0.011 +0.029 +0.015 +0.010 +0.005, residual IC +0.026 +0.011 +0.028 +0.011 +0.008 +0.004
      mechanism: After market rallies, speculative high-volatility stocks have already absorbed retail inflows and mean-revert, while after selloffs they were forced-sold (margin calls, redemptions) and rebound hardes
  S3_01_05 = (rank((vwap / ts_max(high, 252))) - rank((ema(volume, 30) / ema(dollar_volume, 252))))
      round 1, Rank IC (Y1..Y6) +0.004 +0.030 +0.011 +0.016 +0.030 +0.001, residual IC -0.001 +0.034 +0.013 +0.016 +0.035 -0.000
      mechanism: Traders anchor on the 52-week high and are reluctant to bid prices through it, so stocks near the high under-react to good news and then drift up once the anchor breaks. The effect should be stronger 
  S3_01_06 = (-(ts_std((returns - mkt_ret), 20)) / ts_std(returns, 20))
      round 1, Rank IC (Y1..Y6) +0.045 +0.001 +0.017 +0.026 +0.007 +0.008, residual IC +0.036 -0.008 +0.005 +0.018 +0.001 +0.006
      mechanism: Retail-dominated A-share trading overprices stocks with high idiosyncratic risk and lottery-like payoffs; the overpricing is corrected as the attention fades. Total volatility is in Alpha158, but the 
  S3_01_07 = -(ts_mean(ts_max((returns - mkt_ret), 20), 5))
      round 1, Rank IC (Y1..Y6) +0.052 +0.011 +0.022 +0.023 +0.008 +0.023, residual IC +0.031 -0.009 +0.007 +0.012 -0.004 +0.012
      mechanism: Retail-dominated A-share trading overprices stocks with high idiosyncratic risk and lottery-like payoffs; the overpricing is corrected as the attention fades. Total volatility is in Alpha158, but the 
  S3_01_08 = (-(ema((returns > 0.07), 40)) * ema(mkt_breadth, 5))
      round 1, Rank IC (Y1..Y6) +0.041 +0.025 +0.024 +0.011 +0.011 +0.020, residual IC +0.023 +0.014 +0.016 +0.004 +0.002 +0.010
      mechanism: Retail attention clusters on limit-up stocks and price-limit magnet effects make buyers queue, overshooting fair value; the overshoot is larger when volume surges at the same time and corrects within 

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.080, Y2 +0.057, Y3 +0.051, Y4 +0.046, Y5 +0.049, Y6 +0.041
    low liquidity                +0.051    high liquidity               +0.057
    low volatility               +0.046    high volatility              +0.052
    low recent return            +0.052    high recent return           +0.050
    after a rising market        +0.050    after a falling market       +0.059

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.001 -0.014 +0.014 +0.008 +0.004 -0.006 | +0.008 | -0.010 | +0.009 | -0.002 | -0.003 | -0.002 | -0.004 | +0.007
    5-day return                                     -0.019 -0.002 +0.003 +0.002 +0.007 -0.003 | +0.004 | -0.010 | +0.009 | -0.004 | -0.006 | -0.003 | +0.002 | -0.007
    20-day return                                    -0.024 +0.012 +0.007 -0.010 +0.010 +0.000 | -0.003 | +0.003 | +0.014 | -0.003 | +0.006 | -0.005 | +0.003 | -0.006
    return from 120 to 20 days ago                   -0.017 +0.024 +0.006 -0.003 +0.027 +0.000 | +0.002 | +0.007 | +0.011 | +0.011 | +0.005 | +0.014 | -0.002 | +0.016
    overnight gap, 20-day mean                       -0.002 +0.009 +0.009 +0.003 +0.007 -0.004 | +0.006 | +0.006 | +0.010 | +0.002 | +0.007 | +0.005 | +0.004 | +0.004
    intraday return, 20-day mean                     -0.021 +0.010 +0.001 -0.015 +0.011 +0.001 | -0.006 | +0.000 | +0.007 | -0.004 | -0.007 | -0.005 | +0.001 | -0.006
    daily range, 20-day mean                         -0.022 +0.003 -0.010 -0.011 +0.014 -0.018 | -0.009 | -0.007 | -0.014 | -0.007 | -0.002 | -0.013 | -0.019 | +0.008
    volatility, 20 days                              -0.014 +0.004 -0.001 -0.008 +0.011 -0.015 | -0.006 | -0.004 | -0.006 | -0.007 | +0.000 | -0.009 | -0.015 | +0.010
    volatility relative to the pool, 20 days         -0.036 +0.008 -0.007 -0.014 +0.013 -0.015 | -0.015 | -0.006 | -0.009 | -0.012 | -0.006 | -0.012 | -0.018 | +0.003
    correlation with the pool, 60 days               +0.030 -0.015 +0.006 +0.017 -0.006 +0.007 | +0.012 | +0.006 | +0.003 | +0.012 | +0.006 | +0.006 | +0.008 | +0.005
    volume / 60-day average volume                   -0.000 +0.011 +0.013 -0.012 +0.001 -0.004 | -0.003 | +0.005 | +0.004 | -0.001 | +0.000 | -0.001 | +0.004 | -0.001
    traded value, 20-day mean (size proxy)           -0.023 +0.009 -0.006 +0.006 +0.013 -0.012 | -0.001 | -0.001 | +0.003 | +0.002 | -0.006 | +0.003 | -0.008 | +0.005
    close location in the day's range, 10-day mean   -0.007 +0.003 +0.005 -0.002 +0.009 -0.011 | +0.002 | -0.005 | +0.007 | -0.004 | -0.001 | -0.001 | +0.002 | -0.004
    distance to the 250-day high                     -0.021 +0.030 +0.009 +0.002 +0.030 +0.004 | +0.004 | +0.010 | +0.017 | +0.009 | +0.009 | +0.018 | +0.012 | +0.005
    limit-up closes, 60 days                         -0.017 -0.007 -0.006 -0.008 -0.004 +0.001 | -0.006 | -0.002 | -0.005 | -0.006 | -0.007 | -0.008 | -0.015 | +0.004
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 1: 8 accepted of 30; model Rank IC by year after retraining: +0.0796 +0.0568 +0.0510 +0.0458 +0.0493 +0.0413
  H1: Institutional investors in large A-shares build positions slowly over months as fundamental news diffuses, so intermediate-horizon trends persist while Alpha158 short windows mostly capture short-term reversal. A trend m
     redundant    (ts_mean(delay(returns, 20), 100) / ts_std(delay(returns, 20), 100))
                  Rank IC +0.007 +0.032 +0.011 +0.008 +0.029 +0.004 | residual IC +0.006 +0.035 +0.013 +0.008 +0.031 +0.002  [|corr| 0.72 with the cluster of S3_01_02]
     unstable     (ts_sum(delay((returns - mkt_ret), 20), 100) / ts_std(delay((returns - mkt_ret), 20), 100))
                  Rank IC +0.001 +0.029 +0.016 +0.003 +0.025 +0.005 | residual IC +0.001 +0.033 +0.018 +0.003 +0.027 +0.002
     accepted     (ts_slope(log(delay(close, 20)), 100) * ts_rsquare(log(delay(close, 20)), 100))
                  Rank IC +0.010 +0.022 +0.018 +0.009 +0.025 +0.010 | residual IC +0.009 +0.024 +0.019 +0.009 +0.026 +0.006  (tuned to (ts_slope(log(delay(close, 20)), 180) * ts_rsquare(log(delay(vwap, 20)), 120)))
  H2: Investors under-react to information that arrives in many small pieces (continuous information) and over-react to a few large jumps. Momentum built from many small same-sign days continues, momentum built from few jumps 
     unstable     (sign(((delay(close, 20) / delay(close, 120)) - 1)) * (ts_mean(delay((returns > 0), 20), 100) - ts_mean(delay((returns < 0), 20), 100)))
                  Rank IC -0.003 +0.007 -0.002 +0.006 -0.003 -0.007 | residual IC -0.004 +0.008 -0.002 +0.006 -0.003 -0.007
     unstable     ((-(ts_max(abs(delay(returns, 20)), 100)) / ts_sum(abs(delay(returns, 20)), 100)) * sign(((delay(close, 20) / delay(close, 120)) - 1)))
                  Rank IC -0.007 -0.017 -0.001 -0.011 -0.017 -0.001 | residual IC -0.013 -0.019 -0.002 -0.012 -0.020 +0.000
     accepted     ts_mean(sign((delay(returns, 20) - delay(mkt_ret, 20))), 100)
                  Rank IC +0.009 +0.030 +0.015 +0.017 +0.035 +0.011 | residual IC +0.007 +0.032 +0.016 +0.015 +0.036 +0.006
  H3: Traders anchor on the 52-week high and are reluctant to bid prices through it, so stocks near the high under-react to good news and then drift up once the anchor breaks. The effect should be stronger when the approach to
     accepted     (rank((close / ts_max(high, 252))) - rank((ts_mean(dollar_volume, 20) / ts_mean(dollar_volume, 252))))
                  Rank IC +0.019 +0.018 +0.021 +0.017 +0.023 +0.019 | residual IC +0.004 +0.012 +0.016 +0.013 +0.022 +0.014  (tuned to (rank((vwap / ts_max(high, 252))) - rank((ema(volume, 30) / ema(dollar_volume, 252)))))
     unstable     (-(ts_argmax(high, 252)) * (close / ts_max(high, 252)))
                  Rank IC +0.012 -0.028 -0.010 -0.012 -0.024 +0.001 | residual IC +0.011 -0.035 -0.014 -0.014 -0.030 -0.000
     unstable     (log((close / ts_min(low, 252))) - log((ts_max(high, 252) / close)))
                  Rank IC -0.023 +0.021 +0.009 -0.002 +0.021 -0.002 | residual IC -0.018 +0.034 +0.017 +0.005 +0.029 +0.000
  H4: Retail-dominated A-share trading overprices stocks with high idiosyncratic risk and lottery-like payoffs; the overpricing is corrected as the attention fades. Total volatility is in Alpha158, but the idiosyncratic share 
     accepted     (-(ts_std((returns - mkt_ret), 20)) / ts_std(returns, 20))
                  Rank IC +0.045 +0.001 +0.017 +0.026 +0.007 +0.008 | residual IC +0.036 -0.008 +0.005 +0.018 +0.001 +0.006
     accepted     -(ts_mean(ts_max((returns - mkt_ret), 20), 5))
                  Rank IC +0.052 +0.011 +0.022 +0.023 +0.008 +0.023 | residual IC +0.031 -0.009 +0.007 +0.012 -0.004 +0.012
     unstable     -(ts_skew((returns - mkt_ret), 60))
                  Rank IC +0.020 +0.011 +0.008 +0.013 +0.009 +0.002 | residual IC +0.011 +0.004 +0.003 +0.008 +0.006 -0.005
  H5: After market rallies, speculative high-volatility stocks have already absorbed retail inflows and mean-revert, while after selloffs they were forced-sold (margin calls, redemptions) and rebound hardest. The model uses vo
     accepted     where((ts_sum(mkt_ret, 5) > 0), -(rank(ts_mean((high / low), 20))), rank(ts_mean((high / low), 20)))
                  Rank IC +0.035 +0.014 +0.028 +0.024 +0.020 +0.022 | residual IC +0.033 +0.009 +0.026 +0.020 +0.016 +0.014
     accepted     ((0.5 - ts_mean(mkt_breadth, 5)) * zscore(ts_std(returns, 20)))
                  Rank IC +0.024 +0.011 +0.029 +0.015 +0.010 +0.005 | residual IC +0.026 +0.011 +0.028 +0.011 +0.008 +0.004
     unstable     (-(ts_sum(mkt_ret, 10)) * zscore((ts_cov(returns, mkt_ret, 60) / ts_std(mkt_ret, 60))))
                  Rank IC +0.032 +0.028 +0.026 -0.004 +0.012 +0.023 | residual IC +0.026 +0.021 +0.021 -0.009 +0.008 +0.018
  H6: Stocks that fall harder than the market on down days carry crash risk that investors demand compensation for, while stocks that hold up on down days are institutional 'safe' holdings supported by funds and the national t
     unstable     (ts_sum(((returns - mkt_ret) * (mkt_ret < 0)), 60) / ts_sum((mkt_ret < 0), 60))
                  Rank IC -0.005 +0.018 +0.014 -0.013 -0.001 -0.001 | residual IC -0.009 +0.024 +0.018 -0.010 +0.003 -0.001
     unstable     (ts_corr(returns, max(mkt_ret, 0), 60) - ts_corr(returns, min(mkt_ret, 0), 60))
                  Rank IC +0.005 +0.001 -0.007 +0.015 -0.010 -0.002 | residual IC +0.008 +0.001 -0.000 +0.014 -0.008 -0.001
     unstable     ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 60)
                  Rank IC +0.015 +0.024 +0.010 +0.019 +0.022 -0.005 | residual IC +0.006 +0.023 +0.011 +0.016 +0.019 -0.008
  H7: Under T+1, retail investors buy intraday and institutions trade at the open; persistent overnight gains reflect informed demand while intraday gains reflect retail chasing that reverses. The tug-of-war between the two co
     unstable     (rank(ts_mean(((open / delay(close, 1)) - 1), 20)) - rank(ts_mean(((close / open) - 1), 20)))
                  Rank IC +0.027 +0.015 +0.017 +0.017 +0.006 +0.006 | residual IC +0.012 -0.001 +0.006 +0.012 +0.000 -0.002
     unstable     -(ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 40))
                  Rank IC -0.010 -0.002 -0.017 -0.013 -0.002 +0.003 | residual IC -0.013 -0.003 -0.012 -0.012 -0.004 +0.001
     invalid      ((ts_mean(sign((((open / delay(close, 1)) - 1) - (mkt_ret - mkt_ret))), 40) * ts_mean(abs(((open / delay(close, 1)) - 1)), 40)) / ts_mean(abs(((close / open) - 1)), 40))
                  Rank IC - | residual IC -  [compares a sub-formula with itself]
  H8: Retail attention clusters on limit-up stocks and price-limit magnet effects make buyers queue, overshooting fair value; the overshoot is larger when volume surges at the same time and corrects within days.
     unstable     (-(ts_sum(limit_up, 20)) * rank((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))))
                  Rank IC +0.027 +0.009 +0.006 +0.005 +0.010 +0.010 | residual IC +0.015 +0.001 +0.001 -0.001 +0.004 +0.001
     accepted     (-(ts_mean((returns > 0.07), 20)) * ts_mean(mkt_breadth, 5))
                  Rank IC +0.032 +0.012 +0.015 +0.016 +0.012 +0.013 | residual IC +0.015 +0.000 +0.006 +0.007 +0.002 +0.002  (tuned to (-(ema((returns > 0.07), 40)) * ema(mkt_breadth, 5)))
     unstable     -(ts_sum((((high / delay(close, 1)) > 1.09) * (close < (high * 0.97))), 20))
                  Rank IC +0.025 +0.013 +0.005 +0.019 +0.007 +0.012 | residual IC +0.015 +0.005 +0.001 +0.014 +0.004 +0.006
  H9: Abnormal trading volume that is not accompanied by a price move signals disagreement or informed accumulation (high-volume return premium), while volume concentrated on down days relative to the market marks institutiona
     redundant    (ts_sum((dollar_volume * (returns > mkt_ret)), 20) / ts_sum(dollar_volume, 20))
                  Rank IC -0.040 -0.009 -0.010 -0.023 -0.008 -0.016 | residual IC -0.019 +0.013 +0.002 -0.011 +0.004 -0.003  [|corr| 0.75 with the cluster of ROC10, ROC20, ROC30, MA20]
     unstable     (rank((ts_mean(volume, 5) / ts_mean(volume, 120))) * (1 - rank(abs(ts_sum((returns - mkt_ret), 5)))))
                  Rank IC -0.026 -0.009 -0.002 -0.016 -0.012 -0.013 | residual IC -0.004 +0.011 +0.011 -0.005 -0.002 -0.001
     unstable     -(log((ts_mean((abs(returns) / dollar_volume), 20) / ts_mean((abs(returns) / dollar_volume), 120))))
                  Rank IC -0.028 -0.001 -0.022 -0.009 -0.012 -0.015 | residual IC -0.021 +0.010 -0.013 -0.003 -0.008 -0.011
  H10: CSI 300 members whose weight in the benchmark is growing receive passive and benchmark-tracking inflows, while stocks losing liquidity rank inside the index drift toward exclusion and are sold by index funds ahead of reb
     unstable     ts_slope(rank(ts_mean(dollar_volume, 20)), 120)
                  Rank IC -0.006 +0.009 -0.008 -0.005 +0.002 -0.006 | residual IC +0.000 +0.016 -0.002 -0.001 +0.004 -0.004
     unstable     (rank(ts_mean(dollar_volume, 20)) - delay(rank(ts_mean(dollar_volume, 20)), 60))
                  Rank IC -0.028 -0.004 -0.013 -0.018 -0.009 -0.016 | residual IC -0.012 +0.010 -0.003 -0.010 -0.001 -0.009
     unstable     (-((rank(ts_mean(dollar_volume, 60)) < 0.15)) * (age < 500))
                  Rank IC +0.005 +0.009 +0.003 +0.004 +0.008 +0.004 | residual IC +0.005 +0.009 +0.003 +0.003 +0.009 +0.004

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