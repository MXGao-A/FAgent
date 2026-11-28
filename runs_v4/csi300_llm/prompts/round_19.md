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
      notes: Age of the largest idio or range shock was weak in all forms (|IC| <= 0.0094); shock recency carries no post-event drift signal.
  N162 (explore, parent R, round 17): Trend quality: a price path that rises smoothly along a straight line (high R-squared of log price on time) reflects ste | tried 3, accepted 0, best |IC| 0.0174
      notes: Signed trend R2 flipped sign at 60d; vol-adjusted slope weak (0.0112); the lagged 120d version was stable but crowded into MOM_250_20 (corr 0.60); trend quality is long-horizon momentum already covered.
  N163 (explore, parent R, round 17): Capital-gains overhang: the gap between the current price and the volume-weighted average cost basis of recent holders d | tried 3, accepted 0, best |IC| 0.0109
      notes: Capital-gains overhang versus VWAP cost basis flipped or was weak (best 0.0109, positive only in 2020); overhang is not priced in CSI 300.
  N164 (explore, parent R, round 17): Tug of war between overnight and intraday traders: retail demand shows up in overnight gaps while institutions trade int | tried 3, accepted 0, best |IC| 0.0075
      notes: Overnight-vs-intraday tug of war was either a structural copy of ROC0 or weak (0.0075); the gap/intraday split is exhausted.
  N165 (mutate, parent N138, round 17): Instead of long-horizon robust return levels, the daily lead-lag between trading activity and idiosyncratic returns matt | tried 3, accepted 0, best |IC| 0.0043
      notes: Lead-lag between activity and idio returns flipped sign in all three forms (|IC| <= 0.013); volume does not lead returns.
  N166 (mutate, parent N118, round 17): Instead of return levels and dollar-volume smoothness, the riskiness of overnight gaps matters: stocks with small, stabl | tried 3, accepted 0, best |IC| 0.0085
      notes: Overnight gap riskiness flipped sign (std and abs-gap rank) or copied ROC0; gap risk is a dead end.
  N167 (mutate, parent N128, round 17): Instead of jump-robust return levels, intraday price efficiency matters: stocks whose daily body (open-to-close move) fi | tried 3, accepted 0, best |IC| 0.0103
      notes: Intraday body efficiency was weak (<= 0.0103), only 2021 showed signal; intraday efficiency is not usable.
  N168 (crossover, parent N118, round 17): Intermediate-horizon robust idiosyncratic momentum (lagged a full quarter, skipping the most recent months) persists mos | tried 3, accepted 0, best |IC| 0.0240
      notes: Quarter-lagged median idio momentum minus DV std had strong IC (0.026/0.034/0.012) but was 0.72 correlated with DVOL_CV120; clip x DV stability and DV floor versions flipped.
  N169 (crossover, parent N22, round 17): Stocks whose weekly volume changes are both small and synchronised with market-wide volume are held by stable, diversifi | tried 3, accepted 0, best |IC| 0.0199
      notes: Weekly volume-change commonality had decent IC but was short-only; the weekly DV stability version was crowded into DVOL_STABILITY60; weekly volume commonality picks losers, not winners.
  N170 (crossover, parent N138, round 17): Long lagged robust idiosyncratic winners are best bought when they have pulled back in price toward a recent high-relati | tried 3, accepted 0, best |IC| 0.0282
      notes: Pullback-to-high plus robust idio momentum had strong IC (up to 0.038, positive long bp for the DV-floor version) but all three were crowded into the full ROC20 family (corr 0.55-0.69).
  N171 (explore, parent R, round 18): Price delay: stocks whose returns respond to yesterday's market move (slow incorporation of common information) are negl | tried 3, accepted 0, best |IC| 0.0107
  N172 (explore, parent R, round 18): Attention concentration: stocks whose trading activity is concentrated in a few extreme bursts (right-skewed volume dist | tried 3, accepted 0, best |IC| 0.0178
  N173 (explore, parent R, round 18): Idiosyncratic downside tail: stocks whose own bad days are mild (thin left tail of idiosyncratic returns) carry less cra | tried 3, accepted 0, best |IC| 0.0096
  N174 (explore, parent R, round 18): Price efficiency via return autocorrelation: stocks with strongly negative daily or weekly autocorrelation are dominated | tried 3, accepted 0, best |IC| 0.0088
  N175 (mutate, parent N138, round 18): Instead of long-horizon return levels, the daily cross-sectional rank extremity matters: stocks that rarely land in the  | tried 3, accepted 0, best |IC| 0.0182
  N176 (mutate, parent N118, round 18): Instead of liquidity smoothness, the sign-split of trading activity matters: when most trading value occurs on down days | tried 3, accepted 0, best |IC| 0.0145
  N177 (mutate, parent N128, round 18): Instead of jump-robust return levels, the timing of price extremes matters: the age of a stock's half-year and yearly lo | tried 3, accepted 0, best |IC| 0.0113
  N178 (crossover, parent N27, round 18): Jump-robust idiosyncratic winners keep drifting when their trading activity (multi-day volume changes or liquidity level | tried 3, accepted 0, best |IC| 0.0243
  N179 (crossover, parent N118, round 18): Robust idiosyncratic momentum persists most when liquidity is currently stable relative to its own yearly norm or has no | tried 3, accepted 0, best |IC| 0.0184
  N180 (crossover, parent N128, round 18): Firm-specific gains earned on days with ordinary, non-spiky trading activity reflect slow institutional accumulation; co | tried 3, accepted 0, best |IC| 0.0233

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

== Ledger: 540 candidates: unstable 191, weak 178, correlated 42, accepted 36, short_only 28, unoriginal 24, crowded 24, too_complex 10, invalid 3, empty 3, overused 1 ==

== Previous round (18) ==
  [N171] NEG_LAGMKT_CORR120 = -(ts_corr(returns, (delay(returns, 1) - demean(delay(returns, 1))), 120))  -> weak (mean |Rank IC| 0.0098 < 0.015); Rank IC [0.0209, 0.0075, 0.0009]
  [N171] NEG_IDIO_LAGMKT_CORR120 = -(ts_corr(demean(returns), (delay(returns, 1) - demean(delay(returns, 1))), 120))  -> weak (mean |Rank IC| 0.0106 < 0.015); Rank IC [0.0208, 0.0064, 0.0045]
  [N171] NEG_WEEKLY_LAGMKT_CORR120 = -(ts_corr(demean(returns), delay((ts_mean(returns, 5) - demean(ts_mean(returns, 5))), 1), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0237, 0.0146, -0.0061]
  [N172] NEG_DV_SKEW120 = -(ts_skew(log(dollar_volume), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0036, 0.0205, -0.0012]
  [N172] NEG_DV_TAIL_RATIO120 = -((ts_quantile(dollar_volume, 120, 0.9) / ts_quantile(dollar_volume, 120, 0.5)))  -> correlated (rank correlation 0.85 with DVOL_CV120); Rank IC [0.0149, 0.0325, 0.0059]; long bp [4.12, 8.81, 0.67]; turnover 0.005
  [N172] NEG_VOL_SKEW60 = -(ts_skew(volume, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0072, 0.0208, -0.0031]
  [N173] IDIO_Q10_LAG10_120 = delay(ts_quantile(demean(returns), 120, 0.1), 10)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0056, -0.0011, 0.0235]
  [N173] WORST_IDIO_WEEK120 = ts_min(ts_mean(demean(returns), 5), 120)  -> weak (mean |Rank IC| 0.0096 < 0.015); Rank IC [0.0067, 0.0084, 0.0136]
  [N173] NEG_IDIO_SEMIDEV_RATIO120 = -((ts_std(min(demean(returns), 0), 120) / (ts_std(max(demean(returns), 0), 120) + 0.001)))  -> weak (mean |Rank IC| 0.0076 < 0.015); Rank IC [-0.0116, -0.0062, -0.0049]
  [N174] NEG_RET_AUTOCORR120 = -(ts_corr(returns, delay(returns, 1), 120))  -> weak (mean |Rank IC| 0.0088 < 0.015); Rank IC [0.0091, 0.0125, 0.0049]
  [N174] VARIANCE_RATIO5_120 = (ts_std(delta(log(close), 5), 120) / ((2.236 * ts_std(returns, 120)) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0049, -0.0119, 0.003]
  [N174] WEEKLY_AUTOCORR120 = ts_corr(delta(log(close), 5), delay(delta(log(close), 5), 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.023, -0.0013, 0.0052]
  [N175] NEG_RANK_EXTREMITY60 = -(ts_mean(abs((rank(returns) - 0.5)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0009, 0.0178, -0.0048]
  [N175] NEG_TAIL_RANK_FREQ120 = -(ts_mean(((rank(returns) > 0.9) + (rank(returns) < 0.1)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0052, 0.0254, -0.0112]
  [N175] NEG_RANK_SKEW120 = -(ts_skew(rank(returns), 120))  -> correlated (rank correlation 0.76 with IDIO_MEDIAN_MOM120); Rank IC [0.0164, 0.0309, 0.0074]; long bp [0.52, 8.23, -3.63]; turnover 0.012
  [N176] NEG_DOWN_DV_SHARE20 = -((ts_sum(where((returns < 0), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1)))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [-0.0233, -0.0109, -0.0093]
  [N176] NEG_IDIO_DOWN_VOL_SHARE60 = -((ts_sum(where((demean(returns) < 0), volume, 0), 60) / (ts_sum(volume, 60) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0135, 0.0046, -0.0197]
  [N176] UP_DOWN_VOL_RATIO60 = (ts_mean(where((returns > 0), volume, 0), 60) / (ts_mean(where((returns < 0), volume, 0), 60) + 1))  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC [-0.0149, -0.0015, -0.0146]
  [N177] LOW_AGE120 = ts_argmin(close, 120)  -> weak (mean |Rank IC| 0.0075 < 0.015); Rank IC [-0.0023, -0.0193, -0.001]
  [N177] LOW_AGE_MINUS_HIGH_AGE250 = (ts_argmin(low, 250) - ts_argmax(high, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0111, -0.024, 0.0011]
  [N177] WORST_IDIO_MONTH_AGE120 = ts_argmin(ts_mean(demean(returns), 20), 120)  -> weak (mean |Rank IC| 0.0082 < 0.015); Rank IC [0.0044, 0.0102, 0.0101]
  [N178] TRIM_IDIO_MOM120_PLUS_WVOLCOMMON = (rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 120), 20)) + rank(ts_corr(pct_change(volume, 5), (pct_change(volume, 5) - demean(pct_change(volume, 5))), 120)))  -> short_only (top-quintile excess {'v2019': 2.36, 'v2020': -0.63, 'v2021': -2.02} bp/day: no long-side signal); Rank IC [0.0256, 0.027, 0.0168]; long bp [2.36, -0.63, -2.02]; turnover 0.01
  [N178] Q40_IDIO_MOM150_PLUS_DVLEVEL_COMMON = (rank(delay(ts_quantile(demean(returns), 150, 0.4), 20)) + rank(ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 120)))  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [0.0166, 0.0095, 0.0125]
  [N178] TRIM_IDIO_MOM200_MINUS_WDV_IDIOSHARE = (rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 200), 40)) - rank(ts_corr(delta(log(dollar_volume), 5), demean(delta(log(dollar_volume), 5)), 120)))  -> crowded (family MOM_250_20 already has 4 members (corr 0.66 with MOM_MINUS_SPIKE_FREQ)); Rank IC [0.0304, 0.0359, 0.0065]; long bp [2.72, 10.37, -1.88]; turnover 0.005
  [N179] Q40_IDIO_MOM120_MINUS_REL_DVSTD = (rank(delay(ts_quantile(demean(returns), 120, 0.4), 40)) - rank((ts_std(log(dollar_volume), 20) / (ts_std(log(dollar_volume), 250) + 0.01))))  -> crowded (family IDIO_MEDIAN_MOM120 already has 4 members (corr 0.54 with Q50_IDIO_MOM90_PLUS_DVRANGE20)); Rank IC [0.0136, 0.0208, 0.0208]; long bp [1.07, 4.28, -1.79]; turnover 0.023
  [N179] MEDIAN_IDIO_MOM90_X_DVFLOOR60 = (rank(delay(ts_median(demean(returns), 90), 30)) * rank((ts_min(dollar_volume, 60) / ts_median(dollar_volume, 60))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0035, 0.0036, 0.0047]
  [N179] CALMDV_GATED_CLIP_IDIO_MOM120 = where((ts_std(log(dollar_volume), 60) < ts_median(ts_std(log(dollar_volume), 60), 120)), delay(ts_mean(clip(demean(returns), -0.02, 0.02), 120), 20), 0)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0073, 0.0179, -0.0009]
  [N180] CALMDAY_CLIP_IDIO_MOM120 = delay(ts_mean(where((abs(pct_change(dollar_volume, 1)) < 0.5), clip(demean(returns), -0.02, 0.02), 0), 120), 20)  -> correlated (rank correlation 0.71 with IDIO_MEDIAN_MOM120); Rank IC [0.0228, 0.0354, 0.0114]; long bp [2.41, 9.65, -3.14]; turnover 0.008
  [N180] LOWRELDV_CLIP_IDIO_MOM100 = delay(ts_mean(where((rank((dollar_volume / ts_median(dollar_volume, 60))) < 0.7), clip(demean(returns), -0.015, 0.015), 0), 100), 20)  -> correlated (rank correlation 0.80 with IDIO_MEDIAN_MOM120); Rank IC [0.0185, 0.0331, 0.0111]; long bp [3.02, 11.4, -3.58]; turnover 0.015
  [N180] Q30_Q70_MID_IDIO_MOM150_MINUS_DVSTD250 = (rank(delay((ts_quantile(demean(returns), 150, 0.3) + ts_quantile(demean(returns), 150, 0.7)), 30)) - rank(ts_std(log(dollar_volume), 250)))  -> crowded (family QUIET_MOM120_20 already has 4 members (corr 0.55 with STABLEDV_DAY_IDIO_MOM)); Rank IC [0.029, 0.0382, 0.0028]; long bp [3.09, 7.71, -4.98]; turnover 0.008

== Your task (round 19) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x mutate N128: Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built without dollar-volume spikes reflect slow institutio | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 40), 5)) + rank((ts_min(dollar_volume, 10) / ts_max(dollar_volume, 60))))', '(rank(delay((ts_quantile(demean(returns), 120, 0.25) + ts_quantile(demean(returns), 120, 0.75)), 20)) - rank(ts_sum((dollar_volume > (2 * ts_median(dollar_volume, 120))), 120)))', 'delay(ts_mean(where((dollar_volume < (1.5 * ts_median(dollar_volume, 60))), clip(demean(returns), -0.02, 0.02), 0), 90), 10)']
   - 1 x crossover N138 x N22: [Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is m] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
   - 1 x crossover N118 x N27: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he]
   - 1 x crossover N118 x N148: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Jump-robust idiosyncratic winners are most persistent when their liquidity changes move wi]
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
