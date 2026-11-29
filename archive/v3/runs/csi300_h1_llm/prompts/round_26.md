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

== Library: 125 factors (20 seed + 105 mined); most recent 60 shown ==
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
  RANKQ80_10_MINUS_MED250 = (ts_quantile(rank(returns), 10, 0.8) - ts_median(rank(returns), 250))   Rank IC [-0.0333, -0.0241, -0.0275]
  RANKQ90_DVRANK_MINUS_MED120 = (ts_quantile(rank(dollar_volume), 20, 0.9) - ts_median(rank(dollar_volume), 120))   Rank IC [-0.0253, -0.02, -0.02]
  RANKQ90_EFFICIENCY_MINUS_MED120 = (ts_quantile(rank((returns / ((high / low) - 0.999))), 20, 0.9) - ts_median(rank((returns / ((high / low) - 0.999))), 120))   Rank IC [-0.0236, -0.0201, -0.0174]
  RANKQ90_20_MINUS_Q90_120 = (ts_quantile(rank(returns), 20, 0.9) - ts_quantile(rank(returns), 120, 0.9))   Rank IC [-0.0225, -0.0136, -0.0228]
  RANKQ90_PEAK5_MINUS_MED120 = (ts_quantile(rank((ts_max(high, 5) / delay(close, 5))), 20, 0.9) - ts_median(rank((ts_max(high, 5) / delay(close, 5))), 120))   Rank IC [-0.0245, -0.0205, -0.0114]
  RANKQ90_HEAVYRET_MINUS_MED120 = (ts_quantile(rank(where((volume > ts_quantile(volume, 120, 0.8)), returns, 0)), 20, 0.9) - ts_median(rank(where((volume > ts_quantile(volume, 120, 0.8)), returns, 0)), 120))   Rank IC [-0.027, -0.0168, -0.0211]
  DVRANK_PEAK_VS_MEAN20 = (ts_max(rank(dollar_volume), 20) - ts_mean(rank(dollar_volume), 20))   Rank IC [-0.0241, -0.0239, -0.0057]
  RANKQ90_RANGE_MINUS_MED120 = (ts_quantile(rank((high / low)), 20, 0.9) - ts_median(rank((high / low)), 120))   Rank IC [-0.0189, -0.0199, -0.014]
  ACTIVE20D_RANKQ90_MINUS_MED120 = (ts_quantile(where((ts_mean(volume, 20) > ts_mean(volume, 120)), rank(pct_change(close, 20)), 0.5), 40, 0.9) - ts_median(rank(pct_change(close, 20)), 120))   Rank IC [-0.0094, -0.0323, -0.0071]
  RANKQ90_10D40_MINUS_MED200 = (ts_quantile(rank(pct_change(close, 10)), 40, 0.9) - ts_median(rank(pct_change(close, 10)), 200))   Rank IC [-0.0226, -0.0221, -0.0266]
  TSRANK_PEAKRANKQ90_120 = ts_rank(ts_quantile(rank((high / delay(close, 1))), 10, 0.9), 120)   Rank IC [-0.0291, -0.0204, -0.0177]
  RANKQ90_DVHI_RET_MINUS_MED120 = (ts_quantile(rank(where((rank(dollar_volume) > ts_quantile(rank(dollar_volume), 60, 0.8)), returns, 0)), 20, 0.9) - ts_median(rank(where((rank(dollar_volume) > ts_quantile(rank(dollar_volume), 60, 0.8)), returns, 0)), 120))   Rank IC [-0.0289, -0.0093, -0.0233]
  RANKQ90_WIDE_RET_MINUS_MED120 = (ts_quantile(rank(where(((high / low) > ts_quantile((high / low), 120, 0.8)), returns, 0)), 20, 0.9) - ts_median(rank(where(((high / low) > ts_quantile((high / low), 120, 0.8)), returns, 0)), 120))   Rank IC [-0.0235, -0.0191, -0.0183]
  RANKQ90_PEAK20_MINUS_MED120 = (ts_quantile(rank((ts_max(high, 20) / delay(close, 20))), 20, 0.9) - ts_median(rank((ts_max(high, 20) / delay(close, 20))), 120))   Rank IC [-0.0214, -0.0162, -0.0198]
  RANKQ90_BODY_MINUS_MED120 = (ts_quantile(rank(((close - open) / ((high - low) + (0.001 * close)))), 20, 0.9) - ts_median(rank(((close - open) / ((high - low) + (0.001 * close)))), 120))   Rank IC [-0.0148, -0.0207, -0.0185]
  RANKQ90_ACTIVE5D_MINUS_MED120 = (ts_quantile(rank(where((ts_mean(volume, 5) > ts_mean(volume, 60)), pct_change(close, 5), 0)), 20, 0.9) - ts_median(rank(where((ts_mean(volume, 5) > ts_mean(volume, 60)), pct_change(close, 5), 0)), 120))   Rank IC [-0.0235, -0.0086, -0.0197]
  HEAVY_INTRA_XS40 = ts_sum(where((volume > ts_quantile(volume, 120, 0.8)), demean((close / open)), 0), 40)   Rank IC [-0.0187, -0.0101, -0.0192]

