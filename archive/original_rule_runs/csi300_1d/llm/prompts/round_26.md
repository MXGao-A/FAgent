You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 300, replace up to
5 names a day, trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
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
  * rank correlation with every library factor < 0.7;
  * its family is not full: a family is a group of factors with |rank correlation| >= 0.5; at most 4 per family.
  Candidates that pass join strongest first.


== Factor expression language ==
FIELDS (daily, per stock; prices and volume are split- and dividend-adjusted)
  open, high, low, close, volume, returns (close-to-close), vwap (proxy: (high+low+close)/3),
  dollar_volume (close * volume)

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

== Library: 67 factors in 29 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, TRIM_IDIO_MOM150_MINUS_TRIM20, Q50_IDIO_MOM200_MINUS_Q50_40
  [4 FULL] RANGE = (high - low) / open | seed
        also: VOLATILITY5, VOLATILITY10, RET_VOL5
  [4 FULL] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0021] | long bp [2.7, 14.37, -3.3] | turnover 0.005
        also: MOM_LOWATTN, VOLPEAK_AGE_SMOOTH_MOM, MOM_MINUS_SPIKE_FREQ
  [4 FULL] DVOL_STABILITY60 = -(ts_std(log((dollar_volume + 1)), 60)) | Rank IC [0.0256, 0.033, 0.0044] | long bp [2.48, 10.48, 0.82] | turnover 0.006
        also: DVOL_CV120, DVOL_RANK_STABILITY60, PEAKAGE_DVSTAB_VOLTERM
  [4 FULL] QUIET_MOM120_20 = delay(ts_sum(where((volume < ts_mean(volume, 20)), returns, 0), 100), 20) | Rank IC [0.0133, 0.0268, 0.0105] | long bp [0.03, 6.17, -2.33] | turnover 0.01
        also: STABLEDV_DAY_IDIO_MOM, CALM_MOM120_MINUS_SPIKEFREQ, IQR_MID_IDIO_MOM120_MINUS_DVSPIK
  [4 FULL] IDIO_MEDIAN_MOM120 = delay(ts_median(demean(returns), 120), 20) | Rank IC [0.0241, 0.0376, 0.018] | long bp [4.0, 11.99, -0.21] | turnover 0.021
        also: Q50_IDIO_MOM90_PLUS_DVRANGE20, CLIPPED_IDIO_MOM90_MINUS_DVCHG_S, NONSPIKE_CLIPPED_IDIO_MOM90
  [4 FULL] Q50_IDIO_MOM120_LAG60_MINUS_Q50_ = ((rank(delay(ts_quantile(demean(returns), 120, 0.5), 60)) - rank(ts_quantile(demean(returns), 10, 0.5))) + rank(ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 60))) | Rank IC [0.0256, 0.0177, 0.0201] | long bp [0.87, -1.05, 1.79] | turnover 0.071
        also: Q50_IDIO_MOM120_LAG90_PULLBACK_D, TRIM15_IDIO100_LAG50_PULLBACK_LE, Q60_IDIO60_LAG60_MINUS_TRIM5_DVM
  [4 FULL] DV20CHG_COMMON_MINUS_IDIO_DV20CH = ((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(abs(demean(pct_change(dollar_volume, 20))))) + rank(delay(ts_quantile(demean(returns), 90, 0.5), 30))) | Rank IC [0.0207, 0.0217, 0.0163] | long bp [0.77, 0.71, 0.89] | turnover 0.211
        also: DV20CHG_COMMON120_PLUS_Q50_IDIO6, VOL20CHG_COMMON120_PLUS_TRIM_IDI, Q60_IDIO_MOM150_LAG40_PLUS_VOLCO
  [3] MKT_CORR60 = -(ts_corr(returns, (returns - demean(returns)), 60)) | Rank IC [-0.0228, -0.0085, -0.017] | long bp [2.32, -1.99, 1.14] | turnover 0.013
        also: VOLCHG_COMMONALITY60, TRIM_IDIO_MOM120_MINUS_DVIDIO_SH
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] DAYS_SINCE_VOLPEAK60 = ts_argmax(volume, 60) | Rank IC [-0.0167, -0.0193, -0.0155] | long bp [3.98, 3.12, 3.55] | turnover 0.064
        also: PEAKAGE_MINUS_TROUGHAGE60
  [2] EVENT_HOLD_RATIO = (ts_sum(where((volume > (2 * ts_mean(volume, 60))), returns, 0), 60) - ts_sum(where((volume > (2 * ts_mean(volume, 60))), 0, returns), 60)) | Rank IC [-0.0174, -0.0257, -0.0032] | long bp [3.66, 10.11, -3.91] | turnover 0.018
        also: Q50_IDIO_MOM60_MINUS_SPIKES
  [2] HIGHVOL_IDIO_RET_NEG60 = -(ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 60)) | Rank IC [0.0215, 0.0139, 0.0106] | long bp [1.64, 1.11, -0.45] | turnover 0.015
        also: UP_MINUS_DOWN_DVCHG60
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] HIGHVOL_MINUS_LOWVOL_RET20 = ts_sum(where((volume > ts_mean(volume, 20)), returns, -(returns)), 20) | Rank IC [-0.0187, -0.0131, -0.0148] | long bp [1.82, 0.72, 0.02] | turnover 0.051
  [1] VOL_MKTRET_SENS60 = -(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60)) | Rank IC [-0.0271, -0.0147, -0.021] | long bp [2.65, -0.39, 1.3] | turnover 0.022
  [1] VOLRECORD_IDIO_RET120 = -(ts_sum(where((volume >= ts_max(volume, 60)), demean(returns), 0), 120)) | Rank IC [0.0217, 0.0156, 0.0084] | long bp [1.42, 1.33, 1.28] | turnover 0.007
  [1] GAP_COMMONALITY60 = -(ts_corr((open / delay(close, 1)), ((open / delay(close, 1)) - demean((open / delay(close, 1)))), 60)) | Rank IC [-0.024, -0.0069, -0.0145] | long bp [2.74, -3.14, 1.58] | turnover 0.019
  [1] NEG_RANGERANK_STD60 = -(ts_std(rank(((high - low) / close)), 60)) | Rank IC [0.0194, 0.0186, 0.0232] | long bp [2.18, 0.17, 1.57] | turnover 0.008
  [1] NEG_RET_RANGE_RANKCORR120 = -(ts_corr(rank(returns), rank(((high - low) / close)), 120)) | Rank IC [0.0239, 0.0117, 0.0128] | long bp [3.72, -2.73, 1.0] | turnover 0.015
  [1] MEDIAN_IDIO_MOM60_LOWATTN = (rank(delay(ts_median(demean(returns), 60), 10)) - rank((ts_mean(volume, 5) / (ts_mean(volume, 60) + 1)))) | Rank IC [0.0229, 0.021, 0.0148] | long bp [3.48, 2.78, -4.12] | turnover 0.049
  [1] MOM_ACCEL60 = (ts_sum(returns, 60) - delay(ts_sum(returns, 60), 60)) | Rank IC [-0.0127, -0.0133, -0.0195] | long bp [0.72, 5.7, 5.61] | turnover 0.03
  [1] NEG_TSRANK_PV_CORR20 = -(ts_corr(ts_rank(close, 10), ts_rank(volume, 10), 20)) | Rank IC [0.0239, 0.0288, 0.0081] | long bp [4.28, 7.33, -2.46] | turnover 0.033
  [1] NEG_MEDIAN_IDIO_OVERNIGHT120 = -(delay(ts_median(demean((log(open) - log(delay(close, 1)))), 120), 10)) | Rank IC [-0.0213, -0.0201, -0.0057] | long bp [2.21, 7.73, -2.25] | turnover 0.011
  [1] DV20CHG_COMMON_DVSTAB_SEASONAL = ((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(ts_std(log(dollar_volume), 20))) + rank(delay(ts_sum(demean(returns), 20), 228))) | Rank IC [0.0251, 0.0249, 0.013] | long bp [4.12, 3.68, -1.53] | turnover 0.04
  [1] RS_RANK_MEAN120_MINUS_STD = (rank(delay(ts_mean(rank(ts_sum(returns, 20)), 100), 20)) - rank(ts_std(rank(ts_sum(returns, 20)), 120))) | Rank IC [0.0152, 0.0253, 0.0214] | long bp [0.37, 4.14, -2.84] | turnover 0.001

