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
  N41 (explore, parent R, round 5): Listing seasoning matters: recently listed index members still face lock-up expiries, thin analyst coverage and supply o | tried 3, accepted 0, best |IC| 0.0066
      notes: Listing age is near zero and flips sign (LOG_AGE [0.004, -0.002, 0.006]). Young-stock liquidity growth is same-signed but weak (0.0066). CSI 300 members are mostly seasoned, so prune.
  N42 (explore, parent R, round 5): The shape of a stock's volume distribution over half a year (occasional bursts versus steady trading, and how deep its q | tried 3, accepted 0, best |IC| 0.0041
      notes: The volume tail ratios are negative in all years (VOL_TAIL_RATIO120 -0.016 mean, long side positive every year), but their residual flips sign. The shape of the volume distribution is already in Alpha158 volume-ratio features. log-volume skew flips.
  N43 (explore, parent R, round 5): How much a stock trades when the market falls, and whether that volume is buying or selling, reveals whether it is used  | tried 3, accepted 0, best |IC| 0.0120
      notes: Volume share on down-market days and on stress days flips sign. Trading against the tape is negative in all years but weak (0.012, 2019-driven). Down-market activity is not a usable mechanism.
  N44 (explore, parent R, round 5): How much volatility a stock produces per unit of trading (volume-volatility elasticity) separates informed trading, whic | tried 3, accepted 0, best |IC| 0.0116
      notes: Volume-range elasticity correlations flip sign. Range outrunning volume is positive in all years and rising (0.004 to 0.019) but weak at 0.0116. That one is the only ingredient worth keeping.
  N45 (mutate, parent N33, round 5): Instead of the day-to-day persistence of volume, where current activity sits relative to its own half-year peak and trou | tried 3, accepted 0, best |IC| 0.0187
      notes: Volume-peak age is negative and very steady every year (-0.0137 to -0.0163) but just under the bar at 0.0147. The trough-lift is strong but short-only, and peak distance is weak. Peak timing is a good ingredient to combine with price peaks.
  N46 (mutate, parent N9, round 5): Instead of the level or regime of a stock's own volatility, its behaviour in the market's worst days over a year (tail d | tried 3, accepted 0, best |IC| 0.0049
      notes: All three tail-day behaviours (excess return, rank and panic volume on crash days) flip sign or are weak. Crash days are too few in a 250-day window, so prune.
  N47 (mutate, parent N5, round 5): Instead of the size and smoothness of price trends, the excess return accumulated quietly on low-volume days (where no l | tried 3, accepted 0, best |IC| 0.0094
      notes: Quiet-day drift flips sign in 2021. The quiet-minus-loud spread is stable (0.016) but has near-zero residual. This is the volume-shock reversal again, already covered by Alpha158.
  N48 (crossover, parent N3, round 5): Durable relative strength combined with how a stock co-moves with market breadth: persistent relative winners whose lead | tried 3, accepted 0, best |IC| 0.0036
      notes: Multiplying or subtracting breadth co-movement from XS_RANK_MEAN120 gives structural copies, and weekly rank-breadth correlation flips. Prune additive or multiplicative forms that wrap XS_RANK_MEAN120.
  N49 (crossover, parent N33, round 5): Long-horizon momentum is more reliable when trading activity is not self-reinforcing (low volume autocorrelation, so the | tried 3, accepted 0, best |IC| 0.0087
      notes: Momentum conditioned on volume autocorrelation is a structural copy of MOM_250_20. Weekly return autocorrelation is same-signed but 2019-only (0.0087). Avoid reusing library subtrees inside new factors.
  N50 (crossover, parent N5, round 5): The 52-week-high idea moved into cross-sectional rank space: where a stock's current monthly relative strength stands ag | tried 3, accepted 0, best |IC| 0.0182
      notes: The rank floor is stable (0.018) but short-only, the rank-peak gap flips, and rank-peak age is weak but steady negative (-0.009). Extremes of the rank path describe losers, not winners.
  N51 (explore, parent R, round 6): Price-limit and near-limit events are a distinct A-share microstructure. Hitting the limit leaves orders unfilled, and t | tried 3, accepted 0, best |IC| 0.0111
      notes: Limit events are negative in all three years (POST_LIMITUP_EXCESS250 -0.011, LIMIT_NET250 -0.008) but weak, because limit hits are rare among CSI 300 members. The near-limit frequency flips in 2021. Only usable as an ingredient, so prune it as a standalone branch.
  N52 (explore, parent R, round 6): Lottery demand: retail investors overpay for stocks that recently produced extreme single-day excess gains, so stocks wi | tried 3, accepted 0, best |IC| 0.0199
      notes: MAX_EXCESS20 is sign-stable and strong (0.020) but short-only: its top quintile loses in 2019-2020. Tail-to-vol and max-min asymmetry are weak. Lottery demand identifies losers, not winners. Try it only conditioned on a volatility regime.
  N53 (explore, parent R, round 6): Betting against beta: leverage-constrained and retail investors push up high-beta stocks, so a stock's systematic exposu | tried 3, accepted 0, best |IC| 0.0171
      notes: Index beta flips sign (2021 positive). Beta shift is near zero. INDEX_SYNC250 is strong in 2019 (-0.031) but short-only. Betting against beta does not work on CSI 300 in this period, so prune.
  N54 (explore, parent R, round 6): Closing pressure: the close relative to the day's VWAP shows whether late-session (often institutional) demand pushed th | tried 3, accepted 0, best |IC| 0.0134
      notes: CLOSE_VWAP_MEAN20 is negative in every year (-0.0134 mean) and just under the bar. The frequency and rank versions flip. The close-vs-VWAP level is a weak, stable ingredient; the frequency and rank framings are not usable.
  N55 (mutate, parent N33, round 6): Instead of how persistent volume is, price stickiness (how often a stock's price barely moves, in absolute or market-rel | tried 3, accepted 0, best |IC| 0.0077
      notes: Zero-return and idiosyncratic-quiet frequencies flip sign, with 2021 as the outlier year (0.018-0.019). Doji frequency is near zero. Price stickiness is regime-dependent, so prune.
  N56 (mutate, parent N9, round 6): Instead of the level or regime of volatility, the asymmetry of a stock's idiosyncratic return distribution (excess-retur | tried 3, accepted 0, best |IC| 0.0119
      notes: Idiosyncratic skew is the same sign in all years but weak (0.012, with 2021 at 0.005). Quantile tail balance flips, and intraday skew is weak. Distribution asymmetry does not reach the bar.
  N57 (mutate, parent N5, round 6): Instead of the size or smoothness of a single long trend, the term structure of relative strength (whether excess return | tried 3, accepted 0, best |IC| 0.0166
      notes: Horizon agreement is sign-stable (-0.017) but short-only. Momentum acceleration is the same sign in all years but weak (0.012). The weekly hit rate flips in 2021. The term structure of relative strength mainly flags losers.
  N58 (crossover, parent N9, round 6): Cross-sectional outperformance is more meaningful when it is measured per unit of risk and when it happens on relatively | tried 3, accepted 0, best |IC| 0.0141
      notes: RANK_RANGE_REGIME is positive in all years (0.014), just under the bar, but its sub-formula log(high/low) is now over-used. Vol-scaled rank and calm-day rank flip. Risk-scaled outperformance is not usable.
  N59 (crossover, parent N33, round 6): Persistence and stability of trading activity combined with cross-sectional rank: whether a stock's relative abnormal vo | tried 3, accepted 0, best |IC| 0.0091
      notes: Volume-lead and liquidity-stability rank constructs flip, with 2020 as the outlier. The liquidity-return rank correlation is the same sign in all years but weak (0.009). Combining activity rank with return rank adds no stable signal, so prune.
  N60 (crossover, parent N5, round 6): Long-horizon price strength is healthier when the volume peak came before the price peak and when current activity sits  | tried 3, accepted 0, best |IC| 0.0136
      notes: PV_PEAK_LAG120 is negative in every year but weak (0.0136). HIGH52_QUIET_VOLUME is strong raw (0.017) but redundant (its residual flips in 2020). The product form is weak. The 52-week-high ingredient is absorbed by the library.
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
  N72 (explore, parent R, round 8): Style rotation between the cap-weighted benchmark and the equal-weighted pool (index_ret - mkt_ret) persists over weeks. | tried 3, accepted 0, best |IC| 0.0107
  N73 (explore, parent R, round 8): Price efficiency measured by variance ratios: multi-day return variance relative to daily variance, and intraday range r | tried 3, accepted 0, best |IC| 0.0059
  N74 (explore, parent R, round 8): Investor attention, measured as a stock's cross-sectional rank in traded value over a long horizon, is priced. Stocks ga | tried 3, accepted 0, best |IC| 0.0159
  N75 (mutate, parent N62, round 8): Instead of return seasonality, the predictable timing of information events: abnormal volume and idiosyncratic volatilit | tried 3, accepted 0, best |IC| 0.0138
  N76 (mutate, parent N33, round 8): Instead of how persistent volume is, whether high-volume returns continue or reverse the next day (Llorente et al.) sepa | tried 3, accepted 0, best |IC| 0.0048
  N77 (mutate, parent N9, round 8): Instead of the volatility of the high-low range, the quality of intraday price discovery: how far, how steadily and how  | tried 3, accepted 0, best |IC| 0.0135
  N78 (crossover, parent N62, round 8): Seasonal flows show up as calendar-specific market sensitivity: a stock that led on broad-market days, or held up on dow | tried 3, accepted 0, best |IC| 0.0054
  N79 (crossover, parent N9, round 8): Changes in volatility regime are informative when they come from the stock decoupling from the market: rising idiosyncra | tried 3, accepted 0, best |IC| 0.0150
  N80 (crossover, parent N33, round 8): Long-horizon strength is more durable when trading activity behind it is steady (low volume dispersion, no dry-up, no se | tried 3, accepted 0, best |IC| 0.0076

== Over-used sub-formulas (rejected) ==
  ((high / low) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))

== Ledger: 240 candidates: unstable 101, weak 95, redundant 15, short_only 10, accepted 7, unoriginal 7, invalid 5 ==

== Previous round (8) ==
  [N71] CGO_VW250 = ((close / (ts_sum((vwap * volume), 250) / (ts_sum(volume, 250) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0025, 0.021, -0.0011]
  [N71] VW_EW_COST_GAP120 = -((((ts_sum((vwap * volume), 120) / (ts_sum(volume, 120) + 1)) / ts_mean(vwap, 120)) - 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0154, 0.0233, -0.0019]
  [N71] SUPPORT_VOLUME_SHARE120 = (ts_sum((volume * (vwap < close)), 120) / (ts_sum(volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0165, 0.006, -0.0048]
  [N72] STYLE_MOM_TIMED = (ts_cov((returns - mkt_ret), (index_ret - mkt_ret), 120) * ts_sum((index_ret - mkt_ret), 20))  -> weak (mean |Rank IC| 0.0066 < 0.015); Rank IC [0.0093, 0.0059, 0.0045]
  [N72] STYLE_LOADING120 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0174, 0.0225, -0.0078]
  [N72] STYLE_LOADING_SHIFT = (ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 20) - ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0038, -0.0161, 0.0075]
  [N73] VARIANCE_RATIO5_120 = (ts_std(pct_change(close, 5), 120) / ((2.236 * ts_std(returns, 120)) + 1e-06))  -> weak (mean |Rank IC| 0.0059 < 0.015); Rank IC [-0.0064, -0.0111, -0.0002]
  [N73] EXCESS_VARIANCE_RATIO10_120 = (ts_std(ts_sum((returns - mkt_ret), 10), 120) / ((3.162 * ts_std((returns - mkt_ret), 120)) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0019, -0.0011, 0.0026]
  [N73] INTRADAY_NOISE_RATIO60 = (ts_mean(((high - low) / vwap), 60) / (ts_std(returns, 60) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.0086, 0.0068]
  [N74] ATTN_RANK_GROWTH240 = (ts_mean(rank(dollar_volume), 20) - ts_mean(rank(dollar_volume), 240))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [-0.0172, -0.0049, -0.0137]
  [N74] ATTN_RANK_SLOPE120 = ts_slope(rank(dollar_volume), 120)  -> weak (mean |Rank IC| 0.0064 < 0.015); Rank IC [-0.008, -0.0041, -0.0072]
  [N74] TURNOVER_MEDIAN_RATIO250 = (ts_median(volume, 20) / (ts_median(volume, 250) + 1))  -> short_only (top-quintile excess {'y2019': 0.87, 'y2020': -3.88, 'y2021': -0.44} bp/day: no long-side signal); Rank IC [-0.0179, -0.014, -0.0158]; long bp [0.87, -3.88, -0.44]; turnover 0.007
  [N75] ANNUAL_VOLUME_SEASON = (delay(ts_mean(volume, 20), 228) / (ts_mean(volume, 250) + 1))  -> weak (mean |Rank IC| 0.0085 < 0.015); Rank IC [0.0108, 0.005, 0.0096]
  [N75] ANNUAL_IDIOVOL_SEASON = (delay(ts_std((returns - mkt_ret), 20), 228) / (ts_std((returns - mkt_ret), 250) + 1e-06))  -> weak (mean |Rank IC| 0.0075 < 0.015); Rank IC [0.0121, 0.0093, 0.0012]
  [N75] QUARTER_VOLUME_SEASON = (delay(ts_mean(volume, 10), 58) / (ts_mean(volume, 120) + 1))  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [0.0183, 0.0063, 0.0169]
  [N76] VOL_RET_CONTINUATION120 = ts_corr(delay(((returns - mkt_ret) * (volume / (ts_mean(volume, 20) + 1))), 1), (returns - mkt_ret), 120)  -> weak (mean |Rank IC| 0.0048 < 0.015); Rank IC [-0.0054, -0.0081, -0.001]
  [N76] HIGHVOL_FOLLOW120 = ts_mean(where((delay(volume, 1) > (1.5 * delay(ts_mean(volume, 20), 1))), (sign(delay((returns - mkt_ret), 1)) * (returns - mkt_ret)), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0032, -0.0033, 0.003]
  [N76] RANK_VOL_CONTINUATION120 = ts_corr(delay((rank(returns) * rank((volume / (ts_mean(volume, 20) + 1)))), 1), rank(returns), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0001, 0.0024, -0.0048]
  [N77] CLOSE_VWAP_DISP60 = -(ts_std((close / vwap), 60))  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC [0.0158, 0.0068, 0.018]
  [N77] CLOSE_VWAP_SHIFT = -((ema((close / vwap), 10) - ts_mean((close / vwap), 120)))  -> redundant (residual IC [0.0068, 0.0055, 0.0002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0154, 0.0227, 0.0172]; long bp [0.92, 6.64, 2.81]; turnover 0.242
  [N77] CLOSE_PRESSURE_EXCESS_CORR60 = ts_corr((close / vwap), (returns - mkt_ret), 60)  -> weak (mean |Rank IC| 0.0111 < 0.015); Rank IC [-0.0072, -0.0099, -0.0162]
  [N78] ANNUAL_SEASON_BREADTH_CORR = delay(ts_corr(rank(returns), mkt_breadth, 20), 228)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0073, 0.0022, -0.0049]
  [N78] ANNUAL_SEASON_DOWNMKT = delay(ts_mean(where((mkt_ret < 0), (returns - mkt_ret), 0), 20), 228)  -> weak (mean |Rank IC| 0.0054 < 0.015); Rank IC [0.0058, 0.0051, 0.0053]
  [N78] WEEKDAY_SIGNED_SEASON = (((delay(((returns - mkt_ret) * sign(mkt_ret)), 3) + delay(((returns - mkt_ret) * sign(mkt_ret)), 8)) + delay(((returns - mkt_ret) * sign(mkt_ret)), 13)) + delay(((returns - mkt_ret) * sign(mkt_ret)), 18))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0072, -0.0037, -0.0028]
  [N79] CORR_REGIME_SHIFT = (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))  -> redundant (residual IC [0.0051, -0.0005, 0.0002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0214, 0.0077, 0.0163]; long bp [1.8, 0.88, 3.48]; turnover 0.053
  [N79] IDIO_VOL_REGIME = (ts_std((returns - mkt_ret), 10) / (ts_std((returns - mkt_ret), 120) + 1e-06))  -> short_only (top-quintile excess {'y2019': 1.38, 'y2020': -4.45, 'y2021': 1.73} bp/day: no long-side signal); Rank IC [-0.0237, -0.0069, -0.0144]; long bp [1.38, -4.45, 1.73]; turnover 0.087
  [N79] RANGE_MKT_SENSITIVITY120 = ts_corr(((high - low) / vwap), abs(mkt_ret), 120)  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC [0.0168, 0.0042, 0.0113]
  [N80] SMOOTH_TREND_STEADY_VOL = (rank((ts_rsquare(close, 120) * sign(ts_slope(close, 120)))) - rank((ts_std(volume, 120) / (ts_mean(volume, 120) + 1))))  -> redundant (residual IC [0.0035, -0.0011, -0.0049] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0177, 0.0339, 0.0053]; long bp [5.58, 12.85, -1.72]; turnover 0.002
  [N80] WINNER_LOW_WEEKLY_VOLPERSIST = (rank(ts_sum((returns - mkt_ret), 120)) - rank(ts_corr(volume, delay(volume, 5), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0016, 0.0236, 0.0009]
  [N80] NEAR_HIGH_VOLUME_FLOOR = ((close / ts_max(close, 120)) * (ts_min(volume, 60) / (ts_mean(volume, 60) + 1)))  -> redundant (residual IC [0.0028, -0.005, -0.0006] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0167, 0.0245, 0.0096]; long bp [-0.5, 6.58, -2.53]; turnover 0.017

== Your task (round 9) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x mutate N9: Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression breakouts that predict f | factors: ['(ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))', '(ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06))', '(ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06))']
   - 1 x crossover N9 x N10: [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain] x [Consistency of cross-sectional outperformance (how often and how stably a stock ranks high]
   - 1 x crossover N62 x N3: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N33 x N10: [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus] x [Consistency of cross-sectional outperformance (how often and how stably a stock ranks high]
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
