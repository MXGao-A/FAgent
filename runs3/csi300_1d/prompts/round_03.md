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
  S3_02_09 = (-(ts_sum((((high / delay(close, 1)) > 1.05) * ((returns - mkt_ret) > 0.05)), 40)) * (decay_linear(mkt_breadth, 10) > 0.5))
      round 2, Rank IC (Y1..Y6) +0.065 +0.025 +0.039 +0.032 +0.012 +0.056, residual IC +0.038 +0.011 +0.030 +0.018 -0.009 +0.037
      mechanism: Stocks that recently had limit-up or near-limit days remain on retail watchlists; in hot markets, speculative money keeps them overpriced long after the event, and the overpricing unwinds slowly once 
  S3_02_10 = where((ts_sum(index_ret, 3) < 0), rank(ts_sum(delay((returns - mkt_ret), 20), 60)), 0.5)
      round 2, Rank IC (Y1..Y6) +0.017 +0.040 +0.019 +0.046 +0.025 +0.013, residual IC +0.006 +0.037 +0.009 +0.040 +0.026 +0.004
      mechanism: During market declines, funds and the national team concentrate buying in proven winners (flight to quality) and sell laggards to meet redemptions, so intermediate-term winners keep outperforming. Dur
  S3_02_11 = (ts_corr(returns, mkt_ret, 5) - ts_corr(returns, mkt_ret, 180))
      round 2, Rank IC (Y1..Y6) +0.038 +0.028 +0.007 +0.021 +0.005 +0.015, residual IC +0.023 +0.015 -0.002 +0.014 -0.004 +0.008
      mechanism: Stocks entering institutional and ETF portfolios start to co-move with the pool because flows hit them together with other holdings. Rising comovement therefore marks new institutional demand that is 
  S3_02_12 = (rank((ts_max(high, 20) / ts_max(high, 252))) - rank((ts_std(returns, 40) / ts_std(returns, 250))))
      round 2, Rank IC (Y1..Y6) +0.021 +0.026 +0.010 +0.016 +0.024 +0.017, residual IC -0.002 +0.019 -0.000 +0.006 +0.018 +0.007
      mechanism: Anchoring on the 52-week high slows the price response to good news most when nothing draws attention to the stock: calm, low-volume approaches to the high attract no momentum chasers, so the drift th

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.081, Y2 +0.057, Y3 +0.051, Y4 +0.049, Y5 +0.044, Y6 +0.044
    low liquidity                +0.050    high liquidity               +0.056
    low volatility               +0.051    high volatility              +0.049
    low recent return            +0.055    high recent return           +0.047
    after a rising market        +0.050    after a falling market       +0.059

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.001 -0.014 +0.015 +0.008 +0.002 -0.007 | +0.008 | -0.011 | +0.009 | -0.002 | -0.003 | -0.002 | -0.004 | +0.006
    5-day return                                     -0.020 -0.002 +0.001 +0.001 +0.003 -0.002 | +0.003 | -0.011 | +0.007 | -0.006 | -0.007 | -0.004 | +0.001 | -0.008
    20-day return                                    -0.024 +0.012 +0.006 -0.009 +0.008 +0.000 | -0.003 | +0.003 | +0.014 | -0.003 | +0.006 | -0.005 | +0.004 | -0.008
    return from 120 to 20 days ago                   -0.018 +0.025 +0.003 -0.004 +0.027 -0.001 | +0.002 | +0.006 | +0.010 | +0.010 | +0.004 | +0.013 | -0.002 | +0.015
    overnight gap, 20-day mean                       -0.003 +0.010 +0.009 +0.004 +0.006 -0.004 | +0.006 | +0.006 | +0.010 | +0.002 | +0.007 | +0.005 | +0.004 | +0.004
    intraday return, 20-day mean                     -0.021 +0.009 -0.001 -0.015 +0.009 +0.001 | -0.007 | -0.000 | +0.007 | -0.004 | -0.007 | -0.005 | +0.001 | -0.008
    daily range, 20-day mean                         -0.020 +0.001 -0.011 -0.009 +0.012 -0.017 | -0.009 | -0.007 | -0.014 | -0.008 | -0.002 | -0.013 | -0.019 | +0.008
    volatility, 20 days                              -0.012 +0.002 -0.001 -0.006 +0.009 -0.014 | -0.005 | -0.004 | -0.006 | -0.007 | +0.001 | -0.009 | -0.014 | +0.010
    volatility relative to the pool, 20 days         -0.034 +0.006 -0.007 -0.012 +0.011 -0.014 | -0.015 | -0.006 | -0.010 | -0.012 | -0.006 | -0.012 | -0.017 | +0.003
    correlation with the pool, 60 days               +0.030 -0.016 +0.007 +0.016 -0.004 +0.007 | +0.012 | +0.006 | +0.003 | +0.012 | +0.006 | +0.006 | +0.008 | +0.005
    volume / 60-day average volume                   -0.001 +0.010 +0.013 -0.013 -0.002 -0.002 | -0.003 | +0.005 | +0.004 | -0.001 | +0.000 | -0.001 | +0.004 | -0.002
    traded value, 20-day mean (size proxy)           -0.022 +0.009 -0.007 +0.006 +0.012 -0.012 | -0.001 | -0.001 | +0.002 | +0.002 | -0.006 | +0.003 | -0.008 | +0.005
    close location in the day's range, 10-day mean   -0.007 +0.004 +0.003 -0.002 +0.007 -0.012 | +0.001 | -0.006 | +0.006 | -0.005 | -0.001 | -0.001 | +0.002 | -0.005
    distance to the 250-day high                     -0.023 +0.031 +0.007 +0.000 +0.029 +0.002 | +0.003 | +0.009 | +0.016 | +0.008 | +0.007 | +0.017 | +0.011 | +0.003
    limit-up closes, 60 days                         -0.014 -0.007 -0.006 -0.007 -0.005 +0.001 | -0.005 | -0.002 | -0.004 | -0.006 | -0.007 | -0.008 | -0.015 | +0.004
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 2: 4 accepted of 30; model Rank IC by year after retraining: +0.0813 +0.0565 +0.0515 +0.0487 +0.0438 +0.0437
  H1: In heavily traded large caps, short-term price moves are mostly driven by retail order-flow imbalance and liquidity demand, which market makers and arbitrageurs absorb and then reverse. In thinly traded members, informat
     redundant    ((rank(ts_mean(dollar_volume, 20)) - 0.5) * -(zscore(ts_sum((returns - mkt_ret), 5))))
                  Rank IC -0.058 -0.027 -0.017 -0.016 -0.020 -0.022 | residual IC -0.022 -0.000 +0.008 +0.005 +0.007 -0.001  [|corr| 0.84 with the cluster of ROC5, MA5, MA10, BETA5]
     unstable     -((zscore(ts_sum((returns - mkt_ret), 5)) * zscore((ts_mean(volume, 5) / ts_mean(volume, 60)))))
                  Rank IC +0.017 +0.003 -0.002 -0.001 +0.009 +0.005 | residual IC +0.016 +0.001 -0.003 -0.003 +0.006 +0.004
     redundant    where((rank(ts_mean(dollar_volume, 20)) > 0.5), -(rank(pct_change(close, 5))), rank(pct_change(close, 5)))
                  Rank IC -0.056 -0.031 -0.024 -0.019 -0.020 -0.025 | residual IC -0.019 -0.003 +0.002 +0.002 +0.007 -0.003  [|corr| 0.90 with the cluster of ROC5, MA5, MA10, BETA5]
  H2: Low-volatility CSI 300 members are held mainly by institutions that rebalance gradually, so their relative moves reflect information and trend over the following weeks. High-volatility names are retail-dominated and thei
     redundant    ((0.5 - rank(ts_std(returns, 60))) * zscore(ts_sum((returns - mkt_ret), 20)))
                  Rank IC -0.050 -0.007 -0.006 -0.024 -0.015 -0.018 | residual IC -0.026 +0.014 +0.011 -0.012 +0.006 -0.003  [|corr| 0.85 with the cluster of ROC10, ROC20, ROC30, MA20]
     redundant    where((rank(ts_std(returns, 20)) < 0.4), rank(ts_sum((returns - mkt_ret), 10)), 0.5)
                  Rank IC -0.053 -0.024 -0.013 -0.022 -0.018 -0.014 | residual IC -0.024 -0.000 +0.007 -0.007 +0.003 +0.001  [|corr| 0.71 with the cluster of ROC10, ROC20, ROC30, MA20]
     redundant    (decay_linear((returns - mkt_ret), 20) / ts_mean((high / low), 60))
                  Rank IC -0.051 -0.017 -0.010 -0.023 -0.018 -0.018 | residual IC -0.021 +0.010 +0.012 -0.006 +0.007 +0.001  [|corr| 0.92 with the cluster of ROC10, ROC20, ROC30, MA20]
  H3: During market declines, funds and the national team concentrate buying in proven winners (flight to quality) and sell laggards to meet redemptions, so intermediate-term winners keep outperforming. During rallies, retail 
     unstable     (-(ts_sum(mkt_ret, 20)) * zscore(log((delay(close, 20) / delay(close, 120)))))
                  Rank IC +0.003 +0.007 +0.014 +0.015 +0.005 +0.013 | residual IC +0.007 +0.008 +0.007 +0.014 +0.004 +0.010
     unstable     ((0.5 - ts_mean(mkt_breadth, 20)) * rank((close / ts_max(high, 252))))
                  Rank IC -0.000 +0.025 +0.003 +0.023 +0.009 -0.003 | residual IC +0.000 +0.028 +0.000 +0.024 +0.010 -0.006
     accepted     where((ts_sum(index_ret, 20) < 0), rank(ts_sum(delay((returns - mkt_ret), 20), 100)), 0.5)
                  Rank IC +0.003 +0.060 +0.030 +0.025 +0.028 +0.004 | residual IC -0.012 +0.051 +0.015 +0.015 +0.030 -0.006  (tuned to where((ts_sum(index_ret, 3) < 0), rank(ts_sum(delay((returns - mkt_ret), 20), 60)), 0.5))
  H4: On market down days, institutional holders and state-backed funds defend the stocks they own, so stocks that hold up while the pool falls reveal support from patient buyers that keeps working over the next days. Outperfo
     unstable     (ts_sum(((returns - mkt_ret) * (mkt_ret < 0)), 10) / (ts_sum((mkt_ret < 0), 10) + 1))
                  Rank IC -0.037 -0.005 +0.003 -0.012 -0.008 -0.009 | residual IC -0.027 +0.009 +0.015 -0.004 +0.007 +0.003
     unstable     ts_sum(((returns - mkt_ret) * (mkt_breadth < 0.3)), 20)
                  Rank IC -0.031 +0.005 -0.008 -0.008 -0.005 -0.003 | residual IC -0.030 +0.016 -0.001 -0.004 +0.004 +0.003
     unstable     ema(((returns - mkt_ret) * (0.5 - mkt_breadth)), 10)
                  Rank IC -0.021 -0.008 -0.005 -0.013 -0.007 -0.008 | residual IC -0.025 -0.001 +0.000 -0.010 -0.003 -0.001
  H5: Stocks that recently had limit-up or near-limit days remain on retail watchlists; in hot markets, speculative money keeps them overpriced long after the event, and the overpricing unwinds slowly once attention moves on. 
     unstable     (-((ts_sum(limit_up, 60) - ts_sum(limit_up, 10))) * ts_sum(mkt_ret, 20))
                  Rank IC +0.021 +0.015 +0.003 +0.007 +0.018 +0.011 | residual IC +0.018 +0.011 +0.004 +0.002 +0.015 +0.008
     accepted     (-(ts_sum((((high / delay(close, 1)) > 1.05) * ((returns - mkt_ret) > 0.05)), 60)) * (ts_mean(mkt_breadth, 10) > 0.5))
                  Rank IC +0.054 +0.031 +0.021 +0.019 +0.006 +0.064 | residual IC +0.024 +0.018 +0.017 +0.004 -0.012 +0.055  (tuned to (-(ts_sum((((high / delay(close, 1)) > 1.05) * ((returns - mkt_ret) > 0.05)), 40)) * (decay_linear(mkt_breadth, 10) > 0.5)))
     unstable     (-((ts_sum(limit_up, 60) > 0)) * rank((close / ts_min(low, 60))))
                  Rank IC +0.024 +0.010 +0.015 +0.014 +0.005 +0.009 | residual IC +0.012 +0.001 +0.007 +0.008 -0.006 -0.001
  H6: Under T+1, retail day traders recycle existing holdings intraday, creating wide intraday swings that do not move the close much. A large range relative to net movement marks speculative churn and attention, which inflate
     unstable     -((ts_mean(log((high / low)), 20) / ts_mean(abs(returns), 20)))
                  Rank IC +0.010 +0.001 +0.012 +0.004 -0.004 -0.009 | residual IC +0.016 +0.003 +0.011 +0.003 -0.003 -0.005
     unstable     (abs((close - delay(close, 20))) / ts_sum((high - low), 20))
                  Rank IC -0.005 -0.001 +0.024 -0.016 -0.012 +0.001 | residual IC -0.001 +0.003 +0.020 -0.014 -0.005 +0.001
     unstable     -((ts_mean(((high - low) / vwap), 10) / ts_std(returns, 60)))
                  Rank IC +0.020 +0.003 -0.006 +0.022 +0.007 +0.004 | residual IC +0.005 -0.007 -0.014 +0.015 -0.007 -0.001
  H7: Less-followed members incorporate market-wide news with a lag of one or more days because their investors trade less often and analysts cover them less. When the market has moved, those stocks still have to catch up to t
     unstable     (ts_corr(returns, delay(mkt_ret, 2), 120) * mkt_ret)
                  Rank IC +0.009 +0.000 -0.013 +0.030 +0.008 +0.005 | residual IC +0.008 -0.001 -0.011 +0.029 +0.009 +0.003
     unstable     ((ts_corr(returns, delay(mkt_ret, 1), 120) + ts_corr(returns, delay(mkt_ret, 2), 120)) * ts_sum(mkt_ret, 3))
                  Rank IC +0.004 +0.003 -0.013 +0.014 +0.002 -0.010 | residual IC +0.008 +0.004 -0.012 +0.015 +0.002 -0.010
     redundant    (((ts_sum(mkt_ret, 5) * ts_corr(returns, mkt_ret, 60)) * (ts_std(returns, 60) / ts_std(mkt_ret, 60))) - ts_sum(returns, 5))
                  Rank IC +0.044 +0.031 +0.012 +0.018 +0.019 +0.018 | residual IC +0.012 +0.005 -0.010 -0.001 -0.007 -0.002  [|corr| 0.88 with the cluster of ROC5, MA5, MA10, BETA5]
  H8: Stocks entering institutional and ETF portfolios start to co-move with the pool because flows hit them together with other holdings. Rising comovement therefore marks new institutional demand that is still being built, w
     accepted     (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))
                  Rank IC +0.040 +0.009 +0.017 +0.021 +0.008 +0.016 | residual IC +0.025 -0.003 +0.006 +0.013 -0.004 +0.008  (tuned to (ts_corr(returns, mkt_ret, 5) - ts_corr(returns, mkt_ret, 180)))
     unstable     (ts_corr(returns, index_ret, 60) * (1 - rank(ts_mean(dollar_volume, 20))))
                  Rank IC +0.041 +0.003 +0.020 +0.014 -0.001 +0.015 | residual IC +0.035 -0.011 +0.013 +0.010 -0.011 +0.005
     redundant    (ts_corr(returns, mkt_ret, 60) * (0.5 - rank(ts_std(returns, 20))))
                  Rank IC +0.041 +0.005 +0.015 +0.023 +0.004 +0.021 | residual IC +0.021 -0.010 +0.004 +0.013 -0.013 +0.009  [|corr| 0.75 with the cluster of S3_01_07, S3_01_08]
  H9: Anchoring on the 52-week high slows the price response to good news most when nothing draws attention to the stock: calm, low-volume approaches to the high attract no momentum chasers, so the drift that follows is not ye
     unstable     (rank((close / ts_max(high, 252))) * (1 - rank(ts_std(returns, 60))))
                  Rank IC -0.003 +0.029 +0.015 +0.005 +0.020 +0.008 | residual IC -0.018 +0.030 +0.010 +0.001 +0.026 +0.004
     invalid      (ts_sum((close >= ts_max(close, 252)), 20) * (1 - rank((ts_mean(volume, 20) / ts_mean(volume, 120)))))
                  Rank IC - | residual IC -  [look-back 272 days]
     accepted     (rank((ts_max(high, 20) / ts_max(high, 252))) - rank((ts_std(returns, 20) / ts_std(returns, 252))))
                  Rank IC +0.016 +0.024 +0.008 +0.020 +0.031 +0.017 | residual IC -0.010 +0.015 -0.005 +0.009 +0.022 +0.005  (tuned to (rank((ts_max(high, 20) / ts_max(high, 252))) - rank((ts_std(returns, 40) / ts_std(returns, 250)))))
  H10: Retail investors show the disposition effect: they sell winners too early and hold losers. Stocks where the average holder sits on an unrealised gain face early selling that holds the price below fair value, so they drif
     unstable     (1 - ((ts_sum((vwap * volume), 120) / ts_sum(volume, 120)) / close))
                  Rank IC -0.032 +0.015 +0.001 -0.009 +0.009 -0.010 | residual IC -0.026 +0.026 +0.007 -0.002 +0.025 -0.004
     unstable     (log(close) - log((ts_sum(dollar_volume, 250) / ts_sum(volume, 250))))
                  Rank IC -0.020 +0.027 +0.012 -0.003 +0.021 -0.001 | residual IC -0.029 +0.032 +0.010 -0.001 +0.031 -0.003
     empty        min(log(((close * ts_sum(volume, 120)) / ts_sum(dollar_volume, 120))), 0)
                  Rank IC - | residual IC -  [constant or mostly missing]

