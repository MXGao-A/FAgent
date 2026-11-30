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

== Library: 28 factors in 15 families (family size, representative, stats) ==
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
  [1] RANK_SLOPE120 = ts_slope(ts_mean(rank(returns), 10), 120) | Rank IC [-0.0112, -0.0176, -0.0175] | long bp [1.17, 5.88, 6.9] | turnover 0.006 | residual IC [-0.0058, -0.0119, -0.0009]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Index-tilt correlation and beta are positive in 2019-2020 (0.017-0.025) but flip in 2021, and index-lag-day excess also flips. Loading on the large-cap versus equal-weight spread depends on the regime, so prune.
  N132 (explore, parent R, round 14): The serial correlation of a stock's own market-relative daily returns measures whether its price impact is transient (ne | tried 3, accepted 0, best |IC| 0.0060
      notes: Excess-return autocorrelation flips at lag 1 and is weak at the 5-day scale (0.006). The conditional reversal is near zero. Serial correlation of excess returns has no stable signal, so prune.
  N133 (explore, parent R, round 14): Days when the benchmark and market breadth diverge (the index rises on narrow breadth, or falls while most stocks rise)  | tried 3, accepted 0, best |IC| 0.0132
      notes: Excess returns on index-breadth divergence days are strong in 2019-2020 but flip in 2021 in all three forms. Divergence-day conditioning is a regime effect, so prune.
  N134 (explore, parent R, round 14): The lead-lag link between abnormal volume and the next day's market-relative return measures whether a stock's volume ca | tried 3, accepted 0, best |IC| 0.0123
      notes: Volume-return lead-lag correlations flip in 2021 or are near zero. Lead-lag between abnormal volume and excess return is not usable, so prune.
  N135 (mutate, parent N62, round 14): Instead of return recurrence, recurring weekly attention and activity cycles (volume, range and liquidity standing on th | tried 3, accepted 0, best |IC| 0.0020
      notes: Weekday volume recurrence is near zero (0.002), the range version is too complex, and weekday DV-rank recurrence is redundant, with a residual that flips. Weekly activity cycles carry no new information, so prune.
  N136 (mutate, parent N33, round 14): Instead of how persistent volume is, where the volume trades within the day's range matters: volume-weighted close locat | tried 3, accepted 0, best |IC| 0.0147
      notes: CMF minus CLV is negative every year and just under the bar (0.0147), while plain CMF flips. The gap between volume-weighted and plain close location is a borderline ingredient.
  N137 (mutate, parent N9, round 14): Instead of the volatility regime, the noise in where the close prints relative to the day's VWAP measures closing-auctio | tried 3, accepted 0, best |IC| 0.0135
      notes: Close-to-VWAP noise (std) is negative every year but weak (0.0135), and the close-VWAP mean and noise share flip. Closing-print noise is a borderline ingredient only.
  N138 (crossover, parent N33, round 14): Consistent cross-sectional outperformance is most informative when it does not come with persistent, crowded trading. St | tried 3, accepted 0, best |IC| 0.0028
      notes: Hit rate minus volume-rank persistence is redundant, the quiet top-rank frequency is empty, and the persistence times hit-rate form flips. Prune crowding-conditioned consistency.
  N139 (crossover, parent N62, round 14): Year-ago seasonal strength, measured robustly with the median excess return, is more reliable for stocks that are now in | tried 3, accepted 0, best |IC| 0.0173
      notes: Volatility-scaled seasonal median is stable but weak (0.013), the compression form is redundant, and the seasonal hit rate with low idiosyncratic volatility is short-only. Volatility scaling does not lift the seasonal carrier past the bar.
  N140 (crossover, parent N62, round 14): Seasonal strength measured by the robust year-ago median excess return is confirmed when the stock is also near its 52-w | tried 3, accepted 0, best |IC| 0.0110
      notes: Adding 52-week-high proximity or price rank to the seasonal median gives strong raw IC (up to 0.027 in 2020) that is fully redundant or weak. The 52-week anchor adds nothing as a confirmation leg, so prune.
  N141 (explore, parent R, round 15): Where volume trades inside the day's range (the VWAP location between low and high) shows whether buyers absorb supply n | tried 3, accepted 0, best |IC| 0.0085
  N142 (explore, parent R, round 15): How concentrated traded value is in a single day (attention spikes) and how the stock moved on those spike days are disc | tried 3, accepted 0, best |IC| 0.0173
  N143 (explore, parent R, round 15): Listing age is a firm-maturity and information-environment variable: younger index members have less analyst coverage an | tried 3, accepted 0, best |IC| 0.0031
  N144 (explore, parent R, round 15): On herding days, when market breadth is one-sided (almost all up or all down), prices move on flows, not on firm news; s | tried 3, accepted 0, best |IC| 0.0073
  N145 (mutate, parent N62, round 15): Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration bet | tried 3, accepted 1, best |IC| 0.0148
  N146 (mutate, parent N33, round 15): Instead of how persistent trading is, the price impact per unit of trading (the change in Amihud illiquidity and the imp | tried 3, accepted 0, best |IC| 0.0122
  N147 (mutate, parent N9, round 15): Instead of the volatility level or regime, the efficiency of the price path (net move relative to total distance travell | tried 3, accepted 0, best |IC| 0.0070
  N148 (crossover, parent N9, round 15): A volatility regime shift matters when it is idiosyncratic, net of the market's own regime, and when the stock's correla | tried 3, accepted 0, best |IC| 0.0151
  N149 (crossover, parent N33, round 15): Whether a stock's trading activity and volatility respond to market-wide moves or to its own news separates systematic a | tried 3, accepted 0, best |IC| 0.0202
  N150 (crossover, parent N3, round 15): Consistent outperformance is most informative when it holds in falling markets, or after removing the part of the return | tried 3, accepted 0, best |IC| 0.0099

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

== Ledger: 450 candidates: unstable 185, weak 170, redundant 39, short_only 20, unoriginal 15, accepted 8, invalid 6, empty 3, too_complex 2, repeat 2 ==

== Previous round (15) ==
  [N141] VWAP_LOC60 = ts_mean(((vwap - low) / ((high - low) + 0.0001)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0013, 0.0178, -0.0072]
  [N141] VWAP_LOC_SHIFT5_60 = (ts_mean(((vwap - low) / ((high - low) + 0.0001)), 5) - ts_mean(((vwap - low) / ((high - low) + 0.0001)), 60))  -> weak (mean |Rank IC| 0.0085 < 0.015); Rank IC [-0.0035, -0.0088, -0.0132]
  [N141] VWAP_LOC_EXCESS_CORR60 = ts_corr(((vwap - low) / ((high - low) + 0.0001)), (returns - mkt_ret), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0049, 0.0089, -0.0182]
  [N142] DV_PEAK_SHARE20 = (ts_max(dollar_volume, 20) / (ts_sum(dollar_volume, 20) + 1))  -> repeat (already tested in an earlier round); Rank IC [-0.0213, -0.0249, -0.0056]; long bp [3.48, 6.15, 1.74]; turnover 0.078
  [N142] DV_PEAK_AGE60 = ts_argmax(dollar_volume, 60)  -> redundant (residual IC [-0.0042, -0.0044, -0.0062] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0167, -0.0156, -0.0178]; long bp [2.65, 1.89, 3.72]; turnover 0.064
  [N142] PEAK_DAY_EXCESS60 = ts_sum(where((dollar_volume >= ts_max(dollar_volume, 60)), (returns - mkt_ret), 0), 60)  -> weak (mean |Rank IC| 0.0124 < 0.015); Rank IC [-0.0166, -0.0107, -0.0098]
  [N143] AGE_LOG = log((age + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0042, -0.0016, 0.0056]
  [N143] YOUNG_EXCESS60 = ((age < 750) * ts_mean((returns - mkt_ret), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0044, 0.0001, -0.005]
  [N143] AGE_MINUS_LIQ = (rank(log((age + 1))) - rank(ts_mean(dollar_volume, 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0058, -0.0106, 0.01]
  [N144] HERD_DAY_EXCESS120 = ts_mean(where((abs((mkt_breadth - 0.5)) > 0.3), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0023, -0.0014, 0.0034]
  [N144] HERD_CORR120 = ts_corr((returns - mkt_ret), abs((mkt_breadth - 0.5)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0054, -0.0117, 0.0134]
  [N144] HERD_RANK250 = ts_mean(where((abs((mkt_breadth - 0.5)) > 0.3), rank(returns), 0.5), 250)  -> weak (mean |Rank IC| 0.0073 < 0.015); Rank IC [0.0008, 0.0204, 0.0007]
  [N145] RANK_ACCEL60 = (ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC [-0.0131, -0.0094, -0.0218]
  [N145] RANK_SLOPE120 = ts_slope(ts_mean(rank(returns), 10), 120)  -> accepted; Rank IC [-0.0112, -0.0176, -0.0175]; long bp [1.17, 5.88, 6.9]; turnover 0.006; residual IC [-0.0058, -0.0119, -0.0009]
  [N145] RANK_ACCEL_IR = ((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) / (ts_std(rank(returns), 120) + 0.01))  -> redundant (residual IC [0.0024, 0.0007, -0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0129, -0.0103, -0.0221]; long bp [0.99, 2.4, 8.53]; turnover 0.041
  [N146] ILLIQ_SHIFT20_120 = ((ts_mean(abs(returns), 20) / (ts_mean(dollar_volume, 20) + 1)) / ((ts_mean(abs(returns), 120) / (ts_mean(dollar_volume, 120) + 1)) + 1e-12))  -> weak (mean |Rank IC| 0.0068 < 0.015); Rank IC [0.004, 0.0013, 0.0151]
  [N146] SIGNED_VOL_IMPACT120 = ts_corr((returns - mkt_ret), (sign((returns - mkt_ret)) * (volume / ts_mean(volume, 60))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0089, 0.0053, -0.0061]
  [N146] VOL_DROUGHT5_120 = (ts_min(volume, 5) / (ts_mean(volume, 120) + 1))  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [-0.018, -0.0103, -0.0082]
  [N147] PATH_EFFICIENCY60 = (abs((close - delay(close, 60))) / (ts_sum(abs(delta(close, 1)), 60) + 1e-06))  -> weak (mean |Rank IC| 0.0070 < 0.015); Rank IC [-0.0101, -0.002, -0.0088]
  [N147] SIGNED_EFFICIENCY60 = ((close - delay(close, 60)) / (ts_sum(abs(delta(close, 1)), 60) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0103, 0.0068, -0.0144]
  [N147] VWAP_CLOSE_PATH20 = (ts_sum(abs(delta(vwap, 1)), 20) / (ts_sum(abs(delta(close, 1)), 20) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0029, -0.0043, -0.0048]
  [N148] IDIO_VOL_REGIME = ((ts_std(returns, 20) / (ts_std(returns, 120) + 1e-06)) - (ts_std(index_ret, 20) / (ts_std(index_ret, 120) + 1e-06)))  -> weak (mean |Rank IC| 0.0111 < 0.015); Rank IC [-0.0117, -0.01, -0.0117]
  [N148] RANGE_MKTSHOCK_CORR120 = ts_corr(((high - low) / close), abs(mkt_ret), 120)  -> weak (mean |Rank IC| 0.0106 < 0.015); Rank IC [0.0163, 0.0046, 0.011]
  [N148] CORR_SHIFT20_120 = (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))  -> repeat (already tested in an earlier round); Rank IC [0.0214, 0.0077, 0.0163]; long bp [1.8, 0.88, 3.48]; turnover 0.053
  [N149] VOL_MKTMOVE_CORR120 = ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120)  -> short_only (top-quintile excess {'y2019': 4.44, 'y2020': -4.76, 'y2021': -0.54} bp/day: no long-side signal); Rank IC [0.0337, 0.0098, 0.017]; long bp [4.44, -4.76, -0.54]; turnover 0.008
  [N149] ABSRET_COMOVE120 = ts_corr(abs(returns), abs(mkt_ret), 120)  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [0.0168, 0.0005, 0.0088]
  [N149] VOL_BREADTH_CORR120 = ts_corr((volume / ts_mean(volume, 20)), mkt_breadth, 120)  -> weak (mean |Rank IC| 0.0094 < 0.015); Rank IC [0.0218, 0.006, 0.0005]
  [N150] DOWN_MKT_HIT120 = (ts_sum(((mkt_ret < 0) * (returns > mkt_ret)), 120) / (ts_sum((mkt_ret < 0), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0003, 0.0088, 0.0133]
  [N150] UP_MKT_HIT120 = (ts_sum(((mkt_ret > 0) * (returns > mkt_ret)), 120) / (ts_sum((mkt_ret > 0), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0147, 0.0244, -0.0095]
  [N150] BETA_ADJ_HIT120 = ts_mean((returns > (ts_corr(returns, mkt_ret, 60) * mkt_ret)), 120)  -> weak (mean |Rank IC| 0.0094 < 0.015); Rank IC [0.0033, 0.0234, 0.0015]

== Your task (round 16) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N145: Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration between consecutive qua | factors: ['(ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))', 'ts_slope(ts_mean(rank(returns), 10), 120)', '((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) / (ts_std(rank(returns), 120) + 0.01))']
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x crossover N145 x N9: [Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (rela] x [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain]
   - 1 x crossover N62 x N5: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p]
   - 1 x crossover N62 x N145: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (rela]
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
