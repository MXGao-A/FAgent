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
  N201 (explore, parent R, round 21): Information discreteness (frog-in-the-pan): past performance built from many small same-direction days is underreacted t | tried 3, accepted 0, best |IC| 0.0087
      notes: Information discreteness flipped sign or was weak (best 0.0087), and the idio version hit the over-used ts_sum(demean(returns),120); frog-in-the-pan is not priced in CSI 300.
  N202 (explore, parent R, round 21): Lottery demand: stocks with recent extreme idiosyncratic up-days relative to their normal volatility are overbought by r | tried 3, accepted 0, best |IC| 0.0155
      notes: Idio max-to-vol lottery measure had consistent IC (0.020/0.012/0.015) but was short-only; the rank and tail-asymmetry versions flipped or were weak, so lottery demand only identifies losers.
  N203 (explore, parent R, round 21): Long-horizon abnormal turnover: stocks whose trading value has risen strongly relative to their own yearly norm are atte | tried 3, accepted 0, best |IC| 0.0103
      notes: Long-horizon abnormal DV (20/250, trend, ts_rank) was weak or flipped, and one exceeded the 252-day look-back; abnormal turnover levels carry little stable signal.
  N204 (explore, parent R, round 21): Coskewness: stocks whose returns rise with large market moves of either sign (positive coskewness) are hedges investors  | tried 3, accepted 0, best |IC| 0.0017
      notes: Coskewness via correlation or covariance with squared or absolute market moves flipped sign (|IC| <= 0.01); one form too deep; coskewness is a dead end.
  N205 (mutate, parent N138, round 21): Instead of long lagged idio momentum, short-horizon liquidity-provision reversal matters: idiosyncratic price moves made | tried 3, accepted 0, best |IC| 0.0135
      notes: Thin-volume idio reversal and volume-scaled idio returns were consistent but weak (0.007-0.0135); short-horizon liquidity-provision reversal is just under the bar.
  N206 (mutate, parent N118, round 21): Instead of liquidity smoothness, the direction of trading value matters: when a stock's trading value concentrates on id | tried 3, accepted 0, best |IC| 0.0077
      notes: Direction of trading value on idio up/down days flipped or was weak (<= 0.0077); signed DV flow adds nothing.
  N207 (mutate, parent N128, round 21): Instead of robust return levels, the timing of price discovery matters: stocks whose volatility comes mostly during trad | tried 3, accepted 0, best |IC| 0.0009
      notes: Intraday-versus-overnight vol split was structurally identical to ROC0 or flipped; timing of price discovery carries no signal.
  N208 (crossover, parent N22, round 21): Institutional ownership shows up as trading value that both co-moves with market-wide liquidity over long windows and is | tried 3, accepted 0, best |IC| 0.0147
      notes: DV commonality combined with spike frequency or DV rank range kept the right sign but was weak (0.007-0.0147); commonality needs a momentum leg to clear the bar.
  N209 (crossover, parent N118, round 21): Robust idiosyncratic winners keep drifting when their volume co-moves with market volume, because the gains were earned  | tried 3, accepted 1, best |IC| 0.0166
      notes: One accepted: Q60 idio momentum lag 40 plus 60d volume commonality (0.022/0.022/0.006), thin long bp; the product form flipped and the triple combo was too deep.
  N210 (crossover, parent N27, round 21): When a stock's monthly changes in trading value track market-wide liquidity changes, its idiosyncratic winners are being | tried 3, accepted 3, best |IC| 0.0196
      notes: All three accepted (0.019-0.022 mean IC) and now fill their family; the DV20-change commonality plus robust lagged idio momentum combination is saturated.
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
  N232 (explore, parent R, round 24): Information scarcity: stocks that have many quiet days with tiny idiosyncratic moves receive little news flow, and a cha | tried 3, accepted 0, best |IC| 0.0108
  N233 (explore, parent R, round 24): Anchoring to the yearly high: investors are reluctant to bid stocks through their 52-week high, so stocks near it underr | tried 3, accepted 0, best |IC| 0.0236
  N234 (explore, parent R, round 24): Price delay (Hou-Moskowitz): stocks whose returns respond to yesterday's market move are slow to incorporate information | tried 3, accepted 0, best |IC| 0.0103
  N235 (mutate, parent N210, round 24): Instead of liquidity commonality, intraday candle shadows matter: persistent long lower shadows show buyers absorbing in | tried 3, accepted 0, best |IC| 0.0158
  N236 (mutate, parent N138, round 24): Instead of lagged idiosyncratic momentum, closing pressure matters: stocks that habitually close near the top of their d | tried 3, accepted 0, best |IC| 0.0095
  N237 (mutate, parent N118, round 24): Instead of liquidity smoothness, the alignment of trading value with price direction over a long window matters: stocks  | tried 3, accepted 0, best |IC| 0.0100
  N238 (crossover, parent N210, round 24): Stocks whose monthly trading-value changes track market liquidity and whose short-window liquidity is smooth are institu | tried 3, accepted 0, best |IC| 0.0216
  N239 (crossover, parent N138, round 24): Jump-robust idiosyncratic gains from a lagged window that have recently paused persist most when the stock also lacks id | tried 3, accepted 1, best |IC| 0.0290
  N240 (crossover, parent N138, round 24): Far-lagged robust idiosyncratic winners that have recently pulled back resume their drift when their very short-window l | tried 3, accepted 1, best |IC| 0.0250

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((high - low) / vwap)
  (1.5 * ts_mean(volume, 20))
  (delay(close, 20) / delay(close, 250))
  (demean(returns) > 0)
  (open - delay(close, 1))
  (open / delay(close, 1))
  (returns - demean(returns))
  clip(demean(returns), -0.02, 0.02)
  delta(log(dollar_volume), 1)
  log((high / low))
  log((volume + 1))
  ts_std(demean(returns), 120)
  ts_sum(demean(returns), 120)
  ts_sum(demean(returns), 20)

