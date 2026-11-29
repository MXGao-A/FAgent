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
  MKT_CORR60 = ts_corr(returns, (returns - demean(returns)), 60)  (round 2; gain per year [0.00133, -0.00025, 0.00093])
  DVSHOCK_XS5 = demean(log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))))  (round 5; gain per year [0.00189, 0.00171, 0.00081])

Current validation Rank IC per year (Y1, Y2, Y3): 0.0475, 0.0842, 0.0391; mean 0.0569. Acceptance threshold: 0.0005.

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
      notes: Lagged and dynamic co-movement did not add to MKT_CORR60. The lagged market correlation was negative in all 3 years (-0.026/-0.003/-0.006) but its full-check gain was negative every year. The 20d-minus-120d correlation shift was positive in all 3 years (+0.016/+0.005/+0.018) but its gain was concent
  N8 (parent N4, round 3): Where the close sits inside the daily range, weighted by that day's volume, measures accumulation versus distribution by informed traders; t | tried 3, screened 0, accepted 0, best |incr| 0.0124
      notes: Close-location-in-range features (volume-weighted CLV20, CLV-volume correlation, |ret|-volume correlation) all flipped sign across years, with |incr| <= 0.025 (-0.025/+0.003/-0.016 for VW_CLOSE_LOC20). Intraday accumulation/distribution proxies from OHLC add no stable information beyond the KSFT/KLO
  N9 (parent R, round 3): The path structure of returns (short-term autocorrelation, variance ratio, and range-based versus close-to-close volatility) reflects price  | tried 3, screened 0, accepted 0, best |incr| 0.0069
      notes: Path-structure features were weak and unstable: 60d autocorrelation (-0.007/+0.001/+0.012), variance ratio 5/60 (-0.012/-0.012/+0.020) and range-to-close volatility (-0.002/+0.008/+0.015) all changed sign. Y3 was opposite to Y1 each time, the same Y3 regime flip seen in N1/N2/N6.
  N10 (parent N5, round 4): Co-movement with the market is asymmetric. Correlation measured on market-down days (downside co-movement) and at a weekly frequency (less e | tried 4, screened 0, accepted 0, best |incr| 0.0103
      notes: Asymmetric/weekly co-movement added nothing beyond MKT_CORR60: downside correlation was rejected as a near-copy (rho 0.88 with MKT_CORR60; incr +0.004/-0.005/+0.032), and upside correlation (+0.015/-0.005/+0.011), weekly 120d correlation (-0.012/-0.008/+0.026) and range commonality (-0.003/-0.011/+0
  N11 (parent R, round 4): A-share daily price limits (+/-10%) create distinct events. Frequent limit-up hits attract retail lottery demand and then reverse, limit-dow | tried 4, screened 3, accepted 0, best |incr| 0.0174, best gain +0.0003
      notes: Price-limit event counts are the most sign-stable family so far: limit-up count 60d (-0.011/-0.012/-0.019), failed limit-up 60d (-0.017/-0.016/-0.019) and net limit count 120d (-0.008/-0.011/-0.021) were negative in all years. But full-check gains were tiny or mixed (best +0.0002/+0.0005/+0.0002, me
  N12 (parent N2, round 4): The dollar-volume shock (5d/60d) is consistently negative, but on its own it overlaps the VMA/VSTD features. Conditioning the shock on the d | tried 4, screened 3, accepted 0, best |incr| 0.0256, best gain -0.0002
      notes: Conditioning the dollar-volume shock on the 5d return direction weakened it. The signed shock (-0.001/-0.011/-0.001) and the down-only shock (-0.017/-0.001/-0.002) passed the screen but were close to the 0.003 floor. DV autocorrelation flipped in Y3 (-0.033/-0.044/+0.006). The normalised 60d DV tren
  N13 (parent N5, round 5): Beyond return co-movement, a stock's exposure to market-wide liquidity and volatility shocks is a priced systematic risk: stocks whose turno | tried 4, screened 0, accepted 0, best |incr| 0.0134
  N14 (parent N12, round 5): A dollar-volume shock matters most when it is idiosyncratic and not explained by a price move. Turnover that rises relative to the market an | tried 4, screened 4, accepted 1, best |incr| 0.0281, best gain +0.0015
  N15 (parent R, round 5): Short-horizon reversal in A-shares works through the idiosyncratic part of returns: the past-week return relative to the cross-section, scal | tried 4, screened 0, accepted 0, best |incr| 0.0119

UCB suggestions (node, score): N14 0.0518, N5 0.0403, N12 0.0293, N4 0.0230, N3 0.0228, N2 0.0218

== Over-used sub-formulas (any candidate containing one is rejected) ==
  (returns - demean(returns))

== Ledger: 63 candidates so far: unstable 38, checked_fail 12, correlated 8, accepted 2, screened 2, empty 1 ==

Strongest incremental signals so far:
  decay_linear(ts_zscore(log(dollar_volume), 60), 10)  incr {'v2019': -0.0419, 'v2020': -0.0225, 'v2021': -0.02}  [checked_fail]
  (ts_slope(log(dollar_volume), 60) / (ts_std(log(dollar_volume), 60) + 1e-06))  incr {'v2019': -0.0216, 'v2020': -0.003, 'v2021': -0.0523}  [checked_fail]
  ts_corr(log(dollar_volume), delay(log(dollar_volume), 1), 60)  incr {'v2019': -0.0325, 'v2020': -0.0444, 'v2021': 0.0064}  [unstable]
  (ts_sum(where((returns < 0), dollar_volume, 0), 20) / ts_sum(dollar_volume, 20))  incr {'v2019': 0.0483, 'v2020': 0.0094, 'v2021': 0.0007}  [correlated]
  (ts_max(volume, 20) / (ts_sum(volume, 20) + 1))  incr {'v2019': -0.0359, 'v2020': -0.0328, 'v2021': 0.0106}  [unstable]
  ts_std(demean(returns), 20)  incr {'v2019': -0.009, 'v2020': 0.0044, 'v2021': -0.0515}  [unstable]
  demean(log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))))  incr {'v2019': -0.0233, 'v2020': -0.0151, 'v2021': -0.0166}  [accepted]
  log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)))  incr {'v2019': -0.023, 'v2020': -0.0148, 'v2021': -0.0165}  [checked_fail]

