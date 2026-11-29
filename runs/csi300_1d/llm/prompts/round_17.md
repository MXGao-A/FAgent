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
  N121 (explore, parent R, round 13): Lottery preference: stocks whose idiosyncratic return distribution is right-skewed (big up-jumps, shallow down-jumps) ar | tried 3, accepted 0, best |IC| 0.0122
      notes: Idiosyncratic skew and tail asymmetry had a consistent positive sign for the negated form but were weak (best 0.0122, 2021 near zero); lottery preference is too faint in CSI 300.
  N122 (explore, parent R, round 13): Downside-risk asymmetry: stocks whose volatility is concentrated on down days (high downside semi-deviation relative to  | tried 3, accepted 0, best |IC| 0.0104
      notes: Downside/upside semi-deviation ratios were unstable or weak (<= 0.0104); downside-risk asymmetry carries no stable signal in large caps.
  N123 (explore, parent R, round 13): Accumulation vs distribution: the share of trading volume executed on up days versus down days (on-balance-volume style) | tried 3, accepted 0, best |IC| 0.0104
      notes: OBV-style signed-volume shares had a consistent negative sign at 60d (-0.015/-0.001/-0.015) but 2020 was near zero; the idiosyncratic version flipped, so accumulation/distribution is weak.
  N124 (explore, parent R, round 13): Volume at price extremes: breakouts to new 20-day lows on light volume mark seller exhaustion while heavy-volume new low | tried 3, accepted 0, best |IC| 0.0046
      notes: Volume at 20-day breakouts/new lows was weak or flipped (best 0.0046); volume conditioned on price extremes is a dead end.
  N125 (mutate, parent N118, round 13): Instead of robust return levels plus liquidity smoothness, the multi-day price efficiency matters: stocks whose multi-we | tried 3, accepted 0, best |IC| 0.0045
      notes: Variance ratios (multi-day vs daily) flipped sign at every horizon and one exceeded the 252-day look-back; multi-day price efficiency is not priced.
  N126 (mutate, parent N22, round 13): Instead of the stability of trading volume, the effective bid-ask spread implied by the high-low-close price path (Abdi- | tried 3, accepted 0, best |IC| 0.0104
      notes: Abdi-Ranaldo spread estimates were consistent in sign but tiny (<= 0.0078); two-day range overlap was negative but weak (0.0104); implied spread adds no signal in liquid large caps.
  N127 (mutate, parent N27, round 13): Instead of commonality of volume with the market, the volume-return dynamics (Llorente et al.) matter: in stocks where h | tried 3, accepted 0, best |IC| 0.0088
      notes: Llorente-style volume-return continuation was consistently negative but weak (<= 0.0088) and the rank covariance flipped; volume-conditioned autocorrelation is not usable.
  N128 (crossover, parent N118, round 13): Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built without dollar-volume spikes ref | tried 3, accepted 2, best |IC| 0.0234
      notes: Two accepted: IQR-midpoint idio momentum minus DV spike count (0.027/0.031/0.012, positive long bp every year) and non-spike clipped idio momentum (2021 long bp -4.05); the short 40d trimmed version flipped in 2021, so horizons below ~90 days are unreliable.
  N129 (crossover, parent N22, round 13): Quarterly robust idiosyncratic winners are most persistent when their current liquidity is stable on a short (monthly) w | tried 3, accepted 0, best |IC| 0.0270
      notes: Median idio momentum minus monthly DV stability had strong IC (up to 0.034) but all three were 0.72-0.86 correlated with Q50_IDIO_MOM90_PLUS_DVRANGE20; short-window DV stability is the same ingredient already in the library.
  N130 (crossover, parent N118, round 13): Robust idiosyncratic momentum persists most in stocks whose trading volume responds to their own news rather than to mar | tried 3, accepted 0, best |IC| 0.0086
      notes: Adding volume news-sensitivity to robust idio momentum diluted it (0.0086) or flipped it, and one was a structural copy of IDIO_MEDIAN_MOM120; volume-news sensitivity is a harmful ingredient.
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
  N152 (explore, parent R, round 16): Return seasonality: stocks tend to repeat their relative performance in the same calendar month of the previous year bec | tried 3, accepted 0, best |IC| 0.0148
  N153 (explore, parent R, round 16): MAX effect: retail lottery demand overprices stocks with recent extreme single-day gains, so stocks without recent extre | tried 3, accepted 0, best |IC| 0.0201
  N154 (explore, parent R, round 16): Price-volume co-movement: when price rises together with volume, trend-chasers have already crowded in, while price gain | tried 3, accepted 1, best |IC| 0.0203
  N155 (mutate, parent N138, round 16): Instead of long-horizon robust idio momentum, short-horizon liquidity provision matters: price moves made on thin volume | tried 3, accepted 0, best |IC| 0.0133
  N156 (mutate, parent N118, round 16): Instead of liquidity smoothness, the decoupling of trading activity from volatility matters: volume that rises without p | tried 3, accepted 0, best |IC| 0.0068
  N157 (mutate, parent N128, round 16): Instead of jump-robust return levels, the volume response to idiosyncratic moves matters: stocks whose trading value exp | tried 3, accepted 1, best |IC| 0.0175
  N158 (crossover, parent N118, round 16): Robust idiosyncratic winners persist most when their liquidity is stable over a long (half-year to yearly) horizon measu | tried 3, accepted 0, best |IC| 0.0279
  N159 (crossover, parent N138, round 16): Long lagged robust idio winners that have recently pulled back resume their drift when their liquidity is market-synchro | tried 3, accepted 0, best |IC| 0.0278
  N160 (crossover, parent N138, round 16): Long lagged robust idio winners on a recent pullback are best bought when their current short-window liquidity is smooth | tried 3, accepted 0, best |IC| 0.0149

== Over-used sub-formulas (rejected) ==
  ((high - low) + (0.001 * close))
  ((high - low) / close)
  (1.5 * ts_mean(volume, 20))
  (delay(close, 20) / delay(close, 250))
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(volume, 60) + 1)
  (volume > (1.5 * ts_mean(volume, 20)))
  delta(log(dollar_volume), 1)
  demean(delta(log(dollar_volume), 1))
  demean(pct_change(dollar_volume, 1))
  log((close / open))
  log((high / low))
  log((volume + 1))
  ts_sum(demean(returns), 120)

== Ledger: 480 candidates: unstable 169, weak 159, correlated 37, accepted 36, short_only 25, unoriginal 21, crowded 16, too_complex 10, invalid 3, empty 3, overused 1 ==

== Previous round (16) ==
  [N151] HIGH52_PROXIMITY = (close / ts_max(high, 250))  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [0.0059, 0.0233, 0.0054]
  [N151] LAG_HIGH52_PROXIMITY = (delay(close, 10) / ts_max(close, 240))  -> crowded (family MOM_250_20 already has 4 members (corr 0.58 with MOM_250_20)); Rank IC [0.016, 0.028, 0.0124]; long bp [1.66, 4.6, 0.2]; turnover 0.015
  [N151] HIGH52_Q90_PROXIMITY = (close / ts_quantile(close, 250, 0.9))  -> weak (mean |Rank IC| 0.0054 < 0.015); Rank IC [0.0006, 0.015, 0.0006]
  [N152] SEASONAL_RET_Y1 = delay(ts_mean(returns, 20), 230)  -> weak (mean |Rank IC| 0.0092 < 0.015); Rank IC [0.0081, 0.0143, 0.0051]
  [N152] SEASONAL_IDIO_Y1 = delay(ts_mean(demean(returns), 21), 230)  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [0.0111, 0.0157, 0.0067]
  [N152] SEASONAL_MEDIAN_IDIO_Y1 = delay(ts_median(demean(returns), 21), 229)  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC [0.0137, 0.0194, 0.0112]
  [N153] NEG_MAX_IDIO20 = -(ts_max(demean(returns), 20))  -> short_only (top-quintile excess {'v2019': -1.56, 'v2020': -4.18, 'v2021': 1.12} bp/day: no long-side signal); Rank IC [0.0248, 0.0112, 0.0243]; long bp [-1.56, -4.18, 1.12]; turnover 0.038
  [N153] NEG_IDIO_Q95_60 = -(ts_quantile(demean(returns), 60, 0.95))  -> short_only (top-quintile excess {'v2019': -3.06, 'v2020': -7.09, 'v2021': 1.81} bp/day: no long-side signal); Rank IC [0.0177, 0.0046, 0.0242]; long bp [-3.06, -7.09, 1.81]; turnover 0.01
  [N153] NEG_MAX_PLUS_MIN20 = -((ts_max(returns, 20) + ts_min(returns, 20)))  -> weak (mean |Rank IC| 0.0068 < 0.015); Rank IC [0.0062, 0.0063, 0.0079]
  [N154] NEG_PV_CORR20 = -(ts_corr(close, volume, 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0219, 0.0222, -0.0001]
  [N154] NEG_TSRANK_PV_CORR20 = -(ts_corr(ts_rank(close, 10), ts_rank(volume, 10), 20))  -> accepted; Rank IC [0.0239, 0.0288, 0.0081]; long bp [4.28, 7.33, -2.46]; turnover 0.033
  [N154] NEG_VWAP_DV_CORR40 = -(ts_corr(vwap, dollar_volume, 40))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0257, 0.0288, -0.005]
  [N155] LOWDV_REVERSAL10 = -(ts_sum(where((dollar_volume < ts_median(dollar_volume, 20)), returns, 0), 10))  -> weak (mean |Rank IC| 0.0032 < 0.015); Rank IC [0.0048, 0.0014, 0.0033]
  [N155] LOWVOL_IDIO_REVERSAL20 = -(ts_sum(where((volume < ts_median(volume, 60)), demean(returns), 0), 20))  -> weak (mean |Rank IC| 0.0050 < 0.015); Rank IC [0.0064, 0.0016, 0.0071]
  [N155] INV_ATTN_WEIGHTED_REVERSAL10 = -(ts_mean((demean(returns) * (ts_median(dollar_volume, 20) / dollar_volume)), 10))  -> weak (mean |Rank IC| 0.0133 < 0.015); Rank IC [0.015, 0.0116, 0.0133]
  [N156] NEG_DV_RANGE_CORR60 = -(ts_corr(log(dollar_volume), ((high - low) / vwap), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0002, 0.0202, 0.0005]
  [N156] NEG_DVRANK_RANGERANK_CORR120 = -(ts_corr(rank(dollar_volume), rank(((high - low) / vwap)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0077, 0.0205, -0.008]
  [N156] DV_TREND_MINUS_RANGE_TREND = (rank((ts_mean(dollar_volume, 20) / ts_mean(dollar_volume, 120))) - rank((ts_mean(((high - low) / vwap), 20) / ts_mean(((high - low) / vwap), 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0076, 0.0083, -0.0082]
  [N157] IDIO_RET_DVCHG_CORR60 = ts_corr(demean(returns), delta(log(dollar_volume), 1), 60)  -> correlated (rank correlation 0.78 with UP_MINUS_DOWN_DVCHG60); Rank IC [-0.0204, -0.0183, -0.0102]; long bp [1.1, -0.26, 1.55]; turnover 0.015
  [N157] RANK_RET_DVCHG_CORR120 = ts_corr(rank(returns), rank(pct_change(dollar_volume, 1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0251, -0.0192, 0.0001]
  [N157] UP_MINUS_DOWN_DVCHG60 = (ts_mean(where((demean(returns) > 0), delta(log(dollar_volume), 1), 0), 60) - ts_mean(where((demean(returns) < 0), delta(log(dollar_volume), 1), 0), 60))  -> accepted; Rank IC [-0.0198, -0.0227, -0.01]; long bp [0.18, 2.54, -1.25]; turnover 0.013
  [N158] Q50_IDIO_MOM150_PLUS_DVQRATIO120 = (rank(delay(ts_quantile(demean(returns), 150, 0.5), 20)) + rank((ts_quantile(dollar_volume, 120, 0.2) / ts_quantile(dollar_volume, 120, 0.8))))  -> crowded (family IDIO_MEDIAN_MOM120 already has 4 members (corr 0.67 with IDIO_MEDIAN_MOM120)); Rank IC [0.0289, 0.037, 0.015]; long bp [3.32, 7.99, 1.25]; turnover 0.011
  [N158] CLIP_IDIO_MOM120_MINUS_DVMAD120 = (rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 120), 20)) - rank(ts_mean(abs(delta(log(dollar_volume), 5)), 120)))  -> crowded (family IDIO_MEDIAN_MOM120 already has 4 members (corr 0.67 with IDIO_MEDIAN_MOM120)); Rank IC [0.0304, 0.0376, 0.0157]; long bp [2.49, 10.95, 0.11]; turnover 0.007
  [N158] IQR_IDIO_MOM120_MINUS_DVSTD250 = (rank(delay((ts_quantile(demean(returns), 120, 0.25) + ts_quantile(demean(returns), 120, 0.75)), 20)) - rank(ts_std(log(dollar_volume), 250)))  -> crowded (family QUIET_MOM120_20 already has 4 members (corr 0.63 with IQR_MID_IDIO_MOM120_MINUS_DVSPIK)); Rank IC [0.0276, 0.0389, 0.0045]; long bp [5.52, 10.33, -3.15]; turnover 0.011
  [N159] PULLBACK_TRIM_MOM_PLUS_DVCOMMON120 = ((rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20))) + rank(ts_corr(delta(log(dollar_volume), 1), (delta(log(dollar_volume), 1) - demean(delta(log(dollar_volume), 1))), 120)))  -> unoriginal (structural similarity 1.00 with TRIM_IDIO_MOM150_MINUS_TRIM20)
  [N159] PULLBACK_Q50_MOM_MINUS_DVIDIO_SHARE = ((rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5))) - rank((ts_std(demean(delta(log(dollar_volume), 1)), 60) / ts_std(delta(log(dollar_volume), 1), 60))))  -> unoriginal (structural similarity 1.00 with Q50_IDIO_MOM200_MINUS_Q50_40)
  [N159] PULLBACK_TRIM_MOM_MINUS_IDIO_DVCHG120 = ((rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.015, 0.015), 20))) - rank(ts_std(delta(demean(log(dollar_volume)), 1), 120)))  -> correlated (rank correlation 0.76 with TRIM_IDIO_MOM150_MINUS_TRIM20); Rank IC [0.0381, 0.0292, 0.0162]; long bp [1.92, 0.48, 1.04]; turnover 0.027
  [N160] PULLBACK_Q50_MOM_PLUS_DVRANGE20 = ((rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5))) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))  -> unoriginal (structural similarity 1.00 with Q50_IDIO_MOM200_MINUS_Q50_40)
  [N160] PULLBACK_TRIM_MOM_MINUS_DVCHGSTD20 = ((rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20))) - rank(ts_std(pct_change(dollar_volume, 1), 20)))  -> unoriginal (structural similarity 1.00 with TRIM_IDIO_MOM150_MINUS_TRIM20)
  [N160] PULLBACK_IQR_MOM_PLUS_DVFLOOR = ((rank(delay((ts_quantile(demean(returns), 150, 0.25) + ts_quantile(demean(returns), 150, 0.75)), 30)) - rank(ts_mean(demean(returns), 10))) + rank((ts_min(dollar_volume, 10) / ts_median(dollar_volume, 60))))  -> weak (mean |Rank IC| 0.0149 < 0.015); Rank IC [0.0168, 0.0206, 0.0073]

== Your task (round 17) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x mutate N128: Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built without dollar-volume spikes reflect slow institutio | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 40), 5)) + rank((ts_min(dollar_volume, 10) / ts_max(dollar_volume, 60))))', '(rank(delay((ts_quantile(demean(returns), 120, 0.25) + ts_quantile(demean(returns), 120, 0.75)), 20)) - rank(ts_sum((dollar_volume > (2 * ts_median(dollar_volume, 120))), 120)))', 'delay(ts_mean(where((dollar_volume < (1.5 * ts_median(dollar_volume, 60))), clip(demean(returns), -0.02, 0.02), 0), 90), 10)']
   - 1 x crossover N118 x N22: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
   - 1 x crossover N22 x N27: [Stable, predictable liquidity attracts institutional holders, while erratic trading activi] x [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he]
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
