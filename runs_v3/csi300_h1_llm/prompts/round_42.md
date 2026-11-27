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

== Library: 207 factors (20 seed + 187 mined); most recent 60 shown ==
  RANKQ90_JOINT5DV_MINUS_MED120 = (ts_quantile((rank(pct_change(close, 5)) * rank((ts_mean(volume, 5) / ts_mean(volume, 60)))), 20, 0.9) - ts_median((rank(pct_change(close, 5)) * rank((ts_mean(volume, 5) / ts_mean(volume, 60)))), 120))   Rank IC [-0.0241, -0.018, -0.014]
  RET_TO_NEXTVOL_CORR40 = ts_corr(delay(demean(returns), 1), (volume / ts_mean(volume, 20)), 40)   Rank IC [-0.0191, -0.0161, -0.0115]
  RANKQ80_10_ACTIVE10D_MINUS_MED18 = (ts_quantile(rank(where((ts_mean(volume, 10) > ts_mean(volume, 60)), pct_change(close, 10), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 10)), 180))   Rank IC [-0.0275, -0.0295, -0.0148]
  HEAVY_XSGAIN3_RANKMAX20_MINUS_ME = (ts_max(rank(where((volume > ts_quantile(volume, 60, 0.8)), demean(pct_change(close, 3)), 0)), 20) - ts_median(rank(pct_change(close, 3)), 120))   Rank IC [-0.0229, -0.0249, -0.0197]
  RANKQ80_10_JOINTCV_MINUS_MED180 = (ts_quantile((rank((close / vwap)) * ts_rank(volume, 60)), 10, 0.8) - ts_median((rank((close / vwap)) * ts_rank(volume, 60)), 180))   Rank IC [-0.0249, -0.0214, -0.0203]
  RANKQ90_MADEV60_MINUS_MED120 = (ts_quantile(rank((close / ts_mean(close, 60))), 20, 0.9) - ts_median(rank((close / ts_mean(close, 60))), 120))   Rank IC [-0.0166, -0.0162, -0.0212]
  TSRANK_ACTIVE10D_RANKQ90_120 = ts_rank(ts_quantile(rank(where((ts_mean(volume, 10) > ts_mean(volume, 100)), pct_change(close, 10), 0)), 10, 0.9), 120)   Rank IC [-0.0163, -0.0196, -0.0129]
  Q90V40_XSGAIN5_RANKQ90_MINUS_MED = (ts_quantile(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean(pct_change(close, 5)), 0)), 20, 0.9) - ts_median(rank(pct_change(close, 5)), 120))   Rank IC [-0.0247, -0.0397, -0.0094]
  RELVOL_XSGAIN10_RANKQ80_MINUS_ME = (ts_quantile(rank(where(((volume / ts_mean(volume, 60)) > 1.8), demean(pct_change(close, 10)), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 10)), 200))   Rank IC [-0.0241, -0.0348, -0.0095]
  RANKQ90_CLOSEPRIORHIGH_MINUS_MED = (ts_quantile(rank((close / delay(high, 1))), 20, 0.9) - ts_median(rank((close / delay(high, 1))), 120))   Rank IC [-0.0226, -0.0115, -0.0308]
  RANKQ90_JOINT3DV_MINUS_MED120 = (ts_quantile((rank(pct_change(close, 3)) * rank((volume / ts_mean(volume, 20)))), 20, 0.9) - ts_median((rank(pct_change(close, 3)) * rank((volume / ts_mean(volume, 20)))), 120))   Rank IC [-0.0281, -0.0112, -0.0225]
  RANKQ80_10_ACTIVE20D_MINUS_MED18 = (ts_quantile(rank(where((ts_mean(dollar_volume, 20) > ts_mean(dollar_volume, 120)), pct_change(close, 20), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 20)), 180))   Rank IC [-0.019, -0.0258, -0.0146]
  COSTBASIS_DEV60_TSRANK120 = ts_rank(((close * ts_sum(volume, 60)) / ts_sum(dollar_volume, 60)), 120)   Rank IC [-0.0239, -0.0157, -0.019]
  RANKQ80_10_VOLJUMP2D_MINUS_MED18 = (ts_quantile(rank(where((volume > (2 * delay(volume, 1))), pct_change(close, 2), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 2)), 180))   Rank IC [-0.0174, -0.0309, -0.0063]
  ACTIVE10D_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((ts_mean(volume, 10) > ts_mean(volume, 60)), pct_change(close, 10), 0)), 20) - ts_median(rank(pct_change(close, 10)), 120))   Rank IC [-0.0196, -0.0298, -0.0231]
  DVRISE_XSGAIN10_RANKMAX20_MINUS_ = (ts_max(rank(where((rank(dollar_volume) > delay(rank(dollar_volume), 5)), demean(pct_change(close, 10)), 0)), 20) - ts_median(rank(pct_change(close, 10)), 120))   Rank IC [-0.0214, -0.0324, -0.0184]
  SPIKE_XSGAIN5_RANKMAX10_MINUS_ME = (ts_max(rank(where((volume > (2 * ts_median(volume, 20))), demean(pct_change(close, 5)), 0)), 10) - ts_median(rank(pct_change(close, 5)), 180))   Rank IC [-0.0281, -0.0337, -0.0046]
  RANKQ80_10_GAPABOVEHIGH_MINUS_ME = (ts_quantile(rank(where((open > delay(high, 1)), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))   Rank IC [-0.0194, -0.0311, -0.0111]
  JOINT5DV_RANKMAX10_MINUS_MED180 = (ts_max((rank(pct_change(close, 5)) * rank((volume / ts_mean(volume, 60)))), 10) - ts_median((rank(pct_change(close, 5)) * rank((volume / ts_mean(volume, 60)))), 180))   Rank IC [-0.0235, -0.0162, -0.0171]
  RANKQ80_10_VOLDROP_MINUS_MED180 = (ts_quantile(rank(where((volume < (0.7 * delay(volume, 1))), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))   Rank IC [-0.0163, -0.0281, -0.0086]
  TSRANK_HEAVY_XSMAX20_120 = ts_rank(ts_max(where((volume > ts_quantile(volume, 40, 0.9)), demean(returns), 0), 20), 120)   Rank IC [-0.021, -0.0167, -0.0111]
  DVRANK_AUTOCORR40 = ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 1), 40)   Rank IC [-0.0192, -0.0211, -0.0079]
  TSRANK_DVACTIVE_INTRA_RANKQ90_12 = ts_rank(ts_quantile(rank(where((ts_mean(dollar_volume, 5) > ts_mean(dollar_volume, 60)), (close / open), 1)), 10, 0.9), 120)   Rank IC [-0.0211, -0.0153, -0.011]
  RANKMAX10_MINUS_Q90_120 = (ts_max(rank(returns), 10) - ts_quantile(rank(returns), 120, 0.9))   Rank IC [-0.0143, -0.0181, -0.0141]
  Q90V40_XSGAIN20_RANKMAX20_MINUS_ = (ts_max(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean(pct_change(close, 20)), 0)), 20) - ts_median(rank(pct_change(close, 20)), 120))   Rank IC [-0.0272, -0.0319, -0.0167]
  RANKQ80_10_BIGUP_CV_MINUS_MED180 = (ts_quantile(rank(where((returns > 0.03), (close / vwap), 1)), 10, 0.8) - ts_median(rank((close / vwap)), 180))   Rank IC [-0.0136, -0.0193, -0.0162]
  RANKQ80_10_NEWHIGH20_INTRA_MINUS = (ts_quantile(rank(where((close >= ts_max(close, 20)), (close / open), 1)), 10, 0.8) - ts_median(rank((close / open)), 180))   Rank IC [-0.0197, -0.0139, -0.0128]
  MEDHEAVY_XSGAIN10_RANKMAX20_MINU = (ts_max(rank(where((volume > (2 * ts_median(volume, 40))), demean(pct_change(close, 10)), 0)), 20) - ts_median(rank(pct_change(close, 10)), 200))   Rank IC [-0.0323, -0.0331, -0.0157]
  RANKQ80_10_BREAKOUT60_RET_MINUS_ = (ts_quantile(rank(where((high > delay(ts_max(high, 60), 1)), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))   Rank IC [-0.031, -0.0268, -0.0125]
  HEAVY_XSCV_RANKMAX10_MINUS_MED12 = (ts_max(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean((close / vwap)), 0)), 10) - ts_median(rank((close / vwap)), 120))   Rank IC [-0.0202, -0.024, -0.0078]
  RANKQ90_BREAKOUT20_MINUS_MED120 = (ts_quantile(rank((high / delay(ts_max(high, 20), 1))), 20, 0.9) - ts_median(rank((high / delay(ts_max(high, 20), 1))), 120))   Rank IC [-0.0184, -0.0148, -0.0169]
  TSRANK_ACTIVE10D_OFFLOW_RANKQ90_ = ts_rank(ts_quantile(rank(where((ts_mean(volume, 10) > ts_mean(volume, 60)), (close / ts_min(low, 10)), 1)), 10, 0.9), 120)   Rank IC [-0.0222, -0.0163, -0.0067]
  BIGUP_XSGAIN10_RANKMAX20_MINUS_M = (ts_max(rank(where((returns > 0.03), demean(pct_change(close, 10)), 0)), 20) - ts_median(rank(pct_change(close, 10)), 200))   Rank IC [-0.0248, -0.0239, -0.025]
  RECORDVOL_XSGAIN5_RANKMAX20_MINU = (ts_max(rank(where((volume > ts_max(delay(volume, 1), 20)), demean(pct_change(close, 5)), 0)), 20) - ts_median(rank(pct_change(close, 5)), 150))   Rank IC [-0.0296, -0.0278, -0.0122]
  NEWHIGH20_XSGAIN5_RANKMAX20_MINU = (ts_max(rank(where((close >= ts_max(close, 20)), demean(pct_change(close, 5)), 0)), 20) - ts_median(rank(pct_change(close, 5)), 120))   Rank IC [-0.0237, -0.0192, -0.0129]
  HEAVY_XSINTRA5_RANKMAX20_MINUS_M = (ts_max(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean(ts_mean((close / open), 5)), 0)), 20) - ts_median(rank(ts_mean((close / open), 5)), 120))   Rank IC [-0.0155, -0.0259, -0.0132]
  QUIETVOL_SHARE20 = (ts_sum(where((abs(returns) < 0.01), volume, 0), 20) / (ts_sum(volume, 20) + 1))   Rank IC [0.0163, 0.0097, 0.0238]
  GAPABOVE_XSGAIN5_RANKMAX10_MINUS = (ts_max(rank(where((open > delay(high, 1)), demean(pct_change(close, 5)), 0)), 10) - ts_median(rank(pct_change(close, 5)), 180))   Rank IC [-0.0204, -0.0234, -0.0059]
  BREAKOUT60_XSGAIN10_RANKMAX20_MI = (ts_max(rank(where((high > delay(ts_max(high, 60), 1)), demean(pct_change(close, 10)), 0)), 20) - ts_median(rank(pct_change(close, 10)), 200))   Rank IC [-0.0253, -0.0157, -0.0203]
  SIGMA2_XSGAIN5_RANKMAX20_MINUS_M = (ts_max(rank(where((returns > (2 * ts_std(returns, 60))), demean(pct_change(close, 5)), 0)), 20) - ts_median(rank(ts_mean(returns, 5)), 150))   Rank IC [-0.0186, -0.0224, -0.0167]
  TSRANK_RECORDVOL_XSGAIN5_RANKMAX = ts_rank(ts_max(rank(where((volume > ts_max(delay(volume, 1), 20)), demean(pct_change(close, 5)), 0)), 20), 120)   Rank IC [-0.0287, -0.0169, -0.0103]
  HEAVY_XSOFFLOW10_RANKMAX20_MINUS = (ts_max(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean((close / ts_min(low, 10))), 0)), 20) - ts_median(rank((close / ts_min(low, 10))), 120))   Rank IC [-0.018, -0.0297, -0.0037]
  DVCONC_TOPDECILE_SHARE60 = (ts_sum(where((dollar_volume > ts_quantile(dollar_volume, 60, 0.9)), dollar_volume, 0), 60) / (ts_sum(dollar_volume, 60) + 1))   Rank IC [-0.0168, -0.0231, -0.01]
  RANKQ80_10_NEWHIGH20_CLOSEPRIORH = (ts_quantile(rank(where((close >= ts_max(close, 20)), (close / delay(high, 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(high, 1))), 180))   Rank IC [-0.0189, -0.0077, -0.0216]
  TSRANK_BIGUP_XSGAIN10_RANKQ90_12 = ts_rank(ts_quantile(rank(where((returns > 0.03), demean(pct_change(close, 10)), 0)), 10, 0.9), 120)   Rank IC [-0.0249, -0.0193, -0.0038]
  UPSTREAK3_XSGAIN3_RANKMAX20_MINU = (ts_max(rank(where((ts_min(returns, 3) > 0), demean(pct_change(close, 3)), 0)), 20) - ts_median(rank(pct_change(close, 3)), 120))   Rank IC [-0.0132, -0.0218, -0.0118]
  UPSTREAK2_XSGAIN5_RANKMAX10_MINU = (ts_max(rank(where((ts_min(returns, 2) > 0), demean(pct_change(close, 5)), 0)), 10) - ts_median(rank(ts_mean(returns, 5)), 150))   Rank IC [-0.0279, -0.0244, -0.0183]
  TSRANK_MEDHEAVY_XSGAIN10_RANKMAX = ts_rank(ts_max(rank(where((volume > (2 * ts_median(volume, 40))), demean(pct_change(close, 10)), 0)), 20), 150)   Rank IC [-0.0309, -0.0155, -0.0102]
  GAPABOVE_XSGAIN10_RANKMAX20_MINU = (ts_max(rank(where((open > delay(high, 1)), demean(pct_change(close, 10)), 0)), 20) - ts_median(rank(ts_mean(returns, 10)), 200))   Rank IC [-0.0216, -0.0188, -0.0133]
  BIGUP_XSCV_RANKMAX10_MINUS_MED12 = (ts_max(rank(where((returns > 0.03), demean((close / vwap)), 0)), 10) - ts_median(rank((close / vwap)), 120))   Rank IC [-0.0159, -0.0136, -0.0202]
  DVRANK_RSQ_SLOPE40 = (ts_rsquare(rank(dollar_volume), 40) * sign(ts_slope(rank(dollar_volume), 40)))   Rank IC [-0.0187, -0.0161, -0.0137]
  RANKQ90_DVSHIFT5_MINUS_MED120 = (ts_quantile(rank((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))), 20, 0.9) - ts_median(rank((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))), 120))   Rank IC [-0.0183, -0.0149, -0.0132]
  RECORDVOL_XSGAIN3_RANKMAX10_MINU = (ts_max(rank(where((volume > ts_max(delay(volume, 1), 20)), demean(pct_change(close, 3)), 0)), 10) - ts_median(rank(pct_change(close, 3)), 120))   Rank IC [-0.0196, -0.0339, -0.0057]
  HEAVY120_XSSIGNSUM10_RANKMAX20_M = (ts_max(rank(where((volume > ts_quantile(volume, 120, 0.9)), demean(ts_sum(sign(returns), 10)), 0)), 20) - ts_median(rank(ts_sum(sign(returns), 10)), 120))   Rank IC [-0.0178, -0.0269, -0.0107]
  BREAKOUT20_XSGAIN3_RANKMAX10_MIN = (ts_max(rank(where((high > delay(ts_max(high, 20), 1)), demean(pct_change(close, 3)), 0)), 10) - ts_median(rank(pct_change(close, 3)), 150))   Rank IC [-0.0258, -0.0197, -0.0098]
  RANKQ90_LOWLIFT5_20_MINUS_MED120 = (ts_quantile(rank((ts_min(low, 5) / ts_min(low, 20))), 20, 0.9) - ts_median(rank((ts_min(low, 5) / ts_min(low, 20))), 120))   Rank IC [-0.0172, -0.0125, -0.017]
  RANKQ80_10_BIGUP_CLOSEPRIORVWAP_ = (ts_quantile(rank(where((returns > 0.03), (close / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 1))), 180))   Rank IC [-0.029, -0.0347, -0.0205]
  RELVOLW_XSGAIN3_RANKMAX10_MINUS_ = (ts_max(rank((demean(pct_change(close, 3)) * (volume / ts_mean(volume, 20)))), 10) - ts_median(rank(pct_change(close, 3)), 120))   Rank IC [-0.0267, -0.0312, -0.0203]
  JUMP7_XSGAIN5_RANKMAX20_MINUS_ME = (ts_max(rank(where((returns > 0.07), demean(ts_mean(returns, 5)), 0)), 20) - ts_median(rank(ts_mean(returns, 5)), 150))   Rank IC [-0.0196, -0.0306, -0.0148]
  HEAVY_XSPATH5_DECAY10_MINUS_MEAN = (decay_linear(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean(ts_mean(returns, 5)), 0)), 10) - ts_mean(rank(ts_mean(returns, 5)), 120))   Rank IC [-0.0217, -0.0337, -0.0068]

