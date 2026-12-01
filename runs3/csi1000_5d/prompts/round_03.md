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
  S3_02_14 = (rank(delay(pct_change(vwap, 120), 20)) - rank(ts_std(returns, 180)))
      round 2, Rank IC (Y1..Y6) +0.038 +0.057 +0.035 +0.040 +0.063 +0.022, residual IC +0.017 +0.039 +0.016 +0.023 +0.053 +0.009
      mechanism: Momentum in A-shares is masked by crashes of volatile, retail-favoured winners; once market and volatility exposure are removed, the firm-specific part of medium-term returns reflects slowly absorbed 
  S3_02_15 = (delay(pct_change(close, 100), 40) - delay(ts_sum(where((abs(returns) > 0.05), returns, 0), 40), 10))
      round 2, Rank IC (Y1..Y6) +0.015 +0.039 +0.021 +0.019 +0.033 +0.026, residual IC +0.008 +0.034 +0.013 +0.012 +0.030 +0.029
      mechanism: Investors underreact to information that arrives in many small pieces (frog-in-the-pan) because a steady trickle draws less attention than a few large jumps. Momentum made of continuous small moves th
  S3_02_16 = (rank((vwap / ts_max(high, 250))) - rank(ts_std(returns, 20)))
      round 2, Rank IC (Y1..Y6) +0.032 +0.059 +0.024 +0.034 +0.062 +0.043, residual IC +0.001 +0.038 +0.001 +0.008 +0.042 +0.023
      mechanism: Investors anchor on the 52-week high and sell into it, so good news for stocks near the high is absorbed slowly. In falling markets, names that stay near their high are those that institutions hold th
  S3_02_17 = where((ts_sum(mkt_ret, 20) > 0), -((ts_sum(limit_up, 20) * rank(pct_change(vwap, 30)))), 0)
      round 2, Rank IC (Y1..Y6) +0.068 +0.068 +0.069 +0.083 +0.043 +0.032, residual IC +0.011 +0.030 +0.023 +0.050 -0.000 +0.006
      mechanism: When a stock touches the limit but fails to close there (a broken board), the limit-chasing retail queue is filled by insiders and speculators unloading, which marks the top of the attention episode. 
  S3_02_18 = (ema(((close - vwap) / ((high - low) + (0.001 * close))), 10) * -(sign(zscore(ts_std(returns, 20)))))
      round 2, Rank IC (Y1..Y6) +0.045 +0.035 +0.035 +0.008 +0.025 +0.008, residual IC +0.027 +0.026 +0.034 +0.005 +0.014 +0.006
      mechanism: Institutions work orders through the session and finish late, so calm stocks that repeatedly close above the day's VWAP show persistent informed accumulation. In volatile names a strong close instead 
  S3_02_19 = -(ts_sum((((high / delay(vwap, 1)) > 1.095) * ((vwap / high) < 0.98)), 20))
      round 2, Rank IC (Y1..Y6) +0.072 +0.061 +0.041 +0.066 +0.056 +0.047, residual IC +0.008 +0.024 -0.006 +0.027 +0.013 +0.012
      mechanism: When a stock touches the limit but fails to close there (a broken board), the limit-chasing retail queue is filled by insiders and speculators unloading, which marks the top of the attention episode. 
  S3_02_20 = -(ts_max(((high - max(open, vwap)) / delay(close, 10)), 20))
      round 2, Rank IC (Y1..Y6) +0.085 +0.073 +0.059 +0.069 +0.062 +0.059, residual IC +0.013 +0.026 +0.002 +0.024 +0.015 +0.020
      mechanism: When a stock touches the limit but fails to close there (a broken board), the limit-chasing retail queue is filled by insiders and speculators unloading, which marks the top of the attention episode. 
  S3_02_21 = -(((ts_mean(dollar_volume, 10) / ema(dollar_volume, 90)) * sign(ts_sum(returns, 3))))
      round 2, Rank IC (Y1..Y6) +0.044 +0.031 +0.026 +0.030 +0.015 +0.016, residual IC +0.035 +0.023 +0.018 +0.019 -0.002 +0.005
      mechanism: Volume spikes in already volatile names come from attention-driven retail buying that temporarily pushes prices above value; the spike on an up day marks the peak of retail demand and is followed by g
  S3_02_22 = (-(rank(pct_change(close, 10))) * sign((ts_median(abs((mkt_breadth - 0.5)), 5) - 0.15)))
      round 2, Rank IC (Y1..Y6) +0.058 +0.016 +0.028 +0.058 +0.005 +0.010, residual IC +0.034 +0.002 +0.006 +0.039 -0.015 +0.009
      mechanism: Short-term reversal is the compensation for liquidity providers absorbing order-flow imbalances. When the whole market moves sharply (extreme breadth or big weekly moves), forced and correlated flows 
  S3_02_23 = (rank(ts_mean(((vwap - low) / ((high - low) + (0.001 * close))), 20)) - rank(ts_std(returns, 10)))
      round 2, Rank IC (Y1..Y6) +0.066 +0.055 +0.035 +0.033 +0.040 +0.031, residual IC +0.017 +0.032 +0.009 +0.009 +0.021 +0.015
      mechanism: Institutions work orders through the session and finish late, so calm stocks that repeatedly close above the day's VWAP show persistent informed accumulation. In volatile names a strong close instead 
  S3_02_24 = -((rank((volume / ts_median(volume, 180))) * rank(ts_std(returns, 20))))
      round 2, Rank IC (Y1..Y6) +0.017 +0.025 +0.014 +0.030 +0.021 +0.017, residual IC -0.002 +0.011 -0.004 +0.019 +0.014 +0.011
      mechanism: Volume spikes in already volatile names come from attention-driven retail buying that temporarily pushes prices above value; the spike on an up day marks the peak of retail demand and is followed by g
  S3_02_25 = (ts_corr((close / vwap), (volume / ts_median(dollar_volume, 10)), 20) * -(sign(zscore(ts_std(returns, 20)))))
      round 2, Rank IC (Y1..Y6) +0.032 +0.021 +0.034 +0.016 +0.020 +0.014, residual IC +0.002 +0.006 +0.018 +0.000 +0.004 +0.006
      mechanism: Institutions work orders through the session and finish late, so calm stocks that repeatedly close above the day's VWAP show persistent informed accumulation. In volatile names a strong close instead 
  S3_02_26 = (rank(log(vwap)) * sign(ts_sum(mkt_ret, 10)))
      round 2, Rank IC (Y1..Y6) -0.023 -0.011 -0.008 -0.019 -0.027 -0.017, residual IC -0.010 -0.006 -0.006 -0.012 -0.016 -0.006
      mechanism: Retail investors prefer low-priced shares because they feel cheaper and give more upside per lot (lottery preference, 100-share minimum lots), so low-price stocks are overpriced and underperform, more
  S3_02_27 = -(ts_sum(where((returns > 0), (dollar_volume / ts_median(dollar_volume, 60)), 0), 3))
      round 2, Rank IC (Y1..Y6) +0.044 +0.026 +0.019 +0.053 +0.023 +0.026, residual IC +0.017 +0.004 -0.009 +0.031 -0.007 +0.008
      mechanism: Volume spikes in already volatile names come from attention-driven retail buying that temporarily pushes prices above value; the spike on an up day marks the peak of retail demand and is followed by g

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.158, Y2 +0.118, Y3 +0.130, Y4 +0.102, Y5 +0.091, Y6 +0.074
    low liquidity                +0.102    high liquidity               +0.093
    low volatility               +0.094    high volatility              +0.098
    low recent return            +0.097    high recent return           +0.101
    after a rising market        +0.125    after a falling market       +0.100

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.009 -0.011 -0.003 -0.004 +0.005 -0.003 | -0.006 | -0.007 | +0.002 | -0.010 | -0.009 | -0.006 | -0.008 | -0.000
    5-day return                                     -0.037 +0.002 +0.005 -0.015 +0.005 +0.002 | -0.012 | -0.008 | -0.003 | -0.012 | -0.012 | -0.008 | -0.011 | -0.002
    20-day return                                    -0.014 +0.008 -0.005 -0.041 +0.028 +0.003 | -0.008 | -0.006 | +0.001 | -0.011 | -0.000 | -0.010 | -0.005 | -0.002
    return from 120 to 20 days ago                   -0.010 +0.018 -0.013 +0.004 +0.045 -0.005 | -0.002 | +0.018 | +0.006 | +0.013 | -0.001 | +0.016 | -0.005 | +0.018
    overnight gap, 20-day mean                       -0.018 +0.001 -0.005 -0.014 +0.012 +0.010 | -0.010 | +0.002 | -0.008 | +0.002 | -0.005 | +0.004 | +0.002 | -0.007
    intraday return, 20-day mean                     -0.003 +0.010 +0.001 -0.028 +0.024 -0.001 | -0.001 | -0.004 | +0.007 | -0.009 | +0.005 | -0.004 | -0.004 | +0.005
    daily range, 20-day mean                         +0.003 -0.002 +0.014 -0.000 +0.006 -0.019 | +0.002 | -0.004 | -0.004 | -0.007 | +0.004 | -0.008 | -0.012 | +0.013
    volatility, 20 days                              +0.005 -0.009 +0.012 +0.002 +0.005 -0.014 | +0.001 | -0.001 | -0.005 | -0.013 | +0.003 | -0.007 | -0.008 | +0.008
    volatility relative to the pool, 20 days         -0.015 -0.004 +0.001 -0.011 +0.011 -0.015 | -0.007 | -0.007 | -0.008 | -0.019 | -0.003 | -0.014 | -0.012 | +0.001
    correlation with the pool, 60 days               +0.006 -0.010 +0.005 +0.020 -0.011 +0.027 | +0.003 | +0.009 | +0.001 | +0.015 | +0.008 | +0.008 | +0.012 | +0.001
    volume / 60-day average volume                   +0.000 +0.005 +0.009 -0.039 +0.015 -0.002 | -0.010 | -0.002 | -0.002 | -0.010 | -0.004 | -0.009 | -0.007 | +0.004
    traded value, 20-day mean (size proxy)           -0.037 +0.012 -0.013 -0.001 +0.016 -0.006 | -0.003 | -0.012 | -0.005 | -0.008 | -0.005 | -0.004 | -0.014 | +0.005
    close location in the day's range, 10-day mean   -0.011 +0.014 +0.002 -0.015 +0.025 -0.004 | +0.002 | -0.005 | +0.011 | -0.009 | +0.007 | -0.009 | -0.002 | +0.006
    distance to the 250-day high                     -0.022 +0.025 -0.017 -0.006 +0.054 +0.004 | -0.001 | +0.013 | +0.005 | +0.008 | -0.001 | +0.019 | +0.000 | +0.013
    limit-up closes, 60 days                         +0.006 -0.015 +0.012 -0.013 -0.011 -0.006 | -0.003 | -0.002 | -0.004 | -0.008 | +0.006 | -0.015 | -0.014 | +0.005
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 2: 14 accepted of 30; model Rank IC by year after retraining: +0.1581 +0.1180 +0.1295 +0.1024 +0.0912 +0.0745
  H1: Investors underreact to information that arrives in many small pieces (frog-in-the-pan) because a steady trickle draws less attention than a few large jumps. Momentum made of continuous small moves therefore keeps drifti
     unstable     (delay(pct_change(close, 100), 20) * ts_rsquare(log(close), 120))
                  Rank IC -0.004 +0.013 -0.004 +0.003 +0.024 -0.027 | residual IC +0.015 +0.031 +0.014 +0.018 +0.045 -0.006
     accepted     (delay(pct_change(close, 100), 20) - delay(ts_sum(where((abs(returns) > 0.05), returns, 0), 100), 20))
                  Rank IC +0.026 +0.029 +0.007 +0.013 +0.030 +0.003 | residual IC +0.013 +0.031 +0.007 +0.011 +0.034 +0.008  (tuned to (delay(pct_change(close, 100), 40) - delay(ts_sum(where((abs(returns) > 0.05), returns, 0), 40), 10)))
     unstable     (sign(delay(pct_change(close, 100), 20)) * (ts_mean((returns > 0), 120) - ts_mean((returns < 0), 120)))
                  Rank IC -0.004 +0.005 +0.007 +0.001 -0.015 +0.001 | residual IC +0.007 +0.009 +0.008 +0.004 -0.005 -0.000
  H2: Investors anchor on the 52-week high and sell into it, so good news for stocks near the high is absorbed slowly. In falling markets, names that stay near their high are those that institutions hold through the selloff, a
     unstable     where((ts_sum(mkt_ret, 20) < 0), rank((close / ts_max(high, 250))), 0.5)
                  Rank IC -0.011 +0.035 -0.008 +0.003 +0.047 -0.032 | residual IC +0.018 +0.059 +0.010 +0.018 +0.065 -0.018
     unstable     (rank((close / ts_max(high, 250))) * rank(log(ts_mean(dollar_volume, 60))))
                  Rank IC -0.008 -0.005 +0.001 +0.013 +0.011 +0.003 | residual IC +0.003 +0.001 +0.001 +0.014 +0.011 +0.006
     accepted     (rank((close / ts_max(high, 250))) - rank(ts_std(returns, 60)))
                  Rank IC +0.023 +0.055 +0.020 +0.027 +0.063 +0.035 | residual IC -0.005 +0.035 -0.003 +0.005 +0.050 +0.016  (tuned to (rank((vwap / ts_max(high, 250))) - rank(ts_std(returns, 20))))
  H3: A-share returns repeat at annual frequency because of recurring calendar events: annual and interim report deadlines, dividend seasons, ST/delisting reviews and yearly fund rebalancing hit the same stocks at the same tim
     unstable     delay(pct_change(close, 21), 231)
                  Rank IC -0.001 +0.004 +0.001 -0.001 +0.018 +0.004 | residual IC +0.003 +0.005 +0.001 -0.001 +0.023 +0.006
     unstable     delay(pct_change(close, 5), 247)
                  Rank IC +0.001 -0.004 +0.002 -0.013 -0.010 +0.010 | residual IC +0.002 -0.003 +0.002 -0.011 -0.007 +0.011
     unstable     delay(ts_mean((returns - mkt_ret), 21), 231)
                  Rank IC -0.002 +0.001 -0.001 +0.000 +0.016 +0.001 | residual IC +0.001 +0.003 -0.000 +0.001 +0.021 +0.004
  H4: Volume spikes in already volatile names come from attention-driven retail buying that temporarily pushes prices above value; the spike on an up day marks the peak of retail demand and is followed by giveback. The model s
     accepted     -((rank((volume / ts_mean(volume, 60))) * rank(ts_std(returns, 20))))
                  Rank IC +0.015 +0.015 +0.012 +0.028 +0.011 +0.019 | residual IC -0.003 +0.003 -0.002 +0.019 +0.005 +0.013  (tuned to -((rank((volume / ts_median(volume, 180))) * rank(ts_std(returns, 20)))))
     accepted     -(ts_sum(where((returns > 0), (volume / ts_mean(volume, 60)), 0), 5))
                  Rank IC +0.039 +0.014 +0.012 +0.054 +0.018 +0.022 | residual IC +0.014 -0.006 -0.013 +0.034 -0.010 +0.005  (tuned to -(ts_sum(where((returns > 0), (dollar_volume / ts_median(dollar_volume, 60)), 0), 3)))
     accepted     -(((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)) * sign(ts_sum(returns, 5))))
                  Rank IC +0.039 +0.020 +0.004 +0.034 +0.020 +0.016 | residual IC +0.028 +0.007 -0.009 +0.021 +0.001 +0.003  (tuned to -(((ts_mean(dollar_volume, 10) / ema(dollar_volume, 90)) * sign(ts_sum(returns, 3)))))
  H5: Small, neglected CSI 1000 stocks react to market-wide news with a delay because few analysts and institutions follow them and their order books are thin. After a market move, stocks with a strong lagged response to the m
     unstable     (ts_corr(returns, delay(mkt_ret, 1), 60) * sign(ts_sum(mkt_ret, 3)))
                  Rank IC -0.011 +0.009 +0.013 -0.011 +0.004 -0.012 | residual IC -0.001 +0.009 +0.015 -0.007 +0.002 -0.016
     unstable     ((ts_cov(returns, delay(mkt_ret, 1), 120) / ts_std(mkt_ret, 120)) * sign(ts_sum(mkt_ret, 2)))
                  Rank IC -0.007 +0.009 +0.015 +0.004 -0.005 -0.008 | residual IC +0.002 +0.010 +0.016 +0.007 -0.005 -0.010
     unstable     ((ts_sum(mkt_ret, 5) - ts_sum(returns, 5)) * rank(ts_corr(returns, mkt_ret, 60)))
                  Rank IC -0.004 +0.005 +0.006 +0.008 +0.004 +0.002 | residual IC -0.013 +0.001 +0.001 +0.005 +0.002 +0.001
  H6: Institutions work orders through the session and finish late, so calm stocks that repeatedly close above the day's VWAP show persistent informed accumulation. In volatile names a strong close instead reflects retail chas
     accepted     (ts_mean(((close - vwap) / ((high - low) + (0.001 * close))), 10) * -(sign(zscore(ts_std(returns, 20)))))
                  Rank IC +0.045 +0.027 +0.033 +0.003 +0.022 +0.002 | residual IC +0.025 +0.020 +0.030 -0.000 +0.010 +0.003  (tuned to (ema(((close - vwap) / ((high - low) + (0.001 * close))), 10) * -(sign(zscore(ts_std(returns, 20))))))
     accepted     (rank(ts_mean(((close - low) / ((high - low) + (0.001 * close))), 10)) - rank(ts_std(returns, 20)))
                  Rank IC +0.046 +0.047 +0.022 +0.018 +0.041 +0.032 | residual IC -0.005 +0.023 -0.004 -0.007 +0.017 +0.011  (tuned to (rank(ts_mean(((vwap - low) / ((high - low) + (0.001 * close))), 20)) - rank(ts_std(returns, 10))))
     accepted     (ts_corr((close / vwap), (volume / ts_mean(volume, 20)), 20) * -(sign(zscore(ts_std(returns, 20)))))
                  Rank IC +0.026 +0.017 +0.032 +0.012 +0.013 +0.012 | residual IC +0.001 +0.005 +0.020 -0.002 +0.002 +0.006  (tuned to (ts_corr((close / vwap), (volume / ts_median(dollar_volume, 10)), 20) * -(sign(zscore(ts_std(returns, 20))))))
  H7: Short-term reversal is the compensation for liquidity providers absorbing order-flow imbalances. When the whole market moves sharply (extreme breadth or big weekly moves), forced and correlated flows overwhelm liquidity 
     redundant    where((ts_max(abs((mkt_breadth - 0.5)), 5) > 0.3), -(pct_change(close, 5)), 0)
                  Rank IC +0.060 +0.019 +0.023 +0.034 +0.032 +0.037 | residual IC +0.038 -0.005 -0.003 +0.013 +0.005 +0.010  [|corr| 0.75 with the cluster of ROC5, MA5, MA10, BETA5]
     unstable     where((abs(ts_sum(mkt_ret, 5)) > 0.03), -((pct_change(close, 5) - ts_sum(mkt_ret, 5))), 0)
                  Rank IC +0.080 +0.032 +0.056 +0.064 +0.068 -0.011 | residual IC +0.051 -0.004 +0.022 +0.037 +0.033 -0.029
     accepted     (-(rank(pct_change(close, 5))) * sign((ts_mean(abs((mkt_breadth - 0.5)), 5) - 0.15)))
                  Rank IC +0.052 +0.011 +0.023 +0.026 +0.016 +0.008 | residual IC +0.033 -0.006 +0.001 +0.008 -0.001 +0.006  (tuned to (-(rank(pct_change(close, 10))) * sign((ts_median(abs((mkt_breadth - 0.5)), 5) - 0.15))))
  H8: Retail investors prefer low-priced shares because they feel cheaper and give more upside per lot (lottery preference, 100-share minimum lots), so low-price stocks are overpriced and underperform, more so after rallies wh
     unstable     log(vwap)
                  Rank IC -0.055 -0.010 -0.019 -0.002 +0.006 -0.027 | residual IC -0.031 +0.012 -0.002 +0.009 +0.025 -0.010
     accepted     (rank(log(close)) * sign(ts_sum(mkt_ret, 15)))
                  Rank IC -0.024 -0.004 -0.017 -0.004 -0.021 -0.025 | residual IC -0.010 +0.001 -0.011 +0.007 -0.006 -0.012  (tuned to (rank(log(vwap)) * sign(ts_sum(mkt_ret, 10))))
     unstable     -((rank(-(log(close))) * rank(ts_std(returns, 20))))
                  Rank IC -0.004 +0.000 +0.001 +0.001 +0.010 -0.000 | residual IC -0.007 -0.002 -0.002 +0.000 +0.010 -0.002
  H9: When a stock touches the limit but fails to close there (a broken board), the limit-chasing retail queue is filled by insiders and speculators unloading, which marks the top of the attention episode. Failed limit-ups and
     accepted     -(ts_sum((((high / delay(close, 1)) > 1.095) * ((close / high) < 0.98)), 20))
                  Rank IC +0.039 +0.046 +0.030 +0.051 +0.041 +0.039 | residual IC -0.001 +0.022 -0.002 +0.024 +0.012 +0.013  (tuned to -(ts_sum((((high / delay(vwap, 1)) > 1.095) * ((vwap / high) < 0.98)), 20)))
     accepted     where((ts_sum(mkt_ret, 15) > 0), -((ts_sum(limit_up, 20) * rank(pct_change(close, 20)))), 0)
                  Rank IC +0.072 +0.066 +0.069 +0.081 +0.035 +0.032 | residual IC +0.009 +0.024 +0.019 +0.046 -0.007 +0.007  (tuned to where((ts_sum(mkt_ret, 20) > 0), -((ts_sum(limit_up, 20) * rank(pct_change(vwap, 30)))), 0))
     accepted     -(ts_max(((high - max(open, close)) / delay(close, 1)), 10))
                  Rank IC +0.056 +0.056 +0.036 +0.059 +0.048 +0.047 | residual IC -0.001 +0.015 -0.009 +0.024 +0.008 +0.016  (tuned to -(ts_max(((high - max(open, vwap)) / delay(close, 10)), 20)))
  H10: Momentum in A-shares is masked by crashes of volatile, retail-favoured winners; once market and volatility exposure are removed, the firm-specific part of medium-term returns reflects slowly absorbed institutional inform
     too_complex  (delay(ts_sum((returns - ((ts_cov(returns, mkt_ret, 120) / (ts_std(mkt_ret, 120) * ts_std(mkt_ret, 120))) * mkt_ret)), 100), 20) / ts_std(returns, 120))
                  Rank IC - | residual IC -  [size 24 / depth 9]
     accepted     (rank(delay(pct_change(close, 100), 20)) - rank(ts_std(returns, 60)))
                  Rank IC +0.051 +0.061 +0.029 +0.042 +0.082 +0.032 | residual IC +0.007 +0.036 +0.003 +0.017 +0.059 +0.010  (tuned to (rank(delay(pct_change(vwap, 120), 20)) - rank(ts_std(returns, 180))))
     empty        where((rank(log(ts_mean(dollar_volume, 60))) > 0.5), rank(delay(pct_change(close, 100), 20)), 0.5)
                  Rank IC - | residual IC -  [constant or mostly missing]

