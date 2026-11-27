You are a quantitative researcher mining formulaic alpha factors for China A-shares. The model already
uses all 158 Alpha158 factors; your job is to find factors that add information ON TOP of them.

Setting (fixed):
- Universe: CSI 300 index members on each day (point-in-time). Daily data.
- Target: return from the close of day t+1 to the close of day t+2 (1-day holding), from factors known at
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
  IVOL20_XS = rank(ts_std(demean(returns), 20))  (round 1; gain per year [0.00205, 0.0006, 0.00125])

Current validation Rank IC per year (Y1, Y2, Y3): 0.0264, 0.0387, 0.0227; mean 0.0293. Acceptance threshold: 0.0005.

== Hypothesis tree ==
  R (parent None, round 0): Alpha158 baseline (root) | tried 0, screened 0, accepted 0, best |incr| 0.0000
  N1 (parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns carry different information in A-shares: overnight gaps reflect news/retail o | tried 5, screened 2, accepted 0, best |incr| 0.0116, best gain -0.0001
  N2 (parent R, round 1): Lottery-like and idiosyncratic risk characteristics (max daily return, return skewness, downside share of volatility, idiosyncratic volatili | tried 5, screened 2, accepted 1, best |incr| 0.0255, best gain +0.0013
  N3 (parent R, round 1): Liquidity level and liquidity shocks measured in dollar terms and across the cross-section (Amihud illiquidity, size proxy, turnover surpris | tried 6, screened 1, accepted 0, best |incr| 0.0150

UCB suggestions (node, score): N2 0.0482, N3 0.0175, N1 0.0143, R 0.0067

== Ledger: 16 candidates so far: unstable 7, checked_fail 3, correlated 2, weak 1, empty 1, accepted 1, screened 1 ==

Strongest incremental signals so far:
  rank(ts_std(demean(returns), 20))  incr {'v2019': -0.0274, 'v2020': -0.0118, 'v2021': -0.0373}  [accepted]
  rank(ts_max(returns, 20))  incr {'v2019': -0.0152, 'v2020': -0.012, 'v2021': -0.0293}  [checked_fail]
  (rank(dollar_volume) - rank(ts_mean(dollar_volume, 20)))  incr {'v2019': -0.0233, 'v2020': -0.0137, 'v2021': -0.0079}  [correlated]
  (ts_sum(log((open / delay(close, 1))), 20) - ts_sum(log((close / open)), 20))  incr {'v2019': 0.0212, 'v2020': 0.0054, 'v2021': 0.0081}  [checked_fail]
  rank(ts_mean(((close / open) - 1), 5))  incr {'v2019': -0.0164, 'v2020': -0.0018, 'v2021': -0.0137}  [correlated]
  log((ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-10))  incr {'v2019': -0.0172, 'v2020': -0.0088, 'v2021': 0.0019}  [unstable]
  (ts_std(min(returns, 0), 20) / (ts_std(returns, 20) + 0.0001))  incr {'v2019': 0.0102, 'v2020': -0.0001, 'v2021': 0.0094}  [unstable]
  ts_zscore((open / delay(close, 1)), 20)  incr {'v2019': 0.0083, 'v2020': 0.0043, 'v2021': 0.0046}  [checked_fail]

== Previous round (1) ==
  [N1] OVN_GAP_MEAN20 = ts_mean(((open / delay(close, 1)) - 1), 20)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0011, 0.0017, -0.0052]
  [N1] OVN_GAP_Z20 = ts_zscore((open / delay(close, 1)), 20)  -> checked_fail; incr Y1-Y3 [0.0083, 0.0043, 0.0046]; full-check gain per year [-0.00018, 6e-05, -0.00025]
  [N1] OVN_MINUS_INTRA20 = (ts_sum(log((open / delay(close, 1))), 20) - ts_sum(log((close / open)), 20))  -> checked_fail; incr Y1-Y3 [0.0212, 0.0054, 0.0081]; full-check gain per year [0.00014, -0.00045, -0.00069]
  [N1] OVN_INTRA_VOLRATIO20 = (ts_std(((open / delay(close, 1)) - 1), 20) / (ts_std(((close / open) - 1), 20) + 0.0001))  -> weak (mean |incremental Rank IC| 0.0026 < 0.003); incr Y1-Y3 [0.0024, 0.0024, 0.0028]
  [N1] INTRA_MEAN5_XS = rank(ts_mean(((close / open) - 1), 5))  -> correlated (rank correlation -0.88 with ROC5); incr Y1-Y3 [-0.0164, -0.0018, -0.0137]
  [N2] MAXRET20_XS = rank(ts_max(returns, 20))  -> checked_fail; incr Y1-Y3 [-0.0152, -0.012, -0.0293]; full-check gain per year [-0.00046, -0.00071, -0.00116]
  [N2] RET_SKEW20 = ts_skew(returns, 20)  -> empty (constant or mostly missing on the training period)
  [N2] DOWNVOL_SHARE20 = (ts_std(min(returns, 0), 20) / (ts_std(returns, 20) + 0.0001))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0102, -0.0001, 0.0094]
  [N2] IVOL20_XS = rank(ts_std(demean(returns), 20))  -> accepted; incr Y1-Y3 [-0.0274, -0.0118, -0.0373]; full-check gain per year [0.00205, 0.0006, 0.00125]
  [N2] REL_RET_SKEW60 = ts_skew(demean(returns), 60)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0103, 0.0002, -0.0003]
  [N3] AMIHUD20 = log((ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-10))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0172, -0.0088, 0.0019]
  [N3] AMIHUD_SHOCK = (rank((abs(returns) / (dollar_volume + 1))) - rank(ts_mean((abs(returns) / (dollar_volume + 1)), 20)))  -> screened; incr Y1-Y3 [0.0018, 0.0069, 0.0036]
  [N3] DV_SIZE_XS = rank(log((ts_mean(dollar_volume, 20) + 1)))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0057, 0.005, -0.0219]
  [N3] DV_SHOCK_XS = (rank(dollar_volume) - rank(ts_mean(dollar_volume, 20)))  -> correlated (rank correlation -0.92 with VMA20); incr Y1-Y3 [-0.0233, -0.0137, -0.0079]
  [N3] RANGE_VOL_CORR20 = ts_corr(((high - low) / close), log((volume + 1)), 20)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0075, -0.0118, 0.0022]
  [N3] ABSRET_VOL_CORR20 = ts_corr(abs(returns), log((dollar_volume + 1)), 20)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.003, -0.0063, -0.0035]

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
