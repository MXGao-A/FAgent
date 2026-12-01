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
  S3_04_16 = -(rank((delay(close, 30) / delay(vwap, 250))))
      round 4, Rank IC (Y1..Y6) -0.006 -0.065 -0.023 -0.027 -0.069 -0.003, residual IC +0.027 -0.048 +0.003 -0.016 -0.065 +0.005
      mechanism: A-share retail investors extrapolate year-long trends and overreact. Gains from 6 to 12 months ago are therefore overpriced, and the overpricing unwinds as supply from earlier buyers who break even co
  S3_05_17 = ts_corr(log(dollar_volume), delay(log(volume), 1), 40)
      round 5, Rank IC (Y1..Y6) -0.061 -0.056 -0.019 -0.061 -0.063 -0.005, residual IC -0.029 -0.029 -0.008 -0.048 -0.052 +0.009
      mechanism: Institutions split large orders over many days, so their trading shows up as persistent, autocorrelated volume, and this order flow carries information that prices absorb slowly. Retail trading arrive
  S3_05_18 = -((ts_std(ts_std(returns, 5), 90) / ts_mean(ts_std(returns, 5), 120)))
      round 5, Rank IC (Y1..Y6) +0.035 +0.043 +0.016 +0.039 +0.030 +0.004, residual IC +0.029 +0.022 -0.004 +0.028 +0.025 -0.008
      mechanism: Stocks whose volatility swings between calm and turbulent stretches attract speculators who trade the bursts. These speculators prefer the lottery-like payoff, and short-sale limits keep arbitrageurs 
  S3_05_19 = -(ts_sum(where(((high / delay(vwap, 1)) > 1.095), ((high - close) / delay(close, 3)), 0), 120))
      round 5, Rank IC (Y1..Y6) +0.054 +0.032 +0.037 +0.019 +0.010 +0.028, residual IC +0.029 +0.006 +0.033 +0.007 -0.013 +0.015
      mechanism: When a stock touches its upper limit intraday but fails to close there (the board breaks), hot-money traders who drove it up are unloading into retail orders queued at the limit. The failure shows tha
  S3_05_20 = -(ts_sum((((high / delay(vwap, 1)) > 1.095) * (1 - limit_up)), 20))
      round 5, Rank IC (Y1..Y6) +0.055 +0.017 +0.032 +0.025 +0.022 +0.016, residual IC +0.031 -0.004 +0.025 +0.014 +0.002 +0.002
      mechanism: When a stock touches its upper limit intraday but fails to close there (the board breaks), hot-money traders who drove it up are unloading into retail orders queued at the limit. The failure shows tha

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.115, Y2 +0.088, Y3 +0.064, Y4 +0.063, Y5 +0.083, Y6 +0.057
    low liquidity                +0.070    high liquidity               +0.075
    low volatility               +0.069    high volatility              +0.062
    low recent return            +0.076    high recent return           +0.062
    after a rising market        +0.085    after a falling market       +0.070

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.010 -0.002 -0.000 -0.007 -0.001 -0.013 | +0.001 | -0.013 | +0.006 | -0.011 | -0.011 | -0.013 | -0.007 | -0.004
    5-day return                                     -0.043 -0.009 +0.005 -0.009 +0.009 -0.004 | -0.004 | -0.016 | +0.005 | -0.010 | -0.011 | -0.010 | -0.003 | -0.015
    20-day return                                    -0.037 +0.017 +0.010 -0.025 +0.023 +0.001 | -0.011 | +0.002 | +0.013 | -0.009 | +0.003 | -0.008 | +0.004 | -0.010
    return from 120 to 20 days ago                   -0.007 +0.045 -0.002 -0.001 +0.067 -0.011 | +0.014 | +0.011 | +0.024 | +0.018 | +0.015 | +0.022 | +0.011 | +0.020
    overnight gap, 20-day mean                       -0.019 -0.004 +0.014 -0.004 +0.009 -0.023 | -0.002 | -0.001 | -0.001 | -0.004 | -0.004 | -0.000 | -0.001 | -0.009
    intraday return, 20-day mean                     -0.026 +0.022 -0.001 -0.026 +0.026 +0.009 | -0.011 | +0.003 | +0.012 | -0.005 | +0.001 | -0.001 | +0.005 | -0.005
    daily range, 20-day mean                         -0.029 +0.013 -0.046 -0.002 +0.044 -0.013 | -0.003 | -0.007 | -0.015 | -0.011 | +0.006 | -0.018 | -0.008 | -0.002
    volatility, 20 days                              -0.020 +0.011 -0.028 +0.002 +0.038 -0.011 | -0.001 | -0.003 | -0.008 | -0.010 | +0.007 | -0.012 | -0.004 | +0.002
    volatility relative to the pool, 20 days         -0.053 +0.015 -0.038 -0.009 +0.036 -0.013 | -0.017 | -0.009 | -0.015 | -0.021 | -0.006 | -0.016 | -0.013 | -0.008
    correlation with the pool, 60 days               +0.044 -0.023 +0.011 +0.022 -0.010 +0.018 | +0.010 | +0.015 | +0.002 | +0.023 | +0.010 | +0.014 | +0.010 | +0.011
    volume / 60-day average volume                   -0.011 +0.010 +0.018 -0.019 -0.003 -0.004 | -0.012 | -0.002 | -0.005 | -0.005 | -0.009 | +0.003 | -0.000 | -0.004
    traded value, 20-day mean (size proxy)           -0.026 +0.022 -0.034 +0.018 +0.037 -0.018 | +0.005 | -0.000 | +0.008 | -0.001 | -0.004 | +0.005 | -0.002 | +0.002
    close location in the day's range, 10-day mean   -0.010 +0.022 -0.001 -0.005 +0.018 -0.020 | +0.002 | -0.008 | +0.012 | -0.007 | +0.005 | -0.000 | +0.007 | -0.007
    distance to the 250-day high                     -0.020 +0.051 +0.008 -0.004 +0.047 -0.015 | +0.004 | +0.008 | +0.019 | +0.009 | +0.007 | +0.027 | +0.015 | +0.007
    limit-up closes, 60 days                         -0.023 -0.011 -0.018 -0.002 +0.016 +0.011 | +0.002 | +0.003 | +0.001 | -0.008 | +0.002 | -0.011 | -0.010 | +0.003
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 5: 4 accepted of 30; model Rank IC by year after retraining: +0.1146 +0.0878 +0.0639 +0.0632 +0.0833 +0.0567
  H1: Retail momentum chasers buy into stocks that are outperforming, so trading volume piles up on up days. The buying is impatient and not informed, so the price is pushed above value and reverts once the buying stops. Volum
     unstable     -((ts_sum((sign((returns - mkt_ret)) * volume), 20) / ts_sum(volume, 20)))
                  Rank IC +0.058 -0.000 +0.016 +0.040 +0.000 +0.014 | residual IC +0.031 -0.019 -0.000 +0.028 -0.020 +0.003
     unstable     -(((ts_sum(where((returns > mkt_ret), dollar_volume, 0), 10) / ts_sum(dollar_volume, 10)) - (ts_sum(where((returns > mkt_ret), dollar_volume, 0), 60) / ts_sum(dollar_volume, 60))))
                  Rank IC +0.047 +0.007 +0.005 +0.012 +0.007 -0.006 | residual IC +0.032 +0.000 -0.009 +0.011 +0.001 -0.010
     unstable     (-(rank((ts_sum((sign(returns) * volume), 20) / ts_sum(volume, 20)))) * where((ts_mean(mkt_ret, 20) > 0), 1, -1))
                  Rank IC -0.009 -0.003 -0.056 +0.029 +0.029 +0.007 | residual IC -0.011 -0.009 -0.050 +0.030 +0.018 +0.005
  H2: Stocks whose volatility swings between calm and turbulent stretches attract speculators who trade the bursts. These speculators prefer the lottery-like payoff, and short-sale limits keep arbitrageurs from correcting the 
     accepted     -((ts_std(ts_std(returns, 5), 60) / ts_mean(ts_std(returns, 5), 60)))
                  Rank IC +0.023 +0.041 +0.006 +0.027 +0.041 +0.002 | residual IC +0.010 +0.023 -0.011 +0.024 +0.043 -0.012  (tuned to -((ts_std(ts_std(returns, 5), 90) / ts_mean(ts_std(returns, 5), 120))))
     unstable     -((ts_std(((high - low) / vwap), 60) / ts_mean(((high - low) / vwap), 60)))
                  Rank IC +0.029 +0.066 +0.009 +0.055 +0.063 -0.000 | residual IC +0.012 +0.041 -0.010 +0.042 +0.053 -0.016
     unstable     (-(rank((ts_std(ts_std(returns, 5), 120) / ts_mean(ts_std(returns, 5), 120)))) * where((ts_mean(mkt_ret, 15) > 0), 1, -1))
                  Rank IC -0.049 +0.006 -0.041 -0.007 -0.019 -0.015 | residual IC -0.039 -0.002 -0.026 -0.001 -0.003 -0.012
  H3: Index funds, northbound money and state support buying move the cap-weighted heavyweights against the equal-weighted pool for days at a time. The price pressure lands on every stock that is exposed to this large-cap tilt
     unstable     -((ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 60) * sign(ts_sum((index_ret - mkt_ret), 5))))
                  Rank IC +0.056 -0.001 +0.011 -0.036 -0.000 +0.022 | residual IC +0.032 -0.008 +0.006 -0.026 +0.001 +0.012
     unstable     -(((ts_cov((returns - mkt_ret), (index_ret - mkt_ret), 120) / (ts_std((index_ret - mkt_ret), 120) * ts_std((index_ret - mkt_ret), 120))) * sign(ts_sum((index_ret - mkt_ret), 10))))
                  Rank IC +0.101 -0.011 +0.026 -0.048 +0.030 -0.013 | residual IC +0.065 -0.015 +0.023 -0.041 +0.022 -0.014
     unstable     (-(rank(ts_corr(returns, (index_ret - mkt_ret), 120))) * where((ts_sum((index_ret - mkt_ret), 20) > 0), 1, -1))
                  Rank IC +0.049 -0.002 -0.005 -0.013 +0.010 -0.001 | residual IC +0.039 -0.001 -0.007 -0.018 +0.007 -0.005
  H4: Liquidity providers absorb weekly order imbalances and demand a premium in proportion to how unusual the move is for that stock, not to its raw size. A 5% week is noise for a volatile stock but a large shock for a calm, 
     redundant    -((ts_sum((returns - mkt_ret), 5) / ts_std((returns - mkt_ret), 60)))
                  Rank IC +0.064 +0.021 +0.013 +0.021 +0.012 +0.021 | residual IC +0.042 +0.006 -0.009 +0.009 -0.006 +0.006  [|corr| 0.89 with the cluster of ROC5, MA5, MA10, BETA5]
     unstable     -(((rank((ts_sum((returns - mkt_ret), 5) / ts_std((returns - mkt_ret), 60))) - 0.5) * rank(ts_corr(returns, mkt_ret, 60))))
                  Rank IC +0.034 -0.028 -0.004 +0.019 -0.005 +0.025 | residual IC +0.040 -0.025 +0.001 +0.023 -0.012 +0.020
     unstable     -(((rank((ts_sum((returns - mkt_ret), 10) / ts_std((returns - mkt_ret), 120))) - 0.5) * rank(ts_mean(dollar_volume, 20))))
                  Rank IC -0.035 +0.015 -0.011 +0.017 +0.016 -0.021 | residual IC -0.023 +0.024 -0.024 +0.013 +0.021 -0.021
  H5: In stocks dominated by attention-driven retail traders, volume surges every time the price moves sharply, because big moves get noticed and pull in buyers. These buyers push prices above value, and short-sale limits slow
     unstable     -(ts_corr(abs(returns), log(volume), 60))
                  Rank IC -0.004 -0.016 -0.010 -0.019 +0.007 +0.002 | residual IC -0.015 -0.027 -0.007 -0.017 +0.007 -0.004
     unstable     -(ts_corr(abs((returns - mkt_ret)), log(dollar_volume), 120))
                  Rank IC +0.015 -0.003 +0.000 -0.005 +0.015 +0.016 | residual IC +0.006 -0.013 -0.005 -0.008 +0.001 +0.011
     unstable     (-(rank(ts_corr(abs(returns), log(volume), 60))) * where((ema(mkt_ret, 30) > 0), 1, -1))
                  Rank IC -0.004 -0.008 +0.002 +0.009 -0.006 +0.012 | residual IC -0.005 -0.015 -0.003 +0.006 -0.006 +0.012
  H6: Broad rallies, where most stocks rise together, are driven by retail inflows and margin buying that lift whatever retail holds. Rallies carried by a few heavyweights are institutional. Stocks that outperform on high-brea
     unstable     -((ts_corr((returns - mkt_ret), mkt_breadth, 60) * sign((ts_mean(mkt_breadth, 5) - 0.5))))
                  Rank IC +0.048 -0.017 +0.027 +0.030 +0.021 +0.031 | residual IC +0.034 -0.022 +0.009 +0.015 +0.017 +0.025
     unstable     (-(rank(ts_corr((returns - mkt_ret), mkt_breadth, 120))) * where((ts_mean(mkt_breadth, 10) > 0.5), 1, -1))
                  Rank IC +0.030 -0.068 +0.018 +0.030 +0.034 +0.037 | residual IC +0.011 -0.060 +0.001 +0.019 +0.034 +0.034
     unstable     -((ts_corr((returns - mkt_ret), mkt_breadth, 20) - ts_corr((returns - mkt_ret), mkt_breadth, 120)))
                  Rank IC -0.053 +0.007 -0.024 +0.002 -0.014 -0.016 | residual IC -0.048 +0.006 -0.020 +0.003 -0.009 -0.011
  H7: When a stock touches its upper limit intraday but fails to close there (the board breaks), hot-money traders who drove it up are unloading into retail orders queued at the limit. The failure shows that supply overwhelmed
     accepted     -(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))
                  Rank IC +0.040 +0.038 +0.021 +0.015 +0.012 +0.025 | residual IC +0.017 +0.014 +0.014 +0.005 -0.009 +0.012  (tuned to -(ts_sum((((high / delay(vwap, 1)) > 1.095) * (1 - limit_up)), 20)))
     accepted     -(ts_sum(where(((high / delay(close, 1)) > 1.095), ((high - close) / delay(close, 1)), 0), 60))
                  Rank IC +0.041 +0.037 +0.022 +0.015 +0.016 +0.021 | residual IC +0.018 +0.013 +0.015 +0.005 -0.006 +0.010  (tuned to -(ts_sum(where(((high / delay(vwap, 1)) > 1.095), ((high - close) / delay(close, 3)), 0), 120)))
     unstable     ts_sum((((low / delay(close, 1)) < 0.905) * (1 - limit_down)), 60)
                  Rank IC -0.008 -0.021 -0.007 -0.004 -0.009 -0.012 | residual IC +0.003 -0.012 -0.011 -0.000 -0.007 -0.013
  H8: Investors pay up for stocks that gain when the market makes big moves in either direction (positive coskewness), because these hedge extreme market states and offer lottery-like payoffs at the index level. A-share retail
     unstable     -(ts_corr((returns - mkt_ret), (mkt_ret * mkt_ret), 120))
                  Rank IC -0.016 -0.012 -0.008 -0.037 +0.026 +0.002 | residual IC +0.002 +0.000 -0.005 -0.038 +0.026 -0.009
     unstable     -(ts_corr((returns - mkt_ret), abs(mkt_ret), 250))
                  Rank IC -0.029 -0.003 -0.013 -0.037 +0.021 -0.030 | residual IC -0.004 +0.009 -0.011 -0.036 +0.021 -0.037
     unstable     (-(rank(ts_corr((returns - mkt_ret), abs(mkt_ret), 120))) * where((ts_std(mkt_ret, 20) < ts_std(mkt_ret, 120)), 1, -1))
                  Rank IC -0.040 -0.037 -0.083 -0.052 +0.045 +0.010 | residual IC -0.027 -0.024 -0.076 -0.040 +0.039 +0.010
  H9: Institutions split large orders over many days, so their trading shows up as persistent, autocorrelated volume, and this order flow carries information that prices absorb slowly. Retail trading arrives in one-off bursts 
     accepted     ts_corr(log(volume), delay(log(volume), 1), 60)
                  Rank IC -0.058 -0.050 -0.026 -0.041 -0.057 -0.001 | residual IC -0.029 -0.025 -0.016 -0.033 -0.047 +0.015  (tuned to ts_corr(log(dollar_volume), delay(log(volume), 1), 40))
     unstable     ts_corr(log(dollar_volume), delay(log(dollar_volume), 5), 120)
                  Rank IC -0.017 -0.022 -0.009 -0.025 -0.025 +0.007 | residual IC -0.002 -0.004 -0.007 -0.017 -0.012 +0.017
     unstable     (ts_corr(log(volume), delay(log(volume), 1), 60) * sign(ts_sum((returns - mkt_ret), 20)))
                  Rank IC -0.060 +0.004 -0.003 -0.036 -0.006 -0.007 | residual IC -0.035 +0.019 +0.013 -0.025 +0.012 +0.005
  H10: When a stock's volatility expands far above its own normal level, its moves get noticed, speculators arrive, and their demand pushes the price above value. When volatility contracts far below normal, speculators leave, a
     unstable     -((ts_std(returns, 10) / ts_std(returns, 250)))
                  Rank IC +0.018 -0.028 -0.019 +0.019 +0.012 +0.008 | residual IC +0.002 -0.038 -0.018 +0.017 +0.003 +0.004
     unstable     -((ts_mean(((high - low) / vwap), 10) / ts_mean(((high - low) / vwap), 250)))
                  Rank IC +0.026 -0.020 -0.019 +0.019 +0.012 +0.001 | residual IC +0.009 -0.036 -0.020 +0.014 +0.002 -0.003
     unstable     (-(rank((ts_std(returns, 20) / ts_std(returns, 250)))) * where((ts_mean(mkt_ret, 20) > 0), 1, -1))
                  Rank IC +0.028 +0.004 -0.021 +0.016 +0.012 +0.007 | residual IC +0.007 -0.009 -0.025 +0.010 -0.003 -0.006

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
  R3.H1: 2/3  A limit-up close stops price discovery. Unfilled buy orders, exchange 'dragon-tiger' disclosures and retail momentum chasing carry demand in
  R3.H2: 0/3  Medium-term momentum comes from slow diffusion of information, but it crashes when the market rebounds after a long decline, as beaten-down 
  R3.H3: 1/3  Stocks that move with the market and the cap-weighted index are held and traded by institutions and index funds, and their prices are set by
  R3.H4: 0/3  Lottery-seeking retail investors chase stocks whose volatility comes as upside bursts, especially when the volatility has just expanded duri
  R3.H5: 0/3  In liquid large caps, short-term price pressure during market sell-offs comes from ETF redemptions, margin deleveraging and program selling,
  R3.H6: 2/3  A stock near its 52-week high that got there quietly, on normal volume and without lottery days, is being accumulated by informed institutio
  R3.H7: 2/3  News events such as earnings, announcements and policy shocks show up as days of abnormal volume or large overnight gaps. Limited attention 
  R3.H8: 0/3  Rallies driven by informed buying make new highs on rising volume, while rallies driven by thin retail demand make new highs on shrinking vo
  R3.H9: 0/3  Investors dislike losses in market crashes and must be paid to hold stocks with high downside beta. Lottery-seeking retail investors overpay
  R3.H10: 1/3  Recently listed stocks that enter the CSI 300 carry IPO-era retail enthusiasm, little analyst coverage and a free float that grows as lock-u
  R4.H1: 0/3  Mutual funds herd into the same large, liquid names, and because they report quarterly and rebalance slowly, their flows into past winners p
  R4.H2: 0/3  Information that arrives in many small pieces draws little attention, so prices underreact and drift (frog in the pan). Momentum that comes 
  R4.H3: 1/3  A-share retail investors extrapolate year-long trends and overreact. Gains from 6 to 12 months ago are therefore overpriced, and the overpri
  R4.H4: 0/3  In market-wide sell-offs, margin calls and fund redemptions force holders to dump stocks down to the price limit regardless of fundamentals.
  R4.H5: 0/3  Stock-specific flows recur each year at the same time: annual and interim report seasons, dividend and placement schedules, fiscal-year reba
  R4.H6: 0/3  Retail buyers act on news at the opening call auction. Informed holders use the high open to sell, so the stock gaps up and then closes belo
  R4.H7: 0/3  A stock that drifts toward its yearly low on thin volume still has trapped holders waiting to sell, so its decline continues. A stock that r
  R4.H8: 0/3  In some stocks prices adjust slowly because they are lightly followed and get stale institutional orders, so returns continue. In others, li
  R4.H9: 0/3  Retail attention moves between stocks, and a rising share of the market's turnover means new retail buyers are arriving. They push the price
  R4.H10: 0/3  When the market is calm, speculative retail money has no index-wide swings to trade and moves into stocks with high idiosyncratic volatility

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

== Your task (round 6) ==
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