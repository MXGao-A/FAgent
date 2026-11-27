You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The goal is a large, diverse library of individually predictive, non-redundant factors; a LightGBM model will
later combine the whole library.

Setting (fixed):
- Universe: CSI 300 index members on each day (point-in-time). Daily data.
- Target: return from the close of day t+1 to the close of day t+2 (1-day holding), from factors known at
  the close of day t.
- Data shown to you: up to the end of 2021; Y1, Y2, Y3 are the three consecutive years 2019-2021. Later periods exist
  and are never shown to you or used to make decisions.
- A candidate joins the library if: formula size <= 40 nodes and depth <= 8; structural
  similarity to every library factor < 0.9; no over-used sub-formula (listed below); its single-factor Rank IC
  has the same sign in Y1, Y2 and Y3 with mean magnitude >= 0.015; and its rank correlation with every factor
  already in the library is below 0.7. All candidates that pass join, strongest first.
- Sign does not matter (the model can use negative relationships), but stability across the three years does.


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

== Library: 95 factors (20 seed + 75 mined); most recent 60 shown ==
  BIG_UP_FREQ_SHIFT20_120 = (ts_mean((demean(returns) > 0.03), 20) - ts_mean((demean(returns) > 0.03), 120))   Rank IC [-0.0208, -0.0151, -0.0131]
  XSRET_VW_MINUS_EW20 = ((ts_sum((demean(returns) * volume), 20) / (ts_sum(volume, 20) + 1e-12)) - ts_mean(demean(returns), 20))   Rank IC [-0.0205, -0.0114, -0.0133]
  XSRET_ON_VOLSWING20 = ts_sum(where((abs(delta(log((volume + 1)), 1)) > 0.5), demean(returns), 0), 20)   Rank IC [-0.0221, -0.0149, -0.0145]
  DVOL_COMMONALITY60 = ts_corr(delta(log((volume + 1)), 1), delta((log((volume + 1)) - demean(log((volume + 1)))), 1), 60)   Rank IC [0.0211, 0.0038, 0.0228]
  XSRET_HIGH_MINUS_LOW_ACT20 = (ts_mean(where((volume > ts_median(volume, 60)), demean(returns), 0), 20) - ts_mean(where((volume <= ts_median(volume, 60)), demean(returns), 0), 20))   Rank IC [-0.0187, -0.0163, -0.011]
  RET_TOPDECILE_FREQ20 = (ts_mean((rank(returns) > 0.9), 20) - ts_mean((rank(returns) < 0.1), 20))   Rank IC [-0.019, -0.0031, -0.0242]
  RANGE_RANK_SHIFT10_120 = (ts_mean(rank(((high - low) / close)), 10) - ts_mean(rank(((high - low) / close)), 120))   Rank IC [-0.0215, -0.0144, -0.0091]
  DV_RANK_STD60 = ts_std(rank(dollar_volume), 60)   Rank IC [-0.022, -0.0224, -0.0115]
  XS_MAX_SHIFT5_60 = (ts_max(demean(returns), 5) / (ts_max(demean(returns), 60) + 1e-12))   Rank IC [-0.019, -0.0122, -0.0239]
  DV_RANK_SHIFT5_120 = (ts_mean(rank(dollar_volume), 5) - ts_mean(rank(dollar_volume), 120))   Rank IC [-0.0214, -0.0138, -0.0172]
  XSRET_ON_DVRANK_JUMP20 = ts_sum(where((delta(rank(dollar_volume), 1) > 0.2), demean(returns), 0), 20)   Rank IC [-0.0284, -0.0159, -0.0191]
  RANGE_CV60 = (ts_std((high / low), 60) / (ts_mean(((high / low) - 1), 60) + 1e-12))   Rank IC [-0.0258, -0.0293, -0.0018]
  XSRET_ON_DVRANK_RISE20 = ts_sum(where((rank(dollar_volume) > (ts_mean(rank(dollar_volume), 20) + 0.1)), demean(returns), 0), 20)   Rank IC [-0.0275, -0.014, -0.0141]
  MOM_MINUS_REV_RANK = (rank((delay(close, 20) / delay(close, 120))) - rank((close / delay(close, 20))))   Rank IC [0.0178, 0.0252, 0.0113]
  XS_WEEKDAY_SEASON4 = (((delay(demean(returns), 3) + delay(demean(returns), 8)) + delay(demean(returns), 13)) + delay(demean(returns), 18))   Rank IC [-0.0167, -0.0116, -0.0213]
  VOLVOL_RANK_STD60 = ts_std(rank(ts_std(demean(returns), 5)), 60)   Rank IC [-0.0133, -0.0182, -0.0167]
  MAX_ATTN_MINUS_QUIET20 = (ts_max(where((volume > ts_median(volume, 60)), demean(returns), 0), 20) - ts_max(where((volume <= ts_median(volume, 60)), demean(returns), 0), 20))   Rank IC [-0.0196, -0.0161, -0.0225]
  TAILDAY_DECAY20 = decay_linear((demean(returns) > ts_quantile(demean(returns), 60, 0.95)), 20)   Rank IC [-0.0221, -0.014, -0.0172]
  XSRET_AT_DVRANK_PEAK20 = ts_sum(where((rank(dollar_volume) > ts_quantile(rank(dollar_volume), 120, 0.9)), demean(returns), 0), 20)   Rank IC [-0.0238, -0.0115, -0.0139]
  XSRET_ON_RANGERANK_JUMP20 = ts_sum(where((rank((high / low)) > (ts_mean(rank((high / low)), 20) + 0.2)), demean(returns), 0), 20)   Rank IC [-0.0281, -0.0162, -0.0125]
  XSRET_ON_DVRANK_SWING20 = ts_sum(where((abs(delta(rank(dollar_volume), 5)) > 0.25), demean(returns), 0), 20)   Rank IC [-0.0194, -0.0198, -0.0093]
  UPSHADOW_HIVOL20 = ts_mean(where((volume > ts_median(volume, 60)), ((high - max(open, close)) / open), 0), 20)   Rank IC [-0.0261, -0.0087, -0.0247]
  XSRET_ON_VOL2X60_40 = ts_sum(where((volume > (2 * ts_median(volume, 60))), demean(returns), 0), 40)   Rank IC [-0.0176, -0.0169, -0.0157]
  XSRET_IN_DVRANK_UNSTABLE20 = ts_sum(where((ts_std(rank(dollar_volume), 10) > 0.1), demean(returns), 0), 20)   Rank IC [-0.0181, -0.0183, -0.0102]
  IVOL_TERM_RATIO10_120 = (ts_std(demean(returns), 10) / (ts_std(demean(returns), 120) + 0.0001))   Rank IC [-0.025, -0.0067, -0.0139]
  VWAP_MAX10 = ts_max(demean(((vwap / delay(vwap, 1)) - 1)), 10)   Rank IC [-0.0263, -0.0131, -0.0235]
  XSLOSS_ON_DVRANK_RISE40 = ts_sum(where(((rank(dollar_volume) > (ts_mean(rank(dollar_volume), 20) + 0.1)) * (demean(returns) < 0)), demean(returns), 0), 40)   Rank IC [0.0175, 0.0207, 0.0204]
  XSGAIN_ON_DVRANK_RISE40 = ts_sum(where(((rank(dollar_volume) > (ts_mean(rank(dollar_volume), 20) + 0.1)) * (demean(returns) > 0)), demean(returns), 0), 40)   Rank IC [-0.0284, -0.0179, -0.0234]
  CLOSE_VWAP_MAX10 = ts_max(demean((close / vwap)), 10)   Rank IC [-0.0268, -0.009, -0.0256]
  XSRET_DECAY_VOL15X60_15 = decay_linear(where((volume > (1.5 * ts_median(volume, 60))), demean(returns), 0), 15)   Rank IC [-0.0212, -0.0196, -0.0146]
  MAX_BEYOND_2SIGMA10 = max((ts_max(demean(returns), 10) - (2 * ts_std(demean(returns), 60))), 0)   Rank IC [-0.0209, -0.0144, -0.0118]
  XSGAIN_ON_VOL15X60_40 = ts_sum(where((volume > (1.5 * ts_median(volume, 60))), max(demean(returns), 0), 0), 40)   Rank IC [-0.0253, -0.0195, -0.0295]
  XSGAIN_ON_RANGERANK_JUMP40 = ts_sum(where((rank((high / low)) > (ts_mean(rank((high / low)), 20) + 0.2)), max(demean(returns), 0), 0), 40)   Rank IC [-0.0253, -0.0132, -0.0279]
  XSGAIN_ON_VOLDOUBLE40 = ts_sum(where((volume > (2 * delay(volume, 1))), max(demean(returns), 0), 0), 40)   Rank IC [-0.0158, -0.015, -0.022]
  ABSXS_DVRANK_CORR60 = ts_corr(abs(demean(returns)), rank(dollar_volume), 60)   Rank IC [-0.0165, -0.0253, -0.0106]
  ZMAX_EXCESS10 = max((ts_max(zscore(returns), 10) - 2), 0)   Rank IC [-0.0254, -0.0081, -0.018]
  XSRET_ON_VOLQ90_120_20 = ts_sum(where((volume > ts_quantile(volume, 120, 0.9)), demean(returns), 0), 20)   Rank IC [-0.0179, -0.0164, -0.0137]
  XSGAIN_IN_VOLSURGE5_20_40 = ts_sum(where((ts_mean(volume, 5) > (1.3 * ts_mean(volume, 20))), max(demean(returns), 0), 0), 40)   Rank IC [-0.0275, -0.0205, -0.0191]
  CLOSE_VWAP_MAX_HIVOL20 = ts_max(where((volume > ts_median(volume, 60)), demean((close / vwap)), 0), 20)   Rank IC [-0.0196, -0.0134, -0.0243]
  XSGAIN_IN_VOLSPIKE40 = ts_sum(where((ts_std(demean(returns), 5) > (1.5 * ts_std(demean(returns), 120))), max(demean(returns), 0), 0), 40)   Rank IC [-0.0154, -0.0133, -0.018]
  XSGAIN5_IN_VOLSURGE20 = ts_mean(where((ts_mean(volume, 5) > (1.5 * ts_median(volume, 60))), clip(demean(pct_change(close, 5)), 0, 1), 0), 20)   Rank IC [-0.032, -0.0252, -0.0188]
  XSCLOSEVWAP_GAIN_ON_VOLZ2_40 = ts_sum(where((ts_zscore(volume, 60) > 2), clip(demean((close / vwap)), 0, 1), 0), 40)   Rank IC [-0.0181, -0.0207, -0.0241]
  XSGAIN_IN_VOLCV10_40 = ts_sum(where(((ts_std(volume, 10) / (ts_mean(volume, 10) + 1e-12)) > 0.5), clip(demean(returns), 0, 1), 0), 40)   Rank IC [-0.0263, -0.0227, -0.0136]
  XSGAIN_ON_RANGEZ2_40 = ts_sum(where((ts_zscore(log((high / low)), 60) > 2), clip(demean(returns), 0, 1), 0), 40)   Rank IC [-0.015, -0.0174, -0.0204]
  XSGAIN_HEAVY2X_DECAY60 = decay_linear(where(((volume > (2 * ts_mean(volume, 20))) * (demean(returns) > 0)), demean(returns), 0), 60)   Rank IC [-0.0274, -0.0211, -0.0167]
  XSGAIN10_IN_SURGE10_120 = ts_mean(where((ts_mean(volume, 10) > (1.3 * ts_mean(volume, 120))), where((demean(pct_change(close, 10)) > 0), demean(pct_change(close, 10)), 0), 0), 10)   Rank IC [-0.0214, -0.0254, -0.0174]
  FAILED_SURGE20 = ts_sum(where(((high / delay(close, 1)) > 1.07), ((high - close) / delay(close, 1)), 0), 20)   Rank IC [-0.0234, -0.0121, -0.0175]
  XSGAIN_HEAVY_SKIP5 = delay(ts_sum(where(((volume > (2 * ts_mean(volume, 20))) * (demean(returns) > 0)), demean(returns), 0), 20), 5)   Rank IC [-0.0199, -0.0139, -0.0127]
  XSGAIN_EMA_IN_SURGE = ema(where((ts_mean(volume, 10) > (1.3 * ts_mean(volume, 120))), clip(demean(returns), 0, 1), 0), 20)   Rank IC [-0.0224, -0.0227, -0.0158]
  XSGAIN20_IN_SURGE20_120 = ts_mean(where((ts_mean(volume, 20) > (1.3 * ts_mean(volume, 120))), clip(demean(pct_change(close, 20)), 0, 1), 0), 20)   Rank IC [-0.0181, -0.0184, -0.0214]
  XSGAIN_X_VOLCV20_60 = ts_sum((clip(demean(returns), 0, 1) * (ts_std(volume, 20) / (ts_mean(volume, 20) + 1e-12))), 60)   Rank IC [-0.0203, -0.0104, -0.0229]
  PV_RANKCORR40 = ts_corr(close, rank(dollar_volume), 40)   Rank IC [-0.022, -0.0238, -0.0019]
  RANKMAX10_MINUS_MED60 = (ts_max(rank(returns), 10) - ts_median(rank(returns), 60))   Rank IC [-0.0213, -0.0266, -0.0157]
  XSASYM_HEAVY18_60 = ts_sum(where((volume > (1.8 * ts_mean(volume, 60))), (clip(demean(returns), 0, 0.5) + (0.5 * clip(demean(returns), -0.5, 0))), 0), 60)   Rank IC [-0.0209, -0.0195, -0.0145]
  XSGAPGAIN_HEAVYQ85_40 = ts_sum(where((volume > ts_quantile(volume, 60, 0.85)), clip(demean((open / delay(close, 1))), 0, 1), 0), 40)   Rank IC [-0.0179, -0.0116, -0.0206]
  RANKQ90_20_MINUS_MED120 = (ts_quantile(rank(returns), 20, 0.9) - ts_median(rank(returns), 120))   Rank IC [-0.0314, -0.026, -0.0301]
  XSGAIN10_IN_RANGESURGE = ts_mean(where((ts_mean(((high - low) / close), 10) > (1.3 * ts_mean(((high - low) / close), 120))), clip(demean(pct_change(close, 10)), 0, 1), 0), 20)   Rank IC [-0.0225, -0.0197, -0.02]
  UPEXCURSION_RANK_SHIFT5_60 = (ts_mean(rank(((high - open) / open)), 5) - ts_mean(rank(((high - open) / open)), 60))   Rank IC [-0.0152, -0.0121, -0.0188]
  DVRANKCHG_RET_CORR40 = ts_corr(demean(returns), delta(rank(dollar_volume), 1), 40)   Rank IC [-0.0209, -0.0156, -0.0093]
  XSGAIN10_SKIP5_IN_SURGE = where((ts_mean(volume, 15) > (1.3 * ts_mean(volume, 120))), clip(delay(demean(pct_change(close, 10)), 5), 0, 1), 0)   Rank IC [-0.0179, -0.0188, -0.0087]

