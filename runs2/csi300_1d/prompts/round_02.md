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

== Diagnostics of the current model (2016-2019, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.076, Y2 +0.053, Y3 +0.044, Y4 +0.040
    low liquidity                +0.047    high liquidity               +0.062
    low volatility               +0.046    high volatility              +0.050
    low recent return            +0.057    high recent return           +0.047
    after a rising market        +0.049    after a falling market       +0.058

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y4 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                        -0.007 -0.016 +0.012 +0.007 | +0.010 | -0.012 | +0.009 | -0.005 | -0.004 | -0.005 | -0.008 | +0.007
    5-day return                                        -0.022 +0.001 +0.002 +0.004 | +0.006 | -0.013 | +0.015 | -0.006 | -0.007 | -0.004 | +0.000 | -0.008
    20-day return                                       -0.025 +0.016 +0.010 -0.007 | -0.002 | -0.000 | +0.019 | -0.005 | +0.007 | -0.010 | +0.002 | -0.006
    return from 120 to 20 days ago                      -0.018 +0.029 +0.015 +0.000 | +0.002 | +0.006 | +0.013 | +0.013 | +0.008 | +0.012 | -0.005 | +0.019
    overnight gap, 20-day mean                          -0.005 +0.009 +0.008 +0.003 | +0.002 | +0.009 | +0.011 | +0.002 | +0.004 | +0.007 | +0.002 | +0.005
    intraday return, 20-day mean                        -0.021 +0.013 +0.003 -0.012 | -0.004 | -0.005 | +0.010 | -0.006 | -0.008 | -0.009 | -0.001 | -0.008
    daily range, 20-day mean                            -0.020 +0.004 -0.006 -0.012 | -0.005 | -0.015 | -0.013 | -0.009 | +0.000 | -0.020 | -0.027 | +0.011
    volatility, 20 days                                 -0.013 +0.004 -0.000 -0.010 | -0.003 | -0.011 | -0.004 | -0.009 | +0.002 | -0.015 | -0.019 | +0.011
    volatility relative to the pool, 20 days            -0.036 +0.009 -0.003 -0.015 | -0.015 | -0.014 | -0.006 | -0.015 | -0.007 | -0.019 | -0.026 | +0.005
    correlation with the pool, 60 days                  +0.032 -0.016 +0.002 +0.017 | +0.015 | +0.007 | +0.001 | +0.014 | +0.009 | +0.007 | +0.015 | +0.002
    volume / 60-day average volume                      -0.004 +0.011 +0.012 -0.013 | -0.006 | +0.005 | +0.005 | -0.000 | +0.001 | -0.003 | +0.003 | -0.001
    traded value, 20-day mean (size proxy)              -0.020 +0.013 +0.001 +0.009 | +0.003 | -0.004 | +0.013 | +0.002 | +0.001 | +0.002 | -0.007 | +0.009
    close location in the day's range, 10-day mean      -0.004 +0.008 +0.006 +0.001 | +0.010 | -0.005 | +0.017 | -0.006 | +0.005 | -0.003 | +0.002 | +0.004
    distance to the 250-day high                        -0.021 +0.036 +0.018 +0.009 | +0.005 | +0.010 | +0.021 | +0.010 | +0.011 | +0.018 | +0.010 | +0.011
    limit-up closes, 60 days                            -0.017 -0.006 -0.006 -0.007 | -0.000 | -0.008 | -0.004 | -0.010 | -0.005 | -0.013 | -0.019 | +0.003
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 1: 8 accepted of 30.
  H1: Retail investors, who dominate A-share turnover, buy lottery-like stocks with large idiosyncratic swings, especially when a rising market raises their risk appetite. These stocks become temporarily overpriced and underpe
     inconsistent (-(rank(ts_std((returns - mkt_ret), 20))) * rank(ts_mean(mkt_breadth, 5)))
                  residual IC +0.0336 -0.0072 +0.0058 +0.0182
     inconsistent (-(rank(ts_max((returns - mkt_ret), 20))) * rank(ts_sum(mkt_ret, 10)))
                  residual IC +0.0305 -0.0076 +0.0042 +0.0148
     absorbed     -(ts_skew((returns - mkt_ret), 60))
                  residual IC +0.0117 +0.0046 +0.0023 +0.0092
  H2: Information that arrives gradually, as many small moves rather than a few jumps, receives limited attention from investors, so prices underreact and drift. The model sees raw momentum but not how continuously it was earn
     inconsistent (sign(delay(delta(log(close), 100), 20)) * delay(ts_mean(sign((returns - mkt_ret)), 100), 20))
                  residual IC -0.0135 -0.0204 -0.0096 +0.0005
     accepted     delay(ts_sum((returns - mkt_ret), 100), 20)
                  residual IC +0.0005 +0.0308 +0.0197 +0.0027  (tuned to delay(ts_sum((returns - mkt_ret), 120), 20))
     inconsistent (delay(ts_sum((returns - mkt_ret), 100), 20) / delay(ts_std((returns - mkt_ret), 100), 20))
                  residual IC +0.0000 +0.0329 +0.0188 +0.0024
  H3: Institutionally held, market-sensitive stocks that sell off with broad deleveraging trade far below their annual high for non-fundamental reasons, and they recover as forced selling ends. Retail anchoring to the high mak
     accepted     (rank((ts_max(high, 250) / close)) * rank(ts_corr(returns, mkt_ret, 60)))
                  residual IC +0.0001 +0.0012 +0.0066 +0.0173
     inconsistent (rank((ts_max(high, 250) / close)) * rank(-(ts_std(returns, 20))))
                  residual IC -0.0125 +0.0064 -0.0010 +0.0005
     inconsistent (ts_argmax(close, 250) - ts_argmax(close, 60))
                  residual IC -0.0029 +0.0160 +0.0015 +0.0188
  H4: Stocks whose returns are mostly idiosyncratic are driven by retail noise and attention, while stocks that move with the market are priced by institutions. Downside co-movement in particular signals institutional ownershi
     inconsistent (-(ts_std((returns - mkt_ret), 60)) / ts_std(returns, 60))
                  residual IC +0.0233 -0.0143 -0.0008 +0.0145
     inconsistent ts_corr(where((mkt_ret < 0), returns, 0), where((mkt_ret < 0), mkt_ret, 0), 60)
                  residual IC +0.0163 -0.0176 -0.0013 +0.0118
     accepted     (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))
                  residual IC +0.0310 +0.0007 +0.0059 +0.0166
  H5: Hitting the price limit attracts retail attention, and limit-chasing traders overbid on the following days, especially in hot markets. Without that crowd the price reverts, and the overshoot grows with abnormal turnover.
     accepted     (-(ts_sum(limit_up, 20)) * ts_mean(mkt_breadth, 5))
                  residual IC +0.0132 +0.0063 +0.0059 +0.0100  (tuned to (-(ts_sum(limit_up, 250)) * ts_mean(mkt_breadth, 15)))
     inconsistent (-(rank(ts_sum(limit_up, 60))) * rank((volume / ts_mean(volume, 60))))
                  residual IC -0.0053 +0.0065 +0.0108 +0.0065
     inconsistent (-(rank((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)))) * rank(ts_sum(mkt_ret, 5)))
                  residual IC +0.0120 -0.0090 -0.0128 +0.0107
  H6: A wide intraday range with little net close-to-close progress indicates speculative churning by day-traders. After a run-up such churning signals distribution from informed holders to retail buyers, and the price subsequ
     inconsistent (-(rank(ts_mean(((high - low) / close), 20))) * rank(ts_sum(returns, 20)))
                  residual IC +0.0143 -0.0031 +0.0095 +0.0073
     absorbed     (-(ts_mean(log((high / low)), 20)) / ts_std(returns, 20))
                  residual IC +0.0144 +0.0024 +0.0064 +0.0060
     inconsistent (-(rank(ts_mean(((high - max(open, close)) / close), 10))) * rank(ts_mean(mkt_breadth, 10)))
                  residual IC +0.0182 -0.0017 +0.0031 +0.0140
  H7: Institutions trade on news overnight and at the open, while retail trading dominates the session and pushes intraday prices in the direction of the crowd. A stock whose overnight returns are positive and intraday returns
     inconsistent (ts_mean(((open / delay(close, 1)) - 1), 20) - ts_mean(((close / open) - 1), 20))
                  residual IC +0.0181 -0.0060 +0.0062 +0.0144
     accepted     -(ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 40))
                  residual IC -0.0135 -0.0028 -0.0112 -0.0113  (tuned to -(ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 20)))
     inconsistent -(ts_corr(((close / open) - 1), mkt_ret, 20))
                  residual IC -0.0362 +0.0085 -0.0068 -0.0219
  H8: Market-relative price moves on low volume are liquidity shocks that reverse, while moves on high volume carry information and persist. Short-term reversal is therefore conditional on volume, and on being idiosyncratic ra
     inconsistent -(ts_sum(((returns - mkt_ret) * (volume < ts_mean(volume, 20))), 5))
                  residual IC +0.0051 -0.0035 -0.0041 +0.0016
     inconsistent -(ts_sum(((returns - mkt_ret) / (volume / ts_mean(volume, 60))), 5))
                  residual IC +0.0161 -0.0001 -0.0016 +0.0000
     inconsistent (-(rank(ts_sum((returns - mkt_ret), 3))) * rank(ts_mean(dollar_volume, 20)))
                  residual IC -0.0062 +0.0067 +0.0153 +0.0091
  H9: Closing above the day's VWAP reflects late-session buying by momentum and retail traders, which creates temporary price pressure. Closing below VWAP reflects late selling that reverts once the pressure stops.
     accepted     -(ts_mean(log((close / vwap)), 5))
                  residual IC +0.0201 +0.0138 +0.0133 +0.0040
     inconsistent (-(rank(ts_mean(log((close / vwap)), 10))) * rank(ts_mean(mkt_breadth, 5)))
                  residual IC +0.0255 -0.0016 +0.0089 +0.0034
     inconsistent -(ts_slope(log((close / vwap)), 20))
                  residual IC +0.0164 +0.0179 +0.0092 -0.0015
  H10: Recently listed stocks and stocks resuming after long suspensions carry information and valuation uncertainty, which draws speculative retail demand and leaves them overpriced. As the stock matures and uncertainty resolv
     accepted     rank(log(age))
                  residual IC +0.0130 +0.0202 +0.0115 +0.0021
     accepted     -(ts_sum(suspended, 120))
                  residual IC +0.0150 +0.0096 +0.0234 +0.0053  (tuned to -(ts_sum(suspended, 250)))
     inconsistent (-(rank(-(log(age)))) * rank(ts_std(returns, 20)))
                  residual IC -0.0005 -0.0011 +0.0048 -0.0030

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

== Your task (round 2) ==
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