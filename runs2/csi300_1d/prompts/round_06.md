You are a quantitative researcher. A LightGBM model already predicts China A-share returns from the 158
standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position and
price-volume correlations over 5-60 days) plus the factors listed below. Your job is to find what the model is
MISSING: information that explains the returns it gets wrong.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
- Target: return from the close of day t+1 to the close of day t+2, from data known at the close of day t. The model ranks stocks every day; a long-only portfolio
  holds the top 50.
- Data used for the search: 2016-2019, called Y1..Y4. Later periods exist and are never shown to you or used to make
  any decision of the search.
- The unexplained return: for each year, the model is trained on the other three years and predicts that year; on
  each day, the part of the ranked return that its prediction does not explain is the unexplained return.
- A formula is ACCEPTED if its daily rank correlates with the unexplained return with the same sign in Y1, Y2, Y3 and
  Y4 and with mean magnitude >= 0.005 ("residual IC"), it has at most 40 nodes, depth 8, look-back
  <= 252 days, and its rank correlation with every factor accepted so far is < 0.7. Accepted formulas are taken
  strongest first, and each one is removed from the unexplained return before the next is tested; after the round
  the model is retrained with them, so the unexplained return of the next round is new.
- An accepted formula may afterwards be tuned (windows, smoothing operator, close/vwap, volume/traded value) if that
  clearly raises its residual IC; the hypothesis stays yours.