== Ledger: 720 candidates: unstable 252, weak 235, correlated 50, accepted 47, crowded 42, short_only 38, unoriginal 33, too_complex 13, invalid 5, empty 3, overused 2 ==

== Previous round (24) ==
  [N231] IDIO_LEFT_TAIL_Q05_120 = ts_quantile(demean(returns), 120, 0.05)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0072, -0.0006, 0.0216]
  [N231] WORST_IDIO_DAY_RELVOL = (ts_min(demean(returns), 60) / (ts_std(demean(returns), 120) + 0.001))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0029, 0.0047, -0.0025]
  [N231] IDIO_Q10_60_LAG20 = delay(ts_quantile(demean(returns), 60, 0.1), 20)  -> weak (mean |Rank IC| 0.0097 < 0.015); Rank IC [0.0084, 0.0028, 0.0179]
  [N232] QUIET_IDIO_DAY_FREQ60 = ts_mean((abs(demean(returns)) < 0.005), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0131, -0.0021, 0.0214]
  [N232] QUIET_FREQ_CHANGE20_120 = (ts_mean((abs(demean(returns)) < 0.005), 20) - ts_mean((abs(demean(returns)) < 0.005), 120))  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [0.0149, 0.0043, 0.0107]
  [N232] NARROW_RANGE_DAY_FREQ120 = ts_mean((((high - low) / open) < (0.5 * ts_mean(((high - low) / open), 60))), 120)  -> unoriginal (structural similarity 1.00 with RANGE)
  [N233] HIGH240_PROXIMITY_SMOOTH10 = ts_mean((close / ts_max(high, 240)), 10)  -> crowded (family MOM_250_20 already has 4 members (corr 0.59 with MOM_250_20)); Rank IC [0.0111, 0.0279, 0.0084]; long bp [2.13, 9.11, -0.85]; turnover 0.001
  [N233] HIGH240_MINUS_HIGH20_PROX = (rank((close / ts_max(high, 240))) - rank((close / ts_max(high, 20))))  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [0.0095, 0.0144, 0.0022]
  [N233] BASE_TO_HIGH240_PLUS_SEASONAL = (rank((ts_min(close, 20) / ts_max(close, 240))) + rank(delay(ts_sum(demean(returns), 20), 228)))  -> crowded (family MOM_250_20 already has 4 members (corr 0.53 with MOM_250_20)); Rank IC [0.0163, 0.0347, 0.0198]; long bp [1.54, 11.14, 2.79]; turnover 0.041
  [N234] IDIO_LAGMKT_CORR120 = ts_corr(demean(returns), (delay(returns, 1) - delay(demean(returns), 1)), 120)  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC [-0.0207, -0.0055, -0.0046]
  [N234] LAGMKT2_CORR120 = ts_corr(returns, ((delay(returns, 1) - delay(demean(returns), 1)) + (delay(returns, 2) - delay(demean(returns), 2))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0199, -0.0093, 0.0063]
  [N234] RANKRET_LAGMKT_CORR60 = ts_corr(rank(returns), (delay(returns, 1) - delay(demean(returns), 1)), 60)  -> weak (mean |Rank IC| 0.0065 < 0.015); Rank IC [-0.0113, -0.0043, -0.0038]
  [N235] LOWER_MINUS_UPPER_SHADOW60 = ts_mean((((min(open, close) - low) - (high - max(open, close))) / open), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0082, 0.0078, -0.0012]
  [N235] SHADOW_RANK_DIFF120 = ts_mean((rank(((min(open, close) - low) / open)) - rank(((high - max(open, close)) / open))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0065, 0.0005, -0.0095]
  [N235] NEG_UPPER_SHADOW_HEAVYDV60 = -(ts_mean(where((dollar_volume > ts_mean(dollar_volume, 20)), ((high - max(open, close)) / open), 0), 60))  -> short_only (top-quintile excess {'v2019': -2.35, 'v2020': -8.88, 'v2021': 1.93} bp/day: no long-side signal); Rank IC [0.02, 0.0039, 0.0234]; long bp [-2.35, -8.88, 1.93]; turnover 0.006
  [N236] CLV_IDIO_MEAN60 = ts_mean(demean(((close - low) / ((high - low) + 0.0001))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0059, 0.0138, -0.0089]
  [N236] MONEY_FLOW_CLV40 = (ts_sum(((((close - low) - (high - close)) / ((high - low) + 0.0001)) * dollar_volume), 40) / (ts_sum(dollar_volume, 40) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0119, 0.0001, -0.0167]
  [N236] CLV_RANK_MEAN120_LAG10 = delay(ts_mean(rank(((close - low) / ((high - low) + 0.0001))), 120), 10)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0004, 0.0197, 0.0013]
  [N237] RET_DV_RANKCORR120 = ts_corr(rank(returns), rank(dollar_volume), 120)  -> weak (mean |Rank IC| 0.0089 < 0.015); Rank IC [-0.0176, -0.0035, -0.0057]
  [N237] IDIO_RET_DVLEVEL_CORR120 = ts_corr(demean(returns), demean(log(dollar_volume)), 120)  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [-0.0191, -0.0045, -0.0064]
  [N237] RET_DVZ_RANKCORR120_LAG20 = delay(ts_corr(rank(returns), rank(ts_zscore(dollar_volume, 20)), 120), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0127, -0.0029, 0.0071]
  [N238] DV20CHG_COMMON_DVMINMAX10_SEASONAL = ((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank((ts_min(dollar_volume, 10) / (ts_max(dollar_volume, 10) + 1)))) + rank(delay(ts_sum(demean(returns), 20), 228)))  -> correlated (rank correlation 0.83 with DV20CHG_COMMON_DVSTAB_SEASONAL); Rank IC [0.0152, 0.0201, 0.0122]; long bp [1.0, 2.77, -0.64]; turnover 0.075
  [N238] DV20CHG_COMMON_MINUS_DV5STD_RSMEAN = ((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(ts_std(pct_change(dollar_volume, 5), 60))) + rank(delay(ts_mean(rank(ts_sum(returns, 20)), 100), 20)))  -> crowded (family DV20CHG_COMMON_MINUS_IDIO_DV20CH already has 4 members (corr 0.68 with VOL20CHG_COMMON120_PLUS_TRIM_IDI)); Rank IC [0.0219, 0.0266, 0.0163]; long bp [-0.08, 5.29, -0.64]; turnover 0.006
  [N238] DV10CHG_COMMON90_MINUS_DVSTD10_Q50LAG60 = ((rank(ts_corr(pct_change(dollar_volume, 10), (pct_change(dollar_volume, 10) - demean(pct_change(dollar_volume, 10))), 90)) - rank(ts_std(log(dollar_volume), 10))) + rank(delay(ts_quantile(demean(returns), 60, 0.5), 60)))  -> crowded (family DV20CHG_COMMON_MINUS_IDIO_DV20CH already has 4 members (corr 0.53 with DV20CHG_COMMON_MINUS_IDIO_DV20CH)); Rank IC [0.0174, 0.0265, 0.0159]; long bp [-0.46, 1.69, -1.08]; turnover 0.049
  [N239] Q50_IDIO120_LAG60_PULLBACK_SEASONAL = ((rank(delay(ts_quantile(demean(returns), 120, 0.5), 60)) - rank(ts_quantile(demean(returns), 20, 0.5))) + rank(delay(ts_sum(demean(returns), 20), 228)))  -> crowded (family ROC20 already has 4 members (corr 0.58 with TRIM_IDIO_MOM150_MINUS_TRIM20)); Rank IC [0.0261, 0.0295, 0.0158]; long bp [3.62, 8.59, 6.28]; turnover 0.063
  [N239] RANKRET_MEDIAN120_LAG30_MINUS_MEAN10 = (rank(delay(ts_median(rank(returns), 120), 30)) - rank(ts_mean(rank(returns), 10)))  -> crowded (family ROC20 already has 4 members (corr 0.67 with TRIM_IDIO_MOM150_MINUS_TRIM20)); Rank IC [0.0305, 0.0321, 0.0212]; long bp [3.78, 4.67, 2.47]; turnover 0.09
  [N239] TRIM15_IDIO100_LAG50_PULLBACK_LEFTTAIL = ((rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 100), 50)) - rank(ts_quantile(demean(returns), 10, 0.5))) + rank(ts_quantile(demean(returns), 120, 0.05)))  -> accepted; Rank IC [0.0277, 0.026, 0.0332]; long bp [-0.23, -0.14, 3.85]; turnover 0.091
  [N240] Q50_IDIO90_LAG120_PULLBACK_DVMINMAX5 = ((rank(delay(ts_quantile(demean(returns), 90, 0.5), 120)) - rank(ts_quantile(demean(returns), 10, 0.5))) + rank((ts_min(dollar_volume, 5) / (ts_max(dollar_volume, 5) + 1))))  -> correlated (rank correlation 0.77 with Q50_IDIO_MOM120_LAG90_PULLBACK_D); Rank IC [0.0247, 0.0155, 0.0181]; long bp [0.67, 1.54, 4.06]; turnover 0.177
  [N240] Q60_IDIO60_LAG60_MINUS_TRIM5_DVMEDMAX10 = ((rank(delay(ts_quantile(demean(returns), 60, 0.6), 60)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 5))) + rank((ts_median(dollar_volume, 10) / (ts_max(dollar_volume, 10) + 1))))  -> accepted; Rank IC [0.0218, 0.0359, 0.0172]; long bp [3.53, 6.35, 1.24]; turnover 0.149
  [N240] Q50_IDIO120_LAG90_PULLBACK_CLV20 = ((rank(delay(ts_quantile(demean(returns), 120, 0.5), 90)) - rank(ts_quantile(demean(returns), 10, 0.5))) + rank(ts_mean(((close - low) / ((high - low) + 0.0001)), 20)))  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [0.0167, 0.0182, 0.0071]

== Your task (round 25) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N210: When a stock's monthly changes in trading value track market-wide liquidity changes, its idiosyncratic winners are being bought through broa | factors: ['(rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(delay(ts_quantile(demean(returns), 60, 0.5), 20)))', '(rank(ts_corr(pct_change(volume, 20), (pct_change(volume, 20) - demean(pct_change(volume, 20))), 120)) + rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 120), 40)))', '((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(abs(demean(pct_change(dollar_volume, 20))))) + rank(delay(ts_quantile(demean(returns), 90, 0.5), 30)))']
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x crossover N210 x N138: [When a stock's monthly changes in trading value track market-wide liquidity changes, its i] x [Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is m]
   - 1 x crossover N210 x N118: [When a stock's monthly changes in trading value track market-wide liquidity changes, its i] x [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l]
   - 1 x crossover N138 x N128: [Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is m] x [Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built wi]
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
