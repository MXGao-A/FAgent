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
  years. Up to 3 factors can join per round: the best first, each further one re-checked on top of it.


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
      notes: Systematic/idiosyncratic split added little beyond IVOL20_XS: market correlation (60d) had strong same-sign incr IC (+0.023/+0.009/+0.017) but full-check gains were all slightly negative; market beta and range-vs-close vol flipped sign; the 5/60 IVOL shock helped only Y1 (+0.0021) and hurt Y2/Y3, so
  N5 (parent N3, round 2): Liquidity shocks and the sign-asymmetry of trading activity (how much dollar volume trades on down days versus up days, and price moves made | tried 4, screened 1, accepted 1, best |incr| 0.0159, best gain +0.0008
      notes: Liquidity shocks work, activity asymmetry is mostly already in Alpha158: AMIHUD_SHOCK5_60 accepted (incr +0.019/+0.013/+0.006, gains +0.0011/+0.0014/+0.0000), while down-day dollar-volume share (~CNTN20, 0.85), volume-weighted return (~ROC5, -0.91) and abnormal-volume x return (~VMA60, 0.88) were re
  N6 (parent R, round 2): Long-horizon price anchors (distance to the 52-week high/low and 12-1 month momentum) carry information beyond the <=60-day windows of Alpha | tried 4, screened 1, accepted 0, best |incr| 0.0123, best gain +0.0002
      notes: Long-horizon anchors are unstable in validation: 52-week high distance was the only one with same-sign incr IC (+0.006/+0.023/+0.004) and gave small positive gains (+0.0002/+0.0002/+0.0003) below threshold; 52-week low distance, 12-1 momentum and days-since-high all flipped sign in Y3.
  N7 (parent N2, round 3): Beyond the level of idiosyncratic volatility, its shape (downside vs upside share, extreme-day concentration and the change versus a longer  | tried 5, screened 1, accepted 0, best |incr| 0.0107, best gain -0.0000
      notes: IVOL shape adds nothing beyond IVOL20_XS: downside share of idio vol had same-sign incr IC (+0.014/+0.006/+0.013) but full-check gains ~0 (0/-0.0001/-0.0000); extreme-day concentration and 60d idio skew flipped sign in Y3; max-net-IVOL and IVOL trend were structurally identical to IVOL20_XS (similar
  N8 (parent N5, round 3): Price-impact shocks measured with intraday range and split by direction (impact on down days versus up days) add to the accepted close-to-cl | tried 4, screened 2, accepted 0, best |incr| 0.0139, best gain -0.0000
      notes: Range-based and direction-split price impact is redundant with AMIHUD_SHOCK5_60 and SUMN20: range-impact shock had strong incr IC (+0.019/+0.007/+0.013) but negative gains in all years; down-day impact share correlated 0.84 with SUMN20; impact-return correlation gave mixed tiny gains (-0.0001/+0.000
  N9 (parent R, round 3): Intraday price-path structure aggregated over weeks (where the close sits within the daily range, and whether volume accompanies intraday ve | tried 5, screened 3, accepted 0, best |incr| 0.0097, best gain +0.0001
      notes: Intraday path structure is weak but not empty: overnight-intraday return correlation (20d) screened with consistent positive incr IC (+0.011/+0.007/+0.003) and intraday-return/volume correlation screened negative (-0.009/-0.004/-0.002); close-location mean had negative incr IC but failed full check 
  N10 (parent N9, round 4): The co-movement between a stock's overnight gap and its subsequent intraday move (continuation vs reversal of gaps) is a persistent stock tr | tried 4, screened 2, accepted 0, best |incr| 0.0053
  N11 (parent N2, round 4): Lottery preference shows up in co-skewness with the market and in the frequency (not the size) of extreme idiosyncratic up-days and the dept | tried 4, screened 3, accepted 0, best |incr| 0.0169, best gain -0.0001
  N12 (parent R, round 4): A-share daily price limits (+/-10%) create attention and liquidity frictions: stocks that recently hit or closed near the limit, especially  | tried 4, screened 4, accepted 0, best |incr| 0.0180, best gain -0.0001

UCB suggestions (node, score): N2 0.0487, N5 0.0395, N12 0.0216, N11 0.0205, N4 0.0199, N3 0.0180

== Over-used sub-formulas (any candidate containing one is rejected) ==
  ((close / open) - 1)
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))

== Ledger: 54 candidates so far: unstable 19, checked_fail 14, screened 8, correlated 6, unoriginal 3, accepted 2, weak 1, empty 1 ==

Strongest incremental signals so far:
  rank(ts_std(demean(returns), 20))  incr {'v2019': -0.0274, 'v2020': -0.0118, 'v2021': -0.0373}  [accepted]
  rank(ts_max(returns, 20))  incr {'v2019': -0.0152, 'v2020': -0.012, 'v2021': -0.0293}  [checked_fail]
  rank((ts_max(dollar_volume, 5) / (ts_median(dollar_volume, 60) + 1)))  incr {'v2019': -0.0209, 'v2020': -0.0147, 'v2021': -0.0184}  [checked_fail]
  ts_sum((demean(returns) > 0.05), 20)  incr {'v2019': -0.0201, 'v2020': -0.0067, 'v2021': -0.0241}  [checked_fail]
  ts_corr(returns, (returns - demean(returns)), 60)  incr {'v2019': 0.0231, 'v2020': 0.0093, 'v2021': 0.0166}  [checked_fail]
  rank(ts_quantile(demean(returns), 60, 0.05))  incr {'v2019': 0.011, 'v2020': 0.01, 'v2021': 0.0276}  [checked_fail]
  ((rank(returns) - 0.5) * rank((dollar_volume / (ts_mean(dollar_volume, 60) + 1))))  incr {'v2019': 0.0217, 'v2020': 0.0136, 'v2021': 0.0125}  [correlated]
  (ts_sum(where((returns < 0), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1))  incr {'v2019': 0.0249, 'v2020': 0.0109, 'v2021': 0.0105}  [correlated]

== Previous round (4) ==
  [N10] OVN_INTRA_CORR60 = ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 60)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0096, 0.0023, -0.0042]
  [N10] OVN_INTRA_COV_XS20 = rank(ts_cov(demean(((open / delay(close, 1)) - 1)), demean(((close / open) - 1)), 20))  -> screened; incr Y1-Y3 [0.007, 0.002, 0.0049]
  [N10] GAP_FOLLOW_THROUGH20 = ts_mean((sign(((open / delay(close, 1)) - 1)) * ((close / open) - 1)), 20)  -> screened; incr Y1-Y3 [0.0076, 0.0077, 0.0005]
  [N10] OVN_INTRA_CORR_SHOCK10_60 = (ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 10) - ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 60))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0014, 0.0055, 0.0001]
  [N11] COSKEW60 = ts_corr(demean(returns), signed_power((returns - demean(returns)), 2), 60)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0052, -0.0033, -0.0095]
  [N11] LOTTERY_CNT20 = ts_sum((demean(returns) > 0.05), 20)  -> checked_fail; incr Y1-Y3 [-0.0201, -0.0067, -0.0241]; full-check gain per year [0.00016, -0.00077, -6e-05]
  [N11] LEFT_TAIL_Q60_XS = rank(ts_quantile(demean(returns), 60, 0.05))  -> checked_fail; incr Y1-Y3 [0.011, 0.01, 0.0276]; full-check gain per year [1e-05, -0.00015, -0.0001]
  [N11] TAIL_ASYM60 = (ts_quantile(demean(returns), 60, 0.95) + ts_quantile(demean(returns), 60, 0.05))  -> screened; incr Y1-Y3 [-0.0122, -0.0035, -0.0152]
  [N12] LIMIT_UP_CNT20 = ts_sum((returns > 0.095), 20)  -> checked_fail; incr Y1-Y3 [-0.0136, -0.008, -0.0113]; full-check gain per year [-4e-05, -0.00013, -8e-05]
  [N12] LIMIT_DOWN_CNT20 = ts_sum((returns < -0.095), 20)  -> screened; incr Y1-Y3 [-0.0102, -0.0071, -0.0075]
  [N12] PINNED_HIGH_UP5 = ts_mean(where((returns > 0.05), (close > (high - (0.001 * close))), 0), 5)  -> screened; incr Y1-Y3 [-0.0083, -0.0076, -0.0167]
  [N12] ATTENTION_DV_PEAK5_60 = rank((ts_max(dollar_volume, 5) / (ts_median(dollar_volume, 60) + 1)))  -> checked_fail; incr Y1-Y3 [-0.0209, -0.0147, -0.0184]; full-check gain per year [-0.00045, -0.00042, 0.00013]

== Your task (round 5) ==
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
