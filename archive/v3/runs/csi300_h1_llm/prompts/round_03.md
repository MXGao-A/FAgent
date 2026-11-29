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

== Library: 28 factors (20 seed + 8 mined); most recent 60 shown ==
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
  DV_LOGSTD20 = ts_std(log((dollar_volume + 1)), 20)   Rank IC [-0.0279, -0.0255, -0.0074]
  VOL_CV60 = (ts_std(volume, 60) / (ts_mean(volume, 60) + 1e-12))   Rank IC [-0.0233, -0.0342, -0.0025]
  UPDOWN_VOL_SHARE20 = (ts_sum(where((returns > 0), volume, 0), 20) / (ts_sum(volume, 20) + 1e-12))   Rank IC [-0.0198, -0.009, -0.0174]

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha20 seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Root only; no expansions tried yet. Seed library is dominated by close-volume correlations, trend R-squared, residuals and short-window volatility, so new mechanisms should avoid plain close-volume correlation and trend-fit shapes.
  N1 (explore, parent R, round 1): Short-term reversal in A-shares is concentrated in the overnight vs intraday split: overnight gaps and intraday moves re | tried 3, accepted 0, best |IC| 0.0184
      notes: Raw overnight mean is sign-unstable and raw intraday mean is just XS_REV5 in disguise (corr 0.88); market-wide overnight moves likely contaminate the signal, so cross-sectional demeaning and the overnight/intraday interaction are untested.
  N2 (explore, parent R, round 1): Lottery-like stocks with extreme recent daily returns are overpriced and subsequently underperform (MAX effect). | tried 3, accepted 0, best |IC| 0.0154
      notes: MAX effect is captured by IVOL_DEMEAN20 (corr 0.76); max+min spread and skew are weak, so lottery features add little beyond volatility in CSI 300.
  N3 (explore, parent R, round 1): Abnormal turnover relative to its own history signals attention shocks that predict subsequent reversal. | tried 3, accepted 1, best |IC| 0.0237
      notes: Abnormal dollar-volume z-score works (IC -0.034/-0.019/-0.018) and absorbs simple volume ratios and ts_rank (corr 0.71-0.79); further gains need conditioning, not new volume ratios.
  N4 (explore, parent R, round 1): Illiquid stocks (high price impact per unit traded) earn a premium and impact shocks revert. | tried 3, accepted 0, best |IC| 0.0188
      notes: Amihud level is weak and decaying in Y3; the 5/60 impact shock has stable positive IC (0.021/0.014/0.006) just below threshold, suggesting a more robust (median, different window) shock definition.
  N5 (explore, parent R, round 1): Where the close sits within the daily high-low range reflects end-of-day buying pressure that partially reverts. | tried 3, accepted 1, best |IC| 0.0150
      notes: CLV_MEAN5 accepted with stable negative IC; upper shadow and 20-day channel position are weak, so the information sits in the short-horizon daily close location.
  N6 (explore, parent R, round 1): Idiosyncratic volatility relative to the market is negatively priced and its shocks are informative. | tried 3, accepted 1, best |IC| 0.0205
      notes: Demeaned-return volatility accepted but Y2 is weak (-0.006); vol ratios and downside share are unstable or weak, so vol shape adds little while level dominates.
  N7 (explore, parent R, round 1): Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing market moves. | tried 3, accepted 2, best |IC| 0.0210
      notes: Most productive node: two market-demeaned reversal factors accepted with very stable IC; VWAP deviation is redundant with XS_REV5, so new value must come from conditioning the reversal.
  N8 (explore, parent R, round 1): Volume-conditioned returns: price moves on high volume persist while those on low volume revert. | tried 3, accepted 0, best |IC| 0.0142
      notes: Volume-weighted and low-volume-conditioned returns are weak; the high-volume persistence story is not supported on raw returns and should be retried with demeaned returns and abnormal-volume conditioning.
  N9 (explore, parent R, round 1): Gap and intraday range behaviour: high-low range expansion and gap volatility capture uncertainty that is priced. | tried 3, accepted 0, best |IC| 0.0184
      notes: Parkinson range is just volatility (corr 0.85 with IVOL); gap std is unstable and range shock weak, so range must be normalised by close-to-close volatility to isolate a new component.
  N10 (explore, parent R, round 1): Distance to long-horizon extremes (anchoring) and medium-term momentum excluding the latest month predict returns. | tried 3, accepted 0, best |IC| 0.0123
      notes: 52-week-high distance and 120-20 momentum have positive but Y2-concentrated IC (weak); days-since-max is unstable; anchoring/momentum is not reliable in this universe at daily horizon.
  N11 (explore, parent R, round 2): Instability of a stock's own trading activity (liquidity risk) is priced: stocks whose turnover is erratic earn lower su | tried 3, accepted 2, best |IC| 0.0203
  N12 (explore, parent R, round 2): The efficiency of the recent price path (trend versus noise) predicts returns: choppy, mean-reverting paths differ from  | tried 3, accepted 0, best |IC| 0.0084
  N13 (explore, parent R, round 2): How strongly trading volume responds to absolute price moves (volume-volatility elasticity) reveals disagreement and ret | tried 3, accepted 1, best |IC| 0.0154
  N14 (explore, parent R, round 2): Intraday price formation relative to the day's typical price (open and close versus vwap proxy) captures where informed  | tried 3, accepted 0, best |IC| 0.0126
  N15 (mutate, parent N4, round 2): Price-impact shocks revert, but the shock must be measured robustly: use medians and an intermediate window so single ex | tried 3, accepted 0, best |IC| 0.0120
  N16 (mutate, parent N1, round 2): Overnight versus intraday reversal only becomes stable once market-wide overnight moves are removed and the two componen | tried 3, accepted 0, best |IC| 0.0107
  N17 (mutate, parent N9, round 2): Range and gap behaviour carry information only after normalising by close-to-close volatility, isolating intraday noise  | tried 3, accepted 0, best |IC| 0.0134
  N18 (crossover, parent N7, round 2): Market-demeaned reversal is stronger when the excess return occurred on abnormally high turnover (attention-driven overr | tried 3, accepted 0, best |IC| 0.0168
  N19 (crossover, parent N7, round 2): The shape of the idiosyncratic return distribution (asymmetry and recent change in idiosyncratic volatility), rather tha | tried 3, accepted 0, best |IC| 0.0133
  N20 (crossover, parent N7, round 2): End-of-day buying pressure (close location) relative to the cross-section, and conditioned on volume or direction, rever | tried 3, accepted 0, best |IC| 0.0096

UCB suggestions (node, score): N7 0.0650, N11 0.0643, N3 0.0477, N6 0.0446, N13 0.0395, N5 0.0391, N4 0.0229, N1 0.0225

== Ledger: 60 candidates: weak 28, unstable 12, correlated 8, accepted 8, invalid 2, unoriginal 2 ==

== Previous round (2) ==
  [N11] DV_LOGSTD20 = ts_std(log((dollar_volume + 1)), 20)  -> accepted; Rank IC Y1-Y3 [-0.0279, -0.0255, -0.0074]
  [N11] VOL_CV60 = (ts_std(volume, 60) / (ts_mean(volume, 60) + 1e-12))  -> accepted; Rank IC Y1-Y3 [-0.0233, -0.0342, -0.0025]
  [N11] VOL_SKEW20 = ts_skew(log((volume + 1)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0007, -0.0172, 0.003]
  [N12] EFF_RATIO10 = (abs(delta(close, 10)) / (ts_sum(abs(delta(close, 1)), 10) + 1e-12))  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC Y1-Y3 [-0.0126, -0.0099, -0.0027]
  [N12] RET_AUTOCORR20 = ts_corr(returns, delay(returns, 1), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0015, 0.0027, -0.001]
  [N12] VAR_RATIO5_20 = ts_std(ts_sum(returns, 5), 20) / (sqrt(5) * ts_std(returns, 20) + 1e-12)  -> invalid (sqrt: expected an expression, got a constant)
  [N13] ABSRET_VOL_CORR20 = ts_corr(abs(returns), log((volume + 1)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0032, -0.0086, -0.0036]
  [N13] RANGE_VOL_CORR20 = ts_corr(((high - low) / close), log((dollar_volume + 1)), 20)  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC Y1-Y3 [-0.0084, -0.0144, -0.002]
  [N13] UPDOWN_VOL_SHARE20 = (ts_sum(where((returns > 0), volume, 0), 20) / (ts_sum(volume, 20) + 1e-12))  -> accepted; Rank IC Y1-Y3 [-0.0198, -0.009, -0.0174]
  [N14] OPEN_VWAP_DEV10 = ts_mean(((open / vwap) - 1), 10)  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC Y1-Y3 [0.0192, 0.0034, 0.0085]
  [N14] CLOSE_VWAP_DEMEAN10 = ts_mean(demean(((close / vwap) - 1)), 10)  -> weak (mean |Rank IC| 0.0126 < 0.015); Rank IC Y1-Y3 [-0.0131, -0.0093, -0.0155]
  [N14] HIGH_OPEN_LOW_ASYM20 = ts_mean(((high - open) / ((((open - low) + high) - open) + 1e-12)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0145, 0.0015, -0.0024]
  [N15] AMIHUD_MED_SHOCK = (log((ts_median((abs(returns) / (dollar_volume + 1e-12)), 10) + 1e-15)) - log((ts_median((abs(returns) / (dollar_volume + 1e-12)), 120) + 1e-15)))  -> weak (mean |Rank IC| 0.0055 < 0.015); Rank IC Y1-Y3 [0.0056, 0.0031, 0.0078]
  [N15] RANGE_IMPACT_SHOCK = (log((ts_median(((high - low) / ((close * dollar_volume) + 1e-12)), 10) + 1e-15)) - log((ts_median(((high - low) / ((close * dollar_volume) + 1e-12)), 120) + 1e-15)))  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC Y1-Y3 [0.0141, 0.0073, 0.0109]
  [N15] AMIHUD_TSRANK60 = ts_rank(ts_mean((abs(returns) / (dollar_volume + 1e-12)), 5), 60)  -> weak (mean |Rank IC| 0.0120 < 0.015); Rank IC Y1-Y3 [0.017, 0.0121, 0.007]
  [N16] OVN_DEMEAN_SUM20 = ts_sum(demean(((open / delay(close, 1)) - 1)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0006, 0.001, -0.0051]
  [N16] INTRA_MINUS_OVN_DEMEAN10 = (ts_sum(demean(((close / open) - 1)), 10) - ts_sum(demean(((open / delay(close, 1)) - 1)), 10))  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC Y1-Y3 [-0.0192, -0.0018, -0.0111]
  [N16] OVN_INTRA_CORR20 = ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 20)  -> weak (mean |Rank IC| 0.0079 < 0.015); Rank IC Y1-Y3 [0.0133, 0.0072, 0.0031]
  [N17] RANGE_TO_CCVOL20 = (ts_mean(log((high / low)), 20) / (ts_std(returns, 20) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0052, 0.0046, 0.0081]
  [N17] GAP_SHARE20 = (ts_mean(abs(((open / delay(close, 1)) - 1)), 20) / (ts_mean(abs(returns), 20) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0039, 0.0018, 0.0021]
  [N17] RANGE_ZSCORE20 = ts_zscore(log((high / low)), 20)  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC Y1-Y3 [-0.0173, -0.0048, -0.018]
  [N18] HIGHVOL_XS_REV10 = ts_sum(where((volume > ts_mean(volume, 20)), demean(returns), 0), 10)  -> correlated (rank correlation 0.72 with XS_REV20_DECAY); Rank IC Y1-Y3 [-0.0235, -0.013, -0.0138]
  [N18] DVZ_WEIGHTED_XSRET5 = ts_sum((demean(returns) * ts_zscore(log((dollar_volume + 1)), 60)), 5)  -> unoriginal (structural similarity 1.00 with DV_ZSCORE60)
  [N18] XSRET_VOLSHOCK_CORR20 = ts_corr(demean(returns), log(((volume / (ts_mean(volume, 20) + 1e-12)) + 1e-12)), 20)  -> weak (mean |Rank IC| 0.0125 < 0.015); Rank IC Y1-Y3 [-0.018, -0.0093, -0.0102]
  [N19] XS_SKEW20 = ts_skew(demean(returns), 20)  -> weak (mean |Rank IC| 0.0036 < 0.015); Rank IC Y1-Y3 [-0.0017, -0.0083, -0.0009]
  [N19] XS_REV_TSTAT = ts_sum(demean(returns), 10) / (sqrt(10) * ts_std(demean(returns), 60) + 1e-12)  -> invalid (sqrt: expected an expression, got a constant)
  [N19] IVOL_SHOCK5_60 = (log((ts_std(demean(returns), 5) + 1e-12)) - log((ts_std(demean(returns), 60) + 1e-12)))  -> weak (mean |Rank IC| 0.0133 < 0.015); Rank IC Y1-Y3 [-0.0203, -0.002, -0.0177]
  [N20] CLV_DEMEAN_MEAN20 = ts_mean(demean(((((2 * close) - high) - low) / ((high - low) + 1e-12))), 20)  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC Y1-Y3 [-0.0148, -0.0005, -0.0119]
  [N20] CLV_VOLW10 = (ts_sum((((((2 * close) - high) - low) / ((high - low) + 1e-12)) * volume), 10) / (ts_sum(volume, 10) + 1e-12))  -> weak (mean |Rank IC| 0.0096 < 0.015); Rank IC Y1-Y3 [-0.0095, -0.0034, -0.0158]
  [N20] CLV_MINUS_XSRANK5 = (rank(ts_mean(((((2 * close) - high) - low) / ((high - low) + 1e-12)), 5)) - rank(ts_sum(demean(returns), 5)))  -> unoriginal (structural similarity 1.00 with XS_REV5)

== Your task (round 3) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Illiquid stocks (high price impact per unit traded) earn a premium and impact shocks revert. (tried 3, accepted 0, rejections [('weak', 2), ('correlated', 1)])
   - 1 x mutate N1: Short-term reversal in A-shares is concentrated in the overnight vs intraday split: overnight gaps and intraday moves re (tried 3, accepted 0, rejections [('unstable', 1), ('correlated', 1), ('weak', 1)])
   - 1 x mutate N9: Gap and intraday range behaviour: high-low range expansion and gap volatility capture uncertainty that is priced. (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('weak', 1)])
   - 1 x crossover N7 x N11: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Instability of a stock's own trading activity (liquidity risk) is priced: stocks whose tur]
   - 1 x crossover N7 x N3: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Abnormal turnover relative to its own history signals attention shocks that predict subseq]
   - 1 x crossover N7 x N6: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Idiosyncratic volatility relative to the market is negatively priced and its shocks are in]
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
