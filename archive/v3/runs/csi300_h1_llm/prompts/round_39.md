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

== Library: 193 factors (20 seed + 173 mined); most recent 60 shown ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N341 (explore, parent R, round 35): Path efficiency (net move divided by total absolute daily moves) measures how smooth a trend is. Smooth, one-directional | tried 3, accepted 0, best |IC| 0.0127
      notes: Path efficiency is weak (signed 0.0127) or flips (absolute ts_rank, Y3 +0.003), and the rank-shift form is too deep. Trend smoothness carries no stable signal. Drop.
  N342 (explore, parent R, round 35): The balance of upside and downside semivariance shows whether a stock's volatility comes from up moves (lottery-like) or | tried 3, accepted 0, best |IC| 0.0090
      notes: Up/down semivariance balance is weak (0.008-0.009) or flips in Y3 in every form. Volatility asymmetry adds nothing. Drop.
  N343 (explore, parent R, round 35): When overnight gaps and the following intraday moves keep disagreeing, overnight (retail, news-driven) demand is being f | tried 3, accepted 0, best |IC| 0.0109
      notes: Overnight-versus-intraday disagreement is weak (rank gap 0.011, sign agreement 0.0035) and the correlation form flips. Drop.
  N344 (explore, parent R, round 35): How much a stock's daily cross-sectional rank swings (relative-performance dispersion) captures idiosyncratic noise and  | tried 3, accepted 0, best |IC| 0.0167
      notes: Rank-return dispersion is a duplicate or correlated (0.81-0.83) with the existing rank-std and IVOL term factors, even though the signal itself is decent. The field is already covered.
  N345 (mutate, parent N278, round 35): The short q80 against a long median works on event-gated returns, but heavy-gated weekly returns are correlated with exi | tried 3, accepted 1, best |IC| 0.0164
      notes: Big-up-day close/vwap q80 accepted (-0.014/-0.019/-0.016). The gap-up CLV gate flips, and the volume-drop gap field is weak in Y3. Return-threshold gates on close-location fields work.
  N346 (mutate, parent N275, round 35): Rank-space q90-minus-median transfers to stretch fields, but the stretch fields tried were repeats or collapsed onto ret | tried 3, accepted 0, best |IC| 0.0222
      notes: No new stretch field: up-day share is weak in Y3, efficiency q90 is too deep, and high/MA20 is 0.78 with the ts_rank close factor. Breakout-strength and range fields have not been tried in this form yet.
  N347 (mutate, parent N315, round 35): Heavy-gated fields are saturated under volume gates, and shallow volume alternatives failed. The weakest step is the gat | tried 3, accepted 1, best |IC| 0.0183
      notes: The 20-day new-high intraday q80 was accepted. Close-at-high is weak in Y3, and the big-up next-gap is 0.72 with the heavy-gap factor. New-high event gates work as volume-gate replacements.
  N348 (crossover, parent N206, round 35): The rank-space MAX of heavy-volume excess gains, normalised against the stock's own history, extends to the monthly hori | tried 3, accepted 1, best |IC| 0.0253
      notes: The 20-day q90-40 heavy excess-gain rank max was accepted. The spike 10-day minus q90 flips in Y3, and the spike 5-day max ts_rank is weak. The median baseline beats the q90 baseline.
  N349 (crossover, parent N206, round 35): Own-history normalisation of activity-gated gains works with ts_rank and q80. A z-score normaliser, and a q90-minus-q50  | tried 3, accepted 0, best |IC| 0.0148
      notes: The z-score and q90-minus-q50 self-normalisers just miss (0.0144-0.0148), and the active rank mean is weak. Median-based and ts_rank normalisers stay better than z-score.
  N350 (crossover, parent N206, round 35): Heavy-volume excess gains revert at weekly-to-monthly horizons. Accumulating them (sum of heavy-day excess returns) and  | tried 3, accepted 0, best |IC| 0.0245
      notes: Summing heavy excess returns is too deep or weak, and the 15-day heavy max is 0.74 with the 20-day factor. The MAX summary beats the SUM summary, and neighbouring horizons collapse.
  N351 (explore, parent R, round 36): Sudden spikes in price impact per unit of traded value (Amihud illiquidity shocks) relative to a stock's own history mar | tried 3, accepted 0, best |IC| 0.0140
      notes: Amihud illiquidity shocks are weak in every form (0.007-0.014); the 5/60 shift fades in Y3 (0.006). Price impact per traded value adds no stable signal. Drop.
  N352 (explore, parent R, round 36): How tightly a stock co-moves with the market (the cross-sectional mean return), and how it behaves on market down days,  | tried 3, accepted 0, best |IC| 0.0169
      notes: Market co-movement repeats MKT_CORR60 (0.89), the short/long shift is weak (0.014) and down-market performance is weak in Y2/Y3. Beta-like fields are covered. Drop.
  N353 (explore, parent R, round 36): Whether a stock's volatility comes from a single jump or from steady diffusion (the ratio of its largest move to typical | tried 3, accepted 0, best |IC| 0.0029
      notes: Jump ratio is structurally identical to IVOL_DEMEAN20, and rank skew and the jump-ratio ts_rank flip sign. Jump-versus-diffusion carries no new signal. Drop.
  N354 (explore, parent R, round 36): The gap between the volume-weighted and the equal-weighted average return shows whether recent moves were made on high-v | tried 3, accepted 0, best |IC| 0.0172
      notes: Volume-weighted minus equal-weighted return is weak (0.012) or flips; dollar-volume-weighted excess return is 0.75 with an existing factor. Drop.
  N355 (mutate, parent N278, round 36): The short q80 against a long median works on event-gated returns. Volume gates and weekly fields are saturated, so the w | tried 3, accepted 1, best |IC| 0.0241
      notes: The 60-day breakout gate on returns was accepted (-0.031/-0.027/-0.013). The 2-sigma gate is 0.83 with the gap-above-high factor and the top-decile range gate flips. Price-breakout gates remain productive.
  N356 (mutate, parent N275, round 36): Rank-space q90-minus-median transfers to stretch fields. The weakest step was choosing return-like or oversized fields,  | tried 3, accepted 1, best |IC| 0.0167
      notes: The 20-day breakout-strength q90 field was accepted (-0.018/-0.015/-0.017). The 5-day range and 60-day off-peak fields just miss (0.0125-0.0131). Breakout-strength works, range and drawdown fields are weak.
  N357 (mutate, parent N315, round 36): Heavy-gated fields are saturated under quantile volume gates. The weakest step is the gate, so use shallow own-history a | tried 3, accepted 0, best |IC| 0.0133
      notes: Own-history ts_rank and volume-acceleration gates fail: weak Y3 (0.001) or sign flips on range and CLV fields. Volume gates of any kind are exhausted for close-location fields.
  N358 (crossover, parent N206, round 36): The rank-space MAX of heavy-volume excess moves, normalised against own history, should extend from multi-day gains to n | tried 3, accepted 2, best |IC| 0.0270
      notes: Two accepted: heavy close/vwap excess rank max and the median-spike 10-day excess-gain rank max (-0.032/-0.033/-0.016). The 5-day peak field flips in Y3. Rank MAX of gated excess fields keeps working.
  N359 (crossover, parent N206, round 36): Own-history rank-space normalisation of activity-gated gains works at the 5-20 day horizons; extend it to the 15-day dol | tried 3, accepted 1, best |IC| 0.0184
      notes: The 10-day active off-low ts_rank q90 was accepted (weak Y3). The 15-day dollar-volume rank max is 0.71 with the 10-day factor and the 40-day horizon is weak. Horizons beyond 20 days fade.
  N360 (crossover, parent N206, round 36): Excess-return reversal at weekly-to-monthly horizons combines with the own-history rank-space MAX: the largest recent re | tried 3, accepted 0, best |IC| 0.0253
      notes: The q90 baseline just misses (0.0148), the relative-volume-weighted field is 0.87 with the dollar-volume-rise factor and the 40-day median-heavy gain is 0.72 with the 10-day one. Neighbouring horizons and weighted gates collapse.
  N361 (explore, parent R, round 37): Upper and lower candle shadows measure intraday rejection: long upper shadows show supply overwhelming buyers at highs,  | tried 3, accepted 0, best |IC| 0.0191
      notes: Shadow-share means flip sign (upper and lower), and the upper-shadow rank q90 repeats an existing factor (1.00). Candle-shadow rejection adds nothing new. Drop.
  N362 (explore, parent R, round 37): The instability of trading activity (volume uncertainty) reflects disagreement and attention shocks; stocks with erratic | tried 3, accepted 0, best |IC| 0.0219
      notes: Volume CV is 0.92 with DV_LOGSTD20, the log-volume std ts_rank is weak (0.010) and the dollar-volume rank std is a repeat. Volume instability is already covered. Drop.
  N363 (explore, parent R, round 37): Volume traded on days with almost no price change indicates absorption: large holders are distributing or accumulating w | tried 3, accepted 1, best |IC| 0.0166
      notes: Quiet-day volume share was accepted (+0.016/+0.010/+0.024, weak Y2). The quiet-heavy count flips and the quiet dollar-volume rank gap is weak (0.011). Absorption volume share is a rare positive-sign signal; worth extending.
  N364 (explore, parent R, round 37): The depth of the recent drawdown and the position within the medium-term range capture loss-aversion and anchoring: stoc | tried 3, accepted 0, best |IC| 0.0146
      notes: 60-day max drawdown just misses (0.0146), range position flips and the 120-day off-peak ts_rank is weak (0.010). Drawdown and anchoring fields are weak. Drop.
  N365 (mutate, parent N278, round 37): The short q80 against a long median works on event-gated returns; volume gates are saturated and upside price-event gate | tried 3, accepted 0, best |IC| 0.0206
      notes: Downside and unfilled-gap gates on returns are all 0.77-0.89 with the gap-above-high factor: with the returns field, the gate shape barely matters. The field, not the gate, must change.
  N366 (mutate, parent N275, round 37): Rank-space q90-minus-median transfers to stretch fields; the weakest step was choosing return-like or range fields, so u | tried 3, accepted 0, best |IC| 0.0121
      notes: High/close, open/low and volatility-burst fields are weak (0.010-0.012) under q90-minus-median. Range-shape and volatility stretch fields do not work in this form.
  N367 (mutate, parent N315, round 37): Volume gates are exhausted for heavy-day fields; new-high event gates worked, so use other price-event gates (new lows,  | tried 3, accepted 0, best |IC| 0.0102
      notes: New-low intraday hits the over-used rank(close/open), big-down close/vwap flips and new-high60 close/vwap is weak in Y3. Downside price-event gates on close-location fields fail.
  N368 (crossover, parent N206, round 37): The rank-space MAX of gated excess gains normalised against own history works with volume gates; replacing the volume ga | tried 3, accepted 3, best |IC| 0.0246
      notes: All three accepted: new-high 5-day, big-up 10-day (stable -0.025 all years) and gap-above 5-day excess-gain rank max. Non-volume price-event gates work well in the rank-max form.
  N369 (crossover, parent N206, round 37): Own-history rank-space normalisation of heavy-activity weekly gains works; using a record-volume or short volume-acceler | tried 3, accepted 2, best |IC| 0.0278
      notes: Record-volume 5-day and heavy 5-day intraday rank max accepted; the short volume-acceleration gate is 0.77 with the q90-40 5-day factor. Record-volume gates are a new productive gate.
  N370 (crossover, parent N206, round 37): Excess-return reversal at weekly-to-monthly horizons combines with own-history rank-space extremes; the downside tail (h | tried 3, accepted 0, best |IC| 0.0248
      notes: The downside rank min is weak (0.012), the vwap-change field is 0.78 with the 20-day factor and the 15-day ts_rank form is weak. The downside tail and the vwap field add nothing.
  N371 (explore, parent R, round 38): Attention concentration: when a stock's recent volume is concentrated in one or a few days rather than spread evenly, th | tried 3, accepted 1, best |IC| 0.0166
  N372 (explore, parent R, round 38): The recency of price and volume extremes (how many days since the high, the low, or the volume peak) captures anchoring: | tried 3, accepted 0, best |IC| 0.0148
  N373 (explore, parent R, round 38): Serial correlation of daily returns: stocks whose returns keep reversing day to day (negative autocorrelation) are domin | tried 3, accepted 0, best |IC| 0.0106
  N374 (explore, parent N363, round 38): Absorption extends beyond flat-return days: volume traded on narrow-range days, and how stocks move on their quietest-vo | tried 3, accepted 0, best |IC| 0.0143
  N375 (mutate, parent N278, round 38): Short rank-space q80 against a long median works on event-gated fields, but with the returns field every gate collapses  | tried 3, accepted 0, best |IC| 0.0193
  N376 (mutate, parent N275, round 38): Rank-space q90-minus-median works on stretch fields, but the price-stretch fields tried were repeats, too large or colla | tried 3, accepted 0, best |IC| 0.0195
  N377 (mutate, parent N315, round 38): Volume gates are exhausted for heavy-day fields and new-high/big-up gates work; the weakest step is now the field, so ga | tried 3, accepted 1, best |IC| 0.0161
  N378 (crossover, parent N206, round 38): The rank-space MAX of excess gains gated by non-volume price events, normalised against own history, extends to the 60-d | tried 3, accepted 3, best |IC| 0.0204
  N379 (crossover, parent N206, round 38): The rank-space MAX of heavy-volume excess moves normalised against own history works at weekly-to-monthly horizons; repl | tried 3, accepted 1, best |IC| 0.0253
  N380 (crossover, parent N206, round 38): Own-history ts_rank normalisation of the rank-space MAX or q90 of event-gated weekly gains works with heavy-activity gat | tried 3, accepted 2, best |IC| 0.0186

UCB suggestions (node, score): N206 0.0934, N368 0.0899, N339 0.0894, N318 0.0892, N168 0.0870, N378 0.0857, N218 0.0748, N229 0.0736

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  (1.5 * ts_median(volume, 60))
  (demean(returns) > 0)
  (high - max(open, close))
  (open - delay(close, 1))
  (open / delay(close, 1))
  (returns - demean(returns))
  (volume > ts_quantile(volume, 60, 0.8))
  log((high / low))
  rank((close / open))
  rank((high / low))
  rank(pct_change(close, 10))
  rank(pct_change(close, 5))
  ts_median(rank(returns), 180)
  ts_quantile(volume, 60, 0.8)

== Ledger: 1140 candidates: weak 375, unstable 254, correlated 220, accepted 173, unoriginal 53, empty 22, invalid 15, too_complex 15, repeat 12, overused 1 ==

== Previous round (38) ==
  [N371] VOLCONC_MAXSHARE20 = (ts_max(volume, 20) / (ts_sum(volume, 20) + 1))  -> repeat (already tested in an earlier round); Rank IC Y1-Y3 [-0.0191, -0.0229, -0.0043]
  [N371] TSRANK_VOLCONC20_120 = ts_rank((ts_max(volume, 20) / (ts_sum(volume, 20) + 1)), 120)  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC Y1-Y3 [-0.0097, -0.0107, -0.004]
  [N371] DVCONC_TOPDECILE_SHARE60 = (ts_sum(where((dollar_volume > ts_quantile(dollar_volume, 60, 0.9)), dollar_volume, 0), 60) / (ts_sum(dollar_volume, 60) + 1))  -> accepted; Rank IC Y1-Y3 [-0.0168, -0.0231, -0.01]
  [N372] ARGMAX_CLOSE60 = ts_argmax(close, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0126, 0.0022, -0.0159]
  [N372] ARGMIN_MINUS_ARGMAX120 = (ts_argmin(close, 120) - ts_argmax(close, 120))  -> weak (mean |Rank IC| 0.0077 < 0.015); Rank IC Y1-Y3 [-0.0028, -0.0179, -0.0024]
  [N372] ARGMAX_VOL40 = ts_argmax(volume, 40)  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC Y1-Y3 [-0.012, -0.0179, -0.0144]
  [N373] RET_AUTOCORR60 = ts_corr(returns, delay(returns, 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0011, -0.0039, 0.0003]
  [N373] XSRET_AUTOCORR120 = ts_corr(demean(returns), delay(demean(returns), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0044, -0.0087, 0.0035]
  [N373] ABSXSRET_AUTOCORR60 = ts_corr(abs(demean(returns)), delay(abs(demean(returns)), 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0131, -0.0217, 0.0031]
  [N374] NARROWRANGE_VOL_SHARE20 = (ts_sum(where(((high / low) < 1.02), volume, 0), 20) / (ts_sum(volume, 20) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0143, -0.0007, 0.0293]
  [N374] TSRANK_QUIETVOL_SHARE20_120 = ts_rank((ts_sum(where((abs(returns) < 0.01), volume, 0), 20) / (ts_sum(volume, 20) + 1)), 120)  -> unoriginal (structural similarity 1.00 with QUIETVOL_SHARE20)
  [N374] LOWVOLDAY_XSRET_MEAN20 = ts_mean(where((volume < ts_quantile(volume, 60, 0.3)), demean(returns), 0), 20)  -> weak (mean |Rank IC| 0.0074 < 0.015); Rank IC Y1-Y3 [-0.0072, -0.0056, -0.0094]
  [N375] RANKQ80_10_BREAKOUT60_CLV_MINUS_MED180 = (ts_quantile(rank(where((high > delay(ts_max(high, 60), 1)), ((close - low) / ((high - low) + (0.001 * close))), 0.5)), 10, 0.8) - ts_median(rank(((close - low) / ((high - low) + (0.001 * close)))), 180))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0089, -0.0179, 0.0035]
  [N375] RANKQ80_10_NEWHIGH20_GAIN3_MINUS_MED180 = (ts_quantile(rank(where((close >= ts_max(close, 20)), pct_change(close, 3), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 3)), 180))  -> correlated (rank correlation 0.73 with RANKQ80_10_NEWHIGH20_INTRA_MINUS); Rank IC Y1-Y3 [-0.0258, -0.0242, -0.008]
  [N375] RANKQ80_10_GAPABOVE_RELVOL_MINUS_MED180 = (ts_quantile(rank(where((open > delay(high, 1)), (volume / ts_mean(volume, 20)), 1)), 10, 0.8) - ts_median(rank((volume / ts_mean(volume, 20))), 180))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0049, -0.0168, 0.0074]
  [N376] RANKQ90_ZCLOSE20_MINUS_MED120 = (ts_quantile(rank(ts_zscore(close, 20)), 20, 0.9) - ts_median(rank(ts_zscore(close, 20)), 120))  -> correlated (rank correlation 0.92 with RANKQ90_TSRANKCLOSE20_MINUS_MED1); Rank IC Y1-Y3 [-0.0234, -0.0235, -0.0115]
  [N376] RANKQ90_TSRANKVOL20_MINUS_MED120 = (ts_quantile(rank(ts_rank(volume, 20)), 20, 0.9) - ts_median(rank(ts_rank(volume, 20)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0169, -0.0152, 0.0051]
  [N376] RANKQ90_PVCORR10_MINUS_MED120 = (ts_quantile(rank(ts_corr(close, volume, 10)), 20, 0.9) - ts_median(rank(ts_corr(close, volume, 10)), 120))  -> weak (mean |Rank IC| 0.0068 < 0.015); Rank IC Y1-Y3 [-0.0077, -0.0014, -0.0114]
  [N377] RANKQ80_10_NEWHIGH20_LOGRANGE_MINUS_MED180 = (ts_quantile(rank(where((close >= ts_max(close, 20)), log((high / low)), 0)), 10, 0.8) - ts_median(rank(log((high / low))), 180))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0093, -0.0104, 0.0161]
  [N377] RANKQ80_10_NEWHIGH20_CLOSEPRIORHIGH_MINUS_MED180 = (ts_quantile(rank(where((close >= ts_max(close, 20)), (close / delay(high, 1)), 1)), 10, 0.8) - ts_median(rank((close / delay(high, 1))), 180))  -> accepted; Rank IC Y1-Y3 [-0.0189, -0.0077, -0.0216]
  [N377] RANKQ80_10_BIGUP_RELVOL_MINUS_MED180 = (ts_quantile(rank(where((returns > 0.03), (volume / ts_mean(volume, 60)), 1)), 10, 0.8) - ts_median(rank((volume / ts_mean(volume, 60))), 180))  -> weak (mean |Rank IC| 0.0124 < 0.015); Rank IC Y1-Y3 [-0.0131, -0.017, -0.0071]
  [N378] BREAKOUT60_XSGAIN10_RANKMAX20_MINUS_MED200 = (ts_max(rank(where((high > delay(ts_max(high, 60), 1)), demean(pct_change(close, 10)), 0)), 20) - ts_median(rank(pct_change(close, 10)), 200))  -> accepted; Rank IC Y1-Y3 [-0.0253, -0.0157, -0.0203]
  [N378] UPSTREAK3_XSGAIN3_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((ts_min(returns, 3) > 0), demean(pct_change(close, 3)), 0)), 20) - ts_median(rank(pct_change(close, 3)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0132, -0.0218, -0.0118]
  [N378] SIGMA2_XSGAIN5_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((returns > (2 * ts_std(returns, 60))), demean(pct_change(close, 5)), 0)), 20) - ts_median(rank(ts_mean(returns, 5)), 150))  -> accepted; Rank IC Y1-Y3 [-0.0186, -0.0224, -0.0167]
  [N379] HEAVY_XSMADEV20_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean((close / ts_mean(close, 20))), 0)), 20) - ts_median(rank((close / ts_mean(close, 20))), 120))  -> correlated (rank correlation 0.85 with Q90V40_XSGAIN20_RANKMAX20_MINUS_); Rank IC Y1-Y3 [-0.0261, -0.0329, -0.0169]
  [N379] HEAVY_XSOFFLOW10_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean((close / ts_min(low, 10))), 0)), 20) - ts_median(rank((close / ts_min(low, 10))), 120))  -> accepted; Rank IC Y1-Y3 [-0.018, -0.0297, -0.0037]
  [N379] MEDHEAVY_XSUPPATH10_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((volume > (2 * ts_median(volume, 40))), demean(ts_sum(max(returns, 0), 10)), 0)), 20) - ts_median(rank(ts_sum(max(returns, 0), 10)), 150))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0231, -0.0286, 0.0002]
  [N380] TSRANK_RECORDVOL_XSGAIN5_RANKMAX20_120 = ts_rank(ts_max(rank(where((volume > ts_max(delay(volume, 1), 20)), demean(pct_change(close, 5)), 0)), 20), 120)  -> accepted; Rank IC Y1-Y3 [-0.0287, -0.0169, -0.0103]
  [N380] TSRANK_NEWHIGH20_XSGAIN5_RANKMAX20_120 = ts_rank(ts_max(rank(where((close >= ts_max(close, 20)), demean(pct_change(close, 5)), 0)), 20), 120)  -> correlated (rank correlation 0.73 with NEWHIGH20_XSGAIN5_RANKMAX20_MINU); Rank IC Y1-Y3 [-0.0275, -0.012, -0.0137]
  [N380] TSRANK_BIGUP_XSGAIN10_RANKQ90_120 = ts_rank(ts_quantile(rank(where((returns > 0.03), demean(pct_change(close, 10)), 0)), 10, 0.9), 120)  -> accepted; Rank IC Y1-Y3 [-0.0249, -0.0193, -0.0038]

== Your task (round 39) ==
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