== Earlier hypotheses (round: accepted / formulas, mechanism) ==
  R1.H1: 1/3  Institutional investors in large A-shares build positions slowly over months as fundamental news diffuses, so intermediate-horizon trends pe
  R1.H2: 1/3  Investors under-react to information that arrives in many small pieces (continuous information) and over-react to a few large jumps. Momentu
  R1.H3: 1/3  Traders anchor on the 52-week high and are reluctant to bid prices through it, so stocks near the high under-react to good news and then dri
  R1.H4: 2/3  Retail-dominated A-share trading overprices stocks with high idiosyncratic risk and lottery-like payoffs; the overpricing is corrected as th
  R1.H5: 2/3  After market rallies, speculative high-volatility stocks have already absorbed retail inflows and mean-revert, while after selloffs they wer
  R1.H6: 0/3  Stocks that fall harder than the market on down days carry crash risk that investors demand compensation for, while stocks that hold up on d
  R1.H7: 0/3  Under T+1, retail investors buy intraday and institutions trade at the open; persistent overnight gains reflect informed demand while intrad
  R1.H8: 1/3  Retail attention clusters on limit-up stocks and price-limit magnet effects make buyers queue, overshooting fair value; the overshoot is lar
  R1.H9: 0/3  Abnormal trading volume that is not accompanied by a price move signals disagreement or informed accumulation (high-volume return premium), 
  R1.H10: 0/3  CSI 300 members whose weight in the benchmark is growing receive passive and benchmark-tracking inflows, while stocks losing liquidity rank 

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

== Your task (round 3) ==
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