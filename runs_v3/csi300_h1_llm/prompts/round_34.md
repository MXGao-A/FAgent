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

== Library: 161 factors (20 seed + 141 mined); most recent 60 shown ==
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
  Q90V40_XSGAIN5_RANKQ90_MINUS_MED = (ts_quantile(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean(pct_change(close, 5)), 0)), 20, 0.9) - ts_median(rank(pct_change(close, 5)), 120))   Rank IC [-0.0247, -0.0397, -0.0094]
  RELVOL_XSGAIN10_RANKQ80_MINUS_ME = (ts_quantile(rank(where(((volume / ts_mean(volume, 60)) > 1.8), demean(pct_change(close, 10)), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 10)), 200))   Rank IC [-0.0241, -0.0348, -0.0095]
  RANKQ90_CLOSEPRIORHIGH_MINUS_MED = (ts_quantile(rank((close / delay(high, 1))), 20, 0.9) - ts_median(rank((close / delay(high, 1))), 120))   Rank IC [-0.0226, -0.0115, -0.0308]
  RANKQ90_JOINT3DV_MINUS_MED120 = (ts_quantile((rank(pct_change(close, 3)) * rank((volume / ts_mean(volume, 20)))), 20, 0.9) - ts_median((rank(pct_change(close, 3)) * rank((volume / ts_mean(volume, 20)))), 120))   Rank IC [-0.0281, -0.0112, -0.0225]
  RANKQ80_10_ACTIVE20D_MINUS_MED18 = (ts_quantile(rank(where((ts_mean(dollar_volume, 20) > ts_mean(dollar_volume, 120)), pct_change(close, 20), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 20)), 180))   Rank IC [-0.019, -0.0258, -0.0146]
  COSTBASIS_DEV60_TSRANK120 = ts_rank(((close * ts_sum(volume, 60)) / ts_sum(dollar_volume, 60)), 120)   Rank IC [-0.0239, -0.0157, -0.019]
  RANKQ80_10_VOLJUMP2D_MINUS_MED18 = (ts_quantile(rank(where((volume > (2 * delay(volume, 1))), pct_change(close, 2), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 2)), 180))   Rank IC [-0.0174, -0.0309, -0.0063]

== Hypothesis tree (most recent 40 nodes) ==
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
  N322 (explore, parent R, round 33): The contemporaneous correlation between price level or moves and volume shows whether volume confirms prices; prices tha | tried 3, accepted 0, best |IC| 0.0127
  N323 (explore, parent R, round 33): How recently a stock made its window high versus its window low (Aroon timing) captures trend age separately from trend  | tried 3, accepted 0, best |IC| 0.0077
  N324 (explore, parent R, round 33): Breakouts above the prior day's high or below its low are visible technical events; stocks that keep closing above the p | tried 3, accepted 0, best |IC| 0.0125
  N325 (mutate, parent N278, round 33): Short rank-space q80 against a long median works on heavy-day returns, but the quantile-based heavy gates are saturated; | tried 3, accepted 1, best |IC| 0.0237
  N326 (mutate, parent N275, round 33): Rank-space q90-minus-median works on stretch fields, but return-like fields collapse onto existing factors; the weakest  | tried 3, accepted 1, best |IC| 0.0216
  N327 (mutate, parent N315, round 33): Heavy-gated fields are saturated under the 60-day quantile gate; the weakest step is the gate, so define heavy days cros | tried 3, accepted 0, best |IC| 0.0145
  N328 (crossover, parent N206, round 33): Own-history rank-space normalisation of activity-gated gains works at the 5- and 10-day horizons; extend it to 3-day and | tried 3, accepted 1, best |IC| 0.0215
  N329 (crossover, parent N206, round 33): The MAX effect, normalised in rank space against the stock's own history, combined with the reversal of heavy-volume wee | tried 3, accepted 2, best |IC| 0.0246
  N330 (crossover, parent N206, round 33): Rank-space upper-tail normalisation combined with joint rank fields (move rank times activity rank) at horizons and with | tried 3, accepted 1, best |IC| 0.0221

UCB suggestions (node, score): N206 0.0934, N318 0.0892, N168 0.0870, N218 0.0748, N229 0.0736, N279 0.0706, N138 0.0700, N248 0.0699

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  (1.5 * ts_median(volume, 60))
  (2 * ts_mean(volume, 20))
  (demean(returns) > 0)
  (high - max(open, close))
  (high / delay(close, 1))
  (open / delay(close, 1))
  (returns - demean(returns))
  (volume > (2 * ts_mean(volume, 20)))
  (volume > ts_quantile(volume, 120, 0.8))
  (volume > ts_quantile(volume, 60, 0.8))
  clip(demean(returns), 0, 1)
  log((high / low))
  ts_quantile(volume, 120, 0.8)
  ts_quantile(volume, 60, 0.8)

