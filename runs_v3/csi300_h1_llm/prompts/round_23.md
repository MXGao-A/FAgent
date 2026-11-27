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

== Library: 108 factors (20 seed + 88 mined); most recent 60 shown ==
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
  RANKQ90_PEAK_MINUS_MED120 = (ts_quantile(rank((high / delay(close, 1))), 20, 0.9) - ts_median(rank((high / delay(close, 1))), 120))   Rank IC [-0.0345, -0.0304, -0.0195]
  RANKQ90_5D_MINUS_MED120 = (ts_quantile(rank(pct_change(close, 5)), 20, 0.9) - ts_median(rank(pct_change(close, 5)), 120))   Rank IC [-0.0246, -0.0265, -0.0219]
  XSGAIN20_TSRANK_IN_SURGE = where((ts_mean(volume, 20) > (1.3 * ts_mean(volume, 120))), clip((ts_rank(demean(pct_change(close, 20)), 120) - 0.5), 0, 0.5), 0)   Rank IC [-0.0265, -0.0253, -0.02]
  XSGAIN20_IN_PERSIST_ACT = where((ts_mean((volume > ts_median(volume, 120)), 20) > 0.7), clip(demean(pct_change(close, 20)), 0, 1), 0)   Rank IC [-0.0222, -0.023, -0.0193]
  MAX_RANK_MINUS_DV_RANK10 = (rank(ts_max(demean(returns), 10)) - ts_mean(rank(dollar_volume), 10))   Rank IC [-0.0256, -0.0172, -0.0105]
  RANKQ90_GAP_MINUS_MED120 = (ts_quantile(rank(((open - delay(close, 1)) / delay(close, 1))), 20, 0.9) - ts_median(rank(((open - delay(close, 1)) / delay(close, 1))), 120))   Rank IC [-0.0219, -0.0098, -0.0196]
  XSGAIN10_IN_FLOORSURGE = ts_mean(where((ts_min(volume, 10) > ts_median(volume, 120)), clip(demean(pct_change(close, 10)), 0, 1), 0), 20)   Rank IC [-0.0131, -0.0176, -0.0203]
  RANKSTD20_MINUS_120 = (ts_std(rank(returns), 20) - ts_std(rank(returns), 120))   Rank IC [-0.0187, -0.0094, -0.0199]
  RANKQ90_CLOSEVWAP_MINUS_MED120 = (ts_quantile(rank((close / vwap)), 20, 0.9) - ts_median(rank((close / vwap)), 120))   Rank IC [-0.0208, -0.0156, -0.0282]
  RANKQ90_20D_MINUS_MED120 = (ts_quantile(rank(pct_change(close, 20)), 40, 0.9) - ts_median(rank(pct_change(close, 20)), 120))   Rank IC [-0.0178, -0.0189, -0.0236]
  RANKQ90_UPSHADOW_MINUS_MED120 = (ts_quantile(rank(((high - max(open, close)) / open)), 20, 0.9) - ts_median(rank(((high - max(open, close)) / open)), 120))   Rank IC [-0.0208, -0.0212, -0.0145]
  RANKQ90_HEAVY_MINUS_MED120 = (ts_quantile(where((volume > ts_median(volume, 60)), rank(returns), 0.5), 20, 0.9) - ts_median(rank(returns), 120))   Rank IC [-0.0152, -0.0278, -0.0064]
  HEAVY_RANK_TAIL_ASYM40 = ((ts_quantile(where((volume > (1.5 * ts_median(volume, 60))), rank(returns), 0.5), 40, 0.9) + ts_quantile(where((volume > (1.5 * ts_median(volume, 60))), rank(returns), 0.5), 40, 0.1)) - 1)   Rank IC [0.0145, 0.0166, 0.0165]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Overnight-minus-intraday rank is weak (0.011), overnight-intraday correlation flips in Y3 and intraday up-share is Y1-driven (-0.024 then ~-0.005); the session split adds no stable signal.
  N192 (explore, parent R, round 20): How far price explores above versus below the open during the day (upside versus downside excursion) reveals intraday de | tried 3, accepted 1, best |IC| 0.0154
      notes: Upside-excursion rank shift 5v60 was accepted (-0.015/-0.012/-0.019); excursion asymmetry and downside-excursion MAX are weak in Y2 (~0.005), so only the upside side carries information.
  N193 (explore, parent R, round 20): The asymmetry of trading activity between down days and up days (selling volume versus buying volume) reflects capitulat | tried 3, accepted 0, best |IC| 0.0147
      notes: Down-volume share is consistently positive but just below threshold (0.0147, fading 0.024->0.009); signed liquidity rank flips and up/down volume log-ratio is weak; volume asymmetry by day direction is marginal.
  N194 (explore, parent R, round 20): The co-movement between a stock's excess return and day-to-day changes in its liquidity or range rank shows whether pric | tried 3, accepted 1, best |IC| 0.0238
      notes: Return vs liquidity-rank-change correlation over 40 days was accepted (-0.021/-0.016/-0.009); the range-rank version is weak (0.011) and the covariance form is 0.75 with XSRET_ON_DVRANK_JUMP20.
  N195 (mutate, parent N156, round 20): Heavy-volume gains revert, but close-to-close and peak/vwap gain fields are saturated; the weakest step is the gain fiel | tried 3, accepted 0, best |IC| 0.0205
      notes: Intraday, post-heavy and range-normalised heavy-day gains are all 0.72-0.89 with XSGAIN_ON_VOL15X60_40; heavy-gain field swaps remain saturated.
  N196 (mutate, parent N96, round 20): The MAX effect survives only when normalised in rank space against the stock's own history; the weakest step is the fiel | tried 3, accepted 1, best |IC| 0.0292
      notes: Return-rank q90 over 20 days minus 120-day median rank was accepted and strong (-0.031/-0.026/-0.030); intraday and vwap rank MAX are 0.71-0.78 with RANKMAX10_MINUS_MED60, so rank-space quantiles work best on new fields or new statistics.
  N197 (mutate, parent N176, round 20): MAX normalised by return volatility collapses onto IVOL and timing adds nothing; the weakest step is the normaliser, so  | tried 3, accepted 0, best |IC| 0.0225
      notes: MAX per range and MAX times illiquidity are 0.75-0.80 with VWAP_MAX10 and MAX+MIN is weak (0.013); range and liquidity normalisers do not separate MAX from existing factors.
  N198 (crossover, parent N168, round 20): Heavy-volume gains revert at longer horizons and asymmetrically; combine a time-series-rank heavy definition with an asy | tried 3, accepted 0, best |IC| 0.0178
      notes: Ts-rank heavy asymmetric gains over 120 days are weak (0.0135, Y2 0.007), liquidity-rank-peak decayed gains are 0.76 with XSGAIN_X_VOLCV20_60 and heavy big-move net count is 0.75 with XSASYM_HEAVY18_60.
  N199 (crossover, parent N168, round 20): Weekly-to-monthly excess-return reversal is driven by the part of the move made on heavy volume; measure the heavy-day s | tried 3, accepted 1, best |IC| 0.0151
      notes: Skip-5 10-day gains in a 15v120 surge were accepted (weak Y3 0.009); heavy-day share of excess move and post-spike 10-day reversal are just below threshold (0.0143).
  N200 (crossover, parent N168, round 20): Gains revert most when activity stays elevated; replace the own-volume surge condition with a range surge, a time-series | tried 3, accepted 1, best |IC| 0.0207
      notes: 10-day gains in a range surge were accepted (-0.023/-0.020/-0.020); ts-rank volume surge and dollar-volume surge conditions are 0.74-0.75 with existing gain factors.
  N201 (explore, parent R, round 21): The shape of a stock's cross-sectional return-rank path beyond its upper tail (lower tail, dispersion, skew) captures ho | tried 3, accepted 1, best |IC| 0.0160
      notes: Return-rank dispersion shift 20v120 was accepted (-0.019/-0.009/-0.020); the lower-tail q10 and rank skew flip sign across years, so only the upper tail and dispersion of the rank path carry stable information.
  N202 (explore, parent R, round 21): The share of a stock's daily return that is idiosyncratic rather than market-driven, and how it behaves on market-down v | tried 3, accepted 0, best |IC| 0.0115
      notes: Idiosyncratic share (corr of raw with demeaned returns) is weak (0.011) and the market-down vs market-up split flips; the idiosyncratic-share idea adds nothing stable.
  N203 (explore, parent R, round 21): Price impact per unit of trading value (Amihud illiquidity), its recent change, its instability and its asymmetry betwee | tried 3, accepted 0, best |IC| 0.0079
      notes: Amihud illiquidity in rank-shift, CV and up/down asymmetry forms is weak (0.008) or flips after Y1; price impact per unit value carries no stable 1-day signal in CSI 300.
  N204 (explore, parent R, round 21): The relation between intraday range and close-to-close volatility separates intraday noise and disagreement (wide ranges | tried 3, accepted 0, best |IC| 0.0000
      notes: All three range-vs-volatility formulas built on (high-low)/open were unoriginal (similarity 1.00 with KLEN); this field is blocked and the branch should be dropped.
  N205 (mutate, parent N156, round 21): Heavy-volume gains revert, but all close-to-close and intraday gain fields are saturated; the weakest step is the gain f | tried 3, accepted 0, best |IC| 0.0202
      notes: Heavy-day breakout and run-up fields are weak (0.013) or 0.71-0.78 with XSGAIN_ON_VOL15X60_40; heavy-volume gain fields remain saturated.
  N206 (mutate, parent N96, round 21): The MAX effect survives only when normalised in rank space against the stock's own history; the weakest step is the fiel | tried 3, accepted 3, best |IC| 0.0281
      notes: Rank-space q90-minus-median on 5-day returns, gaps and intraday peaks were all accepted (peak version strongest -0.035/-0.030/-0.020); the rank-quantile normalisation transfers to new fields.
  N207 (mutate, parent N176, round 21): MAX normalised by return volatility collapses onto IVOL and timing adds nothing; the weakest step is the normaliser, so  | tried 3, accepted 1, best |IC| 0.0180
      notes: MAX rank minus liquidity rank was accepted (weak Y3 0.011); MAX per median abs return is 0.75 with MAX_BEYOND_2SIGMA10 and the range-rank version is unoriginal with KLEN.
  N208 (crossover, parent N168, round 21): Heavy-volume gains revert asymmetrically and at longer horizons; the reversal should be strongest when the heavy-day gai | tried 3, accepted 0, best |IC| 0.0178
      notes: Conditioning heavy gains on later reversal or quiet follow-through is unoriginal (XS_REV5), unstable or 0.79 correlated; post-hoc conditions on heavy gains add nothing.
  N209 (crossover, parent N168, round 21): Weekly-to-monthly excess-return reversal is gain-side and volume-driven; measure monthly gains weighted by volume, longe | tried 3, accepted 1, best |IC| 0.0239
      notes: Time-series-rank 20-day gains in a surge were accepted (-0.027/-0.025/-0.020); volume-weighted gains are 0.88 with XSRET_VW_MINUS_EW20 and 40v250 windows are weak (0.013).
  N210 (crossover, parent N168, round 21): Monthly gains revert most when activity stayed elevated; define sustained activity as a volume floor above normal, a hig | tried 3, accepted 2, best |IC| 0.0215
      notes: Volume-floor and persistent-activity conditions on 10/20-day gains were both accepted (0.017-0.022); combining volume and range surges exceeded the depth limit.
  N211 (explore, parent R, round 22): Serial dependence of a stock's own excess returns (autocorrelation and variance ratio) separates stocks dominated by tre | tried 3, accepted 0, best |IC| 0.0059
  N212 (explore, parent R, round 22): The frequency of days a stock lands in the cross-sectional top or bottom decile, rather than the size of those days, mea | tried 3, accepted 0, best |IC| 0.0081
  N213 (explore, parent R, round 22): The distance of price from the volume-weighted cost basis of recent holders (short- versus long-window VWAP) measures un | tried 3, accepted 0, best |IC| 0.0140
  N214 (explore, parent R, round 22): The timing of the recent volume peak relative to the price peak reveals whether attention preceded or followed the price | tried 3, accepted 0, best |IC| 0.0121
  N215 (mutate, parent N156, round 22): Heavy-volume gains revert, but magnitude-based gain fields are saturated; the weakest step is the normalisation, so meas | tried 3, accepted 0, best |IC| 0.0097
  N216 (mutate, parent N96, round 22): The MAX effect exists but volatility normalisation fails; normalise extremes in each stock's own time-series distributio | tried 3, accepted 2, best |IC| 0.0215
  N217 (mutate, parent N176, round 22): MAX alone collapses onto IVOL; the weakest step is the statistic, so measure the asymmetry between the upper and lower t | tried 3, accepted 0, best |IC| 0.0152
  N218 (crossover, parent N206, round 22): Rank-space upper-tail normalisation works, and heavy-volume moves and weekly-to-monthly gains revert; apply the q90-minu | tried 3, accepted 2, best |IC| 0.0295
  N219 (crossover, parent N206, round 22): Rank-space normalisation works and moves on abnormal-volume days revert asymmetrically; measure the asymmetry of the ret | tried 3, accepted 1, best |IC| 0.0241
  N220 (crossover, parent N206, round 22): Rank-space upper-tail extremes revert, and gains revert most when activity stays elevated; gate the q90-minus-median ran | tried 3, accepted 0, best |IC| 0.0000

UCB suggestions (node, score): N206 0.0932, N168 0.0868, N218 0.0746, N138 0.0699, N216 0.0666, N210 0.0666, N7 0.0661, N179 0.0654

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  (1.5 * ts_median(volume, 60))
  (demean(returns) > 0)
  (ts_mean(volume, 20) + 1e-12)
  (volume > (1.5 * ts_median(volume, 60)))
  (volume > ts_quantile(volume, 60, 0.85))
  clip(demean(returns), 0, 1)
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  max(demean(returns), 0)
  ts_max(demean(returns), 10)
  ts_quantile(volume, 60, 0.85)
  ts_std(demean(returns), 60)
  ts_sum(demean(returns), 5)

== Ledger: 660 candidates: weak 231, unstable 157, correlated 113, accepted 88, unoriginal 37, empty 18, too_complex 7, invalid 6, repeat 3 ==

== Previous round (22) ==
  [N211] XS_AUTOCORR60 = ts_corr(demean(returns), delay(demean(returns), 1), 60)  -> weak (mean |Rank IC| 0.0029 < 0.015); Rank IC Y1-Y3 [-0.0043, -0.0038, -0.0007]
  [N211] RANK_AUTOCORR40 = ts_corr(rank(returns), delay(rank(returns), 1), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0026, -0.0002, 0.0003]
  [N211] VARRATIO5_120 = (ts_std(pct_change(close, 5), 120) / ((2.236 * ts_std(returns, 120)) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0064, -0.0112, -0.0]
  [N212] TOPDEC_FREQ_SHIFT20_120 = (ts_mean((rank(returns) > 0.9), 20) - ts_mean((rank(returns) > 0.9), 120))  -> empty (constant or mostly missing on the training period)
  [N212] TOPBOT_NETFREQ40 = ts_mean(((rank(returns) > 0.9) - (rank(returns) < 0.1)), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0063, 0.0068, -0.0247]
  [N212] TOPDEC_RECENT_STREAK = decay_linear((rank(pct_change(close, 3)) > 0.9), 20)  -> empty (constant or mostly missing on the training period)
  [N213] COSTBASIS_GAP10_60 = ((ts_sum(dollar_volume, 10) / (ts_sum(volume, 10) + 1)) / ((ts_sum(dollar_volume, 60) / (ts_sum(volume, 60) + 1)) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0101, 0.0074, -0.0138]
  [N213] CLOSE_OVER_COST120_RANK = rank((close / ((ts_sum(dollar_volume, 120) / (ts_sum(volume, 120) + 1)) + 1e-06)))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0091, 0.0094, -0.0095]
  [N213] COSTBASIS_TSZ60 = ts_zscore((close / ((ts_sum(dollar_volume, 20) / (ts_sum(volume, 20) + 1)) + 1e-06)), 60)  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC Y1-Y3 [-0.0166, -0.0192, -0.0063]
  [N214] VOLPEAK_MINUS_PRICEPEAK40 = (ts_argmax(volume, 40) - ts_argmax(close, 40))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0018, -0.0085, 0.0054]
  [N214] PRICE_TROUGH_MINUS_PEAK20 = (ts_argmin(close, 20) - ts_argmax(close, 20))  -> weak (mean |Rank IC| 0.0121 < 0.015); Rank IC Y1-Y3 [0.0215, 0.0064, 0.0084]
  [N214] RETRANK_PEAK_RECENCY20 = ts_argmax(rank(returns), 20)  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC Y1-Y3 [-0.0073, -0.0107, -0.0063]
  [N215] HEAVY_RETRANK_MINUS_MED120 = (ts_mean(where((volume > (1.5 * ts_median(volume, 60))), rank(returns), 0.5), 40) - ts_median(rank(returns), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0002, -0.0111, 0.0088]
  [N215] HEAVY_PEAKRANK_MEAN40 = ts_mean(where((volume > (1.5 * ts_median(volume, 60))), (rank((high / delay(close, 1))) - 0.5), 0), 40)  -> weak (mean |Rank IC| 0.0097 < 0.015); Rank IC Y1-Y3 [0.006, 0.0145, 0.0086]
  [N215] HEAVY_TOPDEC_COUNT40 = ts_sum(((volume > (1.5 * ts_median(volume, 60))) * (rank(returns) > 0.8)), 40)  -> empty (constant or mostly missing on the training period)
  [N216] TSZ_MAX10_120 = ts_max(ts_zscore(demean(returns), 120), 10)  -> correlated (rank correlation 0.79 with IVOL_TERM_RATIO10_120); Rank IC Y1-Y3 [-0.0225, -0.0142, -0.015]
  [N216] RANKQ90_CLOSEVWAP_MINUS_MED120 = (ts_quantile(rank((close / vwap)), 20, 0.9) - ts_median(rank((close / vwap)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0208, -0.0156, -0.0282]
  [N216] RANKQ90_UPSHADOW_MINUS_MED120 = (ts_quantile(rank(((high - max(open, close)) / open)), 20, 0.9) - ts_median(rank(((high - max(open, close)) / open)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0208, -0.0212, -0.0145]
  [N217] TAIL_ASYM_Q90_Q10_20 = (ts_quantile(demean(returns), 20, 0.9) + ts_quantile(demean(returns), 20, 0.1))  -> correlated (rank correlation 0.72 with XS_REV20_DECAY); Rank IC Y1-Y3 [-0.0204, -0.0098, -0.0154]
  [N217] TAIL_RATIO_Q95_Q05_60 = (ts_quantile(demean(returns), 60, 0.95) / (abs(ts_quantile(demean(returns), 60, 0.05)) + 0.001))  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC Y1-Y3 [-0.0141, -0.0046, -0.0144]
  [N217] TAIL_ASYM_RANK_SHIFT = (rank(ts_quantile(demean(returns), 20, 0.9)) - rank(abs(ts_quantile(demean(returns), 20, 0.1))))  -> weak (mean |Rank IC| 0.0085 < 0.015); Rank IC Y1-Y3 [-0.0131, -0.0057, -0.0067]
  [N218] RANKQ90_HEAVY_MINUS_MED120 = (ts_quantile(where((volume > ts_median(volume, 60)), rank(returns), 0.5), 20, 0.9) - ts_median(rank(returns), 120))  -> accepted; Rank IC Y1-Y3 [-0.0152, -0.0278, -0.0064]
  [N218] RANKQ90_20D_MINUS_MED120 = (ts_quantile(rank(pct_change(close, 20)), 40, 0.9) - ts_median(rank(pct_change(close, 20)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0178, -0.0189, -0.0236]
  [N218] RANKQ90_VOLSCALED_RET_MINUS_MED120 = (ts_quantile(rank((returns * (volume / (ts_median(volume, 60) + 1)))), 20, 0.9) - ts_median(rank((returns * (volume / (ts_median(volume, 60) + 1)))), 120))  -> correlated (rank correlation 0.88 with RANKQ90_20_MINUS_MED120); Rank IC Y1-Y3 [-0.0321, -0.0271, -0.0293]
  [N219] HEAVY_RANK_TAIL_ASYM40 = ((ts_quantile(where((volume > (1.5 * ts_median(volume, 60))), rank(returns), 0.5), 40, 0.9) + ts_quantile(where((volume > (1.5 * ts_median(volume, 60))), rank(returns), 0.5), 40, 0.1)) - 1)  -> accepted; Rank IC Y1-Y3 [0.0145, 0.0166, 0.0165]
  [N219] HEAVY_RANKQ95_40 = ts_quantile((rank(returns) * (volume > (1.5 * ts_median(volume, 60)))), 40, 0.95)  -> correlated (rank correlation 0.90 with XSGAIN_ON_VOL15X60_40); Rank IC Y1-Y3 [-0.0252, -0.0195, -0.0276]
  [N219] HEAVY_VS_QUIET_RANKQ90 = (ts_quantile(where((volume > ts_median(volume, 60)), rank(returns), 0.5), 40, 0.9) - ts_quantile(where((volume <= ts_median(volume, 60)), rank(returns), 0.5), 40, 0.9))  -> weak (mean |Rank IC| 0.0035 < 0.015); Rank IC Y1-Y3 [0.0018, 0.0011, 0.0075]
  [N220] RANKQ90_IN_SURGE20_120 = where((ts_mean(volume, 20) > (1.3 * ts_mean(volume, 120))), (ts_quantile(rank(returns), 20, 0.9) - ts_median(rank(returns), 120)), 0)  -> unoriginal (structural similarity 1.00 with RANKQ90_20_MINUS_MED120)
  [N220] RANKQ90_PEAK_IN_FLOOR = where((ts_min(volume, 10) > ts_median(volume, 120)), (ts_quantile(rank((high / delay(close, 1))), 20, 0.9) - ts_median(rank((high / delay(close, 1))), 120)), 0)  -> unoriginal (structural similarity 1.00 with RANKQ90_PEAK_MINUS_MED120)
  [N220] RANKQ90_5D_IN_PERSIST = where((ts_mean((volume > ts_median(volume, 120)), 20) > 0.7), (ts_quantile(rank(pct_change(close, 5)), 20, 0.9) - ts_median(rank(pct_change(close, 5)), 120)), 0)  -> unoriginal (structural similarity 1.00 with RANKQ90_5D_MINUS_MED120)

== Your task (round 23) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N156: Heavy-volume gains revert, but contrasting them with quiet-day gains is structurally the same factor; the weakest step i (tried 3, accepted 0, rejections [('correlated', 3)])
   - 1 x mutate N96: The MAX effect exists but volatility normalisation fails; the weakest step is normalisation, so measure MAX against the  (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('unoriginal', 1)])
   - 1 x mutate N176: The MAX effect exists but normalisations collapse onto IVOL; the weakest step is normalisation, so measure the MAX again (tried 3, accepted 0, rejections [('weak', 2), ('repeat', 1)])
   - 1 x crossover N206 x N168: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Heavy-volume gains revert, and excess-return reversal works at weekly-to-monthly horizons;]
   - 1 x crossover N206 x N218: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Rank-space upper-tail normalisation works, and heavy-volume moves and weekly-to-monthly ga]
   - 1 x crossover N206 x N138: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Reversal of moves made on abnormal own-volume days is asymmetric: gains and losses made on]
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
