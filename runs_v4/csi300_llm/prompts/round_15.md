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

== Library: 53 factors in 23 families (family size, representative, stats) ==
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
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] MKT_CORR60 = -(ts_corr(returns, (returns - demean(returns)), 60)) | Rank IC [-0.0228, -0.0085, -0.017] | long bp [2.32, -1.99, 1.14] | turnover 0.013
        also: VOLCHG_COMMONALITY60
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
  N101 (explore, parent R, round 11): Return seasonality: stocks tend to repeat their relative performance in the same calendar month of the previous year bec | tried 3, accepted 0, best |IC| 0.0108
      notes: Same-month-last-year seasonality was positive every year but weak (0.008-0.011, only 2020 above 0.015); annual return seasonality is too faint in CSI 300.
  N102 (explore, parent R, round 11): Price-volume co-movement: when rising prices come with rising volume the move is crowded speculation, while prices risin | tried 3, accepted 0, best |IC| 0.0135
      notes: Price-volume correlation measures were strong in 2019-20 (0.017-0.029) but all flipped in 2021; price-volume co-movement is regime dependent.
  N103 (explore, parent R, round 11): Trend acceleration: stocks whose recent medium-term gains exceed their earlier gains are in an improving fundamental pha | tried 3, accepted 1, best |IC| 0.0152
      notes: Raw 60d-minus-previous-60d return acceleration was accepted with negative sign (reversal of acceleration) and positive long bp; idiosyncratic and slope-curvature versions were unstable or weak.
  N104 (explore, parent R, round 11): Drawdown resilience: stocks that avoid deep and long drawdowns are supported by patient institutional buyers who step in | tried 3, accepted 0, best |IC| 0.0204
      notes: Drawdown resilience had stable positive IC (0.010-0.027) but was short-only in 2019 for all three forms; shallow drawdowns flag losers to avoid rather than winners.
  N105 (mutate, parent N22, round 11): Instead of the stability of liquidity, the price impact of trading (Amihud illiquidity) and its asymmetry between up and | tried 3, accepted 0, best |IC| 0.0143
      notes: Amihud illiquidity had a consistent negative sign (-0.021/-0.017/-0.005) but mean just below 0.015 and fading in 2021; up/down asymmetry flipped.
  N106 (mutate, parent N27, round 11): Instead of volume commonality with the market, the intraday direction of heavy trading matters: when high relative volum | tried 3, accepted 0, best |IC| 0.0000
      notes: All three heavy-volume intraday-return factors were structural copies of ROC0 because they embed (close - open) / open; intraday return must be written in a different form.
  N107 (mutate, parent N97, round 11): Instead of the timing of return sums, anchoring on the 52-week high matters: investors under-react to news for stocks ne | tried 3, accepted 0, best |IC| 0.0224
      notes: 52-week-high proximity was weak unlagged (0.0115); the lagged version had good IC but was crowded into MOM_250_20; anchoring is just another momentum proxy here.
  N108 (crossover, parent N22, round 11): Robust idiosyncratic momentum is most reliable when it is earned with stable, non-spiky liquidity: steady institutional  | tried 3, accepted 0, best |IC| 0.0254
      notes: Clipped calm-day idio momentum was 0.75 correlated with IDIO_MEDIAN_MOM120 and multiplicative gates around the median were structural copies; needs different statistic and horizon with additive rank combination.
  N109 (crossover, parent N27, round 11): Long-horizon winners are most persistent when attention is falling and their trading volume is idiosyncratic (moves with | tried 3, accepted 0, best |IC| 0.0099
      notes: Adding volume idiosyncrasy (corr of volume with its rank) to momentum was unstable or weak; that idiosyncrasy measure is a harmful ingredient.
  N110 (crossover, parent N97, round 11): Robust idiosyncratic momentum at shorter, quarterly horizons combined with fading attention identifies under-reacted win | tried 3, accepted 1, best |IC| 0.0278
      notes: Quarterly median idio momentum minus 5/60 attention ratio was accepted (0.023/0.021/0.015) but long bp negative in 2021; quantile-0.25 version had strong IC (~0.03) but was short-only.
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
  N132 (explore, parent R, round 14): Long-horizon growth in a stock's trading activity relative to its own yearly norm marks rising institutional interest an | tried 3, accepted 0, best |IC| 0.0064
  N133 (explore, parent R, round 14): How a stock trades after a weak opening reveals support: stocks that recover intraday after gapping down have patient bu | tried 3, accepted 0, best |IC| 0.0100
  N134 (explore, parent R, round 14): Idiosyncratic performance on market-down days measures defensive institutional support; stocks that outperform when the  | tried 3, accepted 0, best |IC| 0.0037
  N135 (mutate, parent N118, round 14): Instead of return levels plus liquidity smoothness, the volatility term structure matters: stocks whose current volatili | tried 3, accepted 0, best |IC| 0.0152
  N136 (mutate, parent N128, round 14): Instead of firm-specific return levels, the intraday shadow structure matters: long lower shadows show buyers defending  | tried 3, accepted 0, best |IC| 0.0076
  N137 (mutate, parent N22, round 14): Instead of the stability of trading activity, the asymmetry of large price jumps matters: stocks with more large up-jump | tried 3, accepted 0, best |IC| 0.0069
  N138 (crossover, parent N128, round 14): Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock ha | tried 3, accepted 2, best |IC| 0.0277
  N139 (crossover, parent N118, round 14): Robust idiosyncratic momentum persists most when liquidity has no droughts over a long window and intraday volatility is | tried 3, accepted 0, best |IC| 0.0292
  N140 (crossover, parent N118, round 14): Robust idiosyncratic momentum persists most for stocks whose returns and liquidity are driven by their own information r | tried 3, accepted 0, best |IC| 0.0081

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
  (volume < ts_mean(volume, 20))
  (volume > (1.5 * ts_mean(volume, 20)))
  demean(pct_change(dollar_volume, 1))
  log((close / open))
  log((high / low))
  log((volume + 1))

== Ledger: 420 candidates: unstable 154, weak 141, accepted 33, correlated 28, short_only 20, unoriginal 17, too_complex 10, crowded 10, invalid 3, empty 3, overused 1 ==

== Previous round (14) ==
  [N131] CLV_MEAN60 = ts_mean(((log((close / low)) - log((high / close))) / (log((high / low)) + 0.001)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0087, 0.0119, -0.0088]
  [N131] CLV_RANK_MEDIAN120 = ts_median(rank(((log((close / low)) - log((high / close))) / (log((high / low)) + 0.001))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0045, 0.0164, -0.0021]
  [N131] CLV_DECAY40 = decay_linear(((log((close / low)) - log((high / close))) / (log((high / low)) + 0.001)), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0159, 0.0008, -0.014]
  [N132] DV_GROWTH60_250 = log((ts_mean(dollar_volume, 60) / ts_mean(dollar_volume, 250)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0057, 0.0034, -0.007]
  [N132] DV_RANK_SLOPE120 = ts_slope(rank(dollar_volume), 120)  -> weak (mean |Rank IC| 0.0064 < 0.015); Rank IC [-0.008, -0.0041, -0.007]
  [N132] DV_MEDIAN_GROWTH_YOY = log((ts_median(dollar_volume, 60) / delay(ts_median(dollar_volume, 60), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0067, 0.0074, -0.0048]
  [N133] WEAKOPEN_RECOVERY60 = ts_mean(where((open < delay(close, 1)), log((close / open)), 0), 60)  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [-0.0173, -0.0008, -0.012]
  [N133] STRONGOPEN_HOLD60 = ts_mean(where((open > delay(close, 1)), log((close / open)), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0097, 0.0088, -0.0099]
  [N133] OPEN_RECOVERY_ASYM120 = (ts_sum(where((open < delay(close, 1)), log((close / open)), 0), 120) - ts_sum(where((open > delay(close, 1)), log((close / open)), 0), 120))  -> weak (mean |Rank IC| 0.0057 < 0.015); Rank IC [-0.0067, -0.0081, -0.0024]
  [N134] DOWNMKT_IDIO_RET120 = ts_mean(where((returns < demean(returns)), demean(returns), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0074, 0.0025, 0.0013]
  [N134] DOWNMKT_RANK_MEAN120 = ts_mean(where((returns < demean(returns)), rank(returns), 0.5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0048, 0.0076, 0.0084]
  [N134] DOWN_MINUS_UP_MKT_IDIO120 = (ts_sum(where((returns < demean(returns)), demean(returns), 0), 120) - ts_sum(where((returns > demean(returns)), demean(returns), 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0085, -0.0067, 0.0067]
  [N135] RANGE_TERM10_120 = -((ts_mean(log((high / low)), 10) / (ts_mean(log((high / low)), 120) + 0.001)))  -> short_only (top-quintile excess {'v2019': -2.97, 'v2020': -3.83, 'v2021': -2.68} bp/day: no long-side signal); Rank IC [0.0204, 0.0153, 0.0094]; long bp [-2.97, -3.83, -2.68]; turnover 0.034
  [N135] IDIO_VOL_TERM20_120 = -((ts_std(demean(returns), 20) / (ts_std(demean(returns), 120) + 0.0001)))  -> short_only (top-quintile excess {'v2019': 0.37, 'v2020': -6.09, 'v2021': 0.68} bp/day: no long-side signal); Rank IC [0.0225, 0.0083, 0.0149]; long bp [0.37, -6.09, 0.68]; turnover 0.038
  [N135] RANGE_RANK_COMPRESSION = (ts_mean(rank(log((high / low))), 120) - ts_mean(rank(log((high / low))), 20))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0187, 0.0116, 0.0121]
  [N136] SHADOW_SUPPORT120 = (ts_mean(log((min(open, close) / low)), 120) - ts_mean(log((high / max(open, close))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0041, 0.0049, -0.0049]
  [N136] NEG_UPPER_SHADOW_SHARE60 = -(ts_median((log((high / max(open, close))) / (log((high / low)) + 0.001)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.001, -0.0051, -0.0092]
  [N136] LOWER_SHADOW_RANK60 = ts_mean(rank(log((min(open, close) / low))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0076, 0.0057, -0.0208]
  [N137] JUMP_ASYM120 = (ts_sum((returns > 0.05), 120) - ts_sum((returns < -0.05), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0049, 0.0027, -0.0164]
  [N137] IDIO_JUMP_ASYM120 = (ts_sum((demean(returns) > 0.04), 120) - ts_sum((demean(returns) < -0.04), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0119, 0.0015, -0.0102]
  [N137] DELAYED_IDIO_JUMP_ASYM200 = delay((ts_sum((demean(returns) > 0.03), 200) - ts_sum((demean(returns) < -0.03), 200)), 20)  -> weak (mean |Rank IC| 0.0058 < 0.015); Rank IC [0.0068, 0.0075, 0.003]
  [N138] TRIM_IDIO_MOM150_MINUS_TRIM20 = (rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))  -> accepted; Rank IC [0.0329, 0.027, 0.0137]; long bp [1.87, 3.58, 0.6]; turnover 0.046
  [N138] Q50_IDIO_MOM200_MINUS_Q50_40 = (rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))  -> accepted; Rank IC [0.0181, 0.0239, 0.0139]; long bp [1.57, 5.85, 2.0]; turnover 0.049
  [N138] Q75_IDIO_MOM120_MINUS_IDIO_STD = (rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))  -> crowded (family QUIET_MOM120_20 already has 4 members (corr 0.66 with IQR_MID_IDIO_MOM120_MINUS_DVSPIK)); Rank IC [0.0283, 0.0338, 0.0209]; long bp [-0.27, 1.54, 0.43]; turnover 0.02
  [N139] Q40_IDIO_MOM60_PLUS_DVFLOOR120 = (rank(delay(ts_quantile(demean(returns), 60, 0.4), 5)) + rank((ts_min(dollar_volume, 120) / ts_median(dollar_volume, 120))))  -> short_only (top-quintile excess {'v2019': -1.09, 'v2020': 0.59, 'v2021': -1.7} bp/day: no long-side signal); Rank IC [0.0181, 0.0184, 0.0126]; long bp [-1.09, 0.59, -1.7]; turnover 0.021
  [N139] Q50_IDIO_MOM100_MINUS_RANGESTD20 = (rank(delay(ts_quantile(demean(returns), 100, 0.5), 15)) - rank(ts_std(log((high / low)), 20)))  -> short_only (top-quintile excess {'v2019': -0.22, 'v2020': -1.92, 'v2021': -0.46} bp/day: no long-side signal); Rank IC [0.029, 0.0328, 0.0259]; long bp [-0.22, -1.92, -0.46]; turnover 0.027
  [N139] CLIPPED_IDIO_MOM120_MINUS_DV_RANGE_CORR = (rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 120), 20)) - rank(ts_corr(log(dollar_volume), log((high / low)), 60)))  -> crowded (family IDIO_MEDIAN_MOM120 already has 4 members (corr 0.57 with IDIO_MEDIAN_MOM120)); Rank IC [0.0157, 0.0364, 0.0088]; long bp [2.49, 12.1, 1.39]; turnover 0.014
  [N140] Q50_IDIO_MOM90_PLUS_IDIO_SHARE120 = (rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank(ts_corr(returns, demean(returns), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0063, 0.0176, -0.0082]
  [N140] CLIPPED_IDIO_MOM60_PLUS_RANGE_IDIO_SHARE = (rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 60), 5)) + rank(ts_corr(log((high / low)), demean(log((high / low))), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0105, 0.003, -0.0168]
  [N140] MEDIAN_IDIO_MOM100_PLUS_DV_IDIO_SHARE = (rank(delay(ts_median(demean(returns), 100), 15)) + rank(ts_corr(log(dollar_volume), demean(log(dollar_volume)), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0038, 0.0023, 0.0043]

== Your task (round 15) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x mutate N128: Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built without dollar-volume spikes reflect slow institutio | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 40), 5)) + rank((ts_min(dollar_volume, 10) / ts_max(dollar_volume, 60))))', '(rank(delay((ts_quantile(demean(returns), 120, 0.25) + ts_quantile(demean(returns), 120, 0.75)), 20)) - rank(ts_sum((dollar_volume > (2 * ts_median(dollar_volume, 120))), 120)))', 'delay(ts_mean(where((dollar_volume < (1.5 * ts_median(dollar_volume, 60))), clip(demean(returns), -0.02, 0.02), 0), 90), 10)']
   - 1 x crossover N128 x N27: [Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built wi] x [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he]
   - 1 x crossover N118 x N27: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he]
   - 1 x crossover N27 x N110: [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he] x [Robust idiosyncratic momentum at shorter, quarterly horizons combined with fading attentio]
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
