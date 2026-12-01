You are a quantitative researcher. A LightGBM model already predicts China A-share returns from the 158
standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position and
price-volume correlations over 5-60 days) plus the factors listed below. Your job is to find what the model is
MISSING: information that explains the returns it gets wrong.

Setting (fixed):
- Universe: CSI 1000 members on each day (point-in-time), daily bars.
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
  S3_01_01 = (-(rank(log(ts_mean(dollar_volume, 40)))) * sign(ts_sum(mkt_ret, 15)))
      round 1, Rank IC (Y1..Y6) +0.074 +0.035 +0.038 +0.021 +0.058 +0.034, residual IC +0.055 +0.028 +0.042 +0.005 +0.046 +0.024
      mechanism: Alpha158 contains only scale-free ratios, so the model has no notion of absolute size or price-impact cost. In the CSI 1000, retail inflows and the small-cap/illiquidity premium accrue to the smallest
  S3_01_02 = (-(zscore(ts_std(returns, 60))) * sign(ts_sum(mkt_ret, 15)))
      round 1, Rank IC (Y1..Y6) +0.090 +0.024 +0.036 +0.025 +0.065 +0.045, residual IC +0.069 +0.014 +0.038 +0.006 +0.048 +0.031
      mechanism: After market rallies, speculative retail money crowds into volatile names and pushes them above value, so they lag afterwards. After selloffs, forced selling and margin calls hit volatile names hardes
  S3_01_03 = where((ts_sum(mkt_ret, 15) > 0), -(ts_max(returns, 60)), 0)
      round 1, Rank IC (Y1..Y6) +0.120 +0.095 +0.087 +0.068 +0.076 +0.055, residual IC +0.057 +0.034 +0.026 +0.009 +0.035 +0.028
      mechanism: Price-limit hits and extreme up days attract attention-driven retail buyers who keep bidding after the event. Limit queues also stop price discovery, so the overshoot is completed and then reversed ov
  S3_01_04 = -(log(ema(dollar_volume, 180)))
      round 1, Rank IC (Y1..Y6) +0.088 +0.036 +0.045 +0.029 +0.033 +0.030, residual IC +0.062 +0.006 +0.021 +0.001 +0.017 +0.014
      mechanism: Alpha158 contains only scale-free ratios, so the model has no notion of absolute size or price-impact cost. In the CSI 1000, retail inflows and the small-cap/illiquidity premium accrue to the smallest
  S3_01_05 = (ts_corr(returns, mkt_ret, 10) * abs(ts_corr(returns, mkt_ret, 5)))
      round 1, Rank IC (Y1..Y6) +0.092 +0.048 +0.065 +0.073 +0.026 +0.037, residual IC +0.043 +0.010 +0.022 +0.037 -0.001 +0.022
      mechanism: Stocks driven mostly by firm-specific noise draw lottery-seeking retail traders and are expensive to arbitrage, so they stay overpriced (the idiosyncratic volatility puzzle). Stocks that move with the
  S3_01_06 = -(ts_std((returns - ((ts_cov(returns, mkt_ret, 90) / (ts_std(mkt_ret, 30) * ts_std(mkt_ret, 90))) * mkt_ret)), 60))
      round 1, Rank IC (Y1..Y6) +0.089 +0.066 +0.056 +0.057 +0.056 +0.057, residual IC +0.029 +0.014 +0.002 +0.007 +0.021 +0.031
      mechanism: Stocks driven mostly by firm-specific noise draw lottery-seeking retail traders and are expensive to arbitrage, so they stay overpriced (the idiosyncratic volatility puzzle). Stocks that move with the
  S3_01_07 = (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))
      round 1, Rank IC (Y1..Y6) +0.054 +0.037 +0.035 +0.049 +0.027 +0.029, residual IC +0.013 +0.011 +0.003 +0.020 +0.002 +0.015
      mechanism: Stocks driven mostly by firm-specific noise draw lottery-seeking retail traders and are expensive to arbitrage, so they stay overpriced (the idiosyncratic volatility puzzle). Stocks that move with the
  S3_01_08 = log((min(age, 2000) + 1))
      round 1, Rank IC (Y1..Y6) +0.027 +0.030 +0.017 +0.007 +0.011 +0.025, residual IC +0.006 +0.020 +0.004 -0.001 +0.007 +0.025
      mechanism: Limit-down closes leave unfilled sell orders that are executed on the following days, so the selling continues. Trading resumes after a suspension with pent-up news that is absorbed slowly. Recently l
  S3_01_09 = -(ts_median((open > (delay(close, 1) * 1.005)), 10))
      round 1, Rank IC (Y1..Y6) +0.021 +0.019 +0.009 +0.017 +0.017 +0.011, residual IC +0.010 +0.011 +0.001 +0.009 +0.008 +0.004
      mechanism: Retail investors place orders overnight and buy at the open, while institutions trade during the session. Persistent overnight gains with intraday losses mark retail-driven overpricing that institutio
  S3_01_10 = -(ts_corr(returns, (mkt_ret * mkt_ret), 60))
      round 1, Rank IC (Y1..Y6) +0.046 +0.022 +0.035 +0.005 +0.010 +0.025, residual IC +0.020 -0.012 +0.002 -0.001 -0.001 +0.019
      mechanism: Investors pay up for stocks that do well in rallies and avoid stocks that crash with the market. Stocks with high downside beta or negative coskewness therefore carry a premium that a symmetric volati
  S3_01_11 = (ema(((close / open) - 1), 10) - ts_mean(((open / delay(close, 1)) - 1), 40))
      round 1, Rank IC (Y1..Y6) -0.061 -0.036 -0.041 -0.052 -0.025 -0.030, residual IC -0.019 +0.007 +0.003 -0.022 +0.002 -0.009
      mechanism: Retail investors place orders overnight and buy at the open, while institutions trade during the session. Persistent overnight gains with intraday losses mark retail-driven overpricing that institutio
  S3_01_12 = -(ts_skew(returns, 250))
      round 1, Rank IC (Y1..Y6) +0.054 +0.011 +0.023 +0.028 +0.015 +0.011, residual IC +0.030 -0.006 +0.003 +0.006 -0.004 +0.003
      mechanism: Price-limit hits and extreme up days attract attention-driven retail buyers who keep bidding after the event. Limit queues also stop price discovery, so the overshoot is completed and then reversed ov
  S3_01_13 = (-((ts_sum(limit_up, 60) + 1)) * rank((decay_linear(dollar_volume, 3) / ts_mean(volume, 90))))
      round 1, Rank IC (Y1..Y6) +0.070 +0.028 +0.035 +0.039 +0.014 +0.044, residual IC +0.033 -0.009 +0.005 +0.016 -0.010 +0.025
      mechanism: Price-limit hits and extreme up days attract attention-driven retail buyers who keep bidding after the event. Limit queues also stop price discovery, so the overshoot is completed and then reversed ov

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.162, Y2 +0.107, Y3 +0.128, Y4 +0.098, Y5 +0.086, Y6 +0.071
    low liquidity                +0.103    high liquidity               +0.088
    low volatility               +0.094    high volatility              +0.092
    low recent return            +0.096    high recent return           +0.094
    after a rising market        +0.124    after a falling market       +0.093

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.008 -0.010 -0.002 -0.005 +0.005 -0.004 | -0.005 | -0.006 | +0.003 | -0.011 | -0.009 | -0.006 | -0.007 | -0.000
    5-day return                                     -0.037 +0.004 +0.004 -0.015 +0.004 -0.000 | -0.012 | -0.008 | -0.002 | -0.013 | -0.012 | -0.008 | -0.010 | -0.003
    20-day return                                    -0.017 +0.009 -0.005 -0.042 +0.025 -0.001 | -0.009 | -0.008 | +0.003 | -0.013 | -0.002 | -0.010 | -0.008 | -0.003
    return from 120 to 20 days ago                   +0.010 +0.033 +0.013 +0.015 +0.048 -0.002 | +0.010 | +0.030 | +0.018 | +0.025 | +0.010 | +0.029 | +0.005 | +0.035
    overnight gap, 20-day mean                       -0.019 +0.003 -0.005 -0.014 +0.014 +0.010 | -0.009 | +0.002 | -0.009 | +0.002 | -0.005 | +0.006 | +0.002 | -0.006
    intraday return, 20-day mean                     -0.006 +0.010 +0.002 -0.029 +0.019 -0.004 | -0.003 | -0.007 | +0.009 | -0.012 | +0.003 | -0.005 | -0.006 | +0.004
    daily range, 20-day mean                         -0.000 -0.007 +0.015 -0.005 +0.002 -0.025 | -0.004 | -0.010 | -0.004 | -0.009 | +0.002 | -0.013 | -0.017 | +0.011
    volatility, 20 days                              +0.001 -0.014 +0.011 -0.004 -0.000 -0.020 | -0.005 | -0.009 | -0.006 | -0.015 | +0.001 | -0.014 | -0.013 | +0.005
    volatility relative to the pool, 20 days         -0.013 -0.008 +0.007 -0.014 +0.005 -0.021 | -0.010 | -0.012 | -0.003 | -0.018 | -0.002 | -0.018 | -0.015 | +0.001
    correlation with the pool, 60 days               -0.011 -0.014 -0.011 +0.016 -0.009 +0.028 | -0.003 | +0.004 | -0.007 | +0.009 | +0.002 | +0.001 | +0.006 | -0.007
    volume / 60-day average volume                   -0.008 +0.002 +0.009 -0.040 +0.011 -0.005 | -0.012 | -0.006 | -0.004 | -0.013 | -0.007 | -0.012 | -0.011 | +0.001
    traded value, 20-day mean (size proxy)           -0.036 +0.014 -0.001 +0.001 +0.015 -0.009 | -0.003 | -0.012 | +0.002 | -0.004 | -0.002 | -0.004 | -0.014 | +0.008
    close location in the day's range, 10-day mean   -0.007 +0.019 +0.006 -0.012 +0.024 -0.004 | +0.007 | -0.005 | +0.016 | -0.011 | +0.010 | -0.007 | +0.000 | +0.009
    distance to the 250-day high                     -0.002 +0.039 +0.007 +0.005 +0.056 +0.007 | +0.010 | +0.024 | +0.017 | +0.019 | +0.011 | +0.033 | +0.010 | +0.027
    limit-up closes, 60 days                         +0.010 -0.019 +0.010 -0.016 -0.013 -0.008 | -0.002 | -0.006 | +0.000 | -0.009 | +0.006 | -0.018 | -0.015 | +0.003
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 1: 13 accepted of 30; model Rank IC by year after retraining: +0.1616 +0.1075 +0.1284 +0.0978 +0.0858 +0.0706
  H1: Alpha158 contains only scale-free ratios, so the model has no notion of absolute size or price-impact cost. In the CSI 1000, retail inflows and the small-cap/illiquidity premium accrue to the smallest, least liquid names
     accepted     -(log(ts_mean(dollar_volume, 60)))
                  Rank IC +0.094 +0.038 +0.047 +0.031 +0.032 +0.036 | residual IC +0.057 +0.000 +0.016 -0.003 +0.012 +0.016  (tuned to -(log(ema(dollar_volume, 180))))
     redundant    log((ts_mean((abs(returns) / dollar_volume), 20) + 1e-12))
                  Rank IC +0.089 +0.013 +0.038 +0.016 +0.021 +0.028 | residual IC +0.064 -0.014 +0.019 -0.005 +0.005 +0.013  [|corr| 0.81 with the cluster of S3_01_04]
     accepted     (-(rank(log(ts_mean(dollar_volume, 20)))) * sign(ts_sum(mkt_ret, 10)))
                  Rank IC +0.067 +0.036 +0.032 +0.018 +0.059 +0.021 | residual IC +0.045 +0.024 +0.041 +0.004 +0.045 +0.007  (tuned to (-(rank(log(ts_mean(dollar_volume, 40)))) * sign(ts_sum(mkt_ret, 15))))
  H2: After market rallies, speculative retail money crowds into volatile names and pushes them above value, so they lag afterwards. After selloffs, forced selling and margin calls hit volatile names hardest, and liquidity pro
     accepted     (-(zscore(ts_std(returns, 20))) * sign(ts_sum(mkt_ret, 20)))
                  Rank IC +0.078 +0.004 +0.033 +0.023 +0.037 +0.038 | residual IC +0.053 -0.003 +0.041 +0.004 +0.015 +0.020  (tuned to (-(zscore(ts_std(returns, 60))) * sign(ts_sum(mkt_ret, 15))))
     unstable     (-(rank(ts_mean(((high - low) / close), 20))) * (ts_mean(mkt_breadth, 5) - 0.5))
                  Rank IC +0.034 +0.010 +0.025 +0.006 +0.025 -0.001 | residual IC +0.036 +0.021 +0.026 +0.002 +0.025 -0.001
     unstable     (-(rank((ts_cov(returns, mkt_ret, 60) / ts_std(mkt_ret, 60)))) * sign(ts_sum(mkt_ret, 10)))
                  Rank IC +0.044 +0.004 +0.045 -0.009 +0.051 -0.004 | residual IC +0.038 -0.003 +0.040 -0.018 +0.045 -0.012
  H3: Stocks driven mostly by firm-specific noise draw lottery-seeking retail traders and are expensive to arbitrage, so they stay overpriced (the idiosyncratic volatility puzzle). Stocks that move with the pool are priced by 
     accepted     -(ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / (ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60))) * mkt_ret)), 20))
                  Rank IC +0.108 +0.071 +0.067 +0.069 +0.052 +0.065 | residual IC +0.026 +0.006 +0.000 +0.008 +0.004 +0.031  (tuned to -(ts_std((returns - ((ts_cov(returns, mkt_ret, 90) / (ts_std(mkt_ret, 30) * ts_std(mkt_ret, 90))) * mkt_ret)), 60)))
     accepted     (ts_corr(returns, mkt_ret, 20) * abs(ts_corr(returns, mkt_ret, 20)))
                  Rank IC +0.085 +0.043 +0.061 +0.071 +0.038 +0.049 | residual IC +0.020 -0.004 +0.007 +0.027 +0.002 +0.029  (tuned to (ts_corr(returns, mkt_ret, 10) * abs(ts_corr(returns, mkt_ret, 5))))
     accepted     (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))
                  Rank IC +0.054 +0.037 +0.035 +0.049 +0.027 +0.029 | residual IC +0.013 +0.011 +0.003 +0.020 +0.002 +0.015
  H4: Price-limit hits and extreme up days attract attention-driven retail buyers who keep bidding after the event. Limit queues also stop price discovery, so the overshoot is completed and then reversed over the following day
     accepted     where((ts_sum(mkt_ret, 5) > 0), -(ts_max(returns, 20)), 0)
                  Rank IC +0.119 +0.078 +0.075 +0.072 +0.073 +0.059 | residual IC +0.039 +0.011 +0.012 +0.010 +0.019 +0.021  (tuned to where((ts_sum(mkt_ret, 15) > 0), -(ts_max(returns, 60)), 0))
     accepted     -(ts_skew(returns, 60))
                  Rank IC +0.049 +0.039 +0.037 +0.029 +0.011 +0.019 | residual IC +0.007 +0.004 -0.003 +0.003 -0.011 +0.004  (tuned to -(ts_skew(returns, 250)))
     accepted     (-((ts_sum(limit_up, 60) + 1)) * rank((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))))
                  Rank IC +0.039 +0.020 +0.022 +0.060 +0.015 +0.028 | residual IC -0.001 -0.014 -0.013 +0.034 -0.013 +0.009  (tuned to (-((ts_sum(limit_up, 60) + 1)) * rank((decay_linear(dollar_volume, 3) / ts_mean(volume, 90)))))
  H5: Institutions trade liquid names slowly on fundamental news, so medium-term winners keep drifting. The drift is hidden by short-term reversal in the 5-60 day features and shows up most when risk appetite is low (falling m
     unstable     delay(ts_sum((returns - mkt_ret), 100), 20)
                  Rank IC -0.017 +0.017 +0.003 -0.000 +0.025 -0.022 | residual IC -0.004 +0.031 +0.005 +0.014 +0.035 -0.014
     unstable     (delay(pct_change(close, 100), 20) / ts_std(returns, 120))
                  Rank IC -0.004 +0.014 -0.010 +0.009 +0.030 -0.027 | residual IC +0.006 +0.034 +0.004 +0.024 +0.040 -0.017
     unstable     where((ts_sum(mkt_ret, 20) < 0), (rank(delay(pct_change(close, 100), 20)) * rank(log(ts_mean(dollar_volume, 60)))), 0)
                  Rank IC -0.001 +0.007 +0.013 +0.015 +0.016 -0.009 | residual IC +0.004 +0.011 +0.014 +0.017 +0.016 -0.009
  H6: Investors anchor on the 52-week high: they sell into prices near it and buy on the way back toward it. News is absorbed only partly, so stocks near the high drift further up while stocks far below it stay cheap or drift 
     unstable     (close / ts_max(high, 250))
                  Rank IC -0.039 +0.022 -0.009 -0.006 +0.031 -0.009 | residual IC -0.013 +0.040 -0.002 +0.004 +0.048 +0.002
     unstable     -(ts_argmax(close, 250))
                  Rank IC +0.030 -0.010 +0.015 +0.009 -0.012 +0.000 | residual IC +0.020 -0.023 +0.008 -0.001 -0.029 -0.012
     unstable     ((close / ts_max(close, 250)) - (close / ts_max(close, 60)))
                  Rank IC -0.009 +0.028 +0.010 +0.003 +0.021 +0.001 | residual IC +0.006 +0.040 +0.010 +0.012 +0.034 +0.010
  H7: Retail investors place orders overnight and buy at the open, while institutions trade during the session. Persistent overnight gains with intraday losses mark retail-driven overpricing that institutions fade. The opposit
     accepted     (ts_mean(((close / open) - 1), 20) - ts_mean(((open / delay(close, 1)) - 1), 20))
                  Rank IC -0.047 -0.035 -0.043 -0.046 -0.018 -0.033 | residual IC -0.001 +0.009 +0.001 -0.017 +0.008 -0.010  (tuned to (ema(((close / open) - 1), 10) - ts_mean(((open / delay(close, 1)) - 1), 40)))
     accepted     -(ts_mean((open > (delay(close, 1) * 1.005)), 20))
                  Rank IC +0.047 +0.021 +0.015 +0.013 +0.019 +0.029 | residual IC +0.024 -0.004 -0.003 -0.004 +0.004 +0.014  (tuned to -(ts_median((open > (delay(close, 1) * 1.005)), 10)))
     unstable     -(ts_corr((open / delay(close, 1)), (close / open), 40))
                  Rank IC +0.002 +0.011 -0.012 -0.013 -0.004 +0.003 | residual IC -0.002 +0.006 -0.004 -0.012 -0.007 -0.002
  H8: Investors pay up for stocks that do well in rallies and avoid stocks that crash with the market. Stocks with high downside beta or negative coskewness therefore carry a premium that a symmetric volatility feature does no
     unstable     ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 60)
                  Rank IC -0.017 +0.006 -0.015 -0.028 +0.007 -0.036 | residual IC -0.005 +0.017 -0.010 -0.022 +0.020 -0.031
     accepted     -(ts_corr(returns, (mkt_ret * mkt_ret), 60))
                  Rank IC +0.046 +0.022 +0.035 +0.005 +0.010 +0.025 | residual IC +0.020 -0.012 +0.002 -0.001 -0.001 +0.019
     unstable     (ts_corr(returns, max(mkt_ret, 0), 60) - ts_corr(returns, min(mkt_ret, 0), 60))
                  Rank IC -0.027 -0.002 -0.010 +0.001 -0.002 -0.022 | residual IC -0.018 +0.015 +0.008 +0.005 +0.002 -0.017
  H9: Short-term reversal pays liquidity providers who absorb uninformed order flow. Its size depends on how illiquid the stock is and on whether the move was firm-specific or market-driven, and Alpha158's raw ROC features use
     unstable     (-(rank(pct_change(close, 5))) * rank(-(log(ts_mean(dollar_volume, 20)))))
                  Rank IC -0.007 +0.009 -0.010 -0.005 +0.006 -0.000 | residual IC -0.009 +0.011 -0.011 -0.002 +0.010 +0.003
     redundant    -(ts_sum((returns - ((ts_cov(returns, mkt_ret, 60) / (ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60))) * mkt_ret)), 5))
                  Rank IC +0.050 +0.011 +0.008 +0.040 +0.010 +0.016 | residual IC +0.030 -0.013 -0.016 +0.023 -0.011 +0.002  [|corr| 0.88 with the cluster of ROC5, MA5, MA10, BETA5]
     redundant    -(ts_sum(((returns * ts_mean(volume, 20)) / (volume + 1)), 5))
                  Rank IC +0.040 +0.010 +0.017 +0.022 +0.014 +0.011 | residual IC +0.035 -0.003 +0.005 +0.013 -0.000 +0.002  [|corr| 0.84 with the cluster of ROC5, MA5, MA10, BETA5]
  H10: Limit-down closes leave unfilled sell orders that are executed on the following days, so the selling continues. Trading resumes after a suspension with pent-up news that is absorbed slowly. Recently listed stocks still c
     unstable     (-(ts_sum(limit_down, 10)) - (ts_sum((returns < -0.07), 10) * 0.5))
                  Rank IC -0.013 +0.021 +0.003 +0.018 +0.033 +0.027 | residual IC -0.026 +0.009 -0.012 +0.001 +0.020 +0.017
     accepted     log((min(age, 2000) + 1))
                  Rank IC +0.027 +0.030 +0.017 +0.007 +0.011 +0.025 | residual IC +0.006 +0.020 +0.004 -0.001 +0.007 +0.025
     unstable     (-(ts_sum(suspended, 60)) * sign(ts_sum(returns, 5)))
                  Rank IC +0.013 +0.002 -0.001 -0.009 -0.000 +0.004 | residual IC +0.013 -0.000 -0.001 -0.010 -0.002 +0.003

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