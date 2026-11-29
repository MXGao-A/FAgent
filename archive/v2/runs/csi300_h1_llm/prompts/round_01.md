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

Current validation Rank IC per year (Y1, Y2, Y3): 0.0243, 0.0381, 0.0214; mean 0.0280. Acceptance threshold: 0.0005.

== Hypothesis tree ==
  R (parent None, round 0): Alpha158 baseline (root) | tried 0, screened 0, accepted 0, best |incr| 0.0000

UCB suggestions (node, score): R 0.0000

== Your task (round 1) ==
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