== Earlier hypotheses (round: accepted / formulas, mechanism) ==
  R1.H1: 2/3  Alpha158 contains only scale-free ratios, so the model has no notion of absolute size or price-impact cost. In the CSI 1000, retail inflows 
  R1.H2: 1/3  After market rallies, speculative retail money crowds into volatile names and pushes them above value, so they lag afterwards. After selloff
  R1.H3: 3/3  Stocks driven mostly by firm-specific noise draw lottery-seeking retail traders and are expensive to arbitrage, so they stay overpriced (the
  R1.H4: 3/3  Price-limit hits and extreme up days attract attention-driven retail buyers who keep bidding after the event. Limit queues also stop price d
  R1.H5: 0/3  Institutions trade liquid names slowly on fundamental news, so medium-term winners keep drifting. The drift is hidden by short-term reversal
  R1.H6: 0/3  Investors anchor on the 52-week high: they sell into prices near it and buy on the way back toward it. News is absorbed only partly, so stoc
  R1.H7: 2/3  Retail investors place orders overnight and buy at the open, while institutions trade during the session. Persistent overnight gains with in
  R1.H8: 1/3  Investors pay up for stocks that do well in rallies and avoid stocks that crash with the market. Stocks with high downside beta or negative 
  R1.H9: 0/3  Short-term reversal pays liquidity providers who absorb uninformed order flow. Its size depends on how illiquid the stock is and on whether 
  R1.H10: 1/3  Limit-down closes leave unfilled sell orders that are executed on the following days, so the selling continues. Trading resumes after a susp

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