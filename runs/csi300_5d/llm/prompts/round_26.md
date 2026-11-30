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
  N242 (explore, parent R, round 25): Money-flow share: the fraction of a stock's traded value that occurs on days it beats the index (value-weighted rather t | tried 3, accepted 0, best |IC| 0.0287
  N243 (explore, parent R, round 25): Timing of yearly extremes: how long ago a stock set its 250-day high, its 250-day low and its peak trading day tells whe | tried 3, accepted 0, best |IC| 0.0208
  N244 (explore, parent R, round 25): Reaction to past market moves: stocks whose relative returns respond positively to the market's previous days (catch-up  | tried 3, accepted 0, best |IC| 0.0141
  N245 (mutate, parent N65, round 25): Instead of how often relative gains are earned, the tails of monthly relative performance over the year: stocks whose wo | tried 3, accepted 0, best |IC| 0.0204
  N246 (mutate, parent N59, round 25): Instead of the close versus the VWAP, where within the day's range the volume trades: a VWAP habitually in the upper hal | tried 3, accepted 0, best |IC| 0.0040
  N247 (mutate, parent N29, round 25): Instead of long-horizon price strength, structural stock characteristics: listing age, cross-sectional liquidity standin | tried 3, accepted 0, best |IC| 0.0131
  N248 (crossover, parent N65, round 25): Continuous index-beating is most durable when the session's volume supports it: beat days on which the VWAP sat in the u | tried 3, accepted 0, best |IC| 0.0231
  N249 (crossover, parent N65, round 25): Long-horizon continuity is most reliable when it is not driven by short bursts and when the stock's relative floor held: | tried 3, accepted 0, best |IC| 0.0265
  N250 (crossover, parent N59, round 25): Breakouts and breakdowns are informative about who trades them: VWAP breakouts supported by session buying above the ope | tried 3, accepted 0, best |IC| 0.0214

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((close / open) - 1)
  ((high - low) + 1e-12)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (2 * ts_mean(volume, 120))
  (abs(returns) / (dollar_volume + 1))
  (close > delay(ts_max(close, 20), 1))
  (log(close) - log(open))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  delay(ts_max(close, 20), 1)
  log((volume + 1))
  ts_sum((returns - index_ret), 20)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 750 candidates: unstable 420, redundant 129, weak 99, short_only 41, accepted 25, unoriginal 16, invalid 8, empty 7, too_complex 4, repeat 1 ==

