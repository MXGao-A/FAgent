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

== Library: 49 factors in 23 families (family size, representative, stats) ==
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
  [3] QUIET_MOM120_20 = delay(ts_sum(where((volume < ts_mean(volume, 20)), returns, 0), 100), 20) | Rank IC [0.0133, 0.0268, 0.0105] | long bp [0.03, 6.17, -2.33] | turnover 0.01
        also: STABLEDV_DAY_IDIO_MOM, CALM_MOM120_MINUS_SPIKEFREQ
  [3] IDIO_MEDIAN_MOM120 = delay(ts_median(demean(returns), 120), 20) | Rank IC [0.0241, 0.0376, 0.018] | long bp [4.0, 11.99, -0.21] | turnover 0.021
        also: Q50_IDIO_MOM90_PLUS_DVRANGE20, CLIPPED_IDIO_MOM90_MINUS_DVCHG_S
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
  N81 (explore, parent R, round 9): Persistent upper shadows (prices pushed up intraday but sold back by the close) reveal supply overhang from trapped hold | tried 3, accepted 0, best |IC| 0.0054
      notes: Upper-shadow and shadow-balance measures were weak (|IC| <= 0.0054) or flipped sign; trapped-holder supply overhang from upper shadows carries no stable signal.
  N82 (explore, parent R, round 9): Market depth shows in how much the price range expands when trading activity rises: in deep markets abnormal volume is a | tried 3, accepted 0, best |IC| 0.0073
      notes: Range-volume depth measures (correlation, rank difference, abs-return/volume rank correlation) all flipped sign with |IC| < 0.01; market depth via range expansion is not priced.
  N83 (explore, parent R, round 9): A stock's current volatility relative to its own history (its volatility regime) predicts returns: stocks in a calm regi | tried 3, accepted 0, best |IC| 0.0151
      notes: Volatility-regime factors had stable positive IC (0.014-0.024) but range regimes were short-only and return-vol ts_rank was just weak (0.0139); calm regimes identify losers to avoid, not winners.
  N84 (explore, parent R, round 9): Where the open sits inside the daily range measures opening-auction pricing quality: opens near the day's low mean the a | tried 3, accepted 0, best |IC| 0.0089
      notes: Open position within the range flipped sign and the open-high/low asymmetry was weak (0.0089); opening-auction pricing quality adds nothing.
  N85 (mutate, parent N22, round 9): Instead of the stability of liquidity, its drift in cross-sectional share matters: stocks gaining share of market tradin | tried 3, accepted 0, best |IC| 0.0179
      notes: Dollar-volume share drift had a stable sign but was weak (0.0140) and the ts_rank level was short-only; rising liquidity share marks losers rather than winners.
  N86 (mutate, parent N27, round 9): Instead of volume commonality, price synchronicity matters: stocks whose returns are mostly idiosyncratic carry more fir | tried 3, accepted 0, best |IC| 0.0100
      notes: Idiosyncratic-share (synchronicity) measures had a consistent negative sign but were weak (0.004-0.010) and 2019-driven; price synchronicity is not priced in CSI 300.
  N87 (mutate, parent N59, round 9): Instead of liquidity-filtered long-horizon momentum, the consistency of medium-horizon cross-sectional relative strength | tried 3, accepted 0, best |IC| 0.0145
      notes: Relative-strength rank mean and slope were weak (0.0112, 0.0145) and the rank-comparison frequency came out empty; avoid comparisons on rank outputs.
  N88 (crossover, parent N59, round 9): Momentum quality is the part of idiosyncratic return earned on calm-liquidity days relative to heavy-volume days: trends | tried 3, accepted 1, best |IC| 0.0209
      notes: Calm-minus-spike-frequency momentum was accepted (IC 0.028/0.026/0.009) with negative 2021 long bp; the calm-minus-loud sum was just weak (0.0149) and the efficiency ratio flipped in 2021.
  N89 (crossover, parent N22, round 9): A liquidity drought followed by no new attention peak marks neglected stocks: the gap between the age of the last activi | tried 3, accepted 1, best |IC| 0.0166
      notes: Peak-age minus trough-age was accepted with positive long bp in all years; the gated version was empty and the product with min-share flipped, so additive rank forms work best.
  N90 (crossover, parent N27, round 9): Idiosyncratic momentum is most persistent in low-synchronicity stocks, where prices are driven by firm-specific informat | tried 3, accepted 0, best |IC| 0.0078
      notes: Combining idiosyncratic momentum with synchronicity diluted it to |IC| <= 0.008 or flipped; synchronicity is a harmful ingredient.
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
  N112 (explore, parent R, round 12): Trend quality matters beyond trend size: prices that rise along a smooth, well-fitted line reflect steady information di | tried 3, accepted 0, best |IC| 0.0140
  N113 (explore, parent R, round 12): The timing of price extremes reveals trend state: stocks whose yearly high is recent and whose yearly low is long past a | tried 3, accepted 0, best |IC| 0.0111
  N114 (explore, parent R, round 12): Capital gains overhang: when the price is above holders' volume-weighted cost basis, the disposition effect creates sell | tried 3, accepted 0, best |IC| 0.0131
  N115 (mutate, parent N22, round 12): Instead of the stability of trading activity, the smoothness of overnight price discovery matters: stocks that frequentl | tried 3, accepted 0, best |IC| 0.0098
  N116 (mutate, parent N27, round 12): Instead of volume commonality, the speed of price adjustment matters: stocks with positive daily return autocorrelation  | tried 3, accepted 0, best |IC| 0.0088
  N117 (mutate, parent N110, round 12): Instead of idiosyncratic momentum plus attention, the long-horizon level of idiosyncratic risk matters: among large caps | tried 3, accepted 0, best |IC| 0.0122
  N118 (crossover, parent N22, round 12): Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth o | tried 3, accepted 2, best |IC| 0.0250
  N119 (crossover, parent N97, round 12): Idiosyncratic gains earned robustly (clipped or by frequency) and only on calm-liquidity days at a quarterly horizon ref | tried 3, accepted 1, best |IC| 0.0217
  N120 (crossover, parent N27, round 12): Idiosyncratic returns earned on days when a stock's trading activity moved against the market (stock-specific quiet) per | tried 3, accepted 0, best |IC| 0.0157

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

