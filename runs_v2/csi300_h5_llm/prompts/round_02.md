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

Current validation Rank IC per year (Y1, Y2, Y3): 0.0443, 0.0827, 0.0374; mean 0.0548. Acceptance threshold: 0.0005.

== Hypothesis tree ==
  R (parent None, round 0): Alpha158 baseline (root) | tried 0, screened 0, accepted 0, best |incr| 0.0000
  N1 (parent R, round 1): Overnight and intraday return components carry different information in A-shares: overnight gaps reflect informed or news-driven demand and  | tried 5, screened 0, accepted 0, best |incr| 0.0124
  N2 (parent R, round 1): Liquidity and lottery-like return features (Amihud illiquidity, extreme daily gains, return skewness, relative volatility) predict 5-day ret | tried 6, screened 1, accepted 0, best |incr| 0.0187, best gain -0.0002
  N3 (parent R, round 1): How volume is spread across up and down days and across sizes of move (volume conditioned on return) shows informed versus noise trading, an | tried 5, screened 0, accepted 0, best |incr| 0.0195

UCB suggestions (node, score): N3 0.0222, N2 0.0212, N1 0.0151, R 0.0067

== Ledger: 16 candidates so far: unstable 11, correlated 3, empty 1, checked_fail 1 ==

Strongest incremental signals so far:
  (ts_sum(where((returns < 0), dollar_volume, 0), 20) / ts_sum(dollar_volume, 20))  incr {'v2019': 0.0483, 'v2020': 0.0094, 'v2021': 0.0007}  [correlated]
  ts_std(demean(returns), 20)  incr {'v2019': -0.009, 'v2020': 0.0044, 'v2021': -0.0515}  [unstable]
  log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)))  incr {'v2019': -0.023, 'v2020': -0.0148, 'v2021': -0.0165}  [checked_fail]
  ts_sum(log((close / open)), 20)  incr {'v2019': -0.0337, 'v2020': 0.0009, 'v2021': -0.0044}  [correlated]
  (ts_sum((((((2 * close) - high) - low) / ((high - low) + 0.0001)) * dollar_volume), 20) / ts_sum(dollar_volume, 20))  incr {'v2019': -0.0238, 'v2020': 0.0037, 'v2021': -0.0156}  [unstable]
  rank(ts_mean((abs(returns) / dollar_volume), 20))  incr {'v2019': -0.0296, 'v2020': -0.0203, 'v2021': 0.0185}  [unstable]
  ts_max(returns, 20)  incr {'v2019': -0.0008, 'v2020': 0.0039, 'v2021': -0.0339}  [unstable]
  ts_corr(log((open / delay(close, 1))), log((close / open)), 20)  incr {'v2019': 0.0117, 'v2020': 0.0227, 'v2021': -0.0058}  [unstable]

== Previous round (1) ==
  [N1] OVN_SUM20 = ts_sum(log((open / delay(close, 1))), 20)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0028, 0.0151, -0.0145]
  [N1] INTRA_SUM20 = ts_sum(log((close / open)), 20)  -> correlated (rank correlation -0.85 with ROC20); incr Y1-Y3 [-0.0337, 0.0009, -0.0044]
  [N1] OVN_MINUS_INTRA10 = (ts_mean(log((open / delay(close, 1))), 10) - ts_mean(log((close / open)), 10))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0177, -0.0122, 0.0022]
  [N1] OVN_STD20 = ts_std(log((open / delay(close, 1))), 20)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0087, 0.017, -0.0495]
  [N1] OVN_INTRA_CORR20 = ts_corr(log((open / delay(close, 1))), log((close / open)), 20)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0117, 0.0227, -0.0058]
  [N2] AMIHUD20 = rank(ts_mean((abs(returns) / dollar_volume), 20))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0296, -0.0203, 0.0185]
  [N2] MAXRET20 = ts_max(returns, 20)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0008, 0.0039, -0.0339]
  [N2] RET_SKEW20 = ts_skew(returns, 20)  -> empty (constant or mostly missing on the training period)
  [N2] REL_VOL20 = ts_std(demean(returns), 20)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.009, 0.0044, -0.0515]
  [N2] DV_SHOCK5_60 = log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)))  -> checked_fail; incr Y1-Y3 [-0.023, -0.0148, -0.0165]; full-check gain per year [0.00013, 0.00148, -0.00216]
  [N2] PARK_VOL20 = (sqrt(ts_mean((log((high / low)) * log((high / low))), 20)) / (ts_std(returns, 20) + 0.0001))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0119, 0.0038, 0.0226]
  [N3] DOWN_DV_SHARE20 = (ts_sum(where((returns < 0), dollar_volume, 0), 20) / ts_sum(dollar_volume, 20))  -> correlated (rank correlation 0.85 with CNTN20); incr Y1-Y3 [0.0483, 0.0094, 0.0007]
  [N3] VW_RET10 = (ts_sum((returns * volume), 10) / ts_sum(volume, 10))  -> correlated (rank correlation -0.89 with ROC10); incr Y1-Y3 [-0.0201, 0.0078, -0.0054]
  [N3] ABSRET_VOL_CORR20 = ts_corr(abs(returns), volume, 20)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0084, -0.0087, 0.0038]
  [N3] RANK_PV_CORR10 = ts_corr(rank(volume), rank(returns), 10)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0179, 0.0141, 0.0064]
  [N3] CLV_DV20 = (ts_sum((((((2 * close) - high) - low) / ((high - low) + 0.0001)) * dollar_volume), 20) / ts_sum(dollar_volume, 20))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0238, 0.0037, -0.0156]

== Your task (round 2) ==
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
