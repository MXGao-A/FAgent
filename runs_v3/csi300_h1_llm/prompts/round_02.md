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

== Library: 25 factors (20 seed + 5 mined); most recent 60 shown ==
  RESI5 = ts_resi(close,5)/close  (seed)
  WVMA5 = ts_std(abs(close/delay(close,1)-1)*volume,5)/(ts_mean(abs(close/delay(close,1)-1)*volume,5)+1e-12)  (seed)
  RSQR5 = ts_rsquare(close,5)  (seed)
  KLEN = (high-low)/open  (seed)
  RSQR10 = ts_rsquare(close,10)  (seed)
  CORR5 = ts_corr(close,log(volume+1),5)  (seed)
  CORD5 = ts_corr(close/delay(close,1),log(volume/delay(volume,1)+1),5)  (seed)
  CORR10 = ts_corr(close,log(volume+1),10)  (seed)
  ROC60 = delay(close,60)/close  (seed)
  RESI10 = ts_resi(close,10)/close  (seed)
  VSTD5 = ts_std(volume,5)/(volume+1e-12)  (seed)
  RSQR60 = ts_rsquare(close,60)  (seed)
  CORR60 = ts_corr(close,log(volume+1),60)  (seed)
  WVMA60 = ts_std(abs(close/delay(close,1)-1)*volume,60)/(ts_mean(abs(close/delay(close,1)-1)*volume,60)+1e-12)  (seed)
  STD5 = ts_std(close,5)/close  (seed)
  RSQR20 = ts_rsquare(close,20)  (seed)
  CORD60 = ts_corr(close/delay(close,1),log(volume/delay(volume,1)+1),60)  (seed)
  CORD10 = ts_corr(close/delay(close,1),log(volume/delay(volume,1)+1),10)  (seed)
  CORR20 = ts_corr(close,log(volume+1),20)  (seed)
  KLOW = (min(open,close)-low)/open  (seed)
  DV_ZSCORE60 = ts_zscore(log((dollar_volume + 1)), 60)   Rank IC [-0.034, -0.0187, -0.0183]
  XS_REV5 = ts_sum(demean(returns), 5)   Rank IC [-0.0188, -0.0203, -0.0238]
  IVOL_DEMEAN20 = ts_std(demean(returns), 20)   Rank IC [-0.0261, -0.0057, -0.0298]
  XS_REV20_DECAY = decay_linear(demean(returns), 20)   Rank IC [-0.022, -0.0179, -0.0168]
  CLV_MEAN5 = ts_mean(((((2 * close) - high) - low) / ((high - low) + 1e-12)), 5)   Rank IC [-0.0149, -0.0116, -0.0185]

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha20 seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Root only; no expansions tried yet. Seed library is dominated by close-volume correlations, trend R-squared, residuals and short-window volatility, so new mechanisms should avoid plain close-volume correlation and trend-fit shapes.
  N1 (explore, parent R, round 1): Short-term reversal in A-shares is concentrated in the overnight vs intraday split: overnight gaps and intraday moves re | tried 3, accepted 0, best |IC| 0.0184
  N2 (explore, parent R, round 1): Lottery-like stocks with extreme recent daily returns are overpriced and subsequently underperform (MAX effect). | tried 3, accepted 0, best |IC| 0.0154
  N3 (explore, parent R, round 1): Abnormal turnover relative to its own history signals attention shocks that predict subsequent reversal. | tried 3, accepted 1, best |IC| 0.0237
  N4 (explore, parent R, round 1): Illiquid stocks (high price impact per unit traded) earn a premium and impact shocks revert. | tried 3, accepted 0, best |IC| 0.0188
  N5 (explore, parent R, round 1): Where the close sits within the daily high-low range reflects end-of-day buying pressure that partially reverts. | tried 3, accepted 1, best |IC| 0.0150
  N6 (explore, parent R, round 1): Idiosyncratic volatility relative to the market is negatively priced and its shocks are informative. | tried 3, accepted 1, best |IC| 0.0205
  N7 (explore, parent R, round 1): Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing market moves. | tried 3, accepted 2, best |IC| 0.0210
  N8 (explore, parent R, round 1): Volume-conditioned returns: price moves on high volume persist while those on low volume revert. | tried 3, accepted 0, best |IC| 0.0142
  N9 (explore, parent R, round 1): Gap and intraday range behaviour: high-low range expansion and gap volatility capture uncertainty that is priced. | tried 3, accepted 0, best |IC| 0.0184
  N10 (explore, parent R, round 1): Distance to long-horizon extremes (anchoring) and medium-term momentum excluding the latest month predict returns. | tried 3, accepted 0, best |IC| 0.0123

