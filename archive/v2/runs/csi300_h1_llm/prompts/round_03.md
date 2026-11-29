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
  AMIHUD_SHOCK5_60 = (rank(ts_mean((abs(returns) / (dollar_volume + 1)), 5)) - rank(ts_mean((abs(returns) / (dollar_volume + 1)), 60)))  (round 2; gain per year [0.00106, 0.00138, 4e-05])

Current validation Rank IC per year (Y1, Y2, Y3): 0.0274, 0.0401, 0.0227; mean 0.0301. Acceptance threshold: 0.0005.

== Hypothesis tree ==
  R (parent None, round 0): Alpha158 baseline (root) | tried 0, screened 0, accepted 0, best |incr| 0.0000
  N1 (parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns carry different information in A-shares: overnight gaps reflect news/retail o | tried 5, screened 2, accepted 0, best |incr| 0.0116, best gain -0.0001
      notes: Overnight/intraday split gave consistent-sign incremental IC (OVN_GAP_Z20 +0.008/+0.004/+0.005, OVN_MINUS_INTRA20 +0.021/+0.005/+0.008) but both failed the full check (gains <= 0); the 20-day overnight gap mean was unstable and the 5-day intraday mean is ~ROC5 (corr -0.88). The information looks mos
  N2 (parent R, round 1): Lottery-like and idiosyncratic risk characteristics (max daily return, return skewness, downside share of volatility, idiosyncratic volatili | tried 5, screened 2, accepted 1, best |incr| 0.0255, best gain +0.0013
      notes: Most productive node: cross-sectionally demeaned 20-day volatility (IVOL20_XS) accepted with strong negative incr IC in all years (-0.027/-0.012/-0.037) and gains +0.0021/+0.0006/+0.0013. Max return had same-sign incr IC but failed full check (likely redundant with IVOL once added); skewness measure
  N3 (parent R, round 1): Liquidity level and liquidity shocks measured in dollar terms and across the cross-section (Amihud illiquidity, size proxy, turnover surpris | tried 6, screened 1, accepted 0, best |incr| 0.0150
      notes: Liquidity levels were unstable (Amihud level and dollar-volume size flip sign in Y3); dollar-volume shock is ~VMA20 (corr -0.92). Only the Amihud shock (daily vs 20-day illiquidity rank difference) screened with weak positive incr IC (+0.002/+0.007/+0.004), suggesting shocks rather than levels carry
  N4 (parent N2, round 2): Beyond total idiosyncratic volatility, the split between systematic and idiosyncratic risk (co-movement with the cross-sectional market retu | tried 4, screened 2, accepted 0, best |incr| 0.0163, best gain +0.0005
  N5 (parent N3, round 2): Liquidity shocks and the sign-asymmetry of trading activity (how much dollar volume trades on down days versus up days, and price moves made | tried 4, screened 1, accepted 1, best |incr| 0.0159, best gain +0.0008
  N6 (parent R, round 2): Long-horizon price anchors (distance to the 52-week high/low and 12-1 month momentum) carry information beyond the <=60-day windows of Alpha | tried 4, screened 1, accepted 0, best |incr| 0.0123, best gain +0.0002

UCB suggestions (node, score): N2 0.0485, N5 0.0392, N4 0.0196, N3 0.0177, N6 0.0156, N1 0.0146

== Ledger: 28 candidates so far: unstable 12, checked_fail 6, correlated 5, accepted 2, weak 1, empty 1, screened 1 ==

Strongest incremental signals so far:
  rank(ts_std(demean(returns), 20))  incr {'v2019': -0.0274, 'v2020': -0.0118, 'v2021': -0.0373}  [accepted]
  rank(ts_max(returns, 20))  incr {'v2019': -0.0152, 'v2020': -0.012, 'v2021': -0.0293}  [checked_fail]
  ts_corr(returns, (returns - demean(returns)), 60)  incr {'v2019': 0.0231, 'v2020': 0.0093, 'v2021': 0.0166}  [checked_fail]
  ((rank(returns) - 0.5) * rank((dollar_volume / (ts_mean(dollar_volume, 60) + 1))))  incr {'v2019': 0.0217, 'v2020': 0.0136, 'v2021': 0.0125}  [correlated]
  (ts_sum(where((returns < 0), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1))  incr {'v2019': 0.0249, 'v2020': 0.0109, 'v2021': 0.0105}  [correlated]
  (rank(dollar_volume) - rank(ts_mean(dollar_volume, 20)))  incr {'v2019': -0.0233, 'v2020': -0.0137, 'v2021': -0.0079}  [correlated]
  (ts_std(demean(returns), 5) / (ts_std(demean(returns), 60) + 0.0001))  incr {'v2019': -0.0205, 'v2020': -0.0031, 'v2021': -0.0193}  [checked_fail]
  (rank(ts_mean((abs(returns) / (dollar_volume + 1)), 5)) - rank(ts_mean((abs(returns) / (dollar_volume + 1)), 60)))  incr {'v2019': 0.0192, 'v2020': 0.0132, 'v2021': 0.0059}  [accepted]

== Previous round (2) ==
  [N4] MKT_CORR60 = ts_corr(returns, (returns - demean(returns)), 60)  -> checked_fail; incr Y1-Y3 [0.0231, 0.0093, 0.0166]; full-check gain per year [-0.00018, -0.00017, -3e-05]
  [N4] MKT_BETA60 = (ts_cov(returns, (returns - demean(returns)), 60) / ((ts_std((returns - demean(returns)), 60) * ts_std((returns - demean(returns)), 60)) + 1e-08))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0055, -0.0026, -0.0062]
  [N4] IVOL_SHOCK5_60 = (ts_std(demean(returns), 5) / (ts_std(demean(returns), 60) + 0.0001))  -> checked_fail; incr Y1-Y3 [-0.0205, -0.0031, -0.0193]; full-check gain per year [0.00211, -0.00056, -0.0001]
  [N4] RANGE_VS_CLOSE_VOL20 = (rank(ts_mean(((high - low) / close), 20)) - rank(ts_std(returns, 20)))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0066, 0.0048, -0.0045]
  [N5] AMIHUD_SHOCK5_60 = (rank(ts_mean((abs(returns) / (dollar_volume + 1)), 5)) - rank(ts_mean((abs(returns) / (dollar_volume + 1)), 60)))  -> accepted; incr Y1-Y3 [0.0192, 0.0132, 0.0059]; full-check gain per year [0.00106, 0.00138, 4e-05]
  [N5] DOWN_DV_SHARE20 = (ts_sum(where((returns < 0), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1))  -> correlated (rank correlation 0.85 with CNTN20); incr Y1-Y3 [0.0249, 0.0109, 0.0105]
  [N5] VOL_WEIGHTED_RET5 = ts_sum(((returns * dollar_volume) / (ts_mean(dollar_volume, 20) + 1)), 5)  -> correlated (rank correlation -0.91 with ROC5); incr Y1-Y3 [-0.0131, -0.0075, -0.0159]
  [N5] ABN_DV_RET_XS = ((rank(returns) - 0.5) * rank((dollar_volume / (ts_mean(dollar_volume, 60) + 1))))  -> correlated (rank correlation 0.88 with VMA60); incr Y1-Y3 [0.0217, 0.0136, 0.0125]
  [N6] HIGH52_DIST = (close / ts_max(high, 252))  -> checked_fail; incr Y1-Y3 [0.0058, 0.0231, 0.0039]; full-check gain per year [0.00016, 0.00017, 0.00032]
  [N6] LOW52_DIST = log((close / ts_min(low, 252)))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0061, 0.0094, -0.0239]
  [N6] MOM_12_1 = ((delay(close, 20) / delay(close, 250)) - 1)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0154, 0.0255, -0.0039]
  [N6] DAYS_SINCE_HIGH252 = ts_argmax(close, 252)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0105, 0.0141, -0.0133]

== Your task (round 3) ==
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
