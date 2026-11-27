You are a quantitative researcher mining formulaic alpha factors for China A-shares. The model already
uses all 158 Alpha158 factors; your job is to find factors that add information ON TOP of them.

Setting (fixed):
- Universe: CSI 300 index members on each day (point-in-time). Daily data.
- Target: return from the close of day t+1 to the close of day t+6 (5-day holding), from factors known at
  the close of day t.
- Model used for decisions: a ridge regression on the whole library (Alpha158 + factors accepted so far), refitted
  for every check (fast and deterministic, so one factor's contribution is measurable). The final evaluation also
  reports LightGBM.
- Data shown to you: training 2008-2018 and three validation years (Y1, Y2, Y3, consecutive). Later periods exist
  and are never shown to you or used to make decisions.
- Screen (every candidate): formula size <= 40 nodes and depth <= 8; structural similarity to every
  library factor < 0.9; no over-used sub-formula (listed below); rank correlation with every library factor
  < 0.8; and *incremental Rank IC* - correlation with the part of the target the current model does not already
  predict - must have the same sign in Y1, Y2 and Y3 with a mean magnitude >= 0.003.
- Full check (best 4 screened candidates per round): refit with the factor; accepted only if validation Rank IC
  rises by more than 0.0005 on average (set from adding pure-noise factors) and rises in at least 2 of the 3
  years.
  At most one factor is accepted per round.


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

== Library ==
Alpha158 = 9 candlestick shapes (KMID, KLEN, KMID2, KUP, KUP2, KLOW, KLOW2, KSFT, KSFT2), 4 price ratios (OPEN0, HIGH0, LOW0, VWAP0) and 29 rolling features at windows 5/10/20/30/60: ROC, MA, STD, BETA (slope), RSQR, RESI, MAX, MIN, QTLU, QTLD, RANK, RSV, IMAX, IMIN, IMXD, CORR (close vs log volume), CORD (returns vs volume change), CNTP, CNTN, CNTD, SUMP, SUMN, SUMD, VMA, VSTD, WVMA, VSUMP, VSUMN, VSUMD.
Accepted so far:
  MKT_CORR60 = ts_corr(returns, (returns - demean(returns)), 60)  (round 2; gain per year [0.00133, -0.00025, 0.00093])

Current validation Rank IC per year (Y1, Y2, Y3): 0.0456, 0.0825, 0.0383; mean 0.0555. Acceptance threshold: 0.0005.

== Hypothesis tree ==
  R (parent None, round 0): Alpha158 baseline (root) | tried 0, screened 0, accepted 0, best |incr| 0.0000
  N1 (parent R, round 1): Overnight and intraday return components carry different information in A-shares: overnight gaps reflect informed or news-driven demand and  | tried 5, screened 0, accepted 0, best |incr| 0.0124
      notes: All 5 overnight/intraday factors failed: 4 unstable (sign flips, typically Y3 opposite to Y1/Y2, e.g. OVN_STD20 +0.009/+0.017/-0.050) and the 20d intraday sum is just ROC20 in disguise (rho -0.85). Raw 20-day overnight/intraday aggregates add no stable information beyond Alpha158 in CSI 300.
  N2 (parent R, round 1): Liquidity and lottery-like return features (Amihud illiquidity, extreme daily gains, return skewness, relative volatility) predict 5-day ret | tried 6, screened 1, accepted 0, best |incr| 0.0187, best gain -0.0002
      notes: Liquidity/lottery features flip sign by year, mostly driven by Y3 (volatility and MAX factors strongly negative in Y3 only). Only the dollar-volume shock (5d/60d) was consistently negative in all three years (-0.023/-0.015/-0.017) but its full-check gain was +0.0001/+0.0015/-0.0022, i.e. largely ove
  N3 (parent R, round 1): How volume is spread across up and down days and across sizes of move (volume conditioned on return) shows informed versus noise trading, an | tried 5, screened 0, accepted 0, best |incr| 0.0195
      notes: Volume-by-direction signals were the strongest raw incremental signals (down-day dollar-volume share +0.048/+0.009/+0.001) but were rejected as correlated with CNTN20 or ROC10 because they mostly encode up/down day counts and returns. Price-volume correlations flipped sign. Need volume conditioning 
  N4 (parent N3, round 2): The intensity of trading on down days relative to up days (average volume per down day versus per up day), rather than the share of down day | tried 4, screened 1, accepted 0, best |incr| 0.0194, best gain -0.0009
      notes: Down/up volume-intensity ratios (20d, 60d) were strong in Y1 (+0.03) but decayed to ~0 or flipped in Y2/Y3; volume concentration (max/sum) was consistently negative in Y1/Y2 (-0.036/-0.033) but flipped in Y3; big-move volume share was stably negative in all years (-0.022/-0.025/-0.001) yet its full-
  N5 (parent N2, round 2): Systematic risk exposure (rolling beta and correlation to the cross-sectional market return) is priced differently from total volatility: th | tried 4, screened 2, accepted 1, best |incr| 0.0166, best gain +0.0007
      notes: Market correlation is the only direction to produce an accepted factor: MKT_CORR60 incr +0.018/+0.001/+0.031, gain +0.0013/-0.0003/+0.0009. The 120d version had the same sign pattern but smaller gains (fail). Beta (cov/var) lost the Y3 signal (incr ~0), so normalised co-movement (correlation) matter
  N6 (parent R, round 2): Long-horizon price anchoring (distance from 52-week high/low, intermediate momentum skipping the last month, long-term reversal) carries inf | tried 5, screened 0, accepted 0, best |incr| 0.0160
      notes: All 5 long-horizon anchoring factors (52w high/low distance, 120d skip-20 momentum, 250d reversal, 252d ts_rank) share one pattern: positive in Y1/Y2 (Y2 strongly, +0.04 to +0.05) and negative in Y3 (-0.015 to -0.04). Long-horizon momentum is regime-dependent in CSI 300 and not stable enough for the
  N7 (parent N5, round 3): Beyond contemporaneous market correlation, the speed and stability of a stock's co-movement with the market (delayed response to market retu | tried 4, screened 2, accepted 0, best |incr| 0.0132, best gain +0.0006
  N8 (parent N4, round 3): Where the close sits inside the daily range, weighted by that day's volume, measures accumulation versus distribution by informed traders; t | tried 3, screened 0, accepted 0, best |incr| 0.0124
  N9 (parent R, round 3): The path structure of returns (short-term autocorrelation, variance ratio, and range-based versus close-to-close volatility) reflects price  | tried 3, screened 0, accepted 0, best |incr| 0.0069

UCB suggestions (node, score): N5 0.0401, N4 0.0228, N3 0.0226, N2 0.0216, N6 0.0191, N7 0.0166

== Ledger: 39 candidates so far: unstable 28, checked_fail 5, correlated 4, empty 1, accepted 1 ==

Strongest incremental signals so far:
  (ts_sum(where((returns < 0), dollar_volume, 0), 20) / ts_sum(dollar_volume, 20))  incr {'v2019': 0.0483, 'v2020': 0.0094, 'v2021': 0.0007}  [correlated]
  (ts_max(volume, 20) / (ts_sum(volume, 20) + 1))  incr {'v2019': -0.0359, 'v2020': -0.0328, 'v2021': 0.0106}  [unstable]
  ts_std(demean(returns), 20)  incr {'v2019': -0.009, 'v2020': 0.0044, 'v2021': -0.0515}  [unstable]
  log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)))  incr {'v2019': -0.023, 'v2020': -0.0148, 'v2021': -0.0165}  [checked_fail]
  ts_corr(returns, (returns - demean(returns)), 60)  incr {'v2019': 0.0176, 'v2020': 0.0009, 'v2021': 0.0314}  [accepted]
  log((delay(close, 20) / delay(close, 120)))  incr {'v2019': 0.0085, 'v2020': 0.0544, 'v2021': -0.015}  [unstable]
  (ts_sum(where((abs(returns) > ts_median(abs(returns), 20)), volume, 0), 20) / (ts_sum(volume, 20) + 1))  incr {'v2019': -0.0217, 'v2020': -0.0247, 'v2021': -0.0007}  [checked_fail]
  log((close / delay(close, 250)))  incr {'v2019': 0.0168, 'v2020': 0.0493, 'v2021': -0.0253}  [unstable]

