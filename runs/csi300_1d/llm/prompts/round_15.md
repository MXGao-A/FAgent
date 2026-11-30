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
      notes: Any formula containing (close-open)/open is unoriginal against ROC0. The pure overnight rank mean is positive every year but weak (0.0128). The overnight split only works without the intraday leg, and it is still weak, so prune.
  N112 (explore, parent R, round 12): Lottery demand: retail investors overpay for stocks with extreme recent single-day gains, so stocks without large positi | tried 3, accepted 0, best |IC| 0.0199
      notes: Lottery-demand factors are negative in 2019 and 2021 but short-only: LOTTERY_MAX20 -0.025 and Q95 -0.018 have no long-side edge, and tail asymmetry is weak. Extreme-gain avoidance marks losers, so prune.
  N113 (explore, parent R, round 12): How the session responds to the opening gap (gap continuation versus gap fill) reveals whether overnight information is  | tried 3, accepted 0, best |IC| 0.0059
      notes: Gap-response factors that use the session return are unoriginal (ROC0). Gap-fill frequency is weak (0.006). Prune gap continuation.
  N114 (explore, parent R, round 12): Where the stock opens relative to the previous day's range and VWAP measures auction-time pressure from overnight order  | tried 3, accepted 0, best |IC| 0.0093
      notes: Open location against the previous range or VWAP is negative most years but weak (<0.01). Open-break balance is near zero. Prune auction-pressure measures.
  N115 (mutate, parent N62, round 12): Instead of calendar recurrence, the speed at which a stock absorbs market-wide news (price delay, Hou-Moskowitz) matters | tried 3, accepted 0, best |IC| 0.0140
      notes: Price delay and lagged-market sensitivity are negative every year (PRICE_DELAY120 0.014, LAGGED_BREADTH 0.012), but the signal is concentrated in 2019 and stays under the bar. This is a borderline ingredient, not a carrier.
  N116 (mutate, parent N33, round 12): Instead of how persistent a stock's own volume is, whether its liquidity standing moves with its return standing in the  | tried 3, accepted 0, best |IC| 0.0091
      notes: Return-liquidity rank coupling is negative but weak (0.009). Down-day DV rank and DV range position flip. Prune liquidity-standing co-movement.
  N117 (mutate, parent N9, round 12): Instead of the level or regime of raw volatility, the volatility of a stock's cross-sectional standing (how much its dai | tried 3, accepted 0, best |IC| 0.0160
      notes: The volatility of rank standing flips (RANK_RET_STD60, extremity). The std shift is negative every year but short-only. Rank-vol marks losers, so prune.
  N118 (crossover, parent N62, round 12): Annual seasonality measured on a different carrier (the raw year-ago forward price path and its smoothness) works best w | tried 3, accepted 0, best |IC| 0.0123
      notes: The year-ago forward slope is strong raw (0.015-0.021) and long-side positive, but redundant. The plain year-ago return and the Sharpe times trend-R2 form are weak. The year-ago price path is already covered by the library seasonal rank, so seasonality needs a non-return field (volume or volatility)
  N119 (crossover, parent N5, round 12): Long-horizon relative strength measured net of the market, and especially strength built on down-market days, is more du | tried 3, accepted 0, best |IC| 0.0106
      notes: Idiosyncratic momentum IR is weak and 2020-only. Down-market excess flips, and the relative-strength R2 is weak. Net-of-market long-horizon strength adds nothing over MOM_250_20, so prune.
  N120 (crossover, parent N33, round 12): A trend's quality (not its level) is confirmed when trading activity grows steadily with it: price slope and traded-valu | tried 3, accepted 0, best |IC| 0.0103
      notes: All three trend-quality and activity forms flip in 2021, despite strong 2019-2020 values (TREND_RSQ_PER_DV_DISP 0.023). Trend R-squared is regime-dependent, so avoid it as a leg.
  N121 (explore, parent R, round 13): Capital-gains overhang: the distance between price and the turnover-weighted average cost basis of holders drives dispos | tried 3, accepted 0, best |IC| 0.0058
      notes: Capital-gains overhang flips in 2020 at 120 and 250 days. The cost-basis shift is positive every year (0.009-0.028) but redundant with the momentum features. VWAP cost basis repeats trend, so prune.
  N122 (explore, parent R, round 13): Variance ratios (multi-day return variance relative to scaled daily variance) separate stocks whose daily moves are nois | tried 3, accepted 0, best |IC| 0.0057
      notes: Variance ratios on raw and excess returns flip or are near zero (<0.005). Multi-day autocorrelation measured through variance ratios has no stable signal, so prune.
  N123 (explore, parent R, round 13): Information discreteness (frog in the pan): relative strength built from many small daily gains is underreacted to, whil | tried 3, accepted 0, best |IC| 0.0055
      notes: The excess hit rate and the clipped excess momentum are strong raw (0.026-0.040) but redundant, and their residual flips in 2020-2021. Information discreteness is already in the momentum features. The sign-interaction form flips.
  N124 (explore, parent R, round 13): Returns earned on quiet, below-median-volume days reflect slow informed accumulation without attention, while returns on | tried 3, accepted 0, best |IC| 0.0106
      notes: The quiet-day excess return is redundant, the quiet-minus-loud form keeps its sign but is weak (0.0106), and the quiet-day rank flips. Splitting returns by volume regime does not add a stable long signal.
  N125 (mutate, parent N62, round 13): Instead of return seasonality, predictable attention events (earnings announcements, AGMs, dividend dates) recur at annu | tried 3, accepted 0, best |IC| 0.0142
      notes: Annual dollar-volume seasonality flips. The quarterly 52-day volume recurrence keeps its sign but is weak (0.0142, with 2020 near zero). Attention-event recurrence is a borderline ingredient only.
  N126 (mutate, parent N33, round 13): Instead of how persistent a stock's trading is, its long-run growth in investor recognition (a trend in traded value or  | tried 3, accepted 0, best |IC| 0.0106
      notes: Long-run growth in traded value flips. Turnover growth is negative every year but weak (0.0106). Investor-recognition trends are not a carrier, so prune.
  N127 (mutate, parent N9, round 13): Instead of the volatility regime, the gap between intraday range volatility and close-to-close volatility measures intra | tried 3, accepted 0, best |IC| 0.0146
      notes: The ratio of range to close-to-close volatility flips. The range-to-excess-volatility form is positive in 2019-2020 but near zero in 2021 (0.0146). There is a borderline intraday-noise ingredient, but it is concentrated in two years.
  N128 (crossover, parent N62, round 13): Annual seasonality is better measured by how consistently the stock beat the market during the year-ago version of the c | tried 3, accepted 0, best |IC| 0.0148
      notes: The seasonal hit rate (0.0127) and the seasonal median excess return (0.0148) keep their sign every year but stay just under the bar, and the top-half share is empty. The median carrier is the most robust seasonal carrier other than the ts_sum one and is worth crossing.
  N129 (crossover, parent N33, round 13): Long-horizon momentum lasts when it was built without heavy trading activity: momentum earned on quiet days, or in winne | tried 3, accepted 0, best |IC| 0.0019
      notes: Quiet-day momentum and the low-volume winner are strong raw (0.017-0.035) but redundant with momentum. One form was invalid because its look-back was over 252 days. Volume-conditioned momentum adds nothing beyond MOM_250_20.
  N130 (crossover, parent N62, round 13): Annual seasonality in volatility predicts upcoming uncertainty-resolution events. A stock entering a seasonally volatile | tried 3, accepted 0, best |IC| 0.0137
      notes: Seasonal volatility and range expectations are positive every year but weak (0.006-0.009). Seasonal excess scaled by volatility is stable (0.0137) but under the bar, which shows that volatility scaling helps seasonal carriers only slightly.
  N131 (explore, parent R, round 14): Stocks differ in their loading on the spread between the cap-weighted benchmark and the equal-weighted pool (the large-c | tried 3, accepted 0, best |IC| 0.0141
  N132 (explore, parent R, round 14): The serial correlation of a stock's own market-relative daily returns measures whether its price impact is transient (ne | tried 3, accepted 0, best |IC| 0.0060
  N133 (explore, parent R, round 14): Days when the benchmark and market breadth diverge (the index rises on narrow breadth, or falls while most stocks rise)  | tried 3, accepted 0, best |IC| 0.0132
  N134 (explore, parent R, round 14): The lead-lag link between abnormal volume and the next day's market-relative return measures whether a stock's volume ca | tried 3, accepted 0, best |IC| 0.0123
  N135 (mutate, parent N62, round 14): Instead of return recurrence, recurring weekly attention and activity cycles (volume, range and liquidity standing on th | tried 3, accepted 0, best |IC| 0.0020
  N136 (mutate, parent N33, round 14): Instead of how persistent volume is, where the volume trades within the day's range matters: volume-weighted close locat | tried 3, accepted 0, best |IC| 0.0147
  N137 (mutate, parent N9, round 14): Instead of the volatility regime, the noise in where the close prints relative to the day's VWAP measures closing-auctio | tried 3, accepted 0, best |IC| 0.0135
  N138 (crossover, parent N33, round 14): Consistent cross-sectional outperformance is most informative when it does not come with persistent, crowded trading. St | tried 3, accepted 0, best |IC| 0.0028
  N139 (crossover, parent N62, round 14): Year-ago seasonal strength, measured robustly with the median excess return, is more reliable for stocks that are now in | tried 3, accepted 0, best |IC| 0.0173
  N140 (crossover, parent N62, round 14): Seasonal strength measured by the robust year-ago median excess return is confirmed when the stock is also near its 52-w | tried 3, accepted 0, best |IC| 0.0110

== Over-used sub-formulas (rejected) ==
  ((high - low) / vwap)
  ((high / low) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  (ts_mean(volume, 20) + 1)
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  ts_mean(rank(returns), 20)
  ts_std((returns - mkt_ret), 120)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 420 candidates: unstable 173, weak 158, redundant 37, short_only 19, unoriginal 15, accepted 7, invalid 6, empty 3, too_complex 2 ==

== Previous round (14) ==
  [N131] IDX_TILT_CORR120 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0174, 0.0225, -0.0078]
  [N131] IDX_TILT_BETA240 = (ts_cov((returns - mkt_ret), (index_ret - mkt_ret), 240) / ((ts_std((index_ret - mkt_ret), 240) * ts_std((index_ret - mkt_ret), 240)) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0197, 0.0245, -0.0019]
  [N131] IDX_LAG_DAY_EXCESS120 = ts_mean(where((index_ret < mkt_ret), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0232, -0.0137, 0.0018]
  [N132] EXCESS_AC1_120 = ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0057, -0.008, 0.0015]
  [N132] EXCESS_AC5_240 = ts_corr(ts_mean((returns - mkt_ret), 5), delay(ts_mean((returns - mkt_ret), 5), 5), 240)  -> weak (mean |Rank IC| 0.0060 < 0.015); Rank IC [-0.008, -0.0033, -0.0068]
  [N132] AC_COND_REVERSAL = (-1 * (ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 120) * ts_mean((returns - mkt_ret), 3)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0012, 0.0006, 0.0012]
  [N133] NARROW_RALLY_EXCESS120 = ts_mean(where(((index_ret > 0) * (mkt_breadth < 0.5)), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0082, 0.0266, -0.0054]
  [N133] BROAD_DIP_EXCESS120 = ts_mean(where(((index_ret < 0) * (mkt_breadth > 0.5)), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0122, -0.031, 0.0035]
  [N133] DIVERGENCE_EXCESS250 = ts_mean(where((((index_ret > 0) * (mkt_breadth < 0.5)) + ((index_ret < 0) * (mkt_breadth > 0.5))), (returns - mkt_ret), 0), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0143, 0.025, -0.0111]
  [N134] VOL_LEADS_RET120 = ts_corr(delay((volume / ts_mean(volume, 20)), 1), (returns - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.012, 0.0036, -0.0003]
  [N134] RET_LEADS_VOL120 = ts_corr(delay((returns - mkt_ret), 1), (volume / ts_mean(volume, 20)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0189, -0.0187, 0.0008]
  [N134] DV_RANK_LEAD120 = ts_corr(delay(delta(rank(dollar_volume), 1), 1), rank(returns), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0019, 0.0063, -0.0061]
  [N135] WEEKDAY_VOL_SEASON = ((((delay(volume, 3) + delay(volume, 8)) + delay(volume, 13)) + delay(volume, 18)) / ((ts_mean(volume, 20) * 4) + 1))  -> weak (mean |Rank IC| 0.0020 < 0.015); Rank IC [-0.0023, -0.0028, -0.001]
  [N135] WEEKDAY_RANGE_SEASON = ((((delay(((high - low) / close), 3) + delay(((high - low) / close), 8)) + delay(((high - low) / close), 13)) + delay(((high - low) / close), 18)) / ((ts_mean(((high - low) / close), 60) * 4) + 0.0001))  -> too_complex (size 43 / depth 8)
  [N135] WEEKDAY_DVRANK_SEASON = (((((delay(rank(dollar_volume), 3) + delay(rank(dollar_volume), 8)) + delay(rank(dollar_volume), 13)) + delay(rank(dollar_volume), 18)) / 4) - ts_mean(rank(dollar_volume), 60))  -> redundant (residual IC [-0.0026, 0.0166, -0.0082] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0162, -0.0087, -0.0207]; long bp [1.05, -0.34, 1.68]; turnover 0.267
  [N136] CMF60 = (ts_sum(((((close - low) - (high - close)) / ((high - low) + 0.0001)) * volume), 60) / (ts_sum(volume, 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0163, 0.0051, -0.0141]
  [N136] CMF_MINUS_CLV120 = ((ts_sum(((((close - low) - (high - close)) / ((high - low) + 0.0001)) * volume), 120) / (ts_sum(volume, 120) + 1)) - ts_mean((((close - low) - (high - close)) / ((high - low) + 0.0001)), 120))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [-0.0135, -0.0186, -0.0119]
  [N136] CLOSE_LOC_VOL_CORR120 = ts_corr(((close - low) / ((high - low) + 0.0001)), (volume / ts_mean(volume, 20)), 120)  -> weak (mean |Rank IC| 0.0079 < 0.015); Rank IC [-0.0101, -0.0097, -0.004]
  [N137] CLOSE_VWAP_MEAN120 = ts_mean(((close / vwap) - 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0061, 0.0068, -0.0067]
  [N137] CLOSE_VWAP_STD60 = ts_std(((close / vwap) - 1), 60)  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC [-0.0158, -0.0068, -0.018]
  [N137] CLOSE_VWAP_NOISE_SHARE60 = (ts_mean(abs(((close / vwap) - 1)), 60) / (ts_std(returns, 60) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0027, -0.0028, 0.017]
  [N138] HITRATE_MINUS_VRANK_PERSIST120 = (rank(ts_mean((returns > mkt_ret), 120)) - rank(ts_corr(rank(volume), delay(rank(volume), 1), 120)))  -> redundant (residual IC [-0.0044, 0.0044, -0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.012, 0.0357, 0.0034]; long bp [-0.14, 12.12, -0.57]; turnover 0.006
  [N138] QUIET_TOPRANK_FREQ120 = ts_mean(((rank(returns) > 0.5) * (rank(dollar_volume) < delay(rank(dollar_volume), 1))), 120)  -> empty (constant or mostly missing on the training period)
  [N138] RANKRET_PERSIST_X_HIT120 = (ts_corr(rank(returns), delay(rank(returns), 1), 120) * (ts_mean((returns > mkt_ret), 120) - 0.5))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0027, -0.0076, 0.0018]
  [N139] SEASON_MED_PER_VOL228 = (delay(ts_median((returns - mkt_ret), 20), 228) / (ts_std(returns, 60) + 0.005))  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [0.0134, 0.0176, 0.008]
  [N139] SEASON_MED_COMPRESS = (rank(delay(ts_median((returns - mkt_ret), 20), 228)) - rank((ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))))  -> redundant (residual IC [-0.0021, -0.0031, -0.0075] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0176, 0.0193, 0.0146]; long bp [0.46, 2.55, 1.9]; turnover 0.096
  [N139] SEASON_HIT_LOW_IDIO = (rank(delay(ts_mean((returns > mkt_ret), 20), 228)) - rank(ts_std((returns - mkt_ret), 120)))  -> short_only (top-quintile excess {'y2019': -1.55, 'y2020': -1.65, 'y2021': -0.78} bp/day: no long-side signal); Rank IC [0.0173, 0.016, 0.0185]; long bp [-1.55, -1.65, -0.78]; turnover 0.039
  [N140] SEASON_MED_PLUS_52WH = (rank(delay(ts_median((returns - mkt_ret), 20), 228)) + rank((close / ts_max(high, 250))))  -> redundant (residual IC [0.0002, -0.0028, -0.0009] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0104, 0.0273, 0.0123]; long bp [0.4, 10.46, 1.35]; turnover 0.051
  [N140] SEASON_HIT_PLUS_52WH = (rank(delay(ts_mean((returns > mkt_ret), 20), 228)) + rank((close / ts_max(high, 250))))  -> redundant (residual IC [0.0022, -0.0032, -0.0026] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0117, 0.0273, 0.0072]; long bp [0.54, 11.01, 1.47]; turnover 0.035
  [N140] SEASON_MED_PLUS_PRICERANK = (rank(delay(ts_median((returns - mkt_ret), 20), 228)) + rank(ts_rank(close, 250)))  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [0.0088, 0.0199, 0.0044]

== Your task (round 15) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x mutate N9: Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression breakouts that predict f | factors: ['(ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))', '(ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06))', '(ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06))']
   - 1 x crossover N9 x N3: [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N33 x N3: [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N3 x N10: [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete] x [Consistency of cross-sectional outperformance (how often and how stably a stock ranks high]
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
