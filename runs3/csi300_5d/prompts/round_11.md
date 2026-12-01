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
  S3_06_21 = (rank((ts_mean(volume, 20) / ema(volume, 120))) - rank((ts_std(returns, 20) / ts_std(returns, 250))))
      round 6, Rank IC (Y1..Y6) -0.012 -0.018 -0.047 -0.011 -0.020 -0.013, residual IC -0.005 -0.007 -0.046 -0.008 -0.019 -0.009
      mechanism: Heavy volume with little price movement means a large patient trader is absorbing the other side: an institution accumulating or distributing through limit orders. The price impact is withheld, so the
  S3_07_22 = ts_sum(where((volume < ts_median(volume, 90)), (returns - mkt_ret), 0), 120)
      round 7, Rank IC (Y1..Y6) +0.041 +0.068 +0.039 +0.004 +0.047 +0.009, residual IC +0.017 +0.054 +0.027 -0.008 +0.037 +0.001
      mechanism: Gains made on falling or ordinary turnover come from patient informed buyers and have not yet drawn the crowd, so they continue. Gains made on rising turnover have already pulled in retail momentum tr
  S3_07_23 = (rank((delay(close, 30) / delay(close, 120))) - rank((close / delay(close, 60))))
      round 7, Rank IC (Y1..Y6) +0.052 +0.022 +0.020 +0.020 +0.038 +0.038, residual IC +0.020 -0.004 -0.005 +0.007 +0.014 +0.020
      mechanism: Retail investors extrapolate accelerating price paths: a stock whose gains are concentrated in the latest weeks attracts trend-chasing buyers who overpay, while a stock whose gains came earlier and ha
  S3_07_24 = -(ts_skew((returns - mkt_ret), 120))
      round 7, Rank IC (Y1..Y6) +0.020 +0.019 +0.007 +0.035 +0.033 +0.013, residual IC +0.001 +0.000 -0.008 +0.023 +0.018 -0.001
      mechanism: Retail investors pay for right-skewed, lottery-like payoffs, and short-sale limits stop arbitrageurs from correcting the overpricing. The model sees volatility and limit-ups but not the asymmetry of t
  S3_08_25 = -(ts_mean(suspended, 90))
      round 8, Rank IC (Y1..Y6) +0.037 +0.026 +0.034 +0.008 +0.012 +0.008, residual IC +0.035 +0.019 +0.032 +0.006 +0.007 +0.010
      mechanism: Long trading halts in A-shares come with restructurings, asset injections or governance trouble. On resumption, retail traders chase the catch-up move while holders who were locked in sell, and the st
  S3_08_26 = (-(rank(ts_max((returns - mkt_ret), 20))) * (1 - rank(ts_mean(dollar_volume, 60))))
      round 8, Rank IC (Y1..Y6) +0.085 +0.013 +0.024 +0.022 +0.005 +0.029, residual IC +0.050 -0.013 +0.020 +0.014 -0.025 +0.007
      mechanism: Short-sale constraints and trading costs stop arbitrageurs from correcting overpriced lottery-like stocks, and the constraint binds hardest in the least liquid names. So high idiosyncratic volatility 
  S3_09_27 = delay(ts_mean(rank((returns - mkt_ret)), 120), 20)
      round 9, Rank IC (Y1..Y6) +0.042 +0.063 +0.032 +0.035 +0.062 +0.013, residual IC +0.018 +0.046 +0.007 +0.021 +0.056 +0.002
      mechanism: The firm-specific part of a stock's medium-term return comes from slow diffusion of fundamental news that institutions trade gradually, so it continues; the raw medium-term return also carries a marke
  S3_09_28 = -(ts_std(log((volume / delay(dollar_volume, 10))), 90))
      round 9, Rank IC (Y1..Y6) +0.037 +0.064 +0.027 +0.039 +0.052 +0.016, residual IC +0.003 +0.036 +0.004 +0.024 +0.029 -0.002
      mechanism: Stocks with stable turnover over the year are held by long-horizon institutions that trade on schedule. Stocks with erratic turnover, where bursts of trading come and go, draw speculative retail and h
  S3_09_29 = (rank(ts_median(dollar_volume, 120)) - rank(ts_std(returns, 250)))
      round 9, Rank IC (Y1..Y6) +0.033 +0.063 +0.039 +0.013 +0.030 +0.024, residual IC +0.002 +0.041 +0.028 +0.001 +0.010 +0.012
      mechanism: Through 2016-2021, foreign Stock Connect investors, insurers and mutual funds kept moving money into large, liquid, stable 'core asset' stocks, while retail turned over speculative names. This slow, p
  S3_09_30 = ts_corr((returns - mkt_ret), log(volume), 90)
      round 9, Rank IC (Y1..Y6) -0.028 -0.033 -0.032 -0.033 -0.028 -0.029, residual IC +0.006 -0.018 -0.013 -0.019 +0.000 -0.014
      mechanism: Informed sellers who distribute a position create heavy volume on days the stock lags the market, and informed accumulation creates heavy volume on days it beats the market. Because institutions split
  S3_10_31 = -(ts_corr(delay((returns - mkt_ret), 1), log((volume / ts_mean(dollar_volume, 30))), 40))
      round 10, Rank IC (Y1..Y6) +0.079 +0.041 +0.037 +0.037 +0.025 +0.023, residual IC +0.033 +0.014 +0.018 +0.019 -0.005 -0.000
      mechanism: In stocks dominated by positive-feedback retail traders, trading volume rises the day after the stock outperforms, because traders chase yesterday's winners and the move becomes visible on ranking lis

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.124, Y2 +0.086, Y3 +0.070, Y4 +0.065, Y5 +0.076, Y6 +0.059
    low liquidity                +0.070    high liquidity               +0.077
    low volatility               +0.063    high volatility              +0.067
    low recent return            +0.078    high recent return           +0.065
    after a rising market        +0.087    after a falling market       +0.071

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.011 -0.002 +0.000 -0.010 -0.001 -0.013 | +0.001 | -0.015 | +0.006 | -0.012 | -0.011 | -0.013 | -0.007 | -0.005
    5-day return                                     -0.043 -0.009 +0.003 -0.011 +0.005 -0.004 | -0.002 | -0.018 | +0.006 | -0.013 | -0.014 | -0.011 | -0.004 | -0.018
    20-day return                                    -0.038 +0.021 +0.010 -0.027 +0.022 +0.001 | -0.009 | +0.001 | +0.015 | -0.009 | +0.004 | -0.008 | +0.005 | -0.011
    return from 120 to 20 days ago                   -0.013 +0.042 -0.007 -0.005 +0.068 -0.014 | +0.010 | +0.009 | +0.021 | +0.015 | +0.012 | +0.019 | +0.008 | +0.017
    overnight gap, 20-day mean                       -0.022 -0.003 +0.013 -0.004 +0.009 -0.023 | -0.002 | -0.002 | +0.000 | -0.006 | -0.005 | -0.001 | -0.001 | -0.010
    intraday return, 20-day mean                     -0.026 +0.026 -0.001 -0.028 +0.025 +0.009 | -0.009 | +0.004 | +0.014 | -0.005 | +0.003 | -0.001 | +0.005 | -0.005
    daily range, 20-day mean                         -0.025 +0.013 -0.046 +0.001 +0.047 -0.018 | -0.001 | -0.006 | -0.013 | -0.010 | +0.007 | -0.019 | -0.008 | -0.001
    volatility, 20 days                              -0.018 +0.010 -0.028 +0.003 +0.039 -0.015 | -0.000 | -0.003 | -0.007 | -0.011 | +0.007 | -0.013 | -0.005 | +0.002
    volatility relative to the pool, 20 days         -0.049 +0.015 -0.039 -0.007 +0.038 -0.017 | -0.015 | -0.009 | -0.014 | -0.021 | -0.005 | -0.017 | -0.012 | -0.007
    correlation with the pool, 60 days               +0.037 -0.025 +0.012 +0.019 -0.012 +0.018 | +0.007 | +0.012 | -0.001 | +0.020 | +0.008 | +0.012 | +0.008 | +0.008
    volume / 60-day average volume                   -0.013 +0.012 +0.016 -0.018 -0.003 -0.001 | -0.010 | -0.004 | -0.004 | -0.004 | -0.009 | +0.003 | +0.001 | -0.004
    traded value, 20-day mean (size proxy)           -0.026 +0.021 -0.036 +0.017 +0.036 -0.021 | +0.003 | -0.001 | +0.006 | -0.002 | -0.005 | +0.003 | -0.004 | +0.002
    close location in the day's range, 10-day mean   -0.011 +0.024 -0.000 -0.007 +0.017 -0.021 | +0.003 | -0.010 | +0.013 | -0.009 | +0.004 | -0.001 | +0.007 | -0.008
    distance to the 250-day high                     -0.021 +0.049 +0.004 -0.009 +0.050 -0.015 | +0.002 | +0.007 | +0.018 | +0.008 | +0.005 | +0.025 | +0.014 | +0.005
    limit-up closes, 60 days                         -0.019 -0.012 -0.016 -0.003 +0.013 +0.008 | +0.001 | +0.003 | +0.002 | -0.008 | +0.003 | -0.012 | -0.011 | +0.004
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 10: 1 accepted of 30; model Rank IC by year after retraining: +0.1240 +0.0858 +0.0697 +0.0653 +0.0765 +0.0587
  H1: The target starts at the next day's open, so the overnight gap is excluded. When a stock makes a large idiosyncratic move on day t, retail investors and overnight news readers carry it into the opening auction of t+1, so
     unstable     -((rank((returns - mkt_ret)) * rank(ts_mean(dollar_volume, 20))))
                  Rank IC -0.003 +0.009 +0.018 +0.014 -0.005 +0.011 | residual IC -0.004 +0.007 +0.018 +0.013 -0.009 +0.010
     unstable     -(where((abs((returns - mkt_ret)) > (2 * ts_std((returns - mkt_ret), 60))), (returns - mkt_ret), 0))
                  Rank IC +0.025 +0.001 +0.001 +0.011 +0.014 +0.005 | residual IC +0.018 -0.004 -0.006 +0.007 +0.006 -0.000
     unstable     -((rank(((close - low) / ((high - low) + (0.001 * close)))) * rank((volume / ts_mean(volume, 20)))))
                  Rank IC +0.022 +0.018 +0.008 +0.005 -0.001 +0.009 | residual IC +0.020 +0.015 +0.005 +0.003 -0.005 +0.006
  H2: Informed holders who want to exit a large position wait for broad retail-driven rally days, when buy-side liquidity is deepest, and sell into them. Their supply caps the stock's participation in the rally. Stocks that la
     unstable     ts_sum(where((mkt_breadth > 0.8), (returns - mkt_ret), 0), 60)
                  Rank IC -0.030 -0.003 -0.037 +0.022 +0.006 +0.010 | residual IC +0.004 +0.011 -0.041 +0.029 +0.027 +0.010
     unstable     ts_sum(where((mkt_ret > 0.015), (returns - mkt_ret), 0), 120)
                  Rank IC -0.039 -0.050 -0.039 +0.023 +0.010 +0.000 | residual IC -0.009 -0.036 -0.046 +0.031 +0.034 +0.004
     unstable     (ts_sum(where((mkt_breadth > 0.75), (returns - mkt_ret), 0), 90) / ts_std((returns - mkt_ret), 90))
                  Rank IC -0.039 -0.035 -0.025 +0.031 +0.008 -0.002 | residual IC -0.006 -0.021 -0.037 +0.035 +0.032 +0.002
  H3: Normally calm stocks are held by institutions and see little speculative trading. When their volatility, especially downside idiosyncratic volatility, rises above its own norm, the cause is usually informed selling or le
     unstable     -((rank((ts_std(returns, 20) / ts_std(returns, 250))) * (1 - rank(ts_std(returns, 250)))))
                  Rank IC +0.023 -0.018 -0.014 +0.015 +0.013 +0.017 | residual IC +0.000 -0.025 -0.017 +0.015 -0.002 +0.007
     unstable     -((rank((ts_std((returns - mkt_ret), 10) / ts_std((returns - mkt_ret), 120))) * (1 - rank(ts_std((returns - mkt_ret), 120)))))
                  Rank IC +0.052 -0.009 -0.004 +0.029 +0.005 +0.017 | residual IC +0.035 -0.020 -0.010 +0.025 -0.009 +0.008
     unstable     -((rank((ts_std(min((returns - mkt_ret), 0), 20) / ts_std(min((returns - mkt_ret), 0), 250))) * (1 - rank(ts_std(returns, 250)))))
                  Rank IC +0.007 -0.030 -0.005 +0.012 -0.003 +0.013 | residual IC +0.009 -0.028 +0.005 +0.016 -0.009 +0.009
  H4: Large one-day drops have two sources. Drops on market-wide stress days come from margin calls, fund redemptions and ETF outflows, which are forced and unrelated to the company, so value buyers later reverse them. Drops o
     unstable     ts_sum(where((returns < -0.05), where((mkt_ret < -0.015), 1, -1), 0), 60)
                  Rank IC -0.018 +0.016 +0.010 -0.014 +0.004 +0.024 | residual IC +0.003 +0.015 +0.019 -0.007 -0.001 +0.012
     unstable     -(ts_sum((((returns - mkt_ret) < -0.05) * (abs(mkt_ret) < 0.005)), 120))
                  Rank IC +0.020 +0.021 +0.006 +0.004 +0.013 +0.006 | residual IC +0.008 +0.011 +0.013 +0.001 +0.004 +0.000
     unstable     -(ts_sum(where((mkt_ret < -0.02), min((returns - mkt_ret), 0), 0), 120))
                  Rank IC -0.051 -0.037 -0.022 -0.014 +0.021 -0.006 | residual IC -0.017 -0.019 -0.019 -0.000 +0.032 -0.005
  H5: After a trend, a narrowing of the daily range shows that the opposite side has dried up: after a rise, holders refuse to sell, and after a fall, nobody steps in to buy. Patient institutions keep absorbing in the directio
     unstable     ((0.5 - rank((ts_mean(((high - low) / vwap), 5) / ts_mean(((high - low) / vwap), 60)))) * (rank(ts_sum((returns - mkt_ret), 60)) - 0.5))
                  Rank IC -0.044 +0.020 +0.015 -0.017 +0.016 -0.029 | residual IC -0.027 +0.035 +0.018 -0.015 +0.041 -0.018
     unstable     ((0.5 - rank((ts_std(returns, 10) / ts_std(returns, 120)))) * (rank((close / ts_max(high, 120))) - 0.5))
                  Rank IC -0.002 +0.034 +0.011 -0.013 +0.012 -0.018 | residual IC -0.003 +0.036 +0.011 -0.022 +0.027 -0.010
     unstable     ((0.5 - rank((ts_mean(((high - low) / vwap), 10) / ts_mean(((high - low) / vwap), 120)))) * sign(ts_sum((returns - mkt_ret), 40)))
                  Rank IC -0.033 +0.026 -0.007 -0.017 +0.011 -0.032 | residual IC -0.017 +0.037 -0.002 -0.010 +0.031 -0.020
  H6: In stocks dominated by positive-feedback retail traders, trading volume rises the day after the stock outperforms, because traders chase yesterday's winners and the move becomes visible on ranking lists. This chasing is 
     accepted     -(ts_corr(delay((returns - mkt_ret), 1), log((volume / ts_mean(volume, 20))), 60))
                  Rank IC +0.064 +0.045 +0.022 +0.032 +0.026 +0.015 | residual IC +0.020 +0.021 +0.006 +0.014 -0.006 -0.009  (tuned to -(ts_corr(delay((returns - mkt_ret), 1), log((volume / ts_mean(dollar_volume, 30))), 40)))
     unstable     -(ts_corr(delay(abs((returns - mkt_ret)), 1), delta(log(volume), 1), 90))
                  Rank IC +0.022 +0.018 -0.011 +0.016 +0.024 -0.001 | residual IC +0.009 +0.010 -0.017 +0.010 +0.006 -0.008
     unstable     -((rank(ts_corr(delay((returns - mkt_ret), 1), delta(log(volume), 1), 60)) * rank(ts_sum((returns - mkt_ret), 20))))
                  Rank IC -0.005 -0.005 -0.005 +0.021 +0.006 +0.003 | residual IC -0.006 -0.003 -0.007 +0.017 +0.004 +0.001
  H7: A loss concentrated in one or a few days comes from a shock, such as forced selling, a block sale or panic over a headline, and liquidity providers and value buyers reverse it. A loss of the same size spread over many sm
     unstable     where((ts_sum((returns - mkt_ret), 60) < -0.03), clip((ts_min((returns - mkt_ret), 60) / ts_sum((returns - mkt_ret), 60)), 0, 3), 0)
                  Rank IC +0.023 -0.019 -0.006 +0.019 -0.009 +0.025 | residual IC +0.017 -0.026 -0.008 +0.018 -0.029 +0.016
     unstable     where((ts_sum((returns - mkt_ret), 60) < -0.05), clip((ts_min(ts_sum((returns - mkt_ret), 3), 60) / ts_sum((returns - mkt_ret), 60)), 0, 3), 0)
                  Rank IC +0.015 -0.024 -0.007 +0.023 -0.010 +0.026 | residual IC +0.008 -0.029 -0.011 +0.021 -0.033 +0.017
     unstable     ts_sum(where((((returns - mkt_ret) < 0) * (abs((returns - mkt_ret)) < ts_std((returns - mkt_ret), 120))), (returns - mkt_ret), 0), 60)
                  Rank IC +0.042 +0.018 +0.022 -0.014 -0.005 +0.009 | residual IC +0.023 +0.003 +0.032 -0.020 -0.009 +0.004
  H8: Some stocks are dominated by liquidity providers absorbing temporary flows, so their weekly moves revert. Others are dominated by institutions working orders over weeks, so their weekly moves continue. Each stock's own p
     unstable     (ts_corr(ts_sum((returns - mkt_ret), 5), delay(ts_sum((returns - mkt_ret), 5), 5), 230) * ts_sum((returns - mkt_ret), 5))
                  Rank IC +0.029 -0.009 +0.003 +0.000 -0.011 -0.005 | residual IC +0.025 -0.015 -0.002 -0.001 -0.014 -0.007
     unstable     (ts_corr(ts_sum((returns - mkt_ret), 20), delay(ts_sum((returns - mkt_ret), 20), 20), 200) * ts_sum((returns - mkt_ret), 20))
                  Rank IC +0.053 -0.009 -0.005 +0.014 +0.008 -0.017 | residual IC +0.032 -0.018 -0.015 +0.013 -0.005 -0.023
     unstable     (ts_corr(ts_sum((returns - mkt_ret), 5), delay(ts_sum((returns - mkt_ret), 5), 5), 230) * (rank(ts_sum((returns - mkt_ret), 10)) - 0.5))
                  Rank IC +0.027 +0.003 +0.009 +0.012 -0.001 -0.000 | residual IC +0.015 -0.010 +0.006 +0.014 -0.006 -0.004
  H9: When the cap-weighted index is in a steady trend and beats the equal-weighted pool, prices are set by institutional money (mutual fund inflows, northbound flows) that builds positions in winners over months, so relative 
     unstable     (ts_sum((returns - mkt_ret), 40) * where((ts_sum(index_ret, 120) > ts_sum(mkt_ret, 120)), 1, -1))
                  Rank IC +0.025 +0.026 -0.013 +0.016 +0.036 +0.010 | residual IC +0.011 +0.045 -0.009 +0.001 +0.011 +0.012
     unstable     ((rank(ts_sum((returns - mkt_ret), 60)) - 0.5) * where(((ts_mean(index_ret, 120) / ts_std(index_ret, 120)) > 0.05), 1, -1))
                  Rank IC +0.018 -0.006 -0.009 +0.009 +0.015 +0.011 | residual IC +0.012 +0.004 -0.008 +0.020 +0.032 +0.009
     unstable     ((rank((close / ts_max(high, 250))) - 0.5) * sign(ts_sum((index_ret - mkt_ret), 60)))
                  Rank IC -0.051 +0.027 -0.038 -0.007 +0.005 +0.024 | residual IC -0.040 +0.025 -0.036 +0.004 +0.001 +0.026
  H10: When patient buyers, such as institutions accumulating or a controlling holder supporting the price, sit in the book, selling moves the price little per unit traded, while buying moves it more. When trapped holders are w
     unstable     log(((ts_sum(where((returns > 0), returns, 0), 60) / ts_sum(where((returns > 0), dollar_volume, 0), 60)) / (ts_sum(where((returns < 0), -(returns), 0), 60) / ts_sum(where((returns < 0), dollar_volume, 0), 60))))
                  Rank IC -0.010 +0.043 +0.005 +0.017 +0.030 -0.024 | residual IC -0.011 +0.038 -0.008 +0.009 +0.036 -0.023
     too_complex  log(((ts_sum(where(((returns - mkt_ret) > 0), (returns - mkt_ret), 0), 90) / ts_sum(where(((returns - mkt_ret) > 0), volume, 0), 90)) / (ts_sum(where(((returns - mkt_ret) < 0), (mkt_ret - returns), 0), 90) / ts_sum(where(((returns - mkt_ret) < 0), volume, 0), 90))))
                  Rank IC - | residual IC -  [size 48 / depth 8]
     unstable     -((rank((ts_sum(where((mkt_ret < 0), abs(returns), 0), 120) / ts_sum(where((mkt_ret < 0), dollar_volume, 0), 120))) - rank((ts_sum(where((mkt_ret > 0), abs(returns), 0), 120) / ts_sum(where((mkt_ret > 0), dollar_volume, 0), 120)))))
                  Rank IC +0.000 +0.031 +0.009 +0.015 +0.025 -0.012 | residual IC -0.010 +0.027 -0.003 +0.006 +0.033 -0.014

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
  R5.H1: 0/3  Retail momentum chasers buy into stocks that are outperforming, so trading volume piles up on up days. The buying is impatient and not infor
  R5.H2: 1/3  Stocks whose volatility swings between calm and turbulent stretches attract speculators who trade the bursts. These speculators prefer the l
  R5.H3: 0/3  Index funds, northbound money and state support buying move the cap-weighted heavyweights against the equal-weighted pool for days at a time
  R5.H4: 0/3  Liquidity providers absorb weekly order imbalances and demand a premium in proportion to how unusual the move is for that stock, not to its 
  R5.H5: 0/3  In stocks dominated by attention-driven retail traders, volume surges every time the price moves sharply, because big moves get noticed and 
  R5.H6: 0/3  Broad rallies, where most stocks rise together, are driven by retail inflows and margin buying that lift whatever retail holds. Rallies carr
  R5.H7: 2/3  When a stock touches its upper limit intraday but fails to close there (the board breaks), hot-money traders who drove it up are unloading i
  R5.H8: 0/3  Investors pay up for stocks that gain when the market makes big moves in either direction (positive coskewness), because these hedge extreme
  R5.H9: 1/3  Institutions split large orders over many days, so their trading shows up as persistent, autocorrelated volume, and this order flow carries 
  R5.H10: 0/3  When a stock's volatility expands far above its own normal level, its moves get noticed, speculators arrive, and their demand pushes the pri
  R6.H1: 0/3  When cap-weighted heavyweights lead the equal-weighted pool, the market is driven by institutional money (mutual funds, northbound flows) th
  R6.H2: 0/3  Stocks whose turnover rises and falls with the market's mood are held by sentiment-driven retail traders who trade the index story rather th
  R6.H3: 0/3  Margin calls and redemptions concentrate selling on market down days in the stocks leveraged and retail holders own. Liquidity providers abs
  R6.H4: 0/3  Company news is released outside trading hours, so stocks whose variance arrives mostly overnight are priced by information and institutiona
  R6.H5: 0/3  Holders who bought near an old high and have been underwater for months sell as soon as the price returns there to break even, creating over
  R6.H6: 1/3  Heavy volume with little price movement means a large patient trader is absorbing the other side: an institution accumulating or distributin
  R6.H7: 0/3  After market crash days and volatility spikes, leveraged investors and risk-budgeted funds cut high-beta exposure at the same time, pushing 
  R6.H8: 0/3  Disposition-driven selling depends on how many holders are in profit, not only on the average gain. A price above most of the past year's tr
  R6.H9: 0/3  On herding days, when almost all stocks move together, prices are driven by index-level flows (ETF creations and redemptions, program trades
  R6.H10: 0/3  A wide intraday range with small close-to-close changes means two-sided intraday trading that reverts within the session: liquidity-providin
  R7.H1: 0/3  Medium-term momentum in calm, market-tracking stocks comes from slow institutional accumulation on gradual fundamental news, and these stock
  R7.H2: 0/3  A price path that climbs steadily, without jumps, is made of many small news items that investors with limited attention under-react to, so 
  R7.H3: 1/3  Gains made on falling or ordinary turnover come from patient informed buyers and have not yet drawn the crowd, so they continue. Gains made 
  R7.H4: 0/3  Stocks that move with the cap-weighted benchmark more than with the equal-weighted pool are held by index funds, ETFs, northbound investors 
  R7.H5: 0/3  In liquid, market-tracking stocks a few days of relative weakness is usually non-informational: ETF redemptions, margin calls and program se
  R7.H6: 1/3  Retail investors pay for right-skewed, lottery-like payoffs, and short-sale limits stop arbitrageurs from correcting the overpricing. The mo
  R7.H7: 1/3  Retail investors extrapolate accelerating price paths: a stock whose gains are concentrated in the latest weeks attracts trend-chasing buyer
  R7.H8: 0/3  Shares placed with IPO cornerstone investors and controlling holders unlock about one and three years after listing. Holders sitting on larg
  R7.H9: 0/3  When market volatility spikes, risk-budgeted funds and leveraged investors flee to stable stocks while dumping volatile ones; the repricing 
  R7.H10: 0/3  On market down days, institutions with private information or a mandate (including state-backed funds) step in late in the session to defend
  R8.H1: 0/3  In calm stocks, short-term moves come from institutions working orders through the session on real information, and few speculators overshoo
  R8.H2: 0/3  After market declines, margin calls and fund redemptions create one-sided selling while liquidity providers are capital-constrained, so stoc
  R8.H3: 0/3  In seasoned stocks held by institutions and covered by analysts, medium-term trends reflect slow diffusion of fundamental news and continue.
  R8.H4: 0/3  A stock that closes at limit-down while the market is up has firm-specific bad news, and the price limit plus T+1 leave sell orders queued. 
  R8.H5: 1/3  Long trading halts in A-shares come with restructurings, asset injections or governance trouble. On resumption, retail traders chase the cat
  R8.H6: 0/3  Rising turnover marks stocks that retail attention has found. In rising markets, leveraged retail buyers push these stocks above value. In f
  R8.H7: 0/3  Retail investors place orders at the opening call auction and extend overnight news into the session, so in retail-dominated stocks the intr
  R8.H8: 1/3  Short-sale constraints and trading costs stop arbitrageurs from correcting overpriced lottery-like stocks, and the constraint binds hardest 
  R8.H9: 0/3  A recent winner can be either a stock repriced on news that institutions are still buying, often near its yearly high with an established tr
  R8.H10: 0/3  Controlling shareholders of A-share firms pledge shares for loans. When a stock is deep below its high in a falling market, the pledges appr
  R9.H1: 1/3  The firm-specific part of a stock's medium-term return comes from slow diffusion of fundamental news that institutions trade gradually, so i
  R9.H2: 0/3  Institutions trade during the continuous session on real information, while retail orders cluster at the opening auction and move the overni
  R9.H3: 0/3  In the most liquid CSI 300 names, the close and the last few days are pushed by index-fund flows, ETF creations and redemptions, and program
  R9.H4: 0/3  Volatility that comes from co-moving with the market is priced risk that institutions hold and are paid for. Volatility that is idiosyncrati
  R9.H5: 0/3  Young index members are the retail favourites. In rising markets, leveraged retail inflows push them above value and they then lag; in falli
  R9.H6: 1/3  Informed sellers who distribute a position create heavy volume on days the stock lags the market, and informed accumulation creates heavy vo
  R9.H7: 0/3  When a stock's yearly high came after its yearly low, the holders who bought at the high are recent and few, and the trend is supported by a
  R9.H8: 0/3  After a decline, shrinking volume means the forced and panicked sellers are exhausted and only patient holders remain, so the price stabilis
  R9.H9: 1/3  Through 2016-2021, foreign Stock Connect investors, insurers and mutual funds kept moving money into large, liquid, stable 'core asset' stoc
  R9.H10: 1/3  Stocks with stable turnover over the year are held by long-horizon institutions that trade on schedule. Stocks with erratic turnover, where 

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

== Your task (round 11) ==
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