== Hypothesis tree (most recent 40 nodes) ==
  N211 (explore, parent R, round 22): Serial dependence of a stock's own excess returns (autocorrelation and variance ratio) separates stocks dominated by tre | tried 3, accepted 0, best |IC| 0.0059
      notes: Serial dependence of excess returns is absent: lag-1 autocorrelation is weak (0.003), rank autocorrelation is ~0 and flips, and the 5-day variance ratio fades to 0 in Y3. Drop this branch.
  N212 (explore, parent R, round 22): The frequency of days a stock lands in the cross-sectional top or bottom decile, rather than the size of those days, mea | tried 3, accepted 0, best |IC| 0.0081
      notes: Decile-frequency counts are empty, or flip sign (net top-minus-bottom frequency goes -0.006/+0.007/-0.025). Hit frequency does not replace the size of the tail.
  N213 (explore, parent R, round 22): The distance of price from the volume-weighted cost basis of recent holders (short- versus long-window VWAP) measures un | tried 3, accepted 0, best |IC| 0.0140
      notes: VWAP cost-basis gaps flip in Y2 (short vs long cost basis, close over 120-day cost). The 60-day z-score is consistently negative but below threshold (0.014, Y3 0.006).
  N214 (explore, parent R, round 22): The timing of the recent volume peak relative to the price peak reveals whether attention preceded or followed the price | tried 3, accepted 0, best |IC| 0.0121
      notes: Peak-timing measures are weak or unstable. Volume-peak minus price-peak flips, trough-minus-peak timing is Y1-driven (0.022 then ~0.007) and return-rank peak recency is weak (0.008).
  N215 (mutate, parent N156, round 22): Heavy-volume gains revert, but magnitude-based gain fields are saturated; the weakest step is the normalisation, so meas | tried 3, accepted 0, best |IC| 0.0097
      notes: Rank-normalised heavy-day fields fail. Mean heavy-day return rank flips, heavy peak-rank mean is weak and positive (0.010) and the heavy top-rank count is empty. Using a rank mean instead of a tail statistic loses the signal.
  N216 (mutate, parent N96, round 22): The MAX effect exists but volatility normalisation fails; normalise extremes in each stock's own time-series distributio | tried 3, accepted 2, best |IC| 0.0215
      notes: Rank-space q90-minus-median on close/vwap and upper shadow were both accepted (0.015-0.028). The time-series z-score MAX is 0.79 with IVOL_TERM_RATIO10_120, so the normalisation has to be in cross-sectional rank space.
  N217 (mutate, parent N176, round 22): MAX alone collapses onto IVOL; the weakest step is the statistic, so measure the asymmetry between the upper and lower t | tried 3, accepted 0, best |IC| 0.0152
      notes: Tail-asymmetry statistics on raw excess returns fail: q90+q10 is 0.72 with XS_REV20_DECAY, and the tail ratio and rank tail shift are weak (0.009-0.011). Upper/lower asymmetry on raw returns restates reversal.
  N218 (crossover, parent N206, round 22): Rank-space upper-tail normalisation works, and heavy-volume moves and weekly-to-monthly gains revert; apply the q90-minu | tried 3, accepted 2, best |IC| 0.0295
      notes: Heavy-day rank q90 (weak Y3 0.006) and 20-day return rank q90 over 40 days were accepted. The volume-scaled return rank is 0.88 with RANKQ90_20_MINUS_MED120, so scaling the same field by volume adds nothing.
  N219 (crossover, parent N206, round 22): Rank-space normalisation works and moves on abnormal-volume days revert asymmetrically; measure the asymmetry of the ret | tried 3, accepted 1, best |IC| 0.0241
      notes: Heavy-day rank tail asymmetry was accepted with a positive sign (0.015-0.017). The heavy q95 alone is 0.90 with XSGAIN_ON_VOL15X60_40, and the heavy-vs-quiet q90 difference is ~0. The asymmetry, not the upper tail, is what is new.
  N220 (crossover, parent N206, round 22): Rank-space upper-tail extremes revert, and gains revert most when activity stays elevated; gate the q90-minus-median ran | tried 3, accepted 0, best |IC| 0.0000
      notes: Gating existing rank-q90 factors with volume conditions is structurally identical to the ungated factors (similarity 1.00). Conditions have to enter inside the ranked field, not as an outer where().
  N221 (explore, parent R, round 23): A stock's systematic exposure to the market (beta, downside correlation, co-movement with the size of market moves) is m | tried 3, accepted 0, best |IC| 0.0065
      notes: Market beta, downside-minus-total correlation and coskew all flip sign across years (|IC| <= 0.015 in Y1 only); systematic exposure carries no stable 1-day signal in CSI 300. Drop.
  N222 (explore, parent R, round 23): Information that arrives continuously as many small moves (frog-in-the-pan) is underreacted to, while the same cumulativ | tried 3, accepted 0, best |IC| 0.0061
      notes: Frog-in-the-pan discreteness measures are weak (0.003-0.006); sign-count information continuity adds nothing. Drop.
  N223 (explore, parent R, round 23): Lower shadows (intraday dips that were bought back) mark absorbed selling pressure and price support, especially on acti | tried 3, accepted 0, best |IC| 0.0000
      notes: All lower-shadow formulas are unoriginal (similarity 1.00 with KLOW), including the rank-q90 form; the lower-shadow field is blocked.
  N224 (explore, parent R, round 23): How far price deviates from its own recent linear trend, and how clean that trend is, separates orderly trends from stre | tried 3, accepted 0, best |IC| 0.0155
      notes: Trend residual over volatility is consistently negative but weak (0.012); signed R2 is Y1-driven; the 60-day residual rank is 0.77 with XS_REV20_DECAY. Trend deviation restates reversal.
  N225 (mutate, parent N156, round 23): Heavy-volume gains revert, but raw gain magnitudes are saturated; the weakest step is the gain's unit, so measure heavy- | tried 3, accepted 0, best |IC| 0.0186
      notes: Changing the unit of heavy-day gains (ts-rank, per volume ratio, share of total move) stays 0.86-0.90 with XSGAIN_HEAVY2X_DECAY60; heavy-gain magnitudes are saturated in every unit.
  N226 (mutate, parent N96, round 23): The MAX effect survives in rank space; the weakest step is the field, so apply rank-space upper-tail normalisation to at | tried 3, accepted 1, best |IC| 0.0204
      notes: Return-per-range rank q90 was accepted (-0.024/-0.020/-0.017); the volume-ratio rank q90 dies in Y3 and the return-minus-liquidity rank flips, so only price-based fields transfer.
  N227 (mutate, parent N176, round 23): MAX alone collapses onto IVOL; the weakest step is the statistic, so compare the recent rank-space tail with the stock's | tried 3, accepted 1, best |IC| 0.0250
      notes: Recent q90 minus the stock's own long q90 was accepted (-0.023/-0.014/-0.023); q90 minus a same-window median is weak (0.006) and weekly-max averages are 0.87 with RANKQ90_20_MINUS_MED120. The long-window baseline is essential.
  N228 (crossover, parent N206, round 23): Rank-space upper-tail normalisation works, and heavy-volume moves revert; put the volume information inside the ranked f | tried 3, accepted 1, best |IC| 0.0239
      notes: Liquidity-rank q90 minus median was accepted (-0.025/-0.020/-0.020); return x liquidity rank products flip and surge-scaled 5-day returns are 0.94 with the plain 5-day version.
  N229 (crossover, parent N206, round 23): Rank-space q90-minus-median transfers to new fields; apply it to multi-day stretch fields (5-day peak excursion, distanc | tried 3, accepted 2, best |IC| 0.0283
      notes: 5-day peak excursion rank q90 and q80 over 10 days minus 250-day median were both accepted (the latter strong, -0.033/-0.024/-0.028); close over 5-day MA is 0.85 with the 5-day return version.
  N230 (crossover, parent N206, round 23): Rank-space tails of abnormal-volume days revert asymmetrically (the accepted positive tail asymmetry); extend the asymme | tried 3, accepted 0, best |IC| 0.0139
      notes: Extending heavy-day rank tail asymmetry to 2x volume, intraday extremes or heavy weeks is weak (0.008-0.014); only the original 1.5x median close-to-close asymmetry works.
  N231 (explore, parent R, round 24): Concentration of recent trading in a single burst day (attention shock) rather than steady activity marks transient reta | tried 3, accepted 1, best |IC| 0.0179
      notes: Liquidity-rank peak vs 20-day mean was accepted (-0.024/-0.024/-0.006, weak Y3); raw volume peak share is 0.71 with DV_LOGSTD20 and 5v60 peak ratio is weak (0.008). Burst concentration only works in rank space.
  N232 (explore, parent R, round 24): Anchoring on the 52-week high and low makes investors under- or over-react near those reference prices. | tried 3, accepted 0, best |IC| 0.0115
      notes: 52-week anchoring fails: high proximity is weak (0.012, Y2-driven), position in the 252-day range flips, and the rank-shift version exceeds the look-back limit. Drop.
  N233 (explore, parent R, round 24): Lead-lag between abnormal volume and the next day's excess return reveals whether volume shocks carry information that i | tried 3, accepted 0, best |IC| 0.0094
      notes: Volume-return lead-lag correlations are weak (0.005-0.009) or flip; lagged volume shocks carry no stable next-day information. Drop.
  N234 (explore, parent R, round 24): Path efficiency (net move divided by total distance travelled) separates clean directional moves from choppy noise; effi | tried 3, accepted 0, best |IC| 0.0171
      notes: Path efficiency is weak (0.008) or flips in rank-shift form; signed excess efficiency is 0.81 with XS_REV20_DECAY. Efficiency restates reversal.
  N235 (mutate, parent N156, round 24): Heavy-volume days set reference prices for the investors who traded on them; the weakest step was measuring gains, so in | tried 3, accepted 0, best |IC| 0.0144
      notes: Heavy-day reference prices are weak: overhang 0.005, cushion just below threshold (0.014, consistently negative); the 120-day version exceeds look-back. Reference-price idea is marginal.
  N236 (mutate, parent N96, round 24): The MAX effect is relative to each stock's own history; the weakest step is the normaliser, so compare the recent extrem | tried 3, accepted 0, best |IC| 0.0242
      notes: Own-history MAX normalisers collapse onto existing factors: q95-250 baseline is 0.75 with MAX_ATTN_MINUS_QUIET20, z-score q90 is 0.84 with RANKQ90_20_MINUS_MED120, ts-rank weekly max is a repeat.
  N237 (mutate, parent N176, round 24): MAX collapses onto IVOL because both rank stocks by dispersion; the weakest step is the normalisation, so subtract the v | tried 3, accepted 0, best |IC| 0.0083
      notes: Subtracting the volatility rank from MAX kills the signal (0.008) or is unoriginal (IVOL_DEMEAN20); peak minus range rank flips. MAX's content is largely volatility.
  N238 (crossover, parent N206, round 24): Rank-space q90-minus-baseline normalisation works and gains on heavy volume and at weekly-to-monthly horizons revert; ap | tried 3, accepted 1, best |IC| 0.0216
      notes: Heavy-day (q80 volume) return rank q90 was accepted (-0.027/-0.017/-0.021); up-week liquidity q90 dies in Y3 and the 60-day q90 exceeds look-back.
  N239 (crossover, parent N206, round 24): Rank-space upper tails revert and conditions must enter inside the ranked field; apply q90 to returns on liquidity-risin | tried 3, accepted 1, best |IC| 0.0163
      notes: Active-20d return rank q90 accepted but Y1/Y3 weak (-0.009/-0.032/-0.007); liquidity-rising gate is 0.94 with the heavy version and Sharpe scaling is 0.88 with the plain 20-day version.
  N240 (crossover, parent N206, round 24): Rank-space q90-minus-median transfers to stretch fields; apply it to daily range, rebound from the recent low and multi- | tried 3, accepted 1, best |IC| 0.0186
      notes: Daily range rank q90 accepted (-0.019/-0.020/-0.014); rebound-off-low is 0.77 with the 5-day peak version and the 10-day range version is weak (0.010).
  N241 (explore, parent R, round 25): Overnight and intraday returns are driven by different investor clienteles (overnight by retail order flow at the open,  | tried 3, accepted 0, best |IC| 0.0123
  N242 (explore, parent R, round 25): The share of trading that occurs on down days relative to up days reveals whether volume is distribution (selling into w | tried 3, accepted 0, best |IC| 0.0147
  N243 (explore, parent R, round 25): The shape of a stock's own volume distribution (how skewed and how high its quiet-day floor is) distinguishes steady ins | tried 3, accepted 0, best |IC| 0.0145
  N244 (explore, parent R, round 25): Opening gaps that are faded intraday versus gaps that extend reveal whether the open overshoots; repeated large gaps tha | tried 3, accepted 0, best |IC| 0.0060
  N245 (mutate, parent N156, round 25): Heavy-volume gains revert, but close-to-close gain magnitudes are saturated; the weakest step is the field, so measure w | tried 3, accepted 1, best |IC| 0.0182
  N246 (mutate, parent N236, round 25): The MAX effect is relative to each stock's own history, but subtracting own quantiles collapses onto existing factors; t | tried 3, accepted 1, best |IC| 0.0232
  N247 (mutate, parent N96, round 25): The MAX effect exists but volatility normalisation fails; the weakest step is the field, so apply rank-space upper-tail  | tried 3, accepted 1, best |IC| 0.0299
  N248 (crossover, parent N206, round 25): Rank-space upper-tail normalisation works and excess returns revert at weekly-to-monthly horizons; apply it to intermedi | tried 3, accepted 2, best |IC| 0.0247
  N249 (crossover, parent N206, round 25): Rank-space upper tails revert and heavy-activity conditions must enter inside the ranked field; define activity by liqui | tried 3, accepted 2, best |IC| 0.0222
  N250 (crossover, parent N206, round 25): Rank-space q90-minus-median transfers to multi-day stretch fields; apply it to the 20-day peak excursion, the upside-onl | tried 3, accepted 1, best |IC| 0.0191

UCB suggestions (node, score): N206 0.0933, N168 0.0869, N218 0.0746, N229 0.0734, N138 0.0699, N248 0.0698, N249 0.0674, N216 0.0667

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  (1.5 * ts_median(volume, 60))
  (2 * ts_mean(volume, 20))
  (demean(returns) > 0)
  (high - max(open, close))
  (open / delay(close, 1))
  (returns - demean(returns))
  (volume > (1.5 * ts_median(volume, 60)))
  (volume > (2 * ts_mean(volume, 20)))
  (volume > ts_median(volume, 60))
  clip(demean(returns), 0, 1)
  log((dollar_volume + 1))
  max(demean(returns), 0)
  rank((high / low))
  ts_quantile(volume, 60, 0.85)

== Ledger: 750 candidates: weak 257, unstable 173, correlated 134, accepted 105, unoriginal 41, empty 18, invalid 11, too_complex 7, repeat 4 ==

== Previous round (25) ==
  [N241] OVN_MINUS_INTRA_XS20 = (ts_sum(demean(((open / delay(close, 1)) - 1)), 20) - ts_sum(demean(((close / open) - 1)), 20))  -> weak (mean |Rank IC| 0.0123 < 0.015); Rank IC Y1-Y3 [0.0218, 0.0063, 0.0088]
  [N241] OVN_INTRA_XSCORR40 = ts_corr(demean((open / delay(close, 1))), demean((close / open)), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0071, -0.0041, 0.001]
  [N241] INTRA_OVN_VOLRATIO20 = (ts_std(demean((close / open)), 20) / (ts_std(demean((open / delay(close, 1))), 20) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0023, -0.0016, -0.0067]
  [N242] DOWNVOL_SHARE20 = (ts_sum(where((returns < 0), volume, 0), 20) / (ts_sum(volume, 20) + 1))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC Y1-Y3 [0.0236, 0.0113, 0.0092]
  [N242] DVRANK_SLOPE20 = ts_slope(rank(dollar_volume), 20)  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC Y1-Y3 [-0.0205, -0.0191, -0.0022]
  [N242] UPDAY_DVRANK_EXCESS40 = (ts_mean(where((returns > 0), rank(dollar_volume), 0.5), 40) - ts_mean(where((returns < 0), rank(dollar_volume), 0.5), 40))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0042, -0.001, 0.0098]
  [N243] LOGVOL_SKEW60 = ts_skew(log((volume + 1)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0021, -0.0215, 0.0074]
  [N243] VOLFLOOR_RATIO20_120 = (ts_quantile(volume, 20, 0.1) / (ts_median(volume, 120) + 1))  -> weak (mean |Rank IC| 0.0082 < 0.015); Rank IC Y1-Y3 [-0.0033, -0.0078, -0.0135]
  [N243] VOLRATIO_RANK_STD20 = ts_std(rank((volume / ts_mean(volume, 20))), 20)  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC Y1-Y3 [-0.016, -0.014, -0.0136]
  [N244] GAPUP_FADE_SUM20 = ts_sum(where(((open / delay(close, 1)) > 1.02), ((open - close) / delay(close, 1)), 0), 20)  -> weak (mean |Rank IC| 0.0060 < 0.015); Rank IC Y1-Y3 [-0.0048, -0.0056, -0.0075]
  [N244] GAPDOWN_RECOVER_SUM20 = ts_sum(where(((open / delay(close, 1)) < 0.98), ((close - open) / delay(close, 1)), 0), 20)  -> weak (mean |Rank IC| 0.0046 < 0.015); Rank IC Y1-Y3 [0.0003, 0.0127, 0.0007]
  [N244] GAP_INTRA_SIGNAGREE40 = ts_mean((sign(demean((open / delay(close, 1)))) * sign(demean((close / open)))), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0079, -0.0015, -0.0002]
  [N245] HEAVY_INTRA_XS40 = ts_sum(where((volume > ts_quantile(volume, 120, 0.8)), demean((close / open)), 0), 40)  -> accepted; Rank IC Y1-Y3 [-0.0187, -0.0101, -0.0192]
  [N245] HEAVY_UPSHADOW40 = ts_sum(where((volume > ts_quantile(volume, 120, 0.8)), ((high - max(open, close)) / open), 0), 40)  -> correlated (rank correlation 0.73 with XSGAIN_ON_VOL15X60_40); Rank IC Y1-Y3 [-0.0188, -0.0124, -0.0234]
  [N245] HEAVY_RANGE_RANK_MEAN40 = (ts_mean(where((volume > ts_quantile(volume, 120, 0.8)), rank((high / low)), 0.5), 40) - 0.5)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0001, 0.0043, -0.0004]
  [N246] TSZ_RANKQ90_10_120 = ts_zscore(ts_quantile(rank(returns), 10, 0.9), 120)  -> correlated (rank correlation 0.72 with RANKQ80_10_MINUS_MED250); Rank IC Y1-Y3 [-0.0278, -0.0227, -0.0192]
  [N246] TSRANK_PEAKRANKQ90_120 = ts_rank(ts_quantile(rank((high / delay(close, 1))), 10, 0.9), 120)  -> accepted; Rank IC Y1-Y3 [-0.0291, -0.0204, -0.0177]
  [N246] TSZ_RANKMAX5_60 = ts_zscore(ts_max(rank(returns), 5), 60)  -> correlated (rank correlation 0.86 with XS_MAX_SHIFT5_60); Rank IC Y1-Y3 [-0.0201, -0.0196, -0.0259]
  [N247] RANKQ90_INTRA_MINUS_MED120 = (ts_quantile(rank((close / open)), 20, 0.9) - ts_median(rank((close / open)), 120))  -> correlated (rank correlation 0.80 with RANKQ90_20_MINUS_MED120); Rank IC Y1-Y3 [-0.0243, -0.0201, -0.0292]
  [N247] RANKQ90_BODY_MINUS_MED120 = (ts_quantile(rank(((close - open) / ((high - low) + (0.001 * close)))), 20, 0.9) - ts_median(rank(((close - open) / ((high - low) + (0.001 * close)))), 120))  -> accepted; Rank IC Y1-Y3 [-0.0148, -0.0207, -0.0185]
  [N247] RANKQ90_VWAPCHG_MINUS_MED120 = (ts_quantile(rank(((vwap / delay(vwap, 1)) - 1)), 20, 0.9) - ts_median(rank(((vwap / delay(vwap, 1)) - 1)), 120))  -> correlated (rank correlation 0.74 with RANKQ90_20_MINUS_MED120); Rank IC Y1-Y3 [-0.0315, -0.0271, -0.0311]
  [N248] RANKQ90_3D_MINUS_MED120 = (ts_quantile(rank(pct_change(close, 3)), 20, 0.9) - ts_median(rank(pct_change(close, 3)), 120))  -> correlated (rank correlation 0.85 with RANKQ90_5D_MINUS_MED120); Rank IC Y1-Y3 [-0.0242, -0.0255, -0.0243]
  [N248] RANKQ90_10D40_MINUS_MED200 = (ts_quantile(rank(pct_change(close, 10)), 40, 0.9) - ts_median(rank(pct_change(close, 10)), 200))  -> accepted; Rank IC Y1-Y3 [-0.0226, -0.0221, -0.0266]
  [N248] RANKQ90_ACTIVE5D_MINUS_MED120 = (ts_quantile(rank(where((ts_mean(volume, 5) > ts_mean(volume, 60)), pct_change(close, 5), 0)), 20, 0.9) - ts_median(rank(where((ts_mean(volume, 5) > ts_mean(volume, 60)), pct_change(close, 5), 0)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0235, -0.0086, -0.0197]
  [N249] RANKQ90_DVHI_RET_MINUS_MED120 = (ts_quantile(rank(where((rank(dollar_volume) > ts_quantile(rank(dollar_volume), 60, 0.8)), returns, 0)), 20, 0.9) - ts_median(rank(where((rank(dollar_volume) > ts_quantile(rank(dollar_volume), 60, 0.8)), returns, 0)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0289, -0.0093, -0.0233]
  [N249] RANKQ90_WIDE_RET_MINUS_MED120 = (ts_quantile(rank(where(((high / low) > ts_quantile((high / low), 120, 0.8)), returns, 0)), 20, 0.9) - ts_median(rank(where(((high / low) > ts_quantile((high / low), 120, 0.8)), returns, 0)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0235, -0.0191, -0.0183]
  [N249] RANKQ90_HEAVY_CLOSEVWAP_MINUS_MED120 = (ts_quantile(rank(where((volume > ts_quantile(volume, 120, 0.8)), (close / vwap), 1)), 20, 0.9) - ts_median(rank(where((volume > ts_quantile(volume, 120, 0.8)), (close / vwap), 1)), 120))  -> correlated (rank correlation 0.75 with RANKQ90_HEAVYRET_MINUS_MED120); Rank IC Y1-Y3 [-0.0277, -0.0207, -0.0183]
  [N250] RANKQ90_PEAK20_MINUS_MED120 = (ts_quantile(rank((ts_max(high, 20) / delay(close, 20))), 20, 0.9) - ts_median(rank((ts_max(high, 20) / delay(close, 20))), 120))  -> accepted; Rank IC Y1-Y3 [-0.0214, -0.0162, -0.0198]
  [N250] RANKQ90_UPPATH5_MINUS_MED120 = (ts_quantile(rank(ts_sum(max(returns, 0), 5)), 20, 0.9) - ts_median(rank(ts_sum(max(returns, 0), 5)), 120))  -> invalid (ValueError: mmap length is greater than file size)
  [N250] RANKQ90_VWAPDEV10_MINUS_MED120 = (ts_quantile(rank((vwap / ts_mean(vwap, 10))), 20, 0.9) - ts_median(rank((vwap / ts_mean(vwap, 10))), 120))  -> invalid (ValueError: mmap length is greater than file size)

== Your task (round 26) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N156: Heavy-volume gains revert, but contrasting them with quiet-day gains is structurally the same factor; the weakest step i (tried 3, accepted 0, rejections [('correlated', 3)])
   - 1 x mutate N236: The MAX effect is relative to each stock's own history; the weakest step is the normaliser, so compare the recent extrem (tried 3, accepted 0, rejections [('correlated', 2), ('repeat', 1)])
   - 1 x mutate N96: The MAX effect exists but volatility normalisation fails; the weakest step is normalisation, so measure MAX against the  (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('unoriginal', 1)])
   - 1 x crossover N206 x N168: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Heavy-volume gains revert, and excess-return reversal works at weekly-to-monthly horizons;]
   - 1 x crossover N206 x N218: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Rank-space upper-tail normalisation works, and heavy-volume moves and weekly-to-monthly ga]
   - 1 x crossover N206 x N229: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Rank-space q90-minus-median transfers to new fields; apply it to multi-day stretch fields ]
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
