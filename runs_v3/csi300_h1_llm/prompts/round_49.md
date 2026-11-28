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

== Library: 243 factors (20 seed + 223 mined); most recent 60 shown ==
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
  HEAVY60_XSDD60_RANKMAX20_MINUS_M = (ts_max(rank(where((volume > ts_quantile(volume, 60, 0.9)), demean((close / ts_max(high, 60))), 0)), 20) - ts_median(rank((close / ts_max(high, 60))), 150))   Rank IC [-0.0218, -0.0267, -0.0238]
  ACTIVEUP_XSCV2_RANKMAX10_MINUS_M = (ts_max(rank(where(((volume > ts_median(volume, 20)) * (returns > 0.02)), demean((close / delay(vwap, 2))), 0)), 10) - ts_median(rank((close / delay(vwap, 2))), 150))   Rank IC [-0.0265, -0.0234, -0.0177]
  MEDBASE5_15X_XSGAIN4_RANKMAX20_M = (ts_max(rank(where((volume > (1.5 * ts_median(volume, 5))), demean(pct_change(close, 4)), 0)), 20) - ts_median(rank(pct_change(close, 4)), 120))   Rank IC [-0.0259, -0.0248, -0.0146]
  RANKQ80_10_HIGHBRK5_GAIN2_MINUS_ = (ts_quantile(rank(where((high > delay(ts_max(high, 5), 1)), pct_change(close, 2), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 2)), 150))   Rank IC [-0.0255, -0.0184, -0.0183]
  VOLPERSIST40 = ts_corr(volume, delay(volume, 1), 40)   Rank IC [-0.0281, -0.0268, -0.0047]
  RANKQ80_10_ABOVEPC_CPV_MINUS_MED = (ts_quantile(rank(where((low > delay(close, 1)), (close / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 1))), 150))   Rank IC [-0.0192, -0.025, -0.0082]
  RANKQ80_10_GAPGO_CPV_MINUS_MED15 = (ts_quantile(rank(where(((close > open) * (open > delay(close, 1))), (close / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 1))), 150))   Rank IC [-0.0174, -0.0179, -0.0129]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Idiosyncratic volatility share is a structural repeat of IVOL_DEMEAN20; the absolute idio-move shift collapses in Y2 (-0.0005) and idio-market correlation is weak (0.012). Idiosyncratic share adds nothing new. Drop.
  N462 (explore, parent R, round 47): Downside versus upside semi-volatility reveals asymmetric risk: stocks whose recent volatility comes mostly from down mo | tried 3, accepted 0, best |IC| 0.0135
      notes: Down/up semi-volatility ratio and down-square share are weak (<= 0.010); upside semi-vol ts_rank has a stable negative sign but fades in Y3 (0.0135). Only the upside part carries any signal, too weakly.
  N463 (explore, parent R, round 47): Persistent upper shadows (prices rejected at the session high) show supply overhead; stocks that repeatedly fail to hold | tried 3, accepted 0, best |IC| 0.0167
      notes: Upper-shadow fraction flips sign, the up-day range share is 0.93 with UPDOWN_VOL_SHARE20 and the shadow shift is weak (0.009). Upper shadows carry no new signal. Drop.
  N464 (explore, parent R, round 47): A stock's relative win rate (fraction of days it beats the cross-sectional average) measures consistent relative strengt | tried 3, accepted 2, best |IC| 0.0204
      notes: Relative win-rate 5-vs-60 shift and 10-day ts_rank were both accepted (~-0.02 all years); the 20-day level is a repeat. Relative win rate works only as a change versus own history; the sub-formula is now over-used.
  N465 (mutate, parent N278, round 47): The short q80 against a long median works on event-gated fields, but return fields under quantile volume gates collapse; | tried 3, accepted 0, best |IC| 0.0243
      notes: Median-2x high/prior-close flips in Y3, the active-3 gain-2 q80 is 0.72 with a relvol factor and median-2x vwap/prior-high just misses (0.0147). Volume-gated q80 fields remain saturated or unstable.
  N466 (mutate, parent N437, round 47): Prior-vwap fields are saturated under big-move gates while breakout references worked; rewrite the reference to moving-a | tried 3, accepted 1, best |IC| 0.0187
      notes: Upstreak-2 close/vwap3 q80 was accepted (weak Y3); sigma-2 MA20 reference is 0.80 with a relvol factor and big-up low/prior-high-20 is 0.96 with its close version. Moving-average references collapse; streak gates work.
  N467 (mutate, parent N275, round 47): Rank-space q90-minus-median works, but price-position fields collapse; rewrite the field to non-price risk and activity- | tried 3, accepted 0, best |IC| 0.0109
      notes: Vol-shift and volume-CV q90 fields are weak (0.011, 0.005) and the range shift is too complex. Non-price risk/activity fields under q90-minus-median lack signal.
  N468 (crossover, parent N206, round 47): The rank-space MAX of gated excess moves normalised against own history works with relative volume gates; combine short- | tried 3, accepted 3, best |IC| 0.0252
      notes: All three short-base relative-volume gates were accepted (base10 1.5x cv3, record-5 gain2, floor 3x gain7) with strong Y1-Y2. Short-base and floor-relative volume gates remain productive.
  N469 (crossover, parent N206, round 47): The rank-space MAX of heavy-volume excess moves at weekly-to-monthly horizons works, but gains fields are saturated; com | tried 3, accepted 1, best |IC| 0.0237
      notes: Heavy-80 sign-sum-20 was accepted (weak Y3); the 30-day gain under heavy-80 is 0.76 with a heavy-120 mean factor and the q85 MA10 field is too deep. Non-gain fields under mid-window heavy gates still work.
  N470 (crossover, parent N206, round 47): Own-history normalisation of heavy-activity gains works with sustained activity, but mean-ratio gates are saturated; use | tried 3, accepted 1, best |IC| 0.0249
      notes: Floor-activity 3v60 gain-7 accepted strongly (-0.029/-0.025/-0.021); off-low-5 field just misses (0.0148) and mean-7 under 5-day floor is 0.70 with a q90 factor. Floor (ts_min volume) gates work with gain fields.
  N471 (explore, parent R, round 48): A stock's co-movement with the index (beta and market correlation) and recent changes in it reflect how much its price i | tried 3, accepted 0, best |IC| 0.0141
  N472 (explore, parent R, round 48): Daily return autocorrelation measures whether a stock's price follows through or reverses day to day; a recent change in | tried 3, accepted 0, best |IC| 0.0069
  N473 (explore, parent R, round 48): The upper-tail shift worked on close-to-close returns; intraday excursions (how far the high reached above the prior clo | tried 3, accepted 0, best |IC| 0.0164
  N474 (explore, parent R, round 48): The shape and persistence of the volume series itself (skew, day-to-day persistence, and whether volume leads returns) s | tried 3, accepted 1, best |IC| 0.0199
  N475 (mutate, parent N278, round 48): The short rank-space q80 against a long median works, but volume gates collapse onto existing factors; replace the gate  | tried 3, accepted 1, best |IC| 0.0207
  N476 (mutate, parent N437, round 48): Prior-vwap reference fields are saturated under big-move gates; the weakest step is the gate, so replace big-move gates  | tried 3, accepted 2, best |IC| 0.0175
  N477 (mutate, parent N275, round 48): Rank-space q90-minus-median works, but price-position fields collapse and risk/activity fields are weak; rewrite the fie | tried 3, accepted 0, best |IC| 0.0256
  N478 (crossover, parent N206, round 48): Combine the rank-space MAX normalised against own history with short-base relative-volume gates, using new compact field | tried 3, accepted 1, best |IC| 0.0218
  N479 (crossover, parent N206, round 48): Combine rank-space MAX normalisation with volume gates defined by own-history standardisation (ts_rank, ts_zscore) or jo | tried 3, accepted 1, best |IC| 0.0243
  N480 (crossover, parent N206, round 48): Heavy-volume gains at weekly-to-monthly horizons are saturated; keep the mid-window heavy gate and the rank-space own-hi | tried 3, accepted 1, best |IC| 0.0241

UCB suggestions (node, score): N206 0.0935, N468 0.0906, N368 0.0900, N339 0.0895, N318 0.0893, N388 0.0889, N168 0.0871, N378 0.0858

== Over-used sub-formulas (rejected) ==
  (demean(returns) > 0)
  (high / delay(close, 1))
  (open / delay(close, 1))
  (returns - demean(returns))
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

== Ledger: 1440 candidates: weak 467, unstable 315, correlated 291, accepted 223, unoriginal 58, too_complex 25, empty 23, invalid 22, repeat 15, overused 1 ==

== Previous round (48) ==
  [N471] MKTBETA60 = (ts_cov(returns, (returns - demean(returns)), 60) / ((ts_std((returns - demean(returns)), 60) * ts_std((returns - demean(returns)), 60)) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0056, 0.0016, -0.0018]
  [N471] MKTCORR_SHIFT20_120 = (ts_corr(returns, (returns - demean(returns)), 20) - ts_corr(returns, (returns - demean(returns)), 120))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC Y1-Y3 [0.0212, 0.0072, 0.0139]
  [N471] UPMKT_BETA_SHARE60 = (ts_sum(where(((returns - demean(returns)) > 0), returns, 0), 60) / (ts_sum(abs(returns), 60) + 0.001))  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC Y1-Y3 [0.013, 0.0163, 0.0034]
  [N472] AUTOCORR1_60 = ts_corr(returns, delay(returns, 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0011, -0.0039, 0.0003]
  [N472] AUTOCORR1_SHIFT20_120 = (ts_corr(returns, delay(returns, 1), 20) - ts_corr(returns, delay(returns, 1), 120))  -> weak (mean |Rank IC| 0.0069 < 0.015); Rank IC Y1-Y3 [0.0078, 0.0103, 0.0026]
  [N472] XSAUTOCORR1_40 = ts_corr(demean(returns), delay(demean(returns), 1), 40)  -> weak (mean |Rank IC| 0.0040 < 0.015); Rank IC Y1-Y3 [-0.0073, -0.0038, -0.0009]
  [N473] HIGHEXC_TAIL_SHIFT20_120 = (ts_quantile((high / delay(close, 1)), 20, 0.9) - ts_quantile((high / delay(close, 1)), 120, 0.9))  -> correlated (rank correlation 0.80 with UPTAIL_SHIFT20_120); Rank IC Y1-Y3 [-0.0222, -0.0141, -0.013]
  [N473] INTRA_UPTAIL_SHIFT20_120 = (ts_quantile((close / open), 20, 0.9) - ts_quantile((close / open), 120, 0.9))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC Y1-Y3 [-0.0153, -0.0153, -0.0128]
  [N473] LOWEXC_TAIL_SHIFT20_120 = (ts_quantile((low / delay(close, 1)), 20, 0.1) - ts_quantile((low / delay(close, 1)), 120, 0.1))  -> weak (mean |Rank IC| 0.0049 < 0.015); Rank IC Y1-Y3 [0.0058, 0.0029, 0.0061]
  [N474] VOLSKEW20 = ts_skew(volume, 20)  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC Y1-Y3 [-0.0045, -0.0165, -0.0003]
  [N474] VOLPERSIST40 = ts_corr(volume, delay(volume, 1), 40)  -> accepted; Rank IC Y1-Y3 [-0.0281, -0.0268, -0.0047]
  [N474] VOLLEAD_RET_CORR20 = ts_corr(delay(volume, 1), returns, 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0081, 0.0118, -0.0043]
  [N475] RANKQ80_10_HIGHBRK5_GAIN2_MINUS_MED150 = (ts_quantile(rank(where((high > delay(ts_max(high, 5), 1)), pct_change(close, 2), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 2)), 150))  -> accepted; Rank IC Y1-Y3 [-0.0255, -0.0184, -0.0183]
  [N475] RANKQ80_10_GAPHOLD_RET_MINUS_MED150 = (ts_quantile(rank(where((low > delay(high, 1)), returns, 0)), 10, 0.8) - ts_median(rank(returns), 150))  -> correlated (rank correlation 0.83 with RANKQ90_HEAVY_MINUS_MED120); Rank IC Y1-Y3 [-0.0192, -0.0306, -0.0104]
  [N475] RANKQ80_10_CLOSEBRK20_CLV_MINUS_MED150 = (ts_quantile(rank(where((close > delay(ts_max(close, 20), 1)), ((close - low) / ((high - low) + 0.001)), 0.5)), 10, 0.8) - ts_median(rank(((close - low) / ((high - low) + 0.001))), 150))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0162, -0.015, 0.002]
  [N476] RANKQ80_10_RANGEEXP_CPV_MINUS_MED180 = (ts_quantile(rank(where(((high - low) > (1.5 * ts_mean((high - low), 20))), (close / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 1))), 180))  -> too_complex (size 31 / depth 9)
  [N476] RANKQ80_10_GAPGO_CPV_MINUS_MED150 = (ts_quantile(rank(where(((close > open) * (open > delay(close, 1))), (close / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 1))), 150))  -> accepted; Rank IC Y1-Y3 [-0.0174, -0.0179, -0.0129]
  [N476] RANKQ80_10_ABOVEPC_CPV_MINUS_MED150 = (ts_quantile(rank(where((low > delay(close, 1)), (close / delay(vwap, 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(vwap, 1))), 150))  -> accepted; Rank IC Y1-Y3 [-0.0192, -0.025, -0.0082]
  [N477] RANKQ90_STDRET20_MINUS_MED120 = (ts_quantile(rank((returns / (ts_std(returns, 20) + 0.001))), 20, 0.9) - ts_median(rank((returns / (ts_std(returns, 20) + 0.001))), 120))  -> correlated (rank correlation 0.75 with RANKQ90_20_MINUS_MED120); Rank IC Y1-Y3 [-0.0311, -0.0272, -0.0184]
  [N477] RANKQ90_PEAKAGE20_MINUS_MED120 = (ts_quantile(rank(ts_argmax(close, 20)), 20, 0.9) - ts_median(rank(ts_argmax(close, 20)), 120))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC Y1-Y3 [-0.0161, -0.0186, -0.0082]
  [N477] RANKQ90_SKEW20_MINUS_MED120 = (ts_quantile(rank(ts_skew(returns, 20)), 20, 0.9) - ts_median(rank(ts_skew(returns, 20)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0087, 0.0018, -0.0013]
  [N478] SHORTBASE3_2X_XSCO2_RANKMAX10_MINUS_MED150 = (ts_max(rank(where((volume > (2 * ts_mean(delay(volume, 1), 3))), demean((close / delay(open, 2))), 0)), 10) - ts_median(rank((close / delay(open, 2))), 150))  -> too_complex (size 29 / depth 9)
  [N478] MEDBASE5_15X_XSGAIN4_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((volume > (1.5 * ts_median(volume, 5))), demean(pct_change(close, 4)), 0)), 20) - ts_median(rank(pct_change(close, 4)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0259, -0.0248, -0.0146]
  [N478] VOLJUMP2X_XSHIGH5_RANKMAX10_MINUS_MED150 = (ts_max(rank(where((volume > (2 * delay(volume, 1))), demean((close / ts_max(high, 5))), 0)), 10) - ts_median(rank((close / ts_max(high, 5))), 150))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC Y1-Y3 [-0.0082, -0.0149, -0.0197]
  [N479] TSRANKV60_XSGAIN4_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((ts_rank(volume, 60) > 0.9), demean(pct_change(close, 4)), 0)), 20) - ts_median(rank(pct_change(close, 4)), 150))  -> correlated (rank correlation 0.72 with HEAVY_XSGAIN3_RANKMAX20_MINUS_ME); Rank IC Y1-Y3 [-0.0265, -0.0247, -0.0178]
  [N479] VOLZ2_XSGAIN6_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((ts_zscore(volume, 40) > 2), demean(pct_change(close, 6)), 0)), 20) - ts_median(rank(pct_change(close, 6)), 150))  -> correlated (rank correlation 0.73 with MEDHEAVY_XSGAIN10_RANKMAX20_MINU); Rank IC Y1-Y3 [-0.0278, -0.0295, -0.0157]
  [N479] ACTIVEUP_XSCV2_RANKMAX10_MINUS_MED150 = (ts_max(rank(where(((volume > ts_median(volume, 20)) * (returns > 0.02)), demean((close / delay(vwap, 2))), 0)), 10) - ts_median(rank((close / delay(vwap, 2))), 150))  -> accepted; Rank IC Y1-Y3 [-0.0265, -0.0234, -0.0177]
  [N480] HEAVY60_XSDD60_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((volume > ts_quantile(volume, 60, 0.9)), demean((close / ts_max(high, 60))), 0)), 20) - ts_median(rank((close / ts_max(high, 60))), 150))  -> accepted; Rank IC Y1-Y3 [-0.0218, -0.0267, -0.0238]
  [N480] HEAVY80_XSTREND20_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((volume > ts_quantile(volume, 80, 0.9)), demean((ts_slope(close, 20) / close)), 0)), 20) - ts_median(rank((ts_slope(close, 20) / close)), 150))  -> correlated (rank correlation 0.73 with HEAVY120_XSMEAN20_RANKMAX20_MINU); Rank IC Y1-Y3 [-0.0206, -0.0255, -0.0128]
  [N480] HEAVY60_XSUPTAIL20_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((volume > ts_quantile(volume, 60, 0.9)), demean(ts_quantile(returns, 20, 0.9)), 0)), 20) - ts_median(rank(ts_quantile(returns, 20, 0.9)), 150))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0168, -0.0171, 0.0015]

== Your task (round 49) ==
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
