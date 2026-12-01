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
  S3_03_13 = -(ts_sum((close > (vwap * 1.01)), 20))
      round 3, Rank IC (Y1..Y6) +0.034 +0.012 +0.028 +0.018 +0.009 +0.025, residual IC +0.016 +0.001 +0.018 +0.007 -0.003 +0.017
      mechanism: Under T+1, late-day buying cannot be sold the same day, and speculative traders and 'tail-pushing' manipulators lift closing prices above the day's average transaction price to attract attention or ma
  S3_03_14 = (-(ts_mean(log((close / vwap)), 5)) * ts_mean(mkt_breadth, 5))
      round 3, Rank IC (Y1..Y6) +0.036 +0.031 +0.030 +0.018 +0.017 +0.018, residual IC +0.016 +0.012 +0.013 +0.004 -0.001 +0.006
      mechanism: Under T+1, late-day buying cannot be sold the same day, and speculative traders and 'tail-pushing' manipulators lift closing prices above the day's average transaction price to attract attention or ma
  S3_03_15 = ts_mean(((returns - mkt_ret) * ts_zscore(volume, 20)), 30)
      round 3, Rank IC (Y1..Y6) -0.049 -0.027 -0.025 -0.029 -0.019 -0.018, residual IC -0.023 -0.009 -0.011 -0.016 -0.004 -0.002
      mechanism: Days with abnormally heavy volume and a large relative move mark information events (earnings, announcements, policy news). Investors under-react to them, and under T+1 and price limits the adjustment
  S3_03_16 = -(ts_mean(log((close / vwap)), 10))
      round 3, Rank IC (Y1..Y6) +0.038 +0.012 +0.024 +0.013 +0.009 +0.017, residual IC +0.022 -0.002 +0.011 +0.004 -0.005 +0.010
      mechanism: Under T+1, late-day buying cannot be sold the same day, and speculative traders and 'tail-pushing' manipulators lift closing prices above the day's average transaction price to attract attention or ma
  S3_03_17 = ts_sum(((returns - mkt_ret) * (volume > (2 * ts_mean(volume, 90)))), 90)
      round 3, Rank IC (Y1..Y6) -0.029 -0.012 -0.005 -0.022 -0.022 -0.014, residual IC -0.016 -0.003 +0.001 -0.012 -0.014 -0.005
      mechanism: Days with abnormally heavy volume and a large relative move mark information events (earnings, announcements, policy news). Investors under-react to them, and under T+1 and price limits the adjustment
  S3_04_18 = (-(rank(ts_mean((abs(returns) / dollar_volume), 60))) * (ts_mean(mkt_breadth, 10) < 0.5))
      round 4, Rank IC (Y1..Y6) +0.004 +0.030 +0.019 +0.033 +0.028 +0.010, residual IC -0.002 +0.028 +0.011 +0.025 +0.023 +0.004
      mechanism: When a stock's price impact per unit traded rises, institutions that need liquidity reduce holdings and avoid adding, so the stock drifts down relative to peers; improving liquidity attracts benchmark
  S3_04_19 = -((ts_std(log((high / low)), 60) / ts_mean(log((high / low)), 60)))
      round 4, Rank IC (Y1..Y6) +0.011 +0.032 +0.007 +0.025 +0.029 +0.003, residual IC +0.003 +0.024 +0.001 +0.019 +0.028 -0.006
      mechanism: Stocks whose volatility comes in bursts (episodic news, speculative themes) look like lottery tickets to retail traders, who overpay for the chance of another burst; stable-volatility stocks are insti
  S3_04_20 = -(decay_linear(ts_zscore((abs(returns) / volume), 180), 3))
      round 4, Rank IC (Y1..Y6) -0.029 -0.023 -0.024 -0.005 -0.022 -0.010, residual IC -0.019 -0.014 -0.014 -0.001 -0.017 -0.002
      mechanism: When a stock's price impact per unit traded rises, institutions that need liquidity reduce holdings and avoid adding, so the stock drifts down relative to peers; improving liquidity attracts benchmark
  S3_04_21 = where((ts_sum(mkt_ret, 3) > 0), -(rank((ts_max(dollar_volume, 10) / ema(dollar_volume, 120)))), 0.5)
      round 4, Rank IC (Y1..Y6) +0.049 +0.022 +0.006 +0.025 +0.023 +0.025, residual IC +0.025 -0.001 -0.009 +0.015 +0.008 +0.009
      mechanism: In rallies retail inflows concentrate in names whose trading activity suddenly jumps, because attention follows turnover rankings and trending lists. These attention spikes overshoot and reverse once 
  S3_05_22 = ((-(rank(ts_std((returns - mkt_ret), 90))) * (1 - rank(ts_mean(dollar_volume, 60)))) * (ts_sum(mkt_ret, 20) > 0))
      round 5, Rank IC (Y1..Y6) +0.064 +0.024 +0.043 +0.031 +0.016 +0.042, residual IC +0.049 +0.012 +0.038 +0.017 +0.005 +0.032
      mechanism: Short selling in A-shares is limited to a margin list and is expensive, so when optimists and pessimists disagree the price reflects the optimists. The overpricing is largest where arbitrage is hardes
  S3_05_23 = ((close / ts_min(low, 40)) * (ts_min(low, 30) < (0.75 * ts_max(high, 250))))
      round 5, Rank IC (Y1..Y6) -0.044 -0.035 -0.012 -0.026 -0.024 -0.026, residual IC -0.013 -0.026 +0.007 -0.010 -0.009 -0.010
      mechanism: Margin calls and redemptions in market crashes force holders to dump stocks regardless of value. Stocks that have recovered strongly from such a forced low show that the decline was liquidity-driven, 
  S3_05_24 = (-((ts_slope(log(vwap), 10) - ts_slope(log(delay(close, 20)), 60))) * ts_median(mkt_breadth, 5))
      round 5, Rank IC (Y1..Y6) +0.045 +0.027 +0.022 +0.018 +0.021 +0.015, residual IC +0.018 +0.006 +0.003 +0.008 +0.003 -0.001
      mechanism: Late in a trend, trend-followers and retail momentum chasers pile in, so the trend steepens beyond what the underlying news supports, and an accelerating price path marks this overshoot, which reverts
  S3_05_25 = -((ts_slope(log(close), 10) - ts_slope(log(delay(close, 30)), 60)))
      round 5, Rank IC (Y1..Y6) +0.049 +0.031 +0.024 +0.021 +0.021 +0.019, residual IC +0.019 +0.007 +0.003 +0.008 +0.001 +0.001
      mechanism: Late in a trend, trend-followers and retail momentum chasers pile in, so the trend steepens beyond what the underlying news supports, and an accelerating price path marks this overshoot, which reverts
  S3_05_26 = -((rank(ts_slope(log(close), 30)) - rank(ts_slope(log(close), 180))))
      round 5, Rank IC (Y1..Y6) +0.030 +0.025 +0.024 +0.018 +0.022 +0.013, residual IC +0.004 +0.010 +0.008 +0.009 +0.010 -0.001
      mechanism: Late in a trend, trend-followers and retail momentum chasers pile in, so the trend steepens beyond what the underlying news supports, and an accelerating price path marks this overshoot, which reverts
  S3_05_27 = (ts_sum((volume * (returns < mkt_ret)), 30) / ts_sum(volume, 20))
      round 5, Rank IC (Y1..Y6) +0.041 +0.013 +0.018 +0.029 +0.008 +0.014, residual IC +0.020 -0.007 +0.004 +0.018 -0.008 +0.002
      mechanism: Heavy volume on down days marks forced or exhausted sellers (margin calls, redemptions), whose selling pressure is temporary. Heavy volume on up days marks retail chasing, which overshoots. Where volu
  S3_06_28 = where((ts_std(mkt_ret, 30) > ts_std(mkt_ret, 250)), -(rank(ts_sum((returns - mkt_ret), 15))), 0.5)
      round 6, Rank IC (Y1..Y6) +0.146 +0.060 +0.013 +0.030 +0.031 +0.004, residual IC +0.111 +0.038 -0.007 +0.002 +0.001 -0.011
      mechanism: Short-term reversal is the payment for providing liquidity. When market volatility spikes, market makers, quant funds and margin-funded traders cut risk and inventory capacity, so the same order-flow 
  S3_06_29 = ((ts_sum((returns - mkt_ret), 20) < 0) * -((ts_median(volume, 5) / ts_mean(volume, 120))))
      round 6, Rank IC (Y1..Y6) -0.043 -0.008 -0.009 -0.020 -0.015 -0.011, residual IC -0.023 +0.005 +0.004 -0.009 -0.001 +0.003
      mechanism: After a relative decline, a sharp contraction in volume shows that the sellers are exhausted: the forced and impatient holders have already exited and the remaining holders will not sell at these pric
  S3_07_30 = where((ts_sum(mkt_ret, 180) < 0), -(rank(ts_std((returns - mkt_ret), 180))), rank((vwap / ts_max(high, 250))))
      round 7, Rank IC (Y1..Y6) +0.022 +0.033 +0.022 +0.012 +0.023 +0.011, residual IC +0.006 +0.026 +0.020 +0.006 +0.027 +0.007
      mechanism: Over long market regimes the dominant marginal buyer changes. In prolonged bear markets, redeeming funds and the national team concentrate holdings in low idiosyncratic risk, index-like names; in prol
  S3_07_31 = -(ts_std(log(volume), 120))
      round 7, Rank IC (Y1..Y6) +0.020 +0.029 +0.020 +0.024 +0.031 +0.009, residual IC +0.012 +0.020 +0.013 +0.014 +0.030 -0.000
      mechanism: Stocks whose traded value swings erratically from day to day are traded by bursts of retail attention rather than by steady institutional flow. Retail overvalues these lottery-like attention names, an
  S3_07_32 = -((ts_sum(mkt_ret, 10) * ((ts_corr(returns, mkt_ret, 120) * ts_std(returns, 40)) / ts_std(mkt_ret, 250))))
      round 7, Rank IC (Y1..Y6) +0.033 +0.027 +0.028 +0.002 +0.009 +0.023, residual IC +0.015 +0.016 +0.022 -0.009 +0.003 +0.014
      mechanism: Short-term reversal is a payment for absorbing idiosyncratic order flow, so the part that reverts is the move not explained by the stock's beta to the market. Raw returns mix the reverting residual wi
  S3_07_33 = (rank(ts_sum(log((open / delay(close, 1))), 20)) - rank(ts_sum(log((close / open)), 5)))
      round 7, Rank IC (Y1..Y6) +0.031 +0.031 +0.023 +0.015 +0.012 +0.012, residual IC +0.004 +0.014 +0.006 +0.004 -0.001 -0.000
      mechanism: In the most traded members, intraday moves come mostly from retail and program order flow that market makers absorb temporarily, while overnight gaps carry news. The intraday part of recent moves ther
  S3_08_34 = (rank(ts_sum(delay((returns - mkt_ret), 20), 120)) - rank(ts_std(delay((returns - mkt_ret), 30), 100)))
      round 8, Rank IC (Y1..Y6) +0.033 +0.032 +0.033 +0.017 +0.025 +0.028, residual IC +0.011 +0.015 +0.023 +0.005 +0.014 +0.015
      mechanism: Raw momentum mixes the stock's own slowly diffusing news with its market exposure and with a few noisy jumps. Institutions trade on firm-specific news gradually, so the idiosyncratic, beta-stripped pa
  S3_09_35 = ((0.5 - ts_mean(mkt_breadth, 10)) * rank((ts_corr(returns, index_ret, 120) - ts_corr(returns, mkt_ret, 120))))
      round 9, Rank IC (Y1..Y6) +0.009 +0.034 +0.004 +0.015 +0.024 +0.013, residual IC +0.011 +0.032 +0.003 +0.015 +0.024 +0.009
      mechanism: Mutual funds and northbound money hold cap-weighted 'core assets' that move with the benchmark index, while retail-heavy names move with the equal-weighted pool. When the market is under stress, insti
  S3_09_36 = ((0.5 - ts_mean(mkt_breadth, 10)) * zscore(ts_sum(delay((returns - mkt_ret), 20), 180)))
      round 9, Rank IC (Y1..Y6) +0.024 +0.034 +0.015 +0.027 +0.016 +0.021, residual IC +0.018 +0.027 +0.007 +0.019 +0.012 +0.015
      mechanism: As market weakness builds up, funds facing redemptions sell their laggards and keep their proven winners, and state-backed buying goes to quality names, so intermediate-term relative winners keep outp
  S3_09_37 = -((ts_max(volume, 20) / ts_sum(volume, 20)))
      round 9, Rank IC (Y1..Y6) +0.025 +0.025 +0.008 +0.019 +0.023 +0.006, residual IC +0.013 +0.014 -0.002 +0.011 +0.018 -0.002
      mechanism: When most of a stock's recent volume comes from one or two days, an attention event such as a trending list, a rumour or a theme story has pulled in short-lived retail buyers. Those buyers bid the pri
  S3_09_38 = -(ts_corr(max((returns - mkt_ret), 0), log(dollar_volume), 90))
      round 9, Rank IC (Y1..Y6) +0.012 +0.017 +0.015 +0.017 +0.020 +0.015, residual IC -0.000 +0.010 +0.009 +0.006 +0.010 +0.007
      mechanism: For retail-attention stocks, volume reacts strongly to the size of price moves, because big moves put the stock on trending lists and draw in chasers. For institution-held stocks, volume depends on re
  S3_09_39 = ((rank(ts_sum((returns - mkt_ret), 5)) - 0.5) * (0.5 - rank(ts_std((returns - mkt_ret), 250))))
      round 9, Rank IC (Y1..Y6) -0.073 -0.037 -0.029 -0.025 -0.016 -0.034, residual IC -0.030 -0.005 -0.005 -0.001 +0.009 -0.011
      mechanism: In calm, low-volatility members most trading is done by institutions acting on information, so a relative move is the start of a slow adjustment and continues. In volatile members the same move is mos
  S3_09_40 = ((rank(ts_sum(log((close / open)), 5)) - 0.5) * (0.5 - rank(ema(volume, 90))))
      round 9, Rank IC (Y1..Y6) -0.044 -0.030 -0.016 -0.017 -0.022 -0.012, residual IC -0.016 -0.013 +0.003 -0.003 -0.006 +0.005
      mechanism: In the least traded members few traders follow the stock, so a day's relative move is only partly absorbed and carries into the next sessions. In the most traded members, fast flows such as ETF creati
  S3_09_41 = ((rank(ts_sum((returns - mkt_ret), 10)) - 0.5) * (0.5 - rank(ts_mean(volume, 40))))
      round 9, Rank IC (Y1..Y6) -0.047 -0.020 -0.007 -0.018 -0.021 -0.009, residual IC -0.022 -0.005 +0.011 -0.006 -0.007 +0.006
      mechanism: In the least traded members few traders follow the stock, so a day's relative move is only partly absorbed and carries into the next sessions. In the most traded members, fast flows such as ETF creati
  S3_10_42 = (((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 3)) + delay((returns - mkt_ret), 18))
      round 10, Rank IC (Y1..Y6) -0.052 -0.036 -0.029 -0.020 -0.009 -0.023, residual IC -0.038 -0.027 -0.018 -0.015 -0.004 -0.014
      mechanism: Recurring flows hit individual stocks on particular weekdays and at particular points in the month: weekly fund subscription and redemption processing, margin settlement, regular program rebalancing a
  S3_10_43 = ((rank(ts_sum((returns - mkt_ret), 60)) - 0.5) * (0.5 - rank((ts_max(volume, 20) / ts_sum(volume, 20)))))
      round 10, Rank IC (Y1..Y6) -0.047 -0.015 -0.010 -0.019 -0.009 -0.014, residual IC -0.028 +0.000 +0.004 -0.009 +0.003 -0.004
      mechanism: Intermediate momentum continues when it comes from slow institutional accumulation, which leaves steady, low-dispersion trading activity. It reverses when retail attention bursts drive it, which leave
  S3_10_44 = ((ts_sum((returns - mkt_ret), 15) < 0) * (ts_min((returns - mkt_ret), 30) / (ts_sum((returns - mkt_ret), 20) - 0.001)))
      round 10, Rank IC (Y1..Y6) +0.037 +0.006 +0.005 +0.020 +0.019 +0.014, residual IC +0.016 -0.011 -0.010 +0.009 +0.005 +0.002
      mechanism: A decline concentrated in one or two days of heavy selling usually reflects forced or panicked liquidity selling (margin calls, redemptions, limit-down queues), which reverses. A decline built from ma
  S3_11_45 = where((ts_std(mkt_ret, 30) < ts_std(mkt_ret, 120)), rank(ts_slope(log(delay(vwap, 20)), 120)), 0.5)
      round 11, Rank IC (Y1..Y6) +0.007 +0.038 +0.095 +0.006 +0.038 +0.023, residual IC -0.009 +0.025 +0.086 -0.001 +0.038 +0.012
      mechanism: Intermediate momentum is profitable in calm markets, when institutions trade on slowly diffusing firm news. It crashes after turbulent periods, when deleveraged high-beta losers rebound sharply. The m
  S3_11_46 = ts_sum(((returns - mkt_ret) * ((mkt_breadth < 0.3) * ((returns - mkt_ret) > 0.03))), 20)
      round 11, Rank IC (Y1..Y6) -0.045 -0.004 -0.029 -0.016 -0.011 -0.016, residual IC -0.027 +0.008 -0.016 -0.006 +0.002 -0.007
      mechanism: A strong relative jump on a day the market falls cannot come from sentiment or flow chasing, which push the other way. It reflects firm-specific news, which investors under-react to and which keeps di
  S3_11_47 = ts_min((returns - mkt_ret), 250)
      round 11, Rank IC (Y1..Y6) +0.027 +0.021 +0.023 +0.009 +0.004 +0.022, residual IC +0.004 +0.001 +0.015 -0.005 -0.008 +0.013
      mechanism: After a severe idiosyncratic crash (scandal, regulatory penalty, earnings collapse), Chinese mutual funds and insurers move the stock off their approved stock pools, and compliance blacklists keep the
  S3_11_48 = ts_sum((((returns - mkt_ret) > 0.05) * (mkt_ret < 0)), 180)
      round 11, Rank IC (Y1..Y6) -0.029 -0.015 -0.009 -0.026 -0.006 -0.017, residual IC -0.013 +0.001 -0.004 -0.013 +0.006 -0.007
      mechanism: A strong relative jump on a day the market falls cannot come from sentiment or flow chasing, which push the other way. It reflects firm-specific news, which investors under-react to and which keeps di
  S3_12_49 = (rank(ts_sum(delay((returns - mkt_ret), 120), 130)) - rank(ts_std(delay((returns - mkt_ret), 120), 130)))
      round 12, Rank IC (Y1..Y6) +0.027 +0.031 +0.025 +0.013 +0.024 +0.021, residual IC +0.006 +0.013 +0.013 +0.000 +0.012 +0.009
      mechanism: Funds review holdings against yearly fundamentals, and fundamental news such as annual earnings revisions diffuses over a year, not over a quarter. The relative return from about six to twelve months 
  S3_12_50 = where((ts_sum(mkt_ret, 10) < 0), -(rank(ts_sum((returns - mkt_ret), 5))), 0.5)
      round 12, Rank IC (Y1..Y6) +0.060 +0.049 +0.040 +0.031 +0.014 +0.015, residual IC +0.028 +0.021 +0.004 +0.002 -0.010 -0.007
      mechanism: Short-term reversal is a payment for providing liquidity. After the market has been falling, margin-funded traders and quant market makers have lost capital and cut inventory, so the same idiosyncrati
  S3_12_51 = (-((ts_mean(rank(dollar_volume), 10) - ts_mean(rank(dollar_volume), 180))) * ts_median(mkt_breadth, 10))
      round 12, Rank IC (Y1..Y6) +0.033 +0.004 +0.010 +0.022 +0.013 +0.013, residual IC +0.019 -0.009 -0.002 +0.014 -0.000 +0.002
      mechanism: Retail attention follows turnover leaderboards, which rank stocks against each other, not against their own history. A stock climbing the cross-sectional turnover ranking appears on trending lists and
  S3_13_52 = (-(ts_sum((open > (delay(high, 1) * 1.01)), 40)) * (ts_median(mkt_breadth, 5) > 0.5))
      round 13, Rank IC (Y1..Y6) +0.045 +0.019 +0.032 +0.036 +0.023 +0.041, residual IC +0.030 +0.014 +0.026 +0.018 +0.013 +0.024
      mechanism: Retail traders who read trending lists and overnight chatter place aggressive buy orders in the opening auction, so a stock that often opens above the previous day's high is a retail-crowded name whos
  S3_13_53 = (ts_argmax(volume, 40) * (ts_max(volume, 40) > (3 * ts_median(volume, 120))))
      round 13, Rank IC (Y1..Y6) -0.022 -0.014 -0.017 -0.026 -0.028 -0.018, residual IC -0.006 -0.001 -0.005 -0.017 -0.020 -0.005
      mechanism: A volume spike puts a stock on turnover leaderboards and trending lists, and retail buyers keep arriving for one to three weeks before attention fades; the overpricing unwinds gradually, so what matte
  S3_13_54 = -(ts_mean((volume > (3 * ts_mean(volume, 90))), 20))
      round 13, Rank IC (Y1..Y6) +0.030 +0.015 +0.018 +0.028 +0.029 +0.018, residual IC +0.011 +0.001 +0.005 +0.020 +0.020 +0.004
      mechanism: A volume spike puts a stock on turnover leaderboards and trending lists, and retail buyers keep arriving for one to three weeks before attention fades; the overpricing unwinds gradually, so what matte
  S3_13_55 = where((ts_sum(mkt_ret, 5) < 0), rank(decay_linear(((high - close) / ((high - low) + 0.0001)), 10)), 0.5)
      round 13, Rank IC (Y1..Y6) +0.030 +0.044 +0.029 +0.021 +0.006 +0.022, residual IC +0.005 +0.026 +0.002 -0.001 -0.003 +0.012
      mechanism: On market down days, funds marked at the close and margin accounts facing end-of-day maintenance checks sell into the closing auction, pushing the close to the low of the day. This end-of-day pressure
  S3_13_56 = ((rank(ts_sum((returns - mkt_ret), 5)) - 0.5) * (rank((ts_mean(log((high / low)), 5) / ema(log((high / low)), 60))) - 0.5))
      round 13, Rank IC (Y1..Y6) +0.042 +0.025 +0.003 +0.021 +0.015 +0.026, residual IC +0.010 +0.001 -0.022 +0.000 -0.007 +0.002
      mechanism: A short-term relative move that arrives with a jump in the stock's own volatility marks an information event that traders under-react to, so it continues; a move of the same size made while volatility
  S3_14_57 = (ts_corr(log(volume), delay(log(volume), 1), 40) * ts_mean(mkt_breadth, 3))
      round 14, Rank IC (Y1..Y6) -0.029 -0.023 -0.011 -0.027 -0.029 -0.005, residual IC -0.013 -0.012 -0.004 -0.023 -0.030 +0.003
      mechanism: Institutional trading spreads over many days, so their stocks' trading activity is persistent from day to day. Retail attention arrives in bursts that die out at once, so volume barely autocorrelates.
  S3_14_58 = ((rank(ts_sum(delay((returns - mkt_ret), 20), 120)) - 0.5) * (0.5 - rank(age)))
      round 14, Rank IC (Y1..Y6) +0.010 +0.030 +0.019 +0.009 +0.019 +0.009, residual IC -0.009 +0.019 +0.007 -0.001 +0.020 -0.000
      mechanism: Members with a short trading history have less analyst coverage, fewer long-term institutional holders and more uncertainty about value. With uncertain information investors under-react more to slow n
  S3_14_59 = -((rank(ts_std((returns - mkt_ret), 60)) * (1 - rank(age))))
      round 14, Rank IC (Y1..Y6) +0.045 +0.010 +0.022 +0.016 +0.002 +0.022, residual IC +0.026 -0.009 +0.009 +0.003 -0.014 +0.011
      mechanism: Members with a short trading history have less analyst coverage, fewer long-term institutional holders and more uncertainty about value. With uncertain information investors under-react more to slow n
  S3_14_60 = where((ts_sum(index_ret, 3) < 0), rank((ts_max(high, 10) / ts_max(high, 250))), 0.5)
      round 14, Rank IC (Y1..Y6) +0.006 +0.056 +0.018 +0.032 +0.029 +0.016, residual IC -0.012 +0.040 +0.002 +0.016 +0.030 +0.007
      mechanism: When the market weakens, funds facing redemptions keep the holdings that are near their highs and look like quality, and state-backed buying supports the same names, while recently broken stocks are s
  S3_16_61 = (-(ts_sum(mkt_ret, 20)) * zscore(ts_median(log((high / low)), 30)))
      round 16, Rank IC (Y1..Y6) +0.036 +0.022 +0.008 +0.026 +0.024 +0.025, residual IC +0.027 +0.007 +0.005 +0.014 +0.014 +0.013
      mechanism: Over a month-long rally, leveraged retail money piles into stocks with large idiosyncratic swings, which then give back the gains; over a month-long decline, margin calls and redemptions dump the same
  S3_16_62 = -(ts_corr(delay((returns - mkt_ret), 1), log(volume), 120))
      round 16, Rank IC (Y1..Y6) +0.022 +0.017 +0.010 +0.020 +0.019 +0.005, residual IC +0.012 +0.013 +0.003 +0.012 +0.013 -0.002
      mechanism: Where margin-financed retail holders dominate, a drop triggers margin calls and panic that raise volatility and trading the next day (a strong leverage effect), and rises pull in more leveraged buyers
  S3_16_63 = -(((rank(ts_sum((returns - mkt_ret), 5)) - 0.5) * (rank((ts_mean(volume, 10) / ts_median(volume, 30))) - 0.5)))
      round 16, Rank IC (Y1..Y6) -0.055 -0.031 -0.016 -0.033 -0.027 -0.016, residual IC -0.020 -0.003 +0.015 -0.013 -0.005 +0.007
      mechanism: Retail attention follows turnover leaderboards. A relative rise while the stock climbs the cross-sectional turnover ranking is retail chasing that overshoots and reverts; a relative fall while turnove

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.083, Y2 +0.070, Y3 +0.055, Y4 +0.050, Y5 +0.049, Y6 +0.051
    low liquidity                +0.055    high liquidity               +0.058
    low volatility               +0.051    high volatility              +0.053
    low recent return            +0.059    high recent return           +0.055
    after a rising market        +0.057    after a falling market       +0.063

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.007 -0.014 +0.015 +0.006 +0.001 -0.006 | +0.007 | -0.012 | +0.008 | -0.004 | -0.004 | -0.004 | -0.006 | +0.006
    5-day return                                     -0.021 -0.000 +0.006 +0.001 +0.002 -0.001 | +0.004 | -0.011 | +0.010 | -0.006 | -0.007 | -0.006 | +0.001 | -0.007
    20-day return                                    -0.021 +0.012 +0.014 -0.008 +0.010 +0.004 | -0.000 | +0.005 | +0.016 | -0.002 | +0.005 | -0.004 | +0.007 | -0.005
    return from 120 to 20 days ago                   -0.025 +0.014 +0.004 -0.008 +0.025 -0.003 | -0.002 | +0.002 | +0.006 | +0.005 | +0.002 | +0.008 | -0.003 | +0.007
    overnight gap, 20-day mean                       -0.002 +0.007 +0.011 +0.003 +0.005 -0.004 | +0.005 | +0.005 | +0.011 | +0.001 | +0.005 | +0.005 | +0.003 | +0.004
    intraday return, 20-day mean                     -0.018 +0.010 +0.006 -0.013 +0.011 +0.005 | -0.003 | +0.003 | +0.009 | -0.003 | -0.005 | -0.005 | +0.005 | -0.006
    daily range, 20-day mean                         -0.019 +0.009 -0.013 -0.007 +0.016 -0.014 | -0.007 | -0.003 | -0.015 | -0.006 | +0.002 | -0.012 | -0.010 | +0.002
    volatility, 20 days                              -0.013 +0.011 -0.004 -0.004 +0.013 -0.012 | -0.004 | -0.000 | -0.008 | -0.005 | +0.004 | -0.007 | -0.006 | +0.005
    volatility relative to the pool, 20 days         -0.034 +0.012 -0.009 -0.010 +0.015 -0.012 | -0.012 | -0.002 | -0.010 | -0.010 | -0.002 | -0.011 | -0.009 | -0.002
    correlation with the pool, 60 days               +0.031 -0.011 +0.007 +0.016 -0.006 +0.007 | +0.010 | +0.007 | +0.002 | +0.014 | +0.005 | +0.008 | +0.007 | +0.007
    volume / 60-day average volume                   -0.005 +0.011 +0.011 -0.015 -0.003 -0.003 | -0.006 | +0.004 | +0.001 | -0.002 | -0.003 | -0.002 | +0.002 | -0.004
    traded value, 20-day mean (size proxy)           -0.022 +0.007 -0.007 +0.004 +0.014 -0.012 | -0.001 | -0.001 | -0.001 | +0.001 | -0.005 | +0.002 | -0.004 | -0.001
    close location in the day's range, 10-day mean   -0.007 +0.001 +0.006 -0.001 +0.006 -0.010 | +0.002 | -0.006 | +0.008 | -0.005 | -0.001 | -0.003 | +0.002 | -0.004
    distance to the 250-day high                     -0.027 +0.017 +0.011 -0.006 +0.025 +0.001 | -0.001 | +0.004 | +0.012 | +0.002 | +0.000 | +0.011 | +0.007 | -0.001
    limit-up closes, 60 days                         -0.014 +0.000 -0.006 -0.005 -0.001 +0.003 | -0.004 | +0.002 | -0.005 | -0.003 | -0.004 | -0.006 | -0.009 | +0.003
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 16: 3 accepted of 30; model Rank IC by year after retraining: +0.0831 +0.0697 +0.0548 +0.0501 +0.0491 +0.0514
  H1: Recurring weekly flows (fund subscription/redemption batches, weekly margin settlement, scheduled program rebalances) hit the same stocks on the same weekday for many weeks, and the price pressure they create reverses on
     unstable     -((((delay((returns - mkt_ret), 13) + delay((returns - mkt_ret), 23)) + delay((returns - mkt_ret), 28)) + delay((returns - mkt_ret), 33)))
                  Rank IC -0.023 -0.008 -0.002 -0.010 -0.008 +0.015 | residual IC -0.020 -0.009 -0.002 -0.010 -0.011 +0.013
     unstable     -(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) * rank(ts_mean(dollar_volume, 60))))
                  Rank IC +0.009 -0.000 +0.012 -0.007 +0.002 +0.008 | residual IC +0.008 -0.002 +0.011 -0.009 +0.000 +0.006
     redundant    -((delay(((returns - mkt_ret) * (volume / ts_mean(volume, 60))), 3) + delay(((returns - mkt_ret) * (volume / ts_mean(volume, 60))), 8)))
                  Rank IC +0.051 +0.037 +0.018 +0.018 +0.004 +0.019 | residual IC +0.032 +0.020 +0.002 +0.008 -0.008 +0.005  [|corr| 0.79 with the cluster of S3_10_42]
  H2: In calm members held mainly by institutions, the generic reversal and range features over-apply: price moves there come from informed holders who trade slowly, so recent intraday strength, relative trend and nearness to 
     redundant    ((rank(ts_sum(log((close / open)), 20)) - 0.5) * (0.5 - rank(ts_std(returns, 120))))
                  Rank IC -0.062 -0.019 -0.024 -0.026 -0.009 -0.024 | residual IC -0.032 +0.010 +0.001 -0.008 +0.010 -0.005  [|corr| 0.76 with the cluster of S3_01_07, S3_01_08, S3_03_13, S3_05_22]
     unstable     ((rank((close / ts_max(high, 250))) - 0.5) * (0.5 - rank(ts_mean(log((high / low)), 60))))
                  Rank IC -0.029 +0.010 -0.006 -0.005 +0.014 -0.005 | residual IC -0.032 +0.016 -0.003 -0.003 +0.025 -0.004
     redundant    ((rank(decay_linear((returns - mkt_ret), 20)) - 0.5) * (0.5 - rank(ts_std((returns - mkt_ret), 120))))
                  Rank IC -0.074 -0.021 -0.023 -0.028 -0.017 -0.028 | residual IC -0.040 +0.011 +0.005 -0.006 +0.007 -0.006  [|corr| 0.74 with the cluster of S3_01_07, S3_01_08, S3_03_13, S3_05_22]
  H3: Over a month-long rally, leveraged retail money piles into stocks with large idiosyncratic swings, which then give back the gains; over a month-long decline, margin calls and redemptions dump the same names below value a
     unstable     where((ts_sum(mkt_ret, 20) > 0), -(rank(ts_std((returns - mkt_ret), 20))), rank(ts_std((returns - mkt_ret), 20)))
                  Rank IC +0.027 +0.017 -0.005 +0.026 +0.019 +0.021 | residual IC +0.020 +0.000 -0.003 +0.017 +0.009 +0.008
     unstable     where((ts_mean(mkt_breadth, 20) > 0.5), -(rank((ts_max(high, 20) / ts_min(low, 20)))), rank((ts_max(high, 20) / ts_min(low, 20))))
                  Rank IC +0.004 +0.002 +0.014 +0.008 +0.016 -0.018 | residual IC -0.004 +0.001 +0.010 +0.004 +0.016 -0.009
     accepted     (-(ts_sum(mkt_ret, 20)) * zscore(ts_mean(log((high / low)), 20)))
                  Rank IC +0.034 +0.020 +0.004 +0.025 +0.025 +0.026 | residual IC +0.024 +0.003 +0.003 +0.014 +0.015 +0.013  (tuned to (-(ts_sum(mkt_ret, 20)) * zscore(ts_median(log((high / low)), 30))))
  H4: Members with a short trading history have a thin free float, little analyst coverage and a retail-heavy holder base, so attention shocks (turnover surges, lottery-like jumps, aggressive opening-auction buying) push their
     unstable     -((rank((ts_mean(volume, 20) / ts_mean(volume, 120))) * (1 - rank(age))))
                  Rank IC +0.026 +0.000 +0.014 +0.014 +0.017 +0.016 | residual IC +0.010 -0.013 +0.002 +0.007 +0.008 +0.003
     redundant    -((rank(ts_max((returns - mkt_ret), 20)) * (1 - rank(age))))
                  Rank IC +0.055 +0.011 +0.021 +0.024 +0.011 +0.023 | residual IC +0.028 -0.013 -0.001 +0.006 -0.009 +0.006  [|corr| 0.76 with the cluster of S3_01_07, S3_01_08, S3_03_13, S3_05_22]
     unstable     -((rank(ts_sum(log((open / delay(close, 1))), 20)) * (1 - rank(age))))
                  Rank IC +0.003 -0.011 -0.009 +0.001 -0.002 +0.005 | residual IC +0.004 -0.007 -0.006 -0.003 -0.006 +0.004
  H5: Traders anchor on the 52-week low as support; when it breaks, stop-loss orders, margin liquidations and fund risk limits trigger at once and, under price limits and T+1, the selling overshoots. Once the forced selling ha
     unstable     ((ts_min(low, 5) < (ts_min(low, 250) * 1.0001)) * (ts_mean(volume, 5) / ts_mean(volume, 60)))
                  Rank IC -0.009 -0.016 -0.018 -0.010 -0.011 -0.011 | residual IC -0.004 -0.012 -0.019 -0.007 -0.009 -0.010
     unstable     where((close < (ts_min(low, 250) * 1.05)), -(ts_sum((returns - mkt_ret), 5)), 0)
                  Rank IC +0.015 -0.001 +0.002 +0.004 +0.007 +0.005 | residual IC +0.013 -0.007 -0.010 +0.003 +0.002 -0.000
     unstable     (-(rank((close / ts_min(low, 250)))) * (ts_mean(mkt_breadth, 20) < 0.5))
                  Rank IC +0.032 -0.022 -0.005 -0.012 -0.016 +0.016 | residual IC +0.034 -0.022 -0.010 -0.007 -0.024 +0.013
  H6: A short-term run means different things depending on where it takes the stock. A run that lifts the stock towards its yearly high or continues an intermediate trend reflects news that holders anchored on the old high und
     unstable     ((rank(ts_sum((returns - mkt_ret), 20)) - 0.5) * (rank((close / ts_max(high, 250))) - 0.5))
                  Rank IC +0.035 -0.009 +0.000 +0.015 -0.006 +0.007 | residual IC +0.028 -0.014 -0.012 +0.011 -0.020 -0.001
     unstable     where((close > (ts_max(high, 250) * 0.95)), rank(ts_sum((returns - mkt_ret), 20)), 0.5)
                  Rank IC +0.008 -0.012 -0.010 -0.005 -0.021 +0.008 | residual IC +0.015 -0.007 -0.015 -0.002 -0.028 +0.006
     unstable     ((rank(ts_sum((returns - mkt_ret), 10)) - 0.5) * (rank(ts_sum(delay((returns - mkt_ret), 20), 100)) - 0.5))
                  Rank IC +0.044 -0.002 -0.001 +0.013 -0.006 +0.009 | residual IC +0.036 -0.010 -0.011 +0.008 -0.020 -0.000
  H7: Where margin-financed retail holders dominate, a drop triggers margin calls and panic that raise volatility and trading the next day (a strong leverage effect), and rises pull in more leveraged buyers. These stocks carry
     unstable     ts_corr(delay((returns - mkt_ret), 1), abs((returns - mkt_ret)), 60)
                  Rank IC -0.005 -0.006 +0.004 -0.009 -0.014 +0.009 | residual IC -0.001 -0.007 +0.004 -0.007 -0.011 +0.012
     unstable     ts_corr(delay(returns, 1), log((high / low)), 120)
                  Rank IC -0.005 +0.010 -0.001 -0.018 -0.016 +0.001 | residual IC -0.010 +0.006 +0.005 -0.018 -0.009 +0.003
     accepted     -(ts_corr(delay((returns - mkt_ret), 1), log(volume), 60))
                  Rank IC +0.031 +0.017 +0.012 +0.018 +0.020 +0.004 | residual IC +0.018 +0.006 +0.003 +0.009 +0.011 -0.007  (tuned to -(ts_corr(delay((returns - mkt_ret), 1), log(volume), 120)))
  H8: Retail attention follows turnover leaderboards. A relative rise while the stock climbs the cross-sectional turnover ranking is retail chasing that overshoots and reverts; a relative fall while turnover rank climbs is for
     redundant    -(((rank(ts_sum((returns - mkt_ret), 10)) - 0.5) * (rank((ts_mean(rank(dollar_volume), 10) - ts_mean(rank(dollar_volume), 120))) - 0.5)))
                  Rank IC -0.053 -0.018 -0.014 -0.028 -0.017 -0.018 | residual IC -0.024 +0.006 +0.011 -0.011 +0.003 +0.002  [|corr| 0.77 with the cluster of ROC10, ROC20, ROC30, MA20]
     accepted     -(((rank(ts_sum((returns - mkt_ret), 5)) - 0.5) * (rank((ts_mean(volume, 5) / ts_mean(volume, 60))) - 0.5)))
                  Rank IC -0.051 -0.029 -0.015 -0.026 -0.018 -0.025 | residual IC -0.017 +0.000 +0.015 -0.007 +0.003 -0.003  (tuned to -(((rank(ts_sum((returns - mkt_ret), 5)) - 0.5) * (rank((ts_mean(volume, 10) / ts_median(volume, 30))) - 0.5))))
     redundant    ((ts_sum((returns - mkt_ret), 10) > 0) * -((ts_mean(dollar_volume, 10) / ts_mean(dollar_volume, 120))))
                  Rank IC +0.052 +0.017 +0.008 +0.018 +0.018 +0.015 | residual IC +0.023 -0.004 -0.016 +0.003 -0.001 -0.004  [|corr| 0.76 with the cluster of ROC10, ROC20, ROC30, MA20]
  H9: The single heaviest trading day of recent weeks is when the marginal holder changed: if the price rose relative to the pool and closed strong, retail chasers bought from distributing holders and the move reverses; if it 
     family_full  -(ts_sum(((returns - mkt_ret) * (volume > (ts_max(volume, 40) * 0.999))), 40))
                  Rank IC +0.032 +0.010 +0.013 +0.017 +0.009 +0.015 | residual IC +0.011 -0.007 +0.002 +0.005 -0.001 +0.002  [family of S3_01_07 has 4 factors]  (tuned to -(ts_sum(((returns - mkt_ret) * (volume > (ts_max(volume, 15) * 0.999))), 40)))
     unstable     -(ts_sum((log((close / open)) * (volume > (ts_max(volume, 60) * 0.999))), 60))
                  Rank IC +0.016 +0.006 +0.006 +0.017 +0.009 +0.010 | residual IC +0.003 -0.006 -0.002 +0.011 +0.004 +0.001
     unstable     -(ts_sum((((close - low) / ((high - low) + 0.0001)) * (volume > (ts_max(volume, 40) * 0.999))), 40))
                  Rank IC +0.025 +0.003 +0.008 +0.013 +0.017 +0.017 | residual IC +0.008 -0.012 -0.003 +0.006 +0.010 +0.006
  H10: When market volatility is below its yearly norm, margin-funded speculators and retail face no risk pressure and bid up whatever draws attention (turnover jumps, wide ranges, lottery jumps), and nobody forces the overpric
     unstable     where((ts_std(mkt_ret, 20) < ts_std(mkt_ret, 250)), -(rank((ts_mean(dollar_volume, 20) / ts_mean(dollar_volume, 250)))), 0.5)
                  Rank IC +0.035 -0.019 -0.060 +0.005 -0.014 +0.021 | residual IC +0.027 -0.026 -0.062 +0.007 -0.020 +0.013
     unstable     where((ts_std(mkt_ret, 20) < ts_std(mkt_ret, 250)), -(rank(ts_mean(log((high / low)), 20))), 0.5)
                  Rank IC +0.051 +0.022 +0.001 +0.006 -0.007 +0.032 | residual IC +0.026 -0.006 -0.004 +0.000 -0.014 +0.015
     unstable     where((ts_std(mkt_ret, 20) < ts_std(mkt_ret, 250)), -(rank(ts_max((returns - mkt_ret), 10))), 0.5)
                  Rank IC +0.062 +0.011 -0.020 +0.016 -0.000 +0.023 | residual IC +0.035 -0.018 -0.039 +0.008 -0.013 +0.003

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
  R2.H1: 0/3  In heavily traded large caps, short-term price moves are mostly driven by retail order-flow imbalance and liquidity demand, which market mak
  R2.H2: 0/3  Low-volatility CSI 300 members are held mainly by institutions that rebalance gradually, so their relative moves reflect information and tre
  R2.H3: 1/3  During market declines, funds and the national team concentrate buying in proven winners (flight to quality) and sell laggards to meet redem
  R2.H4: 0/3  On market down days, institutional holders and state-backed funds defend the stocks they own, so stocks that hold up while the pool falls re
  R2.H5: 1/3  Stocks that recently had limit-up or near-limit days remain on retail watchlists; in hot markets, speculative money keeps them overpriced lo
  R2.H6: 0/3  Under T+1, retail day traders recycle existing holdings intraday, creating wide intraday swings that do not move the close much. A large ran
  R2.H7: 0/3  Less-followed members incorporate market-wide news with a lag of one or more days because their investors trade less often and analysts cove
  R2.H8: 1/3  Stocks entering institutional and ETF portfolios start to co-move with the pool because flows hit them together with other holdings. Rising 
  R2.H9: 1/3  Anchoring on the 52-week high slows the price response to good news most when nothing draws attention to the stock: calm, low-volume approac
  R2.H10: 0/3  Retail investors show the disposition effect: they sell winners too early and hold losers. Stocks where the average holder sits on an unreal
  R3.H1: 0/3  A-share flows rotate between a cap-weighted 'core asset' style favoured by mutual funds and northbound money and a small/speculative style f
  R3.H2: 0/3  In market selloffs margin calls and fund redemptions force holders to dump the stocks that fall hardest, regardless of fundamentals, and pri
  R3.H3: 0/3  A strong recent run that takes a stock to a new 52-week high is driven by news that holders anchored on the old high under-react to, so it c
  R3.H4: 3/3  Under T+1, late-day buying cannot be sold the same day, and speculative traders and 'tail-pushing' manipulators lift closing prices above th
  R3.H5: 0/3  Relative price moves that happen on below-normal volume are caused by small order-flow imbalances in a thin book and carry no information, s
  R3.H6: 0/3  Recently listed index members carry IPO hype and a thin free float, so retail overvalues them; at the one-year and three-year lock-up expiri
  R3.H7: 0/3  Funds herd into a set of 'core assets' that move with the cap-weighted benchmark, while the equal-weighted pool reflects retail small-cap tr
  R3.H8: 0/3  During prolonged market declines leveraged retail and balanced funds cut high-beta exposure progressively, and the cumulative de-risking pus
  R3.H9: 0/3  Some stocks' prices adjust slowly (few active traders, information diffusing over days), giving positive daily autocorrelation; others are d
  R3.H10: 2/3  Days with abnormally heavy volume and a large relative move mark information events (earnings, announcements, policy news). Investors under-
  R4.H1: 0/3  Intermediate-horizon momentum comes from slow diffusion of news through institutional portfolios, but after a long bear market the losers ar
  R4.H2: 1/3  In rallies retail inflows concentrate in names whose trading activity suddenly jumps, because attention follows turnover rankings and trendi
  R4.H3: 0/3  Holders distributing large positions (lock-up holders, insiders, institutions exiting) sell into intraday strength, leaving repeated upper s
  R4.H4: 0/3  Firm-specific information events recur at the same time each year (annual and interim reports, dividend announcements, shareholder meetings,
  R4.H5: 2/3  When a stock's price impact per unit traded rises, institutions that need liquidity reduce holdings and avoid adding, so the stock drifts do
  R4.H6: 0/3  Investors judge trends by the order of recent extremes: a stock whose one-year low lies far in the past and whose high is recent is in an es
  R4.H7: 0/3  Retail demand concentrates at the open after overnight news, gapping prices up; when informed holders sell into that demand and the gap fade
  R4.H8: 1/3  Stocks whose volatility comes in bursts (episodic news, speculative themes) look like lottery tickets to retail traders, who overpay for the
  R4.H9: 0/3  Institutions execute large orders with VWAP or TWAP algorithms over many days; a buy program lifts the day's average price above the open da
  R4.H10: 0/3  In hot markets retail traders pay a premium for positively skewed payoffs, which goes beyond a single maximum return; the overpricing of rig
  R5.H1: 1/3  Short selling in A-shares is limited to a margin list and is expensive, so when optimists and pessimists disagree the price reflects the opt
  R5.H2: 0/3  Investors extrapolate long runs of good or bad performance into valuations. Six to twelve months later fundamentals mean-revert and the exce
  R5.H3: 0/3  On herding days, when nearly all members rise or fall together, most trading is driven by the market factor (ETF flows, sentiment), so a sto
  R5.H4: 0/3  Retail sentiment traders respond to how many stocks are rising (the red-green board, trending lists) rather than to the size of the cap-weig
  R5.H5: 0/3  Leverage-constrained retail investors and funds that are judged on relative performance chase high-beta stocks in rallies to get market expo
  R5.H6: 3/3  Late in a trend, trend-followers and retail momentum chasers pile in, so the trend steepens beyond what the underlying news supports, and an
  R5.H7: 1/3  Heavy volume on down days marks forced or exhausted sellers (margin calls, redemptions), whose selling pressure is temporary. Heavy volume o
  R5.H8: 1/3  Margin calls and redemptions in market crashes force holders to dump stocks regardless of value. Stocks that have recovered strongly from su
  R5.H9: 0/3  In less liquid members, prices that barely co-move with the market (low synchronicity) are driven by local speculation, concentrated holders
  R5.H10: 0/3  A sustained price trend needs a growing base of new buyers. A multi-month rise on shrinking traded value means only the existing holders are
  R6.H1: 0/3  In the most liquid members, short-term relative moves are mostly liquidity demand from large, fast flows (ETF creations, program trades, ret
  R6.H2: 1/3  Short-term reversal is the payment for providing liquidity. When market volatility spikes, market makers, quant funds and margin-funded trad
  R6.H3: 0/3  In calm, low-volatility members the holders are mainly institutions that rebalance slowly as fundamental news diffuses, so intermediate-hori
  R6.H4: 0/3  Price limits together with T+1 stop limit-down and near-limit selling days from clearing: sell orders queue at the limit, panicked and margi
  R6.H5: 0/3  Stocks whose own idiosyncratic swings grow when the whole market is turbulent offer lottery-like upside exactly when retail attention is hig
  R6.H6: 1/3  After a relative decline, a sharp contraction in volume shows that the sellers are exhausted: the forced and impatient holders have already 
  R6.H7: 0/3  When informed or patient institutional buyers accumulate a stock, they absorb selling, so down days move the price little per unit traded wh
  R6.H8: 0/3  Retail investors chase the market: when the board turns red they pile into familiar, heavily discussed names, so these stocks' trading volum
  R6.H9: 0/3  Stocks with many days of almost no price change are neglected by analysts and active traders, so news enters their prices with a lag, and in
  R6.H10: 0/3  When market volatility jumps, funds with risk budgets, risk-parity and margin-constrained investors de-risk progressively over several days.
  R7.H1: 1/3  Over long market regimes the dominant marginal buyer changes. In prolonged bear markets, redeeming funds and the national team concentrate h
  R7.H2: 0/3  A stock that resumes trading after a suspension has to catch up with the market move it missed, but price limits and T+1 spread the catch-up
  R7.H3: 1/3  Stocks whose traded value swings erratically from day to day are traded by bursts of retail attention rather than by steady institutional fl
  R7.H4: 1/3  In the most traded members, intraday moves come mostly from retail and program order flow that market makers absorb temporarily, while overn
  R7.H5: 0/3  When the market drops, funds facing redemptions sell their weakest positions and keep their long-term winners, while state-backed buyers sup
  R7.H6: 0/3  Breakouts to new highs that fail to hold at the close show that large holders are distributing into breakout buyers, so these false breakout
  R7.H7: 0/3  Stocks whose price barely co-moves with the market but swings a lot on its own are priced by a narrow group of local speculators and concent
  R7.H8: 0/3  This is the momentum life cycle: winners on shrinking volume are early in their trend, before the crowd notices, and keep drifting as instit
  R7.H9: 0/3  Large opening gaps mark overnight news such as announcements and policy. When the gap is not filled during the session, informed traders hav
  R7.H10: 1/3  Short-term reversal is a payment for absorbing idiosyncratic order flow, so the part that reverts is the move not explained by the stock's b
  R8.H1: 1/3  Raw momentum mixes the stock's own slowly diffusing news with its market exposure and with a few noisy jumps. Institutions trade on firm-spe
  R8.H2: 0/3  Short-term reversal and intermediate momentum pull in opposite directions, and the model splits the difference. When a medium-term winner is
  R8.H3: 0/3  On days when the whole market moves violently, ETF redemptions, margin calls and program flows hit stocks indiscriminately. Relative moves o
  R8.H4: 0/3  Calm, low-volatility members are held mostly by institutions and draw little retail trading. In these names price moves carry information, n
  R8.H5: 0/3  Flows rotate between cap-weighted core assets bought by mutual funds and northbound money and the smaller members favoured by retail. Fund f
  R8.H6: 0/3  When a normally quiet stock's intraday range suddenly widens, speculative intraday traders have arrived, often on rumours or theme stories. 
  R8.H7: 0/3  A stock that rushes towards its limit intraday but fails to hold it (the board 'breaks') traps the retail buyers who chased the move. Under 
  R8.H8: 0/3  In the least traded members, few active traders follow the stock, so its own news is absorbed over two or three sessions and price limits an
  R8.H9: 0/3  A stock's variance comes either from overnight gaps, which carry announcements and news, or from intraday trading, which in A-shares is domi
  R8.H10: 0/3  Institutions split large orders over many days, which produces smooth, nearly linear short-term price paths. Retail- or news-driven moves ar
  R9.H1: 1/3  In calm, low-volatility members most trading is done by institutions acting on information, so a relative move is the start of a slow adjust
  R9.H2: 2/3  In the least traded members few traders follow the stock, so a day's relative move is only partly absorbed and carries into the next session
  R9.H3: 1/3  As market weakness builds up, funds facing redemptions sell their laggards and keep their proven winners, and state-backed buying goes to qu
  R9.H4: 0/3  When opening gaps keep running in the same direction during the session, informed traders are confirming overnight news. When gaps are routi
  R9.H5: 1/3  Mutual funds and northbound money hold cap-weighted 'core assets' that move with the benchmark index, while retail-heavy names move with the
  R9.H6: 1/3  When most of a stock's recent volume comes from one or two days, an attention event such as a trending list, a rumour or a theme story has p
  R9.H7: 0/3  Retail traders pay for lottery-like right-skewed payoffs, and in thinly traded members that cannot be shorted, arbitrageurs cannot correct t
  R9.H8: 0/3  Theme and rotation stocks swing between moving with the market and moving on their own as retail money flows in and out of the theme. That u
  R9.H9: 1/3  For retail-attention stocks, volume reacts strongly to the size of price moves, because big moves put the stock on trending lists and draw i
  R9.H10: 0/3  Stocks whose trading dries up when the market falls carry liquidity risk: holders cannot exit when they most need to, so funds with redempti
  R10.H1: 0/3  High-volume moves are driven either by informed trading, which continues as the information spreads, or by hedging and liquidity trades, whi
  R10.H2: 0/3  When market volatility jumps above its normal level, margin-funded traders, quant funds and risk-budgeted funds cut gross exposure, and they
  R10.H3: 0/3  CSI 300 ETF creations, index futures arbitrage and northbound baskets buy and sell the cap-weighted index as a block, pushing up stocks that
  R10.H4: 0/3  Patient institutions building positions in a laggard place passive bids below the market and absorb intraday selloffs, so the stock repeated
  R10.H5: 1/3  A decline concentrated in one or two days of heavy selling usually reflects forced or panicked liquidity selling (margin calls, redemptions,
  R10.H6: 1/3  Recurring flows hit individual stocks on particular weekdays and at particular points in the month: weekly fund subscription and redemption 
  R10.H7: 0/3  Retail traders use the representativeness heuristic and read a run of consecutive outperforming days as a hot hand. They chase streaks, and 
  R10.H8: 1/3  Intermediate momentum continues when it comes from slow institutional accumulation, which leaves steady, low-dispersion trading activity. It
  R10.H9: 0/3  When the average return is positive but fewer than half of the members rise, a handful of names carry the day on theme or rumour buying. The
  R10.H10: 0/3  Informed traders split their orders into medium-sized trading to avoid detection (stealth trading), so relative moves made on moderately ele
  R11.H1: 0/3  Wide intraday swings mean different things depending on where the price sits. Wide ranges at the top of a stock's recent price band show sel
  R11.H2: 1/3  Intermediate momentum is profitable in calm markets, when institutions trade on slowly diffusing firm news. It crashes after turbulent perio
  R11.H3: 0/3  VWAP shows where in the day's range the volume actually traded. When most volume trades near the high, late buyers paid up, which is retail 
  R11.H4: 0/3  Retail investors overpay for upside variance (lottery payoffs) and dislike downside variance, so the sign of the idiosyncratic variance matt
  R11.H5: 0/3  Investors value stocks that pay off when the market makes big moves in either direction (positive coskewness), because they act as convex, l
  R11.H6: 0/3  Stocks whose close swings erratically above and below the day's average price have thin closing auctions that attract both tail-pushing and 
  R11.H7: 0/3  Forced deleveraging (margin calls, fund redemptions) builds up over weeks of market decline, not days, and pushes high-volatility, high-beta
  R11.H8: 2/3  A strong relative jump on a day the market falls cannot come from sentiment or flow chasing, which push the other way. It reflects firm-spec
  R11.H9: 0/3  When a stock's volatility contracts to well below its own norm, retail traders lose interest, and institutions can accumulate quietly into a
  R11.H10: 1/3  After a severe idiosyncratic crash (scandal, regulatory penalty, earnings collapse), Chinese mutual funds and insurers move the stock off th
  R12.H1: 0/3  A sharp relative drop on a day when almost every member rises cannot come from sentiment or market flow, which push the other way. It marks 
  R12.H2: 0/3  Many flows in A-shares recur on a yearly calendar: annual and interim report seasons, dividend record dates, the yearly CSI 300 index review
  R12.H3: 0/3  On capitulation days, when almost every member falls, margin calls and fund redemptions dump high-beta, volatile names regardless of value. 
  R12.H4: 0/3  The style spread between the cap-weighted benchmark and the equal-weighted pool trends for weeks. It is driven by persistent flows: mutual-f
  R12.H5: 0/3  When a stock's opening gap regularly continues the previous session's intraday move, retail traders are chasing yesterday's action in the op
  R12.H6: 1/3  Retail attention follows turnover leaderboards, which rank stocks against each other, not against their own history. A stock climbing the cr
  R12.H7: 0/3  Monthly flows recur at the same point in each month: month-end fund rebalancing and window dressing, margin and loan settlement, insurance a
  R12.H8: 1/3  Short-term reversal is a payment for providing liquidity. After the market has been falling, margin-funded traders and quant market makers h
  R12.H9: 0/3  In calm stocks held by institutions little news reaches retail, so anchoring on the 52-week high is not overridden by attention. Good news t
  R12.H10: 1/3  Funds review holdings against yearly fundamentals, and fundamental news such as annual earnings revisions diffuses over a year, not over a q
  R13.H1: 0/3  In the most heavily traded members, quant market makers and HFT absorb one-day order imbalances from ETF creations, program baskets and reta
  R13.H2: 0/3  When a stock's volatility expands while the market is rising, the extra volatility comes from retail speculation and theme chasing, which ov
  R13.H3: 0/3  Weekly fund subscription and redemption processing, weekly margin settlement and regular program rebalances hit the same stocks on the same 
  R13.H4: 2/3  A volume spike puts a stock on turnover leaderboards and trending lists, and retail buyers keep arriving for one to three weeks before atten
  R13.H5: 0/3  In rallies, a stock climbing the cross-sectional turnover ranking draws retail chasers and later reverses. In selloffs, retail turnover drie
  R13.H6: 0/3  Margin calls and fund redemption orders are usually placed overnight and executed in the opening call auction, so in falling markets forced 
  R13.H7: 1/3  On market down days, funds marked at the close and margin accounts facing end-of-day maintenance checks sell into the closing auction, pushi
  R13.H8: 1/3  Retail traders who read trending lists and overnight chatter place aggressive buy orders in the opening auction, so a stock that often opens
  R13.H9: 1/3  A short-term relative move that arrives with a jump in the stock's own volatility marks an information event that traders under-react to, so
  R13.H10: 0/3  In thinly traded members that are hard to short, retail traders bid up stocks whose swings are large relative to the market because they loo
  R14.H1: 0/3  Retail traders pay attention to returns that stand out from the market on the same day (salience), not to raw return size. Days when a stock
  R14.H2: 2/3  Members with a short trading history have less analyst coverage, fewer long-term institutional holders and more uncertainty about value. Wit
  R14.H3: 0/3  Informed institutions trade first in the stocks they follow closely, so some members' relative moves lead the pool's next-day return. In tho
  R14.H4: 0/3  Margin calls and fund redemption orders are placed overnight and executed in the opening call auction, so in weak markets non-informational 
  R14.H5: 0/3  Not all limit-up days are the same. A board locked all day with almost no range reflects hard news that cannot be fully priced under the lim
  R14.H6: 0/3  Lifting the close above the day's average price takes less money in thin books, so closing-auction manipulation and speculative late buying 
  R14.H7: 0/3  In market declines margin calls and redemptions push stocks down by far more than their normal volatility explains. A drawdown that is extre
  R14.H8: 1/3  When the market weakens, funds facing redemptions keep the holdings that are near their highs and look like quality, and state-backed buying
  R14.H9: 1/3  Institutional trading spreads over many days, so their stocks' trading activity is persistent from day to day. Retail attention arrives in b
  R14.H10: 0/3  On broad rally days, when most members rise, retail and sentiment flows buy whatever is moving, and the stocks that outperform on those days
  R15.H1: 0/3  In calm, institution-held members news arrives mostly overnight (announcements, research notes) and is absorbed in the opening auction by in
  R15.H2: 0/3  Retail apps rank stocks every day by their gain against the rest of the market (top-gainer lists), and attention, chat-room discussion and n
  R15.H3: 0/3  After turbulent or falling periods, hedgers short index futures and redeem ETFs and funds sell baskets, which pushes down the stocks that mo
  R15.H4: 0/3  In heavily traded members, a relative move made on below-normal volume is an order-flow imbalance absorbed by quant market makers and HFT in
  R15.H5: 0/3  Margin-funded traders and short-horizon quant funds that chase a move hold for about one to three weeks and then exit, so the selling (or co
  R15.H6: 0/3  Earnings releases, guidance and major announcements in A-shares come out after the close and show up as the largest overnight gaps of the qu
  R15.H7: 0/3  In rallies retail traders chase strength late in the session, and because T+1 locks them in until the next day, closes pinned at the day's h
  R15.H8: 0/3  Trading activity beyond what the stock's volatility justifies signals disagreement among investors: optimists and pessimists trade heavily a
  R15.H9: 0/3  A limit-up close on a day when most members fall rarely reflects broad sentiment; in large caps it is often a theme pump or concentrated hol
  R15.H10: 0/3  Leveraged retail buyers lift volatile names during sustained rallies and margin calls dump them during sustained declines; both pressures bu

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

== Your task (round 17) ==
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