== Hypothesis tree (most recent 40 nodes) ==
  N211 (explore, parent R, round 22): Trend quality: prices that rise along a smooth, efficient path (high R-square, little back-and-forth) reflect steady inf | tried 3, accepted 0, best |IC| 0.0101
      notes: Trend R-square, efficiency ratio and lagged R-square were weak (0.0101) or flipped in 2021; trend quality by path smoothness is not priced in CSI 300.
  N212 (explore, parent R, round 22): Volume-return dynamics (Llorente et al.): when high-volume returns are followed by same-direction returns, the stock's t | tried 3, accepted 0, best |IC| 0.0087
      notes: Volume-weighted return continuation (Llorente) was consistently negative but weak (<= 0.0087) and the covariance form flipped; volume-return dynamics are a dead end.
  N213 (explore, parent R, round 22): Anchoring and capital-gains overhang: stocks trading near their yearly high or well above holders' volume-weighted cost  | tried 3, accepted 0, best |IC| 0.0131
      notes: Nearness to 240d high was positive every year but weak (0.010-0.013); the VWAP capital-gains overhang flipped; anchoring is close but under the bar.
  N214 (explore, parent R, round 22): Betting against beta: low-market-beta stocks earn higher risk-adjusted returns because constrained and retail investors  | tried 3, accepted 0, best |IC| 0.0066
      notes: Low beta and low downside beta flipped sign in 2021 and low beta plus low idio vol was weak (0.0066); betting against beta does not work here.
  N215 (mutate, parent N210, round 22): Instead of liquidity commonality, the divergence between price trend and trading-value trend matters: prices rising whil | tried 3, accepted 0, best |IC| 0.0115
      notes: Price trend minus DV trend was consistent but weak (0.0115); price-DV level correlation flipped in 2021; price-liquidity divergence is under the bar.
  N216 (mutate, parent N138, round 22): Instead of lagged idiosyncratic momentum, return seasonality matters: stocks that did well in the same calendar window a | tried 3, accepted 0, best |IC| 0.0143
      notes: Annual seasonality (raw and idio 20d lag 228) was stable-signed in all years (0.013-0.014) but just under the bar; it is a good orthogonal leg to combine.
  N217 (mutate, parent N118, round 22): Instead of liquidity smoothness, liquidity depth relative to risk matters: stocks with deep trading value but low price  | tried 3, accepted 0, best |IC| 0.0188
      notes: Depth-minus-risk ranks had consistent IC (0.017-0.025) but were short-only; deep liquidity with low risk only identifies losers to avoid.
  N218 (crossover, parent N210, round 22): Stocks whose trading activity co-moves with market-wide liquidity at both monthly-change and level horizons are held by  | tried 3, accepted 0, best |IC| 0.0060
      notes: Adding volume-level commonality, low beta or trend R2 to DV20-change commonality flipped sign; commonality legs need an idio momentum leg to work.
  N219 (crossover, parent N138, round 22): Jump-robust, inter-quantile idiosyncratic gains earned over a long window lagged further back than existing factors (40- | tried 3, accepted 0, best |IC| 0.0254
      notes: Long-lagged quantile idio momentum stays strong (0.025-0.033) but was short-only, correlated 0.75 with TRIM_IDIO_MOM150_MINUS_TRIM20, or flipped (lag-150 accel).
  N220 (crossover, parent N118, round 22): Jump-robust idiosyncratic winners from a long-lagged window persist most when their recent liquidity is smooth and floor | tried 3, accepted 0, best |IC| 0.0271
      notes: Lagged idio momentum plus DV smoothness reached 0.029 but was correlated (0.77) or crowded in the IDIO_MEDIAN_MOM120 family; the DV-floor version flipped in 2021.
  N221 (explore, parent R, round 23): Return autocorrelation measures price efficiency: stocks whose idiosyncratic returns are negatively autocorrelated are d | tried 3, accepted 0, best |IC| 0.0140
      notes: Idio return autocorrelation flipped and variance ratio was near zero; abs-return clustering was positive but faded in 2021 (0.0140); return-efficiency measures are under the bar.
  N222 (explore, parent R, round 23): Tug of war between overnight and intraday clienteles: when overnight gains are persistently taken back during the sessio | tried 3, accepted 0, best |IC| 0.0060
      notes: Overnight-intraday tug of war flipped or was weak (<= 0.006) and the rank form duplicated ROC0; overnight/intraday clientele split is a dead end.
  N223 (explore, parent R, round 23): Asymmetry of idiosyncratic volatility: stocks whose risk comes mostly from downside moves are feared and underpriced, wh | tried 3, accepted 0, best |IC| 0.0113
      notes: Downside semivariance share flipped; negative idio skew and up/down semivol ratio kept sign but were weak (0.010-0.011); vol asymmetry is just under the bar.
  N224 (explore, parent R, round 23): Timing of price extremes: the recency of a stock's long-window high or low, and of its largest up-day, shows whether att | tried 3, accepted 0, best |IC| 0.0086
      notes: Ages of 120/250d highs, lows and max up-day were weak (<= 0.0086) or flipped in 2021; timing of price extremes carries no stable signal.
  N225 (mutate, parent N210, round 23): Instead of monthly liquidity commonality, short-horizon liquidity provision matters: idiosyncratic moves scaled by volat | tried 3, accepted 0, best |IC| 0.0227
      notes: Vol-scaled and thin-DV 5d idio reversals were strong but -0.91/-0.97 correlated with ROC5; the zscore plus low-DV form was short-only; short reversal is saturated.
  N226 (mutate, parent N138, round 23): Instead of lagged robust momentum, the idiosyncratic volatility term structure matters: stocks whose current idio risk i | tried 3, accepted 0, best |IC| 0.0152
      notes: Idio vol term structure 20/120 was consistent (0.0225/0.0083/0.0149) but short-only; rank and max-move versions were weak; vol term structure only flags losers.
  N227 (mutate, parent N118, round 23): Instead of liquidity smoothness, the persistence of cross-sectional relative strength matters: stocks that hold a steady | tried 3, accepted 1, best |IC| 0.0206
      notes: One accepted: lagged mean RS rank minus RS rank std (0.015/0.025/0.021) with very low turnover; RS rank std alone was weak and RS slope flipped.
  N228 (crossover, parent N210, round 23): Stocks whose monthly trading-value changes track market liquidity and whose liquidity is stable are institutionally held | tried 3, accepted 1, best |IC| 0.0222
      notes: One accepted: DV20-change commonality minus DV std20 plus seasonal idio leg (0.025/0.025/0.013); without the DV-stability leg it was weak, and DVSTAB60 plus seasonal was crowded.
  N229 (crossover, parent N138, round 23): Robust idiosyncratic momentum from a far-lagged window (beyond the existing 20-60 day lags) persists for stocks with sta | tried 3, accepted 0, best |IC| 0.0264
      notes: Far-lagged (lag 80-100) robust idio momentum plus DV stability was strong (0.027-0.029) but all three crowded into the full DVOL_STABILITY60 family; long-window DV std legs must be avoided.
  N230 (crossover, parent N138, round 23): Far-lagged robust idiosyncratic winners that have recently pulled back resume their drift when their short-window liquid | tried 3, accepted 1, best |IC| 0.0245
      notes: One accepted: lag-90 Q50 idio momentum minus 10d Q50 plus 10d DV min/max smoothness (0.028/0.027/0.015, long bp positive all years); DV1 std and DV std10 legs crowded into MOM_250_20 and ROC5 families.
  N231 (explore, parent R, round 24): Crash aversion: stocks whose worst idiosyncratic days are mild (a thin left tail) are safer holdings that institutions a | tried 3, accepted 0, best |IC| 0.0097
      notes: Idio left-tail level (Q05/Q10, worst day over vol) flipped or was weak (best 0.0097); crash aversion alone is not priced, though the Q05 tail worked as a leg in N239.
  N232 (explore, parent R, round 24): Information scarcity: stocks that have many quiet days with tiny idiosyncratic moves receive little news flow, and a cha | tried 3, accepted 0, best |IC| 0.0108
      notes: Quiet idio-day frequency flipped in 2020 and its change was weak (0.0100); the narrow-range version was a RANGE copy; information scarcity is a dead end.
  N233 (explore, parent R, round 24): Anchoring to the yearly high: investors are reluctant to bid stocks through their 52-week high, so stocks near it underr | tried 3, accepted 0, best |IC| 0.0236
      notes: 240d-high proximity reached 0.016-0.035 IC with positive long bp but crowded into the full MOM_250_20 family (corr 0.53-0.59); the high-20 spread was weak; anchoring is absorbed by long momentum.
  N234 (explore, parent R, round 24): Price delay (Hou-Moskowitz): stocks whose returns respond to yesterday's market move are slow to incorporate information | tried 3, accepted 0, best |IC| 0.0103
      notes: Price delay to lagged market moves was consistently negative but weak (<= 0.0103) or flipped in 2021; Hou-Moskowitz delay is a dead end in CSI 300.
  N235 (mutate, parent N210, round 24): Instead of liquidity commonality, intraday candle shadows matter: persistent long lower shadows show buyers absorbing in | tried 3, accepted 0, best |IC| 0.0158
      notes: Lower-minus-upper shadow means flipped; heavy-DV upper shadow had IC 0.02/0.004/0.023 but was short-only; candle shadows only flag losers.
  N236 (mutate, parent N138, round 24): Instead of lagged idiosyncratic momentum, closing pressure matters: stocks that habitually close near the top of their d | tried 3, accepted 0, best |IC| 0.0095
      notes: Close-location value in raw, money-flow and rank forms all flipped sign; closing pressure carries no stable signal.
  N237 (mutate, parent N118, round 24): Instead of liquidity smoothness, the alignment of trading value with price direction over a long window matters: stocks  | tried 3, accepted 0, best |IC| 0.0100
      notes: Long-window return-DV correlations were consistently negative but weak (0.009-0.010) and the lagged zscore form flipped; price-liquidity alignment is under the bar.
  N238 (crossover, parent N210, round 24): Stocks whose monthly trading-value changes track market liquidity and whose short-window liquidity is smooth are institu | tried 3, accepted 0, best |IC| 0.0216
      notes: DV20-change commonality with short DV smoothness or RS legs was 0.016-0.022 but correlated 0.83 with DV20CHG_COMMON_DVSTAB_SEASONAL or crowded into the full DV20CHG family; this combination space is saturated.
  N239 (crossover, parent N138, round 24): Jump-robust idiosyncratic gains from a lagged window that have recently paused persist most when the stock also lacks id | tried 3, accepted 1, best |IC| 0.0290
      notes: One accepted: trimmed lag-50 idio momentum minus 10d pullback plus Q05 left tail (0.028/0.026/0.033); seasonal and rank-return versions were strong but crowded into the ROC20 family.
  N240 (crossover, parent N138, round 24): Far-lagged robust idiosyncratic winners that have recently pulled back resume their drift when their very short-window l | tried 3, accepted 1, best |IC| 0.0250
      notes: One accepted: lag-60 Q60 idio momentum minus 5d trimmed pullback plus DV median/max10 (0.022/0.036/0.017, long bp positive all years); the lag-120 DV min/max5 version correlated 0.77 and the CLV leg was weak.
  N241 (explore, parent R, round 25): Price impact (Amihud illiquidity) dynamics: stocks whose price impact per unit of trading value is falling relative to t | tried 3, accepted 0, best |IC| 0.0130
  N242 (explore, parent R, round 25): Intraday noise versus information: when a stock's daily ranges are wide relative to its close-to-close volatility, intra | tried 3, accepted 0, best |IC| 0.0064
  N243 (explore, parent R, round 25): Liquidity persistence: stocks whose trading value is highly autocorrelated have a stable, habitual investor base (instit | tried 3, accepted 0, best |IC| 0.0159
  N244 (explore, parent R, round 25): Risk stability (vol-of-vol): stocks whose volatility itself is stable are easier to hold for risk-budgeted institutions, | tried 3, accepted 0, best |IC| 0.0143
  N245 (mutate, parent N210, round 25): Instead of liquidity commonality, the trend in a stock's relative risk matters: stocks whose cross-sectional intraday-ra | tried 3, accepted 0, best |IC| 0.0151
  N246 (mutate, parent N138, round 25): Instead of lagged idiosyncratic momentum, the distribution shape of trading activity matters: stocks whose trading value | tried 3, accepted 0, best |IC| 0.0119
  N247 (mutate, parent N118, round 25): Instead of liquidity smoothness, low price impact accumulation matters: when heavy trading value coincides with narrow d | tried 3, accepted 0, best |IC| 0.0142
  N248 (crossover, parent N210, round 25): Stocks whose weekly trading-value changes co-move with market liquidity are held by broad institutional money, and their | tried 3, accepted 0, best |IC| 0.0221
  N249 (crossover, parent N210, round 25): Stocks whose monthly trading-value changes track market liquidity and whose short-window liquidity is evenly distributed | tried 3, accepted 0, best |IC| 0.0140
  N250 (crossover, parent N138, round 25): Jump-robust idiosyncratic gains from a lagged window are most reliable when they were earned on low-attention days and t | tried 3, accepted 0, best |IC| 0.0279

== Over-used sub-formulas (rejected) ==
  ((high - low) / (high + low))
  ((high - low) / close)
  ((high - low) / vwap)
  (delay(close, 20) / delay(close, 250))
  (demean(returns) > 0)
  (open - delay(close, 1))
  (open / delay(close, 1))
  (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20)))
  (returns - demean(returns))
  clip(demean(returns), -0.015, 0.015)
  clip(demean(returns), -0.02, 0.02)
  delta(log(dollar_volume), 1)
  demean(pct_change(dollar_volume, 20))
  log((high / low))
  log((volume + 1))

