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

== Library: 216 factors (20 seed + 196 mined); most recent 60 shown ==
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
  HEAVY120_XSDD20_RANKMAX20_MINUS_ = (ts_max(rank(where((volume > ts_quantile(volume, 120, 0.9)), demean((close / ts_max(high, 20))), 0)), 20) - ts_median(rank((close / ts_max(high, 20))), 120))   Rank IC [-0.0232, -0.0247, -0.0283]
  JUMP5_XSGAIN20_RANKMAX20_MINUS_M = (ts_max(rank(where((returns > 0.05), demean(pct_change(close, 20)), 0)), 20) - ts_median(rank(pct_change(close, 20)), 200))   Rank IC [-0.0203, -0.0175, -0.0221]
  UPSTREAK3_XSMEAN10_RANKMAX20_MIN = (ts_max(rank(where((ts_min(returns, 3) > 0), demean(ts_mean(returns, 10)), 0)), 20) - ts_median(rank(ts_mean(returns, 10)), 200))   Rank IC [-0.0216, -0.0207, -0.0108]
  VOLOFVOL5_60 = ts_std(ts_std(returns, 5), 60)   Rank IC [-0.0127, -0.0113, -0.0223]
  RANKQ80_10_HEAVY120_CLV_MINUS_ME = (ts_quantile(rank(where((volume > ts_quantile(volume, 120, 0.9)), ((close - low) / ((high - low) + 0.001)), 0.5)), 10, 0.8) - ts_median(rank(((close - low) / ((high - low) + 0.001))), 180))   Rank IC [-0.0155, -0.0284, -0.0018]
  HEAVY120_XSGAIN3_RANKMAX10_MINUS = (ts_max(rank(where((volume > ts_quantile(volume, 120, 0.9)), demean(pct_change(close, 3)), 0)), 10) - ts_median(rank(pct_change(close, 3)), 120))   Rank IC [-0.0211, -0.0373, -0.0127]
  HEAVY120_XSMEAN20_RANKMAX20_MINU = (ts_max(rank(where((volume > ts_quantile(volume, 120, 0.9)), demean(ts_mean(returns, 20)), 0)), 20) - ts_median(rank(ts_mean(returns, 20)), 200))   Rank IC [-0.0266, -0.0278, -0.0166]
  RANKQ80_10_BIGUP_OPENPRIORVWAP_M = (ts_quantile(rank(where((returns > 0.03), (open / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((open / delay(vwap, 1))), 180))   Rank IC [-0.0249, -0.0286, -0.0089]
  SIGMA2_XSGAIN3_RANKMAX10_MINUS_M = (ts_max(rank(where((returns > (2 * ts_std(returns, 60))), demean(pct_change(close, 3)), 0)), 10) - ts_median(rank(pct_change(close, 3)), 150))   Rank IC [-0.0207, -0.0282, -0.0135]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Overnight log-sum flips sign, intraday-minus-overnight is weak (0.012, strong only in Y1) and the overnight/intraday rank gap is weak (0.008). Overnight vs intraday level sums carry no stable signal. Drop.
  N402 (explore, parent R, round 41): Changes in price impact (Amihud illiquidity) reflect liquidity shocks: when the price moves per unit of traded value ris | tried 3, accepted 0, best |IC| 0.0110
      notes: Amihud shift, Amihud ts_rank and cross-sectional median Amihud are all weak (0.011), the last fading in Y3. Price-impact changes add nothing at the 1-day horizon. Drop.
  N403 (explore, parent N363, round 41): Absorption volume (trading on days with little price change) signals informed accumulation; using a volatility-scaled qu | tried 3, accepted 0, best |IC| 0.0101
      notes: Volatility-scaled quiet-volume share, quiet dollar-volume shift and quiet-day relative volume are all weak (0.008-0.010). The fixed 1% flat-return threshold of the parent is what works; refinements dilute it. Drop.
  N404 (explore, parent R, round 41): The sign of returns on high-volume days versus low-volume days separates informed from noise flow: gains concentrated on | tried 3, accepted 0, best |IC| 0.0145
      notes: High-minus-low volume-day return just misses (0.0145, stable sign), volume-weighted minus equal return is weak (0.012) and low-volume excess return is null. Return split by volume is consistent but too weak.
  N405 (mutate, parent N278, round 41): Short rank-space q80 against a long median works on event-gated fields, but price-return fields collapse onto existing f | tried 3, accepted 0, best |IC| 0.0210
      notes: Heavy MA5/20 cross is 0.83 with RELVOL_XSGAIN10, big-up dollar-volume shift is weak (0.014) and gap-above ts_rank close fades in Y3. Price fields under volume gates collapse and activity fields under price gates are weak.
  N406 (mutate, parent N275, round 41): Rank-space q90-minus-median works on compact range-lift and activity-shift fields; extend the accepted low-lift to the h | tried 3, accepted 0, best |IC| 0.0204
      notes: High-lift 5/20 is 0.77 with the 20-day breakout factor, low-lift 10/60 is weak (0.013) and the dollar-volume rank shift is 0.84 with the DV shift factor. Only short-window low-lift works; longer windows and high-side twins do not.
  N407 (mutate, parent N315, round 41): The short q80 against a long median under heavy or event gates needs a new close-location field; use the intraday low cu | tried 3, accepted 1, best |IC| 0.0281
      notes: Big-up close/prior-vwap q80 was accepted strongly (-0.029/-0.035/-0.021); heavy low-cushion flips in Y2 and record-volume close/max5 is weak. Close relative to prior vwap is the productive close-location field.
  N408 (crossover, parent N206, round 41): The rank-space MAX of excess gains gated by non-volume price events works; extend to new events: limit-like jumps (>7%), | tried 3, accepted 1, best |IC| 0.0217
      notes: The >7% jump 5-day rank max was accepted; the MA60 cross and range-expansion gates were too deep. Price-event gates still work but must stay within depth 8.
  N409 (crossover, parent N206, round 41): The rank-space MAX of heavy-volume excess moves works when the field is new (sign-sum worked); use trend-slope and Sharp | tried 3, accepted 0, best |IC| 0.0236
      notes: Heavy slope field is 0.77 with the heavy intraday factor, the Sharpe field is too deep and the 40-day horizon exceeds the 252-day look-back. Heavy-gate fields must be compact and new.
  N410 (crossover, parent N206, round 41): Own-history normalisation of heavy-activity weekly gains works with median differences; replace the hard gate with conti | tried 3, accepted 2, best |IC| 0.0261
      notes: Continuous relative-volume weighting (3-day rank max) and the decay-linear heavy path were accepted; the q80 normaliser flips in Y3. Continuous weighting replacing the hard gate is a productive new step.
  N411 (explore, parent R, round 42): Turnover uncertainty: stocks whose trading activity is erratic (high volatility of volume relative to its level) attract | tried 3, accepted 0, best |IC| 0.0219
      notes: VOL_CV20 and DVRANK_STD20 had strong IC but were repeats of earlier tests, and the log dollar-volume std ts_rank is weak (0.010). The turnover-uncertainty idea is already in the library; nothing new to add.
  N412 (explore, parent R, round 42): Downside risk composition: the share of a stock's recent return variance that comes from down days, and the share that i | tried 3, accepted 1, best |IC| 0.0154
      notes: Vol-of-vol 5/60 was accepted (-0.013/-0.011/-0.022). Downside variance share is weak (0.010) and the idiosyncratic share is unoriginal. Only second-order volatility adds anything.
  N413 (explore, parent R, round 42): Volatility contraction: when a stock's recent trading range and return volatility shrink well below their own long-run l | tried 3, accepted 0, best |IC| 0.0124
      notes: Range shift, std ts_rank and min-range ratio are all weak (0.007-0.012). Volatility contraction carries no stable 1-day signal. Drop.
  N414 (explore, parent R, round 42): Trend quality: a smooth, linear price path is underreacted to differently from a jagged one; the fit of the price trend, | tried 3, accepted 0, best |IC| 0.0123
      notes: The log-price R-squared trend flips at 60 days and is weak at 20, and skip-month momentum is weak (0.012, strong only in Y2). Trend quality carries no stable signal. Drop.
  N415 (mutate, parent N278, round 42): Short rank-space q80 against a long median works on event-gated fields, but price-return fields under volume gates colla | tried 3, accepted 1, best |IC| 0.0152
      notes: The 120-day heavy-gated CLV q80 was accepted, but Y3 is very weak (-0.002). The big-up range and record-volume relvol fields flip in Y3. Close-location fields under the 120-day heavy gate work only marginally.
  N416 (mutate, parent N275, round 42): Rank-space q90-minus-median works on compact range-lift and activity-shift fields, but longer windows are weak and high- | tried 3, accepted 0, best |IC| 0.0186
      notes: The std shift and range shift q90 fields are weak (0.011-0.012), and low-lift 3/10 is 0.75 with low-lift 5/20. Volatility-shift fields fail and the range-lift window is now saturated.
  N417 (mutate, parent N315, round 42): The short q80 against a long median works on close-location fields, and close relative to prior vwap under big-up gates  | tried 3, accepted 0, best |IC| 0.0211
      notes: Gap-above and sigma2 close/prior-vwap are 0.75-0.82 with existing factors, and the up-streak close/mean-vwap5 is weak (0.014). Close/prior-vwap only works under the big-up gate, which is already taken.
  N418 (crossover, parent N206, round 42): The rank-space MAX of excess gains gated by events, normalised against own history, extends to new gate-horizon pairs: m | tried 3, accepted 2, best |IC| 0.0258
      notes: Jump-5% 20-day and up-streak-3 10-day rank max were both accepted. Close-above-prior-high 5-day is 0.72 with the up-streak factor. Price-event gates at new horizons keep producing factors.
  N419 (crossover, parent N206, round 42): The rank-space MAX of heavy-volume excess moves works when the field is new; under the 120-day heavy gate use compact ne | tried 3, accepted 1, best |IC| 0.0254
      notes: The 120-day heavy-gated drawdown-from-20d-high rank max was accepted strongly (-0.023/-0.025/-0.028). Range and close/high fields flip. Distance-from-extreme fields work under the long heavy gate.
  N420 (crossover, parent N206, round 42): Own-history normalisation of heavy-activity gains works, and replacing the hard volume gate with continuous relative-vol | tried 3, accepted 0, best |IC| 0.0274
      notes: All three continuous relative-volume weightings are 0.72-0.80 with existing factors. Continuous weighting is saturated after the first acceptance.
  N421 (explore, parent R, round 43): Long lower shadows (intraday dips bought back) show demand absorbing selling at the lows. Stocks with persistent lower-s | tried 3, accepted 0, best |IC| 0.0128
  N422 (explore, parent R, round 43): Serial correlation of a stock's own daily moves shows whether its price process trends or mean-reverts. Stocks with posi | tried 3, accepted 0, best |IC| 0.0019
  N423 (explore, parent R, round 43): How long ago a stock set its recent price or volume extreme shows how fresh the attention on it is. Recent highs and rec | tried 3, accepted 0, best |IC| 0.0148
  N424 (explore, parent R, round 43): The skewness of intraday and close-location outcomes, rather than of close-to-close returns, shows whether a stock's ses | tried 3, accepted 0, best |IC| 0.0051
  N425 (mutate, parent N278, round 43): The short q80 against a long median works under the 120-day heavy and big-move gates when the field is a new close-locat | tried 3, accepted 0, best |IC| 0.0262
  N426 (mutate, parent N275, round 43): Rank-space q90-minus-median works on compact range-lift and activity-shift fields, but longer price windows are saturate | tried 3, accepted 0, best |IC| 0.0167
  N427 (mutate, parent N315, round 43): Under the big-up gate, close/prior-vwap was the productive close-location field, and swapping the gate only produced cor | tried 3, accepted 1, best |IC| 0.0274
  N428 (crossover, parent N206, round 43): The rank-space MAX of gated excess gains, normalised against own history, extends to rebound and volatility-scaled event | tried 3, accepted 1, best |IC| 0.0227
  N429 (crossover, parent N206, round 43): The rank-space MAX of 120-day heavy-volume excess moves works when the field is compact and new (sign-sum and drawdown w | tried 3, accepted 2, best |IC| 0.0252
  N430 (crossover, parent N206, round 43): Own-history normalisation of heavy-activity weekly gains works in decay-linear form against a long rank mean. Extend the | tried 3, accepted 0, best |IC| 0.0263

UCB suggestions (node, score): N206 0.0935, N368 0.0899, N339 0.0894, N318 0.0893, N388 0.0889, N168 0.0871, N378 0.0858, N218 0.0749

== Over-used sub-formulas (rejected) ==
  (high - max(open, close))
  (min(open, close) - low)
  (open / delay(close, 1))
  (returns - demean(returns))
  (volume > ts_quantile(volume, 40, 0.9))
  (volume > ts_quantile(volume, 60, 0.8))
  demean(pct_change(close, 10))
  demean(pct_change(close, 5))
  log((high / low))
  rank((close / open))
  rank(pct_change(close, 3))
  rank(pct_change(close, 5))
  ts_median(rank(returns), 180)
  ts_quantile(volume, 40, 0.9)
  ts_quantile(volume, 60, 0.8)

== Ledger: 1290 candidates: weak 424, unstable 286, correlated 255, accepted 196, unoriginal 54, empty 23, invalid 18, too_complex 18, repeat 15, overused 1 ==

== Previous round (43) ==
  [N421] LOWSHADOW_FRAC_MEAN20 = ts_mean(((min(open, close) - low) / ((high - low) + 0.001)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.005, 0.0056, -0.0014]
  [N421] LOWSHADOW_MEAN10_TSRANK120 = ts_rank(ts_mean(((min(open, close) - low) / close), 10), 120)  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC Y1-Y3 [-0.0115, -0.0179, -0.0091]
  [N421] HAMMER_VOL_SHARE20 = (ts_sum(where(((min(open, close) - low) > abs((close - open))), volume, 0), 20) / (ts_sum(volume, 20) + 1))  -> weak (mean |Rank IC| 0.0050 < 0.015); Rank IC Y1-Y3 [0.0012, 0.0104, 0.0035]
  [N422] RET_AUTOCORR60 = ts_corr(returns, delay(returns, 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0011, -0.0039, 0.0003]
  [N422] RETRANK_AUTOCORR40 = ts_corr(rank(returns), delay(rank(returns), 1), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0026, -0.0002, 0.0003]
  [N422] INTRA_AUTOCORR40 = ts_corr((close / open), delay((close / open), 1), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0031, 0.0023, 0.0065]
  [N423] DAYS_SINCE_HIGH60 = ts_argmax(close, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0126, 0.0022, -0.0159]
  [N423] HIGH_LOW_TIMING60 = (ts_argmax(high, 60) - ts_argmin(low, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0082, 0.0064, -0.0166]
  [N423] DAYS_SINCE_VOLMAX40 = ts_argmax(volume, 40)  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC Y1-Y3 [-0.012, -0.0179, -0.0144]
  [N424] INTRA_SKEW40 = ts_skew((close / open), 40)  -> weak (mean |Rank IC| 0.0038 < 0.015); Rank IC Y1-Y3 [-0.0008, -0.008, -0.0025]
  [N424] CLV_SKEW20 = ts_skew(((close - low) / ((high - low) + 0.001)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0134, -0.0038, 0.0056]
  [N424] CLOSEPRIORVWAP_SKEW20 = ts_skew((close / delay(vwap, 1)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0005, -0.007, -0.0009]
  [N425] RANKQ80_10_HEAVY120_LOWSHADOW_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 120, 0.9)), ((min(open, close) - low) / close), 0)), 10, 0.8) - ts_median(rank(((min(open, close) - low) / close)), 180))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0099, -0.0231, 0.0076]
  [N425] RANKQ80_10_HEAVY120_CLOSEPRIORVWAP_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 120, 0.9)), (close / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 1))), 180))  -> correlated (rank correlation 0.75 with RANKQ80_10_BIGUP_CLOSEPRIORVWAP_); Rank IC Y1-Y3 [-0.0287, -0.0404, -0.0094]
  [N425] RANKQ80_10_JUMP5_CLV_MINUS_MED180 = (ts_quantile(rank(where((returns > 0.05), ((close - low) / ((high - low) + 0.001)), 0.5)), 10, 0.8) - ts_median(rank(((close - low) / ((high - low) + 0.001))), 180))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.006, -0.0241, 0.0014]
  [N426] RANKQ90_VOLFLOOR5_20_MINUS_MED120 = (ts_quantile(rank((ts_min(volume, 5) / (ts_min(volume, 20) + 1))), 20, 0.9) - ts_median(rank((ts_min(volume, 5) / (ts_min(volume, 20) + 1))), 120))  -> weak (mean |Rank IC| 0.0070 < 0.015); Rank IC Y1-Y3 [-0.0116, -0.0054, -0.004]
  [N426] RANKQ90_DVPEAK5_60_MINUS_MED120 = (ts_quantile(rank((ts_max(dollar_volume, 5) / (ts_max(dollar_volume, 60) + 1))), 20, 0.9) - ts_median(rank((ts_max(dollar_volume, 5) / (ts_max(dollar_volume, 60) + 1))), 120))  -> correlated (rank correlation 0.77 with RANKQ90_DVSHIFT5_MINUS_MED120); Rank IC Y1-Y3 [-0.0213, -0.0193, -0.0095]
  [N426] RANKQ90_FLOORINRANGE5_20_MINUS_MED120 = (ts_quantile(rank((ts_min(low, 5) / ts_max(high, 20))), 20, 0.9) - ts_median(rank((ts_min(low, 5) / ts_max(high, 20))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.002, 0.0031, -0.0161]
  [N427] RANKQ80_10_BIGUP_OPENPRIORVWAP_MINUS_MED180 = (ts_quantile(rank(where((returns > 0.03), (open / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((open / delay(vwap, 1))), 180))  -> accepted; Rank IC Y1-Y3 [-0.0249, -0.0286, -0.0089]
  [N427] RANKQ80_10_BIGUP_LOWPRIORCLOSE_MINUS_MED180 = (ts_quantile(rank(where((returns > 0.03), (low / delay(close, 1)), 1)), 10, 0.8) - ts_median(rank((low / delay(close, 1))), 180))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0123, 0.0023, -0.0259]
  [N427] RANKQ80_10_BIGUP_CLOSEVWAP2_MINUS_MED180 = (ts_quantile(rank(where((returns > 0.03), (close / delay(vwap, 2)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 2))), 180))  -> correlated (rank correlation 0.86 with RANKQ80_10_BIGUP_CLOSEPRIORVWAP_); Rank IC Y1-Y3 [-0.0261, -0.036, -0.0202]
  [N428] NEWLOW20_XSGAIN3_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((low < delay(ts_min(low, 20), 1)), demean(pct_change(close, 3)), 0)), 20) - ts_median(rank(pct_change(close, 3)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0002, -0.0319, 0.0034]
  [N428] SIGMA2_XSGAIN3_RANKMAX10_MINUS_MED150 = (ts_max(rank(where((returns > (2 * ts_std(returns, 60))), demean(pct_change(close, 3)), 0)), 10) - ts_median(rank(pct_change(close, 3)), 150))  -> accepted; Rank IC Y1-Y3 [-0.0207, -0.0282, -0.0135]
  [N428] JUMP7_XSMEAN10_RANKMAX20_MINUS_MED200 = (ts_max(rank(where((returns > 0.07), demean(ts_mean(returns, 10)), 0)), 20) - ts_median(rank(ts_mean(returns, 10)), 200))  -> correlated (rank correlation 0.85 with JUMP7_XSGAIN5_RANKMAX20_MINUS_ME); Rank IC Y1-Y3 [-0.0206, -0.0325, -0.015]
  [N429] HEAVY120_XSMEAN20_RANKMAX20_MINUS_MED200 = (ts_max(rank(where((volume > ts_quantile(volume, 120, 0.9)), demean(ts_mean(returns, 20)), 0)), 20) - ts_median(rank(ts_mean(returns, 20)), 200))  -> accepted; Rank IC Y1-Y3 [-0.0266, -0.0278, -0.0166]
  [N429] HEAVY120_XSMA20DEV_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((volume > ts_quantile(volume, 120, 0.9)), demean((close / ts_mean(close, 20))), 0)), 20) - ts_median(rank((close / ts_mean(close, 20))), 120))  -> correlated (rank correlation 0.73 with HEAVY120_XSDD20_RANKMAX20_MINUS_); Rank IC Y1-Y3 [-0.0228, -0.0331, -0.0197]
  [N429] HEAVY120_XSGAIN3_RANKMAX10_MINUS_MED120 = (ts_max(rank(where((volume > ts_quantile(volume, 120, 0.9)), demean(pct_change(close, 3)), 0)), 10) - ts_median(rank(pct_change(close, 3)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0211, -0.0373, -0.0127]
  [N430] MEDHEAVY_XSPATH5_DECAY10_MINUS_MEAN120 = (decay_linear(rank(where((volume > (2 * ts_median(volume, 40))), demean(ts_mean(returns, 5)), 0)), 10) - ts_mean(rank(ts_mean(returns, 5)), 120))  -> correlated (rank correlation 0.90 with HEAVY_XSPATH5_DECAY10_MINUS_MEAN); Rank IC Y1-Y3 [-0.0186, -0.0337, -0.0062]
  [N430] BIGUP_XSPATH10_DECAY20_MINUS_MEAN200 = (decay_linear(rank(where((returns > 0.03), demean(ts_mean(returns, 10)), 0)), 20) - ts_mean(rank(ts_mean(returns, 10)), 200))  -> correlated (rank correlation 0.79 with RELVOL_XSGAIN10_RANKQ80_MINUS_ME); Rank IC Y1-Y3 [-0.0285, -0.0351, -0.0154]
  [N430] RECORDVOL_XSGAIN3_DECAY10_MINUS_MEAN120 = (decay_linear(rank(where((volume > ts_max(delay(volume, 1), 20)), demean(pct_change(close, 3)), 0)), 10) - ts_mean(rank(pct_change(close, 3)), 120))  -> correlated (rank correlation 0.80 with HEAVY_XSPATH5_DECAY10_MINUS_MEAN); Rank IC Y1-Y3 [-0.0168, -0.0352, -0.0058]

== Your task (round 44) ==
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
