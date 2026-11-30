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
      notes: Relative-return autocorrelation gap is weak (0.008); variance ratio and weekly rank persistence flip. Serial dependence of idiosyncratic returns is absent in CSI 300; close.
  N272 (explore, parent R, round 28): Precise calendar anniversaries: the index-relative return a stock earned in the trading days that correspond exactly to  | tried 3, accepted 0, best |IC| 0.0135
      notes: Exact-anniversary 40-day relative sum is strong raw (0.022, 0.060, 0.014) with good long bp, but its residual flips in 2021 against the SEASONAL family; 10-day form weak, extreme-breadth form redundant. Anniversaries are spanned by SEASONAL_UPBREADTH_REL; close.
  N273 (explore, parent R, round 28): Attention allocation under market stress: stocks whose trading surges mainly when the market is moving (passive, macro-d | tried 3, accepted 0, best |IC| 0.0144
      notes: Value-surge vs abs index gap is one-signed but weak (0.014); quiet-market value share flips in 2019; the breadth version is a structural copy of VRATIO10. Attention under stress adds nothing; close.
  N274 (explore, parent R, round 28): Event follow-through: how a stock behaves on the day after a large idiosyncratic move (continuation versus reversal) is  | tried 3, accepted 0, best |IC| 0.0056
      notes: Next-day follow-through after big relative moves flips sign in every form. Event follow-through is noise at this horizon; close.
  N275 (mutate, parent N65, round 28): Instead of how continuously relative gains are earned, how extreme a stock's daily cross-sectional position is: stocks t | tried 3, accepted 0, best |IC| 0.0103
      notes: Rank extremity gap is strong raw (-0.048, -0.023, -0.012) with positive long bp but its residual flips in 2020; rank std and value-surge rank gap flip in 2021. Extremity is spanned by volatility features.
  N276 (mutate, parent N59, round 28): Instead of where in the session momentum was earned, on which days it was earned by volume: relative gains on below-medi | tried 3, accepted 0, best |IC| 0.0082
      notes: Quiet-day relative momentum is strong raw (0.023, 0.045, 0.010) but fully redundant vs idiosyncratic-momentum factors; quiet-minus-loud is weak; quiet-day index gap residual flips. Close.
  N277 (mutate, parent N29, round 28): Instead of price position against the 52-week high, position against holders' cost basis: the value-weighted average pur | tried 3, accepted 0, best |IC| 0.0256
      notes: Capital-gains overhang, cost-basis shift and CGO minus heat are strong in 2020 (0.05-0.06) but flip in 2021. Cost-basis position shares the 2021 break of long-horizon strength; close.
  N278 (crossover, parent N65, round 28): Breakouts are most informative when they come against the tape or without attention: 20-day highs set on index down days | tried 3, accepted 0, best |IC| 0.0282
      notes: Down-index breakout gap is redundant (residual flips); quiet breakouts and breakout follow-through are strong 2019-20 but flip in 2021. Conditioning breakouts on tape or attention does not help.
  N279 (crossover, parent N59, round 28): Convexity to lopsided markets has a direction: relative returns that rise on euphoric-breadth days differ from those tha | tried 3, accepted 0, best |IC| 0.0074
      notes: Directional (up-only or down-only) breadth convexity flips or is weak; the VWAP-open breadth version is one-signed raw but redundant. Only the absolute-extreme convexity form works; close.
  N280 (crossover, parent N95, round 28): Breakouts of the relative-strength line rather than the price, and price breakouts that happen in calm regimes, are long | tried 3, accepted 0, best |IC| 0.0283
      notes: Relative-strength-line breakout gap is one-signed raw (0.037, 0.025, 0.009) but redundant; calm breakouts flip in 2021; breakout share minus relative vol is short-only. Breakout variants remain saturated.
  N281 (explore, parent R, round 29): Close location within the daily range as a long-horizon habit: stocks that habitually close in the upper half of their r | tried 3, accepted 0, best |IC| 0.0212
  N282 (explore, parent R, round 29): Bar-structure trend quality: the frequency of higher lows (and higher highs with higher lows) over a year marks an order | tried 3, accepted 0, best |IC| 0.0166
  N283 (explore, parent R, round 29): Market co-movement level and change: stocks decoupling from the index (falling correlation, low beta) carry stock-specif | tried 3, accepted 0, best |IC| 0.0173
  N284 (explore, parent R, round 29): Crash-tail behaviour: how often and how deep a stock dips intraday (low versus prior close or open) over a year measures | tried 3, accepted 0, best |IC| 0.0106
  N285 (mutate, parent N65, round 29): Instead of how continuously relative gains are earned, the asymmetry of intraday excursions from the open: stocks whose  | tried 3, accepted 0, best |IC| 0.0166
  N286 (mutate, parent N59, round 29): Instead of where in the session momentum was earned, whether it was earned on news days: relative gains on large-overnig | tried 3, accepted 0, best |IC| 0.0076
  N287 (mutate, parent N29, round 29): Instead of long-horizon price strength, long-horizon growth of trading interest: stocks whose traded value is trending u | tried 3, accepted 0, best |IC| 0.0038
  N288 (crossover, parent N95, round 29): Breakouts that occur on extreme market days or with big index moves are flow-driven and fade, while breakouts on ordinar | tried 3, accepted 0, best |IC| 0.0151
  N289 (crossover, parent N95, round 29): Continuous long-horizon strength is visible as the absence of breakdowns as well as the presence of breakouts: stocks th | tried 3, accepted 0, best |IC| 0.0048
  N290 (crossover, parent N29, round 29): Breakouts are most durable when they happen near the stock's half-year high, and long-run breakout habits are most relia | tried 3, accepted 0, best |IC| 0.0300

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((close / open) - 1)
  ((high - low) + 1e-12)
  ((open / delay(close, 1)) - 1)
  (2 * ts_mean(volume, 120))
  (abs(returns) / (dollar_volume + 1))
  (close / ts_max(high, 250))
  (close >= ts_max(close, 20))
  (log(close) - log(open))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))
  ts_sum((returns - index_ret), 20)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 870 candidates: unstable 478, redundant 160, weak 120, short_only 47, accepted 25, unoriginal 17, invalid 8, empty 7, too_complex 6, repeat 2 ==

