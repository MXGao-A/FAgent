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

== Diagnostics of the current model (2016-2019, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.083, Y2 +0.053, Y3 +0.041, Y4 +0.041
    low liquidity                +0.049    high liquidity               +0.062
    low volatility               +0.046    high volatility              +0.050
    low recent return            +0.056    high recent return           +0.046
    after a rising market        +0.053    after a falling market       +0.056

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y4 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                        -0.007 -0.017 +0.010 +0.006 | +0.009 | -0.014 | +0.007 | -0.006 | -0.005 | -0.005 | -0.009 | +0.005
    5-day return                                        -0.020 -0.002 -0.002 +0.003 | +0.005 | -0.015 | +0.014 | -0.009 | -0.009 | -0.006 | -0.001 | -0.010
    20-day return                                       -0.020 +0.016 +0.007 -0.005 | -0.001 | +0.001 | +0.017 | -0.005 | +0.007 | -0.010 | +0.004 | -0.006
    return from 120 to 20 days ago                      -0.016 +0.028 +0.007 +0.003 | +0.003 | +0.006 | +0.013 | +0.012 | +0.007 | +0.011 | +0.000 | +0.011
    overnight gap, 20-day mean                          -0.004 +0.010 +0.012 +0.003 | +0.003 | +0.010 | +0.011 | +0.002 | +0.005 | +0.008 | +0.001 | +0.009
    intraday return, 20-day mean                        -0.017 +0.013 -0.001 -0.010 | -0.004 | -0.004 | +0.008 | -0.007 | -0.008 | -0.010 | +0.003 | -0.011
    daily range, 20-day mean                            -0.015 +0.001 -0.024 -0.006 | -0.008 | -0.016 | -0.015 | -0.011 | -0.002 | -0.022 | -0.017 | -0.004
    volatility, 20 days                                 -0.009 +0.001 -0.015 -0.003 | -0.005 | -0.011 | -0.005 | -0.009 | +0.001 | -0.016 | -0.010 | -0.003
    volatility relative to the pool, 20 days            -0.030 +0.005 -0.019 -0.009 | -0.017 | -0.014 | -0.009 | -0.016 | -0.008 | -0.020 | -0.018 | -0.008
    correlation with the pool, 60 days                  +0.029 -0.015 +0.008 +0.017 | +0.016 | +0.007 | +0.002 | +0.015 | +0.009 | +0.007 | +0.012 | +0.007
    volume / 60-day average volume                      -0.004 +0.008 +0.008 -0.014 | -0.008 | +0.005 | +0.002 | -0.000 | -0.002 | -0.004 | +0.003 | -0.004
    traded value, 20-day mean (size proxy)              -0.019 +0.012 -0.011 +0.011 | +0.002 | -0.003 | +0.010 | -0.000 | -0.002 | +0.000 | -0.002 | -0.002
    close location in the day's range, 10-day mean      -0.005 +0.008 +0.003 +0.001 | +0.009 | -0.006 | +0.015 | -0.007 | +0.004 | -0.004 | +0.001 | +0.002
    distance to the 250-day high                        -0.020 +0.035 +0.015 +0.008 | +0.006 | +0.011 | +0.019 | +0.008 | +0.010 | +0.017 | +0.011 | +0.008
    limit-up closes, 60 days                            -0.014 -0.007 -0.011 -0.002 | -0.000 | -0.007 | -0.005 | -0.009 | -0.004 | -0.013 | -0.014 | -0.003
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 3: 3 accepted of 30.
  H1: A stock that trades up to its limit intraday but fails to close there (a 'broken' limit) shows that limit-chasing retail demand was met by large holders selling into it. The chasers who bought near the limit are left wit
     absorbed     -(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 20))
                  residual IC +0.0166 +0.0009 +0.0088 +0.0121
     unoriginal   -(ts_sum((((high / delay(close, 1)) > 1.07) * log((high / close))), 20))
                  residual IC -  [structural similarity 1.00 with HIGH0]
     accepted     -((ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60) * ts_mean(mkt_breadth, 10)))
                  residual IC +0.0141 +0.0083 +0.0116 +0.0051  (tuned to -((ts_sum((((high / delay(vwap, 1)) > 1.095) * (1 - limit_up)), 180) * ts_mean(mkt_breadth, 3))))
  H2: A long upper shadow means retail buyers pushed the price up during the session and informed holders sold into the rally, so supply sits just above the price. A long lower shadow means dips were bought by patient buyers. 
     inconsistent -(ts_mean(log((high / max(open, close))), 20))
                  residual IC +0.0194 -0.0006 +0.0229 +0.0082
     absorbed     -((ts_mean(log((high / max(open, close))), 20) - ts_mean(log((min(open, close) / low)), 20)))
                  residual IC +0.0116 +0.0052 +0.0055 +0.0069
     inconsistent -((rank(ts_mean(log((high / max(open, close))), 20)) * rank(ts_sum(returns, 20))))
                  residual IC +0.0102 -0.0017 +0.0149 +0.0051
  H3: After a stock falls, retail bottom-fishers treat a volatile loser as a cheap lottery ticket and buy it, while short-sale constraints stop arbitrageurs from leaning against them. Volatile losers therefore stay overpriced 
     inconsistent -((rank(ts_std((returns - mkt_ret), 20)) * rank(-(ts_sum((returns - mkt_ret), 20)))))
                  residual IC -0.0155 +0.0020 -0.0076 -0.0030
     inconsistent -((rank(ts_mean(log((high / low)), 20)) * rank(-(ts_sum(returns, 60)))))
                  residual IC -0.0100 +0.0094 -0.0054 -0.0030
     inconsistent -((rank(ts_max((returns - mkt_ret), 20)) * rank(-(ts_sum((returns - mkt_ret), 20)))))
                  residual IC -0.0172 +0.0021 -0.0094 -0.0021
  H4: Institutional investors with drawdown limits dislike stocks that fall hard when the market falls but do not keep up when it rises, and demand a premium to hold them. Retail investors ignore this asymmetry and price stock
     inconsistent (ts_corr(where((mkt_ret < 0), returns, 0), where((mkt_ret < 0), mkt_ret, 0), 120) - ts_corr(where((mkt_ret > 0), returns, 0), where((mkt_ret > 0), mkt_ret, 0), 120))
                  residual IC +0.0026 -0.0047 -0.0065 -0.0120
     inconsistent ((ts_cov(returns, min(mkt_ret, 0), 120) / ts_std(min(mkt_ret, 0), 120)) - (ts_cov(returns, max(mkt_ret, 0), 120) / ts_std(max(mkt_ret, 0), 120)))
                  residual IC +0.0053 -0.0021 +0.0035 -0.0223
     inconsistent -(ts_corr((returns - mkt_ret), (mkt_ret * mkt_ret), 120))
                  residual IC +0.0113 -0.0099 -0.0043 -0.0201
  H5: After market declines, institutions keep their high-conviction winners and dump weak names, so relative winners continue. After market rallies, retail money rotates into beaten-down junk, which produces momentum crashes.
     accepted     ((rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - 0.5) * -(ts_sum(mkt_ret, 20)))
                  residual IC +0.0046 +0.0063 +0.0088 +0.0127  (tuned to ((rank(delay(ts_sum((returns - mkt_ret), 90), 20)) - 0.5) * -(ts_sum(mkt_ret, 15))))
     inconsistent ((rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - 0.5) * (0.5 - ts_mean(mkt_breadth, 20)))
                  residual IC -0.0059 +0.0311 +0.0119 +0.0163
     inconsistent ((rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - 0.5) * -(ts_sum(mkt_ret, 60)))
                  residual IC +0.0083 -0.0015 +0.0077 -0.0024
  H6: When a stock's liquidity suddenly dries up, holders who need to trade must accept price concessions, and the stock is temporarily depressed. Illiquid names are also sold first in market stress (flight to liquidity) and r
     inconsistent log((ts_mean((abs(returns) / dollar_volume), 20) / ts_mean((abs(returns) / dollar_volume), 120)))
                  residual IC +0.0210 -0.0101 +0.0186 +0.0026
     inconsistent ((rank(ts_mean((abs(returns) / dollar_volume), 20)) - 0.5) * -(ts_sum(mkt_ret, 20)))
                  residual IC +0.0020 +0.0003 +0.0114 -0.0138
     accepted     ((rank(ts_mean((abs(returns) / dollar_volume), 60)) - 0.5) * (0.5 - ts_mean(mkt_breadth, 10)))
                  residual IC -0.0032 -0.0265 -0.0144 -0.0190
  H7: In liquid, institutionally held stocks, overnight and call-auction returns carry orders from informed institutions, while intraday moves reflect retail flow that pushes against them. The difference between cumulative ove
     inconsistent (ts_mean(log((open / delay(close, 1))), 60) - ts_mean(log((close / open)), 60))
                  residual IC +0.0188 -0.0045 +0.0087 +0.0137
     inconsistent (rank(ts_mean(dollar_volume, 60)) * rank(ts_mean(log((open / delay(close, 1))), 20)))
                  residual IC +0.0027 +0.0024 +0.0070 -0.0003
     inconsistent ts_mean(sign((log((open / delay(close, 1))) - log((close / open)))), 40)
                  residual IC +0.0048 -0.0056 +0.0063 +0.0050
  H8: Relative winners that rose on quiet, normal turnover are neglected names where information diffuses slowly, so they keep drifting up. Winners whose turnover has surged relative to their own history are glamour stocks cro
     inconsistent ((rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - 0.5) * (0.5 - rank((ts_mean(dollar_volume, 20) / ts_mean(dollar_volume, 250)))))
                  residual IC -0.0221 +0.0271 -0.0027 -0.0034
     inconsistent ((rank(ts_sum((returns - mkt_ret), 60)) - 0.5) * (0.5 - rank((ts_mean(dollar_volume, 60) / ts_mean(dollar_volume, 250)))))
                  residual IC -0.0282 +0.0267 +0.0025 -0.0012
     inconsistent ((rank(ts_slope(log(close), 60)) - 0.5) * (0.5 - rank((ts_mean(dollar_volume, 10) / ts_mean(dollar_volume, 120)))))
                  residual IC -0.0235 +0.0227 +0.0001 -0.0071
  H9: Some stocks incorporate their own news gradually, so their idiosyncratic returns are positively autocorrelated, while in others short moves are liquidity demand that market makers absorb and that reverses. The model appl
     inconsistent (ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 60) * ts_sum((returns - mkt_ret), 5))
                  residual IC +0.0064 +0.0004 -0.0005 -0.0053
     inconsistent (ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 120) * (returns - mkt_ret))
                  residual IC +0.0147 +0.0017 -0.0027 +0.0069
     inconsistent (((ts_std(ts_sum((returns - mkt_ret), 5), 120) / (ts_std((returns - mkt_ret), 120) * 2.236)) - 1) * ts_sum((returns - mkt_ret), 5))
                  residual IC +0.0117 -0.0066 -0.0071 -0.0039
  H10: Earnings releases and corporate news show up as days with abnormal volume or large opening gaps, and investors with limited attention underreact to them, so prices drift in the direction of the event for weeks. Returns o
     inconsistent ts_sum(where((dollar_volume > (2 * ts_mean(dollar_volume, 60))), (returns - mkt_ret), 0), 60)
                  residual IC -0.0171 +0.0011 -0.0017 -0.0079
     inconsistent ts_sum(where((dollar_volume > (2 * ts_mean(dollar_volume, 60))), log((open / delay(close, 1))), 0), 60)
                  residual IC -0.0037 +0.0064 -0.0004 +0.0075
     inconsistent ts_sum(where((abs(log((open / delay(close, 1)))) > 0.03), (returns - mkt_ret), 0), 60)
                  residual IC +0.0003 +0.0025 +0.0083 +0.0075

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