== Previous round (25) ==
  [N241] SEASONAL_VALUE_SURGE = (delay(ts_mean(dollar_volume, 20), 230) / (ts_mean(dollar_volume, 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0061, -0.0227, 0.0125]
  [N241] SEASONAL_BEAT_FREQ = delay(ts_mean((returns > index_ret), 20), 230)  -> weak (mean |Rank IC| 0.0124 < 0.015); Rank IC [0.0163, 0.0184, 0.0024]
  [N241] SEASONAL_INTRADAY_RANK = delay(ts_mean(rank((close / open)), 20), 230)  -> weak (mean |Rank IC| 0.0117 < 0.015); Rank IC [0.0153, 0.014, 0.0057]
  [N242] VALUE_BEAT_SHARE_GAP = ((ts_sum(where((returns > index_ret), dollar_volume, 0), 250) / (ts_sum(dollar_volume, 250) + 1)) - (ts_sum(where((returns > index_ret), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1)))  -> redundant (residual IC [-0.0033, -0.0103, -0.0032] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0391, 0.0096, 0.0085]; long bp [6.27, -7.69, 3.22]; turnover 0.06
  [N242] VALUE_UPDAY_TILT250 = ((ts_sum(where((returns > 0), dollar_volume, 0), 250) / (ts_sum(dollar_volume, 250) + 1)) - ts_mean((returns > 0), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0347, -0.0529, 0.0014]
  [N242] VALUE_INDEXDOWN_SHARE_GAP = ((ts_sum(where((index_ret < 0), dollar_volume, 0), 250) / (ts_sum(dollar_volume, 250) + 1)) - (ts_sum(where((index_ret < 0), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1)))  -> weak (mean |Rank IC| 0.0093 < 0.015); Rank IC [0.0074, 0.0034, 0.017]
  [N243] AROON_YEAR = (ts_argmax(high, 250) - ts_argmin(low, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0175, 0.0506, -0.0076]
  [N243] PEAK_VALUE_RECENCY250 = ts_argmax(dollar_volume, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0146, 0.0119, -0.0136]
  [N243] HIGH_AFTER_CLIMAX250 = (ts_argmax(high, 250) - ts_argmax(dollar_volume, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0315, 0.0328, -0.002]
  [N244] REL_POSTRALLY_CORR_GAP = (ts_corr((returns - mkt_ret), delay(ts_sum(mkt_ret, 5), 1), 240) - ts_corr((returns - mkt_ret), delay(ts_sum(mkt_ret, 5), 1), 60))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.012, 0.0273, 0.0029]
  [N244] REL_LAGBREADTH_CORR_GAP = (ts_corr((returns - mkt_ret), delay(mkt_breadth, 1), 250) - ts_corr((returns - mkt_ret), delay(mkt_breadth, 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0016, -0.0048, 0.0064]
  [N244] INTRADAY_LAGINDEX_CORR_GAP = (ts_corr(((close / open) - 1), delay(index_ret, 1), 250) - ts_corr(((close / open) - 1), delay(index_ret, 1), 60))  -> weak (mean |Rank IC| 0.0064 < 0.015); Rank IC [-0.01, -0.0056, -0.0036]
  [N245] WORST_REL_MONTH230 = ts_min(ts_sum((returns - mkt_ret), 20), 230)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0068, 0.0129, 0.0089]
  [N245] BEST_REL_MONTH230 = ts_max(ts_sum((returns - mkt_ret), 20), 230)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.002, 0.0153, -0.0259]
  [N245] REL_MONTH_YEAR_POS = ((ts_sum((returns - mkt_ret), 20) - ts_min(ts_sum((returns - mkt_ret), 20), 230)) / ((ts_max(ts_sum((returns - mkt_ret), 20), 230) - ts_min(ts_sum((returns - mkt_ret), 20), 230)) + 0.01))  -> short_only (top-quintile excess {'y2019': 3.57, 'y2020': 3.47, 'y2021': -7.47} bp/day: no long-side signal); Rank IC [-0.0324, -0.0197, -0.009]; long bp [3.57, 3.47, -7.47]; turnover 0.053
  [N246] VWAP_UPPER_HALF_FREQ_GAP = (ts_mean((vwap > ((high + low) / 2)), 250) - ts_mean((vwap > ((high + low) / 2)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0111, -0.0036, -0.0012]
  [N246] VWAP_ABOVE_OPEN_FREQ_GAP = (ts_mean((vwap > open), 250) - ts_mean((vwap > open), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0276, -0.0051, -0.0104]
  [N246] VWAP_RANGE_POS_RANK_GAP = (ts_mean(rank(((vwap - low) / ((high - low) + (0.001 * close)))), 250) - ts_mean(rank(((vwap - low) / ((high - low) + (0.001 * close)))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0121, -0.0037, 0.0004]
  [N247] LISTING_AGE = log((age + 1))  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [0.0085, 0.0024, 0.0108]
  [N247] VALUE_RANK_FADE_GAP = (ts_mean(rank(dollar_volume), 250) - ts_mean(rank(dollar_volume), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0209, -0.0038, 0.0221]
  [N247] LIMIT_EVENT_BALANCE250 = (ts_mean(limit_up, 250) - ts_mean(limit_down, 250))  -> weak (mean |Rank IC| 0.0131 < 0.015); Rank IC [-0.01, -0.0167, -0.0125]
  [N248] BEAT_VWAP_UPPER_FREQ_GAP = (ts_mean(((returns > index_ret) * (vwap > ((high + low) / 2))), 250) - ts_mean(((returns > index_ret) * (vwap > ((high + low) / 2))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0271, 0.0041, -0.0002]
  [N248] BEAT_DAY_VWAP_OPEN_SHARE250 = ts_mean(where((returns > index_ret), (vwap > open), 0.5), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0301, 0.0436, -0.0231]
  [N248] BEAT_FREQ_MINUS_VWAP_NOISE = (rank(ts_mean((returns > index_ret), 250)) - rank(ts_std(((vwap / delay(vwap, 1)) - 1), 60)))  -> short_only (top-quintile excess {'y2019': -8.23, 'y2020': 1.65, 'y2021': -8.45} bp/day: no long-side signal); Rank IC [0.0142, 0.0468, 0.0084]; long bp [-8.23, 1.65, -8.45]; turnover 0.006
  [N249] BEAT_FREQ_MINUS_BURST = (rank(ts_mean((returns > index_ret), 250)) - rank(ts_max(ts_sum((returns - index_ret), 5), 60)))  -> short_only (top-quintile excess {'y2019': -2.89, 'y2020': 2.63, 'y2021': -15.06} bp/day: no long-side signal); Rank IC [0.0243, 0.0496, 0.0055]; long bp [-2.89, 2.63, -15.06]; turnover 0.01
  [N249] BEAT_FREQ_PLUS_FLOOR = (rank(ts_mean((returns > index_ret), 230)) + rank(ts_min(ts_sum((returns - index_ret), 10), 230)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0122, 0.0575, -0.0066]
  [N249] DELAYED_BEAT_FREQ_MINUS_FLOOR_BREAK = (rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank((ts_min(ts_sum((returns - mkt_ret), 10), 60) < ts_min(ts_sum((returns - mkt_ret), 10), 230))))  -> redundant (residual IC [-0.0003, 0.0008, -0.002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0372, 0.0668, 0.0067]; long bp [20.86, 63.25, 1.58]; turnover 0.007
  [N250] VWAP_BREAKOUT_OPENSUPPORT_GAP = (ts_mean(((vwap > delay(ts_max(vwap, 60), 1)) * (vwap > open)), 190) - ts_mean(((vwap > delay(ts_max(vwap, 60), 1)) * (vwap > open)), 20))  -> redundant (residual IC [-0.005, 0.0017, -0.0056] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0394, 0.0423, 0.0171]; long bp [20.24, 43.92, 0.32]; turnover 0.017
  [N250] ABSORBED_BREAKDOWN_FREQ_GAP = (ts_mean(((low < delay(ts_min(low, 60), 1)) * (vwap > ((high + low) / 2))), 190) - ts_mean(((low < delay(ts_min(low, 60), 1)) * (vwap > ((high + low) / 2))), 20))  -> short_only (top-quintile excess {'y2019': 0.91, 'y2020': -18.09, 'y2021': 7.46} bp/day: no long-side signal); Rank IC [-0.0221, -0.0224, -0.0197]; long bp [0.91, -18.09, 7.46]; turnover 0.035
  [N250] BREAKOUT_HOLD_SHARE180 = ts_mean((delay((high > delay(ts_max(high, 60), 1)), 1) * (low > delay(vwap, 1))), 180)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0118, 0.0474, -0.0031]

== Your task (round 26) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N29 x N130: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [Long-horizon strength is most persistent when it is continuous: the share of the year in w]
   - 1 x crossover N59 x N29: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios]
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
