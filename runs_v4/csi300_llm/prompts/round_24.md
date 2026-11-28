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

== Library: 65 factors in 29 families (family size, representative, stats) ==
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
  [2] Q50_IDIO_MOM120_LAG60_MINUS_Q50_ = ((rank(delay(ts_quantile(demean(returns), 120, 0.5), 60)) - rank(ts_quantile(demean(returns), 10, 0.5))) + rank(ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 60))) | Rank IC [0.0256, 0.0177, 0.0201] | long bp [0.87, -1.05, 1.79] | turnover 0.071
        also: Q50_IDIO_MOM120_LAG90_PULLBACK_D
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
  N191 (explore, parent R, round 20): Price impact (Amihud illiquidity): stocks whose prices move little per unit of trading value are deep, institutionally h | tried 3, accepted 0, best |IC| 0.0143
      notes: Amihud price impact was positive in 2019-2020 but faded in 2021 (best 0.0143); impact level and improvement both under the bar, so illiquidity is weakly priced in CSI 300.
  N192 (explore, parent R, round 20): Flow persistence: when a stock's trading value is persistent day to day and week to week, its order flow comes from slow | tried 3, accepted 0, best |IC| 0.0159
      notes: Day-to-day and weekly DV autocorrelation were negative in 2019-2020 and flipped in 2021; rank persistence was weak (0.0114); flow persistence is unstable.
  N193 (explore, parent R, round 20): Opening location within the daily range: stocks that habitually open near the day's low and then trade up face persisten | tried 3, accepted 0, best |IC| 0.0119
      notes: Opening location in the daily range flipped sign or was weak (<= 0.0119); open-location structure is a dead end.
  N194 (explore, parent R, round 20): Down-market resilience: stocks that hold up on days when the index falls are owned by conviction holders and have hidden | tried 3, accepted 0, best |IC| 0.0076
      notes: Down-market idio resilience flipped in all three forms (|IC| <= 0.015); conditional down-market performance carries no stable signal.
  N195 (mutate, parent N138, round 20): Instead of long-horizon robust idio momentum, event-driven gap drift matters: overnight gaps on heavy trading days are i | tried 3, accepted 0, best |IC| 0.0107
      notes: Gaps on heavy-DV days were near zero or flipped (best 0.0107, faded in 2021); event-gap drift is not priced.
  N196 (mutate, parent N118, round 20): Instead of liquidity smoothness, the share of intraday churn that does not become close-to-close movement matters: high  | tried 3, accepted 0, best |IC| 0.0068
      notes: Range-minus-move churn and noise ratios flipped every year; intraday churn that does not become close-to-close movement is noise.
  N197 (mutate, parent N128, round 20): Instead of jump-robust return levels, the stability of a stock's volatility regime matters: stocks whose risk level is s | tried 3, accepted 0, best |IC| 0.0097
      notes: Vol-of-vol and idio abs-return CV were weak or flipped (best 0.0097); volatility-regime stability adds nothing.
  N198 (crossover, parent N118, round 20): Robust idiosyncratic winners persist most when their liquidity is both smooth over short windows and its level moves wit | tried 3, accepted 0, best |IC| 0.0219
      notes: Idio momentum plus DV level commonality was stable but weak (0.012); adding DV smoothness made it strong (0.024-0.028) but crowded into the full IDIO_MEDIAN_MOM120 family.
  N199 (crossover, parent N138, round 20): Long, lagged robust idiosyncratic winners that have pulled back over the last two weeks resume their drift when their li | tried 3, accepted 1, best |IC| 0.0236
      notes: One accepted: lagged Q50 idio momentum minus 10d Q50 plus DV commonality (0.026/0.018/0.020) though long bp is thin; trimmed lag-100 version flipped in 2021 and the DV10 commonality version was short-only.
  N200 (crossover, parent N22, round 20): Stable, predictable liquidity whose fluctuations are driven by market-wide rather than firm-specific flows marks institu | tried 3, accepted 0, best |IC| 0.0206
      notes: DV commonality combined with DV smoothness or idio DV change std gave consistent IC (0.013-0.020) but short-only; liquidity stability alone picks losers to avoid, not winners.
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
  N222 (explore, parent R, round 23): Tug of war between overnight and intraday clienteles: when overnight gains are persistently taken back during the sessio | tried 3, accepted 0, best |IC| 0.0060
  N223 (explore, parent R, round 23): Asymmetry of idiosyncratic volatility: stocks whose risk comes mostly from downside moves are feared and underpriced, wh | tried 3, accepted 0, best |IC| 0.0113
  N224 (explore, parent R, round 23): Timing of price extremes: the recency of a stock's long-window high or low, and of its largest up-day, shows whether att | tried 3, accepted 0, best |IC| 0.0086
  N225 (mutate, parent N210, round 23): Instead of monthly liquidity commonality, short-horizon liquidity provision matters: idiosyncratic moves scaled by volat | tried 3, accepted 0, best |IC| 0.0227
  N226 (mutate, parent N138, round 23): Instead of lagged robust momentum, the idiosyncratic volatility term structure matters: stocks whose current idio risk i | tried 3, accepted 0, best |IC| 0.0152
  N227 (mutate, parent N118, round 23): Instead of liquidity smoothness, the persistence of cross-sectional relative strength matters: stocks that hold a steady | tried 3, accepted 1, best |IC| 0.0206
  N228 (crossover, parent N210, round 23): Stocks whose monthly trading-value changes track market liquidity and whose liquidity is stable are institutionally held | tried 3, accepted 1, best |IC| 0.0222
  N229 (crossover, parent N138, round 23): Robust idiosyncratic momentum from a far-lagged window (beyond the existing 20-60 day lags) persists for stocks with sta | tried 3, accepted 0, best |IC| 0.0264
  N230 (crossover, parent N138, round 23): Far-lagged robust idiosyncratic winners that have recently pulled back resume their drift when their short-window liquid | tried 3, accepted 1, best |IC| 0.0245

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((high - low) / vwap)
  ((open - delay(close, 1)) / delay(close, 1))
  (1.5 * ts_mean(volume, 20))
  (delay(close, 20) / delay(close, 250))
  (demean(returns) > 0)
  (open - delay(close, 1))
  (open / delay(close, 1))
  (returns - demean(returns))
  clip(demean(returns), -0.02, 0.02)
  delta(log(dollar_volume), 1)
  log((close / open))
  log((high / low))
  log((volume + 1))
  ts_sum(demean(returns), 120)

