You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 300, replace up to 5 names a day,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
- Target: return from the close of day t+1 to the close of day t+2, from factors known at the close of day t.
- Data shown to you: up to the end of 2021; Y1, Y2, Y3 are 2019, 2020, 2021. Later periods exist and are never shown
  to you or used to make decisions.
- A candidate joins the library if ALL hold:
  * formula size <= 40 nodes, depth <= 8, look-back <= 252 days, no over-used sub-formula (listed);
  * structural similarity to every library factor < 0.9 (no re-parameterised copies);
  * single-factor Rank IC has the same sign in Y1, Y2, Y3 and mean magnitude >= 0.015;
  * long side works: after flipping the factor to its predictive sign, the top 20% of stocks beat the day's average on
    average over Y1-Y3 (reported as "long bp", basis points per day);
  * it adds information beyond what the model already has: its daily rank is regressed on the principal components of
    the 158 standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position,
    price-volume correlations over 5-60 days) and on every factor already in the library; the residual's Rank IC
    ("residual IC") must have the factor's sign in Y1, Y2 and Y3 and average >= 0.005.
  Candidates that pass join strongest residual first, each one entering the regression before the next is tested.
  Most formulas that look good on their own fail here because the standard features already contain them: aim for
  information those features do not represent (other time scales, event flags, market-relative behaviour, interactions).


== Factor expression language ==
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

