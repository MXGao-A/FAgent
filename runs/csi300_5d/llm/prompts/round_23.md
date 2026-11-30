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

== Library: 44 factors in 31 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N181 (explore, parent R, round 19): Persistent intraday closing location: stocks that habitually close near the top of their daily range, measured as a cros | tried 3, accepted 0, best |IC| 0.0186
      notes: Closing-location rank mean is strong in 2020 (0.051) but flips in 2021; the 230/20 gap keeps one sign but is weak (0.012); upper-shadow rank is weak. Closing location adds nothing stable beyond intraday rank; close the branch.
  N182 (explore, parent R, round 19): Lottery preference: investors overpay for stocks with positively skewed, jackpot-like market-relative return distributio | tried 3, accepted 0, best |IC| 0.0192
      notes: Relative skew, semivol ratio and jackpot score all flip in 2021 after positive 2019-2020. Lottery preference is a regime effect in CSI 300; close the branch.
  N183 (explore, parent R, round 19): Price-limit and suspension events reflect constrained trading: stocks that often hit limit-down or are suspended carry g | tried 3, accepted 0, best |IC| 0.0096
      notes: Limit-down frequency is near zero (0.004), suspension frequency and limit-up cooling flip. Constrained-trading events are too rare in CSI 300; close the branch.
  N184 (explore, parent R, round 19): Attention share in the pool: the stability and trend of a stock's cross-sectional rank of traded value reveal shifts in  | tried 3, accepted 0, best |IC| 0.0184
      notes: Traded-value rank shift and stability flip; value-rank/return correlation keeps one sign but is short-only (2020 -17 bp). Attention share is a size/regime proxy; close the branch.
  N185 (mutate, parent N65, round 19): Instead of how often relative gains were earned, how persistent a stock's cross-sectional standing is: stocks whose week | tried 3, accepted 0, best |IC| 0.0241
      notes: Weekly rank persistence is weak and flips; extreme-day balance and daily rank std are strong in 2019-2020 (0.04-0.06) but flip in 2021. Cross-sectional standing persistence shares the 2021 momentum break.
  N186 (mutate, parent N59, round 19): Instead of the close versus VWAP, where the volume-weighted price sits within the day's range and whether relative gains | tried 3, accepted 0, best |IC| 0.0114
      notes: VWAP range position rank flips (strong only 2020); volume-weighted relative return keeps one sign raw (-0.03 to -0.04) but is redundant and its long bp flips. VWAP placement is spanned; close the branch.
  N187 (mutate, parent N29, round 19): Instead of long-horizon price strength, the annual calendar of attention: stocks whose traded value and range were eleva | tried 3, accepted 0, best |IC| 0.0091
      notes: Seasonal value surge and seasonal abs relative move flip; seasonal range surge is weak (0.009). Seasonality of attention and range carries no premium; only seasonal relative returns work.
  N188 (crossover, parent N65, round 19): Continuous relative gains combined with breakout habits at a short scale and on support: stocks that frequently rank nea | tried 3, accepted 0, best |IC| 0.0282
      notes: Top-position frequency gap was empty (threshold on rank too sparse); weekly floor rise and beat-with-floor-rise frequencies are strong 2019-2020 but flip in 2021. Short-scale support continuity shares the 2021 break.
  N189 (crossover, parent N59, round 19): Momentum earned during the session is most persistent when it is continuous at the monthly scale: a high share of months | tried 3, accepted 0, best |IC| 0.0000
      notes: Two forms were empty (nested monthly rank mean thresholded at 0.5 gives degenerate values) and the third exceeded depth. Monthly continuity of intraday ranks is not expressible usefully; close the branch.
  N190 (crossover, parent N59, round 19): Session-earned strength is most persistent when it is earned on quiet days without volume shocks: intraday gains on belo | tried 3, accepted 0, best |IC| 0.0084
      notes: Quiet-day intraday rank and quiet-minus-loud flip in 2021; intraday rank minus volume surge is strong raw (0.03, 0.06) but residual flips in 2021. Volume filters do not stabilise the intraday rank signal.
  N191 (explore, parent R, round 20): Accumulation versus distribution: institutional buying shows up as index-beating days on rising volume and selling as in | tried 3, accepted 0, best |IC| 0.0254
      notes: Accumulation-distribution forms are short-only (net60 long bp -5, -18, +14; sign gap keeps one sign 0.037, 0.028, 0.012 but long bp <= 0.7); down-value share flips. Volume-direction tagging of beat days adds no long-side edge; close the branch.
  N192 (explore, parent R, round 20): The timing of yearly extremes, not their level, carries information: a recent 52-week high that came after the yearly lo | tried 3, accepted 0, best |IC| 0.0227
      notes: Timing of yearly highs/lows is strong in 2019-2020 (0.03-0.05) but flips in 2021; relative-low recency keeps one sign but is redundant. Extreme timing shares the 2021 momentum break; close the branch.
  N193 (explore, parent R, round 20): Days when the benchmark index and market breadth disagree (index up on narrow breadth, or index down while most stocks r | tried 3, accepted 0, best |IC| 0.0257
      notes: Index-breadth divergence day relative returns all flip in 2021 after strong 2020 (0.058-0.06). Divergence days are a regime bet; close the branch.
  N194 (explore, parent R, round 20): Extending the accepted cross-sectional rank averaging of intraday returns: year-long average daily ranks of session feat | tried 3, accepted 0, best |IC| 0.0116
      notes: Year-long rank averages of vwap/open and vwap/prior close keep one sign but are redundant against INTRADAY_RANK_MEAN250; down-day intraday rank is weak (0.012). Session-feature rank averages are saturated.
  N195 (mutate, parent N65, round 20): Instead of how continuously relative gains were earned, the volatility regime of the daily range: stocks whose ranges ar | tried 3, accepted 1, best |IC| 0.0161
      notes: CALM_DAY_FREQ_GAP accepted (residual -0.009, -0.004, -0.004); range rank shift short-only, down-day range rank flips. Long-minus-short frequency gaps of a regime flag work again; levels do not.
  N196 (mutate, parent N59, round 20): Instead of where in the session momentum was earned, convexity with the benchmark: stocks whose relative returns rise wi | tried 3, accepted 1, best |IC| 0.0161
      notes: REL_CONVEXITY_GAP accepted (residual 0.013, 0.001, 0.012) while the 250-day level and coskew flip. The 250-minus-60 correlation gap is a stabilising template worth reusing on other market-relative correlations.
  N197 (mutate, parent N29, round 20): Instead of the level of long-horizon strength, the stock's own follow-through behaviour: how much it continued (or rever | tried 3, accepted 0, best |IC| 0.0134
      notes: Follow-through after extreme daily ranks is empty (winner form) or flips (loser bounce 0.009, 0.046, -0.014). Own follow-through behaviour is unstable; close the branch.
  N198 (crossover, parent N59, round 20): Momentum earned in volume-weighted session prices is most durable when it accrues on ordinary-volume days rather than du | tried 3, accepted 0, best |IC| 0.0050
      notes: Quiet-day VWAP momentum and VWAP momentum minus value surge are same-signed raw (up to 0.066) but redundant; quiet VWAP-open rank flips. Volume-filtered VWAP momentum is spanned; close the branch.
  N199 (crossover, parent N65, round 20): Continuous relative gains are most durable when earned on calm-range days and without traded-value surges, separating st | tried 3, accepted 0, best |IC| 0.0254
      notes: Calm-day beat frequency flips in 2021, no-surge beat gap flips in 2020, beat-minus-value-surge is redundant. Range or value filters on beat frequency add nothing beyond the library.
  N200 (crossover, parent N95, round 20): Breakouts at the quarterly scale are most durable when they occur on dry volume and when the stock's volume distribution | tried 3, accepted 0, best |IC| 0.0286
      notes: Quiet 60-day-high frequency gap is redundant (residual flips), dry breakout volume and high-frequency minus volume skew flip in 2021. Breakout family remains saturated.
  N201 (explore, parent R, round 21): Overnight gap reliability: stocks whose overnight gaps habitually fade during the session (gap-up then close below open) | tried 3, accepted 0, best |IC| 0.0199
      notes: Gap-up fade and gap-down recovery frequency gaps flip sign; gap-size rank gap keeps one sign (0.025, 0.013, 0.022) but is short-only (2020 -8.3 bp). Overnight gap behaviour gives no long-side edge; close the branch.
  N202 (explore, parent R, round 21): Volume-return coupling at the year scale: how strongly traded value co-moves with absolute and signed returns over a yea | tried 3, accepted 0, best |IC| 0.0173
      notes: All year-scale traded-value/return couplings (abs, signed, value-change) flip across years. Value-return coupling is unstable; close the branch.
  N203 (explore, parent R, round 21): Style exposure to the small-versus-large spread: the equal-weighted pool return minus the benchmark index return is a da | tried 3, accepted 0, best |IC| 0.0262
      notes: Style-spread correlation gap keeps one sign but is weak (0.010); relative style correlation flips in 2021; small-cap-day beat gap is redundant (residual flips). Style exposure adds nothing stable.
  N204 (explore, parent R, round 21): Volatility asymmetry: whether a stock's daily range expands on its relative up days or on its relative down days (the le | tried 3, accepted 0, best |IC| 0.0191
      notes: Range-relative correlation gap is a near miss (one sign, mean 0.0149 but 2020 ~0); up-range share and range-index correlation gaps flip. Volatility asymmetry is too weak.
  N205 (mutate, parent N65, round 21): Instead of continuity of relative price gains, the regularity of liquidity: stocks whose traded value has habitually bee | tried 3, accepted 0, best |IC| 0.0039
      notes: Value dry-up frequency gap is same-signed raw with good long bp (9, 1, 22) but redundant against CALM_DAY_FREQ_GAP; log-value std and skew gaps flip. Liquidity regularity is spanned.
  N206 (mutate, parent N59, round 21): Instead of the close versus VWAP, the intraday excursion from the open: how far price habitually runs up above the open  | tried 3, accepted 0, best |IC| 0.0144
      notes: Open run-up and open-dip rank gaps keep one sign but are weak (0.014, 0.011); their balance flips. Intraday excursion from the open is too weak; close.
  N207 (mutate, parent N29, round 21): Instead of the level of long-horizon strength, market synchronicity: how tightly a stock moves with the pool, the index  | tried 3, accepted 0, best |IC| 0.0121
      notes: Pool and index synchronicity gaps are consistently negative in all years (-0.009 to -0.013) but below the 0.015 threshold; breadth synchronicity flips. Stable but weak; a lagged or asymmetric version might be stronger.
  N208 (crossover, parent N95, round 21): Breakouts are durable when they coincide with a positive month of benchmark-relative return, and breakdowns to monthly l | tried 3, accepted 0, best |IC| 0.0154
      notes: Monthly-relative breakouts and breakdown frequency gaps are strong raw but redundant vs BREAKOUT_FREQ_GAP230; relative-strength-high frequency flips in 2021. Breakout family stays saturated.
  N209 (crossover, parent N59, round 21): Continuity measured on session prices: the share of the year in which the volume-weighted price rose faster than the ben | tried 3, accepted 1, best |IC| 0.0051
      notes: CLOSE_ABOVE_VWAP_FREQ_GAP accepted (residual 0.007, 0.008, 0.000); VWAP beat-frequency and VWAP rank gaps are same-signed raw but redundant. The simple close-vs-VWAP flag is the useful VWAP ingredient.
  N210 (crossover, parent N130, round 21): Continuous strength is most durable when it is earned on below-median-volume days and when losses do not come on heavy v | tried 3, accepted 0, best |IC| 0.0345
      notes: Quiet-day rank mean, loud-loss frequency and beat-minus-value-spike all flip in 2021 despite strong 2019-2020. Volume-filtered continuity shares the 2021 break.
  N211 (explore, parent R, round 22): Slow information diffusion: stocks whose returns respond to the previous day's index move (a lagged reaction) are under- | tried 3, accepted 0, best |IC| 0.0057
  N212 (explore, parent R, round 22): Asymmetric market exposure: stocks that co-move with the index mainly on down days (downside correlation) carry crash ri | tried 3, accepted 0, best |IC| 0.0141
  N213 (explore, parent R, round 22): Trend quality at long horizons: the efficiency of a price path (net move divided by total distance travelled) or its lin | tried 3, accepted 0, best |IC| 0.0267
  N214 (explore, parent R, round 22): Cross-sectional volatility standing: where a stock ranks within the pool on daily range or idiosyncratic move size, aver | tried 3, accepted 0, best |IC| 0.0184
  N215 (mutate, parent N65, round 22): Instead of how continuously relative price gains were earned, when traders choose to trade the stock: traded value that  | tried 3, accepted 0, best |IC| 0.0130
  N216 (mutate, parent N59, round 22): Instead of where in the session momentum was earned, the time-scale structure of returns: a variance ratio above one (we | tried 3, accepted 0, best |IC| 0.0087
  N217 (mutate, parent N29, round 22): Instead of long-horizon price strength, liquidity cost: the price impact per unit of traded value (range or relative mov | tried 3, accepted 0, best |IC| 0.0145
  N218 (crossover, parent N65, round 22): Continuous index-beating earned in small steps and on ordinary-volume days, measured as a long-minus-recent frequency ga | tried 3, accepted 0, best |IC| 0.0185
  N219 (crossover, parent N59, round 22): Breakouts carry information about who is trading: breakouts at the open (overnight demand) and breakouts in the volume-w | tried 3, accepted 0, best |IC| 0.0032
  N220 (crossover, parent N29, round 22): Long-horizon strength is durable when the stock repeatedly sets half-year highs and its recent floor stays close to the  | tried 3, accepted 0, best |IC| 0.0294

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (2 * ts_mean(volume, 120))
  (abs(returns) / (dollar_volume + 1))
  (close > delay(ts_max(close, 20), 1))
  (log(close) - log(open))
  (open / delay(close, 1))
  (volume > (2 * ts_mean(volume, 120)))
  abs((returns - mkt_ret))
  delay(ts_max(close, 20), 1)
  log((high / low))
  log((volume + 1))
  ts_sum((returns - index_ret), 20)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 660 candidates: unstable 375, redundant 115, weak 80, short_only 36, accepted 24, unoriginal 15, invalid 5, empty 5, too_complex 4, repeat 1 ==

== Previous round (22) ==
  [N211] LAG_INDEX_REL_CORR_GAP = (ts_corr((returns - index_ret), delay(index_ret, 1), 250) - ts_corr((returns - index_ret), delay(index_ret, 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0088, -0.0103, 0.002]
  [N211] LAG_POOL_CORR_GAP = (ts_corr(returns, delay(mkt_ret, 1), 250) - ts_corr(returns, delay(mkt_ret, 1), 60))  -> weak (mean |Rank IC| 0.0050 < 0.015); Rank IC [-0.0067, -0.0073, -0.0009]
  [N211] INTRADAY_LAG_INDEX_CORR_GAP = (ts_corr(((close - open) / open), delay(index_ret, 1), 250) - ts_corr(((close - open) / open), delay(index_ret, 1), 60))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N212] DOWNSIDE_CORR_GAP = (ts_corr(returns, min(index_ret, 0), 250) - ts_corr(returns, min(index_ret, 0), 60))  -> redundant (residual IC [0.0075, -0.0065, 0.0078] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0141, -0.0285, -0.0198]; long bp [5.26, 2.0, -0.96]; turnover 0.017
  [N212] UPSIDE_CORR_GAP = (ts_corr(returns, max(index_ret, 0), 250) - ts_corr(returns, max(index_ret, 0), 60))  -> weak (mean |Rank IC| 0.0035 < 0.015); Rank IC [-0.0052, -0.0011, -0.0041]
  [N212] BETA_ASYM250 = (ts_corr(returns, max(index_ret, 0), 250) - ts_corr(returns, min(index_ret, 0), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0344, -0.0162, 0.024]
  [N213] EFFICIENCY_RATIO120 = ((close - delay(close, 120)) / (ts_sum(abs(delta(close, 1)), 120) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0077, 0.0548, -0.014]
  [N213] REL_EFFICIENCY_GAP = ((ts_sum((returns - index_ret), 250) / (ts_sum(abs((returns - index_ret)), 250) + 1e-12)) - (ts_sum((returns - index_ret), 60) / (ts_sum(abs((returns - index_ret)), 60) + 1e-12)))  -> redundant (residual IC [0.001, 0.0022, -0.0102] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0301, 0.015, 0.0334]; long bp [3.24, 0.9, 26.29]; turnover 0.022
  [N213] SIGNED_RSQ250 = (sign(ts_slope(close, 250)) * ts_rsquare(close, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0225, 0.0623, -0.0047]
  [N214] RANGE_RANK_GAP = (ts_mean(rank((high / low)), 250) - ts_mean(rank((high / low)), 20))  -> short_only (top-quintile excess {'y2019': -1.34, 'y2020': -20.22, 'y2021': -6.67} bp/day: no long-side signal); Rank IC [0.0249, 0.0119, 0.0114]; long bp [-1.34, -20.22, -6.67]; turnover 0.009
  [N214] IDIO_MOVE_RANK_GAP = (ts_mean(rank(abs((returns - index_ret))), 250) - ts_mean(rank(abs((returns - index_ret))), 20))  -> short_only (top-quintile excess {'y2019': 2.08, 'y2020': -19.35, 'y2021': -8.66} bp/day: no long-side signal); Rank IC [0.0262, 0.0088, 0.0203]; long bp [2.08, -19.35, -8.66]; turnover 0.032
  [N214] WEEKVOL_RANK_GAP = (ts_mean(rank(ts_std(returns, 5)), 240) - ts_mean(rank(ts_std(returns, 5)), 20))  -> short_only (top-quintile excess {'y2019': 2.53, 'y2020': -17.03, 'y2021': -3.06} bp/day: no long-side signal); Rank IC [0.027, 0.008, 0.0179]; long bp [2.53, -17.03, -3.06]; turnover 0.008
  [N215] VALUE_INDEX_CORR_GAP = (ts_corr(log(dollar_volume), index_ret, 250) - ts_corr(log(dollar_volume), index_ret, 60))  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [-0.0188, -0.0119, -0.0023]
  [N215] VALUE_ABSINDEX_CORR_GAP = (ts_corr(log(dollar_volume), abs(index_ret), 250) - ts_corr(log(dollar_volume), abs(index_ret), 60))  -> redundant (residual IC [-0.0008, -0.0119, 0.0024] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0303, -0.0147, -0.0223]; long bp [18.94, 17.35, 7.26]; turnover 0.02
  [N215] VALUE_BREADTH_CORR_GAP = (ts_corr(log(dollar_volume), mkt_breadth, 250) - ts_corr(log(dollar_volume), mkt_breadth, 60))  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [-0.0166, -0.0137, -0.0088]
  [N216] VARIANCE_RATIO5_240 = (ts_std(pct_change(close, 5), 240) / ((ts_std(returns, 240) * 2.236) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0132, -0.0158, 0.003]
  [N216] REL_VARIANCE_RATIO240 = (ts_std(ts_sum((returns - index_ret), 5), 240) / ((ts_std((returns - index_ret), 240) * 2.236) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0027, -0.0222, 0.0084]
  [N216] VARIANCE_RATIO_GAP = ((ts_std(pct_change(close, 5), 240) / (ts_std(returns, 240) + 1e-12)) - (ts_std(pct_change(close, 5), 60) / (ts_std(returns, 60) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0042, 0.0012, -0.022]
  [N217] IMPACT_RANK_GAP = (ts_mean(rank((((high / low) - 1) / sqrt(dollar_volume))), 250) - ts_mean(rank((((high / low) - 1) / sqrt(dollar_volume))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.006, 0.0258, -0.0221]
  [N217] IDIO_IMPACT_RANK_GAP = (ts_mean(rank((abs((returns - index_ret)) / sqrt(dollar_volume))), 250) - ts_mean(rank((abs((returns - index_ret)) / sqrt(dollar_volume))), 20))  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC [0.0146, 0.0148, 0.0027]
  [N217] IMPACT_LEVEL_RANK250 = ts_mean(rank((((high / low) - 1) / sqrt(dollar_volume))), 250)  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [-0.0226, -0.01, -0.011]
  [N218] CALM_VOLUME_BEAT_FREQ_GAP = (ts_mean(where((volume < (1.5 * ts_mean(volume, 60))), (returns > index_ret), 0.5), 190) - ts_mean(where((volume < (1.5 * ts_mean(volume, 60))), (returns > index_ret), 0.5), 20))  -> repeat (already tested in an earlier round); Rank IC [0.033, 0.0119, 0.0105]; long bp [4.0, -0.14, 2.01]; turnover 0.067
  [N218] SMALL_STEP_BEAT_FREQ_GAP = (ts_mean((((returns - index_ret) > 0) * ((returns - index_ret) < 0.03)), 250) - ts_mean((((returns - index_ret) > 0) * ((returns - index_ret) < 0.03)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0234, 0.0024, -0.0045]
  [N218] BEAT_GAP_MINUS_VALUE_SPIKES = (rank((ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))) - rank(ts_sum((dollar_volume > (2.5 * ts_median(dollar_volume, 60))), 190)))  -> unoriginal (structural similarity 1.00 with INDEX_BEAT_FREQ250)
  [N219] OPEN_BREAKOUT_FREQ_GAP = (ts_mean((open > delay(ts_max(high, 20), 1)), 230) - ts_mean((open > delay(ts_max(high, 20), 1)), 20))  -> redundant (residual IC [-0.0047, -0.0116, 0.0068] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0295, 0.03, 0.0099]; long bp [16.49, 13.83, -6.1]; turnover 0.036
  [N219] FAILED_BREAKOUT_VWAP_FREQ_GAP = (ts_mean(((high > delay(ts_max(high, 20), 1)) * (close < vwap)), 230) - ts_mean(((high > delay(ts_max(high, 20), 1)) * (close < vwap)), 20))  -> redundant (residual IC [-0.0015, -0.0024, 0.013] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0355, 0.0282, 0.013]; long bp [16.46, 31.91, -7.29]; turnover 0.037
  [N219] VWAP_BREAKOUT60_FREQ_GAP = (ts_mean((vwap > delay(ts_max(vwap, 60), 1)), 190) - ts_mean((vwap > delay(ts_max(vwap, 60), 1)), 20))  -> redundant (residual IC [-0.0062, 0.0035, 0.0001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.041, 0.0423, 0.0212]; long bp [21.94, 49.87, 4.01]; turnover 0.014
  [N220] HIGH120_FREQ_GAP = (ts_mean((close >= ts_max(close, 120)), 130) - ts_mean((close >= ts_max(close, 120)), 20))  -> redundant (residual IC [-0.0103, 0.003, 0.0015] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.014, 0.0416, 0.0334]; long bp [-4.84, 52.04, 25.41]; turnover 0.019
  [N220] FLOOR_YEAR_POS = (ts_min(low, 20) / ts_max(high, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0221, 0.0516, -0.0024]
  [N220] YEAR_RANK_NO_RECENT_BREAKOUT = (rank(ts_rank(vwap, 250)) - rank(ts_mean((close > delay(ts_max(close, 20), 1)), 20)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0435, 0.0514, -0.0066]

== Your task (round 23) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N65 x N130: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Long-horizon strength is most persistent when it is continuous: the share of the year in w]
   - 1 x crossover N59 x N130: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Long-horizon strength is most persistent when it is continuous: the share of the year in w]
   - 1 x crossover N59 x N29: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios]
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