== Ledger: 690 candidates: unstable 242, weak 227, correlated 48, accepted 45, short_only 37, crowded 36, unoriginal 32, too_complex 13, invalid 5, empty 3, overused 2 ==

== Previous round (23) ==
  [N221] NEG_IDIO_AUTOCORR120 = -(ts_corr(demean(returns), delay(demean(returns), 1), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0044, 0.0087, -0.0035]
  [N221] VARIANCE_RATIO5_60 = (ts_std(ts_sum(demean(returns), 5), 60) / ((ts_std(demean(returns), 60) * 2.236) + 0.0001))  -> weak (mean |Rank IC| 0.0038 < 0.015); Rank IC [0.0037, 0.0012, 0.0065]
  [N221] NEG_ABSRET_CLUSTER120 = -(ts_corr(abs(demean(returns)), delay(abs(demean(returns)), 1), 120))  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [0.0149, 0.0246, 0.0026]
  [N222] NEG_ON_ID_CORR120 = -(ts_corr((log(open) - log(delay(close, 1))), (log(close) - log(open)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0076, 0.0002, 0.0013]
  [N222] ID_MINUS_ON_RANK_MEAN60 = ts_mean((rank(((close - open) / open)) - rank((log(open) - log(delay(close, 1))))), 60)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N222] NEG_GAPUP_FREQ60 = -(ts_mean(sign((log(open) - log(delay(close, 1)))), 60))  -> weak (mean |Rank IC| 0.0060 < 0.015); Rank IC [-0.0123, -0.0041, -0.0016]
  [N223] DOWN_SEMIVAR_SHARE120 = (ts_sum(where((demean(returns) < 0), (demean(returns) * demean(returns)), 0), 120) / (ts_sum((demean(returns) * demean(returns)), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0112, -0.0, 0.0073]
  [N223] NEG_IDIO_SKEW120 = -(ts_skew(demean(returns), 120))  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [0.0135, 0.0143, 0.0034]
  [N223] NEG_UP_DOWN_SEMIVOL_RATIO60 = -((ts_std(max(demean(returns), 0), 60) / (ts_std(min(demean(returns), 0), 60) + 0.0001)))  -> weak (mean |Rank IC| 0.0113 < 0.015); Rank IC [0.0169, 0.005, 0.012]
  [N224] HIGH_MINUS_LOW_AGE120 = (ts_argmax(close, 120) - ts_argmin(close, 120))  -> weak (mean |Rank IC| 0.0077 < 0.015); Rank IC [0.0028, 0.0179, 0.0024]
  [N224] MAXRET_AGE120 = ts_argmax(demean(returns), 120)  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [-0.0116, -0.0035, -0.0108]
  [N224] HIGH_AGE250 = ts_argmax(close, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0119, 0.0187, -0.0068]
  [N225] NEG_VOLSCALED_IDIO_RET5 = -((ts_sum(demean(returns), 5) / (ts_std(demean(returns), 60) + 0.001)))  -> correlated (rank correlation -0.97 with ROC5); Rank IC [0.0198, 0.0211, 0.0271]; long bp [-0.64, -0.64, 3.28]; turnover 0.241
  [N225] NEG_THIN_DV_IDIO_RET5 = -(ts_sum((demean(returns) * (ts_mean(dollar_volume, 60) / (dollar_volume + 1))), 5))  -> correlated (rank correlation -0.91 with ROC5); Rank IC [0.0179, 0.0179, 0.0244]; long bp [0.45, 1.29, 1.91]; turnover 0.259
  [N225] NEG_IDIO_RET10_ZSCORE_LOWDV = (rank(-(ts_zscore(close, 10))) + rank((ts_mean(dollar_volume, 60) / (ts_mean(dollar_volume, 10) + 1))))  -> short_only (top-quintile excess {'v2019': 0.0, 'v2020': -1.47, 'v2021': -1.54} bp/day: no long-side signal); Rank IC [0.0218, 0.0191, 0.0203]; long bp [0.0, -1.47, -1.54]; turnover 0.129
  [N226] NEG_IDIOVOL_TERM20_120 = -((ts_std(demean(returns), 20) / (ts_std(demean(returns), 120) + 0.0001)))  -> short_only (top-quintile excess {'v2019': 0.37, 'v2020': -6.09, 'v2021': 0.68} bp/day: no long-side signal); Rank IC [0.0225, 0.0083, 0.0149]; long bp [0.37, -6.09, 0.68]; turnover 0.038
  [N226] NEG_IDIOVOL_RANK_TERM10_120 = -((rank(ts_std(demean(returns), 10)) - rank(ts_std(demean(returns), 120))))  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [0.016, 0.0067, 0.003]
  [N226] NEG_MAXMOVE_TERM20_120 = -((ts_max(abs(demean(returns)), 20) / (ts_mean(abs(demean(returns)), 120) + 0.0001)))  -> weak (mean |Rank IC| 0.0133 < 0.015); Rank IC [0.0196, 0.0087, 0.0115]
  [N227] NEG_RS_RANK_STD120 = -(ts_std(rank(ts_sum(returns, 20)), 120))  -> weak (mean |Rank IC| 0.0080 < 0.015); Rank IC [0.0103, 0.0011, 0.0127]
  [N227] RS_RANK_SLOPE60_LAG10 = delay(ts_slope(rank(ts_sum(returns, 20)), 60), 10)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0114, 0.0016, -0.0189]
  [N227] RS_RANK_MEAN120_MINUS_STD = (rank(delay(ts_mean(rank(ts_sum(returns, 20)), 100), 20)) - rank(ts_std(rank(ts_sum(returns, 20)), 120)))  -> accepted; Rank IC [0.0152, 0.0253, 0.0214]; long bp [0.37, 4.14, -2.84]; turnover 0.001
  [N228] DV20CHG_COMMON120_PLUS_SEASONAL_IDIO = (rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(delay(ts_sum(demean(returns), 20), 228)))  -> weak (mean |Rank IC| 0.0121 < 0.015); Rank IC [0.0136, 0.0109, 0.0119]
  [N228] DVSTAB60_PLUS_SEASONAL_IDIO = (rank(-(ts_std(log(dollar_volume), 60))) + rank(delay(ts_sum(demean(returns), 20), 228)))  -> crowded (family DVOL_STABILITY60 already has 4 members (corr 0.66 with DVOL_STABILITY60)); Rank IC [0.0229, 0.034, 0.0096]; long bp [3.13, 10.91, 4.59]; turnover 0.034
  [N228] DV20CHG_COMMON_DVSTAB_SEASONAL = ((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(ts_std(log(dollar_volume), 20))) + rank(delay(ts_sum(demean(returns), 20), 228)))  -> accepted; Rank IC [0.0251, 0.0249, 0.013]; long bp [4.12, 3.68, -1.53]; turnover 0.04
  [N229] Q50_IDIO_MOM100_LAG100_MINUS_DVSTD120 = (rank(delay(ts_quantile(demean(returns), 100, 0.5), 100)) - rank(ts_std(log(dollar_volume), 120)))  -> crowded (family DVOL_STABILITY60 already has 4 members (corr 0.70 with DVOL_CV120)); Rank IC [0.0289, 0.0311, 0.0098]; long bp [2.97, 3.74, 0.14]; turnover 0.011
  [N229] TRIM15_IDIO_MOM120_LAG80_PLUS_DVMINMAX = (rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 120), 80)) + rank((ts_min(dollar_volume, 60) / (ts_max(dollar_volume, 60) + 1))))  -> crowded (family DVOL_STABILITY60 already has 4 members (corr 0.69 with DVOL_STABILITY60)); Rank IC [0.0272, 0.0354, 0.0066]; long bp [3.32, 8.98, 0.55]; turnover 0.012
  [N229] Q50_IDIO_LAG100_PLUS_SEASONAL_MINUS_DVSTD = ((rank(delay(ts_quantile(demean(returns), 100, 0.5), 100)) + rank(delay(ts_sum(demean(returns), 20), 228))) - rank(ts_std(log(dollar_volume), 60)))  -> crowded (family DVOL_STABILITY60 already has 4 members (corr 0.61 with DVOL_STABILITY60)); Rank IC [0.0292, 0.038, 0.0121]; long bp [3.88, 9.49, 1.23]; turnover 0.024
  [N230] Q50_IDIO_MOM120_LAG90_PULLBACK_DVSMOOTH = ((rank(delay(ts_quantile(demean(returns), 120, 0.5), 90)) - rank(ts_quantile(demean(returns), 10, 0.5))) + rank((ts_min(dollar_volume, 10) / (ts_max(dollar_volume, 10) + 1))))  -> accepted; Rank IC [0.0283, 0.0271, 0.0152]; long bp [2.7, 4.66, 2.92]; turnover 0.114
  [N230] TRIM10_IDIO_MOM100_LAG120_MINUS_DV1STD20 = (rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 100), 120)) - rank(ts_std(pct_change(dollar_volume, 1), 20)))  -> crowded (family MOM_250_20 already has 4 members (corr 0.52 with MOM_MINUS_SPIKE_FREQ)); Rank IC [0.0266, 0.0196, 0.0052]; long bp [1.59, 4.19, 0.74]; turnover 0.034
  [N230] Q50_IDIO_LAG180_MINUS_TRIM10_MINUS_DVSTD10 = ((rank(delay(ts_quantile(demean(returns), 60, 0.5), 180)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 10))) - rank(ts_std(log(dollar_volume), 10)))  -> crowded (family ROC5 already has 6 members (corr -0.52 with ROC10)); Rank IC [0.0296, 0.0288, 0.0151]; long bp [-0.13, 5.5, 3.42]; turnover 0.099

== Your task (round 24) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N210: When a stock's monthly changes in trading value track market-wide liquidity changes, its idiosyncratic winners are being bought through broa | factors: ['(rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(delay(ts_quantile(demean(returns), 60, 0.5), 20)))', '(rank(ts_corr(pct_change(volume, 20), (pct_change(volume, 20) - demean(pct_change(volume, 20))), 120)) + rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 120), 40)))', '((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(abs(demean(pct_change(dollar_volume, 20))))) + rank(delay(ts_quantile(demean(returns), 90, 0.5), 30)))']
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x crossover N210 x N22: [When a stock's monthly changes in trading value track market-wide liquidity changes, its i] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
   - 1 x crossover N138 x N128: [Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is m] x [Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built wi]
   - 1 x crossover N138 x N118: [Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is m] x [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l]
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
