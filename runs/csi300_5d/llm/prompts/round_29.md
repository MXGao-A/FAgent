You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 300, rebalance every 5 days, replacing up to 10 names,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
- Target: return from the OPEN of day t+1 to the close of day t+5 (5 trading days held), from factors known at the close of day t.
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

== Library: 45 factors in 32 families (family size, representative, stats) ==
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
  [1] VOL_ABSMKT_CORR60 = ts_corr(log((volume + 1)), abs(mkt_ret), 60) | Rank IC [0.0355, 0.0068, 0.0271] | long bp [9.76, -11.38, 2.26] | turnover 0.02 | residual IC [0.005, 0.0093, 0.0177]
  [1] QUIET_HIGH52 = (rank((close / ts_max(high, 250))) - rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1)))) | Rank IC [0.0165, 0.0302, 0.0132] | long bp [-0.53, 13.38, 2.65] | turnover 0.016 | residual IC [0.0121, 0.0059, 0.0092]
  [1] FAILED_LIMITUP60 = ts_sum(((((high / delay(close, 1)) - 1) > 0.095) * (1 - limit_up)), 60) | Rank IC [-0.0147, -0.0119, -0.0245] | long bp [nan, nan, nan] | turnover 0.014 | residual IC [-0.0042, -0.0087, -0.0054]
  [1] SPIKE_DAY_RET60 = ts_sum(where((volume > (2 * ts_mean(volume, 120))), (returns - mkt_ret), 0), 60) | Rank IC [-0.0317, -0.037, -0.0212] | long bp [10.73, 0.6, 9.01] | turnover 0.02 | residual IC [-0.0008, -0.0139, -0.0018]
  [1] RANGE_VOLVOL60 = (ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-12)) | Rank IC [-0.0548, -0.0632, -0.0006] | long bp [15.75, 54.34, -4.52] | turnover 0.013 | residual IC [-0.0256, -0.0133, -0.005]
  [1] HIGH52_NO_SPIKE = (rank((close / ts_max(high, 250))) - rank(ts_sum((volume > (2 * ts_mean(volume, 120))), 120))) | Rank IC [0.024, 0.0536, 0.0009] | long bp [9.71, 43.71, -14.39] | turnover 0.008 | residual IC [0.0041, 0.0181, 0.0069]
  [1] STEADY_YEAR_RANK = (rank(ts_rank(close, 250)) - rank(ts_max(returns, 60))) | Rank IC [0.007, 0.0416, 0.0078] | long bp [-13.77, 18.44, 0.0] | turnover 0.023 | residual IC [0.004, 0.0002, 0.0166]
  [1] SEASONAL_REL_RET20 = delay(ts_sum((returns - mkt_ret), 20), 230) | Rank IC [0.0169, 0.0287, 0.0167] | long bp [12.98, 30.46, 17.31] | turnover 0.062 | residual IC [0.0116, 0.0066, 0.0007]
  [1] SEASONAL_UPBREADTH_REL = delay(ts_sum(where((mkt_breadth > 0.6), (returns - mkt_ret), 0), 20), 230) | Rank IC [0.0341, 0.0303, 0.0223] | long bp [25.54, 28.99, 21.18] | turnover 0.044 | residual IC [0.0075, 0.0119, 0.0085]
  [1] CLOSE_VWAP_TREND = (ts_mean(rank(((close - vwap) / vwap)), 20) - ts_mean(rank(((close - vwap) / vwap)), 120)) | Rank IC [-0.0207, -0.0268, -0.0033] | long bp [12.69, 14.58, -2.39] | turnover 0.077 | residual IC [-0.0076, -0.0063, -0.0055]
  [1] QUIET_YEAR_VWAP_RANK = (rank(ts_rank(vwap, 250)) - rank(ts_mean(where((volume > ts_mean(volume, 60)), ((close - vwap) / vwap), 0), 20))) | Rank IC [0.0141, 0.0391, 0.0001] | long bp [9.82, 28.01, -6.27] | turnover 0.054 | residual IC [0.0066, 0.0078, 0.0155]
  [1] VWAP_YEAR_POS_MINUS_PRESSURE = (rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20))) | Rank IC [0.0149, 0.0415, 0.0066] | long bp [5.18, 20.87, -0.83] | turnover 0.05 | residual IC [0.0034, 0.0017, 0.0132]
  [1] IDIO_MOM_CLOSE_DISCIPLINE = (rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60))) | Rank IC [0.0163, 0.057, 0.011] | long bp [-6.27, 17.93, -1.03] | turnover 0.014 | residual IC [0.0032, 0.0151, 0.0045]
  [1] CONTINUOUS_IDIO_MOM = (rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20))) | Rank IC [0.0362, 0.053, 0.0225] | long bp [-0.25, 15.41, -0.79] | turnover 0.009 | residual IC [0.012, 0.0145, 0.0086]
  [1] FROG_PAN120 = (sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5)) | Rank IC [-0.0151, -0.0377, -0.0096] | long bp [-1.21, 13.32, 11.89] | turnover 0.06 | residual IC [-0.0033, -0.0001, -0.0117]
  [1] INDEX_BEAT_FREQ250 = (ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20)) | Rank IC [0.0427, 0.0152, 0.0116] | long bp [11.67, -3.38, 0.62] | turnover 0.062 | residual IC [0.0056, 0.0053, 0.0061]
  [1] DOWN_INDEX_BEAT_FREQ_GAP = (ts_mean(where((index_ret < 0), (returns > index_ret), 0.5), 250) - ts_mean(where((index_ret < 0), (returns > index_ret), 0.5), 20)) | Rank IC [0.0311, 0.0097, 0.0195] | long bp [8.33, -4.25, 1.92] | turnover 0.053 | residual IC [0.0117, 0.0036, 0.008]
  [1] BREAKOUT_FREQ_GAP230 = (ts_mean((close > delay(ts_max(close, 20), 1)), 230) - ts_mean((close > delay(ts_max(close, 20), 1)), 20)) | Rank IC [0.0547, 0.0434, 0.0039] | long bp [21.89, 37.0, -7.19] | turnover 0.019 | residual IC [0.013, 0.0203, 0.0057]
  [1] BEAT_BREAKOUT_FREQ_GAP = (ts_mean(((returns > index_ret) * (close > delay(ts_max(close, 20), 1))), 230) - ts_mean(((returns > index_ret) * (close > delay(ts_max(close, 20), 1))), 20)) | Rank IC [0.0573, 0.0456, 0.0047] | long bp [27.47, 33.49, -2.06] | turnover 0.021 | residual IC [0.0066, 0.0114, 0.0038]
  [1] REL_MONTH_POS_FREQ_GAP = (ts_mean((ts_sum((returns - index_ret), 20) > 0), 230) - ts_mean((ts_sum((returns - index_ret), 20) > 0), 20)) | Rank IC [0.0362, 0.0297, 0.0217] | long bp [5.63, 9.12, 0.02] | turnover 0.006 | residual IC [0.0119, 0.0081, 0.0047]
  [1] INTRADAY_RANK_MEAN250 = ts_mean(rank((log(close) - log(open))), 250) | Rank IC [0.0078, 0.0407, 0.0087] | long bp [11.12, 33.84, -6.08] | turnover 0.008 | residual IC [0.0081, 0.0049, 0.0067]
  [1] REL_CONVEXITY_GAP = (ts_corr((returns - index_ret), abs(index_ret), 250) - ts_corr((returns - index_ret), abs(index_ret), 60)) | Rank IC [0.0057, 0.0128, 0.0401] | long bp [0.86, -2.23, 29.85] | turnover 0.021 | residual IC [0.0133, 0.0011, 0.0122]
  [1] CALM_DAY_FREQ_GAP = (ts_mean(((high / low) < ts_median((high / low), 60)), 190) - ts_mean(((high / low) < ts_median((high / low), 60)), 20)) | Rank IC [-0.0195, -0.0129, -0.0292] | long bp [6.9, -4.45, 8.52] | turnover 0.021 | residual IC [-0.0092, -0.0043, -0.004]
  [1] CLOSE_ABOVE_VWAP_FREQ_GAP = (ts_mean((close > vwap), 250) - ts_mean((close > vwap), 20)) | Rank IC [0.0224, 0.0168, 0.0079] | long bp [8.94, -2.43, 1.47] | turnover 0.059 | residual IC [0.0067, 0.0081, 0.0004]
  [1] BREADTH_EXTREME_CONVEXITY_GAP = (ts_corr((returns - mkt_ret), abs((mkt_breadth - 0.5)), 250) - ts_corr((returns - mkt_ret), abs((mkt_breadth - 0.5)), 60)) | Rank IC [0.0118, 0.0283, 0.0207] | long bp [-0.57, 27.17, 19.29] | turnover 0.022 | residual IC [0.0001, 0.0236, 0.0103]