== Ledger: 990 candidates: weak 328, unstable 224, correlated 194, accepted 141, unoriginal 50, empty 19, invalid 14, too_complex 12, repeat 8 ==

== Previous round (33) ==
  [N321] COSTBASIS_DEV20_RANK = rank(((close * ts_sum(volume, 20)) / ts_sum(dollar_volume, 20)))  -> correlated (rank correlation 0.96 with XS_REV20_DECAY); Rank IC Y1-Y3 [-0.0199, -0.0133, -0.0157]
  [N321] COSTBASIS_DEV60_TSRANK120 = ts_rank(((close * ts_sum(volume, 60)) / ts_sum(dollar_volume, 60)), 120)  -> accepted; Rank IC Y1-Y3 [-0.0239, -0.0157, -0.019]
  [N321] COSTBASIS_SHORT_VS_LONG = log(((ts_sum(dollar_volume, 10) / ts_sum(volume, 10)) / (ts_sum(dollar_volume, 120) / ts_sum(volume, 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.004, 0.0159, -0.004]
  [N322] PV_RANK_CORR20 = ts_corr(rank(close), rank(volume), 20)  -> weak (mean |Rank IC| 0.0124 < 0.015); Rank IC Y1-Y3 [-0.0196, -0.0145, -0.0031]
  [N322] RET_RELVOL_CORR40 = ts_corr(demean(returns), (volume / ts_mean(volume, 20)), 40)  -> weak (mean |Rank IC| 0.0127 < 0.015); Rank IC Y1-Y3 [-0.0208, -0.009, -0.0084]
  [N322] ABSRET_VOL_CORR60 = ts_corr(abs(demean(returns)), ts_rank(volume, 20), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0032, 0.0035, -0.0075]
  [N323] AROON_OSC60 = (ts_argmax(close, 60) - ts_argmin(close, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0053, 0.0103, -0.0182]
  [N323] RECENT_HIGH_RANK20 = rank(((20 - ts_argmax(high, 20)) * (close / ts_max(high, 20))))  -> weak (mean |Rank IC| 0.0049 < 0.015); Rank IC Y1-Y3 [0.001, 0.0085, 0.0052]
  [N323] HIGH_LOW_RECENCY_SHIFT = (ts_mean(ts_argmax(close, 20), 10) - ts_mean(ts_argmin(close, 20), 10))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0213, 0.0041, -0.0059]
  [N324] BREAKOUT_CLOSE_FREQ20 = ts_mean(((close > delay(high, 1)) - (close < delay(low, 1))), 20)  -> weak (mean |Rank IC| 0.0125 < 0.015); Rank IC Y1-Y3 [-0.0233, -0.0051, -0.0091]
  [N324] BREAKOUT_STRENGTH_RANK10 = ts_mean(rank((close / delay(high, 1))), 10)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0006, -0.0059, 0.01]
  [N324] RANGE_COMPRESSION_RATIO = (ts_mean((high / low), 5) / ts_mean((high / low), 120))  -> weak (mean |Rank IC| 0.0117 < 0.015); Rank IC Y1-Y3 [-0.0126, -0.0111, -0.0114]
  [N325] RANKQ80_10_VOLJUMP_MINUS_MED180 = (ts_quantile(rank(where((volume > (2 * delay(volume, 1))), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))  -> correlated (rank correlation 0.74 with RANKQ90_HEAVY_MINUS_MED120); Rank IC Y1-Y3 [-0.0207, -0.0327, -0.0079]
  [N325] RANKQ80_10_TSRANKVOL20_MINUS_MED180 = (ts_quantile(rank(where((ts_rank(volume, 20) > 0.9), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))  -> correlated (rank correlation 0.74 with RANKQ80_10_HEAVY_MINUS_MED180); Rank IC Y1-Y3 [-0.0287, -0.0363, -0.0061]
  [N325] RANKQ80_10_VOLJUMP2D_MINUS_MED180 = (ts_quantile(rank(where((volume > (2 * delay(volume, 1))), pct_change(close, 2), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 2)), 180))  -> accepted; Rank IC Y1-Y3 [-0.0174, -0.0309, -0.0063]
  [N326] RANKQ90_RELVOL_MINUS_MED120 = (ts_quantile(rank((volume / ts_mean(volume, 20))), 20, 0.9) - ts_median(rank((volume / ts_mean(volume, 20))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.02, -0.0243, 0.0011]
  [N326] RANKQ90_LOWHOLD_MINUS_MED120 = (ts_quantile(rank((low / delay(close, 1))), 20, 0.9) - ts_median(rank((low / delay(close, 1))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0108, 0.0035, -0.024]
  [N326] RANKQ90_CLOSEPRIORHIGH_MINUS_MED120 = (ts_quantile(rank((close / delay(high, 1))), 20, 0.9) - ts_median(rank((close / delay(high, 1))), 120))  -> accepted; Rank IC Y1-Y3 [-0.0226, -0.0115, -0.0308]
  [N327] RANKQ80_10_XSHEAVY_MINUS_MED180 = (ts_quantile(rank(where((rank((volume / ts_mean(volume, 60))) > 0.8), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))  -> too_complex (size 20 / depth 9)
  [N327] RANKQ80_10_XSHEAVYINTRA_MINUS_MED180 = (ts_quantile(rank(where((rank((volume / ts_mean(volume, 60))) > 0.8), (close / open), 1)), 10, 0.8) - ts_median(rank((close / open)), 180))  -> too_complex (size 24 / depth 9)
  [N327] RANKQ80_10_Q90V40CV_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 40, 0.9)), (close / vwap), 1)), 10, 0.8) - ts_median(rank((close / vwap)), 180))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC Y1-Y3 [-0.0158, -0.025, -0.0026]
  [N328] TSRANK_ACTIVE3D_RANKQ90_120 = ts_rank(ts_quantile(rank(where((ts_mean(volume, 3) > ts_mean(volume, 40)), pct_change(close, 3), 0)), 10, 0.9), 120)  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC Y1-Y3 [-0.0207, -0.0137, -0.008]
  [N328] RANKQ80_10_ACTIVE20D_MINUS_MED180 = (ts_quantile(rank(where((ts_mean(dollar_volume, 20) > ts_mean(dollar_volume, 120)), pct_change(close, 20), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 20)), 180))  -> accepted; Rank IC Y1-Y3 [-0.019, -0.0258, -0.0146]
  [N328] ACTIVE5D_XSGAIN_RANKMAX20_MINUS_MED120 = (ts_max(rank(where((ts_mean(volume, 5) > ts_mean(volume, 60)), demean(pct_change(close, 5)), 0)), 20) - ts_median(rank(pct_change(close, 5)), 120))  -> correlated (rank correlation 0.75 with HEAVY_XSGAIN3_RANKMAX20_MINUS_ME); Rank IC Y1-Y3 [-0.0217, -0.023, -0.0199]
  [N329] Q90V40_XSGAIN5_RANKQ90_MINUS_MED120 = (ts_quantile(rank(where((volume > ts_quantile(volume, 40, 0.9)), demean(pct_change(close, 5)), 0)), 20, 0.9) - ts_median(rank(pct_change(close, 5)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0247, -0.0397, -0.0094]
  [N329] TSRANKVOL40_RANKMAX10_MINUS_MED180 = (ts_max(rank(where((ts_rank(volume, 40) > 0.9), returns, 0)), 10) - ts_median(rank(returns), 180))  -> correlated (rank correlation 0.72 with RANKQ80_10_HEAVY_MINUS_MED180); Rank IC Y1-Y3 [-0.0302, -0.0309, -0.0093]
  [N329] RELVOL_XSGAIN10_RANKQ80_MINUS_MED200 = (ts_quantile(rank(where(((volume / ts_mean(volume, 60)) > 1.8), demean(pct_change(close, 10)), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 10)), 200))  -> accepted; Rank IC Y1-Y3 [-0.0241, -0.0348, -0.0095]
  [N330] RANKQ90_JOINT3DV_MINUS_MED120 = (ts_quantile((rank(pct_change(close, 3)) * rank((volume / ts_mean(volume, 20)))), 20, 0.9) - ts_median((rank(pct_change(close, 3)) * rank((volume / ts_mean(volume, 20)))), 120))  -> accepted; Rank IC Y1-Y3 [-0.0281, -0.0112, -0.0225]
  [N330] RANKQ80_10_JOINTPEAKV_MINUS_MED180 = (ts_quantile((rank((high / delay(close, 1))) * ts_rank(volume, 20)), 10, 0.8) - ts_median((rank((high / delay(close, 1))) * ts_rank(volume, 20)), 180))  -> correlated (rank correlation 0.76 with TSRANK_PEAKRANKQ90_120); Rank IC Y1-Y3 [-0.0324, -0.0177, -0.0161]
  [N330] TSRANK_JOINT10DV_RANKQ90_120 = ts_rank(ts_quantile((rank(pct_change(close, 10)) * ts_rank(volume, 40)), 10, 0.9), 120)  -> correlated (rank correlation 0.76 with TSRANK_RET5_RANKQ90_120); Rank IC Y1-Y3 [-0.0267, -0.023, -0.0128]

== Your task (round 34) ==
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
