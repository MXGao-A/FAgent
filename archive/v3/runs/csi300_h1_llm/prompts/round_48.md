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

== Library: 236 factors (20 seed + 216 mined); most recent 60 shown ==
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
  RANKQ80_10_HEAVY120_SIGNSUM5_MIN = (ts_quantile(rank(where((volume > ts_quantile(volume, 120, 0.9)), ts_sum(sign(returns), 5), 0)), 10, 0.8) - ts_median(rank(ts_sum(sign(returns), 5)), 180))   Rank IC [-0.0182, -0.032, -0.0062]
  SIGNVOL_IMB_SHIFT5_60 = ((ts_sum((sign(returns) * volume), 5) / (ts_sum(volume, 5) + 1)) - (ts_sum((sign(returns) * volume), 60) / (ts_sum(volume, 60) + 1)))   Rank IC [-0.0143, -0.0203, -0.0151]
  HEAVY120_XSOFFLOW20_RANKMAX20_MI = (ts_max(rank(where((volume > ts_quantile(volume, 120, 0.9)), demean((close / ts_min(low, 20))), 0)), 20) - ts_median(rank((close / ts_min(low, 20))), 120))   Rank IC [-0.0157, -0.027, -0.003]
  ACTIVE5V120_XSCV5_RANKMAX20_MINU = (ts_max(rank(where((ts_mean(volume, 5) > (1.5 * ts_mean(volume, 120))), demean((close / delay(vwap, 5))), 0)), 20) - ts_median(rank((close / delay(vwap, 5))), 150))   Rank IC [-0.0261, -0.0368, -0.0184]
  RANKQ80_10_RECVOL10_VWAPPRIORC_M = (ts_quantile(rank(where((volume > ts_max(delay(volume, 1), 10)), (vwap / delay(close, 1)), 1)), 10, 0.8) - ts_median(rank((vwap / delay(close, 1))), 150))   Rank IC [-0.0278, -0.0325, -0.0096]
  RANKQ80_10_MODUP_CLOSEVWAP10_MIN = (ts_quantile(rank(where(((returns > 0.01) * (returns < 0.03)), (close / delay(ts_mean(vwap, 10), 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(ts_mean(vwap, 10), 1))), 180))   Rank IC [-0.0232, -0.0217, -0.0061]
  RANKQ80_10_CLOSEBRK10_RET_MINUS_ = (ts_quantile(rank(where((close > delay(ts_max(close, 10), 1)), returns, 0)), 10, 0.8) - ts_median(rank(returns), 150))   Rank IC [-0.0291, -0.0192, -0.0133]
  VOLJUMP15_XSGAIN15_RANKMAX20_MIN = (ts_max(rank(where((volume > (1.5 * delay(volume, 1))), demean(pct_change(close, 15)), 0)), 20) - ts_median(rank(pct_change(close, 15)), 150))   Rank IC [-0.0218, -0.0254, -0.0139]
  RANKQ80_10_BIGUP_CLOSEPRIORHIGH2 = (ts_quantile(rank(where((returns > 0.03), (close / delay(ts_max(high, 20), 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(ts_max(high, 20), 1))), 180))   Rank IC [-0.0132, -0.0223, -0.025]
  RANKQ80_10_STRONGCLOSE_CPV_MINUS = (ts_quantile(rank(where(((close - low) > (0.8 * (high - low))), (close / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 1))), 180))   Rank IC [-0.0196, -0.0256, -0.0143]
  SHORTBASE2X_XSGAIN7_RANKMAX10_MI = (ts_max(rank(where((volume > (2 * ts_mean(volume, 5))), demean(pct_change(close, 7)), 0)), 10) - ts_median(rank(pct_change(close, 7)), 150))   Rank IC [-0.0156, -0.0281, -0.0056]
  UPTAIL_SHIFT20_120 = (ts_quantile(returns, 20, 0.9) - ts_quantile(returns, 120, 0.9))   Rank IC [-0.0212, -0.0123, -0.012]
  FLOOR3X_XSGAIN7_RANKMAX20_MINUS_ = (ts_max(rank(where((volume > (3 * ts_min(volume, 20))), demean(pct_change(close, 7)), 0)), 20) - ts_median(rank(pct_change(close, 7)), 150))   Rank IC [-0.029, -0.0312, -0.0153]
  FLOORACTIVE3V60_XSGAIN7_RANKMAX2 = (ts_max(rank(where((ts_min(volume, 3) > ts_mean(volume, 60)), demean(pct_change(close, 7)), 0)), 20) - ts_median(rank(pct_change(close, 7)), 150))   Rank IC [-0.0288, -0.0247, -0.0212]
  RECVOL5_XSGAIN2_RANKMAX10_MINUS_ = (ts_max(rank(where((volume > ts_max(delay(volume, 1), 5)), demean(pct_change(close, 2)), 0)), 10) - ts_median(rank(pct_change(close, 2)), 120))   Rank IC [-0.0244, -0.029, -0.0144]
  BASE10_15X_XSCV3_RANKMAX10_MINUS = (ts_max(rank(where((volume > (1.5 * ts_mean(volume, 10))), demean((close / delay(vwap, 3))), 0)), 10) - ts_median(rank((close / delay(vwap, 3))), 150))   Rank IC [-0.0268, -0.032, -0.0079]
  TSRANK_RELWIN10_120 = ts_rank(ts_sum((demean(returns) > 0), 10), 120)   Rank IC [-0.0244, -0.0181, -0.0187]
  RELWIN_SHIFT5_60 = (ts_mean((demean(returns) > 0), 5) - ts_mean((demean(returns) > 0), 60))   Rank IC [-0.0223, -0.0222, -0.0162]
  RANKQ80_10_UPSTREAK2_CLOSEVWAP3_ = (ts_quantile(rank(where((ts_min(returns, 2) > 0), (close / delay(vwap, 3)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 3))), 150))   Rank IC [-0.0234, -0.0167, -0.0092]
  HEAVY80_XSSIGNSUM20_RANKMAX20_MI = (ts_max(rank(where((volume > ts_quantile(volume, 80, 0.9)), demean(ts_sum(sign(returns), 20)), 0)), 20) - ts_median(rank(ts_sum(sign(returns), 20)), 150))   Rank IC [-0.0156, -0.0248, -0.0082]

== Hypothesis tree (most recent 40 nodes) ==
  N431 (explore, parent R, round 44): Lottery concentration: when most of a stock's recent absolute movement came from a single day, the price is driven by a  | tried 3, accepted 0, best |IC| 0.0028
      notes: Max-share of absolute returns flips sign in all three forms (|IC| <= 0.005). Concentration of movement on one day carries no 1-day signal. Drop.
  N432 (explore, parent R, round 44): Signed volume imbalance: the share of volume traded on up days versus down days reveals net buying pressure that has alr | tried 3, accepted 1, best |IC| 0.0166
      notes: The 5-vs-60 signed-volume imbalance shift was accepted (-0.014/-0.020/-0.015). The 20-day level is 0.97 with UPDOWN_VOL_SHARE20 and the 60-day dollar version is weak. Only the shift form of the imbalance adds anything.
  N433 (explore, parent R, round 44): Candle conviction: the fraction of the daily range covered by the open-to-close body shows whether sessions are decisive | tried 3, accepted 0, best |IC| 0.0097
      notes: Body fraction and signed body flip or are weak (<= 0.010). Candle conviction carries no stable signal. Drop.
  N434 (explore, parent R, round 44): Price-channel width and position: the width of the recent high-low channel relative to its own history, and where close  | tried 3, accepted 0, best |IC| 0.0120
      notes: Channel width ts_rank is weak (0.012, fading in Y3), mid-channel deviation flips in Y2 and the width shift is null. Price-channel geometry is not predictive. Drop.
  N435 (mutate, parent N278, round 44): The short q80 against a long median works under the 120-day heavy gate, but return fields collapse; replace the field wi | tried 3, accepted 1, best |IC| 0.0188
      notes: The heavy-120 sign-sum q80 was accepted but has a weak Y3 (-0.006). The heavy-120 drawdown q80 just misses (0.0146) and off-low flips in Y3. Non-return fields under the long heavy gate are marginal.
  N436 (mutate, parent N275, round 44): Rank-space q90-minus-median works on compact stretch fields, but activity-shift and range-lift windows are saturated; th | tried 3, accepted 0, best |IC| 0.0188
      notes: MA60 deviation is a structural repeat, DV concentration flips in Y3 and vwap stretch is 0.82 with low-lift 5/20. Stretch-from-low fields are taken; new stretch fields must use a different reference.
  N437 (mutate, parent N315, round 44): The short q80 against a long median works on prior-vwap reference fields under the big-up gate, which is saturated; the  | tried 3, accepted 0, best |IC| 0.0287
      notes: Big-down close/prior-vwap (0.73) and vwap change (0.84) correlate with the big-up factor, and high/prior-vwap flips in Y3. Prior-vwap fields are saturated under any big-move gate.
  N438 (crossover, parent N206, round 44): The rank-space MAX of gated excess gains normalised against own history works with volume gates; use extreme volume gate | tried 3, accepted 0, best |IC| 0.0248
      notes: 3x spike, 60-day record volume and 3-day surge gates all have strong IC (0.022-0.027) but are 0.72-0.76 with relative-volume factors. Extreme-volume gates collapse onto existing activity factors.
  N439 (crossover, parent N206, round 44): The rank-space MAX of 120-day heavy-volume excess moves works when the field is compact and new; use lift-off-low, max-r | tried 3, accepted 1, best |IC| 0.0152
      notes: Heavy-120 off-low-20 was accepted (weak Y3); max-return field is weak (0.014) and the std field flips. Location fields keep working under the heavy-120 gate, risk fields do not.
  N440 (crossover, parent N206, round 44): Rank-space own-history normalisation of heavy-activity gains works at the weekly horizon; switch the activity gate to do | tried 3, accepted 0, best |IC| 0.0226
      notes: Dollar-volume heavy gates (0.71, 0.80) and the 20-day q95 gate (0.89) correlate with volume-heavy factors. Switching volume to dollar volume does not create new information.
  N441 (explore, parent R, round 45): The coupling between absolute price moves and trading volume measures how much price discovery is volume-driven; stocks  | tried 3, accepted 0, best |IC| 0.0099
      notes: Absolute-return/volume correlations flip sign and the signed relative-volume correlation is weak (0.010). Price-volume coupling carries no stable 1-day signal. Drop.
  N442 (explore, parent R, round 45): How opening gaps are treated during the session, faded or extended, reveals whether overnight demand is retail noise or  | tried 3, accepted 0, best |IC| 0.0041
      notes: Gap-intraday correlation, up-gap fade share and vol-scaled gap size all flip sign (|IC| <= 0.013). Gap treatment during the session is not predictive. Drop.
  N443 (explore, parent R, round 45): Path efficiency (net move divided by the total distance travelled) separates directional price discovery from back-and-f | tried 3, accepted 0, best |IC| 0.0130
      notes: Unsigned efficiency ratio flips in Y3, the signed 10-day ts_rank just misses (0.013, stable sign) and the vwap efficiency shift is null. Only the signed form has any consistency, and it is too weak.
  N444 (explore, parent R, round 45): The ratio of intraday range to close-to-close volatility (a noise ratio) shows how much of the trading is intraday churn | tried 3, accepted 0, best |IC| 0.0049
      notes: Range-to-std ratios flip or are near zero (<= 0.005). The intraday noise ratio carries no signal. Drop.
  N445 (mutate, parent N278, round 45): The short rank-space q80 against a long median works on event-gated fields, but return fields collapse; rewrite the fiel | tried 3, accepted 1, best |IC| 0.0233
      notes: Record-volume-10 vwap/prior-close q80 was accepted (weak Y3). The 1.5x volume gap field is 0.79 with the heavy gap factor and the cross-sectional relvol gate is too deep. Gap-like fields are taken; new gates must stay shallow.
  N446 (mutate, parent N437, round 45): Prior-vwap fields are saturated under big-move gates; rewrite the reference to the day's low relative to longer cost ref | tried 3, accepted 1, best |IC| 0.0170
      notes: Moderate-up close/mean-vwap10 q80 was accepted (weak Y3). Big-up low/prior-vwap is weak (0.014) and the 20/250 version breaks the look-back limit. Longer cost references under non-big-up gates still work.
  N447 (mutate, parent N275, round 45): Rank-space q90-minus-median transfers to stretch fields, but stretch-from-low and MA deviations are taken; rewrite the f | tried 3, accepted 0, best |IC| 0.0241
      notes: Cost basis, channel position and risk-adjusted momentum q90 fields have strong IC (0.016-0.024) but are 0.72-0.81 with the close ts_rank q90 factor. Any price-position stretch field collapses onto it; use non-price fields.
  N448 (crossover, parent N206, round 45): The rank-space MAX of gated excess gains normalised against own history works with volume gates; use cross-sectional rel | tried 3, accepted 0, best |IC| 0.0107
      notes: Dry-up gate is weak (0.011) and the cross-sectional relvol and DV rank-jump gates are too deep. Low-volume gates do not work and rank-based gates exceed the depth limit.
  N449 (crossover, parent N206, round 45): The rank-space MAX of heavy-volume excess gains at weekly-to-monthly horizons works with own-history normalisation; use  | tried 3, accepted 0, best |IC| 0.0000
      notes: All three 250-day heavy gates break the 252-day look-back limit. The idea is untested; keep gate quantile windows at 80 days or less.
  N450 (crossover, parent N206, round 45): Own-history normalisation of heavy-activity gains works at the weekly horizon; use a sustained-activity gate (5-day mean | tried 3, accepted 1, best |IC| 0.0295
      notes: Sustained activity 5v120 close/vwap5 rank max was accepted strongly (-0.026/-0.037/-0.018). Up-count and 7-day q90 versions are 0.71-0.72 with existing factors. The sustained-activity gate works with cost-reference fields.
  N451 (explore, parent R, round 46): A short-term rise in price impact per unit of dollar volume (Amihud illiquidity) relative to the stock's own norm signal | tried 3, accepted 0, best |IC| 0.0115
      notes: Amihud rank shift, ts_zscore and up-share are all weak (0.010-0.012) and fade in Y3. Short-term illiquidity shifts carry too little 1-day signal. Drop.
  N452 (explore, parent R, round 46): Price moves made on below-normal volume carry little information and revert, while moves on above-normal volume persist; | tried 3, accepted 0, best |IC| 0.0145
      notes: Low-volume return sums are near zero; low-minus-high volume returns just misses (0.0145, stable sign). Volume-conditioned return splitting is consistent but too weak.
  N453 (explore, parent R, round 46): The stability and shape of a stock's daily cross-sectional return rank shows whether its relative performance is driven  | tried 3, accepted 0, best |IC| 0.0086
      notes: Rank-return std is a structural repeat, rank skew flips in Y3 and rank-return/DV correlation is weak. Shape of the cross-sectional rank path adds nothing new.
  N454 (explore, parent R, round 46): The asymmetry between the upper and lower tails of a stock's daily return distribution, and a recent fattening of the up | tried 3, accepted 1, best |IC| 0.0152
      notes: Up-tail 20-vs-120 shift accepted (-0.021/-0.012/-0.012); tail asymmetry flips and down-tail ts_rank is null. Only the upper tail carries signal.
  N455 (mutate, parent N278, round 46): The short q80 against a long median works on event-gated returns, but volume gates collapse onto existing factors; repla | tried 3, accepted 1, best |IC| 0.0205
      notes: Close-breakout-10 return q80 accepted; light-up gate (0.77) and vwap-breakout gain-3 (0.75) correlate with existing factors. Price-breakout gates still work, volume-light gates do not.
  N456 (mutate, parent N437, round 46): Prior-vwap fields are saturated under big-move gates; the weakest step is the reference field, so rewrite it to breakout | tried 3, accepted 2, best |IC| 0.0202
      notes: Big-up close/prior-high-20 and strong-close close/prior-vwap both accepted; big-down close/prior-low flips in Y3. Breakout references and close-location gates work; down gates are unstable.
  N457 (mutate, parent N275, round 46): Rank-space q90-minus-median works on stretch fields, but every price-position field collapses onto the close ts_rank q90 | tried 3, accepted 0, best |IC| 0.0135
      notes: Scaled max, price-volume corr and up-ratio q90 fields are weak (0.007-0.014) with fading Y3. Non-price q90 fields so far lack strength.
  N458 (crossover, parent N206, round 46): The rank-space MAX of gated excess gains, normalised against own history, works with volume gates; use day-over-day and  | tried 3, accepted 2, best |IC| 0.0204
      notes: Day-over-day 1.5x volume jump (15-day gains) and 2x short-base (7-day) accepted; 3-day rising volume just misses (0.0147). Relative short-base volume gates keep producing.
  N459 (crossover, parent N206, round 46): The rank-space MAX of heavy-volume excess gains at weekly-to-monthly horizons works with own-history normalisation; the  | tried 3, accepted 0, best |IC| 0.0251
      notes: Heavy-60/80 gates with 10-20 day gains are strong (0.025-0.029) but 0.74-0.79 with existing heavy factors. Weekly-to-monthly gains under heavy gates are saturated.
  N460 (crossover, parent N206, round 46): Own-history normalisation of heavy-activity gains works at the weekly horizon with sustained-activity gates; extend the  | tried 3, accepted 0, best |IC| 0.0279
      notes: Sustained-activity variants (10v120, 3v60, MA20 dev) are 0.71-0.89 with the 5v120 factor and relvol factors. Mean-ratio activity gates are saturated; need structurally different gates.
  N461 (explore, parent R, round 47): The share of a stock's volatility that is idiosyncratic (not shared with the index) measures how much of its pricing is  | tried 3, accepted 0, best |IC| 0.0134
  N462 (explore, parent R, round 47): Downside versus upside semi-volatility reveals asymmetric risk: stocks whose recent volatility comes mostly from down mo | tried 3, accepted 0, best |IC| 0.0135
  N463 (explore, parent R, round 47): Persistent upper shadows (prices rejected at the session high) show supply overhead; stocks that repeatedly fail to hold | tried 3, accepted 0, best |IC| 0.0167
  N464 (explore, parent R, round 47): A stock's relative win rate (fraction of days it beats the cross-sectional average) measures consistent relative strengt | tried 3, accepted 2, best |IC| 0.0204
  N465 (mutate, parent N278, round 47): The short q80 against a long median works on event-gated fields, but return fields under quantile volume gates collapse; | tried 3, accepted 0, best |IC| 0.0243
  N466 (mutate, parent N437, round 47): Prior-vwap fields are saturated under big-move gates while breakout references worked; rewrite the reference to moving-a | tried 3, accepted 1, best |IC| 0.0187
  N467 (mutate, parent N275, round 47): Rank-space q90-minus-median works, but price-position fields collapse; rewrite the field to non-price risk and activity- | tried 3, accepted 0, best |IC| 0.0109
  N468 (crossover, parent N206, round 47): The rank-space MAX of gated excess moves normalised against own history works with relative volume gates; combine short- | tried 3, accepted 3, best |IC| 0.0252
  N469 (crossover, parent N206, round 47): The rank-space MAX of heavy-volume excess moves at weekly-to-monthly horizons works, but gains fields are saturated; com | tried 3, accepted 1, best |IC| 0.0237
  N470 (crossover, parent N206, round 47): Own-history normalisation of heavy-activity gains works with sustained activity, but mean-ratio gates are saturated; use | tried 3, accepted 1, best |IC| 0.0249

UCB suggestions (node, score): N206 0.0935, N468 0.0906, N368 0.0900, N339 0.0895, N318 0.0893, N388 0.0889, N168 0.0871, N378 0.0858

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  (demean(returns) > 0)
  (high - max(open, close))
  (open / delay(close, 1))
  (volume > ts_quantile(volume, 120, 0.9))
  (volume > ts_quantile(volume, 40, 0.9))
  demean(pct_change(close, 10))
  demean(pct_change(close, 5))
  log((high / low))
  rank((close / open))
  rank(pct_change(close, 3))
  rank(pct_change(close, 5))
  ts_median(rank(returns), 180)
  ts_quantile(volume, 120, 0.9)
  ts_quantile(volume, 40, 0.9)

== Ledger: 1410 candidates: weak 458, unstable 309, correlated 285, accepted 216, unoriginal 58, too_complex 23, empty 23, invalid 22, repeat 15, overused 1 ==

== Previous round (47) ==
  [N461] IDIO_VOL_SHARE20 = (ts_std(demean(returns), 20) / (ts_std(returns, 20) + 0.001))  -> unoriginal (structural similarity 1.00 with IVOL_DEMEAN20)
  [N461] IDIO_ABSMOVE_SHIFT5_60 = (ts_mean(abs(demean(returns)), 5) - ts_mean(abs(demean(returns)), 60))  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC Y1-Y3 [-0.0229, -0.0005, -0.0168]
  [N461] IDIO_MKT_CORR60 = ts_corr(returns, demean(returns), 60)  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC Y1-Y3 [-0.0107, -0.001, -0.0228]
  [N462] SEMIVOL_DOWN_UP20 = (ts_std(min(returns, 0), 20) / (ts_std(max(returns, 0), 20) + 0.001))  -> weak (mean |Rank IC| 0.0057 < 0.015); Rank IC Y1-Y3 [0.0094, 0.0023, 0.0055]
  [N462] DOWNSQ_SHARE20 = (ts_sum((min(returns, 0) * min(returns, 0)), 20) / (ts_sum((returns * returns), 20) + 1e-06))  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC Y1-Y3 [0.0152, 0.0057, 0.01]
  [N462] TSRANK_UPSEMI10_120 = ts_rank(ts_std(max(returns, 0), 10), 120)  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC Y1-Y3 [-0.0191, -0.0144, -0.0071]
  [N463] UPSHADOW_FRAC20 = ts_mean(((high - max(open, close)) / ((high - low) + 0.001)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0028, 0.0045, 0.007]
  [N463] UPDAY_RANGE_SHARE20 = (ts_sum(where((returns > 0), ((high - low) / vwap), 0), 20) / (ts_sum(((high - low) / vwap), 20) + 0.001))  -> correlated (rank correlation 0.93 with UPDOWN_VOL_SHARE20); Rank IC Y1-Y3 [-0.0232, -0.0115, -0.0153]
  [N463] UPSHADOW_RET_SHIFT5_60 = (ts_mean(((high / max(open, close)) - 1), 5) - ts_mean(((high / max(open, close)) - 1), 60))  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC Y1-Y3 [-0.0094, -0.0103, -0.0073]
  [N464] RELWIN_RATE20 = ts_mean((demean(returns) > 0), 20)  -> unoriginal (structural similarity 1.00 with WINRATE_SHIFT20_120)
  [N464] RELWIN_SHIFT5_60 = (ts_mean((demean(returns) > 0), 5) - ts_mean((demean(returns) > 0), 60))  -> accepted; Rank IC Y1-Y3 [-0.0223, -0.0222, -0.0162]
  [N464] TSRANK_RELWIN10_120 = ts_rank(ts_sum((demean(returns) > 0), 10), 120)  -> accepted; Rank IC Y1-Y3 [-0.0244, -0.0181, -0.0187]
  [N465] RANKQ80_10_MED2X_HIGHPRIORC_MINUS_MED180 = (ts_quantile(rank(where((volume > (2 * ts_median(volume, 20))), (high / delay(close, 1)), 1)), 10, 0.8) - ts_median(rank((high / delay(close, 1))), 180))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0201, -0.0219, 0.0172]
  [N465] RANKQ80_10_ACTIVE3_GAIN2_MINUS_MED150 = (ts_quantile(rank(where((ts_mean(volume, 3) > (1.5 * ts_mean(volume, 60))), pct_change(close, 2), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 2)), 150))  -> correlated (rank correlation 0.72 with RELVOL_XSGAIN10_RANKQ80_MINUS_ME); Rank IC Y1-Y3 [-0.0257, -0.0368, -0.0103]
  [N465] RANKQ80_10_MED2X_VWAPPRIORH_MINUS_MED150 = (ts_quantile(rank(where((volume > (2 * ts_median(volume, 20))), (vwap / delay(high, 1)), 1)), 10, 0.8) - ts_median(rank((vwap / delay(high, 1))), 150))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC Y1-Y3 [-0.0147, -0.0078, -0.0216]
  [N466] RANKQ80_10_SIGMA2_CLOSEPRIORMA20_MINUS_MED180 = (ts_quantile(rank(where((returns > (2 * ts_std(returns, 60))), (close / delay(ts_mean(close, 20), 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(ts_mean(close, 20), 1))), 180))  -> correlated (rank correlation 0.80 with RELVOL_XSGAIN10_RANKQ80_MINUS_ME); Rank IC Y1-Y3 [-0.0155, -0.0302, -0.0104]
  [N466] RANKQ80_10_BIGUP_LOWPRIORHIGH20_MINUS_MED180 = (ts_quantile(rank(where((returns > 0.03), (low / delay(ts_max(high, 20), 1)), 1)), 10, 0.8) - ts_median(rank((low / delay(ts_max(high, 20), 1))), 180))  -> correlated (rank correlation 0.96 with RANKQ80_10_BIGUP_CLOSEPRIORHIGH2); Rank IC Y1-Y3 [-0.0082, -0.0169, -0.0253]
  [N466] RANKQ80_10_UPSTREAK2_CLOSEVWAP3_MINUS_MED150 = (ts_quantile(rank(where((ts_min(returns, 2) > 0), (close / delay(vwap, 3)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 3))), 150))  -> accepted; Rank IC Y1-Y3 [-0.0234, -0.0167, -0.0092]
  [N467] RANKQ90_VOLSHIFT5_60_MINUS_MED120 = (ts_quantile(rank((ts_std(returns, 5) / (ts_std(returns, 60) + 0.001))), 20, 0.9) - ts_median(rank((ts_std(returns, 5) / (ts_std(returns, 60) + 0.001))), 120))  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC Y1-Y3 [-0.0151, -0.0144, -0.0032]
  [N467] RANKQ90_VOLCV10_MINUS_MED120 = (ts_quantile(rank((ts_std(volume, 10) / (ts_mean(volume, 10) + 1))), 20, 0.9) - ts_median(rank((ts_std(volume, 10) / (ts_mean(volume, 10) + 1))), 120))  -> weak (mean |Rank IC| 0.0048 < 0.015); Rank IC Y1-Y3 [-0.0071, -0.0069, -0.0004]
  [N467] RANKQ90_RANGESHIFT5_60_MINUS_MED120 = (ts_quantile(rank((ts_mean(((high - low) / vwap), 5) / (ts_mean(((high - low) / vwap), 60) + 0.001))), 20, 0.9) - ts_median(rank((ts_mean(((high - low) / vwap), 5) / (ts_mean(((high - low) / vwap), 60) + 0.001))), 120))  -> too_complex (size 42 / depth 9)
  [N468] BASE10_15X_XSCV3_RANKMAX10_MINUS_MED150 = (ts_max(rank(where((volume > (1.5 * ts_mean(volume, 10))), demean((close / delay(vwap, 3))), 0)), 10) - ts_median(rank((close / delay(vwap, 3))), 150))  -> accepted; Rank IC Y1-Y3 [-0.0268, -0.032, -0.0079]
  [N468] RECVOL5_XSGAIN2_RANKMAX10_MINUS_MED120 = (ts_max(rank(where((volume > ts_max(delay(volume, 1), 5)), demean(pct_change(close, 2)), 0)), 10) - ts_median(rank(pct_change(close, 2)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0244, -0.029, -0.0144]
  [N468] FLOOR3X_XSGAIN7_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((volume > (3 * ts_min(volume, 20))), demean(pct_change(close, 7)), 0)), 20) - ts_median(rank(pct_change(close, 7)), 150))  -> accepted; Rank IC Y1-Y3 [-0.029, -0.0312, -0.0153]
  [N469] HEAVY80_XSSIGNSUM20_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((volume > ts_quantile(volume, 80, 0.9)), demean(ts_sum(sign(returns), 20)), 0)), 20) - ts_median(rank(ts_sum(sign(returns), 20)), 150))  -> accepted; Rank IC Y1-Y3 [-0.0156, -0.0248, -0.0082]
  [N469] HEAVY60Q85_XSCVMA10_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((volume > ts_quantile(volume, 60, 0.85)), demean((close / delay(ts_mean(vwap, 10), 1))), 0)), 20) - ts_median(rank((close / delay(ts_mean(vwap, 10), 1))), 150))  -> too_complex (size 30 / depth 9)
  [N469] HEAVY80_XSGAIN30_RANKMAX20_MINUS_MED200 = (ts_max(rank(where((volume > ts_quantile(volume, 80, 0.9)), demean(pct_change(close, 30)), 0)), 20) - ts_median(rank(pct_change(close, 30)), 200))  -> correlated (rank correlation 0.76 with HEAVY120_XSMEAN20_RANKMAX20_MINU); Rank IC Y1-Y3 [-0.0255, -0.0284, -0.0171]
  [N470] FLOORACTIVE3V60_XSGAIN7_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((ts_min(volume, 3) > ts_mean(volume, 60)), demean(pct_change(close, 7)), 0)), 20) - ts_median(rank(pct_change(close, 7)), 150))  -> accepted; Rank IC Y1-Y3 [-0.0288, -0.0247, -0.0212]
  [N470] FLOORACTIVE5_XSOFFLOW5_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((ts_min(volume, 5) > ts_median(volume, 60)), demean((close / ts_min(low, 5))), 0)), 20) - ts_median(rank((close / ts_min(low, 5))), 150))  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC Y1-Y3 [-0.0176, -0.0216, -0.0053]
  [N470] FLOORACTIVE5_XSMEAN7_RANKMAX10_MINUS_MED120 = (ts_max(rank(where((ts_min(volume, 5) > ts_mean(volume, 40)), demean(ts_mean(returns, 7)), 0)), 10) - ts_median(rank(ts_mean(returns, 7)), 120))  -> correlated (rank correlation 0.70 with Q90V40_XSGAIN5_RANKQ90_MINUS_MED); Rank IC Y1-Y3 [-0.02, -0.0355, -0.0111]

== Your task (round 48) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N278: Short rank-space q80 against a long median works best on heavy-day returns; transfer it to heavy-gated weekly returns an (tried 3, accepted 0, rejections [('correlated', 2), ('too_complex', 1)])
   - 1 x mutate N437: The short q80 against a long median works on prior-vwap reference fields under the big-up gate, which is saturated; the  (tried 3, accepted 0, rejections [('correlated', 2), ('unstable', 1)])
   - 1 x mutate N275: Rank-space q90-minus-median transfers to multi-day stretch fields; the weakest step was formula size and repeats, so use (tried 3, accepted 0, rejections [('correlated', 2), ('repeat', 1)])
   - 1 x crossover N206 x N468: [The MAX effect survives only when normalised in rank space against the stock's own history] x [The rank-space MAX of gated excess moves normalised against own history works with relativ]
   - 1 x crossover N206 x N368: [The MAX effect survives only when normalised in rank space against the stock's own history] x [The rank-space MAX of gated excess gains normalised against own history works with volume ]
   - 1 x crossover N206 x N339: [The MAX effect survives only when normalised in rank space against the stock's own history] x [The rank-space MAX of heavy-volume excess gains at weekly-to-monthly horizons, normalised ]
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
