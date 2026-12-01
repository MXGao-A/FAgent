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
  S3_09_73 = where((ts_sum(mkt_ret, 15) < -0.03), rank(ts_cov(returns, mkt_ret, 60)), 0)
      round 9, Rank IC (Y1..Y6) +0.099 +0.046 +0.080 +0.073 +0.076 +0.040, residual IC +0.066 +0.006 +0.050 +0.068 +0.062 +0.020
      mechanism: During market selloffs margin calls and fund redemptions force indiscriminate selling of high-beta names, pushing them below value. Once the market has dropped, the forced flow is exhausted and high-b
  S3_09_74 = where((ts_sum(mkt_ret, 20) < 0), (rank(delay(pct_change(close, 100), 20)) - rank(ts_std(returns, 60))), 0)
      round 9, Rank IC (Y1..Y6) +0.013 +0.064 +0.011 +0.032 +0.085 +0.007, residual IC -0.009 +0.055 -0.014 -0.004 +0.067 -0.003
      mechanism: When the market falls, retail money leaves and prices of liquid names are set by institutions that keep their information-driven medium-term winners and sell their losers. The firm-specific part of pa
  S3_09_75 = where((rank(ts_std(returns, 60)) < 0.4), rank(ema(((close / vwap) - 1), 3)), 0)
      round 9, Rank IC (Y1..Y6) -0.057 -0.036 -0.039 -0.020 -0.012 -0.017, residual IC -0.045 -0.024 -0.022 -0.007 +0.005 -0.006
      mechanism: Calm stocks are held and traded mainly by institutions that work orders through the session; repeated strength into the close and positive intraday returns in such names mark steady accumulation that 
  S3_09_76 = -(ts_corr((returns - mkt_ret), log(dollar_volume), 40))
      round 9, Rank IC (Y1..Y6) +0.033 +0.018 +0.051 +0.048 +0.016 +0.030, residual IC +0.006 -0.008 +0.015 +0.022 -0.007 +0.018
      mechanism: When a stock's turnover is concentrated on days it beats the market, retail buyers are chasing it and supplying one-sided demand that pushes it above value; when turnover concentrates on its weak days
  S3_09_77 = -(ts_sum(where((((open / delay(close, 1)) - 1) > 0.03), ((open / delay(vwap, 10)) - 1), 0), 40))
      round 9, Rank IC (Y1..Y6) +0.031 +0.034 +0.029 +0.040 +0.036 +0.035, residual IC +0.001 +0.012 +0.008 +0.010 +0.011 +0.014
      mechanism: Overnight news and rumours are acted on first by retail investors through the opening auction, where few liquidity providers trade; big gaps, especially on abnormal volume, overshoot and are given bac
  S3_09_78 = decay_linear((((min(open, close) - low) - (high - max(open, close))) / vwap), 20)
      round 9, Rank IC (Y1..Y6) +0.017 +0.027 +0.000 +0.025 +0.024 +0.016, residual IC -0.021 +0.002 -0.028 +0.004 +0.003 +0.003
      mechanism: Persistent long lower shadows show that dip-buyers with information or patient capital absorb intraday selling, while persistent upper shadows show supply from trapped holders selling into every rally
  S3_09_79 = where((decay_linear(mkt_breadth, 5) < 0.4), rank(ts_corr(returns, mkt_ret, 60)), 0)
      round 9, Rank IC (Y1..Y6) +0.043 +0.020 +0.047 +0.046 +0.021 +0.052, residual IC -0.001 -0.012 +0.013 +0.022 -0.010 +0.035
      mechanism: During market selloffs margin calls and fund redemptions force indiscriminate selling of high-beta names, pushing them below value. Once the market has dropped, the forced flow is exhausted and high-b
  S3_10_80 = ((rank(delay(pct_change(vwap, 100), 40)) - 0.5) * rank(log(ts_mean(dollar_volume, 40))))
      round 10, Rank IC (Y1..Y6) +0.089 +0.038 +0.050 +0.035 +0.035 +0.043, residual IC +0.033 +0.002 +0.018 -0.004 +0.005 +0.016
      mechanism: In the most liquid CSI 1000 names, prices are set by institutions that build positions over weeks on fundamental information, so the benchmark-relative part of medium-term returns keeps drifting. In i
  S3_10_81 = -(ts_sum((limit_up * (dollar_volume > (2 * decay_linear(dollar_volume, 90)))), 10))
      round 10, Rank IC (Y1..Y6) +0.047 +0.035 +0.041 +0.059 +0.039 +0.033, residual IC +0.004 +0.009 +0.006 +0.026 +0.007 +0.013
      mechanism: A limit-up close on heavy turnover means the limit queue was filled by holders unloading into retail demand, a distribution day; a limit-up on thin turnover is a locked board with excess demand still 
  S3_10_82 = (rank(-(pct_change(close, 20))) * rank((ts_median(dollar_volume, 120) / ts_mean(volume, 3))))
      round 10, Rank IC (Y1..Y6) -0.026 -0.022 -0.038 -0.028 -0.024 -0.023, residual IC -0.005 -0.003 -0.024 -0.011 -0.013 -0.013
      mechanism: After a decline, selling continues while turnover stays high, because trapped and leveraged holders keep exiting. When turnover dries up to multi-month lows the forced sellers are gone, the remaining 
  S3_10_83 = (rank((vwap / ts_max(high, 250))) - rank(pct_change(close, 60)))
      round 10, Rank IC (Y1..Y6) +0.027 +0.047 +0.032 +0.042 +0.050 +0.052, residual IC +0.002 +0.015 -0.005 +0.004 +0.028 +0.035
      mechanism: Investors anchor on the 52-week high, so news that lifts a stock toward it is absorbed slowly, but the model sees the high only through momentum features that mix it with past return. The part of near
  S3_10_84 = where((ts_sum(mkt_ret, 40) > 0), -(ts_sum((limit_up * (volume > (2 * ts_mean(dollar_volume, 20)))), 40)), 0)
      round 10, Rank IC (Y1..Y6) +0.083 +0.080 +0.071 +0.073 +0.054 +0.049, residual IC +0.004 +0.028 +0.021 +0.006 +0.004 +0.021
      mechanism: A limit-up close on heavy turnover means the limit queue was filled by holders unloading into retail demand, a distribution day; a limit-up on thin turnover is a locked board with excess demand still 
  S3_10_85 = -((rank(-(pct_change(vwap, 20))) * rank((ts_std(returns, 30) / ts_mean(ts_std(returns, 30), 120)))))
      round 10, Rank IC (Y1..Y6) -0.018 -0.015 -0.022 -0.029 -0.014 -0.020, residual IC -0.002 +0.000 -0.013 -0.014 -0.006 -0.009
      mechanism: Volatile losers are held by trapped leveraged retail holders who sell into every bounce and by margin accounts that are cut gradually, so a volatile stock that has already fallen keeps falling (fallin
  S3_10_86 = where((ts_sum(mkt_ret, 3) > 0), -(rank((ts_median(((high - low) / vwap), 15) / ts_mean(((high - low) / vwap), 120)))), 0)
      round 10, Rank IC (Y1..Y6) +0.054 +0.052 +0.029 +0.041 +0.033 +0.053, residual IC -0.009 +0.023 -0.000 +0.014 -0.006 +0.030
      mechanism: After rallies, day traders exploiting T+1 churn the names that start swinging widely, producing intraday ranges above the stock's own norm. That signals speculative disagreement and retail inflow that
  S3_10_87 = where((ts_sum(mkt_ret, 30) > 0), rank(ts_corr(where((mkt_ret > 0), returns, 0), where((mkt_ret > 0), mkt_ret, 0), 20)), 0)
      round 10, Rank IC (Y1..Y6) +0.071 +0.029 +0.080 +0.049 +0.036 +0.035, residual IC +0.006 +0.001 +0.042 +0.007 +0.000 +0.022
      mechanism: Institutions and quant products buy baskets in rallies, so stocks that participate in up-markets are bought by systematic flows and continue, while stocks whose co-movement comes mainly on down days a
  S3_10_88 = where((rank(pct_change(vwap, 5)) < 0.3), -(rank(ts_std(where((returns < 0), returns, 0), 15))), 0)
      round 10, Rank IC (Y1..Y6) +0.030 +0.042 +0.022 +0.016 +0.040 +0.040, residual IC -0.009 +0.027 +0.010 -0.019 +0.017 +0.017
      mechanism: Volatile losers are held by trapped leveraged retail holders who sell into every bounce and by margin accounts that are cut gradually, so a volatile stock that has already fallen keeps falling (fallin
  S3_11_89 = ts_corr(log(volume), delay(log(dollar_volume), 1), 120)
      round 11, Rank IC (Y1..Y6) -0.026 -0.035 -0.015 -0.031 -0.029 -0.003, residual IC -0.018 -0.019 -0.003 -0.019 -0.025 +0.008
      mechanism: Turnover that is persistent from day to day reflects steady institutional position building and passive trading. Turnover that jumps around from day to day reflects bursts of retail attention that pus
  S3_11_90 = (decay_linear((abs((returns - mkt_ret)) < 0.005), 10) - ts_median((abs((returns - mkt_ret)) < 0.005), 180))
      round 11, Rank IC (Y1..Y6) +0.071 +0.044 +0.046 +0.052 +0.027 +0.039, residual IC +0.017 +0.011 +0.013 +0.021 -0.006 +0.017
      mechanism: Stocks that spend many days barely moving relative to the market are off retail screens and receive no attention-driven demand, so they trade at a neglect discount and react slowly to good news. Names
  S3_11_91 = where(((delay(ts_sum(mkt_ret, 10), 3) < -0.03) * (ts_sum(mkt_ret, 3) > 0)), (rank(ts_sum((returns - mkt_ret), 10)) + rank(delay(ts_sum((returns - mkt_ret), 7), 3))), 0)
      round 11, Rank IC (Y1..Y6) -0.059 -0.030 -0.010 -0.046 -0.038 -0.093, residual IC -0.031 +0.014 +0.021 -0.039 +0.000 -0.060
      mechanism: After a market selloff, the first stocks to lead the rebound are those that institutions and informed investors buy first once forced selling stops. Their early relative strength reflects real demand 
  S3_11_92 = (sqrt(max(-(ts_cov(returns, delay(returns, 1), 30)), 0)) - sqrt(max(-(ts_cov(returns, delay(returns, 1), 180)), 0)))
      round 11, Rank IC (Y1..Y6) -0.029 -0.021 -0.028 -0.015 -0.029 -0.023, residual IC -0.019 -0.007 -0.018 -0.008 -0.017 -0.014
      mechanism: The effective bid-ask spread measures how costly a stock is to trade, independently of its size. Wide-spread names need a return premium for liquidity providers, and the bid-ask bounce they show is ne
  S3_11_93 = (ts_corr(log(dollar_volume), delay(log(dollar_volume), 1), 10) - ts_corr(log(dollar_volume), delay(log(dollar_volume), 10), 120))
      round 11, Rank IC (Y1..Y6) -0.029 -0.026 -0.021 -0.035 -0.023 -0.012, residual IC -0.002 -0.008 +0.002 -0.016 -0.011 -0.006
      mechanism: Turnover that is persistent from day to day reflects steady institutional position building and passive trading. Turnover that jumps around from day to day reflects bursts of retail attention that pus
  S3_11_94 = -((rank(ts_std(returns, 20)) - delay(rank(ts_std(returns, 40)), 30)))
      round 11, Rank IC (Y1..Y6) +0.029 +0.019 +0.006 +0.023 +0.001 +0.029, residual IC -0.006 +0.003 -0.011 +0.004 -0.029 +0.015
      mechanism: Lottery-seeking retail traders screen on which names have just become volatile compared with the rest of the market, not on absolute volatility. A stock moving up the cross-sectional volatility rankin
  S3_11_95 = -(ts_rank(rank(ts_std(returns, 120)), 90))
      round 11, Rank IC (Y1..Y6) +0.023 +0.031 +0.005 +0.030 +0.020 +0.042, residual IC +0.003 +0.016 -0.013 +0.007 -0.012 +0.024
      mechanism: Lottery-seeking retail traders screen on which names have just become volatile compared with the rest of the market, not on absolute volatility. A stock moving up the cross-sectional volatility rankin
  S3_12_96 = where((ts_sum(mkt_ret, 15) > 0), -(ts_sum((limit_up * delay(limit_up, 1)), 15)), 0)
      round 12, Rank IC (Y1..Y6) +0.043 +0.046 +0.057 +0.068 +0.041 +0.020, residual IC +0.007 +0.027 +0.025 +0.035 +0.015 +0.005
      mechanism: Consecutive limit-up boards are the relay plays of hot-money traders: each board is bought in the hope that the next one follows, and retail followers join late. A count of limit-ups misses the streak
  S3_12_97 = -(ts_sum((limit_up * (ts_sum(limit_up, 5) >= 2)), 10))
      round 12, Rank IC (Y1..Y6) +0.030 +0.032 +0.039 +0.050 +0.034 +0.034, residual IC +0.001 +0.018 +0.015 +0.025 +0.011 +0.020
      mechanism: Consecutive limit-up boards are the relay plays of hot-money traders: each board is bought in the hope that the next one follows, and retail followers join late. A count of limit-ups misses the streak
  S3_12_98 = where((ema(mkt_breadth, 3) > 0.55), -(rank(decay_linear(dollar_volume, 30))), 0)
      round 12, Rank IC (Y1..Y6) +0.146 +0.081 +0.073 +0.065 +0.069 +0.069, residual IC +0.057 +0.012 +0.016 +0.011 +0.012 +0.027
      mechanism: Broad rallies, where most of the pool rises, are retail liquidity tides: new margin and retail money is spread across the whole list and reaches the smallest, least liquid names last, so they keep cat
  S3_12_99 = ts_sum(where((volume > (1.5 * ema(dollar_volume, 60))), ((close / vwap) - 1), 0), 30)
      round 12, Rank IC (Y1..Y6) -0.046 -0.021 -0.048 -0.035 -0.013 -0.030, residual IC -0.019 -0.000 -0.023 -0.021 +0.010 -0.016
      mechanism: On heavy-volume days the closing position shows who absorbed the flow. A strong close on heavy volume means informed buyers absorbed the selling (accumulation). A weak close means holders distributed 
  S3_12_100 = -(ts_corr((dollar_volume / ts_mean(dollar_volume, 20)), ts_sum(mkt_ret, 3), 60))
      round 12, Rank IC (Y1..Y6) -0.036 -0.007 -0.004 -0.022 -0.019 -0.006, residual IC -0.016 -0.011 -0.005 -0.001 -0.008 -0.005
      mechanism: Some stocks see their turnover rise whenever the market goes up and dry up when it falls, which marks a holder base of trend-chasing retail traders who buy on good market days. That one-sided pro-cycl
  S3_12_101 = -(ts_sum((limit_up * delay(limit_up, 3)), 5))
      round 12, Rank IC (Y1..Y6) +0.022 +0.016 +0.019 +0.032 +0.019 +0.020, residual IC +0.009 +0.015 +0.011 +0.019 +0.007 +0.014
      mechanism: Consecutive limit-up boards are the relay plays of hot-money traders: each board is bought in the hope that the next one follows, and retail followers join late. A count of limit-ups misses the streak
  S3_12_102 = -(ts_std(ts_corr(returns, mkt_ret, 15), 40))
      round 12, Rank IC (Y1..Y6) +0.035 +0.031 +0.029 +0.038 +0.029 +0.016, residual IC -0.011 +0.010 -0.002 +0.010 +0.012 +0.007
      mechanism: Thematic concept stocks switch between trading with the market and trading on their own theme as retail hot money rotates in and out, so their co-movement with the market jumps around. Such names are 
  S3_12_103 = -((ts_max(ts_corr(returns, mkt_ret, 40), 180) - ts_min(ts_corr(returns, mkt_ret, 15), 90)))
      round 12, Rank IC (Y1..Y6) +0.034 +0.025 +0.025 +0.036 +0.021 +0.020, residual IC -0.002 +0.005 -0.003 +0.013 +0.011 +0.014
      mechanism: Thematic concept stocks switch between trading with the market and trading on their own theme as retail hot money rotates in and out, so their co-movement with the market jumps around. Such names are 
  S3_12_104 = -(ts_corr(((open / delay(close, 10)) - 1), delay((returns - mkt_ret), 1), 90))
      round 12, Rank IC (Y1..Y6) +0.047 +0.037 +0.021 +0.046 +0.043 +0.031, residual IC +0.014 +0.012 -0.005 +0.008 +0.019 +0.017
      mechanism: Retail investors read the day's price move in the evening and place orders that extrapolate it at the next opening auction, where few liquidity providers trade. Stocks whose overnight gaps keep follow
  S3_12_105 = -(ts_std(ts_corr(returns, mkt_ret, 15), 180))
      round 12, Rank IC (Y1..Y6) +0.028 +0.016 +0.019 +0.036 +0.013 +0.016, residual IC -0.008 -0.004 -0.006 +0.014 +0.004 +0.011
      mechanism: Thematic concept stocks switch between trading with the market and trading on their own theme as retail hot money rotates in and out, so their co-movement with the market jumps around. Such names are 
  S3_12_106 = ts_sum(where((volume > (1.5 * ts_median(volume, 60))), (((close - low) - (high - close)) / ((high - low) + (0.001 * vwap))), 0), 40)
      round 12, Rank IC (Y1..Y6) -0.029 -0.011 -0.026 -0.027 -0.013 -0.023, residual IC -0.005 +0.007 -0.009 -0.018 +0.005 -0.012
      mechanism: On heavy-volume days the closing position shows who absorbed the flow. A strong close on heavy volume means informed buyers absorbed the selling (accumulation). A weak close means holders distributed 
  S3_12_107 = where((ts_sum(mkt_ret, 30) < 0), ts_sum(where((dollar_volume > (1.5 * ts_mean(dollar_volume, 20))), ((close / vwap) - 1), 0), 10), 0)
      round 12, Rank IC (Y1..Y6) -0.038 -0.019 -0.021 -0.012 -0.025 -0.011, residual IC -0.019 +0.000 -0.004 -0.001 -0.006 +0.006
      mechanism: On heavy-volume days the closing position shows who absorbed the flow. A strong close on heavy volume means informed buyers absorbed the selling (accumulation). A weak close means holders distributed 
  S3_13_108 = where((ts_sum(index_ret, 15) < 0), (rank((vwap / ts_max(high, 250))) - rank(pct_change(vwap, 30))), 0)
      round 13, Rank IC (Y1..Y6) +0.046 +0.036 +0.059 +0.037 +0.051 +0.069, residual IC +0.009 +0.005 +0.017 +0.006 +0.028 +0.046
      mechanism: In falling markets retail money leaves and liquid names are priced by institutions, which keep holding names that stay near their yearly highs on information while anchored traders sell into them. The
  S3_13_109 = where((ts_mean(mkt_breadth, 15) > 0.5), (rank(ts_corr(returns, mkt_ret, 60)) * (1 - rank(ts_mean(dollar_volume, 40)))), 0)
      round 13, Rank IC (Y1..Y6) +0.090 +0.064 +0.082 +0.049 +0.052 +0.081, residual IC +0.019 +0.022 +0.019 -0.006 -0.005 +0.059
      mechanism: Benchmark rallies bring index products, enhanced funds and quant baskets that buy names moving with the market, while speculative money concentrates in idiosyncratic, wide-range names. The basket dema
  S3_13_110 = where((ts_sum(mkt_ret, 20) > 0), -(ts_rank(rank(ema(dollar_volume, 60)), 120)), 0)
      round 13, Rank IC (Y1..Y6) +0.117 +0.079 +0.070 +0.072 +0.037 +0.061, residual IC +0.027 +0.027 +0.002 +0.027 -0.015 +0.026
      mechanism: Retail screens and hot lists rank stocks by turnover against their peers, so a stock climbing the cross-sectional turnover ranking draws attention-driven buyers whatever the market-wide volume level. 
  S3_13_111 = where((ts_sum((mkt_ret - index_ret), 10) > 0), -(rank(ts_max((returns - mkt_ret), 3))), 0)
      round 13, Rank IC (Y1..Y6) +0.086 +0.051 +0.055 +0.063 +0.045 +0.054, residual IC +0.038 +0.011 +0.012 +0.027 +0.002 +0.023
      mechanism: When small names inside the pool have been beating the cap-weighted benchmark, retail and quant money is in risk-on mode and crowds into volatile lottery-like stocks, which become overpriced. When the
  S3_13_112 = (rank(ts_mean(rank(returns), 90)) - rank(pct_change(close, 60)))
      round 13, Rank IC (Y1..Y6) +0.082 +0.044 +0.048 +0.052 +0.033 +0.044, residual IC +0.021 +0.004 +0.002 +0.013 +0.003 +0.024
      mechanism: Investors notice large daily moves but not a stock that quietly ranks above its peers day after day; a cross-sectionally consistent winner carries information that arrives as a trickle and is absorbed
  S3_13_113 = -((zscore(ts_std(returns, 180)) * sign(ts_sum((mkt_ret - index_ret), 30))))
      round 13, Rank IC (Y1..Y6) +0.099 +0.012 +0.037 +0.074 +0.001 +0.012, residual IC +0.033 -0.014 +0.023 +0.044 -0.000 -0.003
      mechanism: When small names inside the pool have been beating the cap-weighted benchmark, retail and quant money is in risk-on mode and crowds into volatile lottery-like stocks, which become overpriced. When the
  S3_13_114 = (rank(delay(ts_mean(rank(returns), 100), 30)) - rank(delay(ts_sum(where((abs(returns) > 0.05), returns, 0), 100), 15)))
      round 13, Rank IC (Y1..Y6) +0.046 +0.034 +0.021 +0.027 +0.034 +0.033, residual IC +0.012 +0.013 +0.001 +0.004 +0.020 +0.018
      mechanism: Investors notice large daily moves but not a stock that quietly ranks above its peers day after day; a cross-sectionally consistent winner carries information that arrives as a trickle and is absorbed
  S3_13_115 = -(((rank(ts_std((returns - mkt_ret), 20)) - 0.5) * ts_sum((mkt_ret - index_ret), 15)))
      round 13, Rank IC (Y1..Y6) +0.103 +0.026 +0.043 +0.037 +0.014 +0.016, residual IC +0.029 +0.002 +0.007 +0.003 +0.014 +0.001
      mechanism: When small names inside the pool have been beating the cap-weighted benchmark, retail and quant money is in risk-on mode and crowds into volatile lottery-like stocks, which become overpriced. When the
  S3_13_116 = (ts_sum(where((low > delay(high, 1)), (returns - mkt_ret), 0), 20) + ts_sum(where((high < delay(low, 1)), (returns - mkt_ret), 0), 30))
      round 13, Rank IC (Y1..Y6) -0.014 -0.001 -0.029 -0.025 -0.013 -0.019, residual IC -0.001 +0.008 -0.018 -0.014 +0.006 -0.008
      mechanism: A gap that is never filled during the session (low above the prior high, or high below the prior low) means one side had no counterparty all day: under T+1, trapped holders after an unfilled gap down 
  S3_13_117 = -(ts_sum(where(((returns > 0.06) * (limit_up < 0.5)), (volume / decay_linear(dollar_volume, 20)), 0), 20))
      round 13, Rank IC (Y1..Y6) +0.043 +0.032 +0.023 +0.029 +0.016 +0.033, residual IC -0.003 -0.002 -0.008 +0.001 -0.017 +0.006
      mechanism: Hot-money traders push stocks toward the limit to attract followers; when the surge fails to lock the board, the would-be limit buyers were met by holders distributing, and the attention spike has no 
  S3_14_118 = where((ts_max((limit_down - demean(limit_down)), 10) > 0.02), -(rank(pct_change(close, 60))), 0)
      round 14, Rank IC (Y1..Y6) +0.084 +0.040 +0.079 +0.091 +0.059 +0.162, residual IC +0.017 +0.006 +0.020 +0.033 +0.006 +0.092
      mechanism: When a large share of the pool closes limit-down, margin calls, fund redemptions and stop-losses force indiscriminate selling, and liquidity providers withdraw. Stocks that were sold hardest, and vola
  S3_14_119 = where((ts_mean((dollar_volume - demean(dollar_volume)), 5) > (1.3 * ts_mean((dollar_volume - demean(dollar_volume)), 120))), -(rank(ts_max((returns - mkt_ret), 10))), 0)
      round 14, Rank IC (Y1..Y6) +0.076 +0.054 +0.055 +0.098 +0.061 +0.006, residual IC +0.014 +0.018 +0.019 +0.024 +0.001 -0.008
      mechanism: Spikes in pool-wide traded value mark waves of new retail and margin money entering the market. That money concentrates in volatile, attention-grabbing and turnover-surging names and pushes them above
  S3_14_120 = where((ts_median((limit_up - demean(limit_up)), 5) > (1.5 * ts_median((limit_up - demean(limit_up)), 250))), -(rank(ts_std((returns - mkt_ret), 3))), 0)
      round 14, Rank IC (Y1..Y6) +0.024 +0.053 +0.051 +0.067 +0.042 +0.023, residual IC +0.009 +0.019 +0.015 +0.024 +0.002 +0.008
      mechanism: The share of the pool closing at the upper limit is a gauge of hot-money speculative fever. When many boards are locked, relay traders and retail followers chase lottery-like names and push them well 
  S3_14_121 = where((ts_mean((dollar_volume - demean(dollar_volume)), 15) > (1.3 * ts_mean((dollar_volume - demean(dollar_volume)), 250))), -(rank(ts_std(returns, 30))), 0)
      round 14, Rank IC (Y1..Y6) +0.130 +0.022 +0.030 +0.060 +0.072 +0.064, residual IC +0.009 +0.017 +0.024 -0.001 +0.026 +0.036
      mechanism: Spikes in pool-wide traded value mark waves of new retail and margin money entering the market. That money concentrates in volatile, attention-grabbing and turnover-surging names and pushes them above
  S3_14_122 = where((ts_std((mkt_ret - index_ret), 10) > ts_std((mkt_ret - index_ret), 180)), -(rank(ts_sum((returns - mkt_ret), 3))), 0)
      round 14, Rank IC (Y1..Y6) +0.066 +0.046 +0.037 +0.031 +0.008 +0.020, residual IC +0.032 +0.026 +0.005 +0.015 -0.019 +0.007
      mechanism: When the spread between the equal-weighted pool and the cap-weighted benchmark becomes volatile, style and quant funds rebalance hundreds of names at once and size-tilted products see flows in and out
  S3_14_123 = -(ts_corr((returns - mkt_ret), (limit_up - demean(limit_up)), 250))
      round 14, Rank IC (Y1..Y6) +0.027 +0.030 +0.004 +0.017 +0.044 +0.009, residual IC +0.011 +0.023 +0.003 -0.013 +0.035 -0.005
      mechanism: Thematic concept stocks owned by hot-money traders rise on days when speculative fever spreads, that is when many boards lock across the market, whatever their own news. Their prices carry a sentiment
  S3_14_124 = where((ts_mean((limit_up - demean(limit_up)), 3) > ts_mean((limit_up - demean(limit_up)), 180)), -(rank(ts_max(returns, 40))), 0)
      round 14, Rank IC (Y1..Y6) +0.027 +0.052 +0.043 +0.044 +0.043 +0.048, residual IC +0.009 +0.018 +0.004 -0.006 +0.009 +0.017
      mechanism: The share of the pool closing at the upper limit is a gauge of hot-money speculative fever. When many boards are locked, relay traders and retail followers chase lottery-like names and push them well 
  S3_14_125 = where((decay_linear((abs((returns - mkt_ret)) - demean(abs((returns - mkt_ret)))), 20) > ts_mean((abs((returns - mkt_ret)) - demean(abs((returns - mkt_ret)))), 120)), rank(delay(ts_sum((returns - mkt_ret), 60), 3)), 0)
      round 14, Rank IC (Y1..Y6) -0.011 -0.005 -0.024 -0.021 -0.013 -0.023, residual IC -0.002 +0.012 -0.002 +0.003 +0.021 -0.005
      mechanism: When cross-sectional dispersion is low, stocks' deviations from the pool come from liquidity and order-flow noise, which liquidity providers absorb at a discount and which reverses. When dispersion is
  S3_14_126 = -(ts_corr(returns, (limit_up - demean(limit_up)), 120))
      round 14, Rank IC (Y1..Y6) -0.034 -0.002 -0.027 -0.015 -0.005 -0.010, residual IC +0.003 +0.013 -0.004 +0.003 +0.007 -0.002
      mechanism: Thematic concept stocks owned by hot-money traders rise on days when speculative fever spreads, that is when many boards lock across the market, whatever their own news. Their prices carry a sentiment
  S3_14_127 = -(((rank((ts_median(dollar_volume, 10) / ts_mean(dollar_volume, 60))) - 0.5) * (ts_mean((dollar_volume - demean(dollar_volume)), 5) / ts_median((dollar_volume - demean(dollar_volume)), 120))))
      round 14, Rank IC (Y1..Y6) +0.030 +0.013 +0.021 +0.044 +0.006 +0.029, residual IC -0.007 -0.012 -0.009 +0.025 -0.028 +0.012
      mechanism: Spikes in pool-wide traded value mark waves of new retail and margin money entering the market. That money concentrates in volatile, attention-grabbing and turnover-surging names and pushes them above
  S3_15_128 = where((ts_sum(mkt_ret, 10) > 0), -((rank(pct_change(close, 10)) * rank((volume / ts_mean(volume, 60))))), 0)
      round 15, Rank IC (Y1..Y6) +0.053 +0.040 +0.047 +0.045 +0.034 +0.019, residual IC +0.013 +0.009 +0.019 +0.019 +0.016 +0.003
      mechanism: After the market has risen, retail momentum buyers chase the names that just went up and their turnover surges; this is the late, crowded stage of the move and the price is pushed above value. Gains i
  S3_15_129 = -(((rank(pct_change(close, 20)) * rank((ts_mean(volume, 5) / ts_mean(dollar_volume, 90)))) * (ts_mean(mkt_breadth, 5) > 0.5)))
      round 15, Rank IC (Y1..Y6) +0.029 +0.026 +0.035 +0.030 +0.025 +0.027, residual IC +0.004 +0.013 +0.024 +0.015 +0.009 +0.012
      mechanism: After the market has risen, retail momentum buyers chase the names that just went up and their turnover surges; this is the late, crowded stage of the move and the price is pushed above value. Gains i
  S3_15_130 = -((rank((ts_max(((high - low) / close), 15) / ts_median(((high - low) / close), 90))) * rank(ts_sum((returns - mkt_ret), 15))))
      round 15, Rank IC (Y1..Y6) +0.019 +0.012 +0.027 +0.031 +0.023 +0.018, residual IC -0.001 -0.004 +0.013 +0.015 +0.014 +0.006
      mechanism: Under T+1, day traders who already hold a stock churn the recent winners after market rallies, so their intraday ranges widen far beyond their own norm. Wide ranges in a winner signal speculative disa
  S3_15_131 = -(ts_corr(returns, (limit_down - demean(limit_down)), 120))
      round 15, Rank IC (Y1..Y6) +0.036 +0.007 +0.033 +0.034 +0.022 +0.038, residual IC +0.001 -0.013 +0.000 +0.008 +0.004 +0.033
      mechanism: Margin-financed stocks fall hardest on days when many stocks in the pool close limit-down, because margin calls and forced liquidations hit them at once. Holding such crash-prone names requires a prem
  S3_15_132 = (((rank(delay(pct_change(vwap, 60), 5)) - 0.5) * rank((ts_median(dollar_volume, 180) / ts_median(dollar_volume, 5)))) * (ts_sum(index_ret, 30) < 0))
      round 15, Rank IC (Y1..Y6) -0.013 -0.011 -0.011 -0.023 -0.011 -0.034, residual IC +0.002 +0.010 +0.023 -0.003 +0.005 -0.001
      mechanism: During market selloffs, short-term holders dump everything, but medium-term winners held by committed institutions see their turnover dry up because those holders refuse to sell. A winner whose tradin

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.169, Y2 +0.108, Y3 +0.134, Y4 +0.116, Y5 +0.083, Y6 +0.069
    low liquidity                +0.099    high liquidity               +0.095
    low volatility               +0.088    high volatility              +0.098
    low recent return            +0.095    high recent return           +0.104
    after a rising market        +0.123    after a falling market       +0.104

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.013 -0.009 -0.002 -0.007 +0.004 -0.006 | -0.008 | -0.007 | +0.002 | -0.011 | -0.011 | -0.007 | -0.011 | +0.000
    5-day return                                     -0.037 +0.005 +0.009 -0.013 +0.006 -0.001 | -0.010 | -0.007 | -0.000 | -0.013 | -0.012 | -0.008 | -0.012 | +0.001
    20-day return                                    -0.010 +0.009 +0.002 -0.041 +0.024 -0.002 | -0.004 | -0.004 | +0.005 | -0.012 | -0.001 | -0.011 | -0.006 | +0.000
    return from 120 to 20 days ago                   -0.005 +0.015 -0.009 +0.003 +0.043 -0.010 | -0.002 | +0.019 | +0.004 | +0.014 | -0.003 | +0.017 | -0.007 | +0.020
    overnight gap, 20-day mean                       -0.017 +0.006 -0.002 -0.014 +0.012 +0.011 | -0.008 | +0.003 | -0.007 | +0.002 | -0.004 | +0.005 | +0.001 | -0.002
    intraday return, 20-day mean                     +0.000 +0.009 +0.007 -0.028 +0.019 -0.006 | +0.001 | -0.003 | +0.010 | -0.010 | +0.003 | -0.005 | -0.004 | +0.004
    daily range, 20-day mean                         +0.004 -0.014 +0.002 +0.009 +0.001 -0.026 | -0.002 | -0.005 | -0.007 | -0.008 | +0.003 | -0.011 | -0.011 | +0.004
    volatility, 20 days                              +0.004 -0.020 -0.004 +0.012 -0.000 -0.021 | -0.003 | -0.004 | -0.008 | -0.015 | +0.001 | -0.012 | -0.007 | -0.002
    volatility relative to the pool, 20 days         -0.012 -0.018 -0.007 -0.003 +0.005 -0.023 | -0.011 | -0.009 | -0.011 | -0.020 | -0.005 | -0.018 | -0.013 | -0.006
    correlation with the pool, 60 days               +0.004 -0.001 -0.002 +0.013 -0.009 +0.029 | +0.003 | +0.005 | +0.003 | +0.012 | +0.008 | +0.006 | +0.015 | -0.004
    volume / 60-day average volume                   -0.001 +0.008 +0.014 -0.038 +0.015 -0.002 | -0.009 | +0.000 | +0.001 | -0.009 | -0.000 | -0.011 | -0.005 | +0.004
    traded value, 20-day mean (size proxy)           -0.034 -0.001 -0.016 +0.005 +0.009 -0.014 | -0.006 | -0.013 | -0.009 | -0.009 | -0.007 | -0.007 | -0.017 | -0.000
    close location in the day's range, 10-day mean   -0.010 +0.019 +0.010 -0.015 +0.025 -0.005 | +0.006 | -0.004 | +0.015 | -0.010 | +0.008 | -0.008 | -0.001 | +0.009
    distance to the 250-day high                     -0.019 +0.024 -0.008 -0.013 +0.052 -0.000 | -0.000 | +0.015 | +0.004 | +0.009 | -0.004 | +0.020 | -0.004 | +0.015
    limit-up closes, 60 days                         +0.006 -0.024 +0.003 -0.003 -0.016 -0.010 | -0.005 | -0.004 | -0.005 | -0.009 | +0.005 | -0.018 | -0.015 | +0.000
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 15: 5 accepted of 30; model Rank IC by year after retraining: +0.1692 +0.1084 +0.1340 +0.1157 +0.0834 +0.0686
  H1: When the market falls, retail money leaves and the prices of the most liquid CSI 1000 names are set by institutions that keep building their information-driven positions over weeks. Benchmark-relative medium-term winners
     unstable     where((ts_sum(index_ret, 20) < 0), (rank(delay(ts_sum((returns - mkt_ret), 100), 20)) * rank(ts_mean(dollar_volume, 60))), 0)
                  Rank IC +0.003 +0.008 +0.012 +0.011 +0.015 -0.013 | residual IC +0.011 +0.007 +0.000 +0.013 +0.016 -0.012
     empty        where((rank(ts_mean(dollar_volume, 60)) > 0.6), (rank(delay(pct_change(vwap, 100), 20)) - rank(ts_std((returns - mkt_ret), 60))), 0)
                  Rank IC - | residual IC -  [constant or mostly missing]
     redundant    (((rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - 0.5) * (rank(ts_mean(dollar_volume, 60)) - 0.5)) * where((ts_sum(mkt_ret, 30) < 0), 1, 0.3))
                  Rank IC +0.071 +0.014 +0.029 +0.021 +0.007 +0.032 | residual IC +0.028 -0.006 +0.016 -0.007 -0.017 +0.006  [|corr| 0.75 with the cluster of S3_01_04, S3_10_80]
  H2: A liquid winner that pushes up to its yearly high is a breakout bought by institutions on information, while anchored holders sell into the old high and slow the adjustment. The model sees recent return and the high sepa
     empty        where((rank(pct_change(close, 20)) > 0.6), (rank((close / ts_max(high, 250))) * rank(ts_mean(dollar_volume, 20))), 0)
                  Rank IC - | residual IC -  [constant or mostly missing]
     family_full  ((rank((close / ts_max(high, 250))) - 0.5) * (rank(ts_mean(dollar_volume, 60)) - 0.5))
                  Rank IC +0.086 +0.008 +0.035 +0.028 +0.005 +0.030 | residual IC +0.035 -0.016 +0.014 +0.004 -0.028 +0.002  [family of S3_01_04 has 4 factors]  (tuned to ((rank((close / ts_max(high, 60))) - 0.5) * (rank(ema(dollar_volume, 60)) - 0.5)))
     unstable     where((close > (0.95 * ts_max(high, 250))), (rank(ts_mean(dollar_volume, 60)) - rank(ts_std((returns - mkt_ret), 20))), 0)
                  Rank IC +0.014 +0.003 -0.001 +0.004 +0.015 +0.007 | residual IC +0.011 +0.002 -0.001 -0.001 +0.007 +0.002
  H3: A recent winner whose idiosyncratic volatility has jumped relative to its own history has become an attention name: lottery-seeking retail buyers pile in and push it above value, and the overpricing unwinds over the next
     empty        where((rank(pct_change(close, 20)) > 0.6), -(rank((ts_std((returns - mkt_ret), 10) / ts_std((returns - mkt_ret), 120)))), 0)
                  Rank IC - | residual IC -  [constant or mostly missing]
     redundant    -((rank(pct_change(vwap, 20)) * rank(ts_std((returns - mkt_ret), 20))))
                  Rank IC +0.019 +0.017 +0.032 +0.022 +0.017 +0.015 | residual IC -0.001 +0.001 +0.021 +0.004 +0.009 +0.006  [|corr| 0.82 with the cluster of S3_06_57]
     unstable     where((rank(ts_std(returns, 250)) < 0.4), -((rank((ts_std((returns - mkt_ret), 20) / ts_std((returns - mkt_ret), 250))) * rank(pct_change(close, 20)))), 0)
                  Rank IC +0.013 +0.009 +0.023 +0.015 +0.006 +0.013 | residual IC -0.003 -0.004 +0.014 +0.003 -0.001 +0.005
  H4: After the market has risen, retail momentum buyers chase the names that just went up and their turnover surges; this is the late, crowded stage of the move and the price is pushed above value. Gains in rising markets mad
     accepted     where((ts_sum(mkt_ret, 10) > 0), -((rank(pct_change(close, 10)) * rank((volume / ts_mean(volume, 60))))), 0)
                  Rank IC +0.053 +0.040 +0.047 +0.045 +0.034 +0.019 | residual IC +0.013 +0.009 +0.019 +0.019 +0.016 +0.003
     accepted     -(((rank(pct_change(close, 20)) * rank((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)))) * (ema(mkt_breadth, 10) > 0.5)))
                  Rank IC +0.038 +0.028 +0.031 +0.038 +0.041 +0.030 | residual IC +0.002 +0.011 +0.018 +0.014 +0.013 +0.009  (tuned to -(((rank(pct_change(close, 20)) * rank((ts_mean(volume, 5) / ts_mean(dollar_volume, 90)))) * (ts_mean(mkt_breadth, 5) > 0.5))))
     empty        where((rank(pct_change(close, 20)) > 0.7), -(rank(ts_corr(returns, log(volume), 20))), 0)
                  Rank IC - | residual IC -  [constant or mostly missing]
  H5: In falling markets retail sellers dominate the session, and a calm stock that still closes near the top of its range is being supported by patient institutional buyers who absorb the selling late in the day. That support
     unstable     where((ts_sum(mkt_ret, 10) < 0), (rank(ts_mean(((close - low) / ((high - low) + (0.001 * close))), 10)) - rank(ts_std(returns, 20))), 0)
                  Rank IC -0.028 +0.029 -0.009 +0.013 -0.006 -0.006 | residual IC -0.028 +0.041 -0.004 -0.007 -0.013 -0.009
     unstable     where((rank(ts_std(returns, 60)) < 0.4), rank(ts_mean(((close - low) / ((high - low) + (0.001 * close))), 10)), 0)
                  Rank IC -0.007 +0.010 -0.004 -0.021 +0.009 -0.009 | residual IC -0.004 +0.019 +0.011 -0.016 +0.025 -0.001
     unstable     where((ema(mkt_breadth, 5) < 0.45), ts_mean((((close - low) - (high - close)) / ((high - low) + (0.001 * close))), 10), 0)
                  Rank IC -0.018 +0.014 -0.016 -0.023 +0.006 -0.034 | residual IC -0.003 +0.030 +0.007 -0.011 +0.026 -0.025
  H6: Under T+1, day traders who already hold a stock churn the recent winners after market rallies, so their intraday ranges widen far beyond their own norm. Wide ranges in a winner signal speculative disagreement and retail 
     too_complex  where((ts_sum(mkt_ret, 10) > 0), -((rank((ts_mean(((high - low) / vwap), 10) / ts_mean(((high - low) / vwap), 120))) * rank(pct_change(close, 20)))), 0)
                  Rank IC - | residual IC -  [size 29 / depth 9]
     empty        where((rank(pct_change(close, 20)) > 0.6), -(rank((ts_mean(((high - low) / close), 10) / (abs(pct_change(close, 10)) + 0.02)))), 0)
                  Rank IC - | residual IC -  [constant or mostly missing]
     accepted     -((rank((ts_max(((high - low) / vwap), 5) / ts_median(((high - low) / vwap), 60))) * rank(ts_sum((returns - mkt_ret), 10))))
                  Rank IC +0.027 +0.013 +0.028 +0.037 +0.028 +0.013 | residual IC -0.001 -0.004 +0.010 +0.014 +0.012 -0.001  (tuned to -((rank((ts_max(((high - low) / close), 15) / ts_median(((high - low) / close), 90))) * rank(ts_sum((returns - mkt_ret), 15)))))
  H7: Small, calm CSI 1000 names receive little attention and trade at a neglect discount. When retail money flows into the market after rallies, it spreads down the list and reaches these quiet small names late, so they keep 
     redundant    (-(rank(log(ts_mean(dollar_volume, 20)))) * (1 - rank(ts_std(returns, 60))))
                  Rank IC +0.108 +0.040 +0.054 +0.040 +0.028 +0.047 | residual IC +0.034 -0.001 +0.015 -0.006 -0.010 +0.011  [|corr| 0.89 with the cluster of S3_01_04, S3_10_80]
     family_full  where((ts_sum(mkt_ret, 20) > 0), -((rank(ts_mean(dollar_volume, 20)) + rank(ts_std((returns - mkt_ret), 20)))), 0)
                  Rank IC +0.186 +0.102 +0.140 +0.088 +0.073 +0.073 | residual IC +0.029 +0.007 +0.040 -0.005 +0.014 +0.015  [family of S3_01_05 has 4 factors]  (tuned to where((ts_sum(mkt_ret, 10) > 0), -((rank(ts_median(dollar_volume, 15)) + rank(ts_std((returns - mkt_ret), 20)))), 0))
     redundant    ((1 - rank(ts_mean(dollar_volume, 60))) * ts_mean((abs((returns - mkt_ret)) < 0.01), 60))
                  Rank IC +0.096 +0.046 +0.050 +0.037 +0.039 +0.048 | residual IC +0.027 +0.008 +0.015 -0.011 +0.006 +0.013  [|corr| 0.83 with the cluster of S3_01_04, S3_10_80]
  H8: Lottery-seeking retail traders look at daily gainers and losers lists, so what attracts them is a stock that jumps between the top and the bottom of the cross-section, not raw volatility (which also reflects market beta)
     redundant    -(ts_std(rank(returns), 60))
                  Rank IC +0.081 +0.048 +0.044 +0.041 +0.043 +0.054 | residual IC +0.010 +0.012 +0.003 -0.010 +0.005 +0.018  [|corr| 0.71 with the cluster of STD20, STD30, STD60, S3_01_06]
     family_full  -((ts_std(rank(returns), 20) - ts_std(rank(returns), 120)))
                  Rank IC +0.062 +0.050 +0.046 +0.043 +0.023 +0.051 | residual IC +0.005 +0.020 +0.007 +0.007 -0.015 +0.028  [family of S3_01_05 has 4 factors]  (tuned to -((ts_std(rank(returns), 10) - ts_std(rank(returns), 180))))
     family_full  -(ts_mean(abs((rank(returns) - delay(rank(returns), 1))), 40))
                  Rank IC +0.068 +0.041 +0.035 +0.024 +0.033 +0.059 | residual IC +0.008 +0.009 +0.003 -0.018 -0.000 +0.027  [family of S3_01_05 has 4 factors]  (tuned to -(ema(abs((rank(returns) - delay(rank(returns), 5))), 20)))
  H9: Margin-financed stocks fall hardest on days when many stocks in the pool close limit-down, because margin calls and forced liquidations hit them at once. Holding such crash-prone names requires a premium, and the model, 
     unstable     -(ts_corr((returns - mkt_ret), (limit_down - demean(limit_down)), 120))
                  Rank IC -0.010 -0.029 +0.009 +0.001 -0.020 +0.013 | residual IC +0.005 -0.025 -0.005 +0.013 -0.016 +0.026
     accepted     -(ts_corr(returns, (limit_down - demean(limit_down)), 250))
                  Rank IC +0.043 +0.001 +0.035 +0.023 +0.031 +0.034 | residual IC +0.001 -0.018 +0.003 -0.002 +0.008 +0.029  (tuned to -(ts_corr(returns, (limit_down - demean(limit_down)), 120)))
     unstable     -(ts_sum(where(((limit_down - demean(limit_down)) > 0.02), (returns - mkt_ret), 0), 250))
                  Rank IC -0.013 -0.027 +0.004 -0.019 -0.023 +0.005 | residual IC +0.003 -0.025 -0.002 -0.001 -0.023 +0.004
  H10: During market selloffs, short-term holders dump everything, but medium-term winners held by committed institutions see their turnover dry up because those holders refuse to sell. A winner whose trading thins out in a dow
     unstable     where((ts_sum(mkt_ret, 10) < 0), (rank(delay(pct_change(close, 60), 10)) * rank((ts_mean(dollar_volume, 60) / ts_mean(dollar_volume, 5)))), 0)
                  Rank IC -0.000 -0.011 -0.001 +0.008 -0.004 +0.013 | residual IC -0.007 -0.013 -0.000 +0.004 -0.005 +0.013
     unstable     where((ts_sum(mkt_ret, 10) < 0), (rank(delay(ts_sum((returns - mkt_ret), 60), 10)) - rank(ts_sum(where((returns < 0), (dollar_volume / ts_mean(dollar_volume, 60)), 0), 10))), 0)
                  Rank IC +0.003 +0.019 +0.007 +0.021 +0.027 -0.031 | residual IC -0.007 +0.016 +0.002 +0.014 +0.027 -0.025
     accepted     (((rank(delay(pct_change(vwap, 100), 20)) - 0.5) * rank((ts_median(dollar_volume, 120) / ts_mean(dollar_volume, 5)))) * (ts_sum(index_ret, 20) < 0))
                  Rank IC -0.017 -0.011 -0.029 -0.038 -0.023 -0.059 | residual IC +0.005 +0.011 +0.011 -0.009 +0.009 -0.012  (tuned to (((rank(delay(pct_change(vwap, 60), 5)) - 0.5) * rank((ts_median(dollar_volume, 180) / ts_median(dollar_volume, 5)))) * (ts_sum(index_ret, 30) < 0)))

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
  R8.H1: 0/3  When the cap-weighted benchmark beats the equal-weighted pool, institutional money sets prices, and institutions build positions slowly on i
  R8.H2: 2/3  When market volatility spikes, funds and margin accounts dump illiquid names hardest and few liquidity providers are willing to absorb the f
  R8.H3: 0/3  Earnings and announcement news arrives overnight and shows up as an opening gap on abnormal volume. When the session confirms the gap instea
  R8.H4: 0/3  Speculative capital piles into a few hot names on days when most stocks fall, so stocks that systematically outperform on narrow, low-breadt
  R8.H5: 1/3  Overnight price jumps come from retail orders placed after hours and from the opening auction, where few liquidity providers trade. Stocks w
  R8.H6: 3/3  Lottery-seeking retail buyers pay for short-term positive idiosyncratic skew: a stock with one or two big idiosyncratic up days in the past 
  R8.H7: 1/3  Outperformance that comes from beating the market on many ordinary days is a trickle of information that attracts little attention and is ab
  R8.H8: 1/3  Volatility means different things in different stocks. In small illiquid names it reflects retail lottery trading that cannot be arbitraged,
  R8.H9: 0/3  When an information-driven winner pulls back on shrinking volume, the dip is profit-taking by short-term traders rather than new information
  R8.H10: 1/3  Whether a stock's moves continue or reverse depends on whether its price is set by slow information traders or by noise traders and liquidit
  R9.H1: 1/3  When the market falls, retail money leaves and prices of liquid names are set by institutions that keep their information-driven medium-term
  R9.H2: 0/3  A volatile stock can be volatile because it carries market risk (it is a high-beta vehicle held by funds) or because it is a retail lottery 
  R9.H3: 1/3  Calm stocks are held and traded mainly by institutions that work orders through the session; repeated strength into the close and positive i
  R9.H4: 0/3  Recently listed A-shares are dominated by retail speculators, have little institutional ownership and short trading histories that anchor no
  R9.H5: 0/3  Recent winners split into orderly winners that reach new highs on steady gains bought by institutions, and attention winners pushed by limit
  R9.H6: 1/3  Overnight news and rumours are acted on first by retail investors through the opening auction, where few liquidity providers trade; big gaps
  R9.H7: 1/3  When a stock's turnover is concentrated on days it beats the market, retail buyers are chasing it and supplying one-sided demand that pushes
  R9.H8: 2/3  During market selloffs margin calls and fund redemptions force indiscriminate selling of high-beta names, pushing them below value. Once the
  R9.H9: 1/3  Persistent long lower shadows show that dip-buyers with information or patient capital absorb intraday selling, while persistent upper shado
  R9.H10: 0/3  After a stock crashes, leveraged and stop-loss holders keep selling as long as volatility stays high; once its volatility settles back to no
  R10.H1: 1/3  In the most liquid CSI 1000 names, prices are set by institutions that build positions over weeks on fundamental information, so the benchma
  R10.H2: 1/3  Investors anchor on the 52-week high, so news that lifts a stock toward it is absorbed slowly, but the model sees the high only through mome
  R10.H3: 2/3  Volatile losers are held by trapped leveraged retail holders who sell into every bounce and by margin accounts that are cut gradually, so a 
  R10.H4: 1/3  After rallies, day traders exploiting T+1 churn the names that start swinging widely, producing intraday ranges above the stock's own norm. 
  R10.H5: 1/3  Institutions and quant products buy baskets in rallies, so stocks that participate in up-markets are bought by systematic flows and continue
  R10.H6: 2/3  A limit-up close on heavy turnover means the limit queue was filled by holders unloading into retail demand, a distribution day; a limit-up 
  R10.H7: 0/3  Short-term reversal compensates liquidity providers, and the compensation per unit of move is larger where the move is large relative to the
  R10.H8: 0/3  Quant and retail flows chase the small-versus-benchmark style spread, so stocks whose returns load on that spread gain when the style has mo
  R10.H9: 0/3  Some stocks move with market breadth (how many stocks rise) rather than with the average return; they are the broad-basket names traded by i
  R10.H10: 1/3  After a decline, selling continues while turnover stays high, because trapped and leveraged holders keep exiting. When turnover dries up to 
  R11.H1: 0/3  Recent losers that bounce for a few days are mostly dead-cat bounces: trapped holders under T+1 sell into the rebound and bargain-hunting re
  R11.H2: 2/3  Lottery-seeking retail traders screen on which names have just become volatile compared with the rest of the market, not on absolute volatil
  R11.H3: 0/3  On market-wide panic days (very low breadth, large equal-weighted losses), margin calls, fund redemptions and stop-losses sell whatever can 
  R11.H4: 1/3  Stocks that spend many days barely moving relative to the market are off retail screens and receive no attention-driven demand, so they trad
  R11.H5: 2/3  Turnover that is persistent from day to day reflects steady institutional position building and passive trading. Turnover that jumps around 
  R11.H6: 1/3  The effective bid-ask spread measures how costly a stock is to trade, independently of its size. Wide-spread names need a return premium for
  R11.H7: 0/3  Institutions accumulate near highs quietly, which compresses the daily range and dries up volatility while the price holds near its high. Th
  R11.H8: 0/3  When most of a month's traded value comes on up days but the price has gone nowhere, sellers are absorbing buying pressure: holders are dist
  R11.H9: 1/3  After a market selloff, the first stocks to lead the rebound are those that institutions and informed investors buy first once forced sellin
  R11.H10: 0/3  In liquid names, institutions build positions over weeks, and the persistence of benchmark-relative gains depends on how steady they were re
  R12.H1: 0/3  After rallies, retail and momentum flows chase the most visible, liquid CSI 1000 names that just beat the pool, and institutions and quant m
  R12.H2: 0/3  Medium-term returns are slowly absorbed information only where institutions set prices. Institutional holding shows up as steady, persistent
  R12.H3: 1/3  Some stocks see their turnover rise whenever the market goes up and dry up when it falls, which marks a holder base of trend-chasing retail 
  R12.H4: 1/3  Retail investors read the day's price move in the evening and place orders that extrapolate it at the next opening auction, where few liquid
  R12.H5: 0/3  When a gap carries real news, institutions trade in its direction through the session, so the intraday return confirms the gap. When the gap
  R12.H6: 1/3  Broad rallies, where most of the pool rises, are retail liquidity tides: new margin and retail money is spread across the whole list and rea
  R12.H7: 3/3  Consecutive limit-up boards are the relay plays of hot-money traders: each board is bought in the hope that the next one follows, and retail
  R12.H8: 3/3  On heavy-volume days the closing position shows who absorbed the flow. A strong close on heavy volume means informed buyers absorbed the sel
  R12.H9: 3/3  Thematic concept stocks switch between trading with the market and trading on their own theme as retail hot money rotates in and out, so the
  R12.H10: 0/3  Informed traders build positions before prices move, so in stocks with informed trading, abnormal volume leads market-relative returns by a 
  R13.H1: 0/3  After the market rises, T+1 day traders and retail momentum buyers chase the last day or two's movers among volatile names, where liquidity 
  R13.H2: 0/3  When the market makes a large weekly move, correlated retail and margin flows push each stock beyond what its beta implies, and liquidity pr
  R13.H3: 1/3  Hot-money traders push stocks toward the limit to attract followers; when the surge fails to lock the board, the would-be limit buyers were 
  R13.H4: 1/3  Retail screens and hot lists rank stocks by turnover against their peers, so a stock climbing the cross-sectional turnover ranking draws att
  R13.H5: 3/3  When small names inside the pool have been beating the cap-weighted benchmark, retail and quant money is in risk-on mode and crowds into vol
  R13.H6: 0/3  In calm stocks institutions work orders through the session over weeks, so a persistently strong close over a month marks accumulation that 
  R13.H7: 1/3  In falling markets retail money leaves and liquid names are priced by institutions, which keep holding names that stay near their yearly hig
  R13.H8: 1/3  Benchmark rallies bring index products, enhanced funds and quant baskets that buy names moving with the market, while speculative money conc
  R13.H9: 1/3  A gap that is never filled during the session (low above the prior high, or high below the prior low) means one side had no counterparty all
  R13.H10: 2/3  Investors notice large daily moves but not a stock that quietly ranks above its peers day after day; a cross-sectionally consistent winner c
  R14.H1: 3/3  Spikes in pool-wide traded value mark waves of new retail and margin money entering the market. That money concentrates in volatile, attenti
  R14.H2: 1/3  When cross-sectional dispersion is low, stocks' deviations from the pool come from liquidity and order-flow noise, which liquidity providers
  R14.H3: 2/3  The share of the pool closing at the upper limit is a gauge of hot-money speculative fever. When many boards are locked, relay traders and r
  R14.H4: 1/3  When a large share of the pool closes limit-down, margin calls, fund redemptions and stop-losses force indiscriminate selling, and liquidity
  R14.H5: 2/3  Thematic concept stocks owned by hot-money traders rise on days when speculative fever spreads, that is when many boards lock across the mar
  R14.H6: 0/3  When few stocks in the pool trade near their yearly highs, the market is weak or narrow, and the names that still hold near their highs are 
  R14.H7: 0/3  Some stocks' turnover rises and falls with market-wide turnover: they are traded as vehicles for retail sentiment and are bought when new re
  R14.H8: 0/3  On days when the cap-weighted benchmark rises while the equal-weighted pool falls, institutional and index money is buying while retail mone
  R14.H9: 1/3  When the spread between the equal-weighted pool and the cap-weighted benchmark becomes volatile, style and quant funds rebalance hundreds of
  R14.H10: 0/3  After a prolonged market decline, long-horizon losers are the high-beta, heavily de-levered names that margin accounts and funds were forced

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

== Your task (round 16) ==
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