== Factors accepted so far (in the model besides Alpha158) ==
  S2_01_01 = (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))
      round 1, residual IC at acceptance (Y1..Y4) +0.0310 +0.0007 +0.0059 +0.0166
      mechanism: Stocks whose returns are mostly idiosyncratic are driven by retail noise and attention, while stocks that move with the market are priced by institutions. Downside co-movement in particular signals institutional ownership that the price-volume features do not capture.
  S2_01_02 = delay(ts_sum((returns - mkt_ret), 120), 20)
      round 1, residual IC at acceptance (Y1..Y4) +0.0017 +0.0308 +0.0241 +0.0098
      mechanism: Information that arrives gradually, as many small moves rather than a few jumps, receives limited attention from investors, so prices underreact and drift. The model sees raw momentum but not how continuously it was earned, nor its market-relative part.
  S2_01_03 = -(ts_sum(suspended, 250))
      round 1, residual IC at acceptance (Y1..Y4) +0.0178 +0.0089 +0.0199 +0.0121
      mechanism: Recently listed stocks and stocks resuming after long suspensions carry information and valuation uncertainty, which draws speculative retail demand and leaves them overpriced. As the stock matures and uncertainty resolves, prices drift down relative to established names.
  S2_01_04 = -(ts_mean(log((close / vwap)), 5))
      round 1, residual IC at acceptance (Y1..Y4) +0.0204 +0.0167 +0.0111 +0.0019
      mechanism: Closing above the day's VWAP reflects late-session buying by momentum and retail traders, which creates temporary price pressure. Closing below VWAP reflects late selling that reverts once the pressure stops.
  S2_01_05 = rank(log(age))
      round 1, residual IC at acceptance (Y1..Y4) +0.0142 +0.0143 +0.0075 +0.0016
      mechanism: Recently listed stocks and stocks resuming after long suspensions carry information and valuation uncertainty, which draws speculative retail demand and leaves them overpriced. As the stock matures and uncertainty resolves, prices drift down relative to established names.
  S2_01_06 = -(ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 20))
      round 1, residual IC at acceptance (Y1..Y4) -0.0161 -0.0072 -0.0107 -0.0097
      mechanism: Institutions trade on news overnight and at the open, while retail trading dominates the session and pushes intraday prices in the direction of the crowd. A stock whose overnight returns are positive and intraday returns negative is being accumulated by informed investors while retail sells.
  S2_01_07 = (-(ts_sum(limit_up, 250)) * ts_mean(mkt_breadth, 15))
      round 1, residual IC at acceptance (Y1..Y4) +0.0190 +0.0197 +0.0188 +0.0082
      mechanism: Hitting the price limit attracts retail attention, and limit-chasing traders overbid on the following days, especially in hot markets. Without that crowd the price reverts, and the overshoot grows with abnormal turnover.
  S2_01_08 = (rank((ts_max(high, 250) / close)) * rank(ts_corr(returns, mkt_ret, 60)))
      round 1, residual IC at acceptance (Y1..Y4) +0.0003 +0.0001 +0.0050 +0.0152
      mechanism: Institutionally held, market-sensitive stocks that sell off with broad deleveraging trade far below their annual high for non-fundamental reasons, and they recover as forced selling ends. Retail anchoring to the high makes the gap persist rather than close quickly.
  S2_02_09 = ((0.5 - rank(ts_median(log((high / low)), 40))) * ts_sum(mkt_ret, 20))
      round 2, residual IC at acceptance (Y1..Y4) +0.0348 +0.0231 +0.0154 +0.0181
      mechanism: Retail risk appetite rises after market gains, so retail demand for volatile, wide-range stocks overprices them in up-markets. After market declines, retail investors leave and volatile stocks are sold below value by de-risking investors, so they rebound. The sign of the volatility effect therefore depends on the market state, and an unconditional model averages it away.
  S2_02_10 = ((0.5 - rank(ts_std(returns, 20))) * sign(ts_sum(mkt_ret, 60)))
      round 2, residual IC at acceptance (Y1..Y4) +0.0065 +0.0021 +0.0095 +0.0063
      mechanism: Retail risk appetite rises after market gains, so retail demand for volatile, wide-range stocks overprices them in up-markets. After market declines, retail investors leave and volatile stocks are sold below value by de-risking investors, so they rebound. The sign of the volatility effect therefore depends on the market state, and an unconditional model averages it away.
  S2_02_11 = -(ts_std(log(dollar_volume), 40))
      round 2, residual IC at acceptance (Y1..Y4) +0.0141 +0.0221 +0.0066 +0.0251
      mechanism: Stocks whose trading activity swings erratically are dominated by episodic retail attention bursts. During the bursts retail traders overprice them, and the uncertain liquidity scares off institutions, so the bursty names underperform. Steady turnover marks institutional ownership.
  S2_03_12 = ((rank(ts_mean((abs(returns) / dollar_volume), 60)) - 0.5) * (0.5 - ts_mean(mkt_breadth, 10)))
      round 3, residual IC at acceptance (Y1..Y4) -0.0032 -0.0265 -0.0144 -0.0190
      mechanism: When a stock's liquidity suddenly dries up, holders who need to trade must accept price concessions, and the stock is temporarily depressed. Illiquid names are also sold first in market stress (flight to liquidity) and recover when stress eases. The model sees turnover levels but not price impact per unit traded relative to the stock's own history, or how it interacts with the market state.
  S2_03_13 = -((ts_sum((((high / delay(vwap, 1)) > 1.095) * (1 - limit_up)), 180) * ts_mean(mkt_breadth, 3)))
      round 3, residual IC at acceptance (Y1..Y4) +0.0151 +0.0095 +0.0227 +0.0065
      mechanism: A stock that trades up to its limit intraday but fails to close there (a 'broken' limit) shows that limit-chasing retail demand was met by large holders selling into it. The chasers who bought near the limit are left with losses, and the overhang of informed supply keeps pushing the price down for days. Unlike a sealed limit-up, the failed attempt is a clear sign of distribution that the model's features do not see.
  S2_03_14 = ((rank(delay(ts_sum((returns - mkt_ret), 90), 20)) - 0.5) * -(ts_sum(mkt_ret, 15)))
      round 3, residual IC at acceptance (Y1..Y4) +0.0021 +0.0089 +0.0057 +0.0174
      mechanism: After market declines, institutions keep their high-conviction winners and dump weak names, so relative winners continue. After market rallies, retail money rotates into beaten-down junk, which produces momentum crashes. The sign of intermediate momentum therefore depends on the recent market state, and the unconditional model averages it away.
  S2_04_15 = (rank(ts_mean(abs((returns - mkt_ret)), 20)) - rank((ts_mean(dollar_volume, 20) / ts_mean(volume, 250))))
      round 4, residual IC at acceptance (Y1..Y4) -0.0180 -0.0125 -0.0132 -0.0182
      mechanism: When trading volume rises together with large price moves, the volume carries information and prices adjust efficiently. When turnover is high with no matching price movement, it reflects disagreement and speculative churning among retail traders, which goes with overpricing under short-sale constraints. The model sees volume and volatility levels but not how tightly they are linked.
  S2_04_16 = -(ts_corr(sign((returns - mkt_ret)), (volume / ts_median(dollar_volume, 30)), 40))
      round 4, residual IC at acceptance (Y1..Y4) +0.0099 +0.0176 +0.0147 +0.0084
      mechanism: Retail investors buy on up days and chase strength, so a large share of a stock's turnover on up days marks crowded retail buying that pushes the price above value. Heavy trading on down days instead marks institutions absorbing retail selling. The model sees volume levels and price changes separately, not how volume splits between up and down days.
  S2_04_17 = -(ema(((vwap - low) / max((high - low), (0.001 * vwap))), 20))
      round 4, residual IC at acceptance (Y1..Y4) -0.0078 -0.0135 -0.0246 -0.0071
      mechanism: Where in the day's range the volume trades shows who is in control: volume concentrated near the high means buyers paid up chasing the move, typically retail, and that demand is exhausted. Volume concentrated near the low means patient buyers accumulated on dips. This is the location of the volume-weighted price inside the range, not the close versus VWAP.
  S2_04_18 = ((rank(ts_corr(returns, index_ret, 10)) - 0.5) * (ema(abs((mkt_breadth - 0.5)), 15) - 0.2))
      round 4, residual IC at acceptance (Y1..Y4) +0.0150 +0.0065 +0.0145 +0.0198
      mechanism: On herding days, when nearly all stocks move together, retail flows buy or dump stocks indiscriminately. Idiosyncratic retail names are hit hardest, and institutionally priced, market-linked names are pulled away from value less and recover first. As herding fades, the gap closes in favour of market-linked stocks, so the reward to market correlation depends on how one-sided recent breadth has been.
  S2_05_19 = -(ts_corr((dollar_volume / ema(dollar_volume, 15)), mkt_breadth, 60))
      round 5, residual IC at acceptance (Y1..Y4) -0.0178 -0.0210 -0.0091 -0.0269
      mechanism: Retail investors trade much more in rallies than in declines, so stocks whose turnover rises with the market are retail-attention names that get overbid in up-markets. Stocks whose turnover rises when the market falls have institutional holders and liquidity providers who absorb selling. The model sees volume levels, not how a stock's activity co-moves with the market.
  S2_05_20 = -((ts_median(limit_up, 60) * (1 - rank(ts_sum((returns - mkt_ret), 15)))))
      round 5, residual IC at acceptance (Y1..Y4) +0.0254 +0.0201 +0.0397 +0.0971
      mechanism: After a limit-up episode the chasers who bought near the top are trapped; once the price has given back part of the move they sell on every rebound to break even, and the informed holders who distributed into the spike do not return. A stock with past limit-ups that has already fallen is therefore not cheap but carries a supply overhang. The model sees recent returns and accepted limit counts, not the combination of a past spike with a giveback.
  S2_05_21 = (ts_sum(((vwap >= ts_max(close, 15)) * (dollar_volume > (2 * ts_mean(dollar_volume, 60)))), 60) - ts_sum(((close >= ts_max(close, 20)) * (dollar_volume < ts_mean(dollar_volume, 30))), 90))
      round 5, residual IC at acceptance (Y1..Y4) -0.0052 -0.0178 -0.0100 -0.0087
      mechanism: A stock that keeps making new highs on below-average turnover is being pushed up by a thin stream of retail buyers without new informed demand, and the move reverses once they stop. New highs on heavy turnover reflect information arriving and broad participation, and they persist. The model sees momentum and volume ratios separately, not the volume behind breakouts.

