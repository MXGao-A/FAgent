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

== Library: 154 factors (20 seed + 134 mined); most recent 60 shown ==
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
  TSRANK_CLOSEVWAP_RANKQ90_120 = ts_rank(ts_quantile(rank((close / vwap)), 10, 0.9), 120)   Rank IC [-0.0187, -0.0182, -0.0207]
  TSRANK_RET5_RANKQ90_120 = ts_rank(ts_quantile(rank(pct_change(close, 5)), 10, 0.9), 120)   Rank IC [-0.0256, -0.0171, -0.0145]
  RANKQ90_CLV_MINUS_MED120 = (ts_quantile(rank(((close - low) / ((high - low) + (0.001 * close)))), 20, 0.9) - ts_median(rank(((close - low) / ((high - low) + (0.001 * close)))), 120))   Rank IC [-0.0136, -0.0198, -0.0132]
  DVJUMP_INTRA_XS40 = ts_sum(where(((rank(dollar_volume) - delay(rank(dollar_volume), 1)) > 0.2), demean((close / open)), 0), 40)   Rank IC [-0.0207, -0.011, -0.0136]
  RANKQ80_10_HEAVY_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 60, 0.8)), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))   Rank IC [-0.04, -0.0322, -0.0167]
  RANKQ90_TSRANKCLOSE20_MINUS_MED1 = (ts_quantile(rank(ts_rank(close, 20)), 20, 0.9) - ts_median(rank(ts_rank(close, 20)), 120))   Rank IC [-0.0233, -0.0226, -0.01]
  TSRANK_HEAVYRET_RANKQ90_120 = ts_rank(ts_quantile(rank(where((volume > ts_quantile(volume, 60, 0.8)), returns, 0)), 10, 0.9), 120)   Rank IC [-0.0291, -0.0148, -0.0098]
  RANKQ90_UPPATH20_40_MINUS_MED120 = (ts_quantile(rank(ts_sum(max(returns, 0), 20)), 40, 0.9) - ts_median(rank(ts_sum(max(returns, 0), 20)), 120))   Rank IC [-0.0189, -0.0157, -0.0127]
  TSRANK_RET10_RANKQ90_200 = ts_rank(ts_quantile(rank(pct_change(close, 10)), 20, 0.9), 200)   Rank IC [-0.0248, -0.0079, -0.014]
  RANKQ90_HEAVYINTRA_MINUS_MED120 = (ts_quantile(rank(where((volume > ts_quantile(volume, 120, 0.8)), (close / open), 1)), 20, 0.9) - ts_median(rank((close / open)), 120))   Rank IC [-0.0237, -0.0287, -0.0237]
  TSRANK_INTRADAY_RANKQ90_120 = ts_rank(ts_quantile(rank((close / open)), 10, 0.9), 120)   Rank IC [-0.0258, -0.0206, -0.0171]
  RANKQ80_10_UPPATH10_MINUS_MED240 = (ts_quantile(rank(ts_sum(max(returns, 0), 10)), 10, 0.8) - ts_median(rank(ts_sum(max(returns, 0), 10)), 240))   Rank IC [-0.0332, -0.017, -0.0111]
  TSRANK_ACTIVE5D_RANKQ90_120 = ts_rank(ts_quantile(rank(where((ts_mean(volume, 5) > ts_mean(volume, 60)), pct_change(close, 5), 0)), 10, 0.9), 120)   Rank IC [-0.0231, -0.0115, -0.0143]
  RANKQ90_JOINTRV_MINUS_MED120 = (ts_quantile((rank(returns) * rank((volume / ts_mean(volume, 60)))), 20, 0.9) - ts_median((rank(returns) * rank((volume / ts_mean(volume, 60)))), 120))   Rank IC [-0.0298, -0.0163, -0.0242]
  RANKQ80_10_HEAVYCV_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 60, 0.8)), (close / vwap), 1)), 10, 0.8) - ts_median(rank((close / vwap)), 180))   Rank IC [-0.0238, -0.0227, -0.0088]
  RANKQ80_10_JOINTRV_MINUS_MED180 = (ts_quantile((rank(returns) * rank((volume / ts_mean(volume, 60)))), 10, 0.8) - ts_median((rank(returns) * rank((volume / ts_mean(volume, 60)))), 180))   Rank IC [-0.0252, -0.0179, -0.0179]
  TSRANK_DVUP_RET_RANKQ90_120 = ts_rank(ts_quantile(rank(where((rank(dollar_volume) > ts_mean(rank(dollar_volume), 20)), returns, 0)), 10, 0.9), 120)   Rank IC [-0.027, -0.0186, -0.0138]
  RANKQ90_OVN5_MINUS_MED120 = (ts_quantile(rank(ts_sum(((open - delay(close, 1)) / delay(close, 1)), 5)), 20, 0.9) - ts_median(rank(ts_sum(((open - delay(close, 1)) / delay(close, 1)), 5)), 120))   Rank IC [-0.023, -0.0102, -0.0174]
  RANKQ90_CV5MEAN_MINUS_MED120 = (ts_quantile(rank(ts_mean((close / vwap), 5)), 20, 0.9) - ts_median(rank(ts_mean((close / vwap), 5)), 120))   Rank IC [-0.0173, -0.0182, -0.0144]
  RANKQ80_10_HEAVYGAP120_MINUS_MED = (ts_quantile(rank(where((volume > ts_quantile(volume, 120, 0.8)), ((open - delay(close, 1)) / delay(close, 1)), 0)), 10, 0.8) - ts_median(rank(((open - delay(close, 1)) / delay(close, 1))), 180))   Rank IC [-0.0349, -0.0257, -0.0117]
  RANKQ80_10_WIDEINTRA_MINUS_MED18 = (ts_quantile(rank(where(((high / low) > ts_quantile((high / low), 60, 0.8)), (close / open), 1)), 10, 0.8) - ts_median(rank((close / open)), 180))   Rank IC [-0.0259, -0.0257, -0.0174]
  RANKQ90_NEARPEAK10_MINUS_MED120 = (ts_quantile(rank((close / ts_max(close, 10))), 20, 0.9) - ts_median(rank((close / ts_max(close, 10))), 120))   Rank IC [-0.0164, -0.0188, -0.0232]
  RANKQ90_JOINT5DV_MINUS_MED120 = (ts_quantile((rank(pct_change(close, 5)) * rank((ts_mean(volume, 5) / ts_mean(volume, 60)))), 20, 0.9) - ts_median((rank(pct_change(close, 5)) * rank((ts_mean(volume, 5) / ts_mean(volume, 60)))), 120))   Rank IC [-0.0241, -0.018, -0.014]
  RET_TO_NEXTVOL_CORR40 = ts_corr(delay(demean(returns), 1), (volume / ts_mean(volume, 20)), 40)   Rank IC [-0.0191, -0.0161, -0.0115]
  RANKQ80_10_ACTIVE10D_MINUS_MED18 = (ts_quantile(rank(where((ts_mean(volume, 10) > ts_mean(volume, 60)), pct_change(close, 10), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 10)), 180))   Rank IC [-0.0275, -0.0295, -0.0148]
  HEAVY_XSGAIN3_RANKMAX20_MINUS_ME = (ts_max(rank(where((volume > ts_quantile(volume, 60, 0.8)), demean(pct_change(close, 3)), 0)), 20) - ts_median(rank(pct_change(close, 3)), 120))   Rank IC [-0.0229, -0.0249, -0.0197]
  RANKQ80_10_JOINTCV_MINUS_MED180 = (ts_quantile((rank((close / vwap)) * ts_rank(volume, 60)), 10, 0.8) - ts_median((rank((close / vwap)) * ts_rank(volume, 60)), 180))   Rank IC [-0.0249, -0.0214, -0.0203]
  RANKQ90_MADEV60_MINUS_MED120 = (ts_quantile(rank((close / ts_mean(close, 60))), 20, 0.9) - ts_median(rank((close / ts_mean(close, 60))), 120))   Rank IC [-0.0166, -0.0162, -0.0212]
  TSRANK_ACTIVE10D_RANKQ90_120 = ts_rank(ts_quantile(rank(where((ts_mean(volume, 10) > ts_mean(volume, 100)), pct_change(close, 10), 0)), 10, 0.9), 120)   Rank IC [-0.0163, -0.0196, -0.0129]