UCB suggestions (node, score): N7 0.0647, N3 0.0474, N6 0.0442, N5 0.0387, N4 0.0225, N1 0.0221, N9 0.0221, N2 0.0191

== Ledger: 30 candidates: weak 13, correlated 7, unstable 5, accepted 5 ==

== Previous round (1) ==
  [N1] OVN_RET_MEAN5 = ts_mean(((open / delay(close, 1)) - 1), 5)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0023, -0.0089, -0.0064]
  [N1] INTRA_RET_MEAN5 = ts_mean(((close / open) - 1), 5)  -> correlated (rank correlation 0.88 with XS_REV5); Rank IC Y1-Y3 [-0.0211, -0.0137, -0.0205]
  [N1] OVN_INTRA_GAP20 = (ts_sum(((open / delay(close, 1)) - 1), 20) - ts_sum(((close / open) - 1), 20))  -> weak (mean |Rank IC| 0.0127 < 0.015); Rank IC Y1-Y3 [0.0222, 0.0069, 0.0089]
  [N2] MAX_RET20 = ts_max(returns, 20)  -> correlated (rank correlation 0.76 with IVOL_DEMEAN20); Rank IC Y1-Y3 [-0.0146, -0.0078, -0.0239]
  [N2] MAX_MIN_SPREAD10 = (ts_max(returns, 10) + ts_min(returns, 10))  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC Y1-Y3 [-0.0095, -0.0085, -0.0092]
  [N2] RET_SKEW20 = ts_skew(returns, 20)  -> weak (mean |Rank IC| 0.0020 < 0.015); Rank IC Y1-Y3 [0.0044, 0.0011, 0.0005]
  [N3] VOL_SHOCK5_60 = log((ts_mean(volume, 5) / (ts_mean(volume, 60) + 1e-12)))  -> correlated (rank correlation 0.71 with DV_ZSCORE60); Rank IC Y1-Y3 [-0.0192, -0.0116, -0.0145]
  [N3] VOL_TSRANK20 = ts_rank(volume, 20)  -> correlated (rank correlation 0.79 with DV_ZSCORE60); Rank IC Y1-Y3 [-0.0276, -0.0106, -0.0111]
  [N3] DV_ZSCORE60 = ts_zscore(log((dollar_volume + 1)), 60)  -> accepted; Rank IC Y1-Y3 [-0.034, -0.0187, -0.0183]
  [N4] AMIHUD20 = (ts_mean((abs(returns) / (dollar_volume + 1e-12)), 20) * 1e+09)  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC Y1-Y3 [-0.0178, -0.0115, -0.0018]
  [N4] AMIHUD_SHOCK = (log((ts_mean((abs(returns) / (dollar_volume + 1e-12)), 5) + 1e-15)) - log((ts_mean((abs(returns) / (dollar_volume + 1e-12)), 60) + 1e-15)))  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC Y1-Y3 [0.0213, 0.0144, 0.0062]
  [N4] RANGE_PER_DV20 = ts_mean((((high - low) / close) / log((dollar_volume + 1))), 20)  -> correlated (rank correlation 0.80 with IVOL_DEMEAN20); Rank IC Y1-Y3 [-0.0233, -0.0037, -0.0295]
  [N5] CLV_MEAN5 = ts_mean(((((2 * close) - high) - low) / ((high - low) + 1e-12)), 5)  -> accepted; Rank IC Y1-Y3 [-0.0149, -0.0116, -0.0185]
  [N5] UPSHADOW_MEAN10 = ts_mean(((high - max(open, close)) / ((high - low) + 1e-12)), 10)  -> weak (mean |Rank IC| 0.0055 < 0.015); Rank IC Y1-Y3 [0.0004, 0.0041, 0.012]
  [N5] CLOSE_POS20 = ((close - ts_min(low, 20)) / ((ts_max(high, 20) - ts_min(low, 20)) + 1e-12))  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC Y1-Y3 [-0.0135, -0.0009, -0.0157]
  [N6] IVOL_DEMEAN20 = ts_std(demean(returns), 20)  -> accepted; Rank IC Y1-Y3 [-0.0261, -0.0057, -0.0298]
  [N6] VOL_RATIO5_60 = (ts_std(returns, 5) / (ts_std(returns, 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0062, 0.0007, -0.0117]
  [N6] DOWNSIDE_VOL_SHARE20 = (ts_std(min(returns, 0), 20) / (ts_std(returns, 20) + 1e-12))  -> weak (mean |Rank IC| 0.0075 < 0.015); Rank IC Y1-Y3 [0.0103, 0.0026, 0.0095]
  [N7] XS_REV5 = ts_sum(demean(returns), 5)  -> accepted; Rank IC Y1-Y3 [-0.0188, -0.0203, -0.0238]
  [N7] XS_REV20_DECAY = decay_linear(demean(returns), 20)  -> accepted; Rank IC Y1-Y3 [-0.022, -0.0179, -0.0168]
  [N7] VWAP_DEV5 = ((close / ts_mean(vwap, 5)) - 1)  -> correlated (rank correlation 0.79 with XS_REV5); Rank IC Y1-Y3 [-0.0207, -0.0177, -0.024]
  [N8] VOLW_RET10 = (ts_sum((returns * volume), 10) / (ts_sum(volume, 10) + 1e-12))  -> weak (mean |Rank IC| 0.0142 < 0.015); Rank IC Y1-Y3 [-0.02, -0.0092, -0.0134]
  [N8] LOWVOL_RET20 = ts_sum(where((volume < ts_mean(volume, 20)), returns, 0), 20)  -> weak (mean |Rank IC| 0.0028 < 0.015); Rank IC Y1-Y3 [0.0005, 0.005, 0.003]
  [N8] RET_VOLRANK_CORR20 = ts_corr(abs(returns), ts_rank(volume, 20), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0062, -0.002, -0.0017]
  [N9] PARKINSON20 = sqrt(ts_mean((log((high / low)) * log((high / low))), 20))  -> correlated (rank correlation 0.85 with IVOL_DEMEAN20); Rank IC Y1-Y3 [-0.0232, -0.003, -0.0289]
  [N9] GAP_STD20 = ts_std(((open / delay(close, 1)) - 1), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0118, 0.0002, -0.0234]
  [N9] RANGE_SHOCK = (ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC Y1-Y3 [-0.0124, -0.0072, -0.0169]
  [N10] HIGH252_DIST = (close / ts_max(high, 252))  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC Y1-Y3 [0.0058, 0.0233, 0.0053]
  [N10] MOM_120_20 = ((delay(close, 20) / delay(close, 120)) - 1)  -> weak (mean |Rank IC| 0.0123 < 0.015); Rank IC Y1-Y3 [0.0026, 0.0276, 0.0068]
  [N10] DAYS_SINCE_MAX60 = ts_argmax(close, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0126, 0.0022, -0.0159]

== Your task (round 2) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Illiquid stocks (high price impact per unit traded) earn a premium and impact shocks revert. (tried 3, accepted 0, rejections [('weak', 2), ('correlated', 1)])
   - 1 x mutate N1: Short-term reversal in A-shares is concentrated in the overnight vs intraday split: overnight gaps and intraday moves re (tried 3, accepted 0, rejections [('unstable', 1), ('correlated', 1), ('weak', 1)])
   - 1 x mutate N9: Gap and intraday range behaviour: high-low range expansion and gap volatility capture uncertainty that is priced. (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('weak', 1)])
   - 1 x crossover N7 x N3: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Abnormal turnover relative to its own history signals attention shocks that predict subseq]
   - 1 x crossover N7 x N6: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Idiosyncratic volatility relative to the market is negatively priced and its shocks are in]
   - 1 x crossover N7 x N5: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Where the close sits within the daily high-low range reflects end-of-day buying pressure t]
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
