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
  N71 (explore, parent R, round 8): Capital-gains overhang: the volume-weighted cost basis of recent holders, built from VWAP and volume, shows whether most | tried 3, accepted 0, best |IC| 0.0123
      notes: Capital-gains overhang flips sign in every form (CGO_VW250 [-0.003, 0.021, -0.001], VW_EW_COST_GAP120 flips in 2021). The signal is 2020-only, so prune the cost-basis branch.
  N72 (explore, parent R, round 8): Style rotation between the cap-weighted benchmark and the equal-weighted pool (index_ret - mkt_ret) persists over weeks. | tried 3, accepted 0, best |IC| 0.0107
      notes: Style loading on index-minus-pool returns flips in 2021 (0.017, 0.023, -0.008), and the timed version is weak (0.0066). Benchmark style rotation is regime-dependent, so prune.
  N73 (explore, parent R, round 8): Price efficiency measured by variance ratios: multi-day return variance relative to daily variance, and intraday range r | tried 3, accepted 0, best |IC| 0.0059
      notes: Variance ratios are weak (0.006) or flip, and the intraday noise ratio flips in 2019. Price efficiency through variance ratios has no signal on CSI 300, so prune.
  N74 (explore, parent R, round 8): Investor attention, measured as a stock's cross-sectional rank in traded value over a long horizon, is priced. Stocks ga | tried 3, accepted 0, best |IC| 0.0159
      notes: Attention-rank growth is negative in every year but weak (0.012). TURNOVER_MEDIAN_RATIO250 is strong (-0.016) but short-only. Rising attention marks losers, not winners.
  N75 (mutate, parent N62, round 8): Instead of return seasonality, the predictable timing of information events: abnormal volume and idiosyncratic volatilit | tried 3, accepted 0, best |IC| 0.0138
      notes: Volume and idio-vol seasonality are positive in every year but weak. QUARTER_VOLUME_SEASON (0.0138, 2020 at 0.006) is closest to the bar. Seasonal activity is an ingredient only.
  N76 (mutate, parent N33, round 8): Instead of how persistent volume is, whether high-volume returns continue or reverse the next day (Llorente et al.) sepa | tried 3, accepted 0, best |IC| 0.0048
      notes: Llorente-style volume-return continuation is weak (0.005) or flips in all three framings. Prune.
  N77 (mutate, parent N9, round 8): Instead of the volatility of the high-low range, the quality of intraday price discovery: how far, how steadily and how  | tried 3, accepted 0, best |IC| 0.0135
      notes: CLOSE_VWAP_SHIFT is strong and stable (0.018, long side positive every year) but redundant (its 2021 residual is about 0). CLOSE_VWAP_DISP60 is stable but weak (0.0135). Close-vs-VWAP is mostly absorbed by Alpha158.
  N78 (crossover, parent N62, round 8): Seasonal flows show up as calendar-specific market sensitivity: a stock that led on broad-market days, or held up on dow | tried 3, accepted 0, best |IC| 0.0054
      notes: Seasonal market sensitivity is weak (down-market season 0.0054) or flips (seasonal breadth corr, signed weekday). Conditioning seasonality on the market adds noise, so keep seasonality in its plain or de-trended form.
  N79 (crossover, parent N9, round 8): Changes in volatility regime are informative when they come from the stock decoupling from the market: rising idiosyncra | tried 3, accepted 0, best |IC| 0.0150
      notes: CORR_REGIME_SHIFT is strong (0.015, long side positive every year) but redundant (residual about 0 in 2020-2021). IDIO_VOL_REGIME is short-only. Range-market sensitivity is weak. Vol-regime changes are absorbed by Alpha158.
  N80 (crossover, parent N33, round 8): Long-horizon strength is more durable when trading activity behind it is steady (low volume dispersion, no dry-up, no se | tried 3, accepted 0, best |IC| 0.0076
      notes: Trend-plus-steady-volume composites are strong raw (0.017-0.019) but redundant, because the momentum leg is already in MOM_250_20/XS_RANK_MEAN120 and Alpha158. Prune composites with a long-trend leg.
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
  N102 (explore, parent R, round 11): Unfilled price gaps, where today's whole range sits above (or below) yesterday's whole range, mark information shocks th | tried 3, accepted 0, best |IC| 0.0065
  N103 (explore, parent R, round 11): How often a stock closes exactly at its high or low, or opens at its low, reflects persistent one-sided order flow (clos | tried 3, accepted 0, best |IC| 0.0049
  N104 (explore, parent R, round 11): The robust centre and lower tail of a stock's market-relative daily return distribution measure steady outperformance wi | tried 3, accepted 0, best |IC| 0.0115
  N105 (mutate, parent N62, round 11): Instead of calendar recurrence, investors anchor on the 52-week price range. Stocks near their annual high are underreac | tried 3, accepted 0, best |IC| 0.0119
  N106 (mutate, parent N33, round 11): Instead of how persistent volume is, what matters is how much volume appears at price extremes. Heavy volume at fresh lo | tried 3, accepted 0, best |IC| 0.0022
  N107 (mutate, parent N9, round 11): Instead of the level or regime of volatility, what matters is its composition. Volatility from a few jumps reflects disc | tried 3, accepted 0, best |IC| 0.0118
  N108 (crossover, parent N62, round 11): Seasonal return recurrence is more reliable when it is risk-adjusted and when the seasonal window was calm. A weekday-re | tried 3, accepted 0, best |IC| 0.0145
  N109 (crossover, parent N33, round 11): How persistent a stock's market linkage is (stable correlation, persistent idiosyncratic returns) separates firms with s | tried 3, accepted 0, best |IC| 0.0108
  N110 (crossover, parent N9, round 11): Volatility split by its market link (the idiosyncratic share of variance, and downside versus upside volatility conditio | tried 3, accepted 0, best |IC| 0.0096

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

== Ledger: 330 candidates: unstable 138, weak 127, redundant 25, short_only 15, unoriginal 11, accepted 7, invalid 5, too_complex 1, empty 1 ==

== Previous round (11) ==
  [N101] LIMIT_BALANCE120 = (ts_sum(limit_up, 120) - ts_sum(limit_down, 120))  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [-0.009, -0.0099, -0.0107]
  [N101] LIMITDOWN_COUNT60 = ts_sum(limit_down, 60)  -> weak (mean |Rank IC| 0.0037 < 0.015); Rank IC [-0.0023, -0.0068, -0.0019]
  [N101] NEAR_LIMITDOWN_FREQ120 = ts_mean(((returns - mkt_ret) < -0.06), 120)  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [-0.0097, -0.0088, -0.0116]
  [N102] UNFILLED_GAP_BALANCE60 = ts_mean(((low > delay(high, 1)) - (high < delay(low, 1))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0002, 0.0011, -0.0036]
  [N102] GAP_DOWN_FREQ120 = ts_mean((high < delay(low, 1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0016, -0.0121, -0.0059]
  [N102] GAP_UP_EXCESS120 = ts_sum(where((low > delay(high, 1)), (returns - mkt_ret), 0), 120)  -> weak (mean |Rank IC| 0.0065 < 0.015); Rank IC [-0.0048, -0.0003, -0.0145]
  [N103] CLOSE_AT_HIGH_FREQ60 = ts_mean((close >= (high * 0.999)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0118, -0.0075, 0.0047]
  [N103] CLOSE_AT_LOW_FREQ60 = ts_mean((close <= (low * 1.001)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0003, -0.0089, 0.0141]
  [N103] OPEN_AT_LOW_FREQ60 = ts_mean((open <= (low * 1.001)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0024, 0.0108, -0.0032]
  [N104] EXCESS_MEDIAN120 = ts_median((returns - mkt_ret), 120)  -> redundant (residual IC [0.0026, -0.001, 0.0048] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.012, 0.0319, 0.0115]; long bp [2.26, 11.28, -2.79]; turnover 0.013
  [N104] EXCESS_Q25_120 = ts_quantile((returns - mkt_ret), 120, 0.25)  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [0.0083, 0.0055, 0.0208]
  [N104] EXCESS_MEAN_MINUS_MEDIAN120 = (ts_mean((returns - mkt_ret), 120) - ts_median((returns - mkt_ret), 120))  -> redundant (residual IC [0.0007, -0.0007, -0.0083] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0231, -0.0147, -0.0159]; long bp [2.13, -1.15, 0.31]; turnover 0.017
  [N105] HIGH52_PROXIMITY = (close / ts_max(high, 250))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [0.0059, 0.0233, 0.0064]
  [N105] RANGE52_POSITION = ((close - ts_min(low, 250)) / ((ts_max(high, 250) - ts_min(low, 250)) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0048, 0.0209, -0.0056]
  [N105] DAYS_SINCE_HIGH250 = ts_argmax(high, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0113, 0.0203, -0.0032]
  [N106] CAPITULATION_VOL120 = (ts_mean(where((close <= ts_min(close, 20)), volume, 0), 120) / (ts_mean(volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0049, -0.0121, 0.0007]
  [N106] EXHAUSTION_VOL120 = (ts_mean(where((close >= ts_max(close, 20)), volume, 0), 120) / (ts_mean(volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0126, 0.0064, 0.0061]
  [N106] EXTREME_VOL_BALANCE120 = (ts_mean((where((close <= ts_min(close, 20)), volume, 0) - where((close >= ts_max(close, 20)), volume, 0)), 120) / (ts_mean(volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0114, -0.0097, -0.0038]
  [N107] JUMP_SHARE60 = (ts_max((returns * returns), 60) / (ts_sum((returns * returns), 60) + 1e-08))  -> weak (mean |Rank IC| 0.0006 < 0.015); Rank IC [0.0003, 0.0012, 0.0004]
  [N107] BIPOWER_RATIO60 = (ts_mean((abs(returns) * delay(abs(returns), 1)), 60) / (ts_mean((returns * returns), 60) + 1e-08))  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [-0.0075, -0.0105, -0.0035]
  [N107] SIGMA3_COUNT120 = ts_sum((abs(returns) > (3 * ts_std(returns, 120))), 120)  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC [-0.0177, -0.0091, -0.0086]
  [N108] SEASON_SHARPE228 = (delay(ts_mean((returns - mkt_ret), 20), 228) / (delay(ts_std(returns, 20), 228) + 0.001))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [0.0137, 0.0175, 0.0122]
  [N108] SEASON_MINUS_VOLREGIME = (rank(delay(ts_sum((returns - mkt_ret), 20), 228)) - rank((ts_std(returns, 20) / (ts_std(returns, 120) + 1e-06))))  -> redundant (residual IC [-0.0042, -0.0016, -0.0029] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0165, 0.0211, 0.0186]; long bp [0.28, 2.59, 3.22]; turnover 0.056
  [N108] WEEKDAY_ABSRET_SEASON = ((((abs(delay(returns, 3)) + abs(delay(returns, 8))) + abs(delay(returns, 13))) + abs(delay(returns, 18))) / (ts_mean(abs(returns), 20) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.001, 0.0056, -0.0018]
  [N109] CORR_INSTABILITY120 = ts_std(ts_corr(returns, mkt_ret, 20), 120)  -> weak (mean |Rank IC| 0.0058 < 0.015); Rank IC [-0.0147, -0.0012, -0.0016]
  [N109] MIN_INDEX_CORR120 = ts_min(ts_corr(returns, index_ret, 20), 120)  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC [0.0226, 0.0071, 0.0028]
  [N109] EXCESS_AUTOCORR120 = ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0057, -0.008, 0.0015]
  [N110] IDIO_SHARE60 = (ts_std((returns - mkt_ret), 60) / (ts_std(returns, 60) + 1e-06))  -> weak (mean |Rank IC| 0.0096 < 0.015); Rank IC [-0.019, -0.0052, -0.0047]
  [N110] DOWNMKT_VOL_ASYM120 = (ts_std(where((mkt_ret < 0), returns, 0), 120) / (ts_std(where((mkt_ret > 0), returns, 0), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0153, -0.0029, 0.0033]
  [N110] BETA_INDEX60 = (ts_cov(returns, index_ret, 60) / ((ts_std(index_ret, 60) * ts_std(index_ret, 60)) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0134, 0.0053, -0.0015]

== Your task (round 12) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x mutate N9: Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression breakouts that predict f | factors: ['(ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))', '(ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06))', '(ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06))']
   - 1 x crossover N62 x N5: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p]
   - 1 x crossover N5 x N3: [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N33 x N5: [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus] x [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p]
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
