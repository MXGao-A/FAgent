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
  N61 (explore, parent R, round 7): Overnight (auction) returns and intraday returns are driven by different clienteles. In A-shares, persistent overnight d | tried 3, accepted 0, best |IC| 0.0109
      notes: Overnight drift is weak on CSI 300 (OVERNIGHT_MEAN60 -0.008, rank gap -0.011) and gap follow-through flips sign. open/delay(close,1) is also over-used now, so prune the overnight branch.
  N62 (explore, parent R, round 7): Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurrin | tried 3, accepted 2, best |IC| 0.0140
      notes: Calendar seasonality works. ANNUAL_SEASON_RANK (0.017, long side positive every year) and WEEKDAY_SEASON (-0.017, long side positive every year) were accepted. The raw excess-return annual version is stable but just under the bar (0.014), so the rank form is the better carrier.
  N63 (explore, parent R, round 7): Signed traded value (dollar volume on market-beating days minus that on lagging days) measures net accumulation by large | tried 3, accepted 0, best |IC| 0.0077
      notes: Signed dollar-volume flow flips sign (2020 positive, other years negative), and the flow-price divergence is near zero. Accumulation measured by signed traded value is not usable, so prune.
  N64 (explore, parent R, round 7): Price delay: stocks that respond to market news with a lag (Hou-Moskowitz) are neglected and carry a premium. Stocks tha | tried 3, accepted 0, best |IC| 0.0102
      notes: LAG_INDEX_CORR250 is strong raw (-0.016, same sign every year) but its residual flips in 2019, so BREADTH_CORR60 and Alpha158 absorb it. The delay-share and lagged excess-response versions are weak, so the price-delay branch adds nothing new.
  N65 (mutate, parent N33, round 7): Instead of how persistent volume is, absorption events (heavy volume with almost no excess price move) show large holder | tried 3, accepted 0, best |IC| 0.0127
      notes: Absorption frequency flips in 2021. Absorb-minus-breakout has the same sign every year but is weak (0.0127) and driven by 2021. Prune absorption events.
  N66 (mutate, parent N9, round 7): Instead of the level or regime of volatility, the timing of a stock's last idiosyncratic shock and the order of its big  | tried 3, accepted 0, best |IC| 0.0067
      notes: Shock timing (argmax of excess moves, up/down shock order) is weak (<0.007). The drawdown-trough version broke the look-back limit. Event timing carries no signal, so prune.
  N67 (mutate, parent N5, round 7): Instead of the size or smoothness of a trend, information discreteness (frog-in-the-pan) matters: past relative strength | tried 3, accepted 0, best |IC| 0.0194
      notes: Frog-in-the-pan discreteness flips sign at both 120 and 240 days. MODEST_MINUS_BIG_GAINS120 is strong (0.019, same sign every year) but short-only, which again shows that big-gain frequency marks losers.
  N68 (crossover, parent N9, round 7): Volatility that expands on broad up-days and contracts on weak-breadth days marks stocks that participate in rallies but | tried 3, accepted 0, best |IC| 0.0112
      notes: Range-breadth correlation and the weak-breadth range share flip sign in 2021. IDIO_VOL_MKT_CORR120 has the same sign every year but is weak (0.011). Breadth-conditioned volatility is not usable on its own.
  N69 (crossover, parent N5, round 7): Long-horizon strength is most reliable when the stock has stayed near its 52-week high, or in the top of the cross-secti | tried 3, accepted 0, best |IC| 0.0053
      notes: Two of the three factors broke the 252-day look-back through nested windows, and the rank tail balance flips in 2021. Nested 250-day constructs must be avoided, so prune.
  N70 (crossover, parent N9, round 7): Lottery-like spikes are mispriced mainly when they are surprises relative to the stock's normal volatility regime. Stock | tried 3, accepted 0, best |IC| 0.0157
      notes: Scaling by the volatility regime keeps lottery spikes sign-stable (MAX_SURPRISE20_120 0.016) but still short-only. Tail-event frequency is same-signed but weak (0.011), and the rank interaction is weak. Lottery features identify losers only.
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
  N92 (explore, parent R, round 10): The shape of a stock's volume distribution (skew, concentration in a few days, heavy upper tail) separates stocks driven | tried 3, accepted 0, best |IC| 0.0093
  N93 (explore, parent R, round 10): The day can be split into a morning push (VWAP relative to the open) and an afternoon finish (close relative to VWAP). T | tried 3, accepted 0, best |IC| 0.0122
  N94 (explore, parent R, round 10): Stocks differ in how their excess returns behave on large market moves in either direction (coskewness or crash sensitiv | tried 3, accepted 0, best |IC| 0.0074
  N95 (mutate, parent N62, round 10): Instead of calendar seasonality, the drift after information events works on event time: excess returns on abnormal-volu | tried 3, accepted 0, best |IC| 0.0175
  N96 (mutate, parent N33, round 10): Instead of how persistent trading is, a stock's listing seasoning (trading age) matters. Young listings carry IPO overpr | tried 3, accepted 0, best |IC| 0.0084
  N97 (mutate, parent N9, round 10): Instead of the volatility regime itself, the coupling between volume surges and range expansion shows whether price move | tried 3, accepted 0, best |IC| 0.0070
  N98 (crossover, parent N9, round 10): Long-horizon trends are more durable when built with low downside risk and when volatility is now compressing, not expan | tried 3, accepted 0, best |IC| 0.0041
  N99 (crossover, parent N33, round 10): Persistence of activity and volatility interacts with market co-movement. Stocks whose volatility clusters with the mark | tried 3, accepted 0, best |IC| 0.0112
  N100 (crossover, parent N62, round 10): Annual return seasonality is most useful when combined with the long trend: a stock that is seasonally strong for the co | tried 3, accepted 0, best |IC| 0.0000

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

== Ledger: 300 candidates: unstable 124, weak 114, redundant 22, short_only 15, unoriginal 11, accepted 7, invalid 5, too_complex 1, empty 1 ==

== Previous round (10) ==
  [N91] DV_LEVEL120 = rank(ts_mean(dollar_volume, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0125, 0.0134, -0.0063]
  [N91] LIQUID_CALM60 = (rank(ts_mean(dollar_volume, 60)) - rank(ts_std(returns, 60)))  -> short_only (top-quintile excess {'y2019': -0.16, 'y2020': -3.25, 'y2021': -3.07} bp/day: no long-side signal); Rank IC [0.0189, 0.015, 0.0165]; long bp [-0.16, -3.25, -3.07]; turnover 0.004
  [N91] DV_FLOOR60 = rank((ts_min(dollar_volume, 60) / (ts_mean(dollar_volume, 60) + 1)))  -> redundant (residual IC [0.0021, -0.0049, 0.0019] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0222, 0.0196, 0.0075]; long bp [0.99, 1.63, 0.04]; turnover 0.016
  [N92] VOL_SKEW120 = ts_skew(volume, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0112, -0.0192, 0.0026]
  [N92] DV_CONCENTRATION20 = (ts_max(dollar_volume, 20) / (ts_sum(dollar_volume, 20) + 1))  -> redundant (residual IC [-0.0176, 0.0057, 0.0093] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0213, -0.0249, -0.0056]; long bp [3.48, 6.15, 1.74]; turnover 0.078
  [N92] VOL_TAIL_RATIO60 = (ts_quantile(volume, 60, 0.9) / (ts_median(volume, 60) + 1))  -> redundant (residual IC [-0.0023, -0.0009, 0.0024] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0158, -0.0328, -0.003]; long bp [0.51, 10.95, -1.27]; turnover 0.017
  [N93] MORNING_PUSH20 = ts_mean(((vwap - open) / open), 20)  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [-0.0241, -0.0038, -0.0088]
  [N93] SESSION_CONT_CORR60 = ts_corr(((vwap - open) / open), ((close - vwap) / vwap), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0022, -0.0123, -0.001]
  [N93] MORNING_RANK_GAP20 = ts_mean((rank(((vwap - open) / open)) - rank(((close - vwap) / vwap))), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0056, 0.0026, 0.0034]
  [N94] EXCESS_MKT_MAGNITUDE_CORR120 = ts_corr((returns - mkt_ret), abs(mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0173, -0.0132, 0.0046]
  [N94] BIG_MKT_DAY_EXCESS120 = ts_mean(where((abs(mkt_ret) > ts_quantile(abs(mkt_ret), 120, 0.8)), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0113, -0.0022, -0.0001]
  [N94] COSKEW_INDEX250 = ts_corr(returns, (index_ret * index_ret), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0173, -0.0139, 0.0189]
  [N95] EVENT_DAY_EXCESS60 = ts_sum(where((volume >= ts_max(volume, 60)), (returns - mkt_ret), 0), 60)  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [-0.0201, -0.0121, -0.0098]
  [N95] VOLSHOCK_DRIFT120 = ts_sum(where((volume > (3 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 120)  -> short_only (top-quintile excess {'y2019': -0.65, 'y2020': -0.17, 'y2021': -0.8} bp/day: no long-side signal); Rank IC [-0.0225, -0.0262, -0.0038]; long bp [-0.65, -0.17, -0.8]; turnover 0.009
  [N95] VOLSHOCK_SIGN120 = ts_mean(where((volume > (2 * ts_median(volume, 60))), sign((returns - mkt_ret)), 0), 120)  -> weak (mean |Rank IC| 0.0048 < 0.015); Rank IC [-0.0082, -0.0055, -0.0006]
  [N96] AGE_RANK = rank(log((age + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0042, -0.0016, 0.0056]
  [N96] AGE_MINUS_CROWDING = (rank(log((age + 1))) - rank((ts_mean(dollar_volume, 60) / (ts_mean(dollar_volume, 250) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0065, -0.0036, 0.0073]
  [N96] SEASONED_CALM120 = (rank(log((age + 1))) - rank(ts_std(returns, 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0088, -0.0014, 0.0178]
  [N97] VOL_RANGE_CORR120 = ts_corr((volume / (ts_mean(volume, 60) + 1)), ((high - low) / vwap), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0043, -0.0065, 0.0044]
  [N97] VOL_RANGE_RANK_COV60 = ts_cov(rank((volume / (ts_mean(volume, 60) + 1))), rank(((high - low) / vwap)), 60)  -> redundant (residual IC [0.007, 0.0004, -0.0004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0194, -0.0183, -0.0158]; long bp [0.37, 0.98, -0.19]; turnover 0.008
  [N97] VOLUME_AFTER_RANGE120 = ts_corr((volume / (ts_mean(volume, 60) + 1)), delay(((high - low) / vwap), 1), 120)  -> weak (mean |Rank IC| 0.0070 < 0.015); Rank IC [-0.0056, -0.0122, -0.0031]
  [N98] DOWNVOL_SCALED_MOM = (((delay(close, 20) / delay(close, 240)) - 1) / (ts_std(min((returns - mkt_ret), 0), 240) + 0.005))  -> redundant (residual IC [0.0037, -0.0066, -0.0013] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.02, 0.032, 0.0012]; long bp [2.34, 16.4, -1.74]; turnover 0.005
  [N98] TREND_QUALITY_COMPRESSION = (rank((ts_rsquare(close, 120) * sign(ts_slope(close, 120)))) - rank((ts_std(returns, 20) / (ts_std(returns, 120) + 1e-06))))  -> redundant (residual IC [0.0019, -0.004, -0.0103] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0134, 0.0247, 0.01]; long bp [1.17, 6.15, -3.15]; turnover 0.023
  [N98] MOM_MINUS_VOV = (rank(ts_mean(rank(returns), 120)) - rank(ts_std(ts_std(returns, 20), 120)))  -> unoriginal (structural similarity 1.00 with XS_RANK_MEAN120)
  [N99] ABSRET_MKT_CORR120 = ts_corr(abs(returns), abs(mkt_ret), 120)  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [0.0168, 0.0005, 0.0088]
  [N99] VOL_LAGMKT_RESPONSE120 = ts_corr((volume / (ts_mean(volume, 60) + 1)), delay(abs(mkt_ret), 1), 120)  -> weak (mean |Rank IC| 0.0062 < 0.015); Rank IC [0.011, 0.0019, 0.0057]
  [N99] DOWNCAP_MINUS_VOLPERSIST = (rank(ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 120)) - rank(ts_corr(volume, delay(volume, 1), 120)))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [0.0068, 0.0185, 0.0082]
  [N100] SEASON_RANK_DETREND = (delay(ts_mean(rank(returns), 20), 228) - ts_mean(rank(returns), 228))  -> unoriginal (structural similarity 1.00 with ANNUAL_SEASON_RANK)
  [N100] SEASON_X_MOM = (rank(delay(ts_mean(rank(returns), 20), 228)) * rank((delay(close, 20) / delay(close, 240))))  -> unoriginal (structural similarity 1.00 with ANNUAL_SEASON_RANK)
  [N100] SEASON_HITRATE40 = delay(ts_mean((rank(returns) > 0.5), 40), 208)  -> empty (constant or mostly missing on the training period)

== Your task (round 11) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x mutate N9: Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression breakouts that predict f | factors: ['(ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))', '(ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06))', '(ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06))']
   - 1 x crossover N62 x N9: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain]
   - 1 x crossover N33 x N3: [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N9 x N3: [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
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
