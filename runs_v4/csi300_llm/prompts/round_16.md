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

== Library: 54 factors in 23 families (family size, representative, stats) ==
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
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] HIGHVOL_MINUS_LOWVOL_RET20 = ts_sum(where((volume > ts_mean(volume, 20)), returns, -(returns)), 20) | Rank IC [-0.0187, -0.0131, -0.0148] | long bp [1.82, 0.72, 0.02] | turnover 0.051
  [1] VOL_MKTRET_SENS60 = -(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60)) | Rank IC [-0.0271, -0.0147, -0.021] | long bp [2.65, -0.39, 1.3] | turnover 0.022
  [1] HIGHVOL_IDIO_RET_NEG60 = -(ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 60)) | Rank IC [0.0215, 0.0139, 0.0106] | long bp [1.64, 1.11, -0.45] | turnover 0.015
  [1] VOLRECORD_IDIO_RET120 = -(ts_sum(where((volume >= ts_max(volume, 60)), demean(returns), 0), 120)) | Rank IC [0.0217, 0.0156, 0.0084] | long bp [1.42, 1.33, 1.28] | turnover 0.007
  [1] GAP_COMMONALITY60 = -(ts_corr((open / delay(close, 1)), ((open / delay(close, 1)) - demean((open / delay(close, 1)))), 60)) | Rank IC [-0.024, -0.0069, -0.0145] | long bp [2.74, -3.14, 1.58] | turnover 0.019
  [1] NEG_RANGERANK_STD60 = -(ts_std(rank(((high - low) / close)), 60)) | Rank IC [0.0194, 0.0186, 0.0232] | long bp [2.18, 0.17, 1.57] | turnover 0.008
  [1] NEG_RET_RANGE_RANKCORR120 = -(ts_corr(rank(returns), rank(((high - low) / close)), 120)) | Rank IC [0.0239, 0.0117, 0.0128] | long bp [3.72, -2.73, 1.0] | turnover 0.015
  [1] MEDIAN_IDIO_MOM60_LOWATTN = (rank(delay(ts_median(demean(returns), 60), 10)) - rank((ts_mean(volume, 5) / (ts_mean(volume, 60) + 1)))) | Rank IC [0.0229, 0.021, 0.0148] | long bp [3.48, 2.78, -4.12] | turnover 0.049
  [1] MOM_ACCEL60 = (ts_sum(returns, 60) - delay(ts_sum(returns, 60), 60)) | Rank IC [-0.0127, -0.0133, -0.0195] | long bp [0.72, 5.7, 5.61] | turnover 0.03

