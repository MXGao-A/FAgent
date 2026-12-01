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
  S3_03_28 = where((ts_sum(mkt_ret, 5) < 0), (ts_sum(where((returns < 0), (volume / ema(dollar_volume, 60)), 0), 15) * rank(-(pct_change(close, 3)))), 0)
      round 3, Rank IC (Y1..Y6) +0.038 +0.025 +0.034 +0.030 +0.030 +0.030, residual IC +0.025 +0.008 +0.014 +0.011 +0.016 +0.016
      mechanism: Margin calls, stop-losses and fund redemptions force heavy selling on down days whatever the news. Liquidity providers demand a discount to absorb it, and the price recovers once the forced flow ends.
  S3_03_29 = (-(rank((ts_mean(dollar_volume, 30) / ts_mean(dollar_volume, 250)))) * sign(ts_sum(mkt_ret, 20)))
      round 3, Rank IC (Y1..Y6) +0.073 +0.031 +0.016 +0.019 +0.025 +0.024, residual IC +0.033 +0.024 +0.008 +0.003 +0.006 +0.002
      mechanism: Turnover that rises over months marks a stock that retail attention has discovered. The crowding pushes the price above value, and the price corrects when attention moves on, mostly after rallies. Err
  S3_03_30 = -((ts_std(dollar_volume, 40) / ts_mean(dollar_volume, 30)))
      round 3, Rank IC (Y1..Y6) +0.039 +0.058 +0.032 +0.051 +0.042 +0.011, residual IC +0.006 +0.030 -0.004 +0.031 +0.029 -0.005
      mechanism: Turnover that rises over months marks a stock that retail attention has discovered. The crowding pushes the price above value, and the price corrects when attention moves on, mostly after rallies. Err
  S3_03_31 = ((rank((vwap / ts_max(high, 120))) * rank(pct_change(vwap, 20))) * (ts_sum(limit_up, 30) < 1))
      round 3, Rank IC (Y1..Y6) +0.006 +0.031 +0.023 +0.013 +0.017 +0.015, residual IC -0.000 +0.025 +0.016 +0.008 +0.006 +0.010
      mechanism: Winners split into two kinds. Those that reach new highs through steady, orderly gains are bought by institutions on information and keep drifting, because anchoring slows the reaction. Those that got
  S3_03_32 = log((ema((abs(returns) / dollar_volume), 3) / ema((abs(returns) / dollar_volume), 90)))
      round 3, Rank IC (Y1..Y6) +0.058 +0.032 +0.032 +0.049 +0.027 +0.030, residual IC +0.020 +0.003 +0.001 +0.025 +0.001 +0.011
      mechanism: Price impact per unit traded measures how thin the order book is, which size alone does not capture. A sudden rise in impact means liquidity providers withdrew, and prices then carry a temporary disco
  S3_03_33 = -((ts_mean(((high - low) / close), 20) / ts_std(returns, 15)))
      round 3, Rank IC (Y1..Y6) -0.029 -0.027 -0.024 -0.015 -0.024 -0.008, residual IC -0.008 -0.014 -0.009 +0.001 -0.010 +0.009
      mechanism: Under T+1 settlement, intraday churning by day traders (holding stock already) produces wide ranges without net moves. That reflects disagreement and retail speculation, which leads to overpricing aft
  S3_03_34 = where((ts_sum(mkt_ret, 30) > 0), -(rank((ts_std(returns, 60) / ts_std(returns, 250)))), 0)
      round 3, Rank IC (Y1..Y6) +0.089 +0.051 +0.037 +0.048 +0.036 +0.054, residual IC +0.021 +0.010 +0.008 +0.006 -0.001 +0.023
      mechanism: A sudden rise in a stock's volatility relative to its own history is a fresh attention shock that draws lottery-seeking retail buyers, especially when the stock used to be calm. The resulting overpric
  S3_03_35 = -(log((ts_median(dollar_volume, 15) / decay_linear(dollar_volume, 250))))
      round 3, Rank IC (Y1..Y6) +0.049 +0.022 +0.031 +0.033 +0.002 +0.049, residual IC -0.005 -0.007 +0.001 +0.011 -0.039 +0.019
      mechanism: Turnover that rises over months marks a stock that retail attention has discovered. The crowding pushes the price above value, and the price corrects when attention moves on, mostly after rallies. Err
  S3_03_36 = -((ts_std(returns, 15) / ts_std(returns, 30)))
      round 3, Rank IC (Y1..Y6) +0.029 +0.021 +0.033 +0.026 +0.027 +0.006, residual IC -0.001 +0.007 +0.013 +0.012 +0.002 -0.005
      mechanism: A sudden rise in a stock's volatility relative to its own history is a fresh attention shock that draws lottery-seeking retail buyers, especially when the stock used to be calm. The resulting overpric

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.160, Y2 +0.121, Y3 +0.128, Y4 +0.106, Y5 +0.093, Y6 +0.070
    low liquidity                +0.100    high liquidity               +0.097
    low volatility               +0.092    high volatility              +0.100
    low recent return            +0.097    high recent return           +0.103
    after a rising market        +0.125    after a falling market       +0.101

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.009 -0.010 -0.001 -0.005 +0.005 -0.004 | -0.006 | -0.006 | +0.002 | -0.010 | -0.009 | -0.006 | -0.009 | +0.001
    5-day return                                     -0.037 +0.004 +0.007 -0.015 +0.006 +0.001 | -0.011 | -0.007 | -0.003 | -0.011 | -0.011 | -0.008 | -0.011 | -0.001
    20-day return                                    -0.018 +0.008 -0.007 -0.042 +0.028 +0.001 | -0.008 | -0.006 | -0.000 | -0.012 | +0.001 | -0.012 | -0.006 | -0.004
    return from 120 to 20 days ago                   -0.012 +0.017 -0.016 +0.003 +0.045 -0.007 | -0.003 | +0.017 | +0.004 | +0.012 | -0.003 | +0.015 | -0.004 | +0.015
    overnight gap, 20-day mean                       -0.017 +0.002 -0.004 -0.014 +0.012 +0.011 | -0.009 | +0.002 | -0.007 | +0.002 | -0.005 | +0.005 | +0.002 | -0.005
    intraday return, 20-day mean                     -0.007 +0.009 -0.001 -0.029 +0.024 -0.003 | -0.002 | -0.005 | +0.005 | -0.010 | +0.005 | -0.006 | -0.004 | +0.002
    daily range, 20-day mean                         -0.001 -0.006 +0.009 -0.002 +0.007 -0.022 | -0.001 | -0.004 | -0.008 | -0.008 | +0.002 | -0.009 | -0.013 | +0.008
    volatility, 20 days                              +0.002 -0.012 +0.009 +0.002 +0.006 -0.017 | -0.001 | -0.001 | -0.007 | -0.013 | +0.002 | -0.008 | -0.008 | +0.005
    volatility relative to the pool, 20 days         -0.020 -0.007 -0.005 -0.011 +0.012 -0.019 | -0.010 | -0.008 | -0.012 | -0.019 | -0.004 | -0.015 | -0.012 | -0.004
    correlation with the pool, 60 days               +0.006 -0.009 +0.009 +0.020 -0.012 +0.029 | +0.004 | +0.009 | +0.003 | +0.015 | +0.008 | +0.009 | +0.010 | +0.004
    volume / 60-day average volume                   -0.002 +0.005 +0.010 -0.040 +0.016 -0.002 | -0.009 | -0.002 | -0.002 | -0.009 | -0.004 | -0.009 | -0.007 | +0.002
    traded value, 20-day mean (size proxy)           -0.039 +0.009 -0.019 -0.002 +0.016 -0.010 | -0.005 | -0.012 | -0.009 | -0.009 | -0.007 | -0.005 | -0.015 | +0.001
    close location in the day's range, 10-day mean   -0.013 +0.015 +0.002 -0.015 +0.025 -0.005 | +0.002 | -0.006 | +0.010 | -0.009 | +0.007 | -0.010 | -0.002 | +0.005
    distance to the 250-day high                     -0.024 +0.024 -0.021 -0.006 +0.054 +0.004 | -0.001 | +0.013 | +0.004 | +0.007 | -0.002 | +0.018 | +0.001 | +0.009
    limit-up closes, 60 days                         +0.008 -0.015 +0.009 -0.012 -0.008 -0.007 | -0.003 | -0.001 | -0.004 | -0.007 | +0.006 | -0.013 | -0.012 | +0.004
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 3: 9 accepted of 30; model Rank IC by year after retraining: +0.1598 +0.1207 +0.1281 +0.1060 +0.0935 +0.0697
  H1: Institutions trade liquid CSI 1000 names slowly on fundamental information, so the market-relative part of medium-term returns keeps drifting in those names. In illiquid, retail-dominated names the same past return is mo
     unstable     (rank(log(ts_mean(dollar_volume, 60))) * rank(delay(ts_sum((returns - mkt_ret), 100), 20)))
                  Rank IC -0.001 +0.001 +0.003 +0.005 +0.010 -0.002 | residual IC +0.005 +0.005 -0.003 +0.009 +0.013 +0.003
     unstable     where((ts_sum(mkt_ret, 20) < 0), (delay(ts_sum((returns - mkt_ret), 100), 20) / ts_std(returns, 120)), 0)
                  Rank IC +0.031 +0.032 +0.016 +0.010 +0.062 -0.003 | residual IC +0.016 +0.032 -0.002 -0.001 +0.067 +0.001
     redundant    (delay(ts_mean((returns > mkt_ret), 100), 20) * rank(log(ts_mean(dollar_volume, 60))))
                  Rank IC -0.093 -0.035 -0.045 -0.029 -0.030 -0.035 | residual IC -0.039 +0.012 -0.016 +0.006 +0.006 +0.003  [|corr| 0.92 with the cluster of S3_01_04]
  H2: CSI 1000 ETFs, index-enhanced funds and futures hedgers trade the cap-weighted benchmark, not the equal-weighted pool. Stocks that track the benchmark more closely than the pool get steady passive demand and quick arbitr
     unstable     (ts_corr(returns, index_ret, 60) - ts_corr(returns, mkt_ret, 60))
                  Rank IC -0.028 +0.011 -0.008 +0.013 +0.012 -0.013 | residual IC -0.011 +0.019 -0.011 +0.017 +0.032 +0.012
     unstable     ((ts_cov(returns, index_ret, 60) / (ts_std(index_ret, 60) * ts_std(index_ret, 60))) - (ts_cov(returns, mkt_ret, 60) / (ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60))))
                  Rank IC -0.013 -0.003 +0.006 +0.028 +0.028 -0.003 | residual IC +0.001 +0.005 +0.004 +0.032 +0.039 +0.009
     unstable     (-(ts_sum((returns - index_ret), 5)) * rank(ts_corr(returns, index_ret, 60)))
                  Rank IC -0.007 +0.004 +0.002 +0.005 +0.002 -0.004 | residual IC -0.011 -0.000 -0.000 +0.002 -0.001 -0.003
  H3: Turnover that rises over months marks a stock that retail attention has discovered. The crowding pushes the price above value, and the price corrects when attention moves on, mostly after rallies. Erratic turnover marks 
     accepted     -(log((ts_mean(dollar_volume, 20) / ts_mean(dollar_volume, 250))))
                  Rank IC +0.070 +0.030 +0.040 +0.041 +0.011 +0.052 | residual IC +0.005 -0.006 +0.004 +0.013 -0.033 +0.016  (tuned to -(log((ts_median(dollar_volume, 15) / decay_linear(dollar_volume, 250)))))
     accepted     -((ts_std(dollar_volume, 20) / ts_mean(dollar_volume, 20)))
                  Rank IC +0.054 +0.056 +0.043 +0.062 +0.045 +0.021 | residual IC -0.001 +0.015 -0.004 +0.027 +0.017 -0.002  (tuned to -((ts_std(dollar_volume, 40) / ts_mean(dollar_volume, 30))))
     accepted     (-(rank((ts_mean(dollar_volume, 60) / ts_mean(dollar_volume, 250)))) * sign(ts_sum(mkt_ret, 15)))
                  Rank IC +0.079 +0.032 +0.033 +0.013 +0.025 +0.035 | residual IC +0.034 +0.010 +0.013 -0.010 +0.002 +0.010  (tuned to (-(rank((ts_mean(dollar_volume, 30) / ts_mean(dollar_volume, 250)))) * sign(ts_sum(mkt_ret, 20))))
  H4: A sudden rise in a stock's volatility relative to its own history is a fresh attention shock that draws lottery-seeking retail buyers, especially when the stock used to be calm. The resulting overpricing reverses over th
     accepted     -((ts_std(returns, 10) / ts_std(returns, 120)))
                  Rank IC +0.043 +0.017 +0.019 +0.034 +0.030 +0.033 | residual IC -0.006 -0.004 -0.004 +0.009 -0.006 +0.011  (tuned to -((ts_std(returns, 15) / ts_std(returns, 30))))
     accepted     where((ts_sum(mkt_ret, 15) > 0), -(rank((ts_std(returns, 20) / ts_std(returns, 250)))), 0)
                  Rank IC +0.118 +0.073 +0.044 +0.047 +0.018 +0.053 | residual IC +0.016 +0.017 -0.009 +0.001 -0.034 +0.015  (tuned to where((ts_sum(mkt_ret, 30) > 0), -(rank((ts_std(returns, 60) / ts_std(returns, 250)))), 0))
     unstable     -((ts_std(ts_std(returns, 5), 60) / ts_mean(ts_std(returns, 5), 60)))
                  Rank IC +0.016 +0.024 +0.004 +0.024 +0.014 +0.007 | residual IC +0.012 +0.013 -0.004 +0.017 +0.014 +0.001
  H5: Under T+1 settlement, intraday churning by day traders (holding stock already) produces wide ranges without net moves. That reflects disagreement and retail speculation, which leads to overpricing after rallies. A day wh
     accepted     -((ts_mean(((high - low) / close), 20) / ts_std(returns, 20)))
                  Rank IC -0.024 -0.026 -0.020 -0.009 -0.010 -0.012 | residual IC -0.005 -0.013 -0.005 +0.007 -0.003 +0.007  (tuned to -((ts_mean(((high - low) / close), 20) / ts_std(returns, 15))))
     unstable     (-((ts_mean(((high - low) / close), 5) / ts_mean(((high - low) / close), 60))) * sign(ts_sum(mkt_ret, 10)))
                  Rank IC +0.021 +0.011 -0.012 +0.025 +0.003 +0.010 | residual IC +0.007 +0.007 -0.013 +0.025 -0.004 -0.002
     unstable     ts_mean((abs((close - open)) / ((high - low) + (0.001 * close))), 20)
                  Rank IC +0.003 -0.016 +0.016 +0.006 -0.008 -0.015 | residual IC +0.007 -0.015 +0.013 +0.011 -0.001 -0.008
  H6: Margin calls, stop-losses and fund redemptions force heavy selling on down days whatever the news. Liquidity providers demand a discount to absorb it, and the price recovers once the forced flow ends. Heavy-volume closes
     unstable     ts_sum(where((returns < 0), (dollar_volume / ts_median(dollar_volume, 60)), 0), 3)
                  Rank IC -0.004 -0.003 -0.002 -0.023 +0.006 -0.017 | residual IC +0.018 +0.011 +0.011 -0.017 +0.016 -0.011
     accepted     where((ts_sum(mkt_ret, 5) < 0), (ts_sum(where((returns < 0), (dollar_volume / ts_median(dollar_volume, 60)), 0), 5) * rank(-(pct_change(close, 5)))), 0)
                  Rank IC +0.054 +0.012 +0.039 +0.030 +0.023 +0.032 | residual IC +0.034 -0.013 +0.013 +0.011 +0.005 +0.016  (tuned to where((ts_sum(mkt_ret, 5) < 0), (ts_sum(where((returns < 0), (volume / ema(dollar_volume, 60)), 0), 15) * rank(-(pct_change(close, 3)))), 0))
     unstable     ts_mean((((high - close) / ((high - low) + (0.001 * close))) * (volume / ts_mean(volume, 20))), 5)
                  Rank IC +0.001 -0.002 +0.015 -0.033 -0.019 +0.004 | residual IC +0.013 +0.007 +0.021 -0.032 -0.011 +0.006
  H7: Price impact per unit traded measures how thin the order book is, which size alone does not capture. A sudden rise in impact means liquidity providers withdrew, and prices then carry a temporary discount that market make
     accepted     log((ts_mean((abs(returns) / dollar_volume), 5) / ts_mean((abs(returns) / dollar_volume), 120)))
                  Rank IC +0.050 +0.024 +0.034 +0.042 +0.029 +0.036 | residual IC +0.011 -0.010 -0.003 +0.019 -0.002 +0.011  (tuned to log((ema((abs(returns) / dollar_volume), 3) / ema((abs(returns) / dollar_volume), 90))))
     family_full  (rank(log(ts_mean((abs(returns) / dollar_volume), 60))) - rank(-(log(ts_mean(dollar_volume, 60)))))
                  Rank IC -0.032 -0.052 -0.030 -0.045 -0.053 -0.039 | residual IC +0.018 -0.018 +0.013 -0.008 -0.025 -0.011  [family of S3_01_01 has 4 factors]  (tuned to (rank(log(ema((abs(returns) / dollar_volume), 60))) - rank(-(log(ts_mean(dollar_volume, 40))))))
     unstable     log(((ts_mean(where((returns < 0), (abs(returns) / dollar_volume), 0), 60) + 1e-12) / (ts_mean(where((returns > 0), (returns / dollar_volume), 0), 60) + 1e-12)))
                  Rank IC +0.004 -0.015 +0.009 +0.010 -0.011 +0.029 | residual IC -0.004 -0.020 +0.003 +0.003 -0.034 +0.012
  H8: Winners split into two kinds. Those that reach new highs through steady, orderly gains are bought by institutions on information and keep drifting, because anchoring slows the reaction. Those that got there through limit
     accepted     ((rank((vwap / ts_max(high, 250))) * rank(pct_change(close, 20))) * (ts_sum(limit_up, 60) < 1))
                  Rank IC +0.006 +0.025 +0.016 +0.018 +0.016 +0.016 | residual IC -0.004 +0.016 +0.011 +0.009 +0.004 +0.008  (tuned to ((rank((vwap / ts_max(high, 120))) * rank(pct_change(vwap, 20))) * (ts_sum(limit_up, 30) < 1)))
     redundant    (rank((close / ts_max(high, 250))) - rank((ts_sum(limit_up, 60) + (10 * ts_max(returns, 20)))))
                  Rank IC +0.032 +0.062 +0.025 +0.037 +0.061 +0.034 | residual IC -0.018 +0.023 -0.022 +0.002 +0.040 +0.009  [|corr| 0.81 with the cluster of S3_02_14, S3_02_16]
     unstable     (rank((close / ts_max(high, 250))) * ts_rsquare(log(close), 20))
                  Rank IC -0.034 +0.015 -0.009 -0.007 +0.022 -0.008 | residual IC -0.018 +0.019 -0.014 -0.005 +0.044 +0.004
  H9: Anchoring on a 52-week high fades as the high recedes in memory. A high set recently is a strong reference point where trapped buyers sell and news is absorbed slowly. A high set long ago no longer binds. A fresh 52-week
     unstable     ts_argmax(high, 250)
                  Rank IC -0.030 +0.011 -0.015 -0.012 +0.013 -0.000 | residual IC -0.016 +0.021 -0.015 -0.006 +0.037 +0.021
     unstable     (ts_argmax(high, 250) - ts_argmin(low, 250))
                  Rank IC -0.027 +0.015 -0.015 +0.001 +0.022 -0.003 | residual IC -0.016 +0.027 -0.009 +0.002 +0.043 +0.019
     unstable     (rank((close / ts_max(high, 250))) * rank(ts_argmax(high, 250)))
                  Rank IC -0.007 +0.013 +0.010 -0.009 -0.005 -0.013 | residual IC -0.001 +0.019 +0.006 -0.005 +0.004 -0.005
  H10: On market stress days, stocks held by long-horizon institutions or supported by insiders and buybacks fall less, while retail-held stocks are dumped. Resilience on the worst days shows ownership quality and hidden suppor
     unstable     ts_mean(where((mkt_ret < -0.015), (returns - mkt_ret), 0), 120)
                  Rank IC -0.006 +0.034 -0.001 +0.003 +0.026 -0.014 | residual IC -0.016 +0.026 -0.009 -0.010 +0.025 -0.020
     unstable     ts_sum(where((mkt_breadth < 0.25), (returns - mkt_ret), 0), 120)
                  Rank IC -0.005 +0.028 +0.001 +0.001 +0.030 -0.006 | residual IC -0.013 +0.025 -0.006 -0.009 +0.032 -0.010
     unstable     (ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 60) - ts_sum(where((mkt_ret > 0), (returns - mkt_ret), 0), 60))
                  Rank IC +0.015 +0.014 -0.005 -0.003 +0.020 -0.002 | residual IC -0.002 +0.003 -0.012 -0.018 +0.009 -0.017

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
  R2.H1: 1/3  Investors underreact to information that arrives in many small pieces (frog-in-the-pan) because a steady trickle draws less attention than a
  R2.H2: 1/3  Investors anchor on the 52-week high and sell into it, so good news for stocks near the high is absorbed slowly. In falling markets, names t
  R2.H3: 0/3  A-share returns repeat at annual frequency because of recurring calendar events: annual and interim report deadlines, dividend seasons, ST/d
  R2.H4: 3/3  Volume spikes in already volatile names come from attention-driven retail buying that temporarily pushes prices above value; the spike on an
  R2.H5: 0/3  Small, neglected CSI 1000 stocks react to market-wide news with a delay because few analysts and institutions follow them and their order bo
  R2.H6: 3/3  Institutions work orders through the session and finish late, so calm stocks that repeatedly close above the day's VWAP show persistent info
  R2.H7: 1/3  Short-term reversal is the compensation for liquidity providers absorbing order-flow imbalances. When the whole market moves sharply (extrem
  R2.H8: 1/3  Retail investors prefer low-priced shares because they feel cheaper and give more upside per lot (lottery preference, 100-share minimum lots
  R2.H9: 3/3  When a stock touches the limit but fails to close there (a broken board), the limit-chasing retail queue is filled by insiders and speculato
  R2.H10: 1/3  Momentum in A-shares is masked by crashes of volatile, retail-favoured winners; once market and volatility exposure are removed, the firm-sp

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

== Your task (round 4) ==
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