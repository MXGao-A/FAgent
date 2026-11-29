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

== Library: 174 factors (20 seed + 154 mined); most recent 60 shown ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N311 (explore, parent R, round 32): Returns earned on unusually quiet (low-volume) days carry little news and come from slow, uninformed drift; they behave  | tried 3, accepted 0, best |IC| 0.0128
      notes: Quiet-day returns carry no stable signal: the cross-sectional sum flips, the quiet rank mean is consistently negative but weak (0.0128), and the quiet-minus-all difference is near zero outside Y3. Drop.
  N312 (explore, parent R, round 32): Serial dependence of a stock's relative performance (rank-space autocorrelation, and whether intraday moves carry into t | tried 3, accepted 0, best |IC| 0.0028
      notes: Rank-space serial dependence is empty: daily and 5-day rank autocorrelation and intraday-to-next-gap correlation all sit near zero and flip sign. Drop.
  N313 (explore, parent R, round 32): Long lower shadows (buyers stepping in at intraday lows) mark support demand. Their recent upper tail against the stock' | tried 3, accepted 0, best |IC| 0.0000
      notes: All lower-shadow forms are structural duplicates of KLOW (similarity 1.00); the shadow field can't be reused under any normaliser. Drop.
  N314 (explore, parent R, round 32): The lower tail of a stock's recent daily rank distribution (its worst relative days) against its own long-run median cap | tried 3, accepted 0, best |IC| 0.0084
      notes: The lower tail of the rank distribution does not revert: q10-minus-median forms flip sign across years for 1-day, low-dip and 5-day fields. Only the upper tail carries signal.
  N315 (mutate, parent N278, round 32): The short q80 against a long median works on heavy-day fields, but heavy-gated return fields are saturated. The weakest  | tried 3, accepted 0, best |IC| 0.0279
      notes: Heavy-gated vwap change is strong but 0.83 with the heavy-return q80 factor; heavy low-dip flips and the light-day gate is weak. Changing the field under the 60-day heavy gate stays saturated, so change the gate definition.
  N316 (mutate, parent N275, round 32): Rank-space q90-minus-median works on stretch fields, but 5-day-like fields collapse onto the 5-day factor. The weakest s | tried 3, accepted 1, best |IC| 0.0250
      notes: Close-to-60-day-mean q90 accepted (-0.017/-0.016/-0.021); 3-day vwap change is 0.86 with the 5-day factor and the 20-day z-score q80 is 0.71 with the 5-day ts_rank factor.
  N317 (mutate, parent N284, round 32): Down-day recovery carries signal only relative to up-day behaviour, and the own-sign condition is unstable. The weakest  | tried 3, accepted 0, best |IC| 0.0159
      notes: Down-day recovery stays unstable or weak with rank conditioning, laggard-day conditioning and ts_rank normalisation (best 0.0134). Branch exhausted.
  N318 (crossover, parent N206, round 32): Rank-space own-history normalisation of heavy-activity gains works at the weekly horizon. Extend it to 10-day gains unde | tried 3, accepted 3, best |IC| 0.0239
      notes: All three accepted: 10-day active-gain ts_rank, 10-day active-gain q80 vs 180-day median and heavy 3-day excess-gain rank max. Own-history normalisation of activity-gated gains extends well across horizons and summary statistics.
  N319 (crossover, parent N206, round 32): Joint rank fields (move rank times abnormal-activity rank) work with rank-space upper-tail normalisation. Build them fro | tried 3, accepted 1, best |IC| 0.0222
      notes: The close/vwap times volume ts_rank joint field was accepted; the gap joint is weak (0.0138) and the 10-day dollar-volume joint with a 40-day q90 window is weak (0.0106). Short-horizon joint fields work better.
  N320 (crossover, parent N206, round 32): The ts_rank own-history normaliser and the short q80 form work on single-day fields. Apply them to the accepted multi-da | tried 3, accepted 0, best |IC| 0.0173
      notes: Re-normalising accepted multi-day fields fails: overnight and close/vwap 5-day ts_rank are weak (0.0105, 0.0143), and the 5-day intraday q80 is 0.75 with the 5-day ts_rank factor.
  N321 (explore, parent R, round 33): The distance between the current price and the volume-weighted average cost of recent holders (cost basis) measures unre | tried 3, accepted 1, best |IC| 0.0195
      notes: Cost-basis deviation works only with own-history ts_rank over 60/120 days (accepted, -0.024/-0.016/-0.019). The 20-day cross-sectional rank is 0.96 with XS_REV20_DECAY, and the short/long cost-basis shift flips.
  N322 (explore, parent R, round 33): The contemporaneous correlation between price level or moves and volume shows whether volume confirms prices; prices tha | tried 3, accepted 0, best |IC| 0.0127
      notes: Price-volume confirmation correlations are weak (0.012-0.013) and fade in Y3. The absolute-return/volume correlation flips. Drop.
  N323 (explore, parent R, round 33): How recently a stock made its window high versus its window low (Aroon timing) captures trend age separately from trend  | tried 3, accepted 0, best |IC| 0.0077
      notes: Aroon-style timing of highs and lows is unstable or empty (best 0.008). Trend age carries no stable signal. Drop.
  N324 (explore, parent R, round 33): Breakouts above the prior day's high or below its low are visible technical events; stocks that keep closing above the p | tried 3, accepted 0, best |IC| 0.0125
      notes: Breakout frequency and range compression are weak (0.012-0.013). The breakout-strength rank mean flips, but the same field passes in q90-minus-median form, so the normaliser matters more than the field.
  N325 (mutate, parent N278, round 33): Short rank-space q80 against a long median works on heavy-day returns, but the quantile-based heavy gates are saturated; | tried 3, accepted 1, best |IC| 0.0237
      notes: Volume-jump gates work only with a 2-day return field (accepted, weak Y3). Volume-jump and ts_rank-volume gates on 1-day returns land at 0.74 with the existing heavy-return factors.
  N326 (mutate, parent N275, round 33): Rank-space q90-minus-median works on stretch fields, but return-like fields collapse onto existing factors; the weakest  | tried 3, accepted 1, best |IC| 0.0216
      notes: Close above the prior high in q90 form was accepted. Relative volume and low-hold flip in Y3. Price-stretch fields work, activity fields do not.
  N327 (mutate, parent N315, round 33): Heavy-gated fields are saturated under the 60-day quantile gate; the weakest step is the gate, so define heavy days cros | tried 3, accepted 0, best |IC| 0.0145
      notes: Cross-sectional heavy gates exceeded the depth limit (depth 9), and the 40-day q90 gate on close/vwap is weak (0.0145, Y3 near zero). Gates need to be shallower.
  N328 (crossover, parent N206, round 33): Own-history rank-space normalisation of activity-gated gains works at the 5- and 10-day horizons; extend it to 3-day and | tried 3, accepted 1, best |IC| 0.0215
      notes: The 20-day dollar-volume active-gain q80 was accepted. The 3-day horizon is weak (0.014), and the 5-day active rank max is 0.75 with the heavy 3-day rank max. The 10-20 day horizons are the productive range.
  N329 (crossover, parent N206, round 33): The MAX effect, normalised in rank space against the stock's own history, combined with the reversal of heavy-volume wee | tried 3, accepted 2, best |IC| 0.0246
      notes: Two accepted: the q90-40 heavy 5-day excess gain and the relative-volume 10-day excess gain (both have weak Y3). The ts_rank-volume gate rank max is 0.72 with the heavy q80 factor.
  N330 (crossover, parent N206, round 33): Rank-space upper-tail normalisation combined with joint rank fields (move rank times activity rank) at horizons and with | tried 3, accepted 1, best |IC| 0.0221
      notes: The 3-day joint field was accepted. The peak joint and 10-day joint ts_rank forms are 0.76 with existing ts_rank q90 factors, so joint fields at new horizons still collapse onto their field's existing factor.
  N331 (explore, parent R, round 34): The share of recent volume traded on up days (an order-flow imbalance proxy) measures one-sided buying pressure that has | tried 3, accepted 0, best |IC| 0.0154
      notes: Up-volume share is a duplicate of UPDOWN_VOL_SHARE20 (1.00), the rank-gated share is empty, and the 10/120 shift is weak (0.011). Order-flow imbalance from volume share adds nothing. Drop.
  N332 (explore, parent R, round 34): How consistently a stock beats the market (win rate), as distinct from how much it gains, separates steady outperformers | tried 3, accepted 0, best |IC| 0.0103
      notes: Win-rate fields built from rank(returns) > 0.5 come out empty (constant), and win rate minus mean rank is weak (0.010). Consistency of beating the market carries no stable signal here. Drop.
  N333 (explore, parent R, round 34): How much of the daily range lies above the open, and whether upside excursions are kept by the close, reveals intraday b | tried 3, accepted 0, best |IC| 0.0101
      notes: Upside excursion share flips sign in Y2, the rank shift is weak (0.010), and the excursion-kept correlation is near zero. Intraday buying-pressure geometry is empty. Drop.
  N334 (explore, parent R, round 34): Persistence of trading activity (day-to-day autocorrelation of volume, liquidity rank and range) separates sustained int | tried 3, accepted 1, best |IC| 0.0173
      notes: Dollar-volume rank autocorrelation was accepted (-0.019/-0.021/-0.008, weak Y3). Raw volume autocorrelation repeats an existing factor and range autocorrelation fades in Y3 (0.013).
  N335 (mutate, parent N278, round 34): Short rank-space q80 against a long median works on event-gated returns, but volume gates are saturated; replace the vol | tried 3, accepted 2, best |IC| 0.0205
      notes: Non-volume event gates work: gap-above-prior-high and volume-drop gates both accepted under q80-10 minus med180. The narrow-range gate flips. Price-event gates are a productive replacement for saturated volume gates.
  N336 (mutate, parent N275, round 34): Rank-space q90-minus-median works on stretch fields, but the stretch fields tried so far were too large or repeats; use  | tried 3, accepted 0, best |IC| 0.0260
      notes: No new stretch field: off-low and slope fields were already tested, and the EMA deviation is 0.85 with the 5-day q90 factor. Smoothed price-deviation fields collapse onto return fields.
  N337 (mutate, parent N315, round 34): Heavy-gated fields are saturated under quantile volume gates; the weakest step is the gate, so use shallow alternative g | tried 3, accepted 0, best |IC| 0.0207
      notes: Shallow alternative gates fail: the dollar-volume-top gate flips, the record-volume gate just misses (0.0148), and the spike-gated vwap change is 0.74 with the volume-jump factor.
  N338 (crossover, parent N206, round 34): Normalise the MAX of activity-gated gains in rank space against the stock's own history: the largest relative gain made  | tried 3, accepted 2, best |IC| 0.0242
      notes: Two accepted (10-day active rank max minus med120, dollar-volume-active intraday ts_rank). The 5-day active 1-day-return max ts_rank is weak (0.013). Multi-day gain fields beat 1-day fields under activity gates.
  N339 (crossover, parent N206, round 34): The rank-space MAX of heavy-volume excess gains at weekly-to-monthly horizons, normalised against the stock's own histor | tried 3, accepted 3, best |IC| 0.0241
      notes: All three accepted: spike-gated 5-day excess gain rank max, heavy excess-return max ts_rank, and dollar-volume-rise 10-day excess gain rank max. Rank-space MAX of gated excess gains keeps producing, though Y3 is often weak.
  N340 (crossover, parent N206, round 34): Compare the recent MAX of rank fields (daily returns, weekly joint gain-activity, heavy 10-day gains) with their long-ru | tried 3, accepted 2, best |IC| 0.0189
      notes: Two accepted (10-day rank max minus 120-day q90, weekly joint rank max minus med180). The spike 10-day ts_rank form was invalid because its look-back was 280 days; keep nested windows within 252.
  N341 (explore, parent R, round 35): Path efficiency (net move divided by total absolute daily moves) measures how smooth a trend is. Smooth, one-directional | tried 3, accepted 0, best |IC| 0.0127
  N342 (explore, parent R, round 35): The balance of upside and downside semivariance shows whether a stock's volatility comes from up moves (lottery-like) or | tried 3, accepted 0, best |IC| 0.0090
  N343 (explore, parent R, round 35): When overnight gaps and the following intraday moves keep disagreeing, overnight (retail, news-driven) demand is being f | tried 3, accepted 0, best |IC| 0.0109
  N344 (explore, parent R, round 35): How much a stock's daily cross-sectional rank swings (relative-performance dispersion) captures idiosyncratic noise and  | tried 3, accepted 0, best |IC| 0.0167
  N345 (mutate, parent N278, round 35): The short q80 against a long median works on event-gated returns, but heavy-gated weekly returns are correlated with exi | tried 3, accepted 1, best |IC| 0.0164
  N346 (mutate, parent N275, round 35): Rank-space q90-minus-median transfers to stretch fields, but the stretch fields tried were repeats or collapsed onto ret | tried 3, accepted 0, best |IC| 0.0222
  N347 (mutate, parent N315, round 35): Heavy-gated fields are saturated under volume gates, and shallow volume alternatives failed. The weakest step is the gat | tried 3, accepted 1, best |IC| 0.0183
  N348 (crossover, parent N206, round 35): The rank-space MAX of heavy-volume excess gains, normalised against the stock's own history, extends to the monthly hori | tried 3, accepted 1, best |IC| 0.0253
  N349 (crossover, parent N206, round 35): Own-history normalisation of activity-gated gains works with ts_rank and q80. A z-score normaliser, and a q90-minus-q50  | tried 3, accepted 0, best |IC| 0.0148
  N350 (crossover, parent N206, round 35): Heavy-volume excess gains revert at weekly-to-monthly horizons. Accumulating them (sum of heavy-day excess returns) and  | tried 3, accepted 0, best |IC| 0.0245

