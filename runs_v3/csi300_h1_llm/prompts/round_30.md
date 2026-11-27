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

== Library: 140 factors (20 seed + 120 mined); most recent 60 shown ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N251 (explore, parent R, round 26): Where the close sits inside the daily range (close location value) measures end-of-day buying pressure; stocks that repe | tried 3, accepted 1, best |IC| 0.0155
      notes: CLV rank q90 minus 120-day median was accepted (-0.014/-0.020/-0.013); the CLV rank shift is just below threshold (0.014) and the heavy-day CLV mean is weak (0.007). Close location only works as a rank-space upper tail.
  N252 (explore, parent R, round 26): A temporary rise in price impact per unit of trading (Amihud illiquidity) relative to the stock's own norm signals thin, | tried 3, accepted 0, best |IC| 0.0110
      notes: Amihud illiquidity fails in every form: the rank shift (0.0105, positive), rank q90 (0.007) and the signed-impact sum (0.011, fading by Y3). Drop.
  N253 (explore, parent R, round 26): The lower tail of a stock's cross-sectional return rank relative to its own history (recent capitulation days) carries i | tried 3, accepted 0, best |IC| 0.0096
      notes: Lower-tail rank measures flip sign (q10 of returns and of low/prev close) and the tail-skew difference is weak (0.010); capitulation tails carry no stable signal, unlike upper tails.
  N254 (explore, parent R, round 26): Price-volume divergence (prices near recent highs without matching trading activity, or rank-space co-movement of return | tried 3, accepted 0, best |IC| 0.0106
      notes: Price-volume divergence flips sign in all three forms (return/volume-ratio corr, price minus DV ts-rank, DV rank at highs). Drop.
  N255 (mutate, parent N156, round 26): Heavy-volume gains revert, but close-to-close gain magnitudes are saturated; the weakest step is the field, so measure i | tried 3, accepted 1, best |IC| 0.0202
      notes: Liquidity-rank jump day intraday excess return was accepted (-0.021/-0.011/-0.014); heavy-day peak and 5-day stretch are 0.78-0.82 with existing heavy-day factors.
  N256 (mutate, parent N236, round 26): The MAX effect is relative to each stock's own history; the ts_rank normaliser on the peak field works, so the weakest s | tried 3, accepted 2, best |IC| 0.0192
      notes: ts_rank of rank q90 transfers: close/vwap and 5-day return versions were accepted; the efficiency version is just below threshold (0.0147).
  N257 (mutate, parent N96, round 26): The MAX effect survives in rank space; the weakest step is the field, so apply rank-space q90-minus-median to fields far | tried 3, accepted 0, best |IC| 0.0142
      notes: Fields far from close-to-close returns weaken: high/vwap (0.014) and near-5-day-high (0.014, Y3-driven) are weak, and low-hold flips. The field must carry upside stretch.
  N258 (crossover, parent N206, round 26): Rank-space own-history normalisation works, and heavy-volume gains and weekly-to-monthly gains revert; put heavy-volume  | tried 3, accepted 0, best |IC| 0.0189
      notes: Heavy-gated multi-day fields collapse onto existing gated factors (0.72-0.77); the liquidity-rise gated 10-day q90 is weak (0.014).
  N259 (crossover, parent N206, round 26): Rank-space upper-tail normalisation works and heavy-volume and weekly gains revert; replace the median baseline with an  | tried 3, accepted 0, best |IC| 0.0233
      notes: Wide-range gated 5-day and 20-day stretch vs 20-day MA are 0.79-0.84 with existing factors; heavy q90 minus all-day q90 flips sign. Differencing against an all-day baseline destroys the signal.
  N260 (crossover, parent N206, round 26): Rank-space q90-minus-median transfers to multi-day stretch fields; apply it to the cumulative upside path, the deviation | tried 3, accepted 0, best |IC| 0.0247
      notes: The upside-path and vwap-deviation versions were repeats of earlier tests, and the 10-day range-position version was too complex (42 nodes) because of the epsilon term; simpler stretch fields are still untested.
  N261 (explore, parent R, round 27): Stocks whose excess returns are serially correlated day to day, or whose multi-day variance exceeds the scaled daily var | tried 3, accepted 0, best |IC| 0.0029
      notes: Serial-correlation measures carry no signal: excess-return autocorrelation is empty (0.003), the variance ratio and rank autocorrelation flip. Drop.
  N262 (explore, parent R, round 27): How a stock's realized variance splits between upside and downside moves, and how skewed its intraday returns are, revea | tried 3, accepted 0, best |IC| 0.0082
      notes: Up-semivariance share (0.008) and intraday skew (0.004) are weak; rank-return skew flips in Y3. Return-shape asymmetry adds nothing.
  N263 (explore, parent R, round 27): Volatility compression and an unstable range (volatility of volatility) mark stocks where uncertainty is mispriced: a sq | tried 3, accepted 0, best |IC| 0.0185
      notes: Range compression is consistently negative but below threshold (0.013); range CV and the volatility term ratio are exact duplicates of library factors.
  N264 (explore, parent R, round 27): Where the open sits inside the daily range, and how consistently the close finishes above the day's average price, show  | tried 3, accepted 0, best |IC| 0.0092
      notes: Open position in the range flips or is weak (0.009) and close-above-vwap frequency is weak (0.009); open placement is not informative.
  N265 (mutate, parent N260, round 27): Rank-space q90-minus-median transfers to multi-day stretch fields; the weakest step was formula size and repeats, so use | tried 3, accepted 1, best |IC| 0.0219
      notes: Simple stretch fields work: 20-day ts-rank of close q90 was accepted (weak Y3); the stochastic oscillator is 0.72 with it and the slope field is 0.84 with the 5-day version.
  N266 (mutate, parent N156, round 27): Heavy-volume gains revert; the weakest step is how heavy volume is defined, so define it idiosyncratically (relative to  | tried 3, accepted 0, best |IC| 0.0120
      notes: Idiosyncratic heavy-volume definitions fail: the cross-sectional volume-ratio gate is empty, post-heavy-day returns (0.008) and consecutive heavy days (0.012) are weak.
  N267 (mutate, parent N236, round 27): The MAX effect is relative to each stock's own history; subtracting quantiles collapses onto existing factors but the ts | tried 3, accepted 1, best |IC| 0.0191
      notes: ts_rank normaliser transfers to the 10-day return (accepted, weak Y2); upper wick is weak (0.0135) and the liquidity-rank version is 0.83 with DV_RANK_SHIFT5_120.
  N268 (crossover, parent N206, round 27): Combine own-history rank-space normalisation with heavy-volume weekly-to-monthly reversal: rank tails of returns earned  | tried 3, accepted 1, best |IC| 0.0179
      notes: ts_rank of heavy-day return q90 was accepted (weak Y3); the surge-gated 10-day q90 is just below threshold (0.0147) and the liquidity-jump gate is too deep (depth 9).
  N269 (crossover, parent N206, round 27): The strongest rank-space form is a short q80 against a very long median (RANKQ80_10_MINUS_MED250); transfer this short-t | tried 3, accepted 1, best |IC| 0.0296
      notes: Short q80 against a long median is strongest on heavy-day returns (accepted, -0.040/-0.032/-0.017); peak and weekly versions collapse onto ts_rank factors (0.77-0.84).
  N270 (crossover, parent N206, round 27): Apply rank-space q90-minus-median to multi-day stretch fields not yet covered: the number of up days, the largest single | tried 3, accepted 1, best |IC| 0.0158
      notes: Upside path 20-day q90 accepted; up-day count is weak and fades in Y3 (0.013), the 5-day max return is 0.73 with the 5-day peak version.
  N271 (explore, parent R, round 28): Short-horizon capital gains overhang: stocks trading far above the volume-weighted cost basis of recent buyers face prof | tried 3, accepted 0, best |IC| 0.0241
      notes: Capital-gains overhang has real signal but collapses onto existing reversal factors: the CGO rank is 0.96 with XS_REV20_DECAY and its q90 form is 0.78 with RANKQ90_TSRANKCLOSE20; the 10/60 cost-basis ratio flips in Y2. The cost-basis field is too close to price-level stretch.
  N272 (explore, parent R, round 28): Jump intensity: when a stock's recent variation is concentrated in a single large excess move, the move reflects an atte | tried 3, accepted 0, best |IC| 0.0092
      notes: Jump intensity fails: the max/std jump share is a structural duplicate of IVOL_DEMEAN20, and the up-jump path share (0.009) and up-jump recency (0.008) are weak. Drop.
  N273 (explore, parent R, round 28): Co-movement of trading activity and price range indicates disagreement-driven trading; strong range-volume coupling mark | tried 3, accepted 0, best |IC| 0.0191
      notes: Range-volume coupling is weak or unstable: range-volume correlation flips, abs-excess vs liquidity-rank correlation is 0.013 and fades in Y3, and the excess-return/volume-ratio covariance is 0.80 with XSRET_ON_VOL2X60_40.
  N274 (explore, parent R, round 28): Timing of the recent extremes matters: a stock that just printed its window high (versus its low) is in a fresh attentio | tried 3, accepted 0, best |IC| 0.0121
      notes: Timing of extremes is weak: argmax-minus-argmin (0.012, Y1-driven), 60-day high recency (0.012) and low recency (0.004). Recency of extremes is not informative.
  N275 (mutate, parent N260, round 28): Rank-space q90-minus-median transfers to multi-day stretch fields; the weakest step was formula size and repeats, so use | tried 3, accepted 0, best |IC| 0.0285
      notes: Smoothed stretch fields (decay-weighted returns, EMA deviation) are strong (0.026-0.029) but 0.87-0.88 with the 5-day q90 factor, and the 20-day MA deviation was a repeat. Fields need a different horizon or structure than 5-day returns.
  N276 (mutate, parent N156, round 28): Heavy-volume gains revert, but gating by a heavy-day threshold keeps collapsing onto the same factors; the weakest step  | tried 3, accepted 0, best |IC| 0.0186
      notes: Volume-weighted excess returns duplicate or correlate with existing heavy-volume factors (1.00 structural, 0.76 rank), and the liquidity-rank-weighted mean is weak (0.008). Weighting instead of gating adds nothing.
  N277 (mutate, parent N236, round 28): The MAX effect is relative to each stock's own history; subtracting quantiles collapses onto existing factors, so keep t | tried 3, accepted 1, best |IC| 0.0212
      notes: ts_rank normaliser transfers to intraday return (accepted, -0.026/-0.021/-0.017); range-percent version is 0.82 with RANGE_RANK_SHIFT10_120 and the ts-rank-close version is 0.72 with the 5-day ts_rank factor.
  N278 (crossover, parent N206, round 28): Short rank-space q80 against a long median works best on heavy-day returns; transfer it to heavy-gated weekly returns an | tried 3, accepted 0, best |IC| 0.0290
      notes: Short q80 vs long median on heavy-gated fields keeps collapsing onto RANKQ80_10_HEAVY_MINUS_MED180 (0.75 for 5-day, 0.94 for ts_rank gate); the wide-range gate was depth 9. The gate is saturated; the field must change.
  N279 (crossover, parent N206, round 28): Own-history rank normalisation with heavy-activity conditions inside the ranked field works; apply the ts_rank normalise | tried 3, accepted 2, best |IC| 0.0254
      notes: Conditions inside the ranked field keep working: active-5d ts_rank q90 and heavy-day intraday q90 accepted; heavy-day peak q80 flips in Y3.
  N280 (crossover, parent N206, round 28): The short q80 against a long median is the strongest rank-space form; transfer it to multi-day stretch fields not yet co | tried 3, accepted 1, best |IC| 0.0245
      notes: Short q80 vs 240-day median accepted for the 10-day upside path (weak Y3); MA10 deviation and close/5-day vwap are 0.76-0.82 with the 5-day ts_rank factor.
  N281 (explore, parent R, round 29): Investors anchor on the 52-week and quarterly highs; stocks pressed against their long-run highs attract attention buyin | tried 3, accepted 0, best |IC| 0.0118
  N282 (explore, parent R, round 29): Instability of a stock's liquidity rank (how much its cross-sectional trading share jumps around day to day) marks episo | tried 3, accepted 0, best |IC| 0.0219
  N283 (explore, parent R, round 29): Path efficiency (net move over total distance travelled) separates smooth information-driven trends from choppy noise; h | tried 3, accepted 0, best |IC| 0.0128
  N284 (explore, parent R, round 29): Down-day intraday recovery (how far a stock climbs off its low on days it falls) reveals dip-buying demand; persistent d | tried 3, accepted 0, best |IC| 0.0249
  N285 (mutate, parent N278, round 29): Short q80 against a long median works on heavy-day returns, but heavy-gated return fields are saturated; the weakest ste | tried 3, accepted 1, best |IC| 0.0274
  N286 (mutate, parent N275, round 29): Rank-space q90-minus-median works on stretch fields, but smoothed 5-day fields collapse onto the 5-day factor; the weake | tried 3, accepted 0, best |IC| 0.0185
  N287 (mutate, parent N260, round 29): Rank-space q90-minus-median transfers to stretch fields; the weakest step was repeats and size, so use compact new field | tried 3, accepted 0, best |IC| 0.0171
  N288 (crossover, parent N206, round 29): Own-history rank-space normalisation combined with heavy-volume weekly-to-monthly gain reversal: rank gains earned durin | tried 3, accepted 0, best |IC| 0.0108
  N289 (crossover, parent N206, round 29): Rank-space upper tails revert, and heavy volume and gains revert; a joint rank field (gain rank times abnormal-volume ra | tried 3, accepted 1, best |IC| 0.0234
  N290 (crossover, parent N206, round 29): The ts_rank own-history normaliser works on single-day fields; apply it to multi-day stretch fields (cumulative upside p | tried 3, accepted 0, best |IC| 0.0185

UCB suggestions (node, score): N206 0.0933, N168 0.0869, N218 0.0747, N229 0.0735, N279 0.0706, N138 0.0700, N248 0.0699, N249 0.0674

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  (1.5 * ts_median(volume, 60))
  (2 * ts_mean(volume, 20))
  (demean(returns) > 0)
  (open / delay(close, 1))
  (returns - demean(returns))
  (volume > (1.5 * ts_median(volume, 60)))
  (volume > (2 * ts_mean(volume, 20)))
  (volume > ts_median(volume, 60))
  clip(demean(returns), 0, 1)
  delta(rank(dollar_volume), 1)
  log((dollar_volume + 1))
  log((high / low))
  max(demean(returns), 0)
  rank((high / low))

== Ledger: 870 candidates: weak 294, unstable 189, correlated 173, accepted 120, unoriginal 44, empty 19, invalid 14, too_complex 10, repeat 7 ==

== Previous round (29) ==
  [N281] NEAR_HIGH250_RANK = rank((close / ts_max(high, 250)))  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC Y1-Y3 [0.0059, 0.0233, 0.0054]
  [N281] NEAR_HIGH60_TSRANK120 = ts_rank((close / ts_max(high, 60)), 120)  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC Y1-Y3 [-0.0148, -0.0027, -0.0179]
  [N281] HIGH250_TOUCH_FREQ40 = ts_mean((high >= ts_max(high, 250)), 40)  -> invalid (look-back 290 > 252 days)
  [N282] DVRANK_STD20 = ts_std(rank(dollar_volume), 20)  -> correlated (rank correlation 0.86 with DVRANK_PEAK_VS_MEAN20); Rank IC Y1-Y3 [-0.0284, -0.0216, -0.0158]
  [N282] DVRANK_ABSCHG_MEAN20 = ts_mean(abs(delta(rank(dollar_volume), 1)), 20)  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC Y1-Y3 [-0.0175, -0.01, -0.0158]
  [N282] DVRANK_ABSCHG_SHIFT10_120 = (ts_mean(abs(delta(rank(dollar_volume), 1)), 10) - ts_mean(abs(delta(rank(dollar_volume), 1)), 120))  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC Y1-Y3 [-0.0072, -0.0058, -0.0127]
  [N283] EFFICIENCY_SIGNED20 = (delta(close, 20) / (ts_sum(abs(delta(close, 1)), 20) + 1e-08))  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC Y1-Y3 [-0.0208, -0.0055, -0.012]
  [N283] EFFICIENCY_ABS10_RANK = rank((abs(delta(close, 10)) / (ts_sum(abs(delta(close, 1)), 10) + 1e-08)))  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC Y1-Y3 [-0.0126, -0.0099, -0.0027]
  [N283] TREND_RSQ20_X_SIGN = (ts_rsquare(close, 20) * sign(ts_slope(close, 20)))  -> unoriginal (structural similarity 1.00 with RSQR20)
  [N284] DOWNDAY_RECOVERY20 = ts_mean(where((returns < 0), ((close - low) / low), 0), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0025, 0.0099, -0.0193]
  [N284] DOWNDAY_RECOVERY_XS40 = ts_sum(where((returns < 0), demean(((close - low) / low)), 0), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0114, 0.0052, -0.0225]
  [N284] UP_VS_DOWN_LOWREC20 = (ts_mean(where((returns > 0), ((close - low) / low), 0), 20) - ts_mean(where((returns < 0), ((close - low) / low), 0), 20))  -> correlated (rank correlation 0.71 with UPDOWN_VOL_SHARE20); Rank IC Y1-Y3 [-0.031, -0.0159, -0.0277]
  [N285] RANKQ80_10_HEAVYCV_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 60, 0.8)), (close / vwap), 1)), 10, 0.8) - ts_median(rank((close / vwap)), 180))  -> accepted; Rank IC Y1-Y3 [-0.0238, -0.0227, -0.0088]
  [N285] RANKQ80_10_HEAVYBODY_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 60, 0.8)), ((close - open) / ((high - low) + (0.001 * close))), 0)), 10, 0.8) - ts_median(rank(returns), 180))  -> correlated (rank correlation 0.94 with RANKQ80_10_HEAVY_MINUS_MED180); Rank IC Y1-Y3 [-0.0385, -0.0294, -0.0142]
  [N285] RANKQ80_10_DVJUMP_MINUS_MED180 = (ts_quantile(rank(where((delta(rank(dollar_volume), 1) > 0.2), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))  -> correlated (rank correlation 0.74 with RANKQ90_HEAVY_MINUS_MED120); Rank IC Y1-Y3 [-0.022, -0.0331, -0.0111]
  [N286] RANKQ90_OFFLOW20_MINUS_MED120 = (ts_quantile(rank((close / ts_min(low, 20))), 20, 0.9) - ts_median(rank((close / ts_min(low, 20))), 120))  -> correlated (rank correlation 0.72 with RANKQ90_PEAK5_MINUS_MED120); Rank IC Y1-Y3 [-0.0218, -0.0195, -0.0142]
  [N286] RANKQ90_ZCLOSE60_MINUS_MED200 = (ts_quantile(rank(ts_zscore(close, 60)), 20, 0.9) - ts_median(rank(ts_zscore(close, 60)), 200))  -> invalid (look-back 260 > 252 days)
  [N286] RANKQ90_RET60_MINUS_MED250 = (ts_quantile(rank(pct_change(close, 60)), 40, 0.9) - ts_median(rank(pct_change(close, 60)), 250))  -> invalid (look-back 310 > 252 days)
  [N287] RANKQ90_INTRAUPPATH10_MINUS_MED120 = (ts_quantile(rank(ts_sum(max(((close / open) - 1), 0), 10)), 20, 0.9) - ts_median(rank(ts_sum(max(((close / open) - 1), 0), 10)), 120))  -> correlated (rank correlation 0.71 with RANKQ90_PEAK5_MINUS_MED120); Rank IC Y1-Y3 [-0.0197, -0.0179, -0.0137]
  [N287] RANKQ90_HIGHEXC10_MINUS_MED120 = (ts_quantile(rank(ts_sum(((high - open) / open), 10)), 20, 0.9) - ts_median(rank(ts_sum(((high - open) / open), 10)), 120))  -> correlated (rank correlation 0.72 with RANKQ90_PEAK5_MINUS_MED120); Rank IC Y1-Y3 [-0.0208, -0.0142, -0.0122]
  [N287] RANKQ90_SWING10_MINUS_MED120 = (ts_quantile(rank((ts_max(close, 10) / ts_min(close, 10))), 20, 0.9) - ts_median(rank((ts_max(close, 10) / ts_min(close, 10))), 120))  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC Y1-Y3 [-0.0117, -0.0118, -0.0118]
  [N288] TSRANK_SURGE20D_RANKQ90_120 = ts_rank(ts_quantile(rank(where((ts_mean(volume, 20) > ts_mean(volume, 120)), pct_change(close, 20), 0)), 20, 0.9), 120)  -> invalid (look-back 260 > 252 days)
  [N288] RANKQ80_10_SURGE10D_MINUS_MED250 = (ts_quantile(rank(where((ts_mean(volume, 10) > (1.3 * ts_mean(volume, 120))), pct_change(close, 10), 0)), 10, 0.8) - ts_median(rank(pct_change(close, 10)), 250))  -> invalid (look-back 260 > 252 days)
  [N288] HEAVY_RANKEXCESS_DECAY20 = decay_linear(where((volume > ts_quantile(volume, 120, 0.8)), (rank(returns) - 0.5), 0), 20)  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC Y1-Y3 [0.0106, 0.0123, 0.0096]
  [N289] RANKQ90_JOINTRV_MINUS_MED120 = (ts_quantile((rank(returns) * rank((volume / ts_mean(volume, 60)))), 20, 0.9) - ts_median((rank(returns) * rank((volume / ts_mean(volume, 60)))), 120))  -> accepted; Rank IC Y1-Y3 [-0.0298, -0.0163, -0.0242]
  [N289] RANKQ90_MINRV_MINUS_MED120 = (ts_quantile(min(rank(returns), rank((volume / ts_mean(volume, 60)))), 20, 0.9) - ts_median(min(rank(returns), rank((volume / ts_mean(volume, 60)))), 120))  -> correlated (rank correlation 0.73 with RANKQ90_DVHI_RET_MINUS_MED120); Rank IC Y1-Y3 [-0.0264, -0.0146, -0.0238]
  [N289] TSRANK_JOINT5D_RANKQ90_120 = ts_rank(ts_quantile((rank(pct_change(close, 5)) * rank((ts_mean(volume, 5) / ts_mean(volume, 60)))), 10, 0.9), 120)  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC Y1-Y3 [-0.0159, -0.014, -0.0066]
  [N290] TSRANK_UPPATH10_RANKQ90_120 = ts_rank(ts_quantile(rank(ts_sum(max(returns, 0), 10)), 10, 0.9), 120)  -> correlated (rank correlation 0.86 with RANKQ80_10_UPPATH10_MINUS_MED240); Rank IC Y1-Y3 [-0.0297, -0.0156, -0.0102]
  [N290] TSRANK_PEAK20_RANKQ90_200 = ts_rank(ts_quantile(rank((ts_max(high, 20) / delay(close, 20))), 10, 0.9), 200)  -> correlated (rank correlation 0.74 with TSRANK_RET10_RANKQ90_200); Rank IC Y1-Y3 [-0.0265, -0.0062, -0.0147]
  [N290] TSRANK_HIGHEXC5_RANKQ90_120 = ts_rank(ts_quantile(rank(ts_sum(((high - open) / open), 5)), 10, 0.9), 120)  -> correlated (rank correlation 0.71 with TSRANK_PEAKRANKQ90_120); Rank IC Y1-Y3 [-0.0221, -0.0134, -0.0108]

== Your task (round 30) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N278: Short rank-space q80 against a long median works best on heavy-day returns; transfer it to heavy-gated weekly returns an (tried 3, accepted 0, rejections [('correlated', 2), ('too_complex', 1)])
   - 1 x mutate N275: Rank-space q90-minus-median transfers to multi-day stretch fields; the weakest step was formula size and repeats, so use (tried 3, accepted 0, rejections [('correlated', 2), ('repeat', 1)])
   - 1 x mutate N284: Down-day intraday recovery (how far a stock climbs off its low on days it falls) reveals dip-buying demand; persistent d (tried 3, accepted 0, rejections [('unstable', 2), ('correlated', 1)])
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