== Ledger: 750 candidates: unstable 266, weak 246, correlated 50, accepted 47, crowded 45, short_only 40, unoriginal 33, too_complex 13, invalid 5, empty 3, overused 2 ==

== Previous round (25) ==
  [N241] AMIHUD_IMPROVE20_120 = (rank(ts_mean((abs(returns) / (dollar_volume + 1)), 120)) - rank(ts_mean((abs(returns) / (dollar_volume + 1)), 20)))  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [-0.0107, -0.0114, -0.0125]
  [N241] NEG_IDIO_AMIHUD_TSRANK120 = -(ts_rank(ts_mean((abs(demean(returns)) / (dollar_volume + 1)), 10), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0029, -0.0094, -0.0031]
  [N241] AMIHUD_MEDIAN_LEVEL120 = rank(ts_median((abs(returns) / (dollar_volume + 1)), 120))  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [-0.0172, -0.0158, -0.0059]
  [N242] RANGE_TO_RETVOL60 = (ts_mean(((high - low) / (high + low)), 60) / (ts_std(returns, 60) + 0.001))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0032, 0.009, -0.0003]
  [N242] RANGE_RANK_MINUS_VOL_RANK120 = (rank(ts_mean(((high - low) / (high + low)), 120)) - rank(ts_std(returns, 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0012, 0.0186, 0.0019]
  [N242] RANGE_ABSRET_CORR60 = ts_corr(abs(returns), ((high - low) / (high + low)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.004, -0.0089, -0.001]
  [N243] DV_AUTOCORR60 = ts_corr(log(dollar_volume), delay(log(dollar_volume), 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0209, -0.0285, 0.0016]
  [N243] DV_RANK_AUTOCORR5_120 = ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.003, -0.0044, 0.0105]
  [N243] VOL_AUTOCORR_CHANGE20_120 = (ts_corr(volume, delay(volume, 1), 20) - ts_corr(volume, delay(volume, 1), 120))  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [-0.0127, -0.0129, -0.0002]
  [N244] NEG_VOLOFVOL120 = -((ts_std(ts_std(returns, 20), 120) / (ts_mean(ts_std(returns, 20), 120) + 0.001)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0096, 0.0179, -0.0016]
  [N244] NEG_IDIOVOL_RANK_STD120 = -(ts_std(rank(ts_std(demean(returns), 20)), 120))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.0098, 0.0224, 0.0108]
  [N244] NEG_VOLSPIKE_MAX_MEDIAN120 = -((ts_max(ts_std(returns, 10), 120) / (ts_median(ts_std(returns, 10), 120) + 0.001)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0097, 0.0187, -0.0005]
  [N245] NEG_RANGE_RANK_SLOPE60 = -(ts_slope(rank(((high - low) / (high + low))), 60))  -> weak (mean |Rank IC| 0.0132 < 0.015); Rank IC [0.0185, 0.0016, 0.0194]
  [N245] RANGE_RANK_DROP10_120 = (ts_mean(rank(((high - low) / (high + low))), 120) - ts_mean(rank(((high - low) / (high + low))), 10))  -> short_only (top-quintile excess {'v2019': -1.35, 'v2020': -2.4, 'v2021': -0.95} bp/day: no long-side signal); Rank IC [0.0216, 0.0145, 0.0093]; long bp [-1.35, -2.4, -0.95]; turnover 0.032
  [N245] RANGE_RANK_DELTA40_SMOOTH20 = -(delta(ts_mean(rank(((high - low) / (high + low))), 20), 40))  -> weak (mean |Rank IC| 0.0136 < 0.015); Rank IC [0.0173, 0.0033, 0.0203]
  [N246] NEG_DV_SKEW60 = -(ts_skew(dollar_volume, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0095, 0.0249, -0.0002]
  [N246] NEG_RELVOL_SKEW120 = -(ts_skew((volume / (ts_mean(volume, 20) + 1)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0087, 0.0159, -0.0022]
  [N246] DV_TAIL_ASYM60 = -(((ts_quantile(dollar_volume, 60, 0.9) - ts_median(dollar_volume, 60)) / ((ts_median(dollar_volume, 60) - ts_quantile(dollar_volume, 60, 0.1)) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0053, 0.0323, -0.0019]
  [N247] NEG_DV_RANGE_RANKCORR120 = -(ts_corr(rank(dollar_volume), rank(((high - low) / (high + low))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0076, 0.0206, -0.008]
  [N247] DV_MINUS_RANGE_RANK_MEAN60 = ts_mean((rank(dollar_volume) - rank(((high - low) / (high + low)))), 60)  -> weak (mean |Rank IC| 0.0142 < 0.015); Rank IC [0.0179, 0.0117, 0.0129]
  [N247] HEAVY_NARROW_DAY_FREQ60 = ts_mean(((volume > ts_mean(volume, 20)) * (((high - low) / (high + low)) < ts_median(((high - low) / (high + low)), 20))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0021, 0.0077, -0.0063]
  [N248] DV5CHG_COMMON120_Q40LAG70_PULLBACK = ((rank(ts_corr(pct_change(dollar_volume, 5), (pct_change(dollar_volume, 5) - demean(pct_change(dollar_volume, 5))), 120)) + rank(delay(ts_quantile(demean(returns), 100, 0.4), 70))) - rank(ts_quantile(demean(returns), 5, 0.5)))  -> crowded (family Q50_IDIO_MOM120_LAG60_MINUS_Q50_ already has 4 members (corr 0.56 with TRIM15_IDIO100_LAG50_PULLBACK_LE)); Rank IC [0.0216, 0.0177, 0.027]; long bp [0.27, -2.57, 2.77]; turnover 0.115
  [N248] VOL10CHG_COMMON90_TRIM15_LAG80 = (rank(ts_corr(pct_change(volume, 10), (pct_change(volume, 10) - demean(pct_change(volume, 10))), 90)) + rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 120), 80)))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [0.0167, 0.0167, 0.0101]
  [N248] DV20CHG_COMMON_Q10TAIL_Q50LAG100 = ((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(ts_quantile(demean(returns), 120, 0.1))) + rank(delay(ts_quantile(demean(returns), 60, 0.5), 100)))  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [0.0121, 0.0083, 0.0212]
  [N249] DV20CHG_COMMON_DVMED5MAX20_Q10TAIL = ((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank((ts_median(dollar_volume, 5) / (ts_max(dollar_volume, 20) + 1)))) + rank(ts_quantile(demean(returns), 120, 0.1)))  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [0.0047, 0.0026, 0.0144]
  [N249] DV20CHG_COMMON60_DVMIN20_MED60 = (rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 60)) + rank((ts_min(dollar_volume, 20) / (ts_median(dollar_volume, 60) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0003, -0.0103, 0.0018]
  [N249] DV10CHG_COMMON120_DV_IQR20 = (rank(ts_corr(pct_change(dollar_volume, 10), (pct_change(dollar_volume, 10) - demean(pct_change(dollar_volume, 10))), 120)) + rank((ts_quantile(dollar_volume, 20, 0.25) / (ts_quantile(dollar_volume, 20, 0.75) + 1))))  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [0.0228, 0.0094, 0.0098]
  [N250] QUIET_TRIM15_IDIO120_LAG40_PULLBACK = (rank(delay(ts_mean(where((volume < ts_median(volume, 60)), clip(demean(returns), -0.015, 0.015), 0), 120), 40)) - rank(ts_quantile(demean(returns), 10, 0.5)))  -> crowded (family Q50_IDIO_MOM120_LAG60_MINUS_Q50_ already has 4 members (corr 0.64 with TRIM15_IDIO100_LAG50_PULLBACK_LE)); Rank IC [0.0213, 0.0222, 0.0143]; long bp [2.91, 2.31, 1.64]; turnover 0.101
  [N250] Q50_IDIO150_LAG50_PULLBACK_NARROW_IQR = ((rank(delay(ts_quantile(demean(returns), 150, 0.5), 50)) - rank(ts_quantile(demean(returns), 10, 0.5))) + rank((ts_quantile(demean(returns), 120, 0.25) - ts_quantile(demean(returns), 120, 0.75))))  -> short_only (top-quintile excess {'v2019': -0.77, 'v2020': -1.69, 'v2021': 1.47} bp/day: no long-side signal); Rank IC [0.0281, 0.0204, 0.0318]; long bp [-0.77, -1.69, 1.47]; turnover 0.089
  [N250] TRIM12_IDIO90_LAG60_PULLBACK_LOWATTN = ((rank(delay(ts_mean(clip(demean(returns), -0.012, 0.012), 90), 60)) - rank(ts_mean(clip(demean(returns), -0.012, 0.012), 10))) - rank((ts_mean(volume, 10) / (ts_mean(volume, 120) + 1))))  -> crowded (family ROC20 already has 4 members (corr 0.61 with TRIM_IDIO_MOM150_MINUS_TRIM20)); Rank IC [0.0323, 0.0296, 0.0219]; long bp [1.96, 1.94, 1.92]; turnover 0.059

== Your task (round 26) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N210: When a stock's monthly changes in trading value track market-wide liquidity changes, its idiosyncratic winners are being bought through broa | factors: ['(rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(delay(ts_quantile(demean(returns), 60, 0.5), 20)))', '(rank(ts_corr(pct_change(volume, 20), (pct_change(volume, 20) - demean(pct_change(volume, 20))), 120)) + rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 120), 40)))', '((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(abs(demean(pct_change(dollar_volume, 20))))) + rank(delay(ts_quantile(demean(returns), 90, 0.5), 30)))']
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x crossover N118 x N22: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
   - 1 x crossover N138 x N118: [Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is m] x [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l]
   - 1 x crossover N210 x N22: [When a stock's monthly changes in trading value track market-wide liquidity changes, its i] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
   - explore: a new mechanism that no family in the library covers (parent "R").
   - mutate (orthogonal): read the given node's hypothesis and factors, then propose a DIFFERENT market mechanism
     that uses different fields or a different time scale, so that its factors are unlikely to correlate with the
     parent's. Do not re-parameterise the parent.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Look at the family table: full families are closed; under-represented themes (for example volume-price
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
