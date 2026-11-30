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
      notes: Lagged index-reaction correlation gaps are weak (0.005) or flip in 2021; ROC0-based form unoriginal. Slow diffusion to the index is absent in CSI 300; close.
  N212 (explore, parent R, round 22): Asymmetric market exposure: stocks that co-move with the index mainly on down days (downside correlation) carry crash ri | tried 3, accepted 0, best |IC| 0.0141
      notes: Downside-correlation gap is same-signed raw (-0.014, -0.029, -0.020) but residual flips in 2020; upside gap weak, beta asymmetry flips. Downside exposure is spanned by the library.
  N213 (explore, parent R, round 22): Trend quality at long horizons: the efficiency of a price path (net move divided by total distance travelled) or its lin | tried 3, accepted 0, best |IC| 0.0267
      notes: Efficiency ratio and signed R-square flip in 2021; relative efficiency gap keeps one sign raw (0.030, 0.015, 0.033) but residual flips in 2021. Trend quality is spanned by beat-frequency gaps.
  N214 (explore, parent R, round 22): Cross-sectional volatility standing: where a stock ranks within the pool on daily range or idiosyncratic move size, aver | tried 3, accepted 0, best |IC| 0.0184
      notes: All volatility-standing rank gaps keep one sign raw but are short-only (2020 long bp -17 to -20). Cross-sectional volatility standing only identifies losers; close.
  N215 (mutate, parent N65, round 22): Instead of how continuously relative price gains were earned, when traders choose to trade the stock: traded value that  | tried 3, accepted 0, best |IC| 0.0130
      notes: Value-index and value-breadth correlation gaps are weak (0.011-0.013); value-absindex gap is one-signed with good long bp but redundant vs VOL_ABSMKT_CORR60. Close.
  N216 (mutate, parent N59, round 22): Instead of where in the session momentum was earned, the time-scale structure of returns: a variance ratio above one (we | tried 3, accepted 0, best |IC| 0.0087
      notes: All variance-ratio forms flip sign across years. Time-scale structure of returns is unstable; close.
  N217 (mutate, parent N29, round 22): Instead of long-horizon price strength, liquidity cost: the price impact per unit of traded value (range or relative mov | tried 3, accepted 0, best |IC| 0.0145
      notes: Impact rank gap flips; idiosyncratic impact gap and impact level are weak near misses (0.011, 0.0145). Liquidity cost is too weak in a large-cap pool.
  N218 (crossover, parent N65, round 22): Continuous index-beating earned in small steps and on ordinary-volume days, measured as a long-minus-recent frequency ga | tried 3, accepted 0, best |IC| 0.0185
      notes: Calm-volume beat gap was a repeat, small-step beat flips in 2021, beat minus value spikes is unoriginal. Filters on beat frequency are exhausted.
  N219 (crossover, parent N59, round 22): Breakouts carry information about who is trading: breakouts at the open (overnight demand) and breakouts in the volume-w | tried 3, accepted 0, best |IC| 0.0032
      notes: Open, failed and VWAP breakout frequency gaps are strong raw (up to 0.041) but all redundant vs the breakout family. Breakout variants are saturated.
  N220 (crossover, parent N29, round 22): Long-horizon strength is durable when the stock repeatedly sets half-year highs and its recent floor stays close to the  | tried 3, accepted 0, best |IC| 0.0294
      notes: 120-day-high frequency gap is redundant; floor year position and year rank minus recent breakouts flip in 2021. Long-horizon strength variants keep sharing the 2021 break.
  N221 (explore, parent R, round 23): Intraday dip recovery: stocks that habitually recover after sharp intraday drops below the prior close have buy-side sup | tried 3, accepted 0, best |IC| 0.0182
      notes: Dip-recovery frequency and share gaps keep one sign (0.016/0.014/0.010, 0.019/0.013/0.006) but fall below 0.015; the index-relative version flips in 2021. Intraday dip recovery is too weak; close.
  N222 (explore, parent R, round 23): Behaviour on extreme-breadth days: stocks whose relative returns improve when the market is lopsided (breadth far from 0 | tried 3, accepted 1, best |IC| 0.0236
      notes: BREADTH_EXTREME_CONVEXITY_GAP accepted (residual 0.000, 0.024, 0.010); defiant-up gap redundant, big-index-move beat gap flips in 2019. The 250-minus-60 correlation gap against a market-state series works again; frequency forms on market states do not.
  N223 (explore, parent R, round 23): Distribution shape of benchmark-relative returns: a robust (median or tail-quantile) measure of relative performance ove | tried 3, accepted 0, best |IC| 0.0178
      notes: Median, left-tail and tail-balance measures of relative returns all flip sign across years. Robust distribution shape of relative returns is unstable; close.
  N224 (explore, parent R, round 23): Volatility clustering of idiosyncratic moves: stocks whose relative returns are serially correlated or whose shock sizes | tried 3, accepted 0, best |IC| 0.0104
      notes: Relative-return autocorrelation, shock clustering and range autocorrelation gaps are one-signed but weak (0.006-0.010). Serial structure of idiosyncratic moves is too weak; close.
  N225 (mutate, parent N65, round 23): Instead of continuity of relative gains, the stock's own trend regime: how often over the year it traded above its movin | tried 3, accepted 0, best |IC| 0.0000
      notes: All three moving-average regime gaps were invalid (nested look-back 310 > 252); the idea is untested. Nested windows must sum to <= 252 (e.g. 190 + 60).
  N226 (mutate, parent N59, round 23): Instead of the close versus the same-day VWAP, day-to-day anchoring on the prior session's VWAP: how often price holds a | tried 3, accepted 0, best |IC| 0.0172
      notes: Close-above-prior-VWAP flips in 2021; low-above-prior-VWAP and VWAP-up frequency gaps are weak (0.0095, 0.0149). Prior-session anchoring adds nothing over CLOSE_ABOVE_VWAP_FREQ_GAP.
  N227 (mutate, parent N29, round 23): Instead of long-horizon price strength, change in market exposure: stocks whose beta or idiosyncratic share has recently | tried 3, accepted 0, best |IC| 0.0298
      notes: Beta gap is one-signed but weak (-0.008 to -0.013); idiosyncratic share and pool-vs-index affinity flip in 2021. Changes in market exposure are weak or regime bets.
  N228 (crossover, parent N65, round 23): Continuous relative gains measured as a year-long share are most informative when the gains are broad (beating both pool | tried 3, accepted 0, best |IC| 0.0115
      notes: Dual-beat and beat-streak frequency gaps are strong raw (0.047, 0.043 in 2019) but redundant; up-breadth beat gap weak. Beat-frequency variants are saturated.
  N229 (crossover, parent N59, round 23): Session-earned strength is most persistent when it is continuous over the year: frequent days that both beat the index a | tried 3, accepted 0, best |IC| 0.0058
      notes: VWAP-beat and VWAP-above-prior-close frequency gaps are redundant; steady-session gap flips. Session continuity variants are spanned by CLOSE_ABOVE_VWAP_FREQ_GAP.
  N230 (crossover, parent N59, round 23): Long-horizon price strength persists when the session behaviour shows orderly trading: high yearly VWAP position combine | tried 3, accepted 0, best |IC| 0.0151
      notes: Year VWAP rank minus VWAP deviation is one-signed raw with good long bp (24, 17 in 2020-21) but residual flips; additive habit combo flips; relative momentum plus VWAP gap unoriginal. Close.
  N231 (explore, parent R, round 24): Bar-to-bar trend structure: stocks that habitually print higher highs and higher lows over the year but have done so les | tried 3, accepted 0, best |IC| 0.0130
  N232 (explore, parent R, round 24): Closing-strength habit: stocks that habitually close in the top of their daily range over the year (late-session buying  | tried 3, accepted 0, best |IC| 0.0182
  N233 (explore, parent R, round 24): Exposure to the market's volatility and trend regimes: stocks whose relative returns improve when market volatility is h | tried 3, accepted 0, best |IC| 0.0130
  N234 (explore, parent R, round 24): Where convexity is earned: the overnight and intraday parts of a stock's return can separately co-move with the size of  | tried 3, accepted 0, best |IC| 0.0055
  N235 (mutate, parent N65, round 24): Instead of how continuously relative gains are earned, jump risk: the frequency of large idiosyncratic jumps up and cras | tried 3, accepted 0, best |IC| 0.0146
  N236 (mutate, parent N59, round 24): Instead of where in the session momentum is earned via VWAP, the opening print: days that open at the low (buyers from t | tried 3, accepted 0, best |IC| 0.0216
  N237 (mutate, parent N29, round 24): Instead of long-horizon price strength, synchronicity in direction: stocks that move in the same direction as the pool l | tried 3, accepted 0, best |IC| 0.0102
  N238 (crossover, parent N65, round 24): Continuous strength measured cross-sectionally: the share of the year a stock spends among the day's top-quintile perfor | tried 3, accepted 0, best |IC| 0.0241
  N239 (crossover, parent N59, round 24): Breakout acceptance in the session: quarterly breakouts above the prior 60-day high that close above VWAP (accepted by s | tried 3, accepted 0, best |IC| 0.0045
  N240 (crossover, parent N59, round 24): Long-horizon strength is durable when the session supports it: a high yearly VWAP position combined with a stable habit  | tried 3, accepted 0, best |IC| 0.0238

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((high - low) + 1e-12)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (2 * ts_mean(volume, 120))
  (abs(returns) / (dollar_volume + 1))
  (close / ts_max(high, 250))
  (close > delay(ts_max(close, 20), 1))
  (log(close) - log(open))
  (open / delay(close, 1))
  (volume > (2 * ts_mean(volume, 120)))
  abs((returns - mkt_ret))
  delay(ts_max(close, 20), 1)
  log((volume + 1))
  ts_sum((returns - index_ret), 20)

== Ledger: 720 candidates: unstable 404, redundant 126, weak 92, short_only 37, accepted 25, unoriginal 16, invalid 8, empty 7, too_complex 4, repeat 1 ==

== Previous round (24) ==
  [N231] HHHL_FREQ_GAP = (ts_mean(((high > delay(high, 1)) * (low > delay(low, 1))), 250) - ts_mean(((high > delay(high, 1)) * (low > delay(low, 1))), 20))  -> redundant (residual IC [-0.0119, -0.0056, 0.0224] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0178, 0.0062, 0.0252]; long bp [-2.92, 3.38, 9.84]; turnover 0.05
  [N231] LLLH_FREQ_GAP = (ts_mean(((low < delay(low, 1)) * (high < delay(high, 1))), 20) - ts_mean(((low < delay(low, 1)) * (high < delay(high, 1))), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0441, -0.0005, -0.0046]
  [N231] INSIDE_DAY_FREQ_GAP = (ts_mean(((high < delay(high, 1)) * (low > delay(low, 1))), 20) - ts_mean(((high < delay(high, 1)) * (low > delay(low, 1))), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0031, -0.0069, 0.0096]
  [N232] STRONG_CLOSE_FREQ_GAP = (ts_mean(((close - low) > (0.8 * (high - low))), 250) - ts_mean(((close - low) > (0.8 * (high - low))), 20))  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [0.0104, 0.0061, 0.005]
  [N232] WEAK_CLOSE_FREQ_GAP = (ts_mean(((high - close) > (0.8 * (high - low))), 20) - ts_mean(((high - close) > (0.8 * (high - low))), 250))  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC [0.0094, 0.0052, 0.0177]
  [N232] CLOSE_LOCATION_BALANCE250 = (ts_mean(((close - low) > (0.8 * (high - low))), 250) - ts_mean(((high - close) > (0.8 * (high - low))), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0064, 0.0504, -0.0022]
  [N233] REL_MKTVOL_CORR_GAP = (ts_corr((returns - mkt_ret), ts_std(mkt_ret, 20), 230) - ts_corr((returns - mkt_ret), ts_std(mkt_ret, 20), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0072, -0.0001, -0.0212]
  [N233] REL_INDEX_TREND_CORR_GAP = (ts_corr((returns - index_ret), ts_mean(index_ret, 20), 230) - ts_corr((returns - index_ret), ts_mean(index_ret, 20), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0109, 0.0068, 0.0031]
  [N233] RANGE_ABSINDEX_CORR_GAP = (ts_corr((high / low), abs(index_ret), 250) - ts_corr((high / low), abs(index_ret), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0218, 0.0065, -0.0237]
  [N234] INTRADAY_CONVEXITY_GAP = (ts_corr(((close / open) - index_ret), abs(index_ret), 250) - ts_corr(((close / open) - index_ret), abs(index_ret), 60))  -> redundant (residual IC [-0.0029, -0.0016, 0.0071] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0056, 0.0034, 0.0401]; long bp [1.54, 7.25, 28.64]; turnover 0.02
  [N234] OVERNIGHT_CONVEXITY_GAP = (ts_corr((log(open) - log(delay(close, 1))), abs(index_ret), 250) - ts_corr((log(open) - log(delay(close, 1))), abs(index_ret), 60))  -> weak (mean |Rank IC| 0.0055 < 0.015); Rank IC [0.0018, 0.0145, 0.0001]
  [N234] VWAP_PRESSURE_CONVEXITY_GAP = (ts_corr(((close - vwap) / vwap), abs(index_ret), 250) - ts_corr(((close - vwap) / vwap), abs(index_ret), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0149, -0.0044, 0.0331]
  [N235] REL_CRASH_FREQ_GAP = (ts_mean(((returns - index_ret) < -0.03), 20) - ts_mean(((returns - index_ret) < -0.03), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.016, 0.0002, -0.0178]
  [N235] REL_JUMP_FREQ_GAP = (ts_mean(((returns - index_ret) > 0.03), 250) - ts_mean(((returns - index_ret) > 0.03), 20))  -> redundant (residual IC [-0.0057, 0.0077, -0.0044] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0346, 0.0191, 0.0197]; long bp [18.88, 7.67, 0.33]; turnover 0.043
  [N235] REL_JUMP_ASYM250 = (ts_mean(((returns - index_ret) > 0.03), 250) - ts_mean(((returns - index_ret) < -0.03), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0141, 0.0356, -0.0059]
  [N236] OPEN_AT_LOW_FREQ_GAP = (ts_mean(((open - low) < (0.002 * open)), 250) - ts_mean(((open - low) < (0.002 * open)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0079, -0.0078, -0.0033]
  [N236] OPEN_AT_HIGH_FREQ_GAP = (ts_mean(((high - open) < (0.002 * open)), 20) - ts_mean(((high - open) < (0.002 * open)), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.016, -0.0074, -0.0087]
  [N236] OPEN_CONTROL_BALANCE250 = (ts_mean(((open - low) < (0.002 * open)), 250) - ts_mean(((high - open) < (0.002 * open)), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.028, 0.0441, -0.0074]
  [N237] CODIRECTION_FREQ_GAP = (ts_mean(((returns * mkt_ret) > 0), 20) - ts_mean(((returns * mkt_ret) > 0), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.017, -0.0095, 0.0232]
  [N237] POOL_SYNC_GAP20 = (ts_corr(returns, mkt_ret, 250) - ts_corr(returns, mkt_ret, 20))  -> redundant (residual IC [0.0052, -0.0074, 0.0076] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0225, -0.0098, -0.0272]; long bp [-2.0, -5.3, 13.57]; turnover 0.047
  [N237] UP_DAY_FOLLOW_GAP = (ts_mean(where((mkt_ret > 0), (returns > 0), 0.5), 250) - ts_mean(where((mkt_ret > 0), (returns > 0), 0.5), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0133, 0.0143, -0.0128]
  [N238] TOP_QUINTILE_FREQ_GAP = (ts_mean((rank(returns) > 0.8), 250) - ts_mean((rank(returns) > 0.8), 20))  -> empty (constant or mostly missing on the training period)
  [N238] WINNER_LOSER_FREQ_BALANCE250 = (ts_mean((rank(returns) > 0.8), 250) - ts_mean((rank(returns) < 0.2), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0375, 0.0609, -0.026]
  [N238] NEAR_QUARTER_HIGH_RANK_FREQ_GAP = (ts_mean((rank((close / ts_max(close, 60))) > 0.7), 190) - ts_mean((rank((close / ts_max(close, 60))) > 0.7), 20))  -> empty (constant or mostly missing on the training period)
  [N239] BREAKOUT_ACCEPT_SHARE190 = ts_mean(where((high > delay(ts_max(high, 60), 1)), (close > vwap), 0.5), 190)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0018, 0.0234, -0.0161]
  [N239] BREAKDOWN_REJECT_SHARE190 = ts_mean(where((low < delay(ts_min(low, 60), 1)), (close > vwap), 0.5), 190)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0057, 0.0159, -0.0111]
  [N239] ACCEPTED_BREAKOUT_FREQ_GAP = (ts_mean(((high > delay(ts_max(high, 60), 1)) * (close > vwap)), 190) - ts_mean(((high > delay(ts_max(high, 60), 1)) * (close > vwap)), 20))  -> redundant (residual IC [-0.0048, 0.0004, -0.009] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0367, 0.0471, 0.0109]; long bp [13.29, 48.21, -6.33]; turnover 0.02
  [N240] HIGH52_DOWNDAY_VWAP_SUPPORT = (rank((close / ts_max(high, 250))) + rank(ts_mean(where((index_ret < 0), (close > vwap), 0.5), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0072, 0.0402, -0.0085]
  [N240] VWAP_MOM_MINUS_CLOSE_MARKING = (rank(((delay(vwap, 20) / delay(vwap, 230)) - 1)) - rank(ts_mean(where((returns > index_ret), ((close - vwap) / vwap), 0), 120)))  -> short_only (top-quintile excess {'y2019': -15.32, 'y2020': 5.99, 'y2021': 3.81} bp/day: no long-side signal); Rank IC [0.0111, 0.044, 0.0162]; long bp [-15.32, 5.99, 3.81]; turnover 0.008
  [N240] YEAR_RANK_DOWNDAY_PRESSURE = (rank(ts_rank(close, 250)) - rank(ts_mean(where((index_ret < 0), ((vwap - close) / vwap), 0), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0012, 0.0267, -0.0197]

== Your task (round 25) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N65 x N59: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Intermediate idiosyncratic momentum persists when it was earned during the session's volum]
   - 1 x crossover N65 x N29: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios]
   - 1 x crossover N59 x N95: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Instead of how often a stock beats the market day by day, how often it breaks out above it]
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