== Previous round (29) ==
  [N281] UPPER_CLOSE_FREQ_GAP = (ts_mean(((2 * close) > (high + low)), 250) - ts_mean(((2 * close) > (high + low)), 20))  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [0.0252, 0.0063, 0.0029]
  [N281] CLOSE_LOC_RANK_GAP = (ts_mean(rank(((close - low) / ((high - low) + (0.001 * close)))), 250) - ts_mean(rank(((close - low) / ((high - low) + (0.001 * close)))), 20))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [0.0176, 0.0082, 0.0098]
  [N281] CLOSE_LOC_MEAN250 = ts_mean(((close - low) / ((high - low) + (0.001 * close))), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0144, 0.0576, -0.0085]
  [N282] HIGHER_LOW_FREQ_GAP = (ts_mean((low > delay(low, 1)), 250) - ts_mean((low > delay(low, 1)), 20))  -> short_only (top-quintile excess {'y2019': -3.03, 'y2020': -0.95, 'y2021': 3.22} bp/day: no long-side signal); Rank IC [0.0241, 0.0095, 0.0161]; long bp [-3.03, -0.95, 3.22]; turnover 0.054
  [N282] UPTREND_BAR_FREQ_GAP = (ts_mean(((high > delay(high, 1)) * (low > delay(low, 1))), 250) - ts_mean(((high > delay(high, 1)) * (low > delay(low, 1))), 20))  -> repeat (already tested in an earlier round); Rank IC [0.0178, 0.0062, 0.0252]; long bp [-2.92, 3.38, 9.84]; turnover 0.05
  [N282] LOW_HIGH_PERSIST_ASYM = (ts_mean((low > delay(low, 1)), 120) - ts_mean((high > delay(high, 1)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0042, 0.0029, -0.0045]
  [N283] INDEX_CORR_GAP = (ts_corr(returns, index_ret, 60) - ts_corr(returns, index_ret, 250))  -> weak (mean |Rank IC| 0.0121 < 0.015); Rank IC [0.0123, 0.013, 0.0111]
  [N283] NEG_BETA250 = -((ts_cov(returns, index_ret, 250) / ((ts_std(index_ret, 250) * ts_std(index_ret, 250)) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0444, -0.0209, 0.0135]
  [N283] NEG_MKT_CORR250 = -(ts_corr(returns, mkt_ret, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0094, 0.0147, -0.0162]
  [N284] CRASH_DAY_FREQ_GAP = (ts_mean(((low / delay(close, 1)) < 0.95), 250) - ts_mean(((low / delay(close, 1)) < 0.95), 20))  -> weak (mean |Rank IC| 0.0106 < 0.015); Rank IC [0.0197, 0.004, 0.0082]
  [N284] REL_TAIL_ASYM250 = (ts_quantile((returns - index_ret), 250, 0.95) + ts_quantile((returns - index_ret), 250, 0.05))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.004, 0.0226, -0.0244]
  [N284] WORST_INTRADAY_DIP250 = ts_quantile(((low / open) - 1), 250, 0.05)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.013, -0.0255, 0.0216]
  [N285] EXCURSION_ASYM_GAP = (ts_mean(((high / open) - (open / low)), 250) - ts_mean(((high / open) - (open / low)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0403, 0.0098, -0.0002]
  [N285] OPEN_AT_LOW_FREQ_GAP = (ts_mean(((open / low) < 1.002), 250) - ts_mean(((open / low) < 1.002), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.008, -0.0077, -0.0028]
  [N285] HIGH_EXCURSION_RANK_BAL = (ts_mean(rank((high / open)), 250) - ts_mean(rank((open / low)), 250))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [0.012, 0.0183, 0.0139]
  [N286] GAP_DAY_REL_MOM = delay(ts_sum(where((abs(((open / delay(close, 1)) - 1)) > 0.02), (returns - mkt_ret), 0), 120), 20)  -> too_complex (size 19 / depth 9)
  [N286] NOGAP_DAY_REL_MOM = delay(ts_sum(where((abs(((open / delay(close, 1)) - 1)) < 0.005), (returns - mkt_ret), 0), 120), 20)  -> too_complex (size 19 / depth 9)
  [N286] GAP_DAY_INTRADAY_FOLLOW = ts_mean(where((abs(((open / delay(close, 1)) - 1)) > 0.02), (sign(((open / delay(close, 1)) - 1)) * ((close / open) - 1)), 0), 250)  -> weak (mean |Rank IC| 0.0076 < 0.015); Rank IC [0.0033, 0.0052, 0.0144]
  [N287] VALUE_TREND230 = (ts_slope(ts_mean(dollar_volume, 20), 230) / (ts_mean(dollar_volume, 230) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0122, 0.0221, -0.0047]
  [N287] VALUE_RANK_SLOPE250 = ts_slope(rank(dollar_volume), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0086, 0.022, -0.002]
  [N287] VALUE_RANK_GAP60 = (ts_mean(rank(dollar_volume), 60) - ts_mean(rank(dollar_volume), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0067, 0.0109, -0.0155]
  [N288] BIGIDX_BREAKOUT_CORR_GAP = (ts_corr((close >= ts_max(close, 20)), abs(index_ret), 230) - ts_corr((close >= ts_max(close, 20)), abs(index_ret), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0207, -0.0025, 0.0054]
  [N288] EXT_BREADTH_BREAKOUT_GAP = (ts_mean(((close >= ts_max(close, 20)) * ((mkt_breadth > 0.7) + (mkt_breadth < 0.3))), 230) - ts_mean(((close >= ts_max(close, 20)) * ((mkt_breadth > 0.7) + (mkt_breadth < 0.3))), 20))  -> redundant (residual IC [-0.0103, -0.0043, 0.01] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0385, 0.043, 0.0216]; long bp [10.74, 41.71, 8.88]; turnover 0.037
  [N288] SQ_BREADTH_BREAKOUT_GAP = (ts_mean(where((((mkt_breadth - 0.5) * (mkt_breadth - 0.5)) > 0.04), (close >= ts_max(close, 20)), 0), 230) - ts_mean(where((((mkt_breadth - 0.5) * (mkt_breadth - 0.5)) < 0.01), (close >= ts_max(close, 20)), 0), 230))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0016, 0.0283, 0.0186]
  [N289] NEW_LOW_FREQ_GAP = (ts_mean((low <= ts_min(low, 20)), 230) - ts_mean((low <= ts_min(low, 20)), 20))  -> redundant (residual IC [0.0002, 0.0029, -0.0174] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0313, -0.0034, -0.0309]; long bp [15.08, -18.14, 13.56]; turnover 0.022
  [N289] BREAK_BALANCE_GAP = (ts_mean(((close >= ts_max(close, 20)) - (close <= ts_min(close, 20))), 230) - ts_mean(((close >= ts_max(close, 20)) - (close <= ts_min(close, 20))), 20))  -> redundant (residual IC [0.0025, -0.007, 0.0042] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0515, 0.0228, 0.016]; long bp [11.75, 2.62, -4.55]; turnover 0.013
  [N289] HIGH60_FREQ_GAP = (ts_mean((high >= ts_max(high, 60)), 190) - ts_mean((high >= ts_max(high, 60)), 40))  -> redundant (residual IC [-0.0065, 0.0137, 0.0015] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0178, 0.0293, 0.0421]; long bp [10.99, 41.05, 31.19]; turnover 0.008
  [N290] NEAR_HIGH_BREAKOUT_GAP = (ts_mean(((close >= ts_max(close, 20)) * (close > (0.9 * ts_max(close, 120)))), 120) - ts_mean(((close >= ts_max(close, 20)) * (close > (0.9 * ts_max(close, 120)))), 20))  -> redundant (residual IC [-0.0096, -0.006, -0.0052] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0282, 0.0329, 0.0124]; long bp [-3.51, 28.38, 1.54]; turnover 0.018
  [N290] BREAKOUT_SHARE_MINUS_JUMP = (rank(ts_mean((close >= ts_max(close, 20)), 230)) - rank(ts_max((returns - index_ret), 60)))  -> short_only (top-quintile excess {'y2019': -16.87, 'y2020': 15.4, 'y2021': -11.6} bp/day: no long-side signal); Rank IC [0.0206, 0.0506, 0.0187]; long bp [-16.87, 15.4, -11.6]; turnover 0.011
  [N290] REL_MOM_PLUS_BREAKOUT_GAP = (rank(delay(ts_sum((returns - index_ret), 120), 20)) - rank(ts_mean((close >= ts_max(close, 20)), 20)))  -> redundant (residual IC [0.0084, -0.0031, -0.0044] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0429, 0.0467, 0.0068]; long bp [12.55, 35.13, -9.95]; turnover 0.025

== Your task (round 30) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N65 x N59: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Intermediate idiosyncratic momentum persists when it was earned during the session's volum]
   - 1 x crossover N29 x N222: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [Behaviour on extreme-breadth days: stocks whose relative returns improve when the market i]
   - 1 x crossover N65 x N130: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Long-horizon strength is most persistent when it is continuous: the share of the year in w]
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