== Hypothesis tree (most recent 40 nodes) ==
  N161 (explore, parent R, round 17): The asymmetry between upside and downside realized variation (signed jump variation / realized skewness) of excess retur | tried 3, accepted 0, best |IC| 0.0160
      notes: Signed jump variation is consistent (-0.020/-0.012/-0.016) but 0.76 with XS_REV20_DECAY, skewness is weak (0.008) and downside semivariance share is just below threshold; realized asymmetry mostly restates reversal.
  N162 (explore, parent R, round 17): Serial dependence of a stock's own excess returns (price delay / variance ratio) reveals how slowly information is incor | tried 3, accepted 0, best |IC| 0.0029
      notes: Excess-return autocorrelation is near zero (0.003) and variance-ratio forms are structurally identical to XS_REV5; serial dependence is not a usable 1-day signal, drop this branch.
  N163 (explore, parent R, round 17): A-share daily price limits create attention events: stocks that hit or approach the +10% limit, and especially those tha | tried 3, accepted 1, best |IC| 0.0177
      notes: Failed surges past +7% intraday were accepted (-0.023/-0.012/-0.018); limit-up close frequency and raw big-up frequency are consistent but weak (~0.012), so the giveback after an intraday spike is the informative part.
  N164 (explore, parent R, round 17): The path efficiency of recent price moves (net change relative to total distance travelled, or trend linearity) separate | tried 3, accepted 0, best |IC| 0.0114
      notes: Efficiency ratio and trend R-square flip sign in Y3 and signed efficiency is weak (0.011); path efficiency adds nothing beyond diluted reversal.
  N165 (mutate, parent N156, round 17): Heavy-volume gains revert, but reweighting the gain sum is redundant; the weakest step is the gain magnitude field, so m | tried 3, accepted 0, best |IC| 0.0190
      notes: Heavy big-up frequency is 0.87 with XSGAIN_HEAVY2X_DECAY60, rank-gain on heavy days is empty and heavy peak return rank is 0.77 with MAX_ATTN_MINUS_QUIET20; changing the gain magnitude field alone stays redundant.
  N166 (mutate, parent N96, round 17): The MAX effect exists but single-day maxima and volatility normalisation are saturated; the weakest step is the extreme  | tried 3, accepted 0, best |IC| 0.0218
      notes: Excess-return q90, 2-day MAX and z-score q95 are all 0.74-0.81 with IVOL_DEMEAN20 and weak in Y2; upper-tail quantiles collapse onto idiosyncratic volatility.
  N167 (mutate, parent N148, round 17): Heavy-volume gains drive reversal but heavy-minus-quiet contrasts are structurally redundant; the weakest step is the co | tried 3, accepted 0, best |IC| 0.0115
      notes: Heavy-volume net direction and up-day share are weak (0.008-0.012) and top-rank dollar-volume share is empty; normalising heavy gains by heavy activity destroys the signal.
  N168 (crossover, parent N138, round 17): Heavy-volume gains revert, and excess-return reversal works at weekly-to-monthly horizons; combine them by using longer  | tried 3, accepted 3, best |IC| 0.0217
      notes: All three accepted: 60-day decayed heavy gains, 10-day gains in a 10v120 surge and skip-5 heavy gains; longer horizons and skips on the heavy-gain construct give new non-redundant factors.
  N169 (crossover, parent N138, round 17): Gains revert most when the stock's own trading activity is unstable; measure instability as volume concentration in a si | tried 3, accepted 0, best |IC| 0.0203
      notes: Gains under volume concentration are 0.87 with XSGAIN_IN_VOLCV10_40, liquidity-rank std rise is structurally DV_RANK_STD60 and post-drought gains flip in Y3; instability measures are saturated.
  N170 (crossover, parent N138, round 17): Gains revert most when made while the stock's volatility is itself unusually high or fluctuating; condition gains on the | tried 3, accepted 0, best |IC| 0.0136
      notes: Gains under high time-series IVOL rank and range vol-of-vol are consistent but weak (0.012-0.014) and the rank product is unoriginal; volatility conditioning is weaker than volume conditioning.
  N171 (explore, parent R, round 18): Ideal amplitude: the intraday range on days when price sits near the top of its recent range, minus the range on days ne | tried 3, accepted 0, best |IC| 0.0126
      notes: Ideal amplitude (range at high vs low price position) is negative only in Y1 (-0.027) and fades to ~0 in Y2/Y3; the vwap 60-day version flips; range-by-price-position adds nothing stable.
  N172 (explore, parent R, round 18): True price gaps beyond the previous day's full range are attention events; unfilled gap-ups and gap-ups that fade during | tried 3, accepted 0, best |IC| 0.0073
      notes: True gaps beyond the prior range are rare and weak (|IC| <= 0.009) and gap fades flip; gap events carry no stable 1-day information in CSI 300, drop this branch.
  N173 (explore, parent R, round 18): The co-movement of price level and trading activity (price-volume correlation) separates stocks where rising prices draw | tried 3, accepted 1, best |IC| 0.0167
      notes: Price vs liquidity-rank correlation over 40 days was accepted but Y3 is near zero (-0.002); raw price-volume correlation flips in Y3 and vwap-volume correlation is 0.91 with CORR10.
  N174 (explore, parent R, round 18): Lower shadows reveal intraday support buying: stocks repeatedly pushed down then bought back, especially on heavy volume | tried 3, accepted 0, best |IC| 0.0135
      notes: Heavy-volume lower shadow is structurally KLOW, shadow imbalance is weak (0.005) and lower-shadow MAX is weak in Y2; lower shadows do not mirror the upper-shadow signal.
  N175 (mutate, parent N156, round 18): Heavy-volume gains revert, but close-to-close gains are saturated; measure the gain on heavy days with the intraday peak | tried 3, accepted 0, best |IC| 0.0200
      notes: Heavy-day gains in peak or vwap fields are 0.88 with XSGAIN_HEAVY2X_DECAY60 and low-field gains are weak (0.014); swapping the intraday price field leaves the heavy-gain factor unchanged.
  N176 (mutate, parent N96, round 18): The MAX effect exists but normalisations collapse onto IVOL; the weakest step is normalisation, so measure the MAX again | tried 3, accepted 0, best |IC| 0.0238
      notes: MAX time-series rank was a repeat, MAX recency is weak (0.008) and MAX minus 10-day sum is weak (0.010); timing and retention of the MAX add little.
  N177 (mutate, parent N148, round 18): Heavy-volume gains revert but contrasts with quiet days are redundant; the weakest step is defining heavy volume against | tried 3, accepted 0, best |IC| 0.0089
      notes: Cross-sectional volume-surge rank thresholds are empty (the rank > 0.9 condition on a ratio misbehaves) and its correlation with returns flips in Y2; own-history volume definitions remain the working ones.
  N178 (crossover, parent N168, round 18): Heavy-volume moves revert asymmetrically and the effect accumulates at longer horizons; losses on heavy volume, which ar | tried 3, accepted 0, best |IC| 0.0106
      notes: Heavy-volume losses at 60-120 days are consistently positive but weak (0.010-0.011) and a 20-day skip kills heavy gains (0.011); the long-horizon signal lives only in recent gains.
  N179 (crossover, parent N168, round 18): Monthly excess-return reversal is concentrated in stocks whose activity has stayed elevated; gains measured over 20 days | tried 3, accepted 2, best |IC| 0.0203
      notes: 20-day gains in a 20v120 surge and EMA gains in a 10v120 surge were both accepted (~0.019-0.020); losses in a surge are weak (0.012), confirming gain-side asymmetry under sustained activity.
  N180 (crossover, parent N168, round 18): Gains revert most when made under unstable activity, and this accumulates at longer horizons; weight gains continuously  | tried 3, accepted 1, best |IC| 0.0260
      notes: Gains times 20-day volume CV over 60 days was accepted (weak Y2 0.010); liquidity-rank-std weighting is 0.80 with XSGAIN_ON_DVRANK_RISE40 and volume max/min range is 0.78 with XSGAIN_IN_VOLCV10_40.
  N181 (explore, parent R, round 19): Anchoring to the 52-week high: stocks trading close to their yearly high are treated as expensive by A-share retail inve | tried 3, accepted 0, best |IC| 0.0118
      notes: 52-week-high anchoring is weak or unstable (distance 0.012 driven by Y2, recency flips in Y3, 60-day distance z-score 0.012); yearly-high anchoring is not a 1-day signal in CSI 300.
  N182 (explore, parent R, round 19): Close location within the daily range (closing near the high versus near the low) reflects end-of-day demand imbalance;  | tried 3, accepted 0, best |IC| 0.0112
      notes: Close location value in level, rank-shift and heavy-volume forms is consistently negative but weak (0.006-0.011); closing position within the range carries little information.
  N183 (explore, parent R, round 19): The shape of a stock's recent volume path (skewed bursts versus steady trends in activity) captures attention dynamics:  | tried 3, accepted 0, best |IC| 0.0139
      notes: Volume skew is weak (0.007); liquidity-rank slope and signed volume-trend R-square are negative in Y1/Y2 but vanish in Y3 (~0.002), so volume path shape fades recently.
  N184 (explore, parent R, round 19): Short-term drawdown and run-up geometry (how far price sits below its recent peak or above its recent trough, and how lo | tried 3, accepted 0, best |IC| 0.0200
      notes: Run-up from 20-day low is strong (-0.021/-0.011/-0.027) but 0.74 with XS_REV20_DECAY; pain index and stochastic position flip; drawdown geometry restates reversal.
  N185 (mutate, parent N156, round 19): Heavy-volume gains revert, but reweighting the same close-to-close gain is redundant; the weakest step is the gain field | tried 3, accepted 1, best |IC| 0.0228
      notes: Gap gains on heavy q85 days were accepted (-0.018/-0.012/-0.021); volatility-unit gains and continuous excess-volume weighting are 0.87-0.89 with XSGAIN_ON_VOL15X60_40, so only a new price field helps.
  N186 (mutate, parent N96, round 19): The MAX effect exists but volatility normalisation collapses onto IVOL; the weakest step is the field, so measure the ex | tried 3, accepted 1, best |IC| 0.0217
      notes: Return-rank MAX minus 60-day median rank was accepted (-0.021/-0.027/-0.016); peak-gain and 3-day MAX are 0.78-0.86 with VWAP_MAX10 and IVOL_DEMEAN20; rank-space normalisation is the working route.
  N187 (mutate, parent N176, round 19): The MAX effect collapses onto IVOL and timing adds nothing; the weakest step is normalisation, so orthogonalise MAX agai | tried 3, accepted 0, best |IC| 0.0154
      notes: Rank difference MAX-IVOL flips to zero in Y3, MAX minus own q80 is 0.78 with MAX_ATTN_MINUS_QUIET20 and fresh-vs-old MAX is weak (0.005); orthogonalising MAX against IVOL removes the signal.
  N188 (crossover, parent N168, round 19): Heavy-volume gains revert and accumulate at longer horizons while losses barely matter; combine them as long-decayed gai | tried 3, accepted 1, best |IC| 0.0207
      notes: Asymmetric heavy 1.8x60 gains over 60 days were accepted (-0.021/-0.020/-0.015); 120-day decayed rank-90 gains are 0.72 with XSGAIN_X_VOLCV20_60 and a 10-day skip leaves only Y3 strong.
  N189 (crossover, parent N168, round 19): Weekly-to-monthly excess-return reversal is stronger when the move happened with elevated activity; scale or condition s | tried 3, accepted 0, best |IC| 0.0152
      notes: Scaling 20-day reversal by volume ratio is 0.81 with XS_REV20_DECAY; conditional 5-day reversal in surges and liquidity-rise scaling are just below threshold (0.011-0.015); full signed reversal is weaker than gain-only.
  N190 (crossover, parent N168, round 19): Monthly gains revert most when activity stayed elevated, and this extends to longer horizons; use quarter-long gains und | tried 3, accepted 0, best |IC| 0.0200
      notes: Quarter-long windows exceed the 252-day look-back, peak-based 20-day gains are 0.92 with XSGAIN20_IN_SURGE20_120 and liquidity-rank elevation is weak (0.012); 20v120 own-volume surge stays the working condition.
  N191 (explore, parent R, round 20): The split of returns between overnight and intraday sessions reflects who trades: overnight gaps are driven by retail/ne | tried 3, accepted 0, best |IC| 0.0121
  N192 (explore, parent R, round 20): How far price explores above versus below the open during the day (upside versus downside excursion) reveals intraday de | tried 3, accepted 1, best |IC| 0.0154
  N193 (explore, parent R, round 20): The asymmetry of trading activity between down days and up days (selling volume versus buying volume) reflects capitulat | tried 3, accepted 0, best |IC| 0.0147
  N194 (explore, parent R, round 20): The co-movement between a stock's excess return and day-to-day changes in its liquidity or range rank shows whether pric | tried 3, accepted 1, best |IC| 0.0238
  N195 (mutate, parent N156, round 20): Heavy-volume gains revert, but close-to-close and peak/vwap gain fields are saturated; the weakest step is the gain fiel | tried 3, accepted 0, best |IC| 0.0205
  N196 (mutate, parent N96, round 20): The MAX effect survives only when normalised in rank space against the stock's own history; the weakest step is the fiel | tried 3, accepted 1, best |IC| 0.0292
  N197 (mutate, parent N176, round 20): MAX normalised by return volatility collapses onto IVOL and timing adds nothing; the weakest step is the normaliser, so  | tried 3, accepted 0, best |IC| 0.0225
  N198 (crossover, parent N168, round 20): Heavy-volume gains revert at longer horizons and asymmetrically; combine a time-series-rank heavy definition with an asy | tried 3, accepted 0, best |IC| 0.0178
  N199 (crossover, parent N168, round 20): Weekly-to-monthly excess-return reversal is driven by the part of the move made on heavy volume; measure the heavy-day s | tried 3, accepted 1, best |IC| 0.0151
  N200 (crossover, parent N168, round 20): Gains revert most when activity stays elevated; replace the own-volume surge condition with a range surge, a time-series | tried 3, accepted 1, best |IC| 0.0207

UCB suggestions (node, score): N168 0.0868, N138 0.0698, N7 0.0660, N179 0.0654, N11 0.0653, N73 0.0640, N63 0.0637, N25 0.0623

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  (1.5 * ts_median(volume, 60))
  (2 * ts_mean(volume, 20))
  (demean(returns) > 0)
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(volume, 20) + 1e-12)
  (volume > (2 * ts_mean(volume, 20)))
  clip(demean(returns), 0, 1)
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  max(demean(returns), 0)
  rank((high / low))
  ts_std(demean(returns), 60)

