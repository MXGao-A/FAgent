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

== Library: 51 factors in 23 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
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
  [2] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20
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
  N91 (explore, parent R, round 10): Persistent dispersion of the close around the day's typical price measures how much closing-auction pressure moves the p | tried 3, accepted 0, best |IC| 0.0126
      notes: Close-vwap dispersion kept a positive sign in 2019 and 2021 but was near zero in 2020 (best 0.0126); closing-auction pressure is too faint and 2020-blind to clear the threshold.
  N92 (explore, parent R, round 10): Uncertainty about risk itself (volatility of volatility) is priced: stocks whose volatility jumps around attract specula | tried 3, accepted 0, best |IC| 0.0182
      notes: Vol-of-vol and range CV were strong in 2019-20 (up to 0.029) but flipped slightly in 2021; volatility-of-volatility is regime dependent, not a stable premium.
  N93 (explore, parent R, round 10): Where returns are earned in volume terms reveals who moves the price: when the volume-weighted return is below the equal | tried 3, accepted 0, best |IC| 0.0140
      notes: Volume-weighted minus equal-weighted return had a consistent negative sign (-0.019/-0.013/-0.010) but mean 0.014 just below threshold; the efficiency ratio flipped.
  N94 (explore, parent R, round 10): The noise ratio between close-to-close moves and intraday range measures mean-reverting liquidity provision: stocks that | tried 3, accepted 0, best |IC| 0.0089
      notes: Close-to-close vs range noise ratios were weak (<= 0.0089) or flipped; the noise ratio carries no stable signal.
  N95 (mutate, parent N22, round 10): Instead of the stability of liquidity, its persistence (how slowly shocks to activity and volatility decay) matters: sto | tried 3, accepted 0, best |IC| 0.0097
      notes: Autocorrelation of range, dollar volume and relative volume was positive in 2019-20 but faded or flipped in 2021; persistence of activity shocks is not stably priced.
  N96 (mutate, parent N27, round 10): Instead of volume commonality, the leverage effect matters: stocks whose intraday volatility rises sharply when their pr | tried 3, accepted 1, best |IC| 0.0161
      notes: Only the rank-based return-range correlation over 120 days was accepted (0.024/0.012/0.013); raw and lagged correlations were weak or flipped, so rank transforms are needed for leverage effects.
  N97 (mutate, parent N59, round 10): Instead of conditioning momentum on liquidity, the timing and robustness of idiosyncratic momentum matter: intermediate- | tried 3, accepted 1, best |IC| 0.0266
      notes: Delayed 120d median of idiosyncratic returns was accepted (0.024/0.038/0.018) as a robust momentum; intermediate (lag 120) momentum flipped in 2021 and range scaling diluted it.
  N98 (crossover, parent N59, round 10): Steady idiosyncratic gains (robust to jumps and earned on calm days) are most persistent when current attention is low r | tried 3, accepted 0, best |IC| 0.0313
      notes: Median idiosyncratic momentum minus attention had the best IC (0.034/0.035/0.024) but was crowded into the full MOM_250_20 family (0.57-0.60 with MOM_LOWATTN); needs a shorter horizon or different attention measure.
  N99 (crossover, parent N27, round 10): Stocks whose last attention peak is old and whose trading volume moves independently of the market (low commonality, mea | tried 3, accepted 0, best |IC| 0.0148
      notes: Peak age plus volume idiosyncrasy was a structural copy of DAYS_SINCE_VOLPEAK60, and return-idiosyncrasy variants were just weak (0.0148); peak age dominates any additive combination.
  N100 (crossover, parent N22, round 10): Long-horizon winners are most reliable when their liquidity is stable and has no droughts: stable liquidity marks instit | tried 3, accepted 0, best |IC| 0.0243
      notes: Liquidity stability plus momentum had strong IC (0.023/0.039/0.011) but was crowded into the full DVOL_STABILITY60 or MOM_250_20 families; both ingredients are closed unless transformed.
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
  N122 (explore, parent R, round 13): Downside-risk asymmetry: stocks whose volatility is concentrated on down days (high downside semi-deviation relative to  | tried 3, accepted 0, best |IC| 0.0104
  N123 (explore, parent R, round 13): Accumulation vs distribution: the share of trading volume executed on up days versus down days (on-balance-volume style) | tried 3, accepted 0, best |IC| 0.0104
  N124 (explore, parent R, round 13): Volume at price extremes: breakouts to new 20-day lows on light volume mark seller exhaustion while heavy-volume new low | tried 3, accepted 0, best |IC| 0.0046
  N125 (mutate, parent N118, round 13): Instead of robust return levels plus liquidity smoothness, the multi-day price efficiency matters: stocks whose multi-we | tried 3, accepted 0, best |IC| 0.0045
  N126 (mutate, parent N22, round 13): Instead of the stability of trading volume, the effective bid-ask spread implied by the high-low-close price path (Abdi- | tried 3, accepted 0, best |IC| 0.0104
  N127 (mutate, parent N27, round 13): Instead of commonality of volume with the market, the volume-return dynamics (Llorente et al.) matter: in stocks where h | tried 3, accepted 0, best |IC| 0.0088
  N128 (crossover, parent N118, round 13): Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built without dollar-volume spikes ref | tried 3, accepted 2, best |IC| 0.0234
  N129 (crossover, parent N22, round 13): Quarterly robust idiosyncratic winners are most persistent when their current liquidity is stable on a short (monthly) w | tried 3, accepted 0, best |IC| 0.0270
  N130 (crossover, parent N118, round 13): Robust idiosyncratic momentum persists most in stocks whose trading volume responds to their own news rather than to mar | tried 3, accepted 0, best |IC| 0.0086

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
  delay(ts_sum(demean(returns), 200), 20)
  demean(pct_change(dollar_volume, 1))
  log((volume + 1))
  ts_sum(demean(returns), 200)

== Ledger: 390 candidates: unstable 137, weak 136, accepted 31, correlated 28, unoriginal 17, short_only 16, too_complex 10, crowded 8, invalid 3, empty 3, overused 1 ==

== Previous round (13) ==
  [N121] NEG_IDIO_SKEW120 = -(ts_skew(demean(returns), 120))  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [0.0135, 0.0143, 0.0034]
  [N121] NEG_IDIO_EXTREME_ASYM20 = -((ts_max(demean(returns), 20) + ts_min(demean(returns), 20)))  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [0.0154, 0.0109, 0.0104]
  [N121] NEG_IDIO_TAIL_ASYM_Q120 = -((ts_quantile(demean(returns), 120, 0.95) + ts_quantile(demean(returns), 120, 0.05)))  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC [0.014, 0.0029, 0.0157]
  [N122] DOWN_UP_VOL_RATIO120 = (ts_std(min(returns, 0), 120) / (ts_std(max(returns, 0), 120) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0007, -0.0012, 0.0073]
  [N122] DOWNDAY_RANGE_SHARE60 = (ts_sum(where((returns < 0), log((high / low)), 0), 60) / (ts_sum(log((high / low)), 60) + 0.001))  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [0.0156, 0.0024, 0.0131]
  [N122] IDIO_DOWN_UP_VOL_RATIO250 = (ts_std(min(demean(returns), 0), 250) / (ts_std(max(demean(returns), 0), 250) + 0.0001))  -> weak (mean |Rank IC| 0.0061 < 0.015); Rank IC [0.0091, 0.0056, 0.0035]
  [N123] OBV_SHARE60 = (ts_sum((sign(returns) * dollar_volume), 60) / ts_sum(dollar_volume, 60))  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [-0.015, -0.0012, -0.0149]
  [N123] IDIO_OBV_SHARE120 = (ts_sum((sign(demean(returns)) * volume), 120) / ts_sum(volume, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.006, 0.0132, -0.0014]
  [N123] CLOSE_VWAP_FLOW20 = (ts_sum((sign((close - vwap)) * volume), 20) / ts_sum(volume, 20))  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC [-0.0157, -0.0008, -0.0104]
  [N124] NEWLOW_VOL_SHARE60 = (ts_sum(where((close < delay(ts_min(close, 20), 1)), volume, 0), 60) / ts_sum(volume, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0071, -0.0029, 0.0078]
  [N124] NEWHIGH_VOL_SHARE60 = (ts_sum(where((close > delay(ts_max(close, 20), 1)), volume, 0), 60) / ts_sum(volume, 60))  -> weak (mean |Rank IC| 0.0046 < 0.015); Rank IC [-0.0081, -0.0002, -0.0054]
  [N124] NEWLOW_REL_VOLUME120 = (ts_sum(where((close < delay(ts_min(close, 20), 1)), (volume / ts_median(volume, 60)), 0), 120) / (ts_sum((close < delay(ts_min(close, 20), 1)), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0072, 0.0057, -0.0102]
  [N125] VARIANCE_RATIO5_120 = (ts_std(delta(log(close), 5), 120) / ts_std(returns, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0049, -0.0118, 0.0033]
  [N125] VARIANCE_RATIO20_250 = (ts_std(delta(log(close), 20), 250) / ts_std(returns, 250))  -> invalid (look-back 270 > 252 days)
  [N125] IDIO_VARIANCE_RATIO10_120 = (ts_std(ts_sum(demean(returns), 10), 120) / ts_std(demean(returns), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0007, -0.0018, 0.0063]
  [N126] AR_SPREAD60 = ts_mean((((2 * log(delay(close, 1))) - delay(log((high * low)), 1)) * ((2 * log(delay(close, 1))) - log((high * low)))), 60)  -> weak (mean |Rank IC| 0.0073 < 0.015); Rank IC [0.0078, 0.0064, 0.0076]
  [N126] AR_SPREAD_MEDIAN120 = ts_median((((2 * log(delay(close, 1))) - delay(log((high * low)), 1)) * ((2 * log(delay(close, 1))) - log((high * low)))), 120)  -> weak (mean |Rank IC| 0.0040 < 0.015); Rank IC [0.0046, 0.0034, 0.0039]
  [N126] TWO_DAY_RANGE_OVERLAP60 = ts_median((log((ts_max(high, 2) / ts_min(low, 2))) / ((log((high / low)) + delay(log((high / low)), 1)) + 0.001)), 60)  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [-0.0078, -0.0079, -0.0156]
  [N127] VOLUME_RET_CONTINUATION120 = ts_corr(returns, delay((returns * (volume / ts_mean(volume, 60))), 1), 120)  -> weak (mean |Rank IC| 0.0088 < 0.015); Rank IC [-0.0082, -0.0121, -0.0062]
  [N127] IDIO_VOLUME_RET_CONTINUATION60 = ts_corr(demean(returns), delay((demean(returns) * rank((dollar_volume / ts_mean(dollar_volume, 60)))), 1), 60)  -> weak (mean |Rank IC| 0.0066 < 0.015); Rank IC [-0.0084, -0.0073, -0.0042]
  [N127] RANK_VOLUME_RET_COV120 = ts_cov(rank(returns), delay((rank(returns) * rank((volume / ts_mean(volume, 20)))), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0, 0.0033, -0.0038]
  [N128] TRIM_IDIO_MOM40_PLUS_DVRANGE = (rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 40), 5)) + rank((ts_min(dollar_volume, 10) / ts_max(dollar_volume, 60))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0065, 0.0204, -0.0072]
  [N128] IQR_MID_IDIO_MOM120_MINUS_DVSPIKES = (rank(delay((ts_quantile(demean(returns), 120, 0.25) + ts_quantile(demean(returns), 120, 0.75)), 20)) - rank(ts_sum((dollar_volume > (2 * ts_median(dollar_volume, 120))), 120)))  -> accepted; Rank IC [0.0266, 0.0312, 0.0123]; long bp [3.01, 5.4, 1.48]; turnover 0.017
  [N128] NONSPIKE_CLIPPED_IDIO_MOM90 = delay(ts_mean(where((dollar_volume < (1.5 * ts_median(dollar_volume, 60))), clip(demean(returns), -0.02, 0.02), 0), 90), 10)  -> accepted; Rank IC [0.0159, 0.0293, 0.0079]; long bp [1.09, 7.93, -4.05]; turnover 0.013
  [N129] MEDIAN_IDIO_MOM60_MINUS_DVSTD20 = (rank(delay(ts_median(demean(returns), 60), 10)) - rank(ts_std(log(dollar_volume), 20)))  -> correlated (rank correlation 0.86 with Q50_IDIO_MOM90_PLUS_DVRANGE20); Rank IC [0.0274, 0.0298, 0.0101]; long bp [4.92, 7.72, -3.32]; turnover 0.036
  [N129] MEDIAN_IDIO_MOM60_FADE_STABLE = ((rank(delay(ts_median(demean(returns), 60), 10)) + rank((ts_median(dollar_volume, 120) / ts_mean(dollar_volume, 10)))) - rank(ts_std(log(dollar_volume), 20)))  -> correlated (rank correlation 0.72 with Q50_IDIO_MOM90_PLUS_DVRANGE20); Rank IC [0.0339, 0.0331, 0.0141]; long bp [3.88, 5.13, -1.81]; turnover 0.034
  [N129] MEDIAN_IDIO_MOM60_MINUS_DVCV20 = (rank(delay(ts_median(demean(returns), 60), 10)) - rank((ts_std(dollar_volume, 20) / ts_mean(dollar_volume, 60))))  -> correlated (rank correlation 0.80 with Q50_IDIO_MOM90_PLUS_DVRANGE20); Rank IC [0.027, 0.0311, 0.0153]; long bp [4.62, 8.01, -3.6]; turnover 0.037
  [N130] Q50_IDIO_MOM90_PLUS_VOL_NEWS_SENS = (rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank(ts_corr(log(dollar_volume), abs(demean(returns)), 60)))  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [0.0117, 0.0115, 0.0027]
  [N130] CLIPPED_IDIO_MOM60_MINUS_VOL_TOTAL_SENS = (rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 60), 5)) - rank(ts_corr(log(dollar_volume), abs(returns), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0074, 0.0147, 0.0031]
  [N130] MEDIAN_IDIO_MOM120_PLUS_VOL_NEWS_RANKCORR = (rank(delay(ts_median(demean(returns), 120), 20)) + rank(ts_corr(rank((volume / ts_median(volume, 60))), rank(abs(demean(returns))), 120)))  -> unoriginal (structural similarity 1.00 with IDIO_MEDIAN_MOM120)

== Your task (round 14) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x mutate N128: Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built without dollar-volume spikes reflect slow institutio | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 40), 5)) + rank((ts_min(dollar_volume, 10) / ts_max(dollar_volume, 60))))', '(rank(delay((ts_quantile(demean(returns), 120, 0.25) + ts_quantile(demean(returns), 120, 0.75)), 20)) - rank(ts_sum((dollar_volume > (2 * ts_median(dollar_volume, 120))), 120)))', 'delay(ts_mean(where((dollar_volume < (1.5 * ts_median(dollar_volume, 60))), clip(demean(returns), -0.02, 0.02), 0), 90), 10)']
   - 1 x mutate N22: Stable, predictable liquidity attracts institutional holders, while erratic trading activity marks retail-driven speculation; the stability  | factors: ['-(ts_std(log((dollar_volume + 1)), 60))', '-((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1)))', '(ts_min(volume, 60) / (ts_mean(volume, 60) + 1))']
   - 1 x crossover N128 x N97: [Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built wi] x [Instead of conditioning momentum on liquidity, the timing and robustness of idiosyncratic ]
   - 1 x crossover N118 x N22: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
   - 1 x crossover N118 x N27: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he]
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