UCB suggestions (node, score): N206 0.0934, N339 0.0893, N318 0.0892, N168 0.0870, N218 0.0748, N229 0.0736, N279 0.0706, N138 0.0700

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  (1.5 * ts_median(volume, 60))
  (2 * ts_mean(volume, 20))
  (demean(returns) > 0)
  (high - max(open, close))
  (high / delay(close, 1))
  (open - delay(close, 1))
  (open / delay(close, 1))
  (volume > (2 * ts_mean(volume, 20)))
  (volume > ts_quantile(volume, 120, 0.8))
  (volume > ts_quantile(volume, 60, 0.8))
  clip(demean(returns), 0, 1)
  rank((close / open))
  ts_quantile(volume, 120, 0.8)
  ts_quantile(volume, 60, 0.8)

== Ledger: 1050 candidates: weak 348, unstable 232, correlated 203, accepted 154, unoriginal 51, empty 22, invalid 15, too_complex 15, repeat 10 ==

== Previous round (35) ==
  [N341] SIGNED_EFFICIENCY20 = (delta(close, 20) / (ts_sum(abs(delta(close, 1)), 20) + (0.001 * close)))  -> weak (mean |Rank IC| 0.0127 < 0.015); Rank IC Y1-Y3 [-0.0207, -0.0055, -0.012]
  [N341] EFFICIENCY10_RANK_SHIFT_120 = (rank((delta(close, 10) / (ts_sum(abs(delta(close, 1)), 10) + (0.001 * close)))) - ts_mean(rank((delta(close, 10) / (ts_sum(abs(delta(close, 1)), 10) + (0.001 * close)))), 120))  -> too_complex (size 33 / depth 9)
  [N341] ABS_EFFICIENCY20_TSRANK120 = ts_rank((abs(delta(close, 20)) / (ts_sum(abs(delta(close, 1)), 20) + (0.001 * close))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0146, -0.0106, 0.0028]
  [N342] SEMIVAR_RATIO20 = (ts_sum(signed_power(max(returns, 0), 2), 20) / (ts_sum(signed_power(min(returns, 0), 2), 20) + 0.0001))  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC Y1-Y3 [0.0146, 0.0049, 0.0076]
  [N342] SEMIVAR_IMBAL40 = ((ts_std(max(returns, 0), 40) - ts_std(min(returns, 0), 40)) / (ts_std(returns, 40) + 0.0001))  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC Y1-Y3 [-0.0035, -0.009, -0.0125]
  [N342] SEMIVAR_SHARE20_TSRANK120 = ts_rank((ts_sum(signed_power(max(returns, 0), 2), 20) / (ts_sum(signed_power(returns, 2), 20) + 0.0001)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0059, 0.0043, -0.0091]
  [N343] OVN_INTRA_RANKGAP20 = ts_mean((rank(((open - delay(close, 1)) / delay(close, 1))) - rank((close / open))), 20)  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC Y1-Y3 [0.0163, 0.0074, 0.009]
  [N343] OVN_INTRA_CORR40 = ts_corr(rank(((open - delay(close, 1)) / delay(close, 1))), rank((close / open)), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0061, -0.0039, 0.0004]
  [N343] OVN_INTRA_DISAGREE_SHIFT10_120 = (ts_mean((sign((open - delay(close, 1))) * sign((open - close))), 10) - ts_mean((sign((open - delay(close, 1))) * sign((open - close))), 120))  -> weak (mean |Rank IC| 0.0035 < 0.015); Rank IC Y1-Y3 [-0.0015, -0.0078, -0.0011]
  [N344] RANKRET_STD20 = ts_std(rank(returns), 20)  -> unoriginal (structural similarity 1.00 with RANKSTD20_MINUS_120)
  [N344] RANKRET_STD_SHIFT10_120 = (ts_std(rank(returns), 10) - ts_std(rank(returns), 120))  -> correlated (rank correlation 0.81 with IVOL_TERM_RATIO10_120); Rank IC Y1-Y3 [-0.024, -0.011, -0.015]
  [N344] RANKINTRA_STD20_TSRANK120 = ts_rank(ts_std(rank((close / open)), 20), 120)  -> correlated (rank correlation 0.83 with RANKSTD20_MINUS_120); Rank IC Y1-Y3 [-0.0205, -0.0108, -0.0182]
  [N345] RANKQ80_10_GAPUP_CLV_MINUS_MED180 = (ts_quantile(rank(where((open > delay(high, 1)), ((close - low) / ((high - low) + (0.001 * close))), 0.5)), 10, 0.8) - ts_median(rank(((close - low) / ((high - low) + (0.001 * close)))), 180))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0043, -0.0182, 0.0018]
  [N345] RANKQ80_10_BIGUP_CV_MINUS_MED180 = (ts_quantile(rank(where((returns > 0.03), (close / vwap), 1)), 10, 0.8) - ts_median(rank((close / vwap)), 180))  -> accepted; Rank IC Y1-Y3 [-0.0136, -0.0193, -0.0162]
  [N345] RANKQ80_10_VOLDROP_GAP_MINUS_MED180 = (ts_quantile(rank(where((volume < (0.7 * delay(volume, 1))), ((open - delay(close, 1)) / delay(close, 1)), 0)), 10, 0.8) - ts_median(rank(((open - delay(close, 1)) / delay(close, 1))), 180))  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC Y1-Y3 [-0.0183, -0.0194, -0.0038]
  [N346] RANKQ90_UPDAYS10_MINUS_MED120 = (ts_quantile(rank(ts_mean((returns > 0), 10)), 20, 0.9) - ts_median(rank(ts_mean((returns > 0), 10)), 120))  -> weak (mean |Rank IC| 0.0133 < 0.015); Rank IC Y1-Y3 [-0.0178, -0.0175, -0.0046]
  [N346] RANKQ90_EFF10_MINUS_MED120 = (ts_quantile(rank((delta(close, 10) / (ts_sum(abs(delta(close, 1)), 10) + (0.001 * close)))), 20, 0.9) - ts_median(rank((delta(close, 10) / (ts_sum(abs(delta(close, 1)), 10) + (0.001 * close)))), 120))  -> too_complex (size 36 / depth 9)
  [N346] RANKQ90_HIGHMA20_MINUS_MED120 = (ts_quantile(rank((high / ts_mean(close, 20))), 20, 0.9) - ts_median(rank((high / ts_mean(close, 20))), 120))  -> correlated (rank correlation 0.78 with RANKQ90_TSRANKCLOSE20_MINUS_MED1); Rank IC Y1-Y3 [-0.0222, -0.027, -0.0175]
  [N347] RANKQ80_10_CLOSEATHIGH_RET_MINUS_MED180 = (ts_quantile(rank(where((close > (0.99 * high)), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC Y1-Y3 [-0.0167, -0.0169, -0.005]
  [N347] RANKQ80_10_NEWHIGH20_INTRA_MINUS_MED180 = (ts_quantile(rank(where((close >= ts_max(close, 20)), (close / open), 1)), 10, 0.8) - ts_median(rank((close / open)), 180))  -> accepted; Rank IC Y1-Y3 [-0.0197, -0.0139, -0.0128]
  [N347] RANKQ80_10_BIGUP_NEXTGAP_MINUS_MED180 = (ts_quantile(rank(where((delay(returns, 1) > 0.03), ((open - delay(close, 1)) / delay(close, 1)), 0)), 10, 0.8) - ts_median(rank(((open - delay(close, 1)) / delay(close, 1))), 180))  -> correlated (rank correlation 0.72 with RANKQ80_10_HEAVYGAP120_MINUS_MED); Rank IC Y1-Y3 [-0.0248, -0.0204, -0.0098]
  [N348] Q90V40_XSGAIN20_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean(pct_change(close, 20)), 0)), 20) - ts_median(rank(pct_change(close, 20)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0272, -0.0319, -0.0167]
  [N348] SPIKE_XSGAIN10_RANKMAX10_MINUS_Q90_120 = (ts_max(rank(where((volume > (2.5 * ts_median(volume, 20))), demean(pct_change(close, 10)), 0)), 10) - ts_quantile(rank(pct_change(close, 10)), 120, 0.9))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0103, -0.019, 0.0077]
  [N348] TSRANK_SPIKE_XSGAIN5_MAX10_150 = ts_rank(ts_max(where((volume > (2 * ts_median(volume, 20))), demean(pct_change(close, 5)), 0), 10), 150)  -> weak (mean |Rank IC| 0.0089 < 0.015); Rank IC Y1-Y3 [-0.0173, -0.0068, -0.0027]
  [N349] TSZ_ACTIVE10D_RANKQ90_120 = ts_zscore(ts_quantile(rank(where((ts_mean(volume, 10) > ts_mean(volume, 60)), pct_change(close, 10), 0)), 10, 0.9), 120)  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC Y1-Y3 [-0.0181, -0.0151, -0.0111]
  [N349] ACTIVE15D_DV_RANKQ90_MINUS_Q50_SELF = (ts_quantile(rank(where((ts_mean(dollar_volume, 15) > ts_mean(dollar_volume, 90)), pct_change(close, 15), 0)), 20, 0.9) - ts_quantile(rank(where((ts_mean(dollar_volume, 15) > ts_mean(dollar_volume, 90)), pct_change(close, 15), 0)), 120, 0.5))  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC Y1-Y3 [-0.0126, -0.0136, -0.0169]
  [N349] TSRANK_ACTIVE5D_XSGAIN_MEAN10_120 = ts_rank(ts_mean(rank(where((ts_mean(volume, 5) > ts_mean(volume, 40)), demean(pct_change(close, 5)), 0)), 10), 120)  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC Y1-Y3 [-0.0128, -0.016, -0.0078]
  [N350] RANKQ90_HEAVYXSSUM20_MINUS_MED120 = (ts_quantile(rank(ts_sum(where((volume > (1.8 * ts_mean(volume, 40))), demean(returns), 0), 20)), 20, 0.9) - ts_median(rank(ts_sum(where((volume > (1.8 * ts_mean(volume, 40))), demean(returns), 0), 20)), 120))  -> too_complex (size 34 / depth 9)
  [N350] HEAVY_XSGAIN15_RANKMAX20_MINUS_MED150 = (ts_max(rank(where((volume > (1.8 * ts_mean(volume, 40))), demean(pct_change(close, 15)), 0)), 20) - ts_median(rank(pct_change(close, 15)), 150))  -> correlated (rank correlation 0.74 with Q90V40_XSGAIN20_RANKMAX20_MINUS_); Rank IC Y1-Y3 [-0.0263, -0.0327, -0.0144]
  [N350] TSRANK_HEAVYXSSUM10_150 = ts_rank(ts_sum(where((ts_rank(volume, 40) > 0.9), demean(returns), 0), 10), 150)  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC Y1-Y3 [-0.0166, -0.0088, -0.0015]

== Your task (round 36) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N278: Short rank-space q80 against a long median works best on heavy-day returns; transfer it to heavy-gated weekly returns an (tried 3, accepted 0, rejections [('correlated', 2), ('too_complex', 1)])
   - 1 x mutate N275: Rank-space q90-minus-median transfers to multi-day stretch fields; the weakest step was formula size and repeats, so use (tried 3, accepted 0, rejections [('correlated', 2), ('repeat', 1)])
   - 1 x mutate N315: The short q80 against a long median works on heavy-day fields, but heavy-gated return fields are saturated. The weakest  (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('weak', 1)])
   - 1 x crossover N206 x N339: [The MAX effect survives only when normalised in rank space against the stock's own history] x [The rank-space MAX of heavy-volume excess gains at weekly-to-monthly horizons, normalised ]
   - 1 x crossover N206 x N318: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Rank-space own-history normalisation of heavy-activity gains works at the weekly horizon. ]
   - 1 x crossover N206 x N168: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Heavy-volume gains revert, and excess-return reversal works at weekly-to-monthly horizons;]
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