== Library: 27 factors in 14 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] RANGE = (high - low) / open | seed
        also: VOLATILITY5, VOLATILITY10, RET_VOL5
  [2] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] XS_RANK_MEAN120 = ts_mean(rank(returns), 120) | Rank IC [0.0064, 0.0302, 0.0115] | long bp [2.66, 10.6, -3.71] | turnover 0.014 | residual IC [0.0043, 0.0251, 0.0035]
  [1] BREADTH_CORR60 = ts_corr(returns, mkt_breadth, 60) | Rank IC [0.0264, 0.0061, 0.0169] | long bp [2.47, -1.87, -0.13] | turnover 0.01 | residual IC [0.0176, 0.0048, 0.0068]
  [1] RANGE_VOV60 = (ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06)) | Rank IC [-0.0258, -0.0293, -0.0036] | long bp [3.44, 10.67, -0.27] | turnover 0.013 | residual IC [-0.0091, -0.0126, -0.0032]
  [1] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0053] | long bp [2.7, 14.37, -1.64] | turnover 0.005 | residual IC [0.0022, 0.0103, 0.0053]
  [1] VOL_AUTOCORR120 = ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120) | Rank IC [-0.0196, -0.0265, -0.0075] | long bp [4.57, 9.48, 2.42] | turnover 0.003 | residual IC [-0.0203, -0.0056, -0.0008]
  [1] ANNUAL_SEASON_RANK = delay(ts_mean(rank(returns), 20), 228) | Rank IC [0.0141, 0.0221, 0.0148] | long bp [3.81, 7.0, 3.94] | turnover 0.068 | residual IC [0.0025, 0.0126, 0.0059]
  [1] WEEKDAY_SEASON = (((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18)) | Rank IC [-0.0178, -0.0114, -0.0231] | long bp [3.39, 5.64, 4.61] | turnover 1.015 | residual IC [-0.0105, -0.0052, -0.0014]

== Hypothesis tree (most recent 40 nodes) ==
  N81 (explore, parent R, round 9): Improving liquidity, meaning falling price impact per unit of traded value against the stock's own past or against peers | tried 3, accepted 0, best |IC| 0.0143
      notes: Liquidity improvement is weak. RANGE_PER_LIQUIDITY_RANK60 has the same sign every year but is just under the bar (0.0143). The impact-trend and impact-rank-shift forms are near zero (<0.008). Keep liquidity only as an ingredient, and use its level rather than its trend.
  N82 (explore, parent R, round 9): Some stocks lead the market: their moves today predict tomorrow's market or breadth, because informed traders act in the | tried 3, accepted 0, best |IC| 0.0077
      notes: All three lead-lag constructs flip in 2020 (LEAD_MKT_CORR120, LEAD_MINUS_LAG_INDEX60, LEAD_BREADTH_COV120). Market-leading behaviour has no stable signal, so prune.
  N83 (explore, parent R, round 9): Trend efficiency (net price progress divided by the total distance travelled) separates orderly accumulation from noisy  | tried 3, accepted 0, best |IC| 0.0060
      notes: EFFICIENCY_SHIFT20_120 is strong raw (-0.016, same sign every year) but redundant (residual about 0). Plain price efficiency flips, and rank path efficiency is weak. Alpha158 already contains trend efficiency, so prune.
  N84 (explore, parent R, round 9): Volume-weighted close location (money flow) shows whether heavy-volume sessions end near the high (buying pressure) or n | tried 3, accepted 0, best |IC| 0.0084
      notes: Money flow flips in 2020, and the close-location/volume correlation is weak (0.006). The money-flow gap was too deep. Volume-weighted close location is not usable, so prune.
  N85 (mutate, parent N62, round 9): Calendar recurrence also shows at monthly and semi-annual lags (Keloharju-style), and seasonality is cleaner once the st | tried 3, accepted 0, best |IC| 0.0129
      notes: The monthly lag flips. The semi-annual lag flips in 2019 but is strong in 2020-2021. Annual intraday seasonality is the same sign every year but weak (0.0129). Only the annual return lag works.
  N86 (mutate, parent N33, round 9): Instead of how persistent a stock's own activity is, how far its trading activity moves with market-wide events (liquidi | tried 3, accepted 0, best |IC| 0.0202
      notes: VOL_MKT_COMMONALITY120 is the strongest raw signal this round (-0.020, same sign every year) but short-only. Breadth-volume correlation is weak, and rank dollar-volume/market correlation flips. Volume commonality flags losers.
  N87 (mutate, parent N9, round 9): Instead of the level or regime of volatility, how volatility splits matters: upside against downside idiosyncratic devia | tried 3, accepted 0, best |IC| 0.0113
      notes: Down/up semivolatility is the same sign every year but weak (0.011). Intraday variance share duplicates ROC0, and VWAP smoothness flips. Splitting volatility adds little.
  N88 (crossover, parent N9, round 9): Consistent cross-sectional outperformance is most informative when it comes with volatility compression: steady relative | tried 3, accepted 0, best |IC| 0.0207
      notes: RANK_IR20 is strong (-0.021) but short-only. The hit-rate plus vol-compression composite is short-only because of 2020. The calm-day hit rate flips. Consistency-of-outperformance signals mark losers, not winners.
  N89 (crossover, parent N62, round 9): Seasonal return patterns are cleaner measured against the market and net of the stock's normal relative drift, so the re | tried 3, accepted 0, best |IC| 0.0108
      notes: Detrended seasonal excess (0.010) and weekday rank net of reversal (0.011) keep their sign every year but are weak. The seasonal index covariance flips. De-trending the seasonal signal dilutes it.
  N90 (crossover, parent N33, round 9): Persistence of cross-sectional standing (do relative winners stay winners from one day to the next) and whether relative | tried 3, accepted 0, best |IC| 0.0108
      notes: Rank autocorrelation is near zero. WIN_STREAK_BALANCE120 is stable but weak (-0.011). Attention-follow flips. Day-to-day persistence of relative standing carries little, so prune.
  N91 (explore, parent R, round 10): The absolute scale and the floor of a stock's trading (liquidity level, not liquidity ratios) are priced among CSI 300 m | tried 3, accepted 0, best |IC| 0.0168
      notes: Liquidity level flips in 2021 (DV_LEVEL120). LIQUID_CALM60 is stable (0.017) but short-only, and DV_FLOOR60 is strong raw (0.017) but redundant. Liquidity level only identifies losers or repeats Alpha158, so prune.
  N92 (explore, parent R, round 10): The shape of a stock's volume distribution (skew, concentration in a few days, heavy upper tail) separates stocks driven | tried 3, accepted 0, best |IC| 0.0093
      notes: Volume-shape factors are negative and strong raw (DV_CONCENTRATION20 -0.017, VOL_TAIL_RATIO60 -0.017) but redundant against the volume-ratio features. Volume skew flips. Prune volume-distribution shape.
  N93 (explore, parent R, round 10): The day can be split into a morning push (VWAP relative to the open) and an afternoon finish (close relative to VWAP). T | tried 3, accepted 0, best |IC| 0.0122
      notes: Morning push is negative every year but weak (0.012). The session-continuation correlation and the morning/afternoon rank gap flip. Splitting the session at VWAP adds nothing, so prune.
  N94 (explore, parent R, round 10): Stocks differ in how their excess returns behave on large market moves in either direction (coskewness or crash sensitiv | tried 3, accepted 0, best |IC| 0.0074
      notes: All three big-move sensitivity factors (excess-magnitude correlation, big-market-day excess, coskewness) flip in 2020. Crash and coskew sensitivity is regime-dependent, so prune.
  N95 (mutate, parent N62, round 10): Instead of calendar seasonality, the drift after information events works on event time: excess returns on abnormal-volu | tried 3, accepted 0, best |IC| 0.0175
      notes: Event-time drift after volume shocks is negative every year. EVENT_DAY_EXCESS60 (0.014) is just under the bar and VOLSHOCK_DRIFT120 (0.017) is short-only. Volume-shock excess returns mark losers and do not pick winners.
  N96 (mutate, parent N33, round 10): Instead of how persistent trading is, a stock's listing seasoning (trading age) matters. Young listings carry IPO overpr | tried 3, accepted 0, best |IC| 0.0084
      notes: Listing age flips in 2020 in every form, including age minus crowding and age minus volatility. Seasoning has no stable signal in CSI 300, so prune.
  N97 (mutate, parent N9, round 10): Instead of the volatility regime itself, the coupling between volume surges and range expansion shows whether price move | tried 3, accepted 0, best |IC| 0.0070
      notes: Volume-range coupling flips or is weak. The rank covariance is stable (-0.018) but redundant (residual about 0). Prune.
  N98 (crossover, parent N9, round 10): Long-horizon trends are more durable when built with low downside risk and when volatility is now compressing, not expan | tried 3, accepted 0, best |IC| 0.0041
      notes: Composites with a long-trend leg are strong raw (0.018) but redundant again, and the rank-mean leg duplicates XS_RANK_MEAN120. This confirms the N80 lesson, so prune.
  N99 (crossover, parent N33, round 10): Persistence of activity and volatility interacts with market co-movement. Stocks whose volatility clusters with the mark | tried 3, accepted 0, best |IC| 0.0112
      notes: Activity and volatility persistence crossed with market co-movement is weak (0.006-0.011) in all three forms, although the down-capture minus volume-persistence form keeps its sign every year.
  N100 (crossover, parent N62, round 10): Annual return seasonality is most useful when combined with the long trend: a stock that is seasonally strong for the co | tried 3, accepted 0, best |IC| 0.0000
      notes: Every seasonality-plus-trend combination was unoriginal (similarity 1.00 with ANNUAL_SEASON_RANK) or empty. Wrapping the accepted seasonal rank does not create a new factor, so seasonal crossovers must use a different carrier.
  N101 (explore, parent R, round 11): Price-limit events are discrete attention and liquidity shocks in A-shares. Stocks that hit limit-down get forced sellin | tried 3, accepted 0, best |IC| 0.0100
      notes: Limit-event counts are negative in every year but weak (LIMIT_BALANCE120 -0.0099, NEAR_LIMITDOWN_FREQ120 -0.010), and the plain limit-down count is near zero. Limit hits are rare in CSI 300, so keep them only as event flags inside other factors.
  N102 (explore, parent R, round 11): Unfilled price gaps, where today's whole range sits above (or below) yesterday's whole range, mark information shocks th | tried 3, accepted 0, best |IC| 0.0065
      notes: Unfilled-gap balance and gap-down frequency flip, and gap-up excess is weak (0.0065). Full-range gaps are too rare among large caps, so prune whole-range gaps and use the continuous overnight gap instead.
  N103 (explore, parent R, round 11): How often a stock closes exactly at its high or low, or opens at its low, reflects persistent one-sided order flow (clos | tried 3, accepted 0, best |IC| 0.0049
      notes: Close-at-high, close-at-low and open-at-low frequencies all flip (2021 reverses). The frequency of extreme closes carries no stable signal, so prune.
  N104 (explore, parent R, round 11): The robust centre and lower tail of a stock's market-relative daily return distribution measure steady outperformance wi | tried 3, accepted 0, best |IC| 0.0115
      notes: EXCESS_MEDIAN120 is strong raw (0.012-0.032) but redundant (residual about 0), and mean-minus-median is redundant too. The lower quantile is stable but weak (0.0115). Robust excess-return location is already in Alpha158 and XS_RANK_MEAN120.
  N105 (mutate, parent N62, round 11): Instead of calendar recurrence, investors anchor on the 52-week price range. Stocks near their annual high are underreac | tried 3, accepted 0, best |IC| 0.0119
      notes: 52-week-high proximity has the same sign every year but is weak (0.0119), while range position and days-since-high flip in 2021. The 52-week anchor is mostly a 2020 effect, so prune.
  N106 (mutate, parent N33, round 11): Instead of how persistent volume is, what matters is how much volume appears at price extremes. Heavy volume at fresh lo | tried 3, accepted 0, best |IC| 0.0022
      notes: Volume at fresh 20-day highs or lows flips in all three forms. Volume at price extremes is not usable, so prune.
  N107 (mutate, parent N9, round 11): Instead of the level or regime of volatility, what matters is its composition. Volatility from a few jumps reflects disc | tried 3, accepted 0, best |IC| 0.0118
      notes: Jump share and bipower ratio are near zero. The 3-sigma count is negative every year but weak (0.0118). Volatility composition adds little beyond volatility level.
  N108 (crossover, parent N62, round 11): Seasonal return recurrence is more reliable when it is risk-adjusted and when the seasonal window was calm. A weekday-re | tried 3, accepted 0, best |IC| 0.0145
      notes: SEASON_SHARPE228 keeps its sign every year and nearly clears the bar (0.0145); the seasonal minus vol-regime rank is strong raw (0.019) but redundant. Risk scaling helps the seasonal carrier slightly, but vol-regime legs are absorbed.
  N109 (crossover, parent N33, round 11): How persistent a stock's market linkage is (stable correlation, persistent idiosyncratic returns) separates firms with s | tried 3, accepted 0, best |IC| 0.0108
      notes: Correlation instability is weak, the minimum index correlation is strong only in 2019, and excess autocorrelation flips. Persistence of market linkage has no stable signal, so prune.
  N110 (crossover, parent N9, round 11): Volatility split by its market link (the idiosyncratic share of variance, and downside versus upside volatility conditio | tried 3, accepted 0, best |IC| 0.0096
      notes: Idiosyncratic share is negative every year but weak (0.0096). Down-market volatility asymmetry and index beta flip in 2021. Splitting volatility by market link is regime-dependent, so prune.
  N111 (explore, parent R, round 12): Returns earned overnight (close to next open) and during the session come from different investor groups; in A-shares, p | tried 3, accepted 0, best |IC| 0.0128
  N112 (explore, parent R, round 12): Lottery demand: retail investors overpay for stocks with extreme recent single-day gains, so stocks without large positi | tried 3, accepted 0, best |IC| 0.0199
  N113 (explore, parent R, round 12): How the session responds to the opening gap (gap continuation versus gap fill) reveals whether overnight information is  | tried 3, accepted 0, best |IC| 0.0059
  N114 (explore, parent R, round 12): Where the stock opens relative to the previous day's range and VWAP measures auction-time pressure from overnight order  | tried 3, accepted 0, best |IC| 0.0093
  N115 (mutate, parent N62, round 12): Instead of calendar recurrence, the speed at which a stock absorbs market-wide news (price delay, Hou-Moskowitz) matters | tried 3, accepted 0, best |IC| 0.0140
  N116 (mutate, parent N33, round 12): Instead of how persistent a stock's own volume is, whether its liquidity standing moves with its return standing in the  | tried 3, accepted 0, best |IC| 0.0091
  N117 (mutate, parent N9, round 12): Instead of the level or regime of raw volatility, the volatility of a stock's cross-sectional standing (how much its dai | tried 3, accepted 0, best |IC| 0.0160
  N118 (crossover, parent N62, round 12): Annual seasonality measured on a different carrier (the raw year-ago forward price path and its smoothness) works best w | tried 3, accepted 0, best |IC| 0.0123
  N119 (crossover, parent N5, round 12): Long-horizon relative strength measured net of the market, and especially strength built on down-market days, is more du | tried 3, accepted 0, best |IC| 0.0106
  N120 (crossover, parent N33, round 12): A trend's quality (not its level) is confirmed when trading activity grows steadily with it: price slope and traded-valu | tried 3, accepted 0, best |IC| 0.0103

== Over-used sub-formulas (rejected) ==
  ((high - low) / vwap)
  ((high / low) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  (ts_mean(volume, 20) + 1)
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))
  ts_mean(rank(returns), 20)

== Ledger: 360 candidates: unstable 146, weak 141, redundant 26, short_only 18, unoriginal 15, accepted 7, invalid 5, too_complex 1, empty 1 ==

== Previous round (12) ==
  [N111] OVERNIGHT_DRIFT60 = ts_mean(((returns - ((close - open) / open)) - mkt_ret), 60)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N111] OVERNIGHT_MINUS_INTRADAY120 = (rank(ts_sum((returns - ((close - open) / open)), 120)) - rank(ts_sum(((close - open) / open), 120)))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N111] OVERNIGHT_RANK_MEAN60 = ts_mean(rank(((open - delay(close, 1)) / delay(close, 1))), 60)  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC [0.0162, 0.0142, 0.0081]
  [N112] LOTTERY_MAX20 = ts_max((returns - mkt_ret), 20)  -> short_only (top-quintile excess {'y2019': -1.65, 'y2020': -4.54, 'y2021': 0.81} bp/day: no long-side signal); Rank IC [-0.0247, -0.0111, -0.0239]; long bp [-1.65, -4.54, 0.81]; turnover 0.037
  [N112] UPPER_TAIL_Q95_60 = ts_quantile((returns - mkt_ret), 60, 0.95)  -> short_only (top-quintile excess {'y2019': -3.21, 'y2020': -7.4, 'y2021': 1.3} bp/day: no long-side signal); Rank IC [-0.0182, -0.0041, -0.023]; long bp [-3.21, -7.4, 1.3]; turnover 0.009
  [N112] TAIL_ASYMMETRY20 = (ts_max(returns, 20) + ts_min(returns, 20))  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC [-0.0062, -0.0063, -0.0089]
  [N113] GAP_SESSION_CORR120 = ts_corr(((open - delay(close, 1)) / delay(close, 1)), ((close - open) / open), 120)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N113] GAP_FILL_FREQ60 = ts_mean(((sign((open - delay(close, 1))) * sign((close - open))) < 0), 60)  -> weak (mean |Rank IC| 0.0059 < 0.015); Rank IC [-0.0063, -0.0013, -0.0101]
  [N113] UPGAP_HOLD60 = ts_mean(where((open > delay(close, 1)), ((close - open) / open), 0), 60)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N114] OPEN_LOC_PREV_RANGE20 = ts_mean(((open - delay(low, 1)) / ((delay(high, 1) - delay(low, 1)) + 1e-06)), 20)  -> weak (mean |Rank IC| 0.0064 < 0.015); Rank IC [-0.0075, -0.002, -0.0097]
  [N114] OPEN_BREAK_BALANCE60 = (ts_mean((open > delay(high, 1)), 60) - ts_mean((open < delay(low, 1)), 60))  -> weak (mean |Rank IC| 0.0032 < 0.015); Rank IC [0.0021, 0.0041, 0.0033]
  [N114] OPEN_VS_PREV_VWAP20 = ts_mean(((open - delay(vwap, 1)) / delay(vwap, 1)), 20)  -> weak (mean |Rank IC| 0.0093 < 0.015); Rank IC [-0.0126, -0.0021, -0.0132]
  [N115] PRICE_DELAY120 = (ts_corr(returns, delay(mkt_ret, 1), 120) - ts_corr(returns, mkt_ret, 120))  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [-0.0268, -0.0056, -0.0097]
  [N115] LAGGED_MKT_EXCESS_COV60 = (ts_cov((returns - mkt_ret), delay(mkt_ret, 1), 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-08))  -> weak (mean |Rank IC| 0.0076 < 0.015); Rank IC [-0.0112, -0.0047, -0.0068]
  [N115] LAGGED_BREADTH_CORR120 = ts_corr((returns - mkt_ret), delay(mkt_breadth, 1), 120)  -> weak (mean |Rank IC| 0.0120 < 0.015); Rank IC [-0.0231, -0.005, -0.0078]
  [N116] RANK_RET_DV_CORR120 = ts_corr(rank(returns), rank(dollar_volume), 120)  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC [-0.0176, -0.0035, -0.0063]
  [N116] DV_RANK_ON_DOWN_DAYS120 = (ts_mean(where((returns < mkt_ret), rank(dollar_volume), 0), 120) - ts_mean(where((returns > mkt_ret), rank(dollar_volume), 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0111, 0.0118, 0.0]
  [N116] VOLUME_RANGE_POS250 = ((ts_mean(dollar_volume, 20) - ts_min(dollar_volume, 250)) / ((ts_max(dollar_volume, 250) - ts_min(dollar_volume, 250)) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0012, 0.0152, -0.018]
  [N117] RANK_RET_STD60 = ts_std(rank(returns), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0125, 0.0, -0.0209]
  [N117] RANK_EXTREMITY60 = ts_mean(((rank(returns) > 0.9) + (rank(returns) < 0.1)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0047, -0.0156, 0.0176]
  [N117] RANK_STD_SHIFT20_120 = (ts_std(rank(returns), 20) - ts_std(rank(returns), 120))  -> short_only (top-quintile excess {'y2019': -0.27, 'y2020': -4.18, 'y2021': 3.05} bp/day: no long-side signal); Rank IC [-0.0187, -0.0094, -0.02]; long bp [-0.27, -4.18, 3.05]; turnover 0.039
  [N118] YEARAGO_FWD_RET = ((delay(close, 230) / delay(close, 250)) - 1)  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [0.0072, 0.0153, 0.0073]
  [N118] SEASON_SHARPE_X_TREND_RSQ = (rank((delay(ts_mean((returns - mkt_ret), 20), 228) / (delay(ts_std(returns, 20), 228) + 0.001))) * ts_rsquare(close, 120))  -> weak (mean |Rank IC| 0.0123 < 0.015); Rank IC [0.0118, 0.0166, 0.0086]
  [N118] YEARAGO_SEASON_SLOPE = (delay(ts_slope(close, 20), 228) / (delay(close, 248) + 1e-06))  -> redundant (residual IC [-0.0019, 0.0016, 0.003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0148, 0.021, 0.0124]; long bp [5.03, 8.61, 5.44]; turnover 0.018
  [N119] IDIO_MOM_IR120 = (delay(ts_mean((returns - mkt_ret), 100), 20) / (ts_std((returns - mkt_ret), 120) + 0.0001))  -> weak (mean |Rank IC| 0.0106 < 0.015); Rank IC [0.0025, 0.0244, 0.0048]
  [N119] DOWNMKT_EXCESS_SUM250 = ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0087, 0.0083, 0.0091]
  [N119] REL_STRENGTH_RSQ60 = (ts_rsquare(ts_sum((returns - mkt_ret), 120), 60) * sign(ts_slope(ts_sum((returns - mkt_ret), 120), 60)))  -> weak (mean |Rank IC| 0.0055 < 0.015); Rank IC [-0.0071, -0.0032, -0.0063]
  [N120] PRICE_DV_SLOPE_CORR120 = ts_corr((ts_slope(close, 20) / close), (ts_slope(dollar_volume, 20) / (ts_mean(dollar_volume, 20) + 1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0141, -0.0162, 0.0138]
  [N120] TREND_RSQ_PER_DV_DISP120 = (ts_rsquare(close, 120) / ((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1)) + 0.1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0234, 0.0131, -0.0099]
  [N120] ABSRET_CLUSTER_X_RSQ = (rank(ts_rsquare(close, 60)) - rank(ts_corr(abs(returns), delay(abs(returns), 1), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0159, 0.0149, 0.0]

== Your task (round 13) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x mutate N9: Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression breakouts that predict f | factors: ['(ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))', '(ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06))', '(ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06))']
   - 1 x crossover N62 x N10: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Consistency of cross-sectional outperformance (how often and how stably a stock ranks high]
   - 1 x crossover N33 x N5: [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus] x [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p]
   - 1 x crossover N62 x N9: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain]
   - explore: a new mechanism that no family in the library covers (parent "R").
   - mutate (orthogonal): read the given node's hypothesis and factors, then propose a DIFFERENT market mechanism
     that uses different fields or a different time scale, so that its factors are unlikely to correlate with the
     parent's. Do not re-parameterise the parent.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Look at the library table: full families (original rule) are closed; under-represented themes (for example volume-price
   interaction, intraday structure open/high/low/close, liquidity, volatility regimes, gaps, trend quality,
   cross-sectional relative strength) are where new factors can still join.
3. For every factor, "mechanism" must say in one sentence how the formula tests the hypothesis and why the
   top-ranked stocks should outperform.

Reply with a single JSON object and nothing else:
{
  "notes": [{"node": "N3", "note": "..."}],
  "expansions": [
    {"op": "explore|mutate|crossover", "parent": "R or node id", "second_parent": "node id for crossover, else empty",
      "hypothesis": "one or two sentences", "reason": "why it should predict returns",
      "factors": [{"name": "UPPER_CASE", "expression": "...", "mechanism": "..."}]}
  ]
}
