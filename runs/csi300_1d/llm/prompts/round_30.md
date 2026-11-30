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
  N251 (explore, parent R, round 26): Anchoring to the 52-week high (George-Hwang): investors under-react to good news for stocks near their annual high, so p | tried 3, accepted 0, best |IC| 0.0123
      notes: Vol-adjusted 52-week-high distance flips in 2021 and high/low recency is weak (0.012); the 250-vs-60 high gap is positive every year but redundant (residual 0.003-0.006). Anchoring is already captured by price-position features, so prune.
  N252 (explore, parent R, round 26): Coskewness (Harvey-Siddique): stocks that do well when the market makes large moves (positive coskewness) are hedges inv | tried 3, accepted 0, best |IC| 0.0126
      notes: Excess coskewness and excess skew flip sign; index coskewness at 250 days is positive every year but weak (0.0126). Coskewness does not carry a stable signal, so prune.
  N253 (explore, parent R, round 26): Extreme-move events: the count of near-limit up and down days over half a year marks stocks with retail speculative epis | tried 3, accepted 0, best |IC| 0.0085
      notes: Big-move and limit-event net counts are negative every year but weak (0.008-0.009); the big-up share flips. Extreme-move counts are too sparse to carry signal, so prune.
  N254 (explore, parent R, round 26): Overnight risk share: stocks whose volatility comes mainly from overnight gaps carry information arriving outside tradin | tried 3, accepted 0, best |IC| 0.0094
      notes: Overnight volatility share and overnight absolute-gap standing flip; the overnight vol term structure is negative every year but weak (0.009). Overnight risk share is not a carrier, so prune.
  N255 (mutate, parent N62, round 26): Instead of calendar recurrence, idiosyncratic (beta-hedged) momentum: the part of half-year and yearly returns not expla | tried 3, accepted 0, best |IC| 0.0049
      notes: Beta-hedged momentum at 120 days and the idiosyncratic Sharpe flip; the 230-day skip-20 form is strong raw (0.020-0.029) but its residual flips in 2021 against MOM_250_20. Idiosyncratic momentum is redundant, so prune.
  N256 (mutate, parent N193, round 26): Instead of what drives volume, liquidity stability: stocks whose traded-value standing is stable over half a year have a | tried 3, accepted 0, best |IC| 0.0153
      notes: DV rank std was a repeat, DV CV flips in 2021, and the DV rank range is negative every year but weak (0.0139). Liquidity stability is consistent but just below the strength bar.
  N257 (mutate, parent N145, round 26): Instead of the trajectory of close-to-close standing, persistent intraday close location: stocks that repeatedly close n | tried 3, accepted 0, best |IC| 0.0122
      notes: 120-day close location flips; upper-shadow standing is positive every year but weak (0.009); the 20-vs-250 close-location shift is negative every year but weak (0.012). Close location is a weak ingredient only.
  N258 (crossover, parent N145, round 26): An improvement in cross-sectional standing is more durable when it happens during a volatility contraction: quiet relati | tried 3, accepted 0, best |IC| 0.0128
      notes: Calm-conditioned inflection is weak (0.013), the range-contraction product flips, and the vol-term scaled inflection is negative every year with positive long bp but its residual flips in 2021. Volatility contraction does not add to standing inflection.
  N259 (crossover, parent N193, round 26): Stocks whose trading is driven by market-wide moves and that hold a strong long-horizon relative standing (excluding the | tried 3, accepted 0, best |IC| 0.0165
      notes: The attention x skip-standing product was a structural copy of XS_RANK_MEAN120, attention minus rank volatility is short-only, and DV-standing market correlation flips. Standing is a poor partner for market attention.
  N260 (crossover, parent N62, round 26): Calendar-recurring strength is more likely to recur when the stock is currently in a calm volatility regime, because rec | tried 3, accepted 0, best |IC| 0.0126
      notes: Calm-range seasonal rank is positive every year but weak (0.0126), vol-adjusted weekday seasonality is near zero, and the vol-term product flips. Calm-regime conditioning does not lift seasonality, so prune.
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
  N282 (explore, parent R, round 29): Tug of war (Lou-Polk-Skouras): intraday and overnight returns are driven by different clienteles; in A-shares retail-dri | tried 3, accepted 0, best |IC| 0.0129
  N283 (explore, parent R, round 29): Price efficiency: stocks whose returns are serially correlated (trending at weekly scale, variance ratio above one) inco | tried 3, accepted 0, best |IC| 0.0086
  N284 (explore, parent R, round 29): Betting-against-beta and price synchronicity: high-beta stocks are overbought by leverage-constrained investors, and sto | tried 3, accepted 0, best |IC| 0.0171
  N285 (mutate, parent N62, round 29): Instead of calendar recurrence, price stickiness: the share of days with near-zero price moves (Lesmond zero-return meas | tried 3, accepted 0, best |IC| 0.0089
  N286 (mutate, parent N193, round 29): Instead of what drives volume, intraday excursion asymmetry from the open: whether a stock's session reaches further abo | tried 3, accepted 0, best |IC| 0.0143
  N287 (mutate, parent N145, round 29): Instead of the trajectory of return standing, intraday support: how far a stock recovers from its session low relative t | tried 3, accepted 0, best |IC| 0.0183
  N288 (crossover, parent N33, round 29): Trends built from frequent steady outperformance are more durable when the stock's trading activity does not persist, be | tried 3, accepted 0, best |IC| 0.0105
  N289 (crossover, parent N33, round 29): A change in the persistence of range shocks between the quarter and the year signals a shift in uncertainty regime, and  | tried 3, accepted 0, best |IC| 0.0152
  N290 (crossover, parent N145, round 29): Cross-sectional standing changes are more informative when the standing itself is not persistent and the stock's volume  | tried 3, accepted 0, best |IC| 0.0147

== Over-used sub-formulas (rejected) ==
  ((delay(close, 20) / delay(close, 250)) - 1)
  ((high - low) / close)
  ((high - low) / vwap)
  ((open - delay(close, 1)) / delay(close, 1))
  (abs(returns) / (dollar_volume + 1))
  (delay(close, 20) / delay(close, 250))
  (open - delay(close, 1))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  delay((returns - mkt_ret), 1)
  delay(abs(returns), 1)
  log((age + 1))
  log((volume + 1))
  ts_mean(rank(returns), 20)
  ts_mean(rank(returns), 60)

== Ledger: 870 candidates: unstable 352, weak 311, redundant 84, unoriginal 42, short_only 38, invalid 15, accepted 11, repeat 7, too_complex 5, empty 4, overused 1 ==

== Previous round (29) ==
  [N281] FIP_ID250 = (sign(((delay(close, 20) / delay(close, 250)) - 1)) * delay((ts_mean((returns < 0), 230) - ts_mean((returns > 0), 230)), 20))  -> unoriginal (structural similarity 1.00 with MOM_250_20)
  [N281] FIP_EXCESS120 = (sign(ts_mean((returns - mkt_ret), 120)) * (ts_mean((returns < mkt_ret), 120) - ts_mean((returns > mkt_ret), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0045, 0.0099, 0.0018]
  [N281] MOM_PLUS_BEAT_SHARE = (rank(((delay(close, 20) / delay(close, 250)) - 1)) + rank(delay(ts_mean((returns > mkt_ret), 230), 20)))  -> unoriginal (structural similarity 1.00 with MOM_250_20)
  [N282] INTRADAY_RANK_MEAN120 = ts_mean(rank(((close / open) - 1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.008, 0.0176, 0.0092]
  [N282] INTRADAY_MINUS_TOTAL_RANK120 = ts_mean((rank(((close / open) - 1)) - rank(returns)), 120)  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [-0.0194, -0.016, -0.0034]
  [N282] INTRADAY_SHIFT20_250 = (ts_mean(rank(((close / open) - 1)), 20) - ts_mean(rank(((close / open) - 1)), 250))  -> redundant (residual IC [-0.0036, 0.0024, 0.0036] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0229, -0.011, -0.0149]; long bp [1.3, 1.5, 2.72]; turnover 0.066
  [N283] EXCESS_AUTOCORR250 = ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 250)  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [-0.007, -0.0113, -0.0032]
  [N283] VARIANCE_RATIO5_120 = (ts_std(pct_change(close, 5), 120) / ((ts_std(returns, 120) * 2.236) + 0.0001))  -> weak (mean |Rank IC| 0.0060 < 0.015); Rank IC [-0.0064, -0.0112, -0.0005]
  [N283] WEEKLY_AUTOCORR240 = ts_corr(pct_change(close, 5), delay(pct_change(close, 5), 5), 240)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0209, 0.0014, -0.0064]
  [N284] BETA250 = (ts_cov(returns, index_ret, 250) / ((ts_std(index_ret, 250) * ts_std(index_ret, 250)) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0185, 0.0058, -0.0104]
  [N284] BETA_SHIFT60_250 = ((ts_cov(returns, index_ret, 60) / ((ts_std(index_ret, 60) * ts_std(index_ret, 60)) + 1e-08)) - (ts_cov(returns, index_ret, 250) / ((ts_std(index_ret, 250) * ts_std(index_ret, 250)) + 1e-08)))  -> weak (mean |Rank IC| 0.0043 < 0.015); Rank IC [0.0034, 0.0017, 0.0078]
  [N284] SYNCHRONICITY250 = signed_power(ts_corr(returns, index_ret, 250), 2)  -> short_only (top-quintile excess {'y2019': 2.85, 'y2020': -4.23, 'y2021': -0.92} bp/day: no long-side signal); Rank IC [0.0314, 0.01, 0.0098]; long bp [2.85, -4.23, -0.92]; turnover 0.001
  [N285] STICKY_SHARE120 = ts_mean((abs(returns) < 0.003), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0025, -0.001, 0.0185]
  [N285] STICKY_SHIFT20_120 = (ts_mean((abs(returns) < 0.003), 20) - ts_mean((abs(returns) < 0.003), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0012, -0.0012, 0.0025]
  [N285] STICKY_BEYOND_VOL120 = (rank(ts_mean((abs(returns) < 0.003), 120)) - rank(ts_std(returns, 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0064, -0.0001, 0.0204]
  [N286] EXCURSION_ASYM60_VOLADJ = (ts_mean((((high + low) / open) - 2), 60) / (ts_std(returns, 60) + 0.005))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0166, 0.002, -0.0088]
  [N286] EXCURSION_RANK120 = ts_mean(rank((log((high / open)) - log((open / low)))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0024, 0.0112, 0.0102]
  [N286] EXCURSION_SHIFT20_120 = (ts_mean(rank((((high + low) / open) - 2)), 20) - ts_mean(rank((((high + low) / open) - 2)), 120))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [-0.0192, -0.0119, -0.0117]
  [N287] LOW_RECOVERY_RANK120 = ts_mean(rank(((close - low) / delay(close, 1))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0066, 0.0139, -0.018]
  [N287] NET_SHADOW_RANK60 = ts_mean((rank(((close - low) / delay(close, 1))) - rank(((high - close) / delay(close, 1)))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0048, 0.0132, -0.0044]
  [N287] LOW_RECOVERY_SHIFT20_250 = (ts_mean(rank(((close - low) / delay(close, 1))), 20) - ts_mean(rank(((close - low) / delay(close, 1))), 250))  -> short_only (top-quintile excess {'y2019': 0.14, 'y2020': -1.56, 'y2021': 1.17} bp/day: no long-side signal); Rank IC [-0.0241, -0.0157, -0.0151]; long bp [0.14, -1.56, 1.17]; turnover 0.023
  [N288] BEAT_SHARE_MINUS_VOLPERSIST = (rank(delay(ts_mean((returns > mkt_ret), 230), 20)) - rank(ts_corr(volume, delay(volume, 1), 120)))  -> redundant (residual IC [0.007, -0.0061, -0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0283, 0.0355, 0.0049]; long bp [3.88, 11.4, 1.55]; turnover 0.004
  [N288] TREND_R2_X_NONCLUSTER120 = ((ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120))) * (1 - ts_corr(signed_power(returns, 2), delay(signed_power(returns, 2), 1), 120)))  -> weak (mean |Rank IC| 0.0105 < 0.015); Rank IC [0.0071, 0.0225, 0.002]
  [N288] EXCESS_SIGN_PERSIST_TREND = (ts_corr(sign((returns - mkt_ret)), delay(sign((returns - mkt_ret)), 1), 120) * sign(ts_mean((returns - mkt_ret), 120)))  -> weak (mean |Rank IC| 0.0019 < 0.015); Rank IC [-0.0014, -0.0017, -0.0025]
  [N289] RANGE_PERSIST_TERM60_250 = (ts_corr(((high - low) / open), delay(((high - low) / open), 1), 60) - ts_corr(((high - low) / open), delay(((high - low) / open), 1), 250))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N289] VOLPERSIST_X_RANGE_EXPANSION = (ts_corr(volume, delay(volume, 1), 60) * (ts_mean(((high - low) / open), 20) / (ts_mean(((high - low) / open), 250) + 0.0001)))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N289] DV_NONPERSIST_PLUS_CALM = (rank(-(ts_corr(dollar_volume, delay(dollar_volume, 1), 250))) + rank(-((ts_std(returns, 20) / (ts_std(returns, 250) + 0.001)))))  -> short_only (top-quintile excess {'y2019': 0.5, 'y2020': 1.27, 'y2021': -2.36} bp/day: no long-side signal); Rank IC [0.0188, 0.0193, 0.0076]; long bp [0.5, 1.27, -2.36]; turnover 0.018
  [N290] INFLECT_X_VOLPERSIST = ((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) * (1 + ts_corr(volume, delay(volume, 1), 120)))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [-0.0134, -0.0091, -0.0216]
  [N290] INFLECT_RANK_PLUS_DVPERSIST = (rank((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))) + rank(ts_corr(dollar_volume, delay(dollar_volume, 1), 120)))  -> redundant (residual IC [0.0022, 0.0043, -0.0028] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0201, -0.0197, -0.0178]; long bp [3.58, 5.41, 3.72]; turnover 0.028
  [N290] STANDING_WEEKLY_PERSIST120 = ts_corr(rank(returns), delay(rank(returns), 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0059, 0.0046, -0.0076]

== Your task (round 30) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N193: Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves while others react to their own news; stocks whose v | factors: ['ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120)', 'ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120)', '(ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120) - ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120))']
   - 1 x mutate N145: Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration between consecutive qua | factors: ['(ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))', 'ts_slope(ts_mean(rank(returns), 10), 120)', '((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) / (ts_std(rank(returns), 120) + 0.01))']
   - 1 x crossover N62 x N193: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves wh]
   - 1 x crossover N145 x N5: [Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (rela] x [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p]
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