== Ledger: 360 candidates: unstable 128, weak 122, accepted 29, correlated 25, short_only 16, unoriginal 16, too_complex 10, crowded 8, empty 3, invalid 2, overused 1 ==

== Previous round (12) ==
  [N111] NIGHT_DAY_TUG60 = ts_mean((rank((log(open) - delay(log(close), 1))) - rank((log(close) - log(open)))), 60)  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC [0.0183, 0.005, 0.0091]
  [N111] OVERNIGHT_IDIO_MOM60 = delay(ts_sum(demean((log(open) - delay(log(close), 1))), 60), 5)  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [0.0118, 0.0121, 0.0059]
  [N111] NEG_INTRADAY_IDIO_SUM60 = -(ts_sum(demean((log(close) - log(open))), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0206, -0.0027, 0.0137]
  [N112] SIGNED_TREND_R2_120 = delay((ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120))), 10)  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [0.0099, 0.0273, 0.0048]
  [N112] TREND_RESID_Z60 = (ts_resi(log(close), 60) / ts_std(returns, 60))  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [-0.0204, -0.0209, -0.0002]
  [N112] TREND_FIT_PLUS_SLOPE = (rank(ts_rsquare(log(close), 120)) + rank(delay(ts_slope(log(close), 120), 20)))  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [0.0161, 0.0218, 0.0039]
  [N113] LOW_AGE_MINUS_HIGH_AGE250 = (ts_argmin(close, 250) - ts_argmax(close, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0106, -0.0235, 0.0009]
  [N113] PRICE_PEAK_AGE120 = ts_argmax(high, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0059, 0.0078, -0.0013]
  [N113] AROON_RANK60 = (rank(ts_argmin(low, 60)) - rank(ts_argmax(high, 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.009, -0.0027, 0.0149]
  [N114] CGO60 = ((close / (ts_sum((vwap * volume), 60) / ts_sum(volume, 60))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0153, 0.0009, -0.0197]
  [N114] CGO120_LAG10 = ((delay(close, 10) / (ts_sum((vwap * volume), 120) / ts_sum(volume, 120))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0032, 0.0195, -0.0023]
  [N114] COST_BASIS_TERM_GAP = (rank((close / (ts_sum((vwap * volume), 120) / ts_sum(volume, 120)))) - rank((close / (ts_sum((vwap * volume), 20) / ts_sum(volume, 20)))))  -> weak (mean |Rank IC| 0.0131 < 0.015); Rank IC [0.0105, 0.0225, 0.0062]
  [N115] NEG_BIG_GAP_FREQ120 = -(ts_mean((abs((log(open) - delay(log(close), 1))) > 0.02), 120))  -> weak (mean |Rank IC| 0.0098 < 0.015); Rank IC [0.0041, 0.0038, 0.0215]
  [N115] NEG_GAP_VAR_SHARE120 = -((ts_std((log(open) - delay(log(close), 1)), 120) / ts_std(returns, 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0028, 0.0013, 0.0004]
  [N115] NEG_GAP_RANK_MEAN60 = -(ts_mean(rank(abs((log(open) - delay(log(close), 1)))), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.006, -0.0033, 0.0162]
  [N116] NEG_RET_AUTOCORR120 = -(ts_corr(returns, delay(returns, 1), 120))  -> weak (mean |Rank IC| 0.0088 < 0.015); Rank IC [0.0091, 0.0125, 0.0049]
  [N116] NEG_IDIO_AUTOCORR60 = -(ts_corr(demean(returns), delay(demean(returns), 1), 60))  -> weak (mean |Rank IC| 0.0029 < 0.015); Rank IC [0.0043, 0.0038, 0.0007]
  [N116] NEG_RANK_AUTOCORR120 = -(ts_corr(rank(returns), delay(rank(returns), 1), 120))  -> weak (mean |Rank IC| 0.0029 < 0.015); Rank IC [-0.0019, -0.0026, -0.0043]
  [N117] NEG_IDIO_VOL250 = -(ts_std(demean(returns), 250))  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [0.0095, 0.0012, 0.0258]
  [N117] NEG_IDIO_ABS_MEAN120_LAG20 = -(delay(ts_mean(abs(demean(returns)), 120), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0064, -0.003, 0.0223]
  [N117] NEG_IDIO_TAIL120 = -(ts_quantile(abs(demean(returns)), 120, 0.9))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0115, -0.0002, 0.0237]
  [N118] Q50_IDIO_MOM90_PLUS_DVRANGE20 = (rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))  -> accepted; Rank IC [0.0271, 0.0275, 0.0116]; long bp [4.68, 7.25, -4.18]; turnover 0.041
  [N118] CLIPPED_IDIO_MOM90_MINUS_DVCHG_STD = (rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))  -> accepted; Rank IC [0.0156, 0.0228, 0.0123]; long bp [0.53, 5.54, -0.86]; turnover 0.016
  [N118] Q60_IDIO_MOM120_MINUS_DVPEAK = (rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))  -> correlated (rank correlation 0.71 with VOLPEAK_AGE_SMOOTH_MOM); Rank IC [0.0273, 0.0363, 0.0115]; long bp [3.66, 11.38, 2.19]; turnover 0.027
  [N119] CALM_CLIPPED_IDIO_MOM60 = delay(ts_mean(where((dollar_volume < ts_median(dollar_volume, 60)), clip(demean(returns), -0.03, 0.03), 0), 60), 5)  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [0.0128, 0.0244, 0.0041]
  [N119] Q50_IDIO_MOM60_MINUS_SPIKES = (rank(delay(ts_quantile(demean(returns), 60, 0.5), 5)) - rank(ts_sum((volume > (2 * ts_mean(volume, 60))), 60)))  -> accepted; Rank IC [0.02, 0.0334, 0.0118]; long bp [1.84, 7.03, -3.29]; turnover 0.025
  [N119] CALM_IDIO_UPDAY_BALANCE60 = delay(ts_sum(where((dollar_volume < ts_mean(dollar_volume, 60)), sign(demean(returns)), 0), 60), 5)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0134, 0.0213, -0.0063]
  [N120] IDIO_QUIET_DAY_CLIPPED_MOM90 = delay(ts_mean(where((demean(pct_change(dollar_volume, 1)) < 0), clip(demean(returns), -0.03, 0.03), 0), 90), 5)  -> overused (contains over-used sub-formula demean(pct_change(dollar_volume, 1)))
  [N120] Q50_IDIO_MOM60_PLUS_LOW_DVCOMMONALITY = (rank(delay(ts_quantile(demean(returns), 60, 0.5), 5)) + rank(-(ts_corr(delta(log(dollar_volume), 1), (delta(log(dollar_volume), 1) - demean(delta(log(dollar_volume), 1))), 60))))  -> too_complex (size 27 / depth 9)
  [N120] NEG_ATTN_DAY_IDIO_RET60 = -(ts_sum(where((demean(delta(log(dollar_volume), 1)) > 0), demean(returns), 0), 60))  -> correlated (rank correlation 0.73 with HIGHVOL_IDIO_RET_NEG60); Rank IC [0.0229, 0.007, 0.0171]; long bp [2.33, -3.83, 4.19]; turnover 0.016

== Your task (round 13) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x mutate N22: Stable, predictable liquidity attracts institutional holders, while erratic trading activity marks retail-driven speculation; the stability  | factors: ['-(ts_std(log((dollar_volume + 1)), 60))', '-((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1)))', '(ts_min(volume, 60) / (ts_mean(volume, 60) + 1))']
   - 1 x mutate N27: Commonality in liquidity: stocks whose trading volume moves with market-wide volume are held by herding retail flows and carry systematic li | factors: ['-(ts_corr(log((volume + 1)), (log((volume + 1)) - demean(log((volume + 1)))), 60))', '-(ts_corr(delta(log((volume + 1)), 1), (delta(log((volume + 1)), 1) - demean(delta(log((volume + 1)), 1))), 60))', '-(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60))']
   - 1 x crossover N118 x N59: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Idiosyncratic momentum built while liquidity stayed stable and without volume spikes refle]
   - 1 x crossover N22 x N110: [Stable, predictable liquidity attracts institutional holders, while erratic trading activi] x [Robust idiosyncratic momentum at shorter, quarterly horizons combined with fading attentio]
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
