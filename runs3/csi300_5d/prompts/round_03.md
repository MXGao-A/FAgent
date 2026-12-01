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

== Diagnostics of the current model (2016-2021, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.103, Y2 +0.075, Y3 +0.062, Y4 +0.053, Y5 +0.087, Y6 +0.044
    low liquidity                +0.066    high liquidity               +0.066
    low volatility               +0.063    high volatility              +0.055
    low recent return            +0.075    high recent return           +0.052
    after a rising market        +0.079    after a falling market       +0.061

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y6 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                     -0.009 +0.002 +0.003 -0.007 +0.003 -0.014 | +0.003 | -0.013 | +0.007 | -0.009 | -0.011 | -0.009 | -0.005 | -0.003
    5-day return                                     -0.041 -0.004 +0.005 -0.008 +0.013 -0.007 | -0.001 | -0.016 | +0.007 | -0.011 | -0.013 | -0.007 | -0.001 | -0.015
    20-day return                                    -0.037 +0.024 +0.011 -0.026 +0.022 -0.006 | -0.009 | +0.000 | +0.017 | -0.011 | +0.002 | -0.010 | +0.004 | -0.010
    return from 120 to 20 days ago                   -0.000 +0.050 +0.005 +0.001 +0.065 -0.015 | +0.015 | +0.014 | +0.028 | +0.021 | +0.016 | +0.025 | +0.013 | +0.024
    overnight gap, 20-day mean                       -0.016 +0.001 +0.019 -0.005 +0.009 -0.023 | -0.001 | +0.001 | +0.001 | -0.004 | -0.003 | +0.002 | +0.000 | -0.006
    intraday return, 20-day mean                     -0.027 +0.028 -0.002 -0.026 +0.025 +0.002 | -0.009 | +0.001 | +0.015 | -0.008 | -0.000 | -0.003 | +0.004 | -0.005
    daily range, 20-day mean                         -0.042 +0.011 -0.042 -0.006 +0.041 -0.024 | -0.007 | -0.013 | -0.019 | -0.015 | +0.003 | -0.027 | -0.012 | -0.008
    volatility, 20 days                              -0.030 +0.010 -0.024 -0.002 +0.034 -0.021 | -0.005 | -0.009 | -0.009 | -0.016 | +0.005 | -0.021 | -0.007 | -0.003
    volatility relative to the pool, 20 days         -0.060 +0.014 -0.035 -0.012 +0.033 -0.024 | -0.021 | -0.014 | -0.014 | -0.027 | -0.007 | -0.024 | -0.015 | -0.013
    correlation with the pool, 60 days               +0.043 -0.028 +0.009 +0.020 -0.013 +0.021 | +0.010 | +0.013 | -0.003 | +0.022 | +0.008 | +0.012 | +0.008 | +0.008
    volume / 60-day average volume                   -0.011 +0.015 +0.018 -0.015 -0.000 -0.007 | -0.009 | -0.002 | -0.001 | -0.004 | -0.007 | +0.002 | +0.002 | -0.003
    traded value, 20-day mean (size proxy)           -0.033 +0.024 -0.024 +0.019 +0.033 -0.025 | +0.004 | -0.002 | +0.010 | -0.002 | -0.004 | +0.002 | -0.004 | +0.003
    close location in the day's range, 10-day mean   -0.011 +0.027 -0.001 -0.003 +0.018 -0.024 | +0.003 | -0.008 | +0.013 | -0.007 | +0.003 | +0.002 | +0.008 | -0.007
    distance to the 250-day high                     -0.008 +0.064 +0.017 -0.000 +0.052 -0.017 | +0.009 | +0.015 | +0.028 | +0.013 | +0.011 | +0.036 | +0.021 | +0.014
    limit-up closes, 60 days                         -0.034 -0.019 -0.021 -0.008 +0.005 +0.002 | -0.005 | -0.006 | -0.003 | -0.016 | -0.004 | -0.021 | -0.019 | -0.004
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 2: 5 accepted of 30; model Rank IC by year after retraining: +0.1032 +0.0749 +0.0624 +0.0535 +0.0871 +0.0437
  H1: Slow-moving information such as earnings revisions and industry trends reaches calm, low-idiosyncratic-risk stocks gradually. Few traders look at them, so underreaction lasts there. In volatile stocks, retail churning hi
     unstable     (rank(((delay(close, 20) / delay(close, 120)) - 1)) * rank(-(ts_std((returns - mkt_ret), 60))))
                  Rank IC -0.006 +0.004 +0.001 -0.002 -0.022 +0.001 | residual IC -0.003 +0.004 +0.009 -0.002 -0.019 -0.001
     unstable     (ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))
                  Rank IC +0.022 +0.048 +0.013 +0.013 +0.053 -0.017 | residual IC +0.020 +0.051 +0.011 +0.009 +0.062 -0.015
     unstable     ((rank((delay(close, 20) / delay(close, 120))) + rank((close / ts_max(high, 252)))) * rank(-(ts_std(returns, 60))))
                  Rank IC +0.020 +0.007 +0.014 +0.002 -0.020 +0.009 | residual IC +0.015 +0.004 +0.020 -0.001 -0.022 +0.006
  H2: Short-term liquidity sellers, such as retail profit-taking and margin calls, push medium-term winners down for a few days. Informed medium-term holders treat the dip as a chance to buy, so the dip reverses while the tren
     accepted     (rank((delay(close, 20) / delay(close, 120))) - rank(ts_sum((returns - mkt_ret), 5)))
                  Rank IC +0.049 +0.055 +0.026 +0.016 +0.053 +0.006 | residual IC +0.031 +0.040 +0.004 +0.011 +0.043 +0.002  (tuned to (rank((delay(close, 20) / delay(vwap, 250))) - rank(ts_sum((returns - mkt_ret), 5))))
     unstable     (rank((delay(close, 20) / delay(close, 120))) * rank(-(ts_sum((returns - mkt_ret), 5))))
                  Rank IC -0.006 +0.004 +0.006 -0.010 -0.020 -0.009 | residual IC -0.007 +0.007 +0.006 -0.009 -0.025 -0.010
     unstable     ((close / ts_max(close, 252)) - (close / ts_max(close, 10)))
                  Rank IC +0.016 +0.067 +0.024 +0.008 +0.041 -0.017 | residual IC +0.009 +0.070 +0.022 +0.006 +0.051 -0.016
  H3: In liquid large caps, short-term price pressure comes from flows such as fund redemptions, ETF and margin deleveraging and program selling, not from information. Liquidity providers absorb it and are paid when prices rev
     unstable     (-(rank(ts_sum((returns - mkt_ret), 5))) * rank(ts_mean(dollar_volume, 20)))
                  Rank IC +0.009 +0.013 +0.034 +0.008 -0.024 +0.016 | residual IC +0.006 +0.010 +0.031 +0.008 -0.030 +0.014
     unstable     -(ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 5))
                  Rank IC +0.043 +0.005 -0.016 +0.035 +0.005 +0.009 | residual IC +0.044 -0.000 -0.033 +0.029 -0.001 +0.008
     unstable     (-(rank((ts_sum((returns - mkt_ret), 5) / ts_std(returns, 60)))) * rank(ts_mean(dollar_volume, 60)))
                  Rank IC +0.002 +0.016 +0.033 +0.008 -0.026 +0.007 | residual IC -0.001 +0.015 +0.031 +0.007 -0.030 +0.007
  H4: Price moves on low volume carry no news. They come from small liquidity demands in thin order books and revert. Moves on heavy volume more often carry information and persist. The model sees return and volume separately 
     unstable     (-(rank(ts_sum((returns - mkt_ret), 5))) * rank((ts_mean(volume, 60) / ts_mean(volume, 5))))
                  Rank IC -0.038 -0.002 +0.004 +0.007 -0.008 -0.010 | residual IC -0.032 +0.008 +0.011 +0.010 +0.003 -0.008
     unstable     (-(ts_sum((returns - mkt_ret), 5)) * where((ts_mean(volume, 5) < ts_mean(volume, 60)), 1, -0.5))
                  Rank IC -0.001 +0.003 +0.003 -0.007 -0.008 -0.005 | residual IC +0.002 +0.006 +0.005 -0.011 -0.007 -0.004
     unstable     -(ts_sum(((returns - mkt_ret) * clip((ts_mean(volume, 60) / volume), 0, 5)), 10))
                  Rank IC +0.036 -0.007 -0.009 +0.017 +0.001 +0.017 | residual IC +0.022 -0.021 -0.026 +0.019 -0.013 +0.015
  H5: Stocks that hold up on market down days have strong holders, such as institutions and insiders with good private information, who refuse to sell into panics. Investors notice this resilience slowly, so the stock keeps ou
     unstable     ts_mean(where((mkt_ret < 0), (returns - mkt_ret), 0), 60)
                  Rank IC +0.012 +0.050 +0.037 -0.031 -0.003 -0.014 | residual IC -0.005 +0.043 +0.048 -0.031 -0.003 -0.017
     unstable     (ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 60) - ts_sum(where((mkt_ret > 0), (returns - mkt_ret), 0), 60))
                  Rank IC +0.026 +0.037 +0.041 -0.027 -0.020 +0.005 | residual IC -0.000 +0.019 +0.047 -0.028 -0.034 -0.003
     unstable     ts_mean(where((mkt_breadth < 0.3), (returns - mkt_ret), 0), 120)
                  Rank IC +0.034 +0.041 +0.030 -0.022 +0.012 -0.002 | residual IC +0.016 +0.030 +0.040 -0.023 +0.005 -0.006
  H6: Attention-grabbing stocks, those with extreme up days or volume spikes, are bought by retail in hot markets and become overpriced. In falling markets the same stocks are sold hardest by deleveraging retail and rebound. T
     unstable     (-(rank(ts_max(returns, 20))) * where((ts_mean(mkt_ret, 20) > 0), 1, -1))
                  Rank IC +0.042 +0.018 -0.009 +0.025 +0.048 +0.026 | residual IC +0.002 -0.011 -0.022 +0.012 +0.018 +0.008
     unstable     (-(rank((ts_mean(volume, 5) / ts_mean(volume, 120)))) * where((ts_mean(mkt_ret, 20) > 0), 1, -1))
                  Rank IC +0.019 +0.012 -0.027 +0.024 +0.030 +0.003 | residual IC +0.002 -0.002 -0.033 +0.020 +0.018 -0.003
     accepted     (-(rank(ts_sum((returns > 0.05), 60))) * where((ts_mean(mkt_ret, 20) > 0), 1, -1))
                  Rank IC +0.051 +0.035 +0.000 +0.024 +0.054 +0.020 | residual IC +0.014 +0.007 -0.017 +0.007 +0.020 +0.003  (tuned to (-(rank(ts_sum((returns > 0.05), 180))) * where((ema(mkt_ret, 30) > 0), 1, -1)))
  H7: High idiosyncratic volatility after a run-up attracts retail speculators, and short-sale limits let them overprice it. High idiosyncratic volatility after a fall reflects forced selling and uncertainty that is overpriced
     unstable     (-(rank(ts_std((returns - mkt_ret), 20))) * sign(ts_sum((returns - mkt_ret), 20)))
                  Rank IC +0.012 +0.008 +0.013 +0.001 +0.007 -0.004 | residual IC +0.009 +0.009 +0.013 -0.001 +0.006 -0.005
     unstable     (-(rank(ts_std((returns - mkt_ret), 60))) * rank(ts_sum((returns - mkt_ret), 20)))
                  Rank IC +0.031 +0.020 +0.020 +0.001 -0.009 +0.004 | residual IC +0.027 +0.018 +0.019 -0.000 -0.014 +0.003
     accepted     (-((1 - (ts_corr(returns, mkt_ret, 60) * ts_corr(returns, mkt_ret, 60)))) * sign(ts_sum((returns - mkt_ret), 20)))
                  Rank IC +0.053 +0.004 +0.004 +0.019 +0.011 +0.012 | residual IC +0.029 -0.015 -0.015 +0.015 -0.005 +0.007  (tuned to (-((1 - (ts_corr(returns, mkt_ret, 40) * ts_corr(returns, mkt_ret, 40)))) * sign(ts_sum((returns - mkt_ret), 15))))
  H8: Disposition-prone A-share retail investors sell stocks trading above their purchase price and hold losers. This selling holds prices below fundamental value for stocks with large unrealized gains, which then drift up as 
     unstable     ((close / (ts_sum((vwap * volume), 120) / ts_sum(volume, 120))) - 1)
                  Rank IC -0.030 +0.043 +0.000 -0.013 +0.030 -0.036 | residual IC -0.017 +0.059 +0.014 -0.011 +0.050 -0.033
     unstable     (rank(((close / (ts_sum((vwap * volume), 250) / ts_sum(volume, 250))) - 1)) * rank(-(ts_std(returns, 60))))
                  Rank IC +0.028 +0.007 +0.015 -0.001 -0.022 -0.009 | residual IC +0.022 +0.005 +0.021 -0.003 -0.022 -0.009
     accepted     (rank((close / (ts_sum((vwap * volume), 250) / ts_sum(volume, 250)))) - rank((close / delay(close, 60))))
                  Rank IC +0.031 +0.052 +0.020 +0.026 +0.038 +0.020 | residual IC +0.014 +0.039 +0.004 +0.022 +0.025 +0.014  (tuned to (rank((close / (ts_sum((vwap * volume), 250) / ts_sum(volume, 250)))) - rank((close / delay(close, 30)))))
  H9: Long lower shadows show that buyers absorbed intraday selling, often institutions defending a price. Long upper shadows show trapped holders and sellers supplying stock into rallies. This order-book information about lat
     unstable     ts_mean((((min(open, close) - low) - (high - max(open, close))) / vwap), 20)
                  Rank IC +0.030 +0.029 +0.023 +0.020 +0.004 -0.009 | residual IC +0.013 +0.012 +0.019 +0.018 -0.008 -0.012
     unstable     ts_mean(((((min(open, close) - low) - (high - max(open, close))) / vwap) * (volume / ts_mean(volume, 20))), 20)
                  Rank IC +0.038 +0.033 +0.024 +0.028 +0.013 -0.013 | residual IC +0.016 +0.013 +0.017 +0.024 -0.000 -0.016
     unstable     (ts_sum((((close - low) / ((high - low) + (0.001 * close))) * (mkt_ret < 0)), 20) / (ts_sum((mkt_ret < 0), 20) + 1))
                  Rank IC -0.039 +0.046 +0.005 -0.019 +0.011 -0.026 | residual IC -0.042 +0.048 +0.013 -0.022 +0.015 -0.026
  H10: When the market falls or volatility jumps, mutual-fund redemptions and margin calls force selling of small, illiquid names, while capital moves to liquid heavyweights (flight to liquidity). These flows last for weeks. In
     unstable     (rank(ts_mean(dollar_volume, 60)) * where((ts_sum(mkt_ret, 20) < 0), 1, -1))
                  Rank IC +0.033 +0.023 -0.005 +0.019 +0.036 +0.013 | residual IC +0.015 +0.012 -0.017 +0.015 +0.020 +0.003
     accepted     (rank(log(ts_mean(dollar_volume, 60))) * where((ts_mean(mkt_breadth, 10) < 0.5), 1, -1))
                  Rank IC +0.007 +0.036 +0.017 +0.028 +0.057 +0.015 | residual IC -0.004 +0.040 +0.007 +0.023 +0.050 +0.013
     unstable     (rank(ts_mean(dollar_volume, 60)) * where((ts_std(mkt_ret, 20) > ts_std(mkt_ret, 120)), 1, -1))
                  Rank IC +0.035 -0.006 -0.033 -0.050 -0.035 -0.048 | residual IC +0.024 -0.015 -0.042 -0.043 -0.031 -0.045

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