== Hypothesis tree (most recent 40 nodes) ==
  N241 (explore, parent R, round 25): Calendar anniversary effects beyond relative return: what a stock did in the same calendar window one year ago (trading  | tried 3, accepted 0, best |IC| 0.0124
      notes: Seasonal value surge flips in 2020; seasonal beat frequency and seasonal intraday rank are one-signed but weak (0.012). Only the return-sum seasonal forms carry signal; frequency and value versions do not.
  N242 (explore, parent R, round 25): Money-flow share: the fraction of a stock's traded value that occurs on days it beats the index (value-weighted rather t | tried 3, accepted 0, best |IC| 0.0287
      notes: Value-weighted beat share gap is strong in 2019 (0.039) but redundant vs beat-frequency gaps; up-day value tilt flips in 2021; index-down value share is weak. Money-flow share adds nothing beyond counts; close.
  N243 (explore, parent R, round 25): Timing of yearly extremes: how long ago a stock set its 250-day high, its 250-day low and its peak trading day tells whe | tried 3, accepted 0, best |IC| 0.0208
      notes: Aroon-style and climax-recency timing forms all flip in 2021 (strong 2019-2020). Timing of yearly extremes shares the 2021 break of long-horizon strength; close.
  N244 (explore, parent R, round 25): Reaction to past market moves: stocks whose relative returns respond positively to the market's previous days (catch-up  | tried 3, accepted 0, best |IC| 0.0141
      notes: Post-rally and lagged-index correlation gaps are weak (0.006-0.014), lagged breadth flips. Reaction to past market moves is absent in CSI 300; close.
  N245 (mutate, parent N65, round 25): Instead of how often relative gains are earned, the tails of monthly relative performance over the year: stocks whose wo | tried 3, accepted 0, best |IC| 0.0204
      notes: Best/worst relative month flip; relative-month year position is one-signed raw but short-only in 2021. Tails of monthly relative performance do not give a long-side signal; close.
  N246 (mutate, parent N59, round 25): Instead of the close versus the VWAP, where within the day's range the volume trades: a VWAP habitually in the upper hal | tried 3, accepted 0, best |IC| 0.0040
      notes: All VWAP-in-range location habits flip sign in 2020/2021 and are weak. Where volume trades within the range is noise; close.
  N247 (mutate, parent N29, round 25): Instead of long-horizon price strength, structural stock characteristics: listing age, cross-sectional liquidity standin | tried 3, accepted 0, best |IC| 0.0131
      notes: Listing age and limit-event balance are one-signed but weak (0.007, 0.013); value-rank fade flips in 2020. Structural characteristics are too weak in a large-cap pool.
  N248 (crossover, parent N65, round 25): Continuous index-beating is most durable when the session's volume supports it: beat days on which the VWAP sat in the u | tried 3, accepted 0, best |IC| 0.0231
      notes: VWAP-upper beat gap and beat-day VWAP-open share flip in 2021; beat frequency minus VWAP noise is short-only. Session filters on beat frequency are exhausted.
  N249 (crossover, parent N65, round 25): Long-horizon continuity is most reliable when it is not driven by short bursts and when the stock's relative floor held: | tried 3, accepted 0, best |IC| 0.0265
      notes: Delayed beat frequency minus floor break is strong raw (0.037, 0.067) with good long bp but fully redundant; burst and floor combos are short-only or flip. Continuity combos are saturated.
  N250 (crossover, parent N59, round 25): Breakouts and breakdowns are informative about who trades them: VWAP breakouts supported by session buying above the ope | tried 3, accepted 0, best |IC| 0.0214
      notes: VWAP breakout with open support is redundant vs breakout family; absorbed breakdown is one-signed raw (-0.022 all years) but short-only in 2020; breakout hold share flips. Breakout variants remain saturated.
  N251 (explore, parent R, round 26): Style-rotation exposure: the gap between the equal-weighted pool return and the cap-weighted index return marks small-ve | tried 3, accepted 0, best |IC| 0.0090
      notes: Correlation gaps against the pool-minus-index size spread are weak (0.007-0.012) or flip; the size-rotation state series carries no stock-level signal. Close.
  N252 (explore, parent R, round 26): Breadth-directional exposure: the correlation of a stock's relative return with the level of market breadth (not its ext | tried 3, accepted 0, best |IC| 0.0123
      notes: Breadth level correlation flips and is near zero; range and value versions against breadth extremes flip or are redundant (value version one-signed raw -0.019 to -0.032 but residual flips). Only relative-return convexity to breadth extremes works.
  N253 (explore, parent R, round 26): Overnight return habit: the overnight gap reflects demand from investors who trade on news outside the session; a stock  | tried 3, accepted 0, best |IC| 0.0141
      notes: Gap-up frequency gap is one-signed but weak (0.004, 0.019, 0.019); overnight rank mean flips; overnight convexity is weak. Overnight habit is too weak in CSI 300; close.
  N254 (explore, parent R, round 26): Anniversary effects conditioned on market state: the same calendar window one year ago, measured only on narrow-breadth  | tried 3, accepted 0, best |IC| 0.0070
      notes: Down-breadth seasonal flips; big-move seasonal is strong raw (0.023-0.052) but residual flips in 2019; seasonal rank intensity redundant. Conditioning anniversaries on market state adds nothing over SEASONAL_UPBREADTH_REL.
  N255 (mutate, parent N65, round 26): Instead of how continuously relative gains were earned, how relative returns relate to the stock's own trading activity  | tried 3, accepted 0, best |IC| 0.0123
      notes: Relative return / value correlation gaps flip; active-value frequency gap is one-signed raw (0.023, 0.013, 0.041) but redundant. Return-activity coupling is spanned; close.
  N256 (mutate, parent N59, round 26): Instead of the close versus VWAP, rejected prices at the session extremes: habitual upper shadows mark overhead supply a | tried 3, accepted 0, best |IC| 0.0061
      notes: Upper shadow and shadow balance flip; lower shadow rank gap one-signed (0.02) but redundant and weak long side. Shadow habits are spanned by Alpha158 candle features.
  N257 (mutate, parent N29, round 26): Instead of long-horizon price strength, the shape of the idiosyncratic return distribution: lottery-like positive skewne | tried 3, accepted 0, best |IC| 0.0223
      notes: Relative skew gaps flip; NEG_REL_SKEW250 strong in 2019-20 (0.035) but flips in 2021. Return-distribution shape hits the 2021 break; close.
  N258 (crossover, parent N29, round 26): Long-horizon strength is durable when the stock has spent most of the year above its quarterly trend, measured as a long | tried 3, accepted 0, best |IC| 0.0218
      notes: Above-MA60 and near-quarter-high frequency gaps are one-signed raw (to 0.046) but fully redundant; high52 minus recent trend is short-only. Trend-regime share is spanned by breakout and beat-frequency gaps.
  N259 (crossover, parent N59, round 26): Long-horizon strength measured on the volume-weighted price is most durable when the stock has spent the year above its  | tried 3, accepted 0, best |IC| 0.0143
      notes: VWAP-above-MA60 gap redundant; year VWAP position minus supply weak; year rank plus support flips in 2021. VWAP-based trend share adds nothing.
  N260 (crossover, parent N65, round 26): Continuous index-beating is most informative when it occurs while the stock is in its own uptrend: the year-long share o | tried 3, accepted 0, best |IC| 0.0059
      notes: Uptrend-conditioned beat frequency, quarter relative-position gap and below-trend beat share are all one-signed raw but redundant (residuals negative or flipping). Beat-frequency family is saturated; stop crossing it.
  N261 (explore, parent R, round 27): Price impact / illiquidity regime: stocks whose recent Amihud price impact (absolute return per unit of traded value) ha | tried 3, accepted 0, best |IC| 0.0153
      notes: Amihud impact gaps are one-signed raw only in the gap form (-0.017,-0.006,-0.023) but short-only; the rank trend flips; the down-day impact gap is strong raw (-0.039 to -0.020) but redundant. Price impact is spanned by volume and volatility features; close.
  N262 (explore, parent R, round 27): Trend quality at long horizons: a smooth, linear yearly price path (high R-squared of log price on time) with positive s | tried 3, accepted 0, best |IC| 0.0266
      notes: The signed R-squared gap is one-signed with good long bp (10, 19, 28) but its residual is near zero; the 250-day signed R-squared flips in 2021 and the trend residual is short-only. Trend quality is spanned by momentum and breakout features.
  N263 (explore, parent R, round 27): Downside versus upside co-movement: stocks whose relative return holds up specifically on index down days (low downside  | tried 3, accepted 0, best |IC| 0.0178
      notes: Downside correlation gap is weak (0.012); the down-minus-up beta and down-day depth gap flip. Splitting co-movement into up and down sides does not work; only the convexity forms against abs moves carry signal.
  N264 (explore, parent R, round 27): Gap-fill behaviour: when a stock gaps up at the open but then trades back below the prior close (gap filled), the gap wa | tried 3, accepted 0, best |IC| 0.0097
      notes: Gap-hold frequency is weak; gap-fill share and gap-down reclaim flip in 2021. Gap-fill behaviour adds nothing in CSI 300; close.
  N265 (mutate, parent N65, round 27): Instead of continuity of relative price gains, stability of trading interest: stocks whose traded value is steady day to | tried 3, accepted 0, best |IC| 0.0325
      notes: Value stability gap is weak; the median/mean value ratio is strong in 2019-20 (0.053, 0.054) but flips in 2021; the median value shift flips. Trading-interest stability hits the 2021 break.
  N266 (mutate, parent N59, round 27): Instead of the close versus VWAP within the session, the split of long-horizon returns into overnight and intraday parts | tried 3, accepted 0, best |IC| 0.0061
      notes: Overnight momentum, overnight-minus-intraday and overnight share all flip sign. Splitting long-horizon returns into sessions is unstable; close.
  N267 (mutate, parent N29, round 27): Instead of long-horizon price strength, drawdown recovery dynamics: how far the stock has recovered from its yearly low  | tried 3, accepted 0, best |IC| 0.0180
      notes: Underwater time, recovery speed and drawdown depth ratio all flip (strong 2020, negative 2021). Drawdown recovery shares the long-horizon 2021 break; close.
  N268 (crossover, parent N95, round 27): Breakouts that happen on lopsided-market days are informative: stocks whose new 20-day highs co-occur with breadth extre | tried 3, accepted 0, best |IC| 0.0103
      notes: Up-breadth breakout frequency gap is strong raw (0.041, 0.045, 0.023) but redundant; breadth-extreme breakout correlation flips; down-breadth hold is weak. Breadth-conditioned breakouts are spanned by BREAKOUT_FREQ_GAP230.
  N269 (crossover, parent N29, round 27): Long-horizon strength is most persistent when it is continuous across months: the share of rolling 60-day windows over t | tried 3, accepted 0, best |IC| 0.0220
      notes: Quarter-continuity share of VWAP is strong in 2020 but redundant or flips with the year-position combo; continuity minus jump is one-signed raw but residual flips. Long-horizon continuity is saturated.
  N270 (crossover, parent N59, round 27): Session-earned (VWAP-based) relative gains are most informative on lopsided-breadth days: stocks whose VWAP-to-VWAP rela | tried 3, accepted 0, best |IC| 0.0144
      notes: VWAP-based relative convexity to breadth extremes and abs index move are one-signed but just under the 0.015 bar (0.014, 0.013); the extreme-breadth VWAP relative sum flips residual. The close-based convexity remains the better form.
  N271 (explore, parent R, round 28): Serial dependence of idiosyncratic returns: stocks whose relative returns habitually continue (positive autocorrelation, | tried 3, accepted 0, best |IC| 0.0076
  N272 (explore, parent R, round 28): Precise calendar anniversaries: the index-relative return a stock earned in the trading days that correspond exactly to  | tried 3, accepted 0, best |IC| 0.0135
  N273 (explore, parent R, round 28): Attention allocation under market stress: stocks whose trading surges mainly when the market is moving (passive, macro-d | tried 3, accepted 0, best |IC| 0.0144
  N274 (explore, parent R, round 28): Event follow-through: how a stock behaves on the day after a large idiosyncratic move (continuation versus reversal) is  | tried 3, accepted 0, best |IC| 0.0056
  N275 (mutate, parent N65, round 28): Instead of how continuously relative gains are earned, how extreme a stock's daily cross-sectional position is: stocks t | tried 3, accepted 0, best |IC| 0.0103
  N276 (mutate, parent N59, round 28): Instead of where in the session momentum was earned, on which days it was earned by volume: relative gains on below-medi | tried 3, accepted 0, best |IC| 0.0082
  N277 (mutate, parent N29, round 28): Instead of price position against the 52-week high, position against holders' cost basis: the value-weighted average pur | tried 3, accepted 0, best |IC| 0.0256
  N278 (crossover, parent N65, round 28): Breakouts are most informative when they come against the tape or without attention: 20-day highs set on index down days | tried 3, accepted 0, best |IC| 0.0282
  N279 (crossover, parent N59, round 28): Convexity to lopsided markets has a direction: relative returns that rise on euphoric-breadth days differ from those tha | tried 3, accepted 0, best |IC| 0.0074
  N280 (crossover, parent N95, round 28): Breakouts of the relative-strength line rather than the price, and price breakouts that happen in calm regimes, are long | tried 3, accepted 0, best |IC| 0.0283

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((high - low) + 1e-12)
  ((high - low) / close)
  (2 * ts_mean(volume, 120))
  (abs(returns) / (dollar_volume + 1))
  (close / ts_max(high, 250))
  (close > delay(ts_max(close, 20), 1))
  (log(close) - log(open))
  abs((mkt_breadth - 0.5))
  abs((returns - mkt_ret))
  delay(ts_max(close, 20), 1)
  log((high / low))
  log((volume + 1))
  ts_sum((returns - index_ret), 20)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 840 candidates: unstable 465, redundant 154, weak 114, short_only 45, accepted 25, unoriginal 17, invalid 8, empty 7, too_complex 4, repeat 1 ==

== Previous round (28) ==
  [N271] REL_AUTOCORR_GAP = (ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 250) - ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 60))  -> weak (mean |Rank IC| 0.0076 < 0.015); Rank IC [-0.0019, -0.0144, -0.0066]
  [N271] REL_VARIANCE_RATIO240 = (ts_std(ts_mean((returns - index_ret), 5), 240) / (ts_std((returns - index_ret), 240) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0009, -0.0229, 0.0045]
  [N271] WEEKLY_RANK_PERSISTENCE = ts_corr(rank(pct_change(close, 5)), delay(rank(pct_change(close, 5)), 5), 240)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0097, 0.0125, 0.0032]
  [N272] ANNIV_REL_NEXT10 = delay(ts_mean((returns - index_ret), 10), 238)  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC [0.004, 0.013, 0.0236]
  [N272] ANNIV_REL_NEXT40 = delay(ts_sum((returns - index_ret), 40), 210)  -> redundant (residual IC [0.0065, 0.0092, -0.001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0222, 0.0595, 0.0142]; long bp [11.9, 49.95, 14.5]; turnover 0.03
  [N272] ANNIV_EXT_BREADTH_REL = delay(ts_sum(where((abs((mkt_breadth - 0.5)) > 0.2), (returns - index_ret), 0), 20), 230)  -> redundant (residual IC [0.0019, -0.0012, -0.0026] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0122, 0.0229, 0.0168]; long bp [7.92, 22.05, 15.56]; turnover 0.062
  [N273] VALUE_SURGE_ABSIDX_GAP = (ts_corr((dollar_volume / ts_mean(dollar_volume, 10)), abs(index_ret), 240) - ts_corr((dollar_volume / ts_mean(dollar_volume, 10)), abs(index_ret), 60))  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [-0.0241, -0.0059, -0.0133]
  [N273] QUIET_MKT_VALUE_SHARE_GAP = ((ts_sum(where((abs(index_ret) < 0.005), dollar_volume, 0), 240) / (ts_sum(dollar_volume, 240) + 1)) - (ts_sum(where((abs(index_ret) < 0.005), dollar_volume, 0), 40) / (ts_sum(dollar_volume, 40) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0137, 0.0288, 0.0182]
  [N273] VOL_BREADTH_EXT_CORR_GAP = (ts_corr((volume / ts_mean(volume, 10)), abs((mkt_breadth - 0.5)), 240) - ts_corr((volume / ts_mean(volume, 10)), abs((mkt_breadth - 0.5)), 60))  -> unoriginal (structural similarity 1.00 with VRATIO10)
  [N274] BIG_UP_FOLLOW250 = ts_mean(where((delay((returns - mkt_ret), 1) > 0.03), (returns - mkt_ret), 0), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0058, 0.0111, -0.006]
  [N274] BIG_DOWN_FOLLOW250 = ts_mean(where((delay((returns - mkt_ret), 1) < -0.03), (returns - mkt_ret), 0), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0155, 0.0254, -0.0242]
  [N274] BIG_MOVE_CONTINUATION250 = ts_mean(((sign(delay((returns - mkt_ret), 1)) * (returns - mkt_ret)) * (abs(delay((returns - mkt_ret), 1)) > 0.03)), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0142, -0.0064, 0.0118]
  [N275] RANK_EXTREMITY_GAP = (ts_mean(abs((rank(returns) - 0.5)), 250) - ts_mean(abs((rank(returns) - 0.5)), 20))  -> redundant (residual IC [-0.0099, 0.0033, -0.0063] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0475, -0.0232, -0.0117]; long bp [12.45, 9.16, 4.28]; turnover 0.07
  [N275] NEG_RANK_STD250 = -(ts_std(rank(returns), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.022, -0.0379, 0.0289]
  [N275] VALUE_SURGE_RANK_GAP = (ts_mean(rank((dollar_volume / ts_mean(dollar_volume, 10))), 240) - ts_mean(rank((dollar_volume / ts_mean(dollar_volume, 10))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0369, 0.0109, -0.0213]
  [N276] QUIET_DAY_REL_MOM = delay(ts_sum(where((volume < ts_median(volume, 60)), (returns - mkt_ret), 0), 120), 20)  -> redundant (residual IC [-0.0002, -0.0034, -0.0042] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0226, 0.045, 0.01]; long bp [4.27, 37.36, -7.99]; turnover 0.009
  [N276] QUIET_MINUS_LOUD_MOM = (rank(delay(ts_sum(where((volume < ts_median(volume, 60)), (returns - mkt_ret), 0), 120), 20)) - rank(delay(ts_sum(where((volume >= ts_median(volume, 60)), (returns - mkt_ret), 0), 120), 20)))  -> weak (mean |Rank IC| 0.0082 < 0.015); Rank IC [0.009, 0.0079, 0.0078]
  [N276] QUIET_DAY_IDX_GAP = (ts_mean(where((volume < ts_median(volume, 60)), (returns - index_ret), 0), 190) - ts_mean(where((volume < ts_median(volume, 60)), (returns - index_ret), 0), 20))  -> redundant (residual IC [0.0068, -0.0091, -0.0076] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0262, 0.0271, 0.0122]; long bp [9.66, 28.75, 19.75]; turnover 0.069
  [N277] CGO250 = ((close / (ts_sum((vwap * dollar_volume), 250) / (ts_sum(dollar_volume, 250) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0001, 0.0494, -0.0218]
  [N277] COST_BASIS_SHIFT = log(((ts_sum((vwap * dollar_volume), 60) / (ts_sum(dollar_volume, 60) + 1)) / ((ts_sum((vwap * dollar_volume), 250) / (ts_sum(dollar_volume, 250) + 1)) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0202, 0.0583, -0.0018]
  [N277] CGO_MINUS_HEAT = (rank(((close / (ts_sum((vwap * dollar_volume), 250) / (ts_sum(dollar_volume, 250) + 1))) - 1)) - rank((ts_mean(dollar_volume, 10) / (ts_mean(dollar_volume, 120) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0203, 0.0515, -0.0047]
  [N278] DOWNIDX_BREAKOUT_FREQ_GAP = (ts_mean(((index_ret < 0) * (close >= ts_max(close, 20))), 230) - ts_mean(((index_ret < 0) * (close >= ts_max(close, 20))), 20))  -> redundant (residual IC [-0.0228, -0.0042, 0.0025] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0225, 0.0309, 0.0085]; long bp [-6.97, 33.2, 2.2]; turnover 0.036
  [N278] QUIET_BREAKOUT_FREQ_GAP = (ts_mean(((close >= ts_max(close, 20)) * (volume < ts_mean(volume, 20))), 230) - ts_mean(((close >= ts_max(close, 20)) * (volume < ts_mean(volume, 20))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.018, 0.0324, -0.0037]
  [N278] BREAKOUT_FOLLOW_BEAT_GAP = (ts_mean((delay((close >= ts_max(close, 20)), 1) * (returns > index_ret)), 230) - ts_mean((delay((close >= ts_max(close, 20)), 1) * (returns > index_ret)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0474, 0.0396, -0.0023]
  [N279] UP_EXT_REL_CORR_GAP = (ts_corr((returns - mkt_ret), max((mkt_breadth - 0.5), 0), 250) - ts_corr((returns - mkt_ret), max((mkt_breadth - 0.5), 0), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0044, 0.0111, -0.0059]
  [N279] DOWN_EXT_REL_CORR_GAP = (ts_corr((returns - mkt_ret), min((mkt_breadth - 0.5), 0), 250) - ts_corr((returns - mkt_ret), min((mkt_breadth - 0.5), 0), 60))  -> weak (mean |Rank IC| 0.0074 < 0.015); Rank IC [-0.0016, -0.0103, -0.0104]
  [N279] VWAP_OPEN_BREADTH_EXT_GAP = (ts_corr(((vwap / open) - 1), abs((mkt_breadth - 0.5)), 250) - ts_corr(((vwap / open) - 1), abs((mkt_breadth - 0.5)), 60))  -> redundant (residual IC [-0.0117, -0.0025, -0.0041] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0033, 0.016, 0.0291]; long bp [-10.37, 29.89, 15.12]; turnover 0.021
  [N280] RS_LINE_BREAKOUT_GAP = (ts_mean((ts_mean((returns - index_ret), 40) >= ts_max(ts_mean((returns - index_ret), 40), 20)), 190) - ts_mean((ts_mean((returns - index_ret), 40) >= ts_max(ts_mean((returns - index_ret), 40), 20)), 20))  -> redundant (residual IC [0.003, -0.0052, 0.0013] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0371, 0.0245, 0.0086]; long bp [10.11, 15.9, -3.31]; turnover 0.017
  [N280] CALM_BREAKOUT_FREQ_GAP = (ts_mean(((close >= ts_max(close, 20)) * ((high / low) < ts_median((high / low), 60))), 190) - ts_mean(((close >= ts_max(close, 20)) * ((high / low) < ts_median((high / low), 60))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0248, 0.023, -0.0237]
  [N280] BREAKOUT_SHARE_MINUS_RELVOL = (rank(ts_mean((close >= ts_max(close, 20)), 230)) - rank(ts_std((returns - index_ret), 60)))  -> short_only (top-quintile excess {'y2019': -20.47, 'y2020': 4.12, 'y2021': -8.95} bp/day: no long-side signal); Rank IC [0.0122, 0.0482, 0.0246]; long bp [-20.47, 4.12, -8.95]; turnover 0.004

== Your task (round 29) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N95 x N222: [Instead of how often a stock beats the market day by day, how often it breaks out above it] x [Behaviour on extreme-breadth days: stocks whose relative returns improve when the market i]
   - 1 x crossover N95 x N130: [Instead of how often a stock beats the market day by day, how often it breaks out above it] x [Long-horizon strength is most persistent when it is continuous: the share of the year in w]
   - 1 x crossover N29 x N95: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [Instead of how often a stock beats the market day by day, how often it breaks out above it]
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