== Hypothesis tree (most recent 40 nodes) ==
  N371 (explore, parent R, round 38): Attention concentration: when a stock's recent volume is concentrated in one or a few days rather than spread evenly, th | tried 3, accepted 1, best |IC| 0.0166
      notes: Top-decile dollar-volume share over 60 days was accepted (-0.017/-0.023/-0.010). The max-day volume share was a repeat and fades in Y3, and its ts_rank is weak. Volume concentration works only as a share of the top tail.
  N372 (explore, parent R, round 38): The recency of price and volume extremes (how many days since the high, the low, or the volume peak) captures anchoring: | tried 3, accepted 0, best |IC| 0.0148
      notes: Recency of extremes is weak: the close argmax flips in Y2, argmin minus argmax is weak (0.008) and the volume argmax just misses (0.0148). Days-since-extreme fields are not enough on their own. Drop.
  N373 (explore, parent R, round 38): Serial correlation of daily returns: stocks whose returns keep reversing day to day (negative autocorrelation) are domin | tried 3, accepted 0, best |IC| 0.0106
      notes: Return autocorrelation flips in every form (raw, excess and absolute excess). Serial correlation carries no stable signal. Drop.
  N374 (explore, parent N363, round 38): Absorption extends beyond flat-return days: volume traded on narrow-range days, and how stocks move on their quietest-vo | tried 3, accepted 0, best |IC| 0.0143
      notes: Narrow-range volume share flips in Y2, the quiet-share ts_rank is structurally identical to the parent, and low-volume-day excess return is weak. Absorption only works in the flat-return volume-share form.
  N375 (mutate, parent N278, round 38): Short rank-space q80 against a long median works on event-gated fields, but with the returns field every gate collapses  | tried 3, accepted 0, best |IC| 0.0193
      notes: Changing the field did not help: the breakout CLV and gap-above relative-volume fields flip in Y3, and the new-high 3-day gain is 0.73 with the new-high intraday factor. Q80 fields need non-return, non-CLV stretch measures.
  N376 (mutate, parent N275, round 38): Rank-space q90-minus-median works on stretch fields, but the price-stretch fields tried were repeats, too large or colla | tried 3, accepted 0, best |IC| 0.0195
      notes: The z-close field is 0.92 with the ts_rank close factor, the volume ts_rank field flips in Y3 and the price-volume correlation is weak. Volume and correlation fields fail under q90-minus-median.
  N377 (mutate, parent N315, round 38): Volume gates are exhausted for heavy-day fields and new-high/big-up gates work; the weakest step is now the field, so ga | tried 3, accepted 1, best |IC| 0.0161
      notes: The new-high close/prior-high q80 was accepted (weak Y2). Under the new-high gate, log range flips and big-up relative volume is weak. Price-event gates work only on close-location fields.
  N378 (crossover, parent N206, round 38): The rank-space MAX of excess gains gated by non-volume price events, normalised against own history, extends to the 60-d | tried 3, accepted 3, best |IC| 0.0204
      notes: All three accepted: 60-day breakout 10-day, 3-day up-streak 3-day and 2-sigma 5-day excess-gain rank max. Price-event gates in the rank-max form are still productive.
  N379 (crossover, parent N206, round 38): The rank-space MAX of heavy-volume excess moves normalised against own history works at weekly-to-monthly horizons; repl | tried 3, accepted 1, best |IC| 0.0253
      notes: The heavy off-low rank max was accepted (weak Y3). The heavy MA20-deviation is 0.85 with the 20-day heavy factor and the heavy up-path flips in Y3. Few new fields are left under heavy gates.
  N380 (crossover, parent N206, round 38): Own-history ts_rank normalisation of the rank-space MAX or q90 of event-gated weekly gains works with heavy-activity gat | tried 3, accepted 2, best |IC| 0.0186
      notes: The record-volume 5-day rank-max ts_rank and the big-up 10-day q90 ts_rank were accepted (both weaker in Y3). The new-high ts_rank is 0.73 with its median form. The ts_rank normaliser works when the median-form twin does not already exist.
  N381 (explore, parent R, round 39): The share of recent volume traded on down days measures distribution pressure. Stocks whose volume is concentrated on do | tried 3, accepted 0, best |IC| 0.0151
      notes: Down-day volume share is weak in Y2/Y3 (0.011/0.009), the excess-return version is weak (0.0136) and the dollar-volume up/down imbalance repeats UPDOWN_VOL_SHARE20 (0.97). Distribution-volume share adds nothing new. Drop.
  N382 (explore, parent R, round 39): How a stock's daily return co-moves with its intraday range shows whether wide days are rallies (speculative, lottery-li | tried 3, accepted 0, best |IC| 0.0138
      notes: Return-range correlations are weak (0.009-0.014) and the close/vwap-range correlation flips in Y1. Co-movement of return and range carries no stable signal. Drop.
  N383 (explore, parent R, round 39): Anchoring to the 52-week high: stocks trading close to their annual high face resistance from investors who anchor on th | tried 3, accepted 0, best |IC| 0.0115
      notes: Nearness to the 52-week high is weak (0.0115, strong only in Y2) and both 250-day transforms exceed the 252-day look-back. Annual-high anchoring is weak and hard to express within limits. Drop.
  N384 (explore, parent R, round 39): The shape of the volume distribution, in particular its right skew and the trend of turnover, shows attention bursts tha | tried 3, accepted 1, best |IC| 0.0162
      notes: The signed R-squared trend of dollar-volume rank was accepted (-0.019/-0.016/-0.014); log-volume skew flips and the plain rank slope fades in Y3. Turnover-trend persistence works only when weighted by trend fit.
  N385 (mutate, parent N278, round 39): Short rank-space q80 against a long median works on event-gated fields, but return fields collapse whatever the gate. Th | tried 3, accepted 0, best |IC| 0.0204
      notes: Breakout-gated MA10 deviation is 0.73 with the breakout-return factor, sigma2 close/prior-high is 0.80 with the new-high factor and up-streak off-low flips in Y3. Changing the field under price-event gates still lands on existing factors.
  N386 (mutate, parent N275, round 39): Rank-space q90-minus-median works on compact multi-day stretch fields. The weakest step was repeats and oversized fields | tried 3, accepted 1, best |IC| 0.0203
      notes: The 5/60 dollar-volume shift q90 was accepted (-0.018/-0.015/-0.013); the Sharpe and 5-day off-low fields are 0.72-0.78 with existing stretch factors. Activity-shift fields work under q90-minus-median; price-stretch fields are saturated.
  N387 (mutate, parent N315, round 39): Quantile volume gates are exhausted for heavy-day fields. The weakest step is the gate, so replace it with record-volume | tried 3, accepted 0, best |IC| 0.0219
      notes: The record-volume return q80 is 0.75 with a heavy factor, up-streak close/vwap is weak (0.008) and new-high off-low flips in Y3. Swapping the gate on return and close-location fields does not escape saturation.
  N388 (crossover, parent N206, round 39): The rank-space MAX of excess gains gated by non-volume price events, normalised against own history, extends to gate-hor | tried 3, accepted 3, best |IC| 0.0235
      notes: All three accepted: gap-above 10-day, up-streak 5-day and big-up close/vwap excess rank max. Price-event gates in the rank-max form remain the most productive branch.
  N389 (crossover, parent N206, round 39): The rank-space MAX of heavy-activity excess gains at weekly-to-monthly horizons extends to new activity gates: record do | tried 3, accepted 0, best |IC| 0.0241
      notes: Record dollar-volume 10-day and median-heavy 3-day are 0.73-0.78 with existing heavy factors, and the cross-sectional top dollar-volume gate is weak in Y1/Y3. New volume gates collapse onto existing heavy-volume factors.
  N390 (crossover, parent N206, round 39): Own-history ts_rank normalisation of rank-space extremes of event-gated weekly gains works. Apply it to gates whose medi | tried 3, accepted 1, best |IC| 0.0189
      notes: Only the median-heavy 10-day ts_rank was accepted (weak Y3); gap-above and sigma2 ts_rank forms are weak (0.011). The ts_rank normaliser loses strength versus the median-difference form on price-event gates.
  N391 (explore, parent R, round 40): Information discreteness (frog-in-the-pan): gains built from many small consistent days are underreacted to and persist, | tried 3, accepted 0, best |IC| 0.0219
      notes: The frog-in-the-pan ID was null (0.002), the rank win-rate was empty because the rank>0.5 boolean was degenerate, and the excess win-rate ts_rank is 0.93 with WINRATE_SHIFT20_120. Information discreteness adds nothing new. Drop.
  N392 (explore, parent R, round 40): The elasticity of trading activity to absolute price moves separates stocks where moves are information-driven (volume r | tried 3, accepted 0, best |IC| 0.0131
      notes: Volume elasticity to absolute moves is weak in every form (0.004-0.013); the range/dollar-volume rank correlation fades in Y3. Volume-to-move elasticity carries no stable signal. Drop.
  N393 (explore, parent R, round 40): Asymmetry between the upper and lower tails of a stock's return distribution captures lottery preference more robustly t | tried 3, accepted 0, best |IC| 0.0098
      notes: Tail asymmetry flips (raw sum and up/down ratio), and the normalised excess version is weak (0.010). Return-tail asymmetry is not stable. Drop.
  N394 (explore, parent R, round 40): How often overnight gaps are reversed during the trading session reveals the balance between overnight (retail, news-cha | tried 3, accepted 0, best |IC| 0.0086
      notes: Gap-fade and gap-recovery frequencies and the overnight/intraday correlation flip or are weak (<0.009). Gap-reversal frequency adds nothing; only level-based overnight vs intraday sums remain untested.
  N395 (mutate, parent N278, round 40): Short rank-space q80 against a long median works on event-gated fields, but return fields collapse onto existing factors | tried 3, accepted 0, best |IC| 0.0234
      notes: Median-heavy MA5 deviation, record-volume 3-day path and heavy vwap deviation are all 0.74-0.82 with existing heavy/relvol factors. Any short-horizon price field under volume gates lands on existing factors; the field must be non-price.
  N396 (mutate, parent N275, round 40): Rank-space q90-minus-median works on compact stretch fields, and activity shifts worked last round; the weakest step is  | tried 3, accepted 1, best |IC| 0.0219
      notes: The 5/20 low-lift q90 was accepted (-0.017/-0.013/-0.017); the up-day count is weak in Y3 and the slope field was a repeat. Range-lift (min/max of extremes) fields work under q90-minus-median.
  N397 (mutate, parent N315, round 40): The short q80 against a long median works on close-location fields under price-event gates; the weakest step is the gate | tried 3, accepted 0, best |IC| 0.0101
      notes: Close/high under top-rank and up-streak gates flips in Y1/Y2 and breakout close/vwap is weak (0.010). Swapping price-event gates on close-location fields fails; gate change was not the fix.
  N398 (crossover, parent N206, round 40): The rank-space MAX of excess gains gated by non-volume price events, normalised against own history, extends to new gate | tried 3, accepted 1, best |IC| 0.0184
      notes: The 20-day breakout 3-day rank max was accepted (weak Y3); the cross-sectional top-5% gate is 0.77 with RELVOL_XSGAIN10 and the close-at-high gate is just weak (0.014). Price-event gates still work but cross-sectional rank gates collapse onto volume-based factors.
  N399 (crossover, parent N206, round 40): The rank-space MAX of heavy-volume excess moves at weekly-to-monthly horizons works, but new volume gates collapse onto  | tried 3, accepted 1, best |IC| 0.0235
      notes: The 120-day heavy sign-sum rank max was accepted; top dollar-volume 15-day and relvol 2.5 20-day are 0.71-0.81 with existing heavy factors. New fields (sign-sum) under heavy gates work where new gates do not.
  N400 (crossover, parent N206, round 40): Own-history normalisation of heavy-activity weekly gains works; replace the ts_rank and median normalisers with a z-scor | tried 3, accepted 1, best |IC| 0.0197
      notes: The z-score normaliser flips in Y3, and the rank-mean of spike-gated path is 0.78 with the spike factor; only the record-volume 3-day rank max (median form) was accepted. Z-scoring is worse than the median difference.
  N401 (explore, parent R, round 41): The tug of war between overnight and intraday returns: in A-shares overnight gains are driven by retail/news chasing and | tried 3, accepted 0, best |IC| 0.0122
  N402 (explore, parent R, round 41): Changes in price impact (Amihud illiquidity) reflect liquidity shocks: when the price moves per unit of traded value ris | tried 3, accepted 0, best |IC| 0.0110
  N403 (explore, parent N363, round 41): Absorption volume (trading on days with little price change) signals informed accumulation; using a volatility-scaled qu | tried 3, accepted 0, best |IC| 0.0101
  N404 (explore, parent R, round 41): The sign of returns on high-volume days versus low-volume days separates informed from noise flow: gains concentrated on | tried 3, accepted 0, best |IC| 0.0145
  N405 (mutate, parent N278, round 41): Short rank-space q80 against a long median works on event-gated fields, but price-return fields collapse onto existing f | tried 3, accepted 0, best |IC| 0.0210
  N406 (mutate, parent N275, round 41): Rank-space q90-minus-median works on compact range-lift and activity-shift fields; extend the accepted low-lift to the h | tried 3, accepted 0, best |IC| 0.0204
  N407 (mutate, parent N315, round 41): The short q80 against a long median under heavy or event gates needs a new close-location field; use the intraday low cu | tried 3, accepted 1, best |IC| 0.0281
  N408 (crossover, parent N206, round 41): The rank-space MAX of excess gains gated by non-volume price events works; extend to new events: limit-like jumps (>7%), | tried 3, accepted 1, best |IC| 0.0217
  N409 (crossover, parent N206, round 41): The rank-space MAX of heavy-volume excess moves works when the field is new (sign-sum worked); use trend-slope and Sharp | tried 3, accepted 0, best |IC| 0.0236
  N410 (crossover, parent N206, round 41): Own-history normalisation of heavy-activity weekly gains works with median differences; replace the hard gate with conti | tried 3, accepted 2, best |IC| 0.0261

UCB suggestions (node, score): N206 0.0935, N368 0.0899, N339 0.0894, N318 0.0893, N388 0.0889, N168 0.0871, N378 0.0858, N218 0.0748

== Over-used sub-formulas (rejected) ==
  (demean(returns) > 0)
  (high - max(open, close))
  (open - delay(close, 1))
  (open / delay(close, 1))
  (returns - demean(returns))
  (volume > ts_quantile(volume, 40, 0.9))
  (volume > ts_quantile(volume, 60, 0.8))
  demean(pct_change(close, 10))
  demean(pct_change(close, 5))
  rank((close / open))
  rank((high / low))
  rank(pct_change(close, 5))
  ts_median(rank(returns), 180)
  ts_quantile(volume, 40, 0.9)
  ts_quantile(volume, 60, 0.8)

== Ledger: 1230 candidates: weak 409, unstable 268, correlated 240, accepted 187, unoriginal 53, empty 23, invalid 18, too_complex 18, repeat 13, overused 1 ==

== Previous round (41) ==
  [N401] OVN_LOGSUM20 = ts_sum((log(open) - delay(log(close), 1)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0003, 0.0014, -0.0044]
  [N401] INTRA_MINUS_OVN20 = (ts_sum((log(close) - log(open)), 20) - ts_sum((log(open) - delay(log(close), 1)), 20))  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC Y1-Y3 [-0.0219, -0.0066, -0.0082]
  [N401] OVN_INTRA_RANKGAP_TSMEAN40 = ts_mean((rank((log(open) - delay(log(close), 1))) - rank((log(close) - log(open)))), 40)  -> weak (mean |Rank IC| 0.0080 < 0.015); Rank IC Y1-Y3 [0.0102, 0.004, 0.0099]
  [N402] AMIHUD_SHIFT5_60 = (log(((ts_mean(abs(returns), 5) + 0.0001) / ts_mean(dollar_volume, 5))) - log(((ts_mean(abs(returns), 60) + 0.0001) / ts_mean(dollar_volume, 60))))  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC Y1-Y3 [0.0155, 0.0104, 0.0063]
  [N402] AMIHUD20_TSRANK120 = ts_rank(ts_mean((abs(returns) / (dollar_volume + 1)), 20), 120)  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC Y1-Y3 [0.0111, 0.0099, 0.0117]
  [N402] AMIHUD_MED20_XSRANK = rank(log(((ts_median(abs(returns), 20) + 0.0001) / ts_median(dollar_volume, 20))))  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC Y1-Y3 [-0.0159, -0.0157, -0.0013]
  [N403] QUIETVOL_SHARE20_VOLSCALED = (ts_sum(where((abs(returns) < (0.3 * ts_std(returns, 60))), volume, 0), 20) / (ts_sum(volume, 20) + 1))  -> weak (mean |Rank IC| 0.0101 < 0.015); Rank IC Y1-Y3 [0.0099, 0.0108, 0.0097]
  [N403] QUIETDV_SHARE_SHIFT20_120 = ((ts_sum(where((abs(returns) < 0.01), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1)) - (ts_sum(where((abs(returns) < 0.01), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1)))  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC Y1-Y3 [0.0149, 0.0081, 0.0069]
  [N403] QUIET_RELVOL_MEAN20 = (ts_sum(where((abs(returns) < 0.01), (volume / ts_mean(volume, 60)), 0), 20) / (ts_sum((abs(returns) < 0.01), 20) + 1))  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC Y1-Y3 [-0.0089, -0.0043, -0.011]
  [N404] HIVOL_MINUS_LOVOL_RET20 = (ts_sum(where((volume > ts_median(volume, 20)), returns, 0), 20) - ts_sum(where((volume < ts_median(volume, 20)), returns, 0), 20))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC Y1-Y3 [-0.0169, -0.0121, -0.0146]
  [N404] LOVOL_XSRET_SUM20 = ts_sum(where((volume < ts_quantile(volume, 40, 0.3)), demean(returns), 0), 20)  -> weak (mean |Rank IC| 0.0027 < 0.015); Rank IC Y1-Y3 [-0.0025, -0.0011, -0.0046]
  [N404] VOLWEIGHTED_MINUS_EQUAL_RET20 = ((ts_sum((returns * volume), 20) / (ts_sum(volume, 20) + 1)) - ts_mean(returns, 20))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC Y1-Y3 [-0.0157, -0.0065, -0.0135]
  [N405] RANKQ80_10_HEAVY_MACROSS5_20_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 40, 0.9)), (ts_mean(close, 5) / ts_mean(close, 20)), 1)), 10, 0.8) - ts_median(rank((ts_mean(close, 5) / ts_mean(close, 20))), 180))  -> correlated (rank correlation 0.83 with RELVOL_XSGAIN10_RANKQ80_MINUS_ME); Rank IC Y1-Y3 [-0.0228, -0.0341, -0.006]
  [N405] RANKQ80_10_BIGUP_DVSHIFT_MINUS_MED180 = (ts_quantile(rank(where((returns > 0.03), (ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)), 1)), 10, 0.8) - ts_median(rank((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))), 180))  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC Y1-Y3 [-0.0144, -0.0189, -0.0084]
  [N405] RANKQ80_10_GAPABOVE_TSRANKC20_MINUS_MED180 = (ts_quantile(rank(where((open > delay(high, 1)), ts_rank(close, 20), 0.5)), 10, 0.8) - ts_median(rank(ts_rank(close, 20)), 180))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC Y1-Y3 [-0.0152, -0.0269, -0.0014]
  [N406] RANKQ90_HIGHLIFT5_20_MINUS_MED120 = (ts_quantile(rank((ts_max(high, 5) / ts_max(high, 20))), 20, 0.9) - ts_median(rank((ts_max(high, 5) / ts_max(high, 20))), 120))  -> correlated (rank correlation 0.77 with RANKQ90_BREAKOUT20_MINUS_MED120); Rank IC Y1-Y3 [-0.0187, -0.0213, -0.0159]
  [N406] RANKQ90_LOWLIFT10_60_MINUS_MED150 = (ts_quantile(rank((ts_min(low, 10) / ts_min(low, 60))), 20, 0.9) - ts_median(rank((ts_min(low, 10) / ts_min(low, 60))), 150))  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC Y1-Y3 [-0.0131, -0.0133, -0.0139]
  [N406] RANKQ90_DVRANKSHIFT5_60_MINUS_MED120 = (ts_quantile((ts_mean(rank(dollar_volume), 5) - ts_mean(rank(dollar_volume), 60)), 20, 0.9) - ts_median((ts_mean(rank(dollar_volume), 5) - ts_mean(rank(dollar_volume), 60)), 120))  -> correlated (rank correlation 0.84 with RANKQ90_DVSHIFT5_MINUS_MED120); Rank IC Y1-Y3 [-0.0248, -0.0187, -0.0176]
  [N407] RANKQ80_10_HEAVY_LOWCUSH_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 40, 0.9)), (low / delay(close, 1)), 1)), 10, 0.8) - ts_median(rank((low / delay(close, 1))), 180))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0146, 0.0037, -0.0243]
  [N407] RANKQ80_10_RECORDVOL_CLOSEMAX5_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_max(delay(volume, 1), 20)), (close / ts_max(high, 5)), 1)), 10, 0.8) - ts_median(rank((close / ts_max(high, 5))), 180))  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC Y1-Y3 [-0.0054, -0.0058, -0.0234]
  [N407] RANKQ80_10_BIGUP_CLOSEPRIORVWAP_MINUS_MED180 = (ts_quantile(rank(where((returns > 0.03), (close / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 1))), 180))  -> accepted; Rank IC Y1-Y3 [-0.029, -0.0347, -0.0205]
  [N408] JUMP7_XSGAIN5_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((returns > 0.07), demean(ts_mean(returns, 5)), 0)), 20) - ts_median(rank(ts_mean(returns, 5)), 150))  -> accepted; Rank IC Y1-Y3 [-0.0196, -0.0306, -0.0148]
  [N408] MACROSS60_XSGAIN10_RANKMAX20_MINUS_MED200 = (ts_max(rank(where(((close > ts_mean(close, 60)) * (delay(close, 1) < delay(ts_mean(close, 60), 1))), demean(ts_mean(returns, 10)), 0)), 20) - ts_median(rank(ts_mean(returns, 10)), 200))  -> too_complex (size 31 / depth 9)
  [N408] RANGEEXP_XSGAIN3_RANKMAX10_MINUS_MED150 = (ts_max(rank(where(((high - low) > (2 * ts_mean((high - low), 20))), demean(pct_change(close, 3)), 0)), 10) - ts_median(rank(pct_change(close, 3)), 150))  -> too_complex (size 27 / depth 9)
  [N409] HEAVY_XSSLOPE10_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean((ts_slope(close, 10) / close)), 0)), 20) - ts_median(rank((ts_slope(close, 10) / close)), 120))  -> correlated (rank correlation 0.77 with HEAVY_XSINTRA5_RANKMAX20_MINUS_M); Rank IC Y1-Y3 [-0.0256, -0.0319, -0.0134]
  [N409] HEAVY_XSSHARPE10_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean((ts_mean(returns, 10) / (ts_std(returns, 10) + 0.001))), 0)), 20) - ts_median(rank((ts_mean(returns, 10) / (ts_std(returns, 10) + 0.001))), 120))  -> too_complex (size 34 / depth 9)
  [N409] HEAVY_XSGAIN40_RANKMAX40_MINUS_MED250 = (ts_max(rank(where((volume > ts_quantile(volume, 60, 0.9)), demean(pct_change(close, 40)), 0)), 40) - ts_median(rank(pct_change(close, 40)), 250))  -> invalid (look-back 290 > 252 days)
  [N410] RELVOLW_XSGAIN3_RANKMAX10_MINUS_MED120 = (ts_max(rank((demean(pct_change(close, 3)) * (volume / ts_mean(volume, 20)))), 10) - ts_median(rank(pct_change(close, 3)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0267, -0.0312, -0.0203]
  [N410] HEAVY_XSGAIN3_RANKMAX10_MINUS_Q80_120 = (ts_max(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean(pct_change(close, 3)), 0)), 10) - ts_quantile(rank(pct_change(close, 3)), 120, 0.8))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0181, -0.0246, 0.0023]
  [N410] HEAVY_XSPATH5_DECAY10_MINUS_MEAN120 = (decay_linear(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean(ts_mean(returns, 5)), 0)), 10) - ts_mean(rank(ts_mean(returns, 5)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0217, -0.0337, -0.0068]

== Your task (round 42) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N278: Short rank-space q80 against a long median works best on heavy-day returns; transfer it to heavy-gated weekly returns an (tried 3, accepted 0, rejections [('correlated', 2), ('too_complex', 1)])
   - 1 x mutate N275: Rank-space q90-minus-median transfers to multi-day stretch fields; the weakest step was formula size and repeats, so use (tried 3, accepted 0, rejections [('correlated', 2), ('repeat', 1)])
   - 1 x mutate N315: The short q80 against a long median works on heavy-day fields, but heavy-gated return fields are saturated. The weakest  (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('weak', 1)])
   - 1 x crossover N206 x N368: [The MAX effect survives only when normalised in rank space against the stock's own history] x [The rank-space MAX of gated excess gains normalised against own history works with volume ]
   - 1 x crossover N206 x N339: [The MAX effect survives only when normalised in rank space against the stock's own history] x [The rank-space MAX of heavy-volume excess gains at weekly-to-monthly horizons, normalised ]
   - 1 x crossover N206 x N318: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Rank-space own-history normalisation of heavy-activity gains works at the weekly horizon. ]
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
