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
  N231 (explore, parent R, round 24): Bar-to-bar trend structure: stocks that habitually print higher highs and higher lows over the year but have done so les | tried 3, accepted 0, best |IC| 0.0130
      notes: HHHL frequency gap keeps one raw sign (0.018, 0.006, 0.025) but its residual flips in 2019; LLLH and inside-day gaps flip. Bar-to-bar trend structure is spanned by breakout and beat-frequency gaps; close.
  N232 (explore, parent R, round 24): Closing-strength habit: stocks that habitually close in the top of their daily range over the year (late-session buying  | tried 3, accepted 0, best |IC| 0.0182
      notes: Strong-close and weak-close frequency gaps are one-signed but weak (0.007, 0.011); the close-location balance flips in 2021. Closing-strength habit is too weak; close.
  N233 (explore, parent R, round 24): Exposure to the market's volatility and trend regimes: stocks whose relative returns improve when market volatility is h | tried 3, accepted 0, best |IC| 0.0130
      notes: Correlation gaps of relative returns against market volatility, index trend and of range against abs index move all flip. Only the abs-move and abs-breadth state series work; other market regimes do not.
  N234 (explore, parent R, round 24): Where convexity is earned: the overnight and intraday parts of a stock's return can separately co-move with the size of  | tried 3, accepted 0, best |IC| 0.0055
      notes: Intraday convexity gap is one-signed raw (strong only in 2021) but redundant vs REL_CONVEXITY_GAP; overnight version weak, VWAP-pressure version flips. Splitting convexity by session adds nothing.
  N235 (mutate, parent N65, round 24): Instead of how continuously relative gains are earned, jump risk: the frequency of large idiosyncratic jumps up and cras | tried 3, accepted 0, best |IC| 0.0146
      notes: Relative-jump frequency gap is strong raw (0.035, 0.019, 0.020) with positive long bp but residual flips; crash frequency and jump asymmetry flip. Jump counts are spanned by beat-frequency gaps.
  N236 (mutate, parent N59, round 24): Instead of where in the session momentum is earned via VWAP, the opening print: days that open at the low (buyers from t | tried 3, accepted 0, best |IC| 0.0216
      notes: Open-at-low, open-at-high and their balance all flip sign (balance breaks in 2021). Opening-print control is unstable; close.
  N237 (mutate, parent N29, round 24): Instead of long-horizon price strength, synchronicity in direction: stocks that move in the same direction as the pool l | tried 3, accepted 0, best |IC| 0.0102
      notes: Pool synchronicity gap is one-signed raw (-0.023, -0.010, -0.027) but residual flips in 2020; co-direction and up-day follow gaps flip. Synchronicity is spanned; close.
  N238 (crossover, parent N65, round 24): Continuous strength measured cross-sectionally: the share of the year a stock spends among the day's top-quintile perfor | tried 3, accepted 0, best |IC| 0.0241
      notes: Top-quintile frequency forms returned empty (cross-sectional rank inside a boolean inside ts_mean is not computed); winner-loser balance flips in 2021. Avoid rank() inside comparisons within time-series operators.
  N239 (crossover, parent N59, round 24): Breakout acceptance in the session: quarterly breakouts above the prior 60-day high that close above VWAP (accepted by s | tried 3, accepted 0, best |IC| 0.0045
      notes: Accepted-breakout frequency gap is strong raw (0.037, 0.047) but redundant; acceptance and rejection shares flip. Breakout acceptance is spanned by the breakout family.
  N240 (crossover, parent N59, round 24): Long-horizon strength is durable when the session supports it: a high yearly VWAP position combined with a stable habit  | tried 3, accepted 0, best |IC| 0.0238
      notes: Year-high plus down-day VWAP support and year rank minus down-day pressure flip in 2021; VWAP momentum minus close marking is short-only in 2019. Long-horizon strength combos keep hitting the 2021 break.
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
  N262 (explore, parent R, round 27): Trend quality at long horizons: a smooth, linear yearly price path (high R-squared of log price on time) with positive s | tried 3, accepted 0, best |IC| 0.0266
  N263 (explore, parent R, round 27): Downside versus upside co-movement: stocks whose relative return holds up specifically on index down days (low downside  | tried 3, accepted 0, best |IC| 0.0178
  N264 (explore, parent R, round 27): Gap-fill behaviour: when a stock gaps up at the open but then trades back below the prior close (gap filled), the gap wa | tried 3, accepted 0, best |IC| 0.0097
  N265 (mutate, parent N65, round 27): Instead of continuity of relative price gains, stability of trading interest: stocks whose traded value is steady day to | tried 3, accepted 0, best |IC| 0.0325
  N266 (mutate, parent N59, round 27): Instead of the close versus VWAP within the session, the split of long-horizon returns into overnight and intraday parts | tried 3, accepted 0, best |IC| 0.0061
  N267 (mutate, parent N29, round 27): Instead of long-horizon price strength, drawdown recovery dynamics: how far the stock has recovered from its yearly low  | tried 3, accepted 0, best |IC| 0.0180
  N268 (crossover, parent N95, round 27): Breakouts that happen on lopsided-market days are informative: stocks whose new 20-day highs co-occur with breadth extre | tried 3, accepted 0, best |IC| 0.0103
  N269 (crossover, parent N29, round 27): Long-horizon strength is most persistent when it is continuous across months: the share of rolling 60-day windows over t | tried 3, accepted 0, best |IC| 0.0220
  N270 (crossover, parent N59, round 27): Session-earned (VWAP-based) relative gains are most informative on lopsided-breadth days: stocks whose VWAP-to-VWAP rela | tried 3, accepted 0, best |IC| 0.0144

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((high - low) + 1e-12)
  ((high - low) / close)
  (2 * ts_mean(volume, 120))
  (abs(returns) / (dollar_volume + 1))
  (close / ts_max(high, 250))
  (close > delay(ts_max(close, 20), 1))
  (log(close) - log(open))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  delay(ts_max(close, 20), 1)
  log((high / low))
  log((volume + 1))
  ts_sum((returns - index_ret), 20)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 810 candidates: unstable 450, redundant 146, weak 109, short_only 44, accepted 25, unoriginal 16, invalid 8, empty 7, too_complex 4, repeat 1 ==

== Previous round (27) ==
  [N261] AMIHUD_GAP_20_240 = log(((ts_mean((abs(returns) / (dollar_volume + 1)), 240) + 1e-15) / (ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-15)))  -> short_only (top-quintile excess {'y2019': -3.53, 'y2020': -11.21, 'y2021': 11.07} bp/day: no long-side signal); Rank IC [-0.0167, -0.0061, -0.0231]; long bp [-3.53, -11.21, 11.07]; turnover 0.013
  [N261] AMIHUD_RANK_TREND = (ts_mean(rank((abs(returns) / (dollar_volume + 1))), 240) - ts_mean(rank((abs(returns) / (dollar_volume + 1))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0109, 0.0096, -0.0198]
  [N261] DOWN_DAY_IMPACT_GAP = ((ts_mean(where((returns < 0), (abs(returns) / (dollar_volume + 1)), 0), 240) - ts_mean(where((returns < 0), (abs(returns) / (dollar_volume + 1)), 0), 20)) / (ts_mean((abs(returns) / (dollar_volume + 1)), 240) + 1e-15))  -> redundant (residual IC [-0.0083, 0.0034, -0.0026] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0386, -0.0216, -0.0199]; long bp [7.97, -1.32, 9.84]; turnover 0.029
  [N262] SIGNED_RSQ250 = (sign(ts_slope(log(close), 250)) * ts_rsquare(log(close), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.022, 0.0625, -0.0046]
  [N262] SIGNED_RSQ_GAP = ((sign(ts_slope(log(vwap), 250)) * ts_rsquare(log(vwap), 250)) - (sign(ts_slope(log(vwap), 60)) * ts_rsquare(log(vwap), 60)))  -> redundant (residual IC [-0.0011, 0.0057, -0.0036] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0268, 0.0302, 0.0423]; long bp [10.04, 18.62, 27.54]; turnover 0.002
  [N262] TREND_RESID_POS = ((ts_resi(log(close), 250) / (ts_std(log(close), 250) + 1e-12)) * -1)  -> short_only (top-quintile excess {'y2019': 6.03, 'y2020': -17.39, 'y2021': 10.93} bp/day: no long-side signal); Rank IC [0.0231, 0.0058, 0.0255]; long bp [6.03, -17.39, 10.93]; turnover 0.022
  [N263] DOWNSIDE_REL_CORR_GAP = (ts_corr((returns - index_ret), min(index_ret, 0), 250) - ts_corr((returns - index_ret), min(index_ret, 0), 60))  -> weak (mean |Rank IC| 0.0121 < 0.015); Rank IC [-0.007, -0.014, -0.0152]
  [N263] DOWN_MINUS_UP_BETA250 = (rank((ts_cov(returns, max(index_ret, 0), 250) / (ts_std(max(index_ret, 0), 250) + 1e-12))) - rank((ts_cov(returns, min(index_ret, 0), 250) / (ts_std(min(index_ret, 0), 250) + 1e-12))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0272, -0.0193, 0.0167]
  [N263] DOWNDAY_REL_DEPTH_GAP = (ts_mean(where((index_ret < -0.01), (returns - index_ret), 0), 250) - ts_mean(where((index_ret < -0.01), (returns - index_ret), 0), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0031, 0.0172, 0.0393]
  [N264] GAP_HOLD_FREQ_GAP = (ts_mean(((open > delay(close, 1)) * (low > delay(close, 1))), 250) - ts_mean(((open > delay(close, 1)) * (low > delay(close, 1))), 20))  -> weak (mean |Rank IC| 0.0096 < 0.015); Rank IC [0.0076, 0.0004, 0.0209]
  [N264] GAP_FILL_SHARE250 = -((ts_sum(((open > delay(close, 1)) * (low < delay(close, 1))), 250) / (ts_sum((open > delay(close, 1)), 250) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0225, 0.0116, -0.005]
  [N264] GAPDOWN_RECLAIM_FREQ_GAP = (ts_mean(((open < delay(close, 1)) * (close > delay(close, 1))), 250) - ts_mean(((open < delay(close, 1)) * (close > delay(close, 1))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0168, 0.0075, -0.018]
  [N265] VALUE_STABILITY_GAP = (ts_std(log((dollar_volume + 1)), 60) - ts_std(log((dollar_volume + 1)), 250))  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [-0.0007, -0.0033, -0.0176]
  [N265] VALUE_MEDIAN_RATIO250 = (ts_median(dollar_volume, 250) / (ts_mean(dollar_volume, 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0529, 0.0542, -0.0097]
  [N265] VALUE_MED_SHIFT = log(((ts_median(dollar_volume, 20) + 1) / (ts_median(dollar_volume, 250) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0217, 0.0118, -0.0236]
  [N266] OVERNIGHT_MOM120 = delay(ts_sum((log(open) - log(delay(close, 1))), 120), 5)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0117, 0.0189, -0.0124]
  [N266] OVERNIGHT_MINUS_INTRADAY120 = (rank(ts_sum((log(open) - log(delay(close, 1))), 120)) - rank(ts_sum(log((close / open)), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0202, -0.0146, -0.0046]
  [N266] OVERNIGHT_SHARE_POS = (ts_mean(((log(open) - log(delay(close, 1))) > 0), 250) - ts_mean((log((close / open)) > 0), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.013, -0.0094, -0.0041]
  [N267] UNDERWATER_TIME_GAP = (ts_mean((close < (0.85 * ts_max(close, 60))), 190) - ts_mean((close < (0.85 * ts_max(close, 60))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0037, 0.0027, -0.053]
  [N267] LOW_RECOVERY_SPEED = (((close / ts_min(low, 250)) - 1) / (ts_argmin(low, 250) + 5))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0018, 0.0486, -0.0263]
  [N267] DRAWDOWN_DEPTH_RATIO = log(((ts_max(close, 250) / ts_min(close, 250)) / ((ts_max(close, 60) / ts_min(close, 60)) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0112, 0.0421, -0.0166]
  [N268] BREAKOUT_BREADTH_EXT_CORR_GAP = (ts_corr((close >= ts_max(close, 20)), abs((mkt_breadth - 0.5)), 230) - ts_corr((close >= ts_max(close, 20)), abs((mkt_breadth - 0.5)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0059, -0.0039, 0.0065]
  [N268] UPBREADTH_BREAKOUT_FREQ_GAP = (ts_mean(((mkt_breadth > 0.7) * (close >= ts_max(close, 20))), 230) - ts_mean(((mkt_breadth > 0.7) * (close >= ts_max(close, 20))), 20))  -> redundant (residual IC [0.0007, -0.0, 0.0084] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0412, 0.0453, 0.0227]; long bp [15.92, 46.75, 7.09]; turnover 0.038
  [N268] DOWNBREADTH_HOLD_FREQ_GAP = (ts_mean(((mkt_breadth < 0.3) * (low > ts_min(low, 20))), 230) - ts_mean(((mkt_breadth < 0.3) * (low > ts_min(low, 20))), 20))  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC [0.0204, 0.0029, 0.0075]
  [N269] VWAP_QTR_UP_FREQ = ts_mean((vwap > delay(vwap, 60)), 190)  -> redundant (residual IC [-0.0077, -0.0005, -0.0024] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0185, 0.0605, 0.0015]; long bp [-1.67, 49.59, -9.03]; turnover 0.0
  [N269] YEAR_POS_PLUS_QTR_CONT = (rank((vwap / ts_max(vwap, 250))) + rank(ts_mean((vwap > delay(vwap, 60)), 190)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0142, 0.0585, -0.0068]
  [N269] QTR_CONT_MINUS_JUMP = (rank(ts_mean((vwap > delay(vwap, 60)), 190)) - rank(ts_max(abs(returns), 120)))  -> redundant (residual IC [-0.0079, -0.0022, 0.0041] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0177, 0.0495, 0.0221]; long bp [-13.31, 22.44, 2.63]; turnover 0.004
  [N270] VWAP_REL_BREADTH_EXT_GAP = (ts_corr((((vwap / delay(vwap, 1)) - 1) - mkt_ret), abs((mkt_breadth - 0.5)), 250) - ts_corr((((vwap / delay(vwap, 1)) - 1) - mkt_ret), abs((mkt_breadth - 0.5)), 60))  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [0.0066, 0.0164, 0.0203]
  [N270] VWAP_INDEX_CONVEXITY_GAP = (ts_corr((((vwap / delay(vwap, 1)) - 1) - index_ret), abs(index_ret), 250) - ts_corr((((vwap / delay(vwap, 1)) - 1) - index_ret), abs(index_ret), 60))  -> weak (mean |Rank IC| 0.0131 < 0.015); Rank IC [0.0004, 0.0097, 0.0292]
  [N270] EXT_BREADTH_VWAP_REL_SUM = delay(ts_sum(where((abs((mkt_breadth - 0.5)) > 0.25), (((vwap / delay(vwap, 1)) - 1) - mkt_ret), 0), 120), 20)  -> redundant (residual IC [0.0125, -0.0067, -0.0013] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0148, 0.0265, 0.0062]; long bp [17.98, 35.56, -7.4]; turnover 0.012

== Your task (round 28) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N65 x N95: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Instead of how often a stock beats the market day by day, how often it breaks out above it]
   - 1 x crossover N59 x N222: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Behaviour on extreme-breadth days: stocks whose relative returns improve when the market i]
   - 1 x crossover N95 x N130: [Instead of how often a stock beats the market day by day, how often it breaks out above it] x [Long-horizon strength is most persistent when it is continuous: the share of the year in w]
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
