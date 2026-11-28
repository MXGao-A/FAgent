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

== Library: 56 factors in 24 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N131 (explore, parent R, round 14): Persistent closing strength - where the close sits within the daily high-low range averaged over months - reveals sustai | tried 3, accepted 0, best |IC| 0.0097
      notes: Close-location-value averages (mean, rank median, decay) all flipped sign, positive only in 2020; persistent closing strength within the daily range is not a stable signal.
  N132 (explore, parent R, round 14): Long-horizon growth in a stock's trading activity relative to its own yearly norm marks rising institutional interest an | tried 3, accepted 0, best |IC| 0.0064
      notes: Long-horizon dollar-volume growth (60/250 ratio, rank slope, YoY median) was weak (<=0.0064) or flipped; growth in trading activity carries no signal.
  N133 (explore, parent R, round 14): How a stock trades after a weak opening reveals support: stocks that recover intraday after gapping down have patient bu | tried 3, accepted 0, best |IC| 0.0100
      notes: Intraday recovery after weak/strong opens was weak (best 0.0100) or flipped in 2020; open-conditioned intraday behaviour is a dead end.
  N134 (explore, parent R, round 14): Idiosyncratic performance on market-down days measures defensive institutional support; stocks that outperform when the  | tried 3, accepted 0, best |IC| 0.0037
      notes: Idiosyncratic performance on market-down days flipped sign in every form (|IC| <= 0.0085); defensive support on down days is not priced.
  N135 (mutate, parent N118, round 14): Instead of return levels plus liquidity smoothness, the volatility term structure matters: stocks whose current volatili | tried 3, accepted 0, best |IC| 0.0152
      notes: Volatility term-structure compression had decent IC (0.015-0.020) but was short-only every year; low recent-vs-long vol flags losers to avoid, not winners.
  N136 (mutate, parent N128, round 14): Instead of firm-specific return levels, the intraday shadow structure matters: long lower shadows show buyers defending  | tried 3, accepted 0, best |IC| 0.0076
      notes: Lower/upper shadow structure flipped sign in all three forms (<=0.0076 mean); intraday shadow support is noise.
  N137 (mutate, parent N22, round 14): Instead of the stability of trading activity, the asymmetry of large price jumps matters: stocks with more large up-jump | tried 3, accepted 0, best |IC| 0.0069
      notes: Large up- vs down-jump counts were unstable or weak (<=0.0069), raw and idiosyncratic alike; jump asymmetry is a dead end.
  N138 (crossover, parent N128, round 14): Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock ha | tried 3, accepted 2, best |IC| 0.0277
      notes: Two accepted: lagged 150d trimmed idio momentum minus 20d trimmed (0.033/0.027/0.014, positive long bp all years) and Q50 200d minus Q50 40d (positive long bp all years); Q75 minus idio std was strong but crowded in the QUIET_MOM family.
  N139 (crossover, parent N118, round 14): Robust idiosyncratic momentum persists most when liquidity has no droughts over a long window and intraday volatility is | tried 3, accepted 0, best |IC| 0.0292
      notes: Adding liquidity-drought floor or range std to robust idio momentum gave good IC (up to 0.029) but short-only long side; the DV-range-corr version was crowded into IDIO_MEDIAN_MOM120 family.
  N140 (crossover, parent N118, round 14): Robust idiosyncratic momentum persists most for stocks whose returns and liquidity are driven by their own information r | tried 3, accepted 0, best |IC| 0.0081
      notes: Adding own-information shares (corr of raw with idio returns, range, dollar volume levels) to idio momentum flipped sign; return/level idio-share is a harmful ingredient.
  N141 (explore, parent R, round 15): Within CSI 300, the most liquid, largest-traded names attract persistent institutional and northbound inflows (core-asse | tried 3, accepted 0, best |IC| 0.0157
      notes: Liquidity level (median DV, mean DV rank) flipped sign in 2021 and the liquidity-minus-volatility version was short-only every year; being a core liquid name is not a stable long-side premium.
  N142 (explore, parent R, round 15): The ratio of close-to-close volatility to intraday range volatility separates information-driven price moves (closes tra | tried 3, accepted 0, best |IC| 0.0070
      notes: Close-to-close vs intraday-range volatility ratios flipped sign in all three forms (|IC| <= 0.015); the information-vs-noise volatility split is not priced.
  N143 (explore, parent R, round 15): Frog-in-the-pan: idiosyncratic trends built from many small same-direction days (continuous information) are under-react | tried 3, accepted 0, best |IC| 0.0130
      notes: Frog-in-the-pan continuity and idio efficiency ratio were weak or flipped (best 0.0130, 2021 near zero); continuity of idio moves adds nothing beyond robust idio momentum.
  N144 (explore, parent R, round 15): Volatility-of-volatility: stocks whose risk level itself is unstable carry uncertainty that lottery-seeking investors ov | tried 3, accepted 0, best |IC| 0.0155
      notes: Vol-of-vol CV flipped in 2021; range CV was decent (0.020/0.026/0.001) but crowded into the DVOL_STABILITY60 family; idio abs CV was weak.
  N145 (mutate, parent N138, round 15): Instead of the level of robust idiosyncratic returns, the persistence of trading activity matters: when a stock's liquid | tried 3, accepted 0, best |IC| 0.0156
      notes: DV level autocorrelation was 0.72 correlated with DVOL_CV120, DV change autocorrelation just weak (0.0143), DV rank persistence flipped; liquidity persistence is the existing stability ingredient.
  N146 (mutate, parent N118, round 15): Instead of liquidity smoothness, the price impact of trading in cross-sectional rank form matters: stocks whose prices m | tried 3, accepted 0, best |IC| 0.0156
      notes: Rank-form illiquidity was weak (0.0133) or short-only, and the illiquidity term structure weak; price impact adds no long-side signal in CSI 300.
  N147 (mutate, parent N128, round 15): Instead of jump-robust return levels, volatility clustering matters: stocks whose idiosyncratic risk clusters (shock day | tried 3, accepted 0, best |IC| 0.0140
      notes: Volatility clustering of idio returns and ranges was weak (0.011-0.014) with 2021 near zero or flipped; clustering is not a usable signal.
  N148 (crossover, parent N128, round 15): Jump-robust idiosyncratic winners are most persistent when their liquidity changes move with market-wide liquidity, i.e. | tried 3, accepted 1, best |IC| 0.0278
      notes: One accepted: trimmed idio momentum minus DV idio share (0.033/0.027/0.024, positive long bp every year); IQR and Q50 variants with DV commonality were 0.75-0.93 correlated with it.
  N149 (crossover, parent N118, round 15): Robust idiosyncratic momentum persists most when the stock suffers few idiosyncratic liquidity shocks, measured after re | tried 3, accepted 0, best |IC| 0.0270
      notes: All three (idio DV shock std, idio DV range, DV rank churn) had strong IC (up to 0.034) but were 0.71-0.73 correlated with existing robust-momentum-plus-liquidity factors or crowded into DVOL family.
  N150 (crossover, parent N27, round 15): Quarterly robust idiosyncratic winners with fading attention keep drifting when their liquidity is market-synchronised r | tried 3, accepted 0, best |IC| 0.0265
      notes: DV commonality minus attention was short-only; median idio momentum with relative attention was 0.70-0.83 correlated with MEDIAN_IDIO_MOM60_LOWATTN; the attention ingredient is saturated.
  N151 (explore, parent R, round 16): 52-week-high anchoring: investors anchor on the yearly high and under-react to news that pushes a stock toward it, so st | tried 3, accepted 0, best |IC| 0.0188
      notes: 52-week-high proximity was weak in raw form (0.0115) and the lagged close version had stable IC but was crowded into the MOM_250_20 family (corr 0.58); anchoring is long-horizon momentum already covered.
  N152 (explore, parent R, round 16): Return seasonality: stocks tend to repeat their relative performance in the same calendar month of the previous year bec | tried 3, accepted 0, best |IC| 0.0148
      notes: Same-month-last-year seasonality was consistently positive but weak (best 0.0148 for median idio); seasonality is real but too faint to clear the bar alone.
  N153 (explore, parent R, round 16): MAX effect: retail lottery demand overprices stocks with recent extreme single-day gains, so stocks without recent extre | tried 3, accepted 0, best |IC| 0.0201
      notes: Negated MAX/idio Q95 had consistent positive IC (up to 0.025) but was short-only in 2019-2020; avoiding lottery stocks removes losers rather than picking winners.
  N154 (explore, parent R, round 16): Price-volume co-movement: when price rises together with volume, trend-chasers have already crowded in, while price gain | tried 3, accepted 1, best |IC| 0.0203
      notes: One accepted: negative ts_rank price-volume correlation (0.024/0.029/0.008); raw price-volume and vwap-DV correlations flipped in 2021, so rank-transformed inputs are needed.
  N155 (mutate, parent N138, round 16): Instead of long-horizon robust idio momentum, short-horizon liquidity provision matters: price moves made on thin volume | tried 3, accepted 0, best |IC| 0.0133
      notes: Thin-volume reversals were weak (<= 0.0133); short-horizon liquidity-provision reversal is not priced in CSI 300.
  N156 (mutate, parent N118, round 16): Instead of liquidity smoothness, the decoupling of trading activity from volatility matters: volume that rises without p | tried 3, accepted 0, best |IC| 0.0068
      notes: Decoupling of dollar volume from range flipped sign in every form (positive only in 2020); volume-volatility decoupling is a dead end.
  N157 (mutate, parent N128, round 16): Instead of jump-robust return levels, the volume response to idiosyncratic moves matters: stocks whose trading value exp | tried 3, accepted 1, best |IC| 0.0175
      notes: One accepted: up-minus-down idio day DV change (-0.020/-0.023/-0.010); the direct idio-return/DV-change corr was 0.78 correlated with it and the rank version flipped in 2021.
  N158 (crossover, parent N118, round 16): Robust idiosyncratic winners persist most when their liquidity is stable over a long (half-year to yearly) horizon measu | tried 3, accepted 0, best |IC| 0.0279
      notes: Robust idio momentum plus long-horizon DV stability had strong IC (0.028-0.030) and positive long bp but all three were crowded into the full IDIO_MEDIAN_MOM120 / QUIET_MOM families.
  N159 (crossover, parent N138, round 16): Long lagged robust idio winners that have recently pulled back resume their drift when their liquidity is market-synchro | tried 3, accepted 0, best |IC| 0.0278
      notes: Pullback-plus-DV-commonality variants were structural copies of TRIM_IDIO_MOM150_MINUS_TRIM20 / Q50_IDIO_MOM200_MINUS_Q50_40 or 0.76 correlated; adding a third rank term does not escape similarity.
  N160 (crossover, parent N138, round 16): Long lagged robust idio winners on a recent pullback are best bought when their current short-window liquidity is smooth | tried 3, accepted 0, best |IC| 0.0149
      notes: Pullback-plus-short-liquidity variants were structural copies of existing pullback factors or weak (0.0149); the pullback template is exhausted unless the pullback is measured differently.
  N161 (explore, parent R, round 17): Information-shock age: the recency of a stock's largest recent idiosyncratic or range shock tells how far post-event dri | tried 3, accepted 0, best |IC| 0.0094
  N162 (explore, parent R, round 17): Trend quality: a price path that rises smoothly along a straight line (high R-squared of log price on time) reflects ste | tried 3, accepted 0, best |IC| 0.0174
  N163 (explore, parent R, round 17): Capital-gains overhang: the gap between the current price and the volume-weighted average cost basis of recent holders d | tried 3, accepted 0, best |IC| 0.0109
  N164 (explore, parent R, round 17): Tug of war between overnight and intraday traders: retail demand shows up in overnight gaps while institutions trade int | tried 3, accepted 0, best |IC| 0.0075
  N165 (mutate, parent N138, round 17): Instead of long-horizon robust return levels, the daily lead-lag between trading activity and idiosyncratic returns matt | tried 3, accepted 0, best |IC| 0.0043
  N166 (mutate, parent N118, round 17): Instead of return levels and dollar-volume smoothness, the riskiness of overnight gaps matters: stocks with small, stabl | tried 3, accepted 0, best |IC| 0.0085
  N167 (mutate, parent N128, round 17): Instead of jump-robust return levels, intraday price efficiency matters: stocks whose daily body (open-to-close move) fi | tried 3, accepted 0, best |IC| 0.0103
  N168 (crossover, parent N118, round 17): Intermediate-horizon robust idiosyncratic momentum (lagged a full quarter, skipping the most recent months) persists mos | tried 3, accepted 0, best |IC| 0.0240
  N169 (crossover, parent N22, round 17): Stocks whose weekly volume changes are both small and synchronised with market-wide volume are held by stable, diversifi | tried 3, accepted 0, best |IC| 0.0199
  N170 (crossover, parent N138, round 17): Long lagged robust idiosyncratic winners are best bought when they have pulled back in price toward a recent high-relati | tried 3, accepted 0, best |IC| 0.0282

== Over-used sub-formulas (rejected) ==
  ((high - low) + (0.001 * close))
  ((high - low) / close)
  ((high - low) / vwap)
  (1.5 * ts_mean(volume, 20))
  (delay(close, 20) / delay(close, 250))
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(volume, 60) + 1)
  (volume > (1.5 * ts_mean(volume, 20)))
  delta(log(dollar_volume), 1)
  demean(pct_change(dollar_volume, 1))
  log((close / open))
  log((high / low))
  log((volume + 1))
  ts_sum(demean(returns), 120)

== Ledger: 510 candidates: unstable 179, weak 168, correlated 38, accepted 36, short_only 27, unoriginal 24, crowded 21, too_complex 10, invalid 3, empty 3, overused 1 ==

== Previous round (17) ==
  [N161] DAYS_SINCE_IDIO_SHOCK60 = -(ts_argmax(abs(demean(returns)), 60))  -> weak (mean |Rank IC| 0.0094 < 0.015); Rank IC [0.0134, 0.0093, 0.0055]
  [N161] DAYS_SINCE_RANGE_PEAK60 = -(ts_argmax(((high - low) / vwap), 60))  -> weak (mean |Rank IC| 0.0082 < 0.015); Rank IC [0.0105, 0.0101, 0.0039]
  [N161] BEST_MINUS_WORST_IDIO_AGE60 = (ts_argmin(demean(returns), 60) - ts_argmax(demean(returns), 60))  -> weak (mean |Rank IC| 0.0041 < 0.015); Rank IC [0.0021, 0.0076, 0.0026]
  [N162] SIGNED_TREND_R2_60 = (ts_rsquare(log(close), 60) * sign(ts_slope(log(close), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0026, 0.0107, -0.0182]
  [N162] VOL_ADJ_SLOPE120 = (ts_slope(log(close), 120) / (ts_std(returns, 120) + 0.001))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [0.0068, 0.0236, 0.0031]
  [N162] LAG_SIGNED_TREND_R2_120 = delay((ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120))), 20)  -> crowded (family MOM_250_20 already has 4 members (corr 0.60 with MOM_250_20)); Rank IC [0.0124, 0.0292, 0.0106]; long bp [3.5, 9.05, -3.49]; turnover 0.001
  [N163] CGO120 = ((close / (ts_sum(dollar_volume, 120) / ts_sum(volume, 120))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0091, 0.0094, -0.0095]
  [N163] CGO250_LAG5 = (delay(close, 5) / (ts_sum(dollar_volume, 250) / ts_sum(volume, 250)))  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC [0.0035, 0.0287, 0.0004]
  [N163] VWAP20_OVER_VWAP120 = ((ts_sum(dollar_volume, 20) / ts_sum(volume, 20)) / (ts_sum(dollar_volume, 120) / ts_sum(volume, 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0004, 0.0181, -0.0038]
  [N164] INTRADAY_MINUS_OVERNIGHT60 = (ts_sum(((close - open) / open), 60) - ts_sum(((open - delay(close, 1)) / delay(close, 1)), 60))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N164] NEG_IDIO_OVERNIGHT60 = -(ts_mean(demean(((open - delay(close, 1)) / delay(close, 1))), 60))  -> weak (mean |Rank IC| 0.0075 < 0.015); Rank IC [-0.0114, -0.0083, -0.0028]
  [N164] IDIO_INTRADAY_MOM120 = delay(ts_mean(demean(((close - open) / open)), 120), 5)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N165] VOL_LEADS_IDIO_RET60 = ts_corr(delay(pct_change(volume, 1), 1), demean(returns), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0032, 0.0022, -0.0036]
  [N165] DVRANK_LEADS_RETRANK120 = ts_corr(delay(rank(dollar_volume), 1), rank(returns), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0094, 0.0125, -0.0089]
  [N165] NEG_RET_LEADS_VOL60 = -(ts_corr(delay(demean(returns), 1), pct_change(volume, 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0049, 0.0133, -0.0042]
  [N166] NEG_GAP_VOL60 = -(ts_std(((open - delay(close, 1)) / delay(close, 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0068, 0.0, 0.0186]
  [N166] NEG_GAP_TO_INTRADAY_VOL60 = -((ts_std(((open - delay(close, 1)) / delay(close, 1)), 60) / (ts_std(((close - open) / open), 60) + 0.001)))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N166] NEG_ABS_GAP_RANK120 = -(ts_mean(rank((abs((open - delay(close, 1))) / delay(close, 1))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0046, -0.0075, 0.0196]
  [N167] INTRADAY_EFFICIENCY60 = ts_mean((abs((close - open)) / ((high - low) + (0.01 * close))), 60)  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC [-0.0059, -0.0023, -0.0226]
  [N167] INTRADAY_EFFICIENCY_RANK120 = ts_mean(rank((abs((close - open)) / ((high - low) + (0.01 * close)))), 120)  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC [-0.0024, -0.0014, -0.0234]
  [N167] NEG_EFFICIENCY_STD60 = -(ts_std((abs((close - open)) / ((high - low) + (0.01 * close))), 60))  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC [0.0022, 0.0033, 0.0193]
  [N168] INTERMED_IDIO_MED_MINUS_DVSTD120 = (rank(delay(ts_median(demean(returns), 120), 60)) - rank(ts_std(log(dollar_volume), 120)))  -> correlated (rank correlation 0.72 with DVOL_CV120); Rank IC [0.0263, 0.0341, 0.0117]; long bp [4.11, 7.54, -0.11]; turnover 0.01
  [N168] INTERMED_CLIP_MOM_X_DVSTAB250 = (rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 100), 60)) * rank(-(ts_std(log(dollar_volume), 250))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0039, -0.0008, 0.0026]
  [N168] INTERMED_Q60_PLUS_DVFLOOR250 = (rank(delay(ts_quantile(demean(returns), 120, 0.6), 60)) + rank((ts_quantile(dollar_volume, 250, 0.1) / ts_median(dollar_volume, 250))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0217, 0.0309, -0.0043]
  [N169] WEEKLY_VOLCHG_COMMON_MINUS_STD120 = (rank(ts_corr(delta(log(volume), 5), (delta(log(volume), 5) - demean(delta(log(volume), 5))), 120)) - rank(ts_std(delta(log(volume), 5), 120)))  -> short_only (top-quintile excess {'v2019': -2.29, 'v2020': -3.77, 'v2021': -0.5} bp/day: no long-side signal); Rank IC [0.0255, 0.0188, 0.0152]; long bp [-2.29, -3.77, -0.5]; turnover 0.006
  [N169] WEEKLY_DVCHG_STAB_MINUS_IDIOSHARE = (rank(-(ts_std(delta(log(dollar_volume), 5), 120))) - rank(ts_corr(delta(log(dollar_volume), 5), demean(delta(log(dollar_volume), 5)), 120)))  -> crowded (family DVOL_STABILITY60 already has 4 members (corr 0.65 with DVOL_CV120)); Rank IC [0.0233, 0.0274, 0.0091]; long bp [1.01, 5.24, -0.15]; turnover 0.004
  [N169] WEEKLY_VOL_COMMON_MINUS_RANGE60 = (rank(ts_corr(delta(log(volume), 5), (delta(log(volume), 5) - demean(delta(log(volume), 5))), 60)) - rank(ts_std(((high - low) / vwap), 60)))  -> short_only (top-quintile excess {'v2019': -3.08, 'v2020': -6.73, 'v2021': 0.56} bp/day: no long-side signal); Rank IC [0.0224, 0.0077, 0.0257]; long bp [-3.08, -6.73, 0.56]; turnover 0.007
  [N170] LONG_Q50_MOM_PULLBACK_DRYUP = ((rank(delay(ts_quantile(demean(returns), 180, 0.5), 30)) - rank((close / ts_max(close, 20)))) - rank((ts_mean(volume, 5) / ts_mean(volume, 40))))  -> crowded (family ROC20 already has 4 members (corr 0.62 with TRIM_IDIO_MOM150_MINUS_TRIM20)); Rank IC [0.0295, 0.0217, 0.0139]; long bp [1.1, 1.84, -1.44]; turnover 0.064
  [N170] TRIM_MOM_PULLBACK_RANGE_CONTRACT = ((rank(delay(ts_mean(clip(demean(returns), -0.012, 0.012), 160), 25)) - rank((close / ts_max(high, 20)))) - rank((ts_mean(((high - low) / vwap), 10) / ts_mean(((high - low) / vwap), 60))))  -> crowded (family ROC20 already has 4 members (corr 0.69 with TRIM_IDIO_MOM150_MINUS_TRIM20)); Rank IC [0.0277, 0.0206, 0.0062]; long bp [1.18, 1.77, -1.55]; turnover 0.051
  [N170] Q60_MOM_DVFLOOR_SHORT_DIP = ((rank(delay(ts_quantile(demean(returns), 180, 0.6), 30)) + rank((ts_min(dollar_volume, 40) / ts_mean(dollar_volume, 40)))) - rank(ts_mean(demean(returns), 10)))  -> crowded (family ROC20 already has 4 members (corr 0.55 with TRIM_IDIO_MOM150_MINUS_TRIM20)); Rank IC [0.0384, 0.0338, 0.0123]; long bp [3.54, 6.97, 0.41]; turnover 0.055

== Your task (round 18) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x mutate N128: Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built without dollar-volume spikes reflect slow institutio | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 40), 5)) + rank((ts_min(dollar_volume, 10) / ts_max(dollar_volume, 60))))', '(rank(delay((ts_quantile(demean(returns), 120, 0.25) + ts_quantile(demean(returns), 120, 0.75)), 20)) - rank(ts_sum((dollar_volume > (2 * ts_median(dollar_volume, 120))), 120)))', 'delay(ts_mean(where((dollar_volume < (1.5 * ts_median(dollar_volume, 60))), clip(demean(returns), -0.02, 0.02), 0), 90), 10)']
   - 1 x crossover N27 x N148: [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he] x [Jump-robust idiosyncratic winners are most persistent when their liquidity changes move wi]
   - 1 x crossover N118 x N22: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
   - 1 x crossover N128 x N22: [Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built wi] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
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
