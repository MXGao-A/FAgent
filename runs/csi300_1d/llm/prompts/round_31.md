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

== Library: 31 factors in 18 families (family size, representative, stats) ==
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
  [1] OVERNIGHT_RANK_MEAN120 = ts_mean(rank(((open - delay(close, 1)) / delay(close, 1))), 120) | Rank IC [0.021, 0.0172, 0.0083] | long bp [2.32, 5.0, -1.41] | turnover 0.006 | residual IC [0.0051, 0.007, 0.0078]
  [1] ATTN_SOURCE_GAP120 = (ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120) - ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120)) | Rank IC [-0.0282, -0.0151, -0.0057] | long bp [1.18, -2.74, 2.27] | turnover 0.008 | residual IC [-0.0025, -0.0046, -0.0086]
  [1] TREND_RESI120_VOLADJ = (ts_resi(log(close), 120) / (ts_std(returns, 120) + 0.005)) | Rank IC [-0.0231, -0.0233, -0.0205] | long bp [0.75, 3.17, 1.35] | turnover 0.034 | residual IC [-0.0036, -0.0085, -0.003]

== Hypothesis tree (most recent 40 nodes) ==
  N261 (explore, parent R, round 27): Listing maturity: how long a stock has traded is a slow characteristic that no price-volume feature represents; recently | tried 3, accepted 0, best |IC| 0.0084
      notes: Listing age flips sign in raw, age-scaled momentum and age-minus-vol forms (|IC| <= 0.012). Listing maturity carries no stable signal in CSI 300, so prune.
  N262 (explore, parent R, round 27): Price delay (Hou-Moskowitz): stocks whose returns respond to the market with a lag incorporate information slowly, and t | tried 3, accepted 0, best |IC| 0.0115
      notes: Lagged-index correlation is negative every year but weak (0.011-0.012); the 250-day excess form is strong raw (0.010-0.027) but its residual flips in 2019. Price delay is consistent but redundant or weak.
  N263 (explore, parent R, round 27): Lottery demand (Bali-Cakici-Whitelaw MAX): retail investors overpay for stocks with occasional extreme up days relative  | tried 3, accepted 0, best |IC| 0.0129
      notes: MAX-type lottery measures are negative but weak (0.007-0.011); the extreme-day net share is positive every year but weak (0.013) and near zero in 2021. Lottery demand is too weak, so prune.
  N264 (explore, parent R, round 27): Long-horizon price-volume coupling: over a full year, stocks whose up moves come with rising volume are accumulated by i | tried 3, accepted 0, best |IC| 0.0095
      notes: Return-volume-change correlation flips in 2021; rank correlation and the 60-vs-250 shift are negative every year but weak (0.009-0.010). Long-horizon price-volume coupling is too weak, so prune.
  N265 (mutate, parent N62, round 27): Instead of calendar recurrence, quiet-day drift: market-relative returns earned on low-volume days reflect gradual, unat | tried 3, accepted 0, best |IC| 0.0149
      notes: Quiet-day excess drift is positive every year and just misses the bar (0.0149); the skipped quiet-day rank form is strong (0.014-0.031) but redundant with XS_RANK_MEAN120. Quiet-day drift is a near-miss ingredient.
  N266 (mutate, parent N193, round 27): Instead of what drives volume, volume-volatility elasticity: if a stock's volume surges come with wide ranges, its tradi | tried 3, accepted 0, best |IC| 0.0068
      notes: Volume-surge vs range and body elasticities flip in every form (|IC| <= 0.007). Volume-volatility elasticity is not a carrier, so prune.
  N267 (mutate, parent N145, round 27): Instead of return standing, traded-value standing: a stock climbing the cross-sectional ranking of traded value relative | tried 3, accepted 0, best |IC| 0.0151
      notes: Traded-value standing shift is negative every year but weak (0.012-0.014); the z-scored form passes IC (0.015) but is short-only in 2020. DV standing trajectory is consistent but flags losers.
  N268 (crossover, parent N33, round 27): Long-horizon trend strength is more reliable when the stock's volatility and trading activity do not cluster: steady tre | tried 3, accepted 0, best |IC| 0.0146
      notes: 52-week-high minus vol clustering just misses (0.0146); momentum and trend-Sharpe forms are strong raw (0.019-0.022) but redundant with MOM_250_20. Trend plus non-persistence stays redundant.
  N269 (crossover, parent N145, round 27): Acceleration of relative strength is informative when measured in volatility units or when uncertainty about volatility  | tried 3, accepted 0, best |IC| 0.0040
      notes: Vol-adjusted excess acceleration and low-VoV inflection are negative every year with positive long bp but fully redundant (residual ~0); range-contraction product flips. Acceleration in any scaling is already spanned.
  N270 (crossover, parent N193, round 27): Market-driven attention (trading that reacts to index moves rather than own news) is a strong raw signal; paired with lo | tried 3, accepted 0, best |IC| 0.0083
      notes: Market attention times 52-week high and trend-signed attention flip; attention plus skip-momentum is strong raw (0.013-0.028) but redundant. Market attention combined with trend level adds nothing; try asymmetric attention.
  N271 (explore, parent R, round 28): Closing pressure: stocks that persistently close above their day's VWAP have buyers (often informed or institutional) pu | tried 3, accepted 0, best |IC| 0.0119
      notes: Close-vs-VWAP level forms flip (positive only in 2020); the 15-vs-120 shift is negative every year but weak (0.012). Closing pressure is a weak ingredient only, so prune.
  N272 (explore, parent R, round 28): Illiquidity premium (Amihud): stocks whose prices move a lot per unit of traded value are costly to trade and earn a com | tried 3, accepted 0, best |IC| 0.0138
      notes: Amihud level and rank-gap forms are negative every year but weak (0.012-0.014) and fade in 2021; the 20-vs-250 shift flips. Illiquidity is consistent but below the strength bar.
  N273 (explore, parent R, round 28): Capital gains overhang (Grinblatt-Han): the disposition effect makes holders with unrealised gains sell too early, so pr | tried 3, accepted 0, best |IC| 0.0156
      notes: Capital gains overhang flips in 120- and 250-day forms; the 60-vs-250 cost-basis gap was a repeat. Disposition overhang does not carry a stable signal, so prune.
  N274 (explore, parent R, round 28): Robust relative strength: the median and lower quantiles of daily market-relative returns measure the typical day, ignor | tried 3, accepted 0, best |IC| 0.0142
      notes: Median and lower-quartile excess returns are positive every year but weak (0.012-0.013); the vol-scaled quantile asymmetry flips in 2021. Robust relative strength is a near-miss ingredient.
  N275 (mutate, parent N62, round 28): Instead of calendar recurrence, post-event drift after abnormal volume shocks: the market-relative return on days with a | tried 3, accepted 0, best |IC| 0.0160
      notes: Volume-spike excess returns are negative every year (0.012-0.020) but the strong form is redundant (residual flips) and the 60-day form was a repeat. Post-shock reversal is already spanned.
  N276 (mutate, parent N193, round 28): Instead of what drives volume, directional money flow: the share of traded value occurring on days a stock beats the mar | tried 3, accepted 0, best |IC| 0.0025
      notes: Up-day traded-value share flips in level form; its 20-vs-120 shift is negative every year but fully redundant; the impact asymmetry was too complex. Directional money flow adds nothing, so prune.
  N277 (mutate, parent N145, round 28): Instead of the trajectory of standing, market-state dependence: stocks whose excess returns rise after the market has be | tried 3, accepted 0, best |IC| 0.0045
      notes: Excess-return dependence on prior market trend flips in correlation and sign-conditioned forms; the 250-day form broke the look-back limit. Market-state dependence carries no signal, so prune.
  N278 (crossover, parent N62, round 28): Calendar-recurring strength is more reliable for stocks whose own trading activity and volatility do not persist, becaus | tried 3, accepted 0, best |IC| 0.0014
      notes: Seasonal standing combined with volume or volatility non-persistence is strong raw (0.019-0.023) with positive long bp, but all residuals flip. The combination is spanned by ANNUAL_SEASON_RANK and VOL_AUTOCORR120.
  N279 (crossover, parent N193, round 28): Market attention is informative when it is directional: stocks whose volume rises on index up days rather than down days | tried 3, accepted 0, best |IC| 0.0146
      notes: Up-vs-down index attention asymmetry flips in 2021 alone and with trend R2; trend R2 minus attention is weak (0.010). Directional attention is unstable, so prune.
  N280 (crossover, parent N33, round 28): Persistence matters relative to the volatility regime: volatility clustering during a vol expansion signals a lasting un | tried 3, accepted 0, best |IC| 0.0144
      notes: Vol clustering scaled by vol term is negative every year but weak (0.0144); weekly range and volume persistence forms flip. Persistence conditioned on vol regime is a near-miss only.
  N281 (explore, parent R, round 29): Frog-in-the-pan (Da-Gurun-Warachka): momentum built from many small steady gains (continuous information) persists, whil | tried 3, accepted 0, best |IC| 0.0024
      notes: Two forms reused the 250/20 momentum sub-formula and were structural copies of MOM_250_20; the excess-return information-discreteness form flips (0.0045, 0.0099, 0.0018). Frog-in-the-pan carries no independent signal, so prune.
  N282 (explore, parent R, round 29): Tug of war (Lou-Polk-Skouras): intraday and overnight returns are driven by different clienteles; in A-shares retail-dri | tried 3, accepted 0, best |IC| 0.0129
      notes: Intraday rank mean flips in 2019; intraday-minus-total is negative every year but weak (0.0129); the 20-vs-250 intraday shift is strong (0.011-0.023) with positive long bp but its residual flips. Tug of war is spanned by existing intraday and reversal features.
  N283 (explore, parent R, round 29): Price efficiency: stocks whose returns are serially correlated (trending at weekly scale, variance ratio above one) inco | tried 3, accepted 0, best |IC| 0.0086
      notes: Excess autocorrelation and variance ratio are negative every year but very weak (0.006-0.007); weekly autocorrelation flips. Serial-correlation efficiency is not a carrier, so prune.
  N284 (explore, parent R, round 29): Betting-against-beta and price synchronicity: high-beta stocks are overbought by leverage-constrained investors, and sto | tried 3, accepted 0, best |IC| 0.0171
      notes: Beta and beta shift flip or are near zero; synchronicity is positive every year (0.031 in 2019) but short-only. Beta-type exposure only flags losers, so prune.
  N285 (mutate, parent N62, round 29): Instead of calendar recurrence, price stickiness: the share of days with near-zero price moves (Lesmond zero-return meas | tried 3, accepted 0, best |IC| 0.0089
      notes: Zero-return share flips in level, shift and vol-adjusted forms (|IC| <= 0.009). Price stickiness carries no stable signal in CSI 300, so prune.
  N286 (mutate, parent N193, round 29): Instead of what drives volume, intraday excursion asymmetry from the open: whether a stock's session reaches further abo | tried 3, accepted 0, best |IC| 0.0143
      notes: Excursion asymmetry flips in level and rank forms; the 20-vs-120 rank shift is negative every year but weak (0.0143). Open-anchored excursion is a near-miss ingredient only.
  N287 (mutate, parent N145, round 29): Instead of the trajectory of return standing, intraday support: how far a stock recovers from its session low relative t | tried 3, accepted 0, best |IC| 0.0183
      notes: Low-recovery and net-shadow levels flip; the 20-vs-250 recovery shift is negative every year and strong (0.018) but short-only. Intraday support shifts flag losers rather than winners.
  N288 (crossover, parent N33, round 29): Trends built from frequent steady outperformance are more durable when the stock's trading activity does not persist, be | tried 3, accepted 0, best |IC| 0.0105
      notes: Beat-share minus volume persistence is strong raw (0.028-0.036, positive long bp) but redundant (residual flips); trend R2 and sign-persistence products are weak. Steady-trend plus non-persistence is spanned by MOM_250_20 and VOL_AUTOCORR120.
  N289 (crossover, parent N33, round 29): A change in the persistence of range shocks between the quarter and the year signals a shift in uncertainty regime, and  | tried 3, accepted 0, best |IC| 0.0152
      notes: Two forms were structural copies of RANGE because they used (high-low)/open; DV non-persistence plus calm is positive every year but short-only in 2021. Avoid the RANGE sub-formula; regime-shift persistence is not a winner-picker.
  N290 (crossover, parent N145, round 29): Cross-sectional standing changes are more informative when the standing itself is not persistent and the stock's volume  | tried 3, accepted 0, best |IC| 0.0147
      notes: Inflection times volume persistence just misses (0.0147); the rank-sum with DV persistence is strong with positive long bp but redundant; weekly standing persistence flips. Inflection plus persistence is spanned by the library.
  N291 (explore, parent R, round 30): Downside resilience under broad market stress: stocks that hold up relative to the market on days when most of the pool  | tried 3, accepted 0, best |IC| 0.0020
  N292 (explore, parent R, round 30): Where volume trades inside the day: when a stock's VWAP sits near the session low, volume is absorbed at low prices (acc | tried 3, accepted 0, best |IC| 0.0066
  N293 (explore, parent R, round 30): Shape of the volume distribution: stocks whose volume comes in rare spikes are driven by episodic retail attention, whil | tried 3, accepted 0, best |IC| 0.0108
  N294 (explore, parent R, round 30): Small-versus-large style exposure: the gap between the equal-weighted pool return and the cap-weighted index return is a | tried 3, accepted 0, best |IC| 0.0131
  N295 (mutate, parent N62, round 30): Instead of calendar recurrence, breakout event frequency: stocks that repeatedly set new short-term highs (and rarely ne | tried 3, accepted 0, best |IC| 0.0149
  N296 (mutate, parent N193, round 30): Instead of what drives volume, liquidity dry-up: when a stock's volume floor falls far below its long-run level, sellers | tried 3, accepted 0, best |IC| 0.0117
  N297 (mutate, parent N145, round 30): Instead of the trajectory of standing, volatility asymmetry: stocks whose risk is mainly on the downside relative to the | tried 3, accepted 0, best |IC| 0.0085
  N298 (crossover, parent N62, round 30): Recurring attention events (earnings, annual meetings) repeat at the annual lag: last year's same-period abnormal volume | tried 3, accepted 0, best |IC| 0.0042
  N299 (crossover, parent N145, round 30): A change in cross-sectional standing is informative when read against a long, smooth trend: a recent dip in standing ins | tried 3, accepted 0, best |IC| 0.0139
  N300 (crossover, parent N62, round 30): Volatility regimes also recur at the annual lag: last year's same-period volatility predicts recurring uncertainty, and  | tried 3, accepted 0, best |IC| 0.0143

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((high - low) / vwap)
  ((open - delay(close, 1)) / delay(close, 1))
  (abs(returns) / (dollar_volume + 1))
  (open - delay(close, 1))
  (open / delay(close, 1))
  (volume / ts_mean(volume, 20))
  abs((returns - mkt_ret))
  delay((returns - mkt_ret), 1)
  delay(abs(returns), 1)
  log((age + 1))
  log((volume + 1))
  ts_mean(rank(returns), 20)
  ts_mean(rank(returns), 60)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 900 candidates: unstable 366, weak 321, redundant 88, unoriginal 44, short_only 38, invalid 15, accepted 11, repeat 7, too_complex 5, empty 4, overused 1 ==

== Previous round (30) ==
  [N291] WEAK_BREADTH_EXCESS120 = (ts_sum(where((mkt_breadth < 0.35), (returns - mkt_ret), 0), 120) / (ts_sum((mkt_breadth < 0.35), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0106, 0.0074, 0.0092]
  [N291] BREADTH_CAPTURE_GAP120 = (ts_mean(where((mkt_breadth > 0.65), (returns - mkt_ret), 0), 120) - ts_mean(where((mkt_breadth < 0.35), (returns - mkt_ret), 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0086, -0.0053, -0.0078]
  [N291] WEAK_BREADTH_RANK250 = ts_mean(where((mkt_breadth < 0.3), rank(returns), 0.5), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0115, 0.0113, -0.0016]
  [N292] VWAP_LOC60 = ts_mean(((vwap - low) / ((high - low) + (0.001 * close))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.004, 0.017, -0.0121]
  [N292] VWAP_LOC_RANK120 = ts_mean(rank(((vwap - low) / ((high - low) + (0.001 * close)))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.006, 0.0232, -0.0046]
  [N292] VWAP_LOC_SHIFT10_120 = (ts_mean(rank(((vwap - low) / ((high - low) + (0.001 * close)))), 10) - ts_mean(rank(((vwap - low) / ((high - low) + (0.001 * close)))), 120))  -> weak (mean |Rank IC| 0.0066 < 0.015); Rank IC [-0.0035, -0.0063, -0.01]
  [N293] VOL_SKEW120 = ts_skew(volume, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0112, -0.0192, 0.0026]
  [N293] DV_RANK_SKEW250 = ts_skew(rank(dollar_volume), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0205, -0.0191, 0.0071]
  [N293] VOL_TAIL_RATIO120 = (ts_quantile(volume, 120, 0.9) / (ts_median(volume, 120) + 1))  -> redundant (residual IC [0.0017, -0.0047, 0.0071] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0161, -0.0322, -0.0063]; long bp [4.76, 10.47, 2.37]; turnover 0.005
  [N294] STYLE_CORR120 = ts_corr(returns, (mkt_ret - index_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0178, -0.0251, 0.0036]
  [N294] STYLE_EXCESS_CORR250 = ts_corr((returns - index_ret), (mkt_ret - index_ret), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0162, -0.0223, 0.0114]
  [N294] STYLE_CORR_SHIFT40_250 = (ts_corr(returns, (mkt_ret - index_ret), 40) - ts_corr(returns, (mkt_ret - index_ret), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0051, -0.006, -0.0121]
  [N295] NEWHIGH_NET_FREQ120 = (ts_mean((close >= ts_max(close, 20)), 120) - ts_mean((close <= ts_min(close, 20)), 120))  -> weak (mean |Rank IC| 0.0106 < 0.015); Rank IC [0.0041, 0.0265, 0.0012]
  [N295] QUIET_BREAKOUT_FREQ120 = ts_mean(((close >= ts_max(close, 60)) * (volume < ts_mean(volume, 60))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0095, 0.0312, -0.0011]
  [N295] NEWHIGH_NET_COUNT120 = (ts_sum((close >= ts_max(close, 120)), 120) - ts_sum((close <= ts_min(close, 120)), 120))  -> weak (mean |Rank IC| 0.0149 < 0.015); Rank IC [0.0072, 0.0282, 0.0092]
  [N296] VOL_FLOOR20_230 = (ts_min(volume, 20) / (ts_mean(volume, 230) + 1))  -> weak (mean |Rank IC| 0.0075 < 0.015); Rank IC [-0.004, -0.0057, -0.0128]
  [N296] VOL_LOW_RECENCY60 = ts_argmin(volume, 60)  -> weak (mean |Rank IC| 0.0117 < 0.015); Rank IC [0.0077, 0.0041, 0.0232]
  [N296] DRYUP_NEAR_LOW = (rank(-((ts_min(volume, 10) / (ts_mean(volume, 120) + 1)))) * rank((ts_min(low, 120) / close)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0021, -0.0066, 0.0023]
  [N297] EXCESS_DOWNSIDE_SHARE120 = (ts_std(min((returns - mkt_ret), 0), 120) / (ts_std((returns - mkt_ret), 120) + 0.0001))  -> weak (mean |Rank IC| 0.0085 < 0.015); Rank IC [0.0135, 0.0051, 0.007]
  [N297] SEMIVAR_ASYM250 = ((ts_mean(signed_power(max(returns, 0), 2), 250) - ts_mean(signed_power(min(returns, 0), 2), 250)) / (ts_mean(signed_power(returns, 2), 250) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0037, -0.0031, 0.0037]
  [N297] UP_DOWN_EXCESS_RANK120 = (ts_mean(rank(max((returns - mkt_ret), 0)), 120) - ts_mean(rank(-(min((returns - mkt_ret), 0))), 120))  -> redundant (residual IC [-0.0011, -0.0002, 0.0019] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.008, 0.0306, 0.0085]; long bp [3.1, 11.37, -4.5]; turnover 0.013
  [N298] SEASON_VOL_SURGE = delay(ts_mean(rank((volume / ts_mean(volume, 5))), 20), 224)  -> unoriginal (structural similarity 1.00 with VRATIO5)
  [N298] SEASON_ATTN_EXCESS = delay(ts_sum(((returns - mkt_ret) * (volume / ts_mean(volume, 5))), 20), 224)  -> unoriginal (structural similarity 1.00 with VRATIO5)
  [N298] SEASON_MINUS_MKT_ATTN = (rank(delay(ts_sum((returns - mkt_ret), 20), 228)) - rank(ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0141, 0.0037, -0.0022]
  [N299] INFLECT40_X_TREND_R2 = ((ts_mean(rank(returns), 40) - delay(ts_mean(rank(returns), 40), 80)) * ts_rsquare(log(close), 250))  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [-0.0045, -0.0193, -0.0178]
  [N299] TREND_QUALITY_MINUS_RECENT = (rank((ts_slope(log(close), 250) / (ts_std(returns, 250) + 0.005))) - rank(ts_mean(rank(returns), 10)))  -> redundant (residual IC [0.0097, -0.0015, -0.0006] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0205, 0.0271, 0.0138]; long bp [3.18, 5.31, 3.11]; turnover 0.077
  [N299] LONG_STANDING_MINUS_RECENT = (delay(ts_mean(rank(returns), 200), 20) - ts_mean(rank(returns), 15))  -> redundant (residual IC [0.0081, 0.0033, 0.0] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0222, 0.027, 0.0145]; long bp [1.67, 4.28, 1.97]; turnover 0.084
  [N300] SEASON_VOL_RATIO = (delay(ts_std(returns, 20), 228) / (ts_std(returns, 250) + 0.001))  -> weak (mean |Rank IC| 0.0076 < 0.015); Rank IC [0.0103, 0.0077, 0.0048]
  [N300] SEASON_SHARPE = (delay(ts_sum((returns - mkt_ret), 20), 228) / (delay(ts_std(returns, 20), 228) + 0.005))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.0134, 0.0173, 0.0122]
  [N300] SEASON_VOL_SURPRISE = (ts_std(returns, 20) / (delay(ts_std(returns, 20), 228) + 0.001))  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [-0.016, -0.013, -0.0127]

== Your task (round 31) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N193: Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves while others react to their own news; stocks whose v | factors: ['ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120)', 'ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120)', '(ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120) - ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120))']
   - 1 x mutate N145: Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration between consecutive qua | factors: ['(ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))', 'ts_slope(ts_mean(rank(returns), 10), 120)', '((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) / (ts_std(rank(returns), 120) + 0.01))']
   - 1 x crossover N33 x N9: [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus] x [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain]
   - 1 x crossover N193 x N33: [Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves wh] x [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus]
   - 1 x crossover N193 x N5: [Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves wh] x [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p]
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
