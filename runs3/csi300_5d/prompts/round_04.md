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
  S3_02_03 = (rank((delay(close, 20) / delay(vwap, 250))) - rank(ts_sum((returns - mkt_ret), 5)))
      round 2, Rank IC (Y1..Y6) +0.043 +0.065 +0.025 +0.034 +0.057 +0.010, residual IC +0.022 +0.047 +0.002 +0.026 +0.044 +0.007
      mechanism: Short-term liquidity sellers, such as retail profit-taking and margin calls, push medium-term winners down for a few days. Informed medium-term holders treat the dip as a chance to buy, so the dip rev
  S3_02_04 = (rank(log(ts_mean(dollar_volume, 60))) * where((ts_mean(mkt_breadth, 10) < 0.5), 1, -1))
      round 2, Rank IC (Y1..Y6) +0.007 +0.036 +0.017 +0.028 +0.057 +0.015, residual IC -0.004 +0.040 +0.007 +0.023 +0.050 +0.013
      mechanism: When the market falls or volatility jumps, mutual-fund redemptions and margin calls force selling of small, illiquid names, while capital moves to liquid heavyweights (flight to liquidity). These flow
  S3_02_05 = (rank((close / (ts_sum((vwap * volume), 250) / ts_sum(volume, 250)))) - rank((close / delay(close, 30))))
      round 2, Rank IC (Y1..Y6) +0.044 +0.051 +0.036 +0.036 +0.044 +0.002, residual IC +0.019 +0.036 +0.017 +0.029 +0.035 -0.001
      mechanism: Disposition-prone A-share retail investors sell stocks trading above their purchase price and hold losers. This selling holds prices below fundamental value for stocks with large unrealized gains, whi
  S3_02_06 = (-(rank(ts_sum((returns > 0.05), 180))) * where((ema(mkt_ret, 30) > 0), 1, -1))
      round 2, Rank IC (Y1..Y6) +0.082 +0.026 +0.027 +0.026 +0.068 +0.053, residual IC +0.047 -0.001 +0.002 +0.005 +0.038 +0.038
      mechanism: Attention-grabbing stocks, those with extreme up days or volume spikes, are bought by retail in hot markets and become overpriced. In falling markets the same stocks are sold hardest by deleveraging r
  S3_02_07 = (-((1 - (ts_corr(returns, mkt_ret, 40) * ts_corr(returns, mkt_ret, 40)))) * sign(ts_sum((returns - mkt_ret), 15)))
      round 2, Rank IC (Y1..Y6) +0.054 +0.005 +0.003 +0.015 +0.018 +0.014, residual IC +0.032 -0.014 -0.016 +0.009 +0.002 +0.011
      mechanism: High idiosyncratic volatility after a run-up attracts retail speculators, and short-sale limits let them overprice it. High idiosyncratic volatility after a fall reflects forced selling and uncertaint
  S3_03_08 = (rank((vwap / ts_max(high, 180))) - rank(ts_sum((limit_up + (returns > 0.05)), 40)))
      round 3, Rank IC (Y1..Y6) +0.057 +0.067 +0.040 +0.002 +0.025 +0.024, residual IC +0.031 +0.051 +0.039 -0.006 +0.013 +0.012
      mechanism: A stock near its 52-week high that got there quietly, on normal volume and without lottery days, is being accumulated by informed institutions, and anchoring traders underreact to it. A stock near its
  S3_03_09 = (rank((vwap / ts_max(high, 180))) - rank((ts_mean(volume, 20) / ema(volume, 250))))
      round 3, Rank IC (Y1..Y6) +0.045 +0.050 +0.039 +0.018 +0.043 +0.007, residual IC +0.021 +0.032 +0.039 +0.012 +0.038 -0.001
      mechanism: A stock near its 52-week high that got there quietly, on normal volume and without lottery days, is being accumulated by informed institutions, and anchoring traders underreact to it. A stock near its
  S3_03_10 = (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))
      round 3, Rank IC (Y1..Y6) +0.067 +0.007 +0.020 +0.025 +0.011 +0.027, residual IC +0.056 +0.000 +0.016 +0.018 -0.001 +0.024
      mechanism: Stocks that move with the market and the cap-weighted index are held and traded by institutions and index funds, and their prices are set by fundamentals and macro news. Stocks driven by idiosyncratic
  S3_03_11 = log(age)
      round 3, Rank IC (Y1..Y6) +0.030 +0.037 +0.017 +0.009 +0.002 +0.011, residual IC +0.026 +0.035 +0.014 +0.004 -0.004 +0.007
      mechanism: Recently listed stocks that enter the CSI 300 carry IPO-era retail enthusiasm, little analyst coverage and a free float that grows as lock-up shares unlock. Expanding supply and fading attention push 
  S3_03_12 = -(ts_sum((limit_up * (volume / ts_median(dollar_volume, 120))), 90))
      round 3, Rank IC (Y1..Y6) +0.059 +0.029 +0.025 +0.014 +0.011 +0.020, residual IC +0.041 +0.016 +0.022 +0.008 -0.008 +0.009
      mechanism: A limit-up close stops price discovery. Unfilled buy orders, exchange 'dragon-tiger' disclosures and retail momentum chasing carry demand into the next sessions. Hot-money traders who caused the limit
  S3_03_13 = delay(ts_sum(where((volume > (3 * ts_mean(volume, 90))), (returns - mkt_ret), 0), 40), 10)
      round 3, Rank IC (Y1..Y6) -0.017 -0.035 -0.025 -0.038 -0.030 -0.020, residual IC -0.001 -0.021 -0.017 -0.027 -0.015 -0.011
      mechanism: News events such as earnings, announcements and policy shocks show up as days of abnormal volume or large overnight gaps. Limited attention and slow institutional processing mean the market underreact
  S3_03_14 = ts_sum(where((volume > (3 * ts_median(volume, 120))), (returns - mkt_ret), 0), 90)
      round 3, Rank IC (Y1..Y6) -0.033 -0.031 -0.016 -0.053 -0.048 -0.024, residual IC -0.010 -0.015 -0.007 -0.040 -0.028 -0.013
      mechanism: News events such as earnings, announcements and policy shocks show up as days of abnormal volume or large overnight gaps. Limited attention and slow institutional processing mean the market underreact
  S3_03_15 = -(ema((limit_up + (returns > 0.07)), 250))
      round 3, Rank IC (Y1..Y6) +0.080 +0.089 +0.044 +0.006 +0.013 +0.032, residual IC +0.057 +0.067 +0.040 +0.001 -0.009 +0.017
      mechanism: A limit-up close stops price discovery. Unfilled buy orders, exchange 'dragon-tiger' disclosures and retail momentum chasing carry demand into the next sessions. Hot-money traders who caused the limit

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.107, Y2 +0.087, Y3 +0.068, Y4 +0.058, Y5 +0.075, Y6 +0.049
    low liquidity                +0.067    high liquidity               +0.070
    low volatility               +0.057    high volatility              +0.058
    low recent return            +0.075    high recent return           +0.056
    after a rising market        +0.082    after a falling market       +0.064

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.012 +0.000 +0.003 -0.007 -0.000 -0.014 | +0.002 | -0.014 | +0.006 | -0.010 | -0.011 | -0.012 | -0.007 | -0.003
    5-day return                                     -0.039 -0.008 +0.011 -0.009 +0.007 -0.006 | -0.001 | -0.016 | +0.006 | -0.010 | -0.011 | -0.009 | -0.003 | -0.013
    20-day return                                    -0.036 +0.021 +0.014 -0.026 +0.021 -0.005 | -0.010 | +0.001 | +0.015 | -0.009 | +0.004 | -0.010 | +0.003 | -0.009
    return from 120 to 20 days ago                   -0.004 +0.046 +0.002 +0.004 +0.066 -0.014 | +0.013 | +0.013 | +0.025 | +0.019 | +0.016 | +0.024 | +0.012 | +0.023
    overnight gap, 20-day mean                       -0.020 -0.003 +0.016 -0.004 +0.009 -0.024 | -0.002 | -0.001 | +0.001 | -0.005 | -0.005 | -0.001 | -0.001 | -0.008
    intraday return, 20-day mean                     -0.025 +0.026 +0.002 -0.026 +0.024 +0.004 | -0.010 | +0.003 | +0.014 | -0.005 | +0.002 | -0.002 | +0.004 | -0.003
    daily range, 20-day mean                         -0.035 +0.017 -0.040 -0.000 +0.041 -0.021 | -0.004 | -0.009 | -0.017 | -0.011 | +0.007 | -0.020 | -0.009 | -0.002
    volatility, 20 days                              -0.025 +0.015 -0.022 +0.003 +0.035 -0.019 | -0.002 | -0.005 | -0.010 | -0.011 | +0.007 | -0.013 | -0.005 | +0.002
    volatility relative to the pool, 20 days         -0.055 +0.019 -0.032 -0.008 +0.034 -0.021 | -0.018 | -0.010 | -0.014 | -0.022 | -0.005 | -0.017 | -0.013 | -0.007
    correlation with the pool, 60 days               +0.041 -0.026 +0.009 +0.020 -0.010 +0.021 | +0.010 | +0.014 | -0.000 | +0.021 | +0.010 | +0.013 | +0.010 | +0.008
    volume / 60-day average volume                   -0.009 +0.013 +0.021 -0.017 -0.004 -0.006 | -0.010 | -0.003 | -0.002 | -0.004 | -0.007 | +0.003 | +0.001 | -0.001
    traded value, 20-day mean (size proxy)           -0.026 +0.027 -0.027 +0.021 +0.036 -0.023 | +0.004 | +0.001 | +0.011 | +0.000 | -0.002 | +0.006 | -0.002 | +0.005
    close location in the day's range, 10-day mean   -0.011 +0.024 +0.002 -0.006 +0.018 -0.024 | +0.003 | -0.009 | +0.012 | -0.008 | +0.004 | -0.000 | +0.006 | -0.006
    distance to the 250-day high                     -0.014 +0.054 +0.011 -0.002 +0.048 -0.018 | +0.004 | +0.010 | +0.022 | +0.010 | +0.009 | +0.029 | +0.015 | +0.011
    limit-up closes, 60 days                         -0.026 -0.012 -0.015 -0.002 +0.011 +0.007 | +0.000 | +0.000 | -0.001 | -0.010 | +0.001 | -0.013 | -0.012 | +0.001
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 3: 8 accepted of 30; model Rank IC by year after retraining: +0.1073 +0.0874 +0.0682 +0.0577 +0.0752 +0.0489
  H1: A limit-up close stops price discovery. Unfilled buy orders, exchange 'dragon-tiger' disclosures and retail momentum chasing carry demand into the next sessions. Hot-money traders who caused the limit move sell into that
     unstable     -(((ts_sum(limit_up, 120) + 1) * rank((close / ts_min(low, 60)))))
                  Rank IC +0.067 -0.002 -0.002 +0.015 -0.023 +0.031 | residual IC +0.041 -0.026 -0.012 +0.010 -0.046 +0.023
     accepted     -(ts_sum((limit_up * (volume / ts_mean(volume, 60))), 60))
                  Rank IC +0.054 +0.032 +0.023 +0.015 +0.018 +0.009 | residual IC +0.033 +0.018 +0.020 +0.008 -0.004 -0.002  (tuned to -(ts_sum((limit_up * (volume / ts_median(dollar_volume, 120))), 90)))
     accepted     -(decay_linear((limit_up + (returns > 0.07)), 40))
                  Rank IC +0.062 +0.025 +0.030 +0.005 +0.002 +0.031 | residual IC +0.037 +0.007 +0.024 -0.002 -0.023 +0.018  (tuned to -(ema((limit_up + (returns > 0.07)), 250)))
  H2: Medium-term momentum comes from slow diffusion of information, but it crashes when the market rebounds after a long decline, as beaten-down high-beta losers snap back when short-term capital returns. Momentum built from 
     unstable     (rank((delay(close, 20) / delay(close, 120))) * where((ts_sum(mkt_ret, 250) > 0), 1, -1))
                  Rank IC -0.010 +0.041 +0.000 -0.011 +0.046 -0.008 | residual IC -0.007 +0.033 +0.003 -0.009 +0.052 -0.015
     unstable     (rank((close / ts_max(high, 252))) * where((ts_std(mkt_ret, 60) < ts_std(mkt_ret, 250)), 1, -1))
                  Rank IC +0.009 +0.075 -0.019 -0.019 +0.034 +0.006 | residual IC -0.006 +0.078 -0.017 -0.017 +0.033 +0.004
     unstable     delay(ts_mean(((returns - mkt_ret) > 0), 100), 20)
                  Rank IC +0.018 +0.056 +0.018 +0.027 +0.071 +0.000 | residual IC +0.006 +0.051 +0.002 +0.019 +0.070 -0.009
  H3: Stocks that move with the market and the cap-weighted index are held and traded by institutions and index funds, and their prices are set by fundamentals and macro news. Stocks driven by idiosyncratic moves are retail-do
     unstable     (rank(ts_corr(returns, mkt_ret, 120)) - rank(ts_std((returns - mkt_ret), 60)))
                  Rank IC +0.057 -0.018 +0.021 +0.003 -0.015 +0.027 | residual IC +0.053 -0.029 +0.029 +0.005 -0.028 +0.020
     unstable     (ts_corr(returns, index_ret, 120) - ts_corr(returns, mkt_ret, 120))
                  Rank IC +0.038 +0.073 +0.028 +0.044 +0.051 -0.017 | residual IC +0.029 +0.058 +0.021 +0.030 +0.031 -0.028
     accepted     (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))
                  Rank IC +0.067 +0.007 +0.020 +0.025 +0.011 +0.027 | residual IC +0.056 +0.000 +0.016 +0.018 -0.001 +0.024
  H4: Lottery-seeking retail investors chase stocks whose volatility comes as upside bursts, especially when the volatility has just expanded during a run-up. Short-sale constraints let that demand overprice them until the bur
     redundant    -((ts_std(max((returns - mkt_ret), 0), 20) - ts_std(min((returns - mkt_ret), 0), 20)))
                  Rank IC +0.076 +0.017 +0.016 +0.027 +0.014 +0.013 | residual IC +0.041 -0.006 -0.004 +0.013 -0.016 -0.001  [|corr| 0.70 with the cluster of ROC10, ROC20, ROC30, MA20]
     unstable     (-(rank((ts_std(returns, 10) / ts_std(returns, 120)))) * where((ts_sum((returns - mkt_ret), 20) > 0), 1, 0.3))
                  Rank IC +0.010 -0.017 -0.018 +0.012 +0.015 -0.001 | residual IC -0.005 -0.027 -0.021 +0.010 +0.004 -0.003
     unstable     -((rank(ts_std((returns - mkt_ret), 20)) + rank((close / ts_min(close, 60)))))
                  Rank IC +0.090 +0.000 +0.014 +0.016 -0.019 +0.039 | residual IC +0.060 -0.027 +0.010 +0.013 -0.043 +0.029
  H5: In liquid large caps, short-term price pressure during market sell-offs comes from ETF redemptions, margin deleveraging and program selling, not from information. Liquidity providers absorb it and are paid as prices reve
     redundant    (-(rank((close / (ts_sum((vwap * volume), 5) / ts_sum(volume, 5))))) * where((ts_sum(mkt_ret, 5) < 0), 1, 0.3))
                  Rank IC +0.048 +0.018 +0.019 +0.015 +0.008 +0.017 | residual IC +0.038 +0.005 +0.000 +0.005 -0.012 +0.010  [|corr| 0.89 with the cluster of ROC5, MA5, MA10, BETA5]
     redundant    (-(rank((ts_sum((returns - mkt_ret), 5) / ts_std(returns, 20)))) * where((ts_mean(mkt_breadth, 5) < 0.5), 1, 0))
                  Rank IC +0.047 +0.012 +0.032 +0.027 +0.000 +0.011 | residual IC +0.032 +0.002 +0.013 +0.010 -0.021 +0.001  [|corr| 0.71 with the cluster of ROC5, MA5, MA10, BETA5]
     unstable     (-(ts_sum(min((returns - mkt_ret), 0), 5)) * rank(ts_mean(dollar_volume, 60)))
                  Rank IC -0.031 +0.016 -0.009 +0.028 +0.027 -0.007 | residual IC -0.028 +0.018 -0.020 +0.022 +0.028 -0.009
  H6: A stock near its 52-week high that got there quietly, on normal volume and without lottery days, is being accumulated by informed institutions, and anchoring traders underreact to it. A stock near its high after a volume
     accepted     (rank((close / ts_max(high, 252))) - rank((ts_mean(volume, 20) / ts_mean(volume, 250))))
                  Rank IC +0.030 +0.050 +0.035 +0.019 +0.048 +0.002 | residual IC +0.003 +0.033 +0.033 +0.013 +0.042 -0.005  (tuned to (rank((vwap / ts_max(high, 180))) - rank((ts_mean(volume, 20) / ema(volume, 250)))))
     accepted     (rank((close / ts_max(high, 252))) - rank(ts_sum((limit_up + (returns > 0.05)), 60)))
                  Rank IC +0.044 +0.073 +0.037 +0.003 +0.030 +0.011 | residual IC +0.017 +0.056 +0.037 -0.004 +0.017 +0.000  (tuned to (rank((vwap / ts_max(high, 180))) - rank(ts_sum((limit_up + (returns > 0.05)), 40))))
     unstable     rank((ts_min(low, 20) / ts_max(high, 252)))
                  Rank IC +0.027 +0.080 +0.022 +0.022 +0.052 -0.003 | residual IC +0.005 +0.063 +0.015 +0.010 +0.038 -0.014
  H7: News events such as earnings, announcements and policy shocks show up as days of abnormal volume or large overnight gaps. Limited attention and slow institutional processing mean the market underreacts to the information
     accepted     ts_sum(where((volume > (3 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)
                  Rank IC -0.028 -0.032 -0.013 -0.044 -0.041 -0.007 | residual IC -0.001 -0.012 -0.002 -0.031 -0.023 +0.004  (tuned to ts_sum(where((volume > (3 * ts_median(volume, 120))), (returns - mkt_ret), 0), 90))
     unstable     ts_sum(where((abs(((open / delay(close, 1)) - 1)) > 0.04), ((open / delay(close, 1)) - 1), 0), 60)
                  Rank IC -0.009 -0.016 -0.001 +0.006 -0.017 -0.013 | residual IC -0.004 -0.011 +0.009 +0.008 -0.013 -0.011
     accepted     delay(ts_sum(where((volume > (3 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 40), 5)
                  Rank IC -0.027 -0.027 -0.021 -0.045 -0.022 -0.017 | residual IC -0.002 -0.009 -0.011 -0.032 -0.005 -0.008  (tuned to delay(ts_sum(where((volume > (3 * ts_mean(volume, 90))), (returns - mkt_ret), 0), 40), 10))
  H8: Rallies driven by informed buying make new highs on rising volume, while rallies driven by thin retail demand make new highs on shrinking volume and fade. Where the excess return was earned, on high-volume or low-volume 
     unstable     -(ts_sum(((close >= ts_max(close, 20)) * (volume < ts_mean(volume, 20))), 20))
                  Rank IC +0.008 -0.034 -0.001 -0.008 -0.025 +0.006 | residual IC +0.021 -0.030 +0.002 +0.000 -0.028 +0.007
     unstable     (ts_sum(((close >= ts_max(close, 20)) * (volume > (1.5 * ts_mean(volume, 20)))), 20) - ts_sum(((close >= ts_max(close, 20)) * (volume < ts_mean(volume, 20))), 20))
                  Rank IC -0.028 -0.028 -0.008 -0.043 -0.053 +0.003 | residual IC -0.002 -0.003 +0.006 -0.030 -0.030 +0.014
     unstable     (rank((ts_sum(((returns - mkt_ret) * volume), 10) / ts_sum(volume, 10))) - rank(ts_sum((returns - mkt_ret), 10)))
                  Rank IC -0.035 -0.022 -0.029 -0.000 -0.015 +0.008 | residual IC -0.018 -0.012 -0.022 +0.010 -0.006 +0.014
  H9: Investors dislike losses in market crashes and must be paid to hold stocks with high downside beta. Lottery-seeking retail investors overpay for stocks with high upside beta and positive coskewness, which pay off in mark
     unstable     ((ts_cov((returns * (mkt_ret < 0)), (mkt_ret * (mkt_ret < 0)), 120) - ts_cov((returns * (mkt_ret > 0)), (mkt_ret * (mkt_ret > 0)), 120)) / (ts_std(mkt_ret, 120) * ts_std(mkt_ret, 120)))
                  Rank IC -0.008 -0.021 -0.009 -0.032 +0.013 +0.018 | residual IC -0.004 -0.015 -0.010 -0.029 +0.007 +0.011
     unstable     -(ts_corr(returns, (mkt_ret * mkt_ret), 120))
                  Rank IC -0.005 -0.013 +0.002 -0.043 +0.007 -0.006 | residual IC +0.002 -0.004 +0.007 -0.037 -0.002 -0.014
     unstable     (rank(ts_corr((returns * (mkt_ret < 0)), (mkt_ret * (mkt_ret < 0)), 120)) - rank(ts_corr((returns * (mkt_ret > 0)), (mkt_ret * (mkt_ret > 0)), 120)))
                  Rank IC -0.011 +0.004 -0.009 -0.026 +0.004 -0.007 | residual IC -0.004 +0.014 -0.003 -0.023 -0.003 -0.012
  H10: Recently listed stocks that enter the CSI 300 carry IPO-era retail enthusiasm, little analyst coverage and a free float that grows as lock-up shares unlock. Expanding supply and fading attention push them below the pool 
     accepted     log(age)
                  Rank IC +0.030 +0.037 +0.017 +0.009 +0.002 +0.011 | residual IC +0.026 +0.035 +0.014 +0.004 -0.004 +0.007
     unstable     (-((age < 750)) * rank((close / ts_min(low, 250))))
                  Rank IC +0.006 -0.004 -0.004 +0.012 +0.004 +0.018 | residual IC +0.003 -0.011 -0.003 +0.011 +0.003 +0.017
     unstable     min(age, 1000)
                  Rank IC +0.018 +0.025 +0.002 -0.000 +0.011 +0.011 | residual IC +0.013 +0.023 -0.003 -0.004 +0.007 +0.006

== Earlier hypotheses (round: accepted / formulas, mechanism) ==
  R1.H1: 0/3  Investors anchor on the 52-week high and are reluctant to bid a stock through it, so good news for stocks near their high is absorbed slowly
  R1.H2: 0/3  Medium-term information (earnings revisions, industry trends) diffuses slowly because investors underreact to gradual news; the last month i
  R1.H3: 0/3  Retail investors in A-shares prefer lottery-like stocks with extreme up days and positive skew; their demand overprices these stocks, especi
  R1.H4: 1/3  In rising markets retail leverage and benchmark-hugging institutions bid up high-beta, high-volatility stocks beyond fair value; in falling 
  R1.H5: 0/3  Market-wide news reaches less-followed stocks with a delay because attention and arbitrage capital are limited; stocks that respond to the m
  R1.H6: 0/3  Retail orders concentrate at the open and push overnight prices, while institutions trade during the day and lean against them (tug of war).
  R1.H7: 0/3  When a stock's liquidity deteriorates, holders demand a higher return and the price falls on the shock, then earns a premium afterward; unst
  R1.H8: 0/3  Late-session buying by retail and window dressing pushes the close above the day's average traded price; this temporary pressure reverses ov
  R1.H9: 1/3  Wide intraday ranges signal disagreement; with short-sale constraints the optimists set the price, so dispersed-opinion stocks are overprice
  R1.H10: 0/3  Style rotation between large index heavyweights and the equal-weighted pool is driven by slow institutional flows (fund inflows, northbound 
  R2.H1: 0/3  Slow-moving information such as earnings revisions and industry trends reaches calm, low-idiosyncratic-risk stocks gradually. Few traders lo
  R2.H2: 1/3  Short-term liquidity sellers, such as retail profit-taking and margin calls, push medium-term winners down for a few days. Informed medium-t
  R2.H3: 0/3  In liquid large caps, short-term price pressure comes from flows such as fund redemptions, ETF and margin deleveraging and program selling, 
  R2.H4: 0/3  Price moves on low volume carry no news. They come from small liquidity demands in thin order books and revert. Moves on heavy volume more o
  R2.H5: 0/3  Stocks that hold up on market down days have strong holders, such as institutions and insiders with good private information, who refuse to 
  R2.H6: 1/3  Attention-grabbing stocks, those with extreme up days or volume spikes, are bought by retail in hot markets and become overpriced. In fallin
  R2.H7: 1/3  High idiosyncratic volatility after a run-up attracts retail speculators, and short-sale limits let them overprice it. High idiosyncratic vo
  R2.H8: 1/3  Disposition-prone A-share retail investors sell stocks trading above their purchase price and hold losers. This selling holds prices below f
  R2.H9: 0/3  Long lower shadows show that buyers absorbed intraday selling, often institutions defending a price. Long upper shadows show trapped holders
  R2.H10: 1/3  When the market falls or volatility jumps, mutual-fund redemptions and margin calls force selling of small, illiquid names, while capital mo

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