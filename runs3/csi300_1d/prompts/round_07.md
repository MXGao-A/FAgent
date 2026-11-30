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

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.087, Y2 +0.058, Y3 +0.050, Y4 +0.049, Y5 +0.047, Y6 +0.044
    low liquidity                +0.052    high liquidity               +0.059
    low volatility               +0.048    high volatility              +0.053
    low recent return            +0.054    high recent return           +0.052
    after a rising market        +0.054    after a falling market       +0.059

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.002 -0.018 +0.015 +0.005 +0.004 -0.006 | +0.006 | -0.011 | +0.007 | -0.003 | -0.003 | -0.004 | -0.005 | +0.006
    5-day return                                     -0.017 -0.007 +0.002 +0.001 +0.003 -0.004 | +0.002 | -0.011 | +0.006 | -0.007 | -0.009 | -0.006 | -0.001 | -0.008
    20-day return                                    -0.017 +0.009 +0.011 -0.008 +0.010 +0.002 | -0.002 | +0.005 | +0.013 | -0.002 | +0.004 | -0.003 | +0.006 | -0.005
    return from 120 to 20 days ago                   -0.013 +0.018 +0.004 -0.004 +0.029 -0.001 | +0.002 | +0.007 | +0.010 | +0.010 | +0.006 | +0.011 | +0.000 | +0.012
    overnight gap, 20-day mean                       -0.006 +0.008 +0.011 +0.003 +0.005 -0.003 | +0.005 | +0.005 | +0.009 | +0.001 | +0.006 | +0.004 | +0.002 | +0.004
    intraday return, 20-day mean                     -0.013 +0.007 +0.003 -0.013 +0.011 +0.003 | -0.005 | +0.002 | +0.006 | -0.002 | -0.007 | -0.003 | +0.003 | -0.006
    daily range, 20-day mean                         -0.012 +0.003 -0.012 -0.006 +0.017 -0.016 | -0.006 | -0.003 | -0.013 | -0.006 | +0.000 | -0.010 | -0.012 | +0.005
    volatility, 20 days                              -0.005 +0.004 -0.002 -0.004 +0.013 -0.013 | -0.004 | -0.001 | -0.007 | -0.006 | +0.002 | -0.006 | -0.008 | +0.007
    volatility relative to the pool, 20 days         -0.026 +0.007 -0.009 -0.009 +0.015 -0.014 | -0.013 | -0.003 | -0.010 | -0.010 | -0.004 | -0.010 | -0.010 | -0.001
    correlation with the pool, 60 days               +0.024 -0.012 +0.008 +0.015 -0.009 +0.007 | +0.010 | +0.005 | +0.003 | +0.011 | +0.004 | +0.007 | +0.004 | +0.008
    volume / 60-day average volume                   +0.002 +0.007 +0.013 -0.014 -0.001 -0.002 | -0.004 | +0.005 | +0.002 | -0.002 | -0.001 | -0.002 | +0.003 | -0.001
    traded value, 20-day mean (size proxy)           -0.022 +0.005 -0.007 +0.006 +0.013 -0.012 | -0.001 | -0.001 | -0.001 | +0.000 | -0.007 | +0.002 | -0.006 | +0.000
    close location in the day's range, 10-day mean   -0.000 +0.002 +0.003 -0.001 +0.009 -0.010 | +0.003 | -0.004 | +0.007 | -0.003 | -0.000 | -0.001 | +0.003 | -0.003
    distance to the 250-day high                     -0.019 +0.021 +0.010 -0.001 +0.028 +0.003 | +0.003 | +0.008 | +0.014 | +0.007 | +0.007 | +0.014 | +0.010 | +0.003
    limit-up closes, 60 days                         -0.011 -0.005 -0.006 -0.005 -0.002 +0.002 | -0.004 | +0.001 | -0.004 | -0.004 | -0.005 | -0.006 | -0.009 | +0.002
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 6: 2 accepted of 30; model Rank IC by year after retraining: +0.0875 +0.0575 +0.0504 +0.0489 +0.0474 +0.0441
  H1: In the most liquid members, short-term relative moves are mostly liquidity demand from large, fast flows (ETF creations, program trades, retail bursts) that market makers and arbitrageurs absorb at a temporary price conc
     redundant    (-(ts_sum((returns - mkt_ret), 5)) * (rank(ts_mean(dollar_volume, 20)) - 0.5))
                  Rank IC -0.058 -0.027 -0.017 -0.016 -0.020 -0.022 | residual IC -0.022 -0.004 +0.007 +0.006 +0.003 +0.002  [|corr| 0.84 with the cluster of ROC5, MA5, MA10, BETA5]
     empty        where((rank(ts_mean(dollar_volume, 20)) > 0.7), -(rank(ts_sum((returns - mkt_ret), 5))), 0.5)
                  Rank IC - | residual IC -  [constant or mostly missing]
     unstable     (-((returns - mkt_ret)) * zscore(log(ts_mean(dollar_volume, 60))))
                  Rank IC -0.001 +0.009 +0.011 +0.006 -0.003 +0.010 | residual IC -0.002 +0.008 +0.011 +0.006 -0.004 +0.010
  H2: Short-term reversal is the payment for providing liquidity. When market volatility spikes, market makers, quant funds and margin-funded traders cut risk and inventory capacity, so the same order-flow shock moves prices f
     unstable     (-(ts_sum((returns - mkt_ret), 5)) * (ts_std(mkt_ret, 20) > ts_mean(ts_std(mkt_ret, 20), 200)))
                  Rank IC +0.118 +0.049 +0.033 +0.078 +0.040 -0.006 | residual IC +0.022 +0.024 +0.006 +0.027 +0.011 -0.017
     accepted     where((ts_std(mkt_ret, 10) > ts_std(mkt_ret, 120)), -(rank(ts_sum((returns - mkt_ret), 3))), 0.5)
                  Rank IC +0.038 +0.025 +0.030 +0.062 +0.009 +0.001 | residual IC +0.010 +0.005 +0.000 +0.035 -0.014 -0.022  (tuned to where((ts_std(mkt_ret, 30) > ts_std(mkt_ret, 250)), -(rank(ts_sum((returns - mkt_ret), 15))), 0.5))
     unstable     (-(rank((returns - mkt_ret))) * (ts_rank(ts_std(mkt_ret, 20), 120) > 0.7))
                  Rank IC -0.085 +0.019 +0.012 +0.053 +0.016 +0.014 | residual IC +0.005 +0.013 +0.004 +0.017 +0.003 -0.007
  H3: In calm, low-volatility members the holders are mainly institutions that rebalance slowly as fundamental news diffuses, so intermediate-horizon relative strength persists. In high-volatility names the same past return mi
     unstable     (rank(ts_sum(delay((returns - mkt_ret), 20), 100)) * (1 - rank(ts_std(returns, 60))))
                  Rank IC +0.003 +0.029 +0.016 +0.003 +0.027 +0.005 | residual IC -0.011 +0.021 +0.004 -0.004 +0.030 -0.004
     unstable     (ts_sum(delay((returns - mkt_ret), 20), 100) / ts_std(returns, 120))
                  Rank IC +0.001 +0.029 +0.017 +0.002 +0.026 +0.004 | residual IC -0.011 +0.021 +0.005 -0.004 +0.030 -0.003
     unstable     where((rank(ts_std(returns, 60)) < 0.4), rank((close / ts_max(high, 250))), 0.5)
                  Rank IC -0.012 +0.017 +0.004 -0.004 +0.016 +0.006 | residual IC -0.017 +0.018 +0.001 -0.006 +0.024 +0.006
  H4: Price limits together with T+1 stop limit-down and near-limit selling days from clearing: sell orders queue at the limit, panicked and margin-called holders keep selling into the next sessions, and the price overshoots b
     unstable     ts_sum(limit_down, 10)
                  Rank IC -0.008 -0.011 -0.002 -0.011 +0.002 -0.002 | residual IC -0.006 -0.008 -0.002 -0.009 +0.003 -0.002
     unstable     -(ts_sum((((low / delay(close, 1)) < 0.93) * (returns - mkt_ret)), 20))
                  Rank IC -0.002 -0.002 -0.002 -0.014 -0.004 -0.013 | residual IC +0.007 +0.000 -0.003 -0.009 +0.002 -0.011
     unstable     (ts_sum(((low / delay(close, 1)) < 0.93), 20) * (ts_mean(mkt_breadth, 5) < 0.45))
                  Rank IC +0.014 -0.009 +0.010 +0.013 +0.009 -0.015 | residual IC +0.019 -0.001 +0.012 +0.009 +0.010 -0.020
  H5: Stocks whose own idiosyncratic swings grow when the whole market is turbulent offer lottery-like upside exactly when retail attention is highest, and they attract speculative demand during volatile periods. Investors ove
     unstable     -(ts_corr(abs((returns - mkt_ret)), abs(mkt_ret), 120))
                  Rank IC -0.017 +0.007 -0.004 -0.011 -0.004 -0.018 | residual IC +0.002 +0.012 -0.005 -0.005 +0.004 -0.013
     unstable     -(ts_corr(log((high / low)), abs(mkt_ret), 60))
                  Rank IC -0.035 +0.005 -0.024 -0.020 -0.004 -0.021 | residual IC -0.020 +0.013 -0.020 -0.012 +0.006 -0.014
     unstable     -(ts_corr(abs(returns), ts_std(mkt_ret, 5), 120))
                  Rank IC -0.010 +0.021 -0.007 -0.016 -0.006 -0.006 | residual IC -0.005 +0.025 -0.004 -0.009 -0.002 +0.001
  H6: After a relative decline, a sharp contraction in volume shows that the sellers are exhausted: the forced and impatient holders have already exited and the remaining holders will not sell at these prices. The supply overh
     accepted     ((ts_sum((returns - mkt_ret), 20) < 0) * -((ts_mean(volume, 5) / ts_mean(volume, 60))))
                  Rank IC -0.044 -0.005 -0.008 -0.018 -0.015 -0.011 | residual IC -0.021 +0.008 +0.005 -0.005 +0.001 +0.003  (tuned to ((ts_sum((returns - mkt_ret), 20) < 0) * -((ts_median(volume, 5) / ts_mean(volume, 120)))))
     unstable     where((ts_sum((returns - mkt_ret), 20) < 0), (1 - ts_rank(ts_mean(volume, 3), 60)), 0.5)
                  Rank IC +0.011 +0.008 -0.008 +0.013 -0.004 +0.016 | residual IC -0.003 -0.004 -0.014 +0.009 -0.008 +0.009
     unstable     (rank(-(ts_sum((returns - mkt_ret), 20))) * rank((ts_mean(volume, 60) / ts_mean(volume, 5))))
                  Rank IC -0.029 -0.007 -0.002 -0.005 -0.014 -0.006 | residual IC -0.018 -0.001 +0.004 -0.001 -0.007 +0.003
  H7: When informed or patient institutional buyers accumulate a stock, they absorb selling, so down days move the price little per unit traded while up days, which meet thin supply, move it a lot. The asymmetry in price impac
     unstable     log(((ts_sum(((returns > 0) * returns), 60) / ts_sum(((returns > 0) * dollar_volume), 60)) / (ts_sum(((returns < 0) * -(returns)), 60) / ts_sum(((returns < 0) * dollar_volume), 60))))
                  Rank IC -0.008 +0.017 +0.004 +0.005 +0.015 -0.006 | residual IC -0.006 +0.018 +0.003 +0.006 +0.018 -0.005
     unstable     log(((ts_sum(((returns > mkt_ret) * (returns - mkt_ret)), 60) / ts_sum(((returns > mkt_ret) * volume), 60)) / (ts_sum(((returns < mkt_ret) * (mkt_ret - returns)), 60) / ts_sum(((returns < mkt_ret) * volume), 60))))
                  Rank IC -0.020 +0.016 +0.008 -0.005 +0.003 -0.009 | residual IC -0.011 +0.020 +0.012 +0.000 +0.013 -0.003
     unstable     (rank((ts_sum(((returns > 0) * returns), 40) / ts_sum(((returns > 0) * dollar_volume), 40))) - rank((ts_sum(((returns < 0) * -(returns)), 40) / ts_sum(((returns < 0) * dollar_volume), 40))))
                  Rank IC -0.014 +0.016 -0.001 +0.007 +0.005 -0.006 | residual IC -0.008 +0.019 +0.001 +0.011 +0.011 -0.003
  H8: Retail investors chase the market: when the board turns red they pile into familiar, heavily discussed names, so these stocks' trading volume surges on market up days. This fear-of-missing-out demand overprices them, and
     unstable     -(ts_corr(log(volume), mkt_ret, 60))
                  Rank IC -0.016 -0.016 -0.004 -0.022 -0.005 +0.002 | residual IC -0.012 -0.013 -0.004 -0.018 -0.002 +0.003
     unstable     -(ts_corr(log(dollar_volume), mkt_breadth, 120))
                  Rank IC -0.019 -0.013 -0.009 -0.024 -0.012 +0.003 | residual IC -0.008 -0.007 -0.004 -0.016 -0.007 +0.008
     unstable     -(ts_corr(delta(log(volume), 1), index_ret, 120))
                  Rank IC -0.004 -0.012 +0.001 -0.011 +0.003 +0.002 | residual IC -0.006 -0.008 +0.003 -0.005 +0.004 +0.005
  H9: Stocks with many days of almost no price change are neglected by analysts and active traders, so news enters their prices with a lag, and investors demand a premium for the information friction and the illiquidity. Price
     unstable     ts_mean((abs(returns) < 0.002), 60)
                  Rank IC +0.022 +0.010 +0.010 +0.003 +0.000 +0.015 | residual IC +0.005 +0.004 +0.010 -0.004 -0.009 +0.010
     unstable     ts_mean((abs((returns - mkt_ret)) < 0.003), 120)
                  Rank IC +0.036 +0.003 +0.018 +0.010 -0.002 +0.020 | residual IC +0.028 -0.006 +0.019 +0.002 -0.014 +0.015
     unstable     (ts_mean((abs(returns) < 0.003), 60) * (1 - rank(ts_mean(dollar_volume, 60))))
                  Rank IC +0.027 +0.003 +0.013 -0.004 -0.007 +0.015 | residual IC +0.014 -0.002 +0.017 -0.009 -0.015 +0.012
  H10: When market volatility jumps, funds with risk budgets, risk-parity and margin-constrained investors de-risk progressively over several days. They sell high-volatility and high-beta holdings and move into low-risk names, 
     unstable     where((ts_std(mkt_ret, 10) > ts_std(mkt_ret, 120)), -(rank(ts_std(returns, 60))), 0.5)
                  Rank IC -0.021 +0.032 -0.001 +0.031 +0.015 +0.033 | residual IC -0.032 +0.009 -0.003 +0.018 -0.002 +0.031
     unstable     (-(rank(ts_std((returns - mkt_ret), 60))) * (ts_zscore(ts_std(mkt_ret, 20), 200) > 1))
                  Rank IC +nan -0.033 +0.007 +0.085 +0.021 +0.073 | residual IC +0.040 +0.010 +0.015 +0.041 -0.001 +0.066
     unstable     where((ts_std(index_ret, 20) > ts_mean(ts_std(index_ret, 20), 200)), -(rank(ts_cov(returns, mkt_ret, 60))), 0.5)
                  Rank IC -0.041 -0.023 -0.005 +0.038 +0.016 +0.037 | residual IC -0.030 -0.027 -0.003 +0.030 +0.013 +0.044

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

== Your task (round 7) ==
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