== Diagnostics of the current model (2016-2019, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.083, Y2 +0.056, Y3 +0.039, Y4 +0.043
    low liquidity                +0.050    high liquidity               +0.060
    low volatility               +0.046    high volatility              +0.049
    low recent return            +0.054    high recent return           +0.048
    after a rising market        +0.053    after a falling market       +0.058

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y4 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                        -0.006 -0.019 +0.007 +0.006 | +0.009 | -0.014 | +0.006 | -0.006 | -0.005 | -0.007 | -0.009 | +0.004
    5-day return                                        -0.021 -0.001 -0.006 +0.002 | +0.004 | -0.016 | +0.011 | -0.009 | -0.009 | -0.007 | -0.002 | -0.012
    20-day return                                       -0.020 +0.017 +0.003 -0.006 | -0.001 | +0.001 | +0.016 | -0.006 | +0.006 | -0.010 | +0.004 | -0.007
    return from 120 to 20 days ago                      -0.011 +0.028 +0.010 +0.003 | +0.005 | +0.007 | +0.015 | +0.013 | +0.010 | +0.012 | +0.001 | +0.015
    overnight gap, 20-day mean                          -0.006 +0.009 +0.011 +0.002 | +0.003 | +0.009 | +0.011 | +0.001 | +0.005 | +0.007 | +0.001 | +0.007
    intraday return, 20-day mean                        -0.016 +0.014 -0.004 -0.010 | -0.004 | -0.004 | +0.007 | -0.007 | -0.008 | -0.009 | +0.002 | -0.011
    daily range, 20-day mean                            -0.013 +0.002 -0.019 -0.004 | -0.005 | -0.014 | -0.015 | -0.009 | +0.000 | -0.019 | -0.018 | +0.002
    volatility, 20 days                                 -0.007 +0.003 -0.011 -0.001 | -0.002 | -0.009 | -0.006 | -0.008 | +0.003 | -0.014 | -0.010 | +0.003
    volatility relative to the pool, 20 days            -0.023 +0.006 -0.014 -0.007 | -0.012 | -0.011 | -0.005 | -0.014 | -0.004 | -0.017 | -0.017 | -0.002
    correlation with the pool, 60 days                  +0.019 -0.016 +0.004 +0.016 | +0.011 | +0.004 | -0.002 | +0.012 | +0.005 | +0.005 | +0.009 | +0.002
    volume / 60-day average volume                      -0.002 +0.009 +0.007 -0.014 | -0.006 | +0.005 | +0.002 | +0.000 | -0.000 | -0.003 | +0.003 | -0.002
    traded value, 20-day mean (size proxy)              -0.019 +0.014 -0.008 +0.010 | +0.003 | -0.003 | +0.011 | -0.001 | -0.001 | +0.000 | -0.002 | +0.000
    close location in the day's range, 10-day mean      -0.005 +0.006 +0.002 +0.000 | +0.008 | -0.007 | +0.013 | -0.008 | +0.003 | -0.004 | +0.000 | +0.001
    distance to the 250-day high                        -0.015 +0.036 +0.015 +0.006 | +0.007 | +0.011 | +0.022 | +0.008 | +0.011 | +0.017 | +0.012 | +0.009
    limit-up closes, 60 days                            -0.016 -0.006 -0.011 -0.001 | +0.001 | -0.008 | -0.006 | -0.010 | -0.004 | -0.013 | -0.015 | -0.001
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 5: 3 accepted of 30.
  H1: In calm, institution-held stocks, short-term relative moves come from institutions splitting large orders over many days, so the move continues while the order is still being worked. In volatile stocks the same moves are
     inconsistent ((0.5 - rank(ts_std(returns, 60))) * (rank(ts_sum((returns - mkt_ret), 5)) - 0.5))
                  residual IC -0.0247 -0.0004 -0.0109 +0.0046
     inconsistent ((0.5 - rank(ts_mean(log((high / low)), 20))) * (rank(ts_sum(returns, 10)) - 0.5))
                  residual IC -0.0239 +0.0064 -0.0059 -0.0042
     inconsistent ((0.5 - rank(ts_std((returns - mkt_ret), 20))) * (rank(decay_linear((returns - mkt_ret), 10)) - 0.5))
                  residual IC -0.0284 +0.0068 -0.0046 -0.0056
  H2: In thinly traded stocks a strong close reflects a patient informed buyer still accumulating, and the price keeps adjusting over the next days. In liquid stocks a strong close is late-session retail and momentum pressure 
     inconsistent ((0.5 - rank(ts_mean(dollar_volume, 60))) * (rank(ts_mean(((close - low) / max((high - low), (0.001 * close))), 10)) - 0.5))
                  residual IC -0.0189 +0.0097 +0.0004 +0.0089
     inconsistent ((0.5 - rank(ts_std(returns, 60))) * (rank(ts_mean(((close - low) / max((high - low), (0.001 * close))), 10)) - 0.5))
                  residual IC -0.0145 +0.0021 -0.0098 -0.0005
     inconsistent ((0.5 - rank(ts_mean(dollar_volume, 60))) * (rank(ts_mean(log((close / open)), 5)) - 0.5))
                  residual IC -0.0285 +0.0058 -0.0058 +0.0105
  H3: After a limit-up episode the chasers who bought near the top are trapped; once the price has given back part of the move they sell on every rebound to break even, and the informed holders who distributed into the spike d
     redundant    -((ts_sum(limit_up, 60) * (1 - rank(ts_sum(returns, 20)))))
                  residual IC +0.0135 +0.0060 +0.0112 +0.0022  [correlation 0.84 with an accepted factor]  (tuned to -((ts_sum(limit_up, 180) * (1 - rank(ts_sum(returns, 180))))))
     inconsistent -((ts_sum(limit_up, 120) * log((ts_max(close, 60) / close))))
                  residual IC +0.0068 +0.0087 +0.0189 -0.0026
     accepted     -((decay_linear(limit_up, 60) * (1 - rank(ts_sum((returns - mkt_ret), 10)))))
                  residual IC +0.0145 +0.0061 +0.0117 +0.0032  (tuned to -((ts_median(limit_up, 60) * (1 - rank(ts_sum((returns - mkt_ret), 15))))))
  H4: Retail investors trade much more in rallies than in declines, so stocks whose turnover rises with the market are retail-attention names that get overbid in up-markets. Stocks whose turnover rises when the market falls ha
     absorbed     -(ts_corr(log(dollar_volume), mkt_ret, 60))
                  residual IC -0.0097 -0.0154 -0.0028 -0.0230
     accepted     -(ts_corr((volume / ts_mean(volume, 20)), mkt_breadth, 60))
                  residual IC -0.0179 -0.0197 -0.0062 -0.0242  (tuned to -(ts_corr((dollar_volume / ema(dollar_volume, 15)), mkt_breadth, 60)))
     inconsistent -(ts_corr(log(dollar_volume), ts_sum(mkt_ret, 5), 120))
                  residual IC -0.0118 +0.0002 +0.0084 -0.0027
  H5: Large liquid stocks are normally priced by institutions and move in narrow ranges; when one trades with wide ranges it has become a retail theme vehicle where speculative day-trading dominates. Because such stocks absorb
     inconsistent -((rank(ts_mean(log((high / low)), 20)) * rank(ts_mean(dollar_volume, 60))))
                  residual IC +0.0073 +0.0033 +0.0094 -0.0022
     inconsistent -(((rank(ts_mean(log((high / low)), 20)) * rank(ts_mean(dollar_volume, 60))) * ts_mean(mkt_breadth, 20)))
                  residual IC +0.0073 +0.0033 +0.0094 -0.0022
     inconsistent -((zscore(ts_mean(log((high / low)), 10)) * rank(ts_mean(dollar_volume, 120))))
                  residual IC -0.0008 -0.0005 +0.0087 -0.0041
  H6: In falling markets retail investors buy the dip during the session while institutions sell at the open and overnight. The intraday strength is temporary support from retail that gives way when the selling resumes the nex
     inconsistent ((0.5 - rank(ts_mean(log((close / open)), 20))) * (0.5 - ts_mean(mkt_breadth, 20)))
                  residual IC +0.0041 -0.0094 +0.0090 -0.0040
     inconsistent ((0.5 - rank(ts_mean(log((close / open)), 10))) * -(ts_sum(mkt_ret, 20)))
                  residual IC +0.0127 +0.0026 +0.0088 -0.0106
     inconsistent -(ts_sum(where((mkt_ret < 0), log((close / open)), 0), 40))
                  residual IC +0.0211 -0.0234 -0.0097 +0.0108
  H7: On days with violent market moves retail attention spikes and flows go to the most talked-about names, so stocks that outperform or move most on such days are attention magnets. They become overpriced relative to stocks 
     inconsistent -(ts_corr((returns - mkt_ret), abs(mkt_ret), 60))
                  residual IC +0.0069 +0.0039 +0.0018 -0.0178
     inconsistent -(ts_mean(where((abs(mkt_ret) > 0.015), (returns - mkt_ret), 0), 120))
                  residual IC +0.0112 -0.0086 +0.0025 -0.0091
     inconsistent -(ts_corr(abs((returns - mkt_ret)), abs(mkt_ret), 120))
                  residual IC -0.0047 +0.0124 -0.0094 -0.0095
  H8: Fund managers sell large liquid losers for window dressing and drawdown control, and because these stocks are easy to sell they are sold first and hardest. The selling pushes liquid, calm stocks far below their highs for
     inconsistent (rank((ts_max(high, 250) / close)) * rank(ts_mean(dollar_volume, 60)))
                  residual IC -0.0041 -0.0001 +0.0035 -0.0048
     inconsistent -((rank((close / ts_min(low, 250))) * rank(ts_mean(dollar_volume, 60))))
                  residual IC -0.0049 +0.0027 +0.0108 -0.0008
     inconsistent (rank((ts_max(high, 250) / close)) * (1 - rank(ts_std(returns, 60))))
                  residual IC +0.0146 -0.0374 -0.0162 -0.0063
  H9: A stock that keeps making new highs on below-average turnover is being pushed up by a thin stream of retail buyers without new informed demand, and the move reverses once they stop. New highs on heavy turnover reflect in
     inconsistent -(ts_sum(((close >= ts_max(close, 20)) * (dollar_volume < ts_mean(dollar_volume, 20))), 60))
                  residual IC +0.0063 -0.0310 -0.0100 -0.0069
     inconsistent -(ts_sum(((close >= ts_max(close, 60)) * (volume < ts_median(volume, 60))), 120))
                  residual IC +0.0095 -0.0298 -0.0036 -0.0066
     accepted     (ts_sum(((close >= ts_max(close, 20)) * (dollar_volume > (2 * ts_mean(dollar_volume, 60)))), 60) - ts_sum(((close >= ts_max(close, 20)) * (dollar_volume < ts_mean(dollar_volume, 60))), 60))
                  residual IC -0.0044 -0.0124 -0.0069 -0.0012  (tuned to (ts_sum(((vwap >= ts_max(close, 15)) * (dollar_volume > (2 * ts_mean(dollar_volume, 60)))), 60) - ts_sum(((close >= ts_max(close, 20)) * (dollar_volume < ts_mean(dollar_volume, 30))), 90)))
  H10: On one-sided herding days retail flows buy or dump stocks indiscriminately, so idiosyncratic moves made on those days reflect flow pressure rather than news and revert. Relative moves made on mixed-breadth days are more 
     inconsistent -(((rank(ts_sum((returns - mkt_ret), 5)) - 0.5) * ts_mean(abs((mkt_breadth - 0.5)), 5)))
                  residual IC +0.0210 -0.0010 +0.0017 -0.0023
     inconsistent -(((rank((returns - mkt_ret)) - 0.5) * abs((mkt_breadth - 0.5))))
                  residual IC +0.0080 +0.0160 -0.0098 -0.0061
     inconsistent -(ts_sum(((returns - mkt_ret) * abs((mkt_breadth - 0.5))), 10))
                  residual IC +0.0163 -0.0132 -0.0089 -0.0071

== Earlier hypotheses (round: accepted / formulas, mechanism) ==
  R1.H1: 0/3  Retail investors, who dominate A-share turnover, buy lottery-like stocks with large idiosyncratic swings, especially when a rising market ra
  R1.H2: 1/3  Information that arrives gradually, as many small moves rather than a few jumps, receives limited attention from investors, so prices underr
  R1.H3: 1/3  Institutionally held, market-sensitive stocks that sell off with broad deleveraging trade far below their annual high for non-fundamental re
  R1.H4: 1/3  Stocks whose returns are mostly idiosyncratic are driven by retail noise and attention, while stocks that move with the market are priced by
  R1.H5: 1/3  Hitting the price limit attracts retail attention, and limit-chasing traders overbid on the following days, especially in hot markets. Witho
  R1.H6: 0/3  A wide intraday range with little net close-to-close progress indicates speculative churning by day-traders. After a run-up such churning si
  R1.H7: 1/3  Institutions trade on news overnight and at the open, while retail trading dominates the session and pushes intraday prices in the direction
  R1.H8: 0/3  Market-relative price moves on low volume are liquidity shocks that reverse, while moves on high volume carry information and persist. Short
  R1.H9: 1/3  Closing above the day's VWAP reflects late-session buying by momentum and retail traders, which creates temporary price pressure. Closing be
  R1.H10: 2/3  Recently listed stocks and stocks resuming after long suspensions carry information and valuation uncertainty, which draws speculative retai
  R2.H1: 2/3  Retail risk appetite rises after market gains, so retail demand for volatile, wide-range stocks overprices them in up-markets. After market 
  R2.H2: 0/3  In illiquid stocks information is incorporated slowly, so recent market-relative moves and strong closes continue. In liquid stocks short-te
  R2.H3: 0/3  Large, liquid stocks are traded by institutions that build positions over weeks to limit price impact, so their relative trends persist. Ill
  R2.H4: 0/3  The benchmark is cap-weighted while the pool return is equal-weighted, so index_ret minus mkt_ret is a large-cap versus small-cap style retu
  R2.H5: 0/3  Stocks that hold up on the market's worst days have committed holders, usually institutions with long horizons, who supply liquidity when ot
  R2.H6: 1/3  Stocks whose trading activity swings erratically are dominated by episodic retail attention bursts. During the bursts retail traders overpri
  R2.H7: 0/3  Closing at the down limit reflects forced selling (margin calls, fund redemptions, risk-control rules) that the limit spreads over several d
  R2.H8: 0/3  A sudden rise in a stock's idiosyncratic volatility relative to its own history signals a new story that draws retail attention. Retail buye
  R2.H9: 0/3  Neglected stocks with little analyst and institutional coverage incorporate market-wide news with a delay of a few days. Their returns then 
  R2.H10: 0/3  Short-term reversal is the compensation earned by liquidity providers. When the market is volatile, liquidity providers withdraw and demand 
  R3.H1: 1/3  A stock that trades up to its limit intraday but fails to close there (a 'broken' limit) shows that limit-chasing retail demand was met by l
  R3.H2: 0/3  A long upper shadow means retail buyers pushed the price up during the session and informed holders sold into the rally, so supply sits just
  R3.H3: 0/3  After a stock falls, retail bottom-fishers treat a volatile loser as a cheap lottery ticket and buy it, while short-sale constraints stop ar
  R3.H4: 0/3  Institutional investors with drawdown limits dislike stocks that fall hard when the market falls but do not keep up when it rises, and deman
  R3.H5: 1/3  After market declines, institutions keep their high-conviction winners and dump weak names, so relative winners continue. After market ralli
  R3.H6: 1/3  When a stock's liquidity suddenly dries up, holders who need to trade must accept price concessions, and the stock is temporarily depressed.
  R3.H7: 0/3  In liquid, institutionally held stocks, overnight and call-auction returns carry orders from informed institutions, while intraday moves ref
  R3.H8: 0/3  Relative winners that rose on quiet, normal turnover are neglected names where information diffuses slowly, so they keep drifting up. Winner
  R3.H9: 0/3  Some stocks incorporate their own news gradually, so their idiosyncratic returns are positively autocorrelated, while in others short moves 
  R3.H10: 0/3  Earnings releases and corporate news show up as days with abnormal volume or large opening gaps, and investors with limited attention underr
  R4.H1: 1/3  Retail investors buy on up days and chase strength, so a large share of a stock's turnover on up days marks crowded retail buying that pushe
  R4.H2: 1/3  Where in the day's range the volume trades shows who is in control: volume concentrated near the high means buyers paid up chasing the move,
  R4.H3: 0/3  Stocks that are both highly volatile and weakly tied to the market are stories traded mainly by retail investors with divergent opinions. Un
  R4.H4: 0/3  Retail investors with prospect-theory preferences pay up for positively skewed, lottery-like payoffs, and this demand rises when recent mark
  R4.H5: 1/3  On herding days, when nearly all stocks move together, retail flows buy or dump stocks indiscriminately. Idiosyncratic retail names are hit 
  R4.H6: 0/3  Investors with limited attention underreact to information that arrives as a smooth, steady stream of small relative gains, while trends mad
  R4.H7: 0/3  Stocks whose daily range or move size swings between calm and violent days are subject to episodic jump risk and news bursts that draw retai
  R4.H8: 0/3  Limit-chasing overbidding is concentrated in the weeks right after a limit-up, while retail attention is fresh and turnover is elevated. As 
  R4.H9: 1/3  When trading volume rises together with large price moves, the volume carries information and prices adjust efficiently. When turnover is hi
  R4.H10: 0/3  Stocks that often have nearly flat, quiet days are neglected by both retail and institutions. Few investors watch them, so they carry a negl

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