== Ledger: 600 candidates: weak 218, unstable 144, correlated 104, accepted 75, unoriginal 29, empty 15, invalid 6, too_complex 6, repeat 3 ==

== Previous round (20) ==
  [N191] OVN_MINUS_INTRA_RANK20 = ts_mean((rank(((open - delay(close, 1)) / delay(close, 1))) - rank((close / open))), 20)  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC Y1-Y3 [0.0163, 0.0074, 0.009]
  [N191] OVN_INTRA_CORR40 = ts_corr(((open - delay(close, 1)) / delay(close, 1)), (close / open), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.013, 0.0023, -0.0028]
  [N191] INTRA_UP_SHARE20 = (ts_sum(max((close - open), 0), 20) / (ts_sum(abs((close - open)), 20) + (0.0001 * close)))  -> weak (mean |Rank IC| 0.0121 < 0.015); Rank IC Y1-Y3 [-0.0244, -0.0033, -0.0087]
  [N192] UPDOWN_EXCURSION_ASYM20 = ts_mean(demean((((high - open) - (open - low)) / open)), 20)  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC Y1-Y3 [-0.0246, -0.0058, -0.01]
  [N192] UPEXCURSION_RANK_SHIFT5_60 = (ts_mean(rank(((high - open) / open)), 5) - ts_mean(rank(((high - open) / open)), 60))  -> accepted; Rank IC Y1-Y3 [-0.0152, -0.0121, -0.0188]
  [N192] DOWNEXCURSION_MAX10 = ts_max(demean(((open - low) / open)), 10)  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC Y1-Y3 [-0.0127, -0.0046, -0.0216]
  [N193] DOWNVOL_SHARE20 = (ts_sum(where((returns < 0), volume, 0), 20) / (ts_sum(volume, 20) + 1e-06))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC Y1-Y3 [0.0236, 0.0113, 0.0092]
  [N193] XS_SIGNED_DVRANK40 = ts_mean(where((demean(returns) < 0), (0 - rank(dollar_volume)), rank(dollar_volume)), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0081, -0.0007, 0.0039]
  [N193] VOL_UPDOWN_LOGRATIO60 = (log((ts_sum(where((returns > 0), volume, 0), 60) + 1)) - log((ts_sum(where((returns < 0), volume, 0), 60) + 1)))  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC Y1-Y3 [-0.0149, -0.0015, -0.0146]
  [N194] DVRANKCHG_RET_CORR40 = ts_corr(demean(returns), delta(rank(dollar_volume), 1), 40)  -> accepted; Rank IC Y1-Y3 [-0.0209, -0.0156, -0.0093]
  [N194] RANGERANKCHG_RET_CORR40 = ts_corr(demean(returns), delta(rank(((high - low) / close)), 1), 40)  -> weak (mean |Rank IC| 0.0113 < 0.015); Rank IC Y1-Y3 [-0.0156, -0.0128, -0.0054]
  [N194] DVRANKCHG_RET_COV20 = ts_cov(demean(returns), delta(rank(dollar_volume), 1), 20)  -> correlated (rank correlation 0.75 with XSRET_ON_DVRANK_JUMP20); Rank IC Y1-Y3 [-0.0317, -0.0185, -0.0213]
  [N195] XSINTRAGAIN_HEAVYQ85_40 = ts_sum(where((volume > ts_quantile(volume, 60, 0.85)), clip(demean((close / open)), 0, 0.5), 0), 40)  -> correlated (rank correlation 0.89 with XSGAIN_ON_VOL15X60_40); Rank IC Y1-Y3 [-0.0214, -0.0112, -0.0289]
  [N195] POSTHEAVY_GAIN40 = ts_sum(where((delay(volume, 1) > delay(ts_quantile(volume, 60, 0.85), 1)), clip(demean(returns), 0, 0.5), 0), 40)  -> correlated (rank correlation 0.72 with XSGAIN_ON_VOL15X60_40); Rank IC Y1-Y3 [-0.0207, -0.0125, -0.0217]
  [N195] XSGAIN_PER_RANGE_HEAVY40 = ts_sum(where((volume > ts_quantile(volume, 60, 0.85)), (clip(demean(returns), 0, 0.5) / (((high - low) / close) + 0.01)), 0), 40)  -> correlated (rank correlation 0.87 with XSGAIN_ON_VOL15X60_40); Rank IC Y1-Y3 [-0.0214, -0.0126, -0.0227]
  [N196] RANKMAX_INTRA10_MINUS_MED60 = (ts_max(rank((close / open)), 10) - ts_median(rank((close / open)), 60))  -> correlated (rank correlation 0.78 with RANKMAX10_MINUS_MED60); Rank IC Y1-Y3 [-0.0132, -0.023, -0.0184]
  [N196] RANKMAX_VWAP10_MINUS_MED60 = (ts_max(rank((vwap / delay(vwap, 1))), 10) - ts_median(rank((vwap / delay(vwap, 1))), 60))  -> correlated (rank correlation 0.71 with RANKMAX10_MINUS_MED60); Rank IC Y1-Y3 [-0.0234, -0.0239, -0.0149]
  [N196] RANKQ90_20_MINUS_MED120 = (ts_quantile(rank(returns), 20, 0.9) - ts_median(rank(returns), 120))  -> accepted; Rank IC Y1-Y3 [-0.0314, -0.026, -0.0301]
  [N197] MAX_PER_RANGE10_60 = (ts_max(demean(returns), 10) / (ts_mean(((high - low) / close), 60) + 0.001))  -> correlated (rank correlation 0.75 with VWAP_MAX10); Rank IC Y1-Y3 [-0.0242, -0.0137, -0.0142]
  [N197] MAX_PLUS_MIN10 = (ts_max(demean(returns), 10) + ts_min(demean(returns), 10))  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC Y1-Y3 [-0.016, -0.0117, -0.0108]
  [N197] MAX_X_ILLIQ10 = (ts_max(demean(returns), 10) * (1.2 - ts_mean(rank(dollar_volume), 20)))  -> correlated (rank correlation 0.80 with VWAP_MAX10); Rank IC Y1-Y3 [-0.0291, -0.0167, -0.0218]
  [N198] XSASYM_TSRANK80_120 = ts_sum(where((ts_rank(volume, 60) > 0.8), (clip(demean(returns), 0, 0.5) + (0.3 * clip(demean(returns), -0.5, 0))), 0), 120)  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC Y1-Y3 [-0.0162, -0.0067, -0.0175]
  [N198] XSGAIN_DVRANKPEAK_DECAY90 = decay_linear(where((rank(dollar_volume) > ts_quantile(rank(dollar_volume), 60, 0.85)), clip(demean(returns), 0, 0.5), 0), 90)  -> correlated (rank correlation 0.76 with XSGAIN_X_VOLCV20_60); Rank IC Y1-Y3 [-0.0218, -0.0089, -0.0226]
  [N198] HEAVY_BIGMOVE_NET60 = ts_sum(where((volume > ts_quantile(volume, 60, 0.85)), ((demean(returns) > 0.02) - (0.5 * (demean(returns) < -0.02))), 0), 60)  -> correlated (rank correlation 0.75 with XSASYM_HEAVY18_60); Rank IC Y1-Y3 [-0.0184, -0.0128, -0.0178]
  [N199] HEAVY_SHARE_XSMOVE20 = (ts_sum(where((volume > ts_quantile(volume, 60, 0.85)), demean(returns), 0), 20) / (ts_sum(abs(demean(returns)), 20) + 0.001))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC Y1-Y3 [-0.0179, -0.0117, -0.0133]
  [N199] XSREV10_AFTER_SPIKE = where((ts_max(volume, 10) > (2.5 * ts_median(volume, 120))), demean(pct_change(close, 10)), 0)  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC Y1-Y3 [-0.0177, -0.0164, -0.0087]
  [N199] XSGAIN10_SKIP5_IN_SURGE = where((ts_mean(volume, 15) > (1.3 * ts_mean(volume, 120))), clip(delay(demean(pct_change(close, 10)), 5), 0, 1), 0)  -> accepted; Rank IC Y1-Y3 [-0.0179, -0.0188, -0.0087]
  [N200] XSGAIN10_IN_RANGESURGE = ts_mean(where((ts_mean(((high - low) / close), 10) > (1.3 * ts_mean(((high - low) / close), 120))), clip(demean(pct_change(close, 10)), 0, 1), 0), 20)  -> accepted; Rank IC Y1-Y3 [-0.0225, -0.0197, -0.02]
  [N200] XSGAIN5_IN_TSRANK_SURGE40 = ts_mean(where((ts_rank(ts_mean(volume, 5), 120) > 0.8), clip(demean(pct_change(close, 5)), 0, 0.5), 0), 40)  -> correlated (rank correlation 0.75 with XSGAIN_ON_VOL15X60_40); Rank IC Y1-Y3 [-0.0155, -0.0139, -0.0234]
  [N200] XSGAIN20_IN_DVSURGE = ts_mean(where((ts_mean(dollar_volume, 20) > (1.4 * ts_mean(dollar_volume, 120))), clip(demean(pct_change(close, 20)), 0, 1), 0), 10)  -> correlated (rank correlation 0.74 with XSGAIN20_IN_SURGE20_120); Rank IC Y1-Y3 [-0.0155, -0.0185, -0.0188]