== Hypothesis tree (most recent 40 nodes) ==
  N281 (explore, parent R, round 29): Investors anchor on the 52-week and quarterly highs; stocks pressed against their long-run highs attract attention buyin | tried 3, accepted 0, best |IC| 0.0118
      notes: Anchoring on long-run highs fails: 250-day near-high rank (0.0115, Y2-driven) and 60-day near-high ts_rank (0.0118, Y2 near zero) are weak; the touch-frequency version exceeded the 252-day look-back. Drop.
  N282 (explore, parent R, round 29): Instability of a stock's liquidity rank (how much its cross-sectional trading share jumps around day to day) marks episo | tried 3, accepted 0, best |IC| 0.0219
      notes: Liquidity-rank instability has signal but DVRANK_STD20 is 0.86 with DVRANK_PEAK_VS_MEAN20; mean absolute rank change is just below threshold (0.0144) and its short-long shift is weak (0.009).
  N283 (explore, parent R, round 29): Path efficiency (net move over total distance travelled) separates smooth information-driven trends from choppy noise; h | tried 3, accepted 0, best |IC| 0.0128
      notes: Path efficiency is weak: signed 20-day efficiency 0.013 (Y2 near zero), absolute efficiency 0.008, and the R-squared trend form is a structural duplicate of RSQR20. Drop.
  N284 (explore, parent R, round 29): Down-day intraday recovery (how far a stock climbs off its low on days it falls) reveals dip-buying demand; persistent d | tried 3, accepted 0, best |IC| 0.0249
      notes: Down-day recovery flips sign in raw and cross-sectional forms (Y3 negative, Y1/Y2 mixed); the up-minus-down low-recovery difference is strong (-0.031/-0.016/-0.028) but 0.71 with UPDOWN_VOL_SHARE20, so normalisation or conditioning must change.
  N285 (mutate, parent N278, round 29): Short q80 against a long median works on heavy-day returns, but heavy-gated return fields are saturated; the weakest ste | tried 3, accepted 1, best |IC| 0.0274
      notes: Heavy-day close/vwap q80 vs 180-day median accepted (weak Y3); heavy-day body is 0.94 with the heavy-return q80 factor and the liquidity-jump gate is 0.74 with RANKQ90_HEAVY_MINUS_MED120.
  N286 (mutate, parent N275, round 29): Rank-space q90-minus-median works on stretch fields, but smoothed 5-day fields collapse onto the 5-day factor; the weake | tried 3, accepted 0, best |IC| 0.0185
      notes: Off-low stretch is 0.72 with the 5-day peak factor, and 60-day z-score and 60-day return fields broke the 252-day look-back; long-horizon fields need shorter baselines.
  N287 (mutate, parent N260, round 29): Rank-space q90-minus-median transfers to stretch fields; the weakest step was repeats and size, so use compact new field | tried 3, accepted 0, best |IC| 0.0171
      notes: Compact multi-day intraday-upside and high-excursion fields are 0.71-0.72 with RANKQ90_PEAK5_MINUS_MED120; 10-day swing is stable but weak (0.012).
  N288 (crossover, parent N206, round 29): Own-history rank-space normalisation combined with heavy-volume weekly-to-monthly gain reversal: rank gains earned durin | tried 3, accepted 0, best |IC| 0.0108
      notes: Two of three exceeded the look-back limit (260 days); the heavy-day rank-excess decay is stable but weak (0.011, positive). Keep total windows below 252.
  N289 (crossover, parent N206, round 29): Rank-space upper tails revert, and heavy volume and gains revert; a joint rank field (gain rank times abnormal-volume ra | tried 3, accepted 1, best |IC| 0.0234
      notes: Joint rank field (return rank times abnormal-volume rank) q90 accepted (-0.030/-0.016/-0.024); the min-form is 0.73 with the DV-high return factor and the 5-day joint ts_rank is weak (0.012).
  N290 (crossover, parent N206, round 29): The ts_rank own-history normaliser works on single-day fields; apply it to multi-day stretch fields (cumulative upside p | tried 3, accepted 0, best |IC| 0.0185
      notes: ts_rank normaliser on multi-day stretch fields collapses onto existing factors (0.71-0.86 with upside-path q80, 10-day ts_rank and peak ts_rank); the normaliser is saturated for stretch fields.
  N291 (explore, parent R, round 30): How opening gaps are resolved during the session reveals who drives prices: stocks whose gaps up are extended intraday a | tried 3, accepted 0, best |IC| 0.0060
      notes: Gap resolution carries no stable signal: gap-intraday correlation and gap-up intraday sums (raw and cross-sectional) all flip sign across years (best 0.006). Drop.
  N292 (explore, parent R, round 30): The split of a stock's volatility between overnight and intraday periods, and between close-to-close and range volatilit | tried 3, accepted 0, best |IC| 0.0061
      notes: Overnight/intraday volatility split is empty or flips (0.006); close-to-close vs range volatility is a structural duplicate of KLEN. Drop.
  N293 (explore, parent R, round 30): Days of near-limit moves (large up or down closes, and strong days that close at the high) are attention events in China | tried 3, accepted 0, best |IC| 0.0122
      notes: Near-limit event counts are weak (big-up count 0.012, strong close at high 0.009) and the down-minus-up count flips; signal only appears in Y3.
  N294 (explore, parent R, round 30): A steady build-up of trading activity (rising volume trend) signals growing attention before it peaks; the slope of acti | tried 3, accepted 0, best |IC| 0.0149
      notes: Activity build-up is consistently negative but weak: liquidity-rank slope 0.0149 just misses; raw volume slope and its interaction with gains fade or flip in Y3.
  N295 (mutate, parent N278, round 30): Short rank-space q80 against a long median works on heavy-day fields, but heavy-gated return-like fields are saturated;  | tried 3, accepted 0, best |IC| 0.0172
      notes: Changing the heavy-gated field to CLV, low-hold or upper shadow fails: CLV is 0.82 with the heavy close/vwap factor, the other two flip; the heavy gate with 60-day quantile is saturated.
  N296 (mutate, parent N275, round 30): Rank-space q90-minus-median works on stretch fields, but smoothed 5-day fields collapse onto the 5-day factor; change th | tried 3, accepted 0, best |IC| 0.0203
      notes: Volatility-scaling or EMA-smoothing stretch fields only reproduce existing 5-day and 20-day q90 factors (0.82-0.89); scaling is not a new structure.
  N297 (mutate, parent N284, round 30): Down-day recovery carries signal only relative to up-day behaviour and was unstable in raw form; the weakest step is nor | tried 3, accepted 0, best |IC| 0.0143
      notes: Down-day recovery remains weak or unstable after rank normalisation (cross-sectional rank 0.014 with Y2 near zero, short-long shift and up-down difference near zero).
  N298 (crossover, parent N206, round 30): Normalise heavy-volume weekly excess gains against the stock's own history: when the gains accumulated on heavy days are | tried 3, accepted 1, best |IC| 0.0198
      notes: Own-history normalisation of heavy-day multi-day sums is weak (0.012-0.013); only the liquidity-rank-up day return ts_rank q90 was accepted.
  N299 (crossover, parent N206, round 30): The joint rank field (gain rank times activity rank) works with rank-space upper-tail normalisation; transfer it to othe | tried 3, accepted 1, best |IC| 0.0253
      notes: Joint rank field transfers to the short q80 vs 180-day median (accepted); intraday joint field is 0.89 with the return joint field and the range joint field duplicates KLEN.
  N300 (crossover, parent N206, round 30): Rank-space q90-minus-median transfers to multi-day stretch fields; apply it to stretch fields built from components not  | tried 3, accepted 2, best |IC| 0.0196
      notes: Overnight 5-day sum and 5-day mean close/vwap fields accepted (weak Y2 for overnight); volume-weighted 5-day return is 0.88 with the 5-day return factor.
  N301 (explore, parent R, round 31): How concentrated a stock's recent trading is in a few days (volume spikiness) marks episodic attention bursts that are f | tried 3, accepted 0, best |IC| 0.0208
      notes: Volume spikiness has some signal but no new factor: max/sum concentration was a repeat (and fades in Y3), volume skew flips, and the dollar-volume rank q90-q10 spread is 0.85 with DV_RANK_STD60.
  N302 (explore, parent R, round 31): Stocks that frequently land in the extreme tails of the daily cross-section (lottery-like attention) and whose moves are | tried 3, accepted 0, best |IC| 0.0115
      notes: Lottery-style tail frequency is weak or unstable: mean extreme-rank distance is 0.010, the top-minus-bottom decile count flips, and idiosyncratic correlation is 0.012 and driven by Y3. Drop.
  N303 (explore, parent R, round 31): The lead-lag between abnormal volume and excess returns reveals feedback trading: stocks whose gains pull in next-day vo | tried 3, accepted 1, best |IC| 0.0156
      notes: Feedback from return to next-day volume works (accepted, -0.019/-0.016/-0.012). The reverse direction (volume to next return) flips, and the absolute-return version just misses at 0.0135.
  N304 (explore, parent R, round 31): Shifts in price impact (Amihud illiquidity) relative to the stock's own history signal liquidity stress or liquidity inf | tried 3, accepted 0, best |IC| 0.0140
      notes: Amihud illiquidity shifts are weak: the 5/60 shift is 0.014 and fades in Y3, the illiquidity rank is 0.010, and the impact rank-gap is near zero. Drop.
  N305 (mutate, parent N278, round 31): Short rank-space q80 against a long median works on heavy-day fields, but the 60-day heavy gate on return-like fields is | tried 3, accepted 2, best |IC| 0.0241
      notes: Using a 120-day heavy gate on the gap, and a wide-range gate on intraday returns, gave two accepted q80 factors; the heavy-day peak version flips in Y3. Changing the gate works better than changing the field.
  N306 (mutate, parent N275, round 31): Rank-space q90-minus-median works on stretch fields, but smoothed 5-day fields collapse onto the 5-day factor; change th | tried 3, accepted 1, best |IC| 0.0277
      notes: Near-peak close/10-day-max q90 accepted (stable, -0.016/-0.019/-0.023); the trend residual is a structural duplicate of RESI10, and 3-day returns are 0.72 with the 10-day q90 factor.
  N307 (mutate, parent N284, round 31): Down-day recovery is unstable in raw form; the weakest step is the normalisation, so use a simple off-low rank field on  | tried 3, accepted 0, best |IC| 0.0127
      notes: Off-low rank fields on down days are still weak or unstable (0.013 for the shift, sign flips for the heavy-down and q90 forms). Conditioning on the sign of the own return does not rescue down-day recovery.
  N308 (crossover, parent N206, round 31): Rank-space own-history normalisation combined with heavy-volume gain reversal: compare the stock's return ranks on heavy | tried 3, accepted 0, best |IC| 0.0166
      notes: Comparing heavy-day and light-day return ranks fails: mean and q90 differences are unstable or near zero, and the dollar-volume-top max is 0.94 with RANKQ90_HEAVY_MINUS_MED120.
  N309 (crossover, parent N206, round 31): Joint rank fields work with rank-space upper-tail normalisation; build joint fields from weekly gains times weekly abnor | tried 3, accepted 1, best |IC| 0.0228
      notes: The weekly joint field (5-day gain rank times 5/60 volume rank) was accepted; the upside-excursion joint is right at 0.70 with the return joint, and the return-times-volatility joint flips.
  N310 (crossover, parent N206, round 31): Rank-space q90-minus-median on multi-day stretch fields built from components not yet covered: the multi-day high-low ra | tried 3, accepted 0, best |IC| 0.0104
      notes: New multi-day stretch fields in q90-minus-median form are weak: 10-day range 0.010, downside path 0.005, and volatility ratio 0.008. Range and downside fields have no upper-tail reversal.
  N311 (explore, parent R, round 32): Returns earned on unusually quiet (low-volume) days carry little news and come from slow, uninformed drift; they behave  | tried 3, accepted 0, best |IC| 0.0128
  N312 (explore, parent R, round 32): Serial dependence of a stock's relative performance (rank-space autocorrelation, and whether intraday moves carry into t | tried 3, accepted 0, best |IC| 0.0028
  N313 (explore, parent R, round 32): Long lower shadows (buyers stepping in at intraday lows) mark support demand. Their recent upper tail against the stock' | tried 3, accepted 0, best |IC| 0.0000
  N314 (explore, parent R, round 32): The lower tail of a stock's recent daily rank distribution (its worst relative days) against its own long-run median cap | tried 3, accepted 0, best |IC| 0.0084
  N315 (mutate, parent N278, round 32): The short q80 against a long median works on heavy-day fields, but heavy-gated return fields are saturated. The weakest  | tried 3, accepted 0, best |IC| 0.0279
  N316 (mutate, parent N275, round 32): Rank-space q90-minus-median works on stretch fields, but 5-day-like fields collapse onto the 5-day factor. The weakest s | tried 3, accepted 1, best |IC| 0.0250
  N317 (mutate, parent N284, round 32): Down-day recovery carries signal only relative to up-day behaviour, and the own-sign condition is unstable. The weakest  | tried 3, accepted 0, best |IC| 0.0159
  N318 (crossover, parent N206, round 32): Rank-space own-history normalisation of heavy-activity gains works at the weekly horizon. Extend it to 10-day gains unde | tried 3, accepted 3, best |IC| 0.0239
  N319 (crossover, parent N206, round 32): Joint rank fields (move rank times abnormal-activity rank) work with rank-space upper-tail normalisation. Build them fro | tried 3, accepted 1, best |IC| 0.0222
  N320 (crossover, parent N206, round 32): The ts_rank own-history normaliser and the short q80 form work on single-day fields. Apply them to the accepted multi-da | tried 3, accepted 0, best |IC| 0.0173

UCB suggestions (node, score): N206 0.0934, N318 0.0892, N168 0.0870, N218 0.0747, N229 0.0735, N279 0.0706, N138 0.0700, N248 0.0699

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  (1.5 * ts_median(volume, 60))
  (2 * ts_mean(volume, 20))
  (demean(returns) > 0)
  (high - max(open, close))
  (open / delay(close, 1))
  (returns - demean(returns))
  (volume > (2 * ts_mean(volume, 20)))
  (volume > ts_median(volume, 60))
  (volume > ts_quantile(volume, 120, 0.8))
  (volume > ts_quantile(volume, 60, 0.8))
  clip(demean(returns), 0, 1)
  log((high / low))
  ts_quantile(volume, 120, 0.8)
  ts_quantile(volume, 60, 0.8)

== Ledger: 960 candidates: weak 321, unstable 217, correlated 187, accepted 134, unoriginal 50, empty 19, invalid 14, too_complex 10, repeat 8 ==

== Previous round (32) ==
  [N311] QUIET_XSRET_SUM40 = ts_sum(where((volume < ts_quantile(volume, 60, 0.2)), demean(returns), 0), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0054, 0.0015, -0.0066]
  [N311] QUIET_RANKMEAN20 = ts_mean(where((volume < ts_median(volume, 120)), rank(returns), 0.5), 20)  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC Y1-Y3 [-0.0123, -0.0105, -0.0156]
  [N311] QUIET_MINUS_ALL_RANKMEAN40 = (ts_mean(where((volume < ts_quantile(volume, 60, 0.3)), rank(returns), 0.5), 40) - ts_mean(rank(returns), 40))  -> weak (mean |Rank IC| 0.0063 < 0.015); Rank IC Y1-Y3 [-0.0009, -0.0003, -0.0177]
  [N312] RANK_AUTOCORR40 = ts_corr(rank(returns), delay(rank(returns), 1), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0026, -0.0002, 0.0003]
  [N312] INTRA_TO_NEXTGAP_CORR40 = ts_corr(delay(rank((close / open)), 1), rank((log(open) - log(delay(close, 1)))), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0047, 0.0065, -0.0101]
  [N312] RANK5D_AUTOCORR60 = ts_corr(rank(pct_change(close, 5)), delay(rank(pct_change(close, 5)), 5), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0036, 0.0015, 0.0031]
  [N313] RANKQ90_LOWSHADOW_MINUS_MED120 = (ts_quantile(rank(((min(open, close) - low) / open)), 20, 0.9) - ts_median(rank(((min(open, close) - low) / open)), 120))  -> unoriginal (structural similarity 1.00 with KLOW)
  [N313] LOWSHADOW_RANK_SHIFT5_60 = (ts_mean(rank(((min(open, close) - low) / open)), 5) - ts_mean(rank(((min(open, close) - low) / open)), 60))  -> unoriginal (structural similarity 1.00 with KLOW)
  [N313] SHADOW_BALANCE_RANK20 = ts_mean((rank(((high - max(open, close)) / open)) - rank(((min(open, close) - low) / open))), 20)  -> unoriginal (structural similarity 1.00 with KLOW)
  [N314] RANKQ10_20_MINUS_MED120 = (ts_quantile(rank(returns), 20, 0.1) - ts_median(rank(returns), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0016, -0.013, 0.0148]
  [N314] RANKQ10_LOWDIP_MINUS_MED120 = (ts_quantile(rank((low / delay(close, 1))), 20, 0.1) - ts_median(rank((low / delay(close, 1))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0004, 0.0042, 0.0076]
  [N314] RANKQ10_5D40_MINUS_MED200 = (ts_quantile(rank(pct_change(close, 5)), 40, 0.1) - ts_median(rank(pct_change(close, 5)), 200))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0136, -0.0155, 0.0038]
  [N315] RANKQ80_10_HEAVYVWAPCHG_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 60, 0.8)), (vwap / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((vwap / delay(vwap, 1))), 180))  -> correlated (rank correlation 0.83 with RANKQ80_10_HEAVY_MINUS_MED180); Rank IC Y1-Y3 [-0.0403, -0.031, -0.0123]
  [N315] RANKQ80_10_HEAVYLOWDIP_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 60, 0.8)), (low / delay(close, 1)), 1)), 10, 0.8) - ts_median(rank((low / delay(close, 1))), 180))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0121, 0.0078, -0.0211]
  [N315] RANKQ80_10_LIGHT_MINUS_MED180 = (ts_quantile(rank(where((volume < ts_quantile(volume, 60, 0.3)), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC Y1-Y3 [-0.0051, -0.0203, -0.0047]
  [N316] RANKQ90_MADEV60_MINUS_MED120 = (ts_quantile(rank((close / ts_mean(close, 60))), 20, 0.9) - ts_median(rank((close / ts_mean(close, 60))), 120))  -> accepted; Rank IC Y1-Y3 [-0.0166, -0.0162, -0.0212]
  [N316] RANKQ90_VWAP3_MINUS_MED120 = (ts_quantile(rank((vwap / delay(vwap, 3))), 20, 0.9) - ts_median(rank((vwap / delay(vwap, 3))), 120))  -> correlated (rank correlation 0.86 with RANKQ90_5D_MINUS_MED120); Rank IC Y1-Y3 [-0.0255, -0.0264, -0.0231]
  [N316] RANKQ80_10_ZSCORE20_MINUS_MED180 = (ts_quantile(rank(ts_zscore(close, 20)), 10, 0.8) - ts_median(rank(ts_zscore(close, 20)), 180))  -> correlated (rank correlation 0.71 with TSRANK_RET5_RANKQ90_120); Rank IC Y1-Y3 [-0.0248, -0.0153, -0.0106]
  [N317] UPDOWN_LOWREC_RANKDIFF40 = (ts_mean(where((returns > 0), rank((close / low)), 0.5), 40) - ts_mean(where((returns < 0), rank((close / low)), 0.5), 40))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0017, -0.0016, 0.0003]
  [N317] LAGDAY_RECOVERY_RANK20 = ts_mean(where((rank(returns) < 0.2), rank((close / low)), 0.5), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0196, 0.0026, -0.0306]
  [N317] DOWNREC_TSRANK120 = ts_rank(ts_mean(where((returns < 0), rank((close / low)), 0.5), 10), 120)  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC Y1-Y3 [-0.0128, -0.0188, -0.0087]
  [N318] TSRANK_ACTIVE10D_RANKQ90_120 = ts_rank(ts_quantile(rank(where((ts_mean(volume, 10) > ts_mean(volume, 100)), pct_change(close, 10), 0)), 10, 0.9), 120)  -> accepted; Rank IC Y1-Y3 [-0.0163, -0.0196, -0.0129]
  [N318] RANKQ80_10_ACTIVE10D_MINUS_MED180 = (ts_quantile(rank(where((ts_mean(volume, 10) > ts_mean(volume, 60)), pct_change(close, 10), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 10)), 180))  -> accepted; Rank IC Y1-Y3 [-0.0275, -0.0295, -0.0148]
  [N318] HEAVY_XSGAIN3_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((volume > ts_quantile(volume, 60, 0.8)), demean(pct_change(close, 3)), 0)), 20) - ts_median(rank(pct_change(close, 3)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0229, -0.0249, -0.0197]
  [N319] RANKQ80_10_JOINTGAPV_MINUS_MED180 = (ts_quantile((rank((log(open) - log(delay(close, 1)))) * ts_rank(volume, 60)), 10, 0.8) - ts_median((rank((log(open) - log(delay(close, 1)))) * ts_rank(volume, 60)), 180))  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC Y1-Y3 [-0.022, -0.0111, -0.0083]
  [N319] RANKQ80_10_JOINTCV_MINUS_MED180 = (ts_quantile((rank((close / vwap)) * ts_rank(volume, 60)), 10, 0.8) - ts_median((rank((close / vwap)) * ts_rank(volume, 60)), 180))  -> accepted; Rank IC Y1-Y3 [-0.0249, -0.0214, -0.0203]
  [N319] RANKQ90_JOINT10DDV_MINUS_MED120 = (ts_quantile((rank(pct_change(close, 10)) * rank((ts_mean(dollar_volume, 10) / ts_mean(dollar_volume, 120)))), 40, 0.9) - ts_median((rank(pct_change(close, 10)) * rank((ts_mean(dollar_volume, 10) / ts_mean(dollar_volume, 120)))), 120))  -> weak (mean |Rank IC| 0.0106 < 0.015); Rank IC Y1-Y3 [-0.0131, -0.0076, -0.0112]
  [N320] TSRANK_OVN5_RANKQ90_120 = ts_rank(ts_quantile(rank(ts_sum(((open - delay(close, 1)) / delay(close, 1)), 5)), 10, 0.9), 120)  -> weak (mean |Rank IC| 0.0105 < 0.015); Rank IC Y1-Y3 [-0.0189, -0.01, -0.0025]
  [N320] TSRANK_CV5MEAN_RANKQ90_120 = ts_rank(ts_quantile(rank(ts_mean((close / vwap), 5)), 10, 0.9), 120)  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC Y1-Y3 [-0.0151, -0.0136, -0.0141]
  [N320] RANKQ80_10_INTRA5_MINUS_MED180 = (ts_quantile(rank(ts_mean((close / open), 5)), 10, 0.8) - ts_median(rank(ts_mean((close / open), 5)), 180))  -> correlated (rank correlation 0.75 with TSRANK_RET5_RANKQ90_120); Rank IC Y1-Y3 [-0.0193, -0.0162, -0.0164]

== Your task (round 33) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N278: Short rank-space q80 against a long median works best on heavy-day returns; transfer it to heavy-gated weekly returns an (tried 3, accepted 0, rejections [('correlated', 2), ('too_complex', 1)])
   - 1 x mutate N275: Rank-space q90-minus-median transfers to multi-day stretch fields; the weakest step was formula size and repeats, so use (tried 3, accepted 0, rejections [('correlated', 2), ('repeat', 1)])
   - 1 x mutate N315: The short q80 against a long median works on heavy-day fields, but heavy-gated return fields are saturated. The weakest  (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('weak', 1)])
   - 1 x crossover N206 x N318: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Rank-space own-history normalisation of heavy-activity gains works at the weekly horizon. ]
   - 1 x crossover N206 x N168: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Heavy-volume gains revert, and excess-return reversal works at weekly-to-monthly horizons;]
   - 1 x crossover N206 x N218: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Rank-space upper-tail normalisation works, and heavy-volume moves and weekly-to-monthly ga]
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
