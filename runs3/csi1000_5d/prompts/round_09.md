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
  S3_04_37 = (-(rank(decay_linear(abs((returns - mkt_ret)), 3))) * (ts_std(mkt_ret, 10) < ts_std(mkt_ret, 30)))
      round 4, Rank IC (Y1..Y6) +0.112 +0.070 +0.074 +0.066 +0.044 +0.059, residual IC +0.030 +0.019 +0.027 +0.015 -0.004 +0.026
      mechanism: When the market is calm and moves together, speculative retail capital concentrates in the few names with idiosyncratic action and pushes them above value. In turbulent markets idiosyncratic volatilit
  S3_04_38 = ts_sum(where((volume > (1.5 * ts_median(volume, 60))), (returns - mkt_ret), 0), 60)
      round 4, Rank IC (Y1..Y6) -0.065 -0.040 -0.047 -0.054 -0.040 -0.053, residual IC -0.013 +0.002 -0.011 -0.015 +0.005 -0.021
      mechanism: Returns made on high-volume days carry news (earnings, announcements, block trades) that is absorbed slowly, so they continue. Returns made on quiet days come from noise and liquidity imbalances and r
  S3_04_39 = ts_mean(where((open < (delay(vwap, 1) * 0.99)), ((close / open) - 1), 0), 60)
      round 4, Rank IC (Y1..Y6) -0.051 -0.025 -0.042 -0.029 -0.034 -0.033, residual IC -0.026 -0.006 -0.025 -0.010 -0.012 -0.017
      mechanism: Retail investors react to overnight news at the open, and institutions trade against or with that reaction during the session. When the session recovers from a gap down, informed buyers are supporting
  S3_04_40 = -((ts_max((returns - mkt_ret), 5) - ema(ts_max((returns - mkt_ret), 3), 30)))
      round 4, Rank IC (Y1..Y6) +0.057 +0.022 +0.024 +0.041 +0.025 +0.014, residual IC +0.033 +0.001 -0.001 +0.021 -0.003 -0.001
      mechanism: Attention from an extreme up move fades in a few days. While the event is fresh, retail buyers are still bidding and the price is furthest above value. Once the event is weeks old, much of the oversho
  S3_04_41 = (ts_sum(where((volume > (2 * ts_mean(dollar_volume, 5))), (returns - mkt_ret), 0), 5) - ts_sum(where((dollar_volume < ts_mean(dollar_volume, 20)), (returns - mkt_ret), 0), 5))
      round 4, Rank IC (Y1..Y6) -0.070 -0.034 -0.036 -0.043 -0.030 -0.029, residual IC -0.028 -0.001 -0.002 -0.017 +0.001 -0.008
      mechanism: Short-term price moves made on thin volume come from temporary order imbalances that liquidity providers absorb at a discount, so they reverse. Moves made on heavy volume carry information and do not.
  S3_04_42 = -(ts_median(where((returns > 0.07), returns, 0), 3))
      round 4, Rank IC (Y1..Y6) +0.013 +0.021 +0.029 +0.031 +0.025 +0.014, residual IC -0.002 +0.013 +0.018 +0.018 +0.010 +0.005
      mechanism: Attention from an extreme up move fades in a few days. While the event is fresh, retail buyers are still bidding and the price is furthest above value. Once the event is weeks old, much of the oversho
  S3_04_43 = (-(rank(ts_sum((returns - mkt_ret), 10))) * rank((ts_median(dollar_volume, 60) / ts_mean(dollar_volume, 3))))
      round 4, Rank IC (Y1..Y6) -0.043 -0.020 -0.036 -0.033 -0.034 -0.020, residual IC -0.012 +0.004 -0.012 -0.011 -0.014 -0.004
      mechanism: Short-term price moves made on thin volume come from temporary order imbalances that liquidity providers absorb at a discount, so they reverse. Moves made on heavy volume carry information and do not.
  S3_04_44 = -(rank((ts_max(returns, 5) / (ts_max(returns, 250) + 0.01))))
      round 4, Rank IC (Y1..Y6) +0.055 +0.025 +0.014 +0.042 +0.031 +0.036, residual IC +0.013 -0.001 -0.013 +0.014 -0.009 +0.011
      mechanism: Attention from an extreme up move fades in a few days. While the event is fresh, retail buyers are still bidding and the price is furthest above value. Once the event is weeks old, much of the oversho
  S3_05_45 = -((ts_std(((high - low) / close), 40) / ts_mean(((high - low) / close), 40)))
      round 5, Rank IC (Y1..Y6) +0.017 +0.040 +0.006 +0.046 +0.035 +0.003, residual IC +0.009 +0.029 -0.001 +0.029 +0.026 -0.003
      mechanism: Lottery-seeking retail traders are drawn not only to high volatility but to stocks whose risk changes unpredictably, because unstable risk looks like a chance of sudden large gains. Institutions avoid
  S3_05_46 = ((1 - rank(ts_std(returns, 120))) * (rank(ts_corr(returns, mkt_ret, 20)) - rank(ts_std((returns - mkt_ret), 3))))
      round 5, Rank IC (Y1..Y6) +0.102 +0.053 +0.065 +0.074 +0.044 +0.059, residual IC +0.024 +0.002 +0.011 +0.026 -0.014 +0.019
      mechanism: Calm stocks are mostly held by institutions and priced as quality or defensive assets. A calm stock that starts moving on its own, or stops moving with the market, is attracting early speculative or e
  S3_05_47 = where((rank(ts_std(returns, 120)) < 0.4), -(rank((ts_std((returns - mkt_ret), 3) / ts_std((returns - mkt_ret), 120)))), 0)
      round 5, Rank IC (Y1..Y6) +0.063 +0.031 +0.036 +0.042 +0.022 +0.031, residual IC +0.025 +0.009 +0.011 +0.020 -0.011 +0.011
      mechanism: Calm stocks are mostly held by institutions and priced as quality or defensive assets. A calm stock that starts moving on its own, or stops moving with the market, is attracting early speculative or e
  S3_05_48 = (rank(ts_corr(abs(returns), volume, 60)) - rank(ts_std(returns, 250)))
      round 5, Rank IC (Y1..Y6) +0.036 +0.046 +0.036 +0.020 +0.033 +0.025, residual IC +0.003 +0.021 +0.008 -0.011 +0.020 +0.001
      mechanism: When trading volume rises on days with large price moves, trading is driven by information and the price adjusts efficiently. When heavy volume comes without price moves, it is speculative churning by
  S3_05_49 = (rank(-(ts_min((returns - mkt_ret), 5))) * sign(-(ts_sum(mkt_ret, 10))))
      round 5, Rank IC (Y1..Y6) +0.049 +0.025 +0.023 +0.014 +0.031 +0.041, residual IC +0.015 +0.003 +0.012 -0.001 +0.015 +0.024
      mechanism: After market selloffs, margin calls and stop-loss orders hit the stocks that already fell most, and selling continues until the levered holders are flushed out. The crash overshoots and the price reco
  S3_05_50 = ts_sum(where((mkt_breadth > 0.7), (returns - mkt_ret), 0), 60)
      round 5, Rank IC (Y1..Y6) -0.033 -0.014 -0.001 -0.003 -0.027 -0.022, residual IC -0.002 +0.003 +0.009 +0.022 -0.006 -0.006
      mechanism: On broad rally days (very high breadth) index-product creations, sector rotation and retail chasing lift almost everything, and the few stocks that do not take part are being sold by informed holders.
  S3_05_51 = -(((ts_max(volume, 90) / ts_sum(dollar_volume, 30)) * sign(ts_sum((returns - mkt_ret), 20))))
      round 5, Rank IC (Y1..Y6) +0.069 +0.025 +0.038 +0.064 +0.020 +0.031, residual IC +0.020 -0.007 +0.006 +0.036 -0.024 +0.002
      mechanism: Volume concentrated on one or two days marks a single attention or news event that draws retail buyers at once. The price impact of such bursts reverses when attention fades. Volume that builds steadi
  S3_05_52 = -((ts_sum((returns - mkt_ret), 3) * (ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 5), 180) < 0)))
      round 5, Rank IC (Y1..Y6) +0.041 +0.024 +0.018 +0.024 +0.015 +0.017, residual IC +0.025 +0.009 -0.003 +0.009 -0.004 +0.004
      mechanism: How strongly a stock's short-term moves reverse depends on who trades it. In names dominated by liquidity providers and noise traders, prices bounce around a stable value and past moves reverse; in na
  S3_06_53 = (-(rank(ts_sum((returns - mkt_ret), 20))) * (ts_mean(abs(mkt_ret), 10) > ts_mean(abs(mkt_ret), 120)))
      round 6, Rank IC (Y1..Y6) +0.184 +0.039 +0.090 +0.122 +0.053 +0.057, residual IC +0.020 +0.003 +0.033 +0.075 -0.016 +0.012
      mechanism: When market volatility rises, liquidity providers and arbitrageurs cut risk while forced and correlated flows grow, so order-flow imbalances push prices further from value. The premium for supplying l
  S3_06_54 = where((ts_std(mkt_ret, 15) > ts_std(mkt_ret, 120)), -(rank(ts_sum((returns - mkt_ret), 3))), 0)
      round 6, Rank IC (Y1..Y6) +0.060 +0.053 +0.050 +0.059 +0.022 +0.009, residual IC +0.040 +0.029 +0.025 +0.035 -0.005 -0.007
      mechanism: When market volatility rises, liquidity providers and arbitrageurs cut risk while forced and correlated flows grow, so order-flow imbalances push prices further from value. The premium for supplying l
  S3_06_55 = where(((ts_sum(mkt_ret, 3) > 0) * (ema(mkt_breadth, 20) < 0.5)), -(rank(ts_std(returns, 60))), 0)
      round 6, Rank IC (Y1..Y6) +0.015 +0.076 +0.054 +0.084 +0.076 +0.034, residual IC -0.024 +0.046 +0.021 +0.053 +0.046 -0.002
      mechanism: Some rallies are narrow: the equal-weighted market rises while fewer than half the stocks do, because speculative money piles into a few hot names. The names that lead such narrow rallies carry the mo
  S3_06_56 = ts_sum((((low / delay(close, 1)) < 0.92) * ((close / low) > 1.03)), 20)
      round 6, Rank IC (Y1..Y6) -0.017 -0.009 -0.015 -0.022 -0.024 -0.031, residual IC +0.001 -0.000 +0.001 -0.005 -0.007 -0.018
      mechanism: When a stock plunges toward its lower limit during the session but buyers drive it well off the low, the forced and panic selling (margin calls, stop-losses) has been absorbed by informed buyers at a 
  S3_06_57 = -((rank(pct_change(close, 20)) * rank(ts_max((returns - mkt_ret), 20))))
      round 6, Rank IC (Y1..Y6) +0.021 +0.007 +0.030 +0.019 +0.018 +0.018, residual IC -0.002 -0.011 +0.016 +0.004 +0.008 +0.008
      mechanism: Winners split by how they won. Gains made with low idiosyncratic noise come from information that institutions trade slowly, so they continue. Gains made with high idiosyncratic volatility or a single
  S3_06_58 = ts_sum(where(((low / delay(close, 1)) < 0.93), ((close - low) / ((high - low) + (0.001 * vwap))), 0), 15)
      round 6, Rank IC (Y1..Y6) -0.014 -0.023 -0.019 -0.027 -0.037 -0.032, residual IC +0.011 -0.009 -0.002 -0.004 -0.014 -0.012
      mechanism: When a stock plunges toward its lower limit during the session but buyers drive it well off the low, the forced and panic selling (margin calls, stop-losses) has been absorbed by informed buyers at a 
  S3_07_59 = (-(rank(log(decay_linear(volume, 60)))) * sign(ts_sum((mkt_ret - index_ret), 30)))
      round 7, Rank IC (Y1..Y6) +0.068 +0.013 +0.022 +0.051 +0.008 +0.020, residual IC +0.029 -0.002 +0.016 +0.029 +0.011 +0.011
      mechanism: Fund flows chase investment styles: when smaller names inside the pool have been beating the cap-weighted benchmark, quant and retail money keeps rotating into small, small-tilted stocks, and when the
  S3_07_60 = where((ts_sum(mkt_ret, 40) > 0), -(rank(ts_cov(returns, mkt_ret, 90))), 0)
      round 7, Rank IC (Y1..Y6) +0.056 +0.057 +0.065 +0.043 +0.002 +0.003, residual IC +0.025 +0.038 +0.048 +0.004 -0.003 -0.016
      mechanism: Leverage-constrained retail investors buy high-beta stocks to get market exposure after rallies, which makes them overpriced (betting against beta). After selloffs, margin calls force selling of exact
  S3_07_61 = (-(rank((ts_cov(returns, mkt_ret, 60) / (ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60))))) * sign(ts_sum(mkt_ret, 20)))
      round 7, Rank IC (Y1..Y6) +0.056 +0.000 +0.042 +0.025 +0.020 +0.007, residual IC +0.026 -0.025 +0.019 +0.009 +0.009 -0.007
      mechanism: Leverage-constrained retail investors buy high-beta stocks to get market exposure after rallies, which makes them overpriced (betting against beta). After selloffs, margin calls force selling of exact
  S3_07_62 = (rank(pct_change(close, 60)) * sign(ts_corr(ts_sum(mkt_ret, 5), delay(ts_sum(mkt_ret, 5), 5), 120)))
      round 7, Rank IC (Y1..Y6) +0.012 +0.009 +0.014 +0.007 +0.011 +0.048, residual IC +0.007 -0.020 +0.011 +0.016 -0.029 +0.022
      mechanism: When trend-following and extrapolating retail flows dominate, market returns are positively autocorrelated and stock-level winners keep winning. When liquidity providers and mean-reversion traders dom
  S3_07_63 = -(ts_corr(log(volume), abs(mkt_ret), 30))
      round 7, Rank IC (Y1..Y6) -0.021 -0.021 -0.009 -0.025 -0.011 -0.012, residual IC +0.008 +0.002 +0.016 -0.002 +0.007 -0.006
      mechanism: Some stocks are traded as vehicles for market-wide sentiment: their turnover jumps whenever the market makes a big move, not when firm news arrives. Their trading is dominated by retail flows reacting
  S3_08_64 = (rank(ts_mean((abs(returns) / dollar_volume), 20)) * (ts_mean(abs(mkt_ret), 5) > ts_mean(abs(mkt_ret), 60)))
      round 8, Rank IC (Y1..Y6) +0.075 +0.008 +0.018 +0.032 +0.053 +0.026, residual IC +0.021 +0.005 +0.015 +0.014 +0.022 +0.007
      mechanism: When market volatility spikes, funds and margin accounts dump illiquid names hardest and few liquidity providers are willing to absorb the flow, so illiquid stocks are pushed below value. The discount
  S3_08_65 = (-(rank(log(ema(dollar_volume, 20)))) * (ts_std(mkt_ret, 10) > ts_std(mkt_ret, 90)))
      round 8, Rank IC (Y1..Y6) +0.041 +0.006 +0.029 +0.076 +0.062 +0.070, residual IC +0.003 -0.000 +0.004 +0.029 +0.013 +0.028
      mechanism: When market volatility spikes, funds and margin accounts dump illiquid names hardest and few liquidity providers are willing to absorb the flow, so illiquid stocks are pushed below value. The discount
  S3_08_66 = where((rank(ts_mean(volume, 120)) < 0.4), -(rank(ts_std((returns - mkt_ret), 15))), 0)
      round 8, Rank IC (Y1..Y6) +0.110 +0.066 +0.064 +0.066 +0.045 +0.058, residual IC +0.022 +0.013 +0.008 +0.009 -0.013 +0.017
      mechanism: Volatility means different things in different stocks. In small illiquid names it reflects retail lottery trading that cannot be arbitraged, so volatile illiquid stocks are overpriced; in liquid names
  S3_08_67 = -((ts_std(((open / delay(close, 1)) - 1), 20) / (ts_std(((vwap / open) - 1), 40) + 0.001)))
      round 8, Rank IC (Y1..Y6) +0.030 +0.034 +0.028 +0.030 +0.022 +0.021, residual IC -0.001 +0.012 +0.003 +0.008 +0.017 +0.005
      mechanism: Overnight price jumps come from retail orders placed after hours and from the opening auction, where few liquidity providers trade. Stocks whose volatility comes mostly from the open are retail-driven
  S3_08_68 = (sign(ts_sum((returns - mkt_ret), 60)) * (ts_median(((returns - mkt_ret) > 0), 120) - 0.5))
      round 8, Rank IC (Y1..Y6) +0.050 +0.023 +0.033 +0.036 +0.028 +0.038, residual IC +0.013 -0.003 +0.013 +0.011 -0.006 +0.018
      mechanism: Outperformance that comes from beating the market on many ordinary days is a trickle of information that attracts little attention and is absorbed slowly. Outperformance concentrated on a few days is 
  S3_08_69 = -(ts_skew(((close / open) - 1), 120))
      round 8, Rank IC (Y1..Y6) +0.033 +0.028 +0.033 +0.029 +0.005 +0.029, residual IC +0.002 -0.000 +0.005 +0.009 -0.001 +0.016
      mechanism: Lottery-seeking retail buyers pay for short-term positive idiosyncratic skew: a stock with one or two big idiosyncratic up days in the past month looks like a ticket to another jump. That short-horizo
  S3_08_70 = ((rank(ts_sum((returns - mkt_ret), 10)) - 0.5) * sign(((ts_std(ts_sum((returns - mkt_ret), 5), 90) / (ts_std((returns - mkt_ret), 180) + 0.0001)) - 2.236)))
      round 8, Rank IC (Y1..Y6) +0.050 +0.018 +0.021 +0.034 +0.012 +0.019, residual IC +0.012 -0.005 -0.002 +0.014 -0.006 +0.001
      mechanism: Whether a stock's moves continue or reverse depends on whether its price is set by slow information traders or by noise traders and liquidity providers. A weekly variance larger than five daily varian
  S3_08_71 = -(ts_skew((returns - mkt_ret), 40))
      round 8, Rank IC (Y1..Y6) +0.024 +0.032 +0.032 +0.022 +0.010 +0.014, residual IC +0.000 +0.006 +0.004 +0.004 -0.002 +0.002
      mechanism: Lottery-seeking retail buyers pay for short-term positive idiosyncratic skew: a stock with one or two big idiosyncratic up days in the past month looks like a ticket to another jump. That short-horizo
  S3_08_72 = -(((ts_max((returns - mkt_ret), 10) + ts_min((returns - mkt_ret), 30)) / (ts_std((returns - mkt_ret), 15) + 0.001)))
      round 8, Rank IC (Y1..Y6) +0.070 +0.027 +0.048 +0.064 +0.020 +0.018, residual IC +0.024 -0.011 +0.004 +0.036 -0.019 -0.006
      mechanism: Lottery-seeking retail buyers pay for short-term positive idiosyncratic skew: a stock with one or two big idiosyncratic up days in the past month looks like a ticket to another jump. That short-horizo

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.164, Y2 +0.115, Y3 +0.134, Y4 +0.110, Y5 +0.088, Y6 +0.066
    low liquidity                +0.102    high liquidity               +0.094
    low volatility               +0.089    high volatility              +0.098
    low recent return            +0.098    high recent return           +0.102
    after a rising market        +0.125    after a falling market       +0.101

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.011 -0.010 +0.000 -0.008 +0.005 -0.005 | -0.007 | -0.007 | +0.002 | -0.011 | -0.010 | -0.007 | -0.011 | +0.001
    5-day return                                     -0.033 +0.006 +0.011 -0.019 +0.008 -0.000 | -0.009 | -0.006 | -0.001 | -0.011 | -0.012 | -0.008 | -0.011 | +0.002
    20-day return                                    -0.012 +0.016 -0.001 -0.045 +0.030 +0.000 | -0.004 | -0.004 | +0.005 | -0.010 | -0.001 | -0.011 | -0.004 | -0.000
    return from 120 to 20 days ago                   -0.009 +0.019 -0.011 +0.000 +0.043 -0.008 | -0.002 | +0.018 | +0.005 | +0.012 | -0.001 | +0.015 | -0.006 | +0.017
    overnight gap, 20-day mean                       -0.018 +0.005 -0.003 -0.016 +0.013 +0.011 | -0.009 | +0.002 | -0.007 | +0.003 | -0.005 | +0.005 | +0.001 | -0.004
    intraday return, 20-day mean                     -0.000 +0.016 +0.004 -0.031 +0.025 -0.004 | +0.002 | -0.002 | +0.010 | -0.009 | +0.005 | -0.006 | -0.002 | +0.005
    daily range, 20-day mean                         +0.003 -0.011 +0.009 +0.007 +0.003 -0.025 | +0.001 | -0.004 | -0.007 | -0.008 | +0.003 | -0.010 | -0.011 | +0.006
    volatility, 20 days                              +0.006 -0.018 +0.006 +0.010 +0.001 -0.019 | +0.001 | -0.001 | -0.006 | -0.013 | +0.002 | -0.010 | -0.006 | +0.002
    volatility relative to the pool, 20 days         -0.014 -0.011 -0.002 -0.005 +0.008 -0.021 | -0.008 | -0.007 | -0.011 | -0.019 | -0.003 | -0.016 | -0.010 | -0.005
    correlation with the pool, 60 days               +0.009 -0.005 +0.005 +0.018 -0.007 +0.031 | +0.005 | +0.009 | +0.005 | +0.015 | +0.010 | +0.009 | +0.013 | +0.003
    volume / 60-day average volume                   +0.000 +0.010 +0.014 -0.041 +0.018 -0.003 | -0.009 | +0.001 | -0.001 | -0.008 | -0.001 | -0.009 | -0.004 | +0.004
    traded value, 20-day mean (size proxy)           -0.034 +0.001 -0.015 +0.004 +0.010 -0.013 | -0.004 | -0.012 | -0.008 | -0.010 | -0.007 | -0.006 | -0.014 | -0.001
    close location in the day's range, 10-day mean   -0.009 +0.020 +0.006 -0.020 +0.027 -0.005 | +0.004 | -0.004 | +0.014 | -0.010 | +0.008 | -0.010 | -0.001 | +0.007
    distance to the 250-day high                     -0.021 +0.030 -0.013 -0.014 +0.055 +0.002 | +0.000 | +0.015 | +0.005 | +0.008 | -0.001 | +0.019 | +0.000 | +0.013
    limit-up closes, 60 days                         +0.009 -0.021 +0.007 -0.004 -0.015 -0.009 | -0.003 | -0.002 | -0.004 | -0.007 | +0.005 | -0.015 | -0.013 | +0.002
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 8: 9 accepted of 30; model Rank IC by year after retraining: +0.1643 +0.1146 +0.1339 +0.1099 +0.0878 +0.0663
  H1: When the cap-weighted benchmark beats the equal-weighted pool, institutional money sets prices, and institutions build positions slowly on information, so market-relative winners keep drifting. When the small end of the 
     unstable     ((rank(ts_sum((returns - mkt_ret), 20)) - 0.5) * sign(ts_sum((index_ret - mkt_ret), 60)))
                  Rank IC +0.069 -0.009 -0.003 +0.051 +0.007 +0.038 | residual IC +0.012 -0.004 -0.002 +0.027 +0.021 +0.044
     unstable     ((rank((vwap / ts_max(high, 250))) - 0.5) * sign(ts_sum((index_ret - mkt_ret), 40)))
                  Rank IC +0.021 -0.019 -0.012 -0.055 -0.012 +0.017 | residual IC +0.011 -0.009 -0.002 -0.049 -0.003 +0.023
     unstable     ((rank(delay(pct_change(close, 100), 20)) - 0.5) * sign(ts_mean((index_ret - mkt_ret), 120)))
                  Rank IC +0.010 -0.015 -0.012 -0.014 +0.006 -0.029 | residual IC +0.009 -0.016 -0.006 -0.015 +0.013 -0.019
  H2: When market volatility spikes, funds and margin accounts dump illiquid names hardest and few liquidity providers are willing to absorb the flow, so illiquid stocks are pushed below value. The discount is earned back over
     accepted     (-(rank(log(ts_mean(dollar_volume, 20)))) * (ts_std(mkt_ret, 10) > ts_std(mkt_ret, 120)))
                  Rank IC +0.019 +0.005 +0.020 +0.052 +0.057 +0.087 | residual IC -0.002 +0.000 +0.001 +0.002 +0.015 +0.041  (tuned to (-(rank(log(ema(dollar_volume, 20)))) * (ts_std(mkt_ret, 10) > ts_std(mkt_ret, 90))))
     accepted     (rank(ts_mean((abs(returns) / dollar_volume), 20)) * (ts_mean(abs(mkt_ret), 5) > ts_mean(abs(mkt_ret), 60)))
                  Rank IC +0.075 +0.008 +0.018 +0.032 +0.053 +0.026 | residual IC +0.021 +0.005 +0.015 +0.014 +0.022 +0.007
     unstable     where((ema(mkt_breadth, 5) < 0.4), -(rank(log(ema(dollar_volume, 20)))), 0)
                  Rank IC +0.022 -0.019 +0.014 -0.007 -0.038 +0.059 | residual IC -0.007 -0.027 +0.009 -0.018 -0.068 +0.047
  H3: Earnings and announcement news arrives overnight and shows up as an opening gap on abnormal volume. When the session confirms the gap instead of filling it, the news is genuine, but attention-limited investors and slow i
     too_complex  delay(ts_sum(where(((volume > (2 * ts_median(volume, 60))) * ((((close / open) - 1) * ((open / delay(close, 1)) - 1)) > 0)), ((open / delay(close, 1)) - 1), 0), 60), 5)
                  Rank IC - | residual IC -  [size 36 / depth 10]
     too_complex  delay(ts_sum(((((volume > (2 * ts_median(volume, 60))) * sign(((open / delay(close, 1)) - 1))) * (abs(((open / delay(close, 1)) - 1)) > 0.02)) * (((((close - low) / ((high - low) + (0.001 * close))) - 0.5) * sign(((open / delay(close, 1)) - 1))) > 0)), 60), 5)
                  Rank IC - | residual IC -  [size 56 / depth 10]
     too_complex  delay(ts_sum(where((abs((((open / delay(close, 1)) - 1) - mkt_ret)) > 0.03), (((close / delay(close, 1)) - 1) - mkt_ret), 0), 90), 10)
                  Rank IC - | residual IC -  [size 27 / depth 10]
  H4: Speculative capital piles into a few hot names on days when most stocks fall, so stocks that systematically outperform on narrow, low-breadth days are the crowd's darlings and carry an overpricing that unwinds. Stocks th
     unstable     ts_corr((returns - mkt_ret), mkt_breadth, 60)
                  Rank IC -0.013 -0.017 +0.008 +0.004 -0.025 +0.002 | residual IC +0.004 -0.018 +0.002 +0.026 -0.017 +0.012
     unstable     -(ts_sum(where((mkt_breadth < 0.4), (returns - mkt_ret), 0), 60))
                  Rank IC +0.017 -0.005 +0.014 +0.026 -0.009 +0.032 | residual IC +0.007 -0.020 +0.000 +0.029 -0.027 +0.022
     unstable     -(ts_sum(where(((mkt_ret > 0) * (mkt_breadth < 0.5)), (returns - mkt_ret), 0), 40))
                  Rank IC +0.016 +0.004 +0.016 -0.004 -0.015 +0.011 | residual IC +0.001 -0.009 +0.007 -0.011 -0.031 -0.002
  H5: Overnight price jumps come from retail orders placed after hours and from the opening auction, where few liquidity providers trade. Stocks whose volatility comes mostly from the open are retail-driven and overpriced, whi
     family_full  -(rank(ts_std(((open / delay(close, 1)) - 1), 20)))
                  Rank IC +0.068 +0.058 +0.038 +0.047 +0.044 +0.052 | residual IC -0.001 +0.016 -0.004 -0.003 +0.009 +0.017  [family of S3_01_05 has 4 factors]  (tuned to -(rank(ts_std(((open / delay(close, 1)) - 1), 15))))
     accepted     -((ts_std(((open / delay(close, 1)) - 1), 40) / (ts_std(((close / open) - 1), 40) + 0.001)))
                  Rank IC +0.018 +0.026 +0.027 +0.023 +0.010 +0.009 | residual IC -0.005 +0.008 +0.002 +0.006 +0.014 -0.000  (tuned to -((ts_std(((open / delay(close, 1)) - 1), 20) / (ts_std(((vwap / open) - 1), 40) + 0.001))))
     too_complex  -(rank(ts_mean(abs((((open / delay(close, 1)) - 1) - ts_mean(((open / delay(close, 1)) - 1), 60))), 10)))
                  Rank IC - | residual IC -  [size 22 / depth 10]
  H6: Lottery-seeking retail buyers pay for short-term positive idiosyncratic skew: a stock with one or two big idiosyncratic up days in the past month looks like a ticket to another jump. That short-horizon skew is priced abo
     accepted     -(ts_skew((returns - mkt_ret), 20))
                  Rank IC +0.033 +0.030 +0.038 +0.034 +0.012 +0.005 | residual IC +0.000 +0.001 +0.001 +0.014 -0.004 -0.009  (tuned to -(ts_skew((returns - mkt_ret), 40)))
     accepted     -(((ts_max((returns - mkt_ret), 20) + ts_min((returns - mkt_ret), 20)) / (ts_std((returns - mkt_ret), 20) + 0.001)))
                  Rank IC +0.058 +0.033 +0.044 +0.056 +0.018 +0.016 | residual IC +0.008 -0.007 -0.002 +0.027 -0.017 -0.009  (tuned to -(((ts_max((returns - mkt_ret), 10) + ts_min((returns - mkt_ret), 30)) / (ts_std((returns - mkt_ret), 15) + 0.001))))
     accepted     -(ts_skew(((close / open) - 1), 40))
                  Rank IC +0.050 +0.036 +0.036 +0.026 +0.008 +0.028 | residual IC +0.007 -0.001 +0.000 +0.002 -0.005 +0.011  (tuned to -(ts_skew(((close / open) - 1), 120)))
  H7: Outperformance that comes from beating the market on many ordinary days is a trickle of information that attracts little attention and is absorbed slowly. Outperformance concentrated on a few days is noticed, crowded and
     accepted     (sign(ts_sum((returns - mkt_ret), 60)) * (ts_mean(((returns - mkt_ret) > 0), 60) - 0.5))
                  Rank IC +0.040 +0.018 +0.026 +0.030 +0.018 +0.032 | residual IC +0.011 -0.003 +0.010 +0.007 -0.015 +0.012  (tuned to (sign(ts_sum((returns - mkt_ret), 60)) * (ts_median(((returns - mkt_ret) > 0), 120) - 0.5)))
     unstable     delay((rank(ts_sum((returns - mkt_ret), 100)) * rank(ts_mean(((returns - mkt_ret) > 0), 100))), 10)
                  Rank IC -0.024 +0.005 +0.007 -0.004 +0.009 -0.001 | residual IC -0.013 +0.012 +0.008 +0.000 +0.013 +0.006
     redundant    (ts_sum((returns - mkt_ret), 60) / (ts_sum(abs((returns - mkt_ret)), 60) + 0.001))
                  Rank IC -0.065 -0.018 -0.034 -0.053 -0.019 -0.057 | residual IC -0.016 +0.019 -0.006 -0.019 +0.028 -0.025  [|corr| 0.95 with the cluster of ROC60, BETA60, IMAX60, IMIN60]
  H8: Volatility means different things in different stocks. In small illiquid names it reflects retail lottery trading that cannot be arbitraged, so volatile illiquid stocks are overpriced; in liquid names volatility is borne
     accepted     where((rank(ts_mean(dollar_volume, 60)) < 0.4), -(rank(ts_std((returns - mkt_ret), 20))), 0)
                  Rank IC +0.100 +0.059 +0.060 +0.060 +0.046 +0.062 | residual IC +0.011 +0.008 +0.004 +0.003 -0.011 +0.020  (tuned to where((rank(ts_mean(volume, 120)) < 0.4), -(rank(ts_std((returns - mkt_ret), 15))), 0))
     redundant    ((0.5 - rank(ts_std(returns, 20))) * (1 - rank(ts_mean(dollar_volume, 60))))
                  Rank IC +0.093 +0.060 +0.049 +0.052 +0.050 +0.059 | residual IC +0.008 +0.015 +0.006 -0.008 -0.001 +0.017  [|corr| 0.79 with the cluster of STD20, STD30, STD60, S3_01_06]
     unstable     (-(rank(ts_mean(((high - low) / close), 10))) * rank(ts_mean((abs(returns) / dollar_volume), 60)))
                  Rank IC +0.012 -0.003 +0.009 +0.011 +0.016 +0.014 | residual IC +0.009 -0.004 +0.004 +0.008 +0.010 +0.013
  H9: When an information-driven winner pulls back on shrinking volume, the dip is profit-taking by short-term traders rather than new information, and the institutional buyers who drive the trend step back in. A pullback on h
     unstable     ((rank(delay(ts_sum((returns - mkt_ret), 60), 5)) * rank(-(ts_sum((returns - mkt_ret), 5)))) * rank((ts_mean(volume, 60) / ts_mean(volume, 5))))
                  Rank IC -0.015 +0.009 +0.008 -0.001 -0.003 -0.009 | residual IC -0.012 +0.012 +0.005 +0.002 +0.002 -0.005
     unstable     where((delay(pct_change(close, 60), 5) > 0.1), (-(rank(ts_sum((returns - mkt_ret), 5))) * rank((ts_median(volume, 60) / ts_mean(volume, 5)))), 0)
                  Rank IC -0.016 -0.007 -0.006 -0.012 -0.011 -0.007 | residual IC -0.008 -0.002 -0.003 -0.005 -0.004 -0.001
     unstable     ((rank((ts_max(high, 20) / ts_max(high, 250))) - rank((close / ts_max(high, 20)))) * rank((ts_mean(dollar_volume, 40) / ts_mean(dollar_volume, 5))))
                  Rank IC -0.029 -0.012 -0.021 -0.004 -0.015 +0.001 | residual IC -0.021 -0.005 -0.013 +0.001 -0.010 +0.003
  H10: Whether a stock's moves continue or reverse depends on whether its price is set by slow information traders or by noise traders and liquidity providers. A weekly variance larger than five daily variances shows trending (
     accepted     ((rank(ts_sum((returns - mkt_ret), 20)) - 0.5) * sign(((ts_std(ts_sum((returns - mkt_ret), 5), 120) / (ts_std((returns - mkt_ret), 120) + 0.0001)) - 2.236)))
                  Rank IC +0.008 +0.018 +0.020 +0.042 +0.011 +0.020 | residual IC -0.004 -0.007 -0.003 +0.026 -0.009 +0.003  (tuned to ((rank(ts_sum((returns - mkt_ret), 10)) - 0.5) * sign(((ts_std(ts_sum((returns - mkt_ret), 5), 90) / (ts_std((returns - mkt_ret), 180) + 0.0001)) - 2.236))))
     unstable     (ts_sum((returns - mkt_ret), 5) * ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 120))
                  Rank IC -0.024 -0.003 -0.002 -0.002 -0.006 +0.003 | residual IC -0.017 -0.005 -0.002 -0.003 -0.003 +0.000
     unstable     -((ts_std(ts_sum(returns, 5), 120) / (ts_std(returns, 120) + 0.0001)))
                  Rank IC +0.001 +0.004 -0.011 +0.021 +0.001 +0.003 | residual IC -0.019 -0.000 -0.021 +0.007 -0.002 -0.001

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
  R3.H1: 0/3  Institutions trade liquid CSI 1000 names slowly on fundamental information, so the market-relative part of medium-term returns keeps driftin
  R3.H2: 0/3  CSI 1000 ETFs, index-enhanced funds and futures hedgers trade the cap-weighted benchmark, not the equal-weighted pool. Stocks that track the
  R3.H3: 3/3  Turnover that rises over months marks a stock that retail attention has discovered. The crowding pushes the price above value, and the price
  R3.H4: 2/3  A sudden rise in a stock's volatility relative to its own history is a fresh attention shock that draws lottery-seeking retail buyers, espec
  R3.H5: 1/3  Under T+1 settlement, intraday churning by day traders (holding stock already) produces wide ranges without net moves. That reflects disagre
  R3.H6: 1/3  Margin calls, stop-losses and fund redemptions force heavy selling on down days whatever the news. Liquidity providers demand a discount to 
  R3.H7: 1/3  Price impact per unit traded measures how thin the order book is, which size alone does not capture. A sudden rise in impact means liquidity
  R3.H8: 1/3  Winners split into two kinds. Those that reach new highs through steady, orderly gains are bought by institutions on information and keep dr
  R3.H9: 0/3  Anchoring on a 52-week high fades as the high recedes in memory. A high set recently is a strong reference point where trapped buyers sell a
  R3.H10: 0/3  On market stress days, stocks held by long-horizon institutions or supported by insiders and buybacks fall less, while retail-held stocks ar
  R4.H1: 0/3  Holders who bought below today's price sell too early because of the disposition effect, and holders sitting on losses refuse to sell. Stock
  R4.H2: 1/3  Returns made on high-volume days carry news (earnings, announcements, block trades) that is absorbed slowly, so they continue. Returns made 
  R4.H3: 0/3  Lottery-seeking retail traders pay for upside variance, not for variance in general. Stocks whose realized variance comes mainly from up mov
  R4.H4: 1/3  Retail investors react to overnight news at the open, and institutions trade against or with that reaction during the session. When the sess
  R4.H5: 0/3  The 52-week-high anchor binds where institutions trade on information, because they buy slowly into strength while anchored traders sell int
  R4.H6: 1/3  When the market is calm and moves together, speculative retail capital concentrates in the few names with idiosyncratic action and pushes th
  R4.H7: 2/3  Short-term price moves made on thin volume come from temporary order imbalances that liquidity providers absorb at a discount, so they rever
  R4.H8: 0/3  Retail lottery demand needs both a cheap share price (more upside per 100-share lot) and visible volatility. The overpricing therefore sits 
  R4.H9: 3/3  Attention from an extreme up move fades in a few days. While the event is fresh, retail buyers are still bidding and the price is furthest a
  R4.H10: 0/3  Retail-dominated markets overreact over horizons of six to twelve months. Stocks that ran up strongly earlier in the year carry extrapolated
  R5.H1: 0/3  The CSI 1000 benchmark is cap-weighted while the pool is equal-weighted. Index funds, enhanced-index products and futures-basis arbitrage mo
  R5.H2: 1/3  Lottery-seeking retail traders are drawn not only to high volatility but to stocks whose risk changes unpredictably, because unstable risk l
  R5.H3: 0/3  In falling markets retail money leaves, and prices are set by institutions that hold their information-driven winners and sell their losers.
  R5.H4: 1/3  How strongly a stock's short-term moves reverse depends on who trades it. In names dominated by liquidity providers and noise traders, price
  R5.H5: 1/3  After market selloffs, margin calls and stop-loss orders hit the stocks that already fell most, and selling continues until the levered hold
  R5.H6: 1/3  When trading volume rises on days with large price moves, trading is driven by information and the price adjusts efficiently. When heavy vol
  R5.H7: 1/3  On broad rally days (very high breadth) index-product creations, sector rotation and retail chasing lift almost everything, and the few stoc
  R5.H8: 2/3  Calm stocks are mostly held by institutions and priced as quality or defensive assets. A calm stock that starts moving on its own, or stops 
  R5.H9: 0/3  Funds dump stocks that reach new 52-week lows (stop-loss rules, window dressing, risk-control lists) and retail holders capitulate there. Th
  R5.H10: 1/3  Volume concentrated on one or two days marks a single attention or news event that draws retail buyers at once. The price impact of such bur
  R6.H1: 0/3  After market rallies, retail momentum traders chase the recent short-term winners among volatile names, where arbitrage is costly and T+1 st
  R6.H2: 0/3  Fund subscriptions and redemptions, month-end and quarter-end window dressing, and liquidity squeezes around report deadlines repeat on a mo
  R6.H3: 0/3  IPO lock-ups for pre-IPO investors expire about one year after listing, and those for controlling shareholders about three years after listi
  R6.H4: 1/3  Some rallies are narrow: the equal-weighted market rises while fewer than half the stocks do, because speculative money piles into a few hot
  R6.H5: 0/3  When selling is absorbed with little price impact while buying moves the price easily, deep bids show that patient institutions or insiders 
  R6.H6: 2/3  When market volatility rises, liquidity providers and arbitrageurs cut risk while forced and correlated flows grow, so order-flow imbalances
  R6.H7: 1/3  Winners split by how they won. Gains made with low idiosyncratic noise come from information that institutions trade slowly, so they continu
  R6.H8: 0/3  A-share suspensions can last weeks while the market moves. On resumption, price limits and thin trading stop the stock from repricing at onc
  R6.H9: 0/3  In illiquid names the opening call auction is dominated by retail orders placed overnight, and few liquidity providers trade against them, s
  R6.H10: 2/3  When a stock plunges toward its lower limit during the session but buyers drive it well off the low, the forced and panic selling (margin ca
  R7.H1: 1/3  Fund flows chase investment styles: when smaller names inside the pool have been beating the cap-weighted benchmark, quant and retail money 
  R7.H2: 1/3  When trend-following and extrapolating retail flows dominate, market returns are positively autocorrelated and stock-level winners keep winn
  R7.H3: 0/3  Liquidity providers are paid for absorbing order-flow shocks, and what matters is the size of the shock relative to the stock's normal noise
  R7.H4: 0/3  Momentum has a life cycle (Lee-Swaminathan). Winners whose turnover has not yet risen are still early: information is being absorbed by slow
  R7.H5: 0/3  A limit-down close leaves a queue of unfilled sell orders, and under T+1 trapped holders and margin accounts keep selling over the following
  R7.H6: 2/3  Leverage-constrained retail investors buy high-beta stocks to get market exposure after rallies, which makes them overpriced (betting agains
  R7.H7: 1/3  Some stocks are traded as vehicles for market-wide sentiment: their turnover jumps whenever the market makes a big move, not when firm news 
  R7.H8: 0/3  Institutions split large orders over weeks, which produces smooth, almost linear price paths. Retail- or news-driven moves are jumpy. The fi
  R7.H9: 0/3  For stocks that mostly move with the market, the market factor sets the price, so idiosyncratic deviations are usually liquidity noise that 
  R7.H10: 0/3  When the market sells off, funds facing redemptions and margin accounts sell their most liquid holdings first, because those can be sold wit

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

== Your task (round 9) ==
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