== Hypothesis tree (most recent 40 nodes) ==
  N111 (explore, parent R, round 12): Overnight and intraday returns are earned by different clienteles: overnight moves reflect institutional information and | tried 3, accepted 0, best |IC| 0.0108
      notes: Overnight-vs-intraday tug and overnight idio momentum were weak (0.010-0.011) and the intraday idio sum flipped in 2020; the overnight/intraday clientele split is not priced in CSI 300.
  N112 (explore, parent R, round 12): Trend quality matters beyond trend size: prices that rise along a smooth, well-fitted line reflect steady information di | tried 3, accepted 0, best |IC| 0.0140
      notes: Trend R2, residual z-score and fit-plus-slope were all just weak (0.0138-0.0140) with near-zero 2021 IC; trend quality adds little beyond plain momentum.
  N113 (explore, parent R, round 12): The timing of price extremes reveals trend state: stocks whose yearly high is recent and whose yearly low is long past a | tried 3, accepted 0, best |IC| 0.0111
      notes: Timing of 60-250 day price extremes (argmax/argmin, Aroon) flipped sign in every form; extreme-timing of prices carries no stable signal (unlike volume-peak age).
  N114 (explore, parent R, round 12): Capital gains overhang: when the price is above holders' volume-weighted cost basis, the disposition effect creates sell | tried 3, accepted 0, best |IC| 0.0131
      notes: Capital-gains-overhang (price vs volume-weighted cost basis) flipped sign at 60 and 120 days and the term gap was weak (0.0131); the disposition effect is not stably priced.
  N115 (mutate, parent N22, round 12): Instead of the stability of trading activity, the smoothness of overnight price discovery matters: stocks that frequentl | tried 3, accepted 0, best |IC| 0.0098
      notes: Gap frequency, gap variance share and gap rank mean were weak or flipped (best 0.0098, 2021-driven); overnight smoothness is not a useful liquidity proxy.
  N116 (mutate, parent N27, round 12): Instead of volume commonality, the speed of price adjustment matters: stocks with positive daily return autocorrelation  | tried 3, accepted 0, best |IC| 0.0088
      notes: Raw, idiosyncratic and rank return autocorrelations were all weak (<= 0.0088); daily price-adjustment speed is not priced, unconditional autocorrelation is a dead end.
  N117 (mutate, parent N110, round 12): Instead of idiosyncratic momentum plus attention, the long-horizon level of idiosyncratic risk matters: among large caps | tried 3, accepted 0, best |IC| 0.0122
      notes: Long-horizon idiosyncratic risk level (std, abs mean, 90% tail) was 2021-driven and near zero or flipped in 2020; idiosyncratic volatility level is not a stable premium.
  N118 (crossover, parent N22, round 12): Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth o | tried 3, accepted 2, best |IC| 0.0250
      notes: Two accepted: Q50 idio momentum + 20d dollar-volume min/max range (0.027/0.028/0.012) and clipped idio momentum - DV change std (0.016/0.023/0.012); the DV-peak version was 0.71 correlated with VOLPEAK_AGE_SMOOTH_MOM, both accepted ones have weak/negative 2021 long bp.
  N119 (crossover, parent N97, round 12): Idiosyncratic gains earned robustly (clipped or by frequency) and only on calm-liquidity days at a quarterly horizon ref | tried 3, accepted 1, best |IC| 0.0217
      notes: Q50 idio momentum minus 60d spike count accepted (0.020/0.033/0.012) but 2021 long bp negative; calm-day clipped mean was weak (0.0138) and calm up-day balance flipped in 2021, so gating by below-median days loses too much information.
  N120 (crossover, parent N27, round 12): Idiosyncratic returns earned on days when a stock's trading activity moved against the market (stock-specific quiet) per | tried 3, accepted 0, best |IC| 0.0157
      notes: Market-opposed quiet-day ideas hit an over-used sub-formula, depth limits, or were 0.73 correlated with HIGHVOL_IDIO_RET_NEG60; volume-change commonality needs a shallower formulation.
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
  N142 (explore, parent R, round 15): The ratio of close-to-close volatility to intraday range volatility separates information-driven price moves (closes tra | tried 3, accepted 0, best |IC| 0.0070
  N143 (explore, parent R, round 15): Frog-in-the-pan: idiosyncratic trends built from many small same-direction days (continuous information) are under-react | tried 3, accepted 0, best |IC| 0.0130
  N144 (explore, parent R, round 15): Volatility-of-volatility: stocks whose risk level itself is unstable carry uncertainty that lottery-seeking investors ov | tried 3, accepted 0, best |IC| 0.0155
  N145 (mutate, parent N138, round 15): Instead of the level of robust idiosyncratic returns, the persistence of trading activity matters: when a stock's liquid | tried 3, accepted 0, best |IC| 0.0156
  N146 (mutate, parent N118, round 15): Instead of liquidity smoothness, the price impact of trading in cross-sectional rank form matters: stocks whose prices m | tried 3, accepted 0, best |IC| 0.0156
  N147 (mutate, parent N128, round 15): Instead of jump-robust return levels, volatility clustering matters: stocks whose idiosyncratic risk clusters (shock day | tried 3, accepted 0, best |IC| 0.0140
  N148 (crossover, parent N128, round 15): Jump-robust idiosyncratic winners are most persistent when their liquidity changes move with market-wide liquidity, i.e. | tried 3, accepted 1, best |IC| 0.0278
  N149 (crossover, parent N118, round 15): Robust idiosyncratic momentum persists most when the stock suffers few idiosyncratic liquidity shocks, measured after re | tried 3, accepted 0, best |IC| 0.0270
  N150 (crossover, parent N27, round 15): Quarterly robust idiosyncratic winners with fading attention keep drifting when their liquidity is market-synchronised r | tried 3, accepted 0, best |IC| 0.0265

== Over-used sub-formulas (rejected) ==
  ((high - low) + (0.001 * close))
  ((high - low) / close)
  (1.5 * ts_mean(volume, 20))
  (delay(close, 20) / delay(close, 250))
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(volume, 120) + 1)
  (ts_mean(volume, 20) + 1)
  (ts_mean(volume, 60) + 1)
  (volume > (1.5 * ts_mean(volume, 20)))
  demean(pct_change(dollar_volume, 1))
  log((close / open))
  log((high / low))
  log((volume + 1))
  ts_sum(demean(returns), 120)

== Ledger: 450 candidates: unstable 163, weak 149, correlated 35, accepted 34, short_only 23, unoriginal 17, crowded 12, too_complex 10, invalid 3, empty 3, overused 1 ==

== Previous round (15) ==
  [N141] LIQ_LEVEL_MEDIAN120 = log(ts_median(dollar_volume, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0153, 0.018, -0.0076]
  [N141] LIQ_RANK_MEAN250 = ts_mean(rank(dollar_volume), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0186, 0.0159, -0.0079]
  [N141] LIQ_LEVEL_MINUS_VOL120 = (rank(ts_mean(dollar_volume, 120)) - rank(ts_std(returns, 120)))  -> short_only (top-quintile excess {'v2019': -0.17, 'v2020': -2.98, 'v2021': -1.8} bp/day: no long-side signal); Rank IC [0.0168, 0.0122, 0.0182]; long bp [-0.17, -2.98, -1.8]; turnover 0.001
  [N142] CC_TO_RANGE_VOL60 = (ts_std(returns, 60) / (ts_mean(((high - low) / vwap), 60) + 0.001))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0009, -0.0084, -0.0091]
  [N142] ABSRET_TO_RANGE120 = (ts_mean(abs(returns), 120) / (ts_mean(((high - low) / vwap), 120) + 0.001))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0061, -0.012, -0.0152]
  [N142] RANK_IDIOMOVE_MINUS_RANGE60 = ts_mean((rank(abs(demean(returns))) - rank(((high - low) / vwap))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0013, -0.0101, 0.0192]
  [N143] IDIO_INFO_CONTINUITY120 = (sign(ts_sum(demean(returns), 120)) * (ts_mean((demean(returns) > 0), 120) - ts_mean((demean(returns) < 0), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0018, -0.0082, -0.0029]
  [N143] FIP_IDIO_MOM120 = (rank(delay(ts_sum(demean(returns), 120), 20)) + rank((sign(ts_sum(demean(returns), 120)) * (ts_mean((demean(returns) > 0), 120) - ts_mean((demean(returns) < 0), 120)))))  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [0.0112, 0.02, 0.0078]
  [N143] IDIO_EFFICIENCY_RATIO120 = delay((ts_sum(demean(returns), 120) / (ts_sum(abs(demean(returns)), 120) + 0.001)), 10)  -> weak (mean |Rank IC| 0.0096 < 0.015); Rank IC [0.0044, 0.021, 0.0035]
  [N144] NEG_VOLOFVOL_CV120 = -((ts_std(ts_std(returns, 10), 120) / (ts_mean(ts_std(returns, 10), 120) + 0.0001)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0115, 0.0187, -0.0012]
  [N144] NEG_RANGE_CV120 = -((ts_std(((high - low) / vwap), 120) / (ts_mean(((high - low) / vwap), 120) + 0.0001)))  -> crowded (family DVOL_STABILITY60 already has 4 members (corr 0.61 with DVOL_CV120)); Rank IC [0.0196, 0.0263, 0.0006]; long bp [5.51, 9.44, 0.77]; turnover 0.004
  [N144] NEG_IDIO_ABS_CV60 = -((ts_std(abs(demean(returns)), 60) / (ts_mean(abs(demean(returns)), 60) + 0.0001)))  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC [0.01, 0.0126, 0.0045]
  [N145] DV_AUTOCORR120 = ts_corr(log(dollar_volume), delay(log(dollar_volume), 1), 120)  -> correlated (rank correlation -0.72 with DVOL_CV120); Rank IC [-0.0185, -0.0246, -0.0037]; long bp [3.57, 7.22, 0.58]; turnover 0.003
  [N145] DVCHG_AUTOCORR60 = ts_corr(delta(log(dollar_volume), 1), delay(delta(log(dollar_volume), 1), 1), 60)  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [-0.0134, -0.0195, -0.01]
  [N145] DV_RANK_PERSIST60 = ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0018, -0.0083, 0.007]
  [N146] NEG_RANK_ILLIQ120 = -(ts_mean((rank(abs(returns)) - rank(dollar_volume)), 120))  -> weak (mean |Rank IC| 0.0133 < 0.015); Rank IC [0.0179, 0.0168, 0.0053]
  [N146] NEG_MEDIAN_ILLIQ_RANK60 = -((rank(ts_median(abs(demean(returns)), 60)) - rank(ts_median(dollar_volume, 60))))  -> short_only (top-quintile excess {'v2019': -0.79, 'v2020': -2.05, 'v2021': -3.69} bp/day: no long-side signal); Rank IC [0.0194, 0.0133, 0.0142]; long bp [-0.79, -2.05, -3.69]; turnover 0.007
  [N146] NEG_ILLIQ_TERM20_120 = -((ts_mean((abs(returns) / dollar_volume), 20) / ts_mean((abs(returns) / dollar_volume), 120)))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [-0.0092, -0.0118, -0.0125]
  [N147] IDIO_VOL_CLUSTER120 = ts_corr(abs(demean(returns)), delay(abs(demean(returns)), 1), 120)  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [-0.0149, -0.0246, -0.0026]
  [N147] RANGE_CLUSTER60 = ts_corr(((high - low) / vwap), delay(((high - low) / vwap), 1), 60)  -> weak (mean |Rank IC| 0.0106 < 0.015); Rank IC [-0.0144, -0.0158, -0.0016]
  [N147] RANGE_RANK_CLUSTER120 = ts_corr(rank(((high - low) / vwap)), delay(rank(((high - low) / vwap)), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0082, -0.0262, 0.0058]
  [N148] IQR_IDIO_MOM120_PLUS_DVCOMMON60 = (rank(delay((ts_quantile(demean(returns), 120, 0.25) + ts_quantile(demean(returns), 120, 0.75)), 20)) + rank(ts_corr(delta(log(dollar_volume), 1), (delta(log(dollar_volume), 1) - demean(delta(log(dollar_volume), 1))), 60)))  -> correlated (rank correlation 0.93 with TRIM_IDIO_MOM120_MINUS_DVIDIO_SH); Rank IC [0.032, 0.0267, 0.0238]; long bp [2.71, 3.5, 0.07]; turnover 0.018
  [N148] TRIM_IDIO_MOM120_MINUS_DVIDIO_SHARE = (rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 120), 20)) - rank((ts_std(demean(delta(log(dollar_volume), 1)), 60) / ts_std(delta(log(dollar_volume), 1), 60))))  -> accepted; Rank IC [0.0327, 0.0269, 0.0239]; long bp [2.09, 2.86, 0.95]; turnover 0.015
  [N148] Q50_IDIO_MOM150_PLUS_DVCOMMON120 = (rank(delay(ts_quantile(demean(returns), 150, 0.5), 30)) + rank(ts_corr(delta(log(dollar_volume), 1), (delta(log(dollar_volume), 1) - demean(delta(log(dollar_volume), 1))), 120)))  -> correlated (rank correlation 0.75 with TRIM_IDIO_MOM120_MINUS_DVIDIO_SH); Rank IC [0.0314, 0.0214, 0.0238]; long bp [2.44, -1.07, 2.15]; turnover 0.012
  [N149] Q50_IDIO_MOM90_MINUS_IDIO_DVSHOCK60 = (rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) - rank(ts_std(demean(delta(log(dollar_volume), 1)), 60)))  -> correlated (rank correlation 0.73 with CLIPPED_IDIO_MOM90_MINUS_DVCHG_S); Rank IC [0.0273, 0.0249, 0.0184]; long bp [3.04, 0.85, -1.37]; turnover 0.017
  [N149] CLIP_IDIO_MOM120_MINUS_IDIO_DVRANGE20 = (rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 120), 20)) - rank((ts_max(demean(log(dollar_volume)), 20) - ts_min(demean(log(dollar_volume)), 20))))  -> correlated (rank correlation 0.71 with Q50_IDIO_MOM90_PLUS_DVRANGE20); Rank IC [0.034, 0.0324, 0.0147]; long bp [2.96, 5.4, -3.18]; turnover 0.033
  [N149] Q60_IDIO_MOM120_MINUS_DVRANK_CHURN60 = (rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank(ts_std(delta(rank(dollar_volume), 1), 60)))  -> crowded (family DVOL_STABILITY60 already has 4 members (corr 0.59 with DVOL_RANK_STABILITY60)); Rank IC [0.0239, 0.0323, 0.0106]; long bp [5.46, 9.07, 1.55]; turnover 0.01
  [N150] DVCOMMON60_MINUS_ATTN5_60 = (rank(ts_corr(delta(log(dollar_volume), 1), (delta(log(dollar_volume), 1) - demean(delta(log(dollar_volume), 1))), 60)) - rank((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))))  -> short_only (top-quintile excess {'v2019': -0.29, 'v2020': -4.94, 'v2021': 0.06} bp/day: no long-side signal); Rank IC [0.0277, 0.0085, 0.0246]; long bp [-0.29, -4.94, 0.06]; turnover 0.034
  [N150] MEDIAN_IDIO_MOM90_MINUS_REL_ATTN = (rank(delay(ts_median(demean(returns), 90), 10)) - rank((ts_mean(rank(dollar_volume), 5) - ts_mean(rank(dollar_volume), 60))))  -> correlated (rank correlation 0.83 with MEDIAN_IDIO_MOM60_LOWATTN); Rank IC [0.0303, 0.0229, 0.0211]; long bp [3.79, 0.54, -0.39]; turnover 0.041
  [N150] MEDIAN_IDIO_MOM90_CALMRANK_LOWATTN = ((rank(delay(ts_median(demean(returns), 90), 10)) - rank(ts_std(delta(rank(dollar_volume), 1), 60))) - rank((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))))  -> correlated (rank correlation 0.70 with MEDIAN_IDIO_MOM60_LOWATTN); Rank IC [0.0317, 0.0253, 0.0225]; long bp [4.13, 1.11, -0.34]; turnover 0.027

== Your task (round 16) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x mutate N128: Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built without dollar-volume spikes reflect slow institutio | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 40), 5)) + rank((ts_min(dollar_volume, 10) / ts_max(dollar_volume, 60))))', '(rank(delay((ts_quantile(demean(returns), 120, 0.25) + ts_quantile(demean(returns), 120, 0.75)), 20)) - rank(ts_sum((dollar_volume > (2 * ts_median(dollar_volume, 120))), 120)))', 'delay(ts_mean(where((dollar_volume < (1.5 * ts_median(dollar_volume, 60))), clip(demean(returns), -0.02, 0.02), 0), 90), 10)']
   - 1 x crossover N118 x N22: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
   - 1 x crossover N138 x N27: [Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is m] x [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he]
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