== Previous round (3) ==
  [N7] MKT_LAGCORR60 = ts_corr(returns, delay((returns - demean(returns)), 1), 60)  -> checked_fail; incr Y1-Y3 [-0.0262, -0.0031, -0.0061]; full-check gain per year [-0.00295, -0.00041, -0.00034]
  [N7] MKT_CORR_SHIFT = (ts_corr(returns, (returns - demean(returns)), 20) - ts_corr(returns, (returns - demean(returns)), 120))  -> checked_fail; incr Y1-Y3 [0.0162, 0.0049, 0.0179]; full-check gain per year [-0.00023, -0.00107, 0.00299]
  [N7] LIQ_COMMONALITY60 = ts_corr(delta(log(dollar_volume), 1), (delta(log(dollar_volume), 1) - demean(delta(log(dollar_volume), 1))), 60)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0143, -0.0056, 0.0309]
  [N7] MKT_ABSCORR60 = ts_corr(abs(returns), abs((returns - demean(returns))), 60)  -> correlated (rank correlation 0.86 with MKT_CORR60); incr Y1-Y3 [0.0034, -0.0057, 0.0369]
  [N8] VW_CLOSE_LOC20 = (ts_sum(((((close - low) - (high - close)) / ((high - low) + 1e-06)) * volume), 20) / (ts_sum(volume, 20) + 1))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0245, 0.0033, -0.016]
  [N8] CLOSE_LOC_VOLCORR20 = ts_corr((((close - low) - (high - close)) / ((high - low) + 1e-06)), log((volume + 1)), 20)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0128, 0.0066, -0.0034]
  [N8] ABSRET_VOL_CORR20 = ts_corr(abs(returns), log((volume + 1)), 20)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0053, -0.0102, 0.0]
  [N9] RET_AUTOCORR60 = ts_corr(returns, delay(returns, 1), 60)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0066, 0.0007, 0.0117]
  [N9] VAR_RATIO5_60 = (ts_std(ts_sum(returns, 5), 60) / ((ts_std(returns, 60) * 2.236) + 1e-06))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0122, -0.0117, 0.0198]
  [N9] RANGE_TO_CC_VOL20 = (ts_mean(log((high / low)), 20) / (ts_std(returns, 20) + 0.0001))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0017, 0.0075, 0.0149]

== Your task (round 4) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note (what the
   numbers showed). Notes are stored on the node permanently.
2. Expand exactly 3 nodes of the hypothesis tree (any node, including R for a new direction; you may expand
   the same node more than once). Use the UCB suggestions as a guide, not a rule; keep at least one expansion
   exploratory when recent rounds failed. Each expansion is a refined or new hypothesis with up to 6 factors that
   test it. Avoid re-testing formulas or close variants listed in the ledger, and avoid the over-used sub-formulas.

Reply with a single JSON object and nothing else:
{
  "notes": [{"node": "N3", "note": "..."}],
  "expansions": [
    {"parent": "R", "hypothesis": "one or two sentences", "reason": "why it should add to Alpha158",
      "factors": [{"name": "UPPER_CASE", "description": "...", "expression": "..."}]}
  ]
}