== Your task (round 21) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N156: Heavy-volume gains revert, but contrasting them with quiet-day gains is structurally the same factor; the weakest step i (tried 3, accepted 0, rejections [('correlated', 3)])
   - 1 x mutate N96: The MAX effect exists but volatility normalisation fails; the weakest step is normalisation, so measure MAX against the  (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('unoriginal', 1)])
   - 1 x mutate N176: The MAX effect exists but normalisations collapse onto IVOL; the weakest step is normalisation, so measure the MAX again (tried 3, accepted 0, rejections [('weak', 2), ('repeat', 1)])
   - 1 x crossover N168 x N138: [Heavy-volume gains revert, and excess-return reversal works at weekly-to-monthly horizons;] x [Reversal of moves made on abnormal own-volume days is asymmetric: gains and losses made on]
   - 1 x crossover N168 x N7: [Heavy-volume gains revert, and excess-return reversal works at weekly-to-monthly horizons;] x [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke]
   - 1 x crossover N168 x N179: [Heavy-volume gains revert, and excess-return reversal works at weekly-to-monthly horizons;] x [Monthly excess-return reversal is concentrated in stocks whose activity has stayed elevate]
   - explore: a new mechanism not yet in the tree (parent "R") or a new direction under any node.
   - mutate: take the given node, identify its weakest step (the hypothesis, the choice of fields, the window, the
     normalisation, or a missing condition) using its rejection reasons, and rewrite only that step.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Factors in the library are only useful if they are NOT correlated with what is already there, so prefer new
   mechanisms, new field combinations, new windows and conditional versions over small variants.
3. For every factor, "mechanism" must say in one sentence how the formula tests the expansion's hypothesis.

Reply with a single JSON object and nothing else:
{
  "notes": [{"node": "N3", "note": "..."}],
  "expansions": [
    {"op": "explore|mutate|crossover", "parent": "R or node id", "second_parent": "node id for crossover, else empty",
      "hypothesis": "one or two sentences", "reason": "why it should predict returns",
      "factors": [{"name": "UPPER_CASE", "expression": "...", "mechanism": "..."}]}
  ]
}