== Previous round (5) ==
  [N13] DV_COMMONALITY60 = ts_corr(delta(log(dollar_volume), 1), delta((log(dollar_volume) - demean(log(dollar_volume))), 1), 60)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0141, -0.0054, 0.0314]
  [N13] LIQ_BETA60 = ts_corr(returns, delta((log(dollar_volume) - demean(log(dollar_volume))), 1), 60)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0341, -0.0168, -0.0073]
  [N13] VOL_BETA60 = ts_corr(returns, delta((log((high / low)) - demean(log((high / low)))), 1), 60)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0216, -0.0259, 0.006]
  [N13] RANGE_MKTVOL_CORR60 = ts_corr(log((high / low)), ts_mean((log((high / low)) - demean(log((high / low)))), 5), 60)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0109, -0.0167, 0.0041]
  [N14] DVSHOCK_XS5 = demean(log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))))  -> accepted; incr Y1-Y3 [-0.0233, -0.0151, -0.0166]; full-check gain per year [0.00189, 0.00171, 0.00081]
  [N14] DVSHOCK_PER_VOL5 = (log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))) - log(((ts_std(returns, 5) + 0.001) / (ts_std(returns, 60) + 0.001))))  -> checked_fail; incr Y1-Y3 [-0.0128, -0.0085, -0.0035]; full-check gain per year [-0.00367, 0.00057, -0.00163]
  [N14] DV_ZSCORE_DECAY10 = decay_linear(ts_zscore(log(dollar_volume), 60), 10)  -> checked_fail; incr Y1-Y3 [-0.0419, -0.0225, -0.02]; full-check gain per year [0.00242, 0.00018, -0.00184]
  [N14] QUIET_VOLUME20 = (ts_sum(where((abs(returns) < ts_median(abs(returns), 20)), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1))  -> checked_fail; incr Y1-Y3 [0.0249, 0.0246, 0.0009]; full-check gain per year [-0.00059, -0.00043, 5e-05]
  [N15] RESID_REV5_SCALED = (ts_sum(demean(returns), 5) / (ts_std(demean(returns), 60) + 0.001))  -> correlated (rank correlation -0.97 with ROC5); incr Y1-Y3 [-0.0086, -0.0002, -0.0097]
  [N15] RESID_REV_DECAY10 = decay_linear(demean(returns), 10)  -> correlated (rank correlation -0.97 with MA10); incr Y1-Y3 [-0.0131, 0.0033, -0.0037]
  [N15] RESID_MOM_CONSIST20 = (ts_mean((demean(returns) > 0), 20) - 0.5)  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0229, 0.0048, -0.0176]
  [N15] RESID_SKEW_BASED_REV = (ts_sum(demean(returns), 5) * (ts_max(abs(demean(returns)), 5) / (ts_sum(abs(demean(returns)), 5) + 0.0001)))  -> correlated (rank correlation -0.97 with ROC5); incr Y1-Y3 [-0.0065, 0.0009, -0.0041]

== Your task (round 6) ==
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
