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
  TAIL_DV_WEIGHT60 = (ts_sum(where((abs(returns) > 0.07), dollar_volume, 0), 60) / (ts_sum(dollar_volume, 60) + 1e-06))  (round 9; gain per year [-0.00183, 0.00368, 0.00106])
  DV_ARGMAX60_XS = demean(ts_argmax(dollar_volume, 60))  (round 9; gain per year [0.00083, -0.00033, 0.00147])
  WIDE_RANGE_DV_WEIGHT60 = (ts_sum(where(((high / low) > 1.09), dollar_volume, 0), 60) / (ts_sum(dollar_volume, 60) + 1e-06))  (round 10; gain per year [0.00143, 0.00183, 0.0001])
  TAIL_DV_WEIGHT120 = (ts_sum(where((abs(returns) > 0.07), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1e-06))  (round 10; gain per year [0.00105, 0.0007, 0.00081])
  WIDE_RANGE_DV_WEIGHT250 = (ts_sum(where(((high / low) > 1.09), dollar_volume, 0), 250) / (ts_sum(dollar_volume, 250) + 1e-06))  (round 12; gain per year [0.00029, 0.00072, 0.00073])
  SEASON_RET20_1Y_XS = demean(delay(pct_change(close, 20), 232))  (round 13; gain per year [2e-05, 0.00142, 0.00045])
  INFO_DISCRETE120_XS = demean((sign(pct_change(close, 120)) * (ts_mean((returns < 0), 120) - ts_mean((returns > 0), 120))))  (round 14; gain per year [0.00104, 0.00049, 0.00027])
  SEASON_RET40_1Y_XS = demean(delay(pct_change(close, 40), 212))  (round 14; gain per year [0.00053, 0.00134, -0.00032])
  SEASON_RET20_LAG222_RANK = rank(delay(pct_change(close, 20), 222))  (round 16; gain per year [0.00059, 0.00088, 0.00059])
  COND_REV5_XS = demean((ts_corr(pct_change(close, 5), delay(pct_change(close, 5), 5), 120) * pct_change(close, 5)))  (round 17; gain per year [0.00339, 0.00216, 0.00174])
  COND_DVSHOCK40_XS = demean((ts_corr(delay(log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 40))), 5), pct_change(close, 5), 120) * log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 40)))))  (round 18; gain per year [0.00089, 0.00032, 0.00047])
  COND_REV10_W200_XS = demean((ts_corr(pct_change(close, 10), delay(pct_change(close, 10), 10), 200) * pct_change(close, 10)))  (round 19; gain per year [0.00057, 0.00208, 0.00062])
  COND_REV3_XS = demean((ts_corr(pct_change(close, 3), delay(pct_change(close, 3), 3), 120) * pct_change(close, 3)))  (round 19; gain per year [0.00055, 0.00074, 0.0003])

Current validation Rank IC per year (Y1, Y2, Y3): 0.0568, 0.0998, 0.0473; mean 0.0680. Acceptance threshold: 0.0005.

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
      notes: All 4 liquidity/volatility-beta factors were unstable: DV commonality (+0.014/-0.005/+0.031), liquidity beta (+0.034/-0.017/-0.007), range-vol beta (+0.022/-0.026/+0.006) and range-market-vol corr (+0.011/-0.017/+0.004). Each flipped sign in Y2, so exposure to market liquidity/volatility shocks adds
  N14 (parent N12, round 5): A dollar-volume shock matters most when it is idiosyncratic and not explained by a price move. Turnover that rises relative to the market an | tried 4, screened 4, accepted 1, best |incr| 0.0281, best gain +0.0015
      notes: All 4 passed the screen, and the cross-sectionally demeaned DV shock (5d/60d) was accepted (incr -0.023/-0.015/-0.017, gain +0.0019/+0.0017/+0.0008). The raw version failed, so removing the market-wide volume component is what mattered. Scaling by return volatility and decayed DV z-scores had strong
  N15 (parent R, round 5): Short-horizon reversal in A-shares works through the idiosyncratic part of returns: the past-week return relative to the cross-section, scal | tried 4, screened 0, accepted 0, best |incr| 0.0119
      notes: Residual short-term reversal is the same thing as ROC5/MA10: 3 of 4 factors had rho -0.97 with them. The non-correlated one, the residual up-day share over 20d, flipped sign (-0.023/+0.005/-0.018). Using idiosyncratic returns adds nothing beyond the Alpha158 reversal features.
  N16 (parent N14, round 6): The idiosyncratic (cross-sectionally demeaned) dollar-volume shock predicts negatively at other horizons as well. The medium-horizon shock ( | tried 5, screened 2, accepted 0, best |incr| 0.0193, best gain +0.0000
      notes: Longer-horizon idiosyncratic DV shocks were unstable: XS20/120 (-0.008/+0.001/-0.036) and XS60/252 (-0.004/+0.018/-0.027) flipped in Y2. Persistence (20d mean of daily XS shock, -0.010/-0.005/-0.037) and 20d max (-0.020/-0.016/-0.022) were sign-stable but failed the full check (gains -0.0023/-0.0006
  N17 (parent R, round 6): The level of trading liquidity (average log dollar volume, a size/attention proxy) is priced in CSI 300. Large, heavily traded names underpe | tried 4, screened 0, accepted 0, best |incr| 0.0259
      notes: Liquidity level shows the usual Y3 regime flip: LIQ_LEVEL60 +0.033/+0.030/-0.034, LIQ_LEVEL252_RANK +0.037/+0.026/-0.032. Liquidity instability (-0.038/-0.044/+0.004) and the 120d rank trend (-0.017/+0.016/-0.029) also changed sign. There is no stable size or attention level effect in CSI 300 beyond
  N18 (parent N11, round 6): Price-limit events are sign-stable but weak as plain counts. They should matter more when weighted by how far they stand out from the cross- | tried 4, screened 0, accepted 0, best |incr| 0.0130
      notes: Cross-sectional or volume weighting did not stabilise price-limit events. Near-limit-up count (+0.001/-0.003/-0.037), limit-up DV surge (-0.013/+0.001/-0.019) and the big-move asymmetry (+0.003/+0.026/-0.031) all flipped, with the signal mostly in Y3. The up-spike unwind was a copy of ROC5 (rho 0.83
  N19 (parent N14, round 7): The negative effect of the idiosyncratic turnover shock comes from attention or noise trading that is not justified by information. So the p | tried 3, screened 1, accepted 0, best |incr| 0.0179, best gain -0.0023
      notes: Netting the idiosyncratic DV shock against volatility or range shocks did not help. Netting out volatility kept the sign (-0.011/-0.005/-0.002) but lost most of the signal, and the full-check gain was negative every year (-0.0028/-0.0016/-0.0025). Netting out range flipped in Y2. The median-based sh
  N20 (parent N4, round 7): Abnormal volume (relative to the stock's own 60d norm) on down days versus up days, demeaned across stocks, separates distribution from accu | tried 3, screened 2, accepted 0, best |incr| 0.0177, best gain +0.0000
      notes: Direction-conditioned abnormal volume (vs own 60d norm) was mostly negative but did not add to the model. Down-day abnormal volume was sign-stable (-0.009/-0.009/-0.036) but its gain was concentrated in Y3 (-0.0028/-0.0006/+0.0020). Up-day abnormal volume flipped in Y2. The signed asymmetry rank gav
  N21 (parent R, round 7): Short-term changes in price impact (Amihud illiquidity shock) and volume-price decoupling (heavy trading on quiet-price days) show liquidity | tried 3, screened 1, accepted 0, best |incr| 0.0115, best gain -0.0032
      notes: Price-impact and decoupling shocks were weak. The Amihud shock decayed from +0.024 to -0.002 (unstable), quiet-day abnormal volume was ~0 in Y1 and -0.037 in Y3 (unstable), and the range shock was sign-stable (-0.016/-0.011/-0.007) but had clearly negative gains (-0.0032/-0.0048/-0.0014), i.e. it du
  N22 (parent N14, round 8): The idiosyncratic turnover effect is a broad family: measured at other short horizons or as a smoothed z-score, the cross-sectionally demean | tried 5, screened 1, accepted 0, best |incr| 0.0244, best gain -0.0009
      notes: The idiosyncratic turnover family is saturated by DVSHOCK_XS5. The decayed z-score (rho 0.91) and the rank-change 5/60 (rho 0.92) were near-copies, and the 1d/20d shock was VMA20 (rho -0.99). DVTREND_XS60 flipped in Y2 (-0.020/+0.002/-0.050). The 10/120 shock was sign-stable (-0.017/-0.009/-0.023) b
  N23 (parent N3, round 8): Returns earned on high-volume days reverse and returns earned on low-volume days persist (Gervais-Kaniel-Mingelgrin, Llorente et al.). So th | tried 4, screened 0, accepted 0, best |incr| 0.0133
      notes: Returns split by high vs low volume days (Gervais/Llorente) flipped sign in Y2 every time: HIVOL_RET20 -0.031/+0.010/-0.017, the high-low gap at 20d and 60d (XS) behaved the same way, and abnormal-volume-weighted returns gave -0.034/+0.014/-0.020. The volume-conditioned return signal is regime-depen
  N24 (parent R, round 8): A turnover-weighted reference price (the average cost basis of recent holders) creates disposition-effect selling pressure: stocks trading w | tried 4, screened 0, accepted 0, best |incr| 0.0217
      notes: Turnover-weighted cost-basis gaps are moving-average distance in disguise: close/VWAP20 had rho -0.98 with MA20 and close/VWAP60 had rho -0.98 with MA60. The VWAP-vs-MA gaps had rho 0.80/0.84 with CORR20/CORR60 and flipped in Y3 (-0.045/-0.027/+0.007). With the vwap proxy there is no separate dispos
  N25 (parent N5, round 9): The idiosyncratic share of total volatility (idio std over total std), and how it changes, measures how far a stock is priced on firm-specif | tried 4, screened 3, accepted 0, best |incr| 0.0174, best gain +0.0004
      notes: Idiosyncratic volatility share was mostly negative but weak. IDIO_SHARE20 (-0.019/-0.001/-0.012) and the XS rank of idio vol 60/252 (-0.003/-0.003/-0.020) passed the screen near the floor. The 20/120 share change flipped in Y2. The idio abs-move ratio 10/60 (-0.029/-0.010/-0.013) failed the full che
  N26 (parent R, round 9): When the volume peak happened (days since the highest dollar-volume day) and where price sat on that day show whether an attention episode i | tried 5, screened 1, accepted 1, best |incr| 0.0237, best gain +0.0007
      notes: Volume-peak timing worked only when demeaned across stocks at 60d. DV_ARGMAX60_XS was accepted (incr -0.019/-0.009/-0.026, gain +0.0008/-0.0003/+0.0015). The raw 20d argmax and argmin, the price-peak gap and the sign of the peak-day return all flipped sign, usually in Y3. The 20d argmin was strong i
  N27 (parent N11, round 9): Price-limit events are sign-stable but weak as counts. Measuring how close a stock's large moves come to the limit, as a continuous intensit | tried 4, screened 2, accepted 1, best |incr| 0.0151, best gain +0.0010
      notes: Of the continuous tail-intensity measures, only the dollar-volume share traded on |ret|>7% days was accepted (incr -0.004/-0.011/-0.029, gain -0.0018/+0.0037/+0.0011). Return-magnitude intensities (up-tail sum, net tail sum, close fade after a limit-up probe) had their signal almost entirely in Y3 a
  N28 (parent N26, round 10): How old the latest attention episode is, measured against the cross-section over longer windows or by other markers of an episode (biggest a | tried 5, screened 1, accepted 0, best |incr| 0.0257, best gain -0.0001
      notes: Longer or alternative attention-episode timing did not add to DV_ARGMAX60_XS. DV_ARGMAX120_XS kept the sign (-0.011/-0.001/-0.026) but its full-check gain was ~0 (-0.0001/-0.0003/+0.0002). The 60d argmin, the |ret| and range argmax, and the peak magnitude (max/median, -0.040/-0.052/+0.015) all flipp
  N29 (parent N27, round 10): The turnover share traded on extreme days is the useful form of tail events. Splitting it by direction, extending the window, defining extre | tried 5, screened 2, accepted 2, best |incr| 0.0170, best gain +0.0011
      notes: The turnover share traded on extreme days is the most productive family: TAIL_DV_WEIGHT120 (gain +0.0011/+0.0007/+0.0008) and WIDE_RANGE_DV_WEIGHT60 (gain +0.0014/+0.0018/+0.0001) were both accepted. Splitting by direction failed: the up-tail share was a copy of TAIL_DV_WEIGHT60 (rho 0.87) and the d
  N30 (parent R, round 10): The shape of a stock's turnover distribution (skewness, tail spread, median versus mean) captures how bursty its trading is. Bursty, spike-p | tried 4, screened 0, accepted 0, best |incr| 0.0225
      notes: Turnover distribution shape is strong in Y1/Y2 but flips in Y3 every time: log-DV skew 60d XS (-0.012/-0.040/+0.020), skew 120d (-0.020/-0.031/+0.012), median/mean (+0.026/+0.061/-0.019), q90/q10 spread (-0.032/-0.035/+0.002). Burstiness of turnover is regime-dependent, the same Y3 flip seen in N17 
  N31 (parent N29, round 11): The turnover share traded on extreme days works because it marks speculative event trading. Other definitions of an event day (opening gaps, | tried 5, screened 2, accepted 0, best |incr| 0.0157, best gain +0.0002
      notes: Other event-day definitions did not add to the accepted tail shares. The 9.5% limit share over 120d was sign-stable (-0.011/-0.006/-0.026) but its gain was ~0 (-0.0003/+0.0001/-0.0001). The 120d wide-range share was stable (-0.010/-0.002/-0.035) but its gains were too small (+0.0000/+0.0004/+0.0002)
  N32 (parent N29, round 11): How recent the event trading is, and whether event days ended with a real price move, matters as well as how much there was. A recent rise i | tried 4, screened 0, accepted 0, best |incr| 0.0091
      notes: Recency and direction of event trading added nothing. The 20-minus-120 shift was a structural copy of TAIL_DV_WEIGHT120 (sim 1.00). The flat-but-wide share (-0.002/+0.004/-0.019), the tail peak age (-0.000/+0.010/-0.028) and the signed tail share 120d (-0.008/+0.014/-0.034) all flipped in Y2, with t
  N33 (parent R, round 11): How the intraday session reacts to the overnight gap (continuation versus gap filling) shows whether overnight demand is informed. Stocks wh | tried 5, screened 2, accepted 0, best |incr| 0.0103, best gain +0.0001
      notes: The gap-reaction family was weak. The overnight-intraday correlation was positive in Y1/Y2 only: the 60d version flipped in Y3 (+0.014/+0.008/-0.006), and the 120d XS version passed the screen but its Y3 gain was -0.0016. The gap-fill share was stable (-0.002/-0.014/-0.015), but its gains were ~0. O
  N34 (parent N29, round 12): The turnover share on extreme days measures speculative event trading. It should work at a full-year horizon, with a softer 5% threshold, an | tried 5, screened 2, accepted 1, best |incr| 0.0180, best gain +0.0006
      notes: Only the 250d wide-range (>9%) turnover share was accepted (incr -0.012/-0.008/-0.034, gain +0.0003/+0.0007/+0.0007). The 250d |ret|>7% share was sign-stable (-0.004/-0.015/-0.034) but its gain was too small (-0.0001/+0.0002/+0.0004). The softer 5% return threshold and the 7% range threshold at 30d 
  N35 (parent N26, round 12): The age of the latest attention episode, relative to the cross-section, is the useful signal. Measuring the peak on smoothed dollar volume ( | tried 4, screened 3, accepted 0, best |incr| 0.0237, best gain +0.0001
      notes: Smoothed volume-peak ages were sign-stable but did not add to DV_ARGMAX60_XS. DV5_ARGMAX60_XS (-0.029/-0.019/-0.023) gained +0.0002/+0.0003/-0.0001 and DV3_ARGMAX90_XS (-0.016/-0.028/-0.027) gained -0.0007/+0.0010/+0.0001. The 40d raw argmax passed the screen but was weak in Y1/Y2 (-0.004/-0.008/-0.
  N36 (parent R, round 12): How a stock's cross-sectional standing behaves over time carries information that is not in raw-return statistics. This covers how often it  | tried 5, screened 0, accepted 0, best |incr| 0.0113
      notes: Cross-sectional standing statistics failed everywhere. Extreme-rank frequency (+0.010/-0.029/+0.024), top-minus-bottom net (+0.001/+0.031/-0.050), rank std (+0.015/+0.019/-0.044) and the return-DV rank correlation (-0.031/+0.013/-0.016) all flipped sign, usually in Y3 like the volatility and MAX fea
  N37 (parent N34, round 13): The turnover share on event days works because it marks speculative trading. Days whose price action itself was rejected (long upper or lowe | tried 5, screened 0, accepted 0, best |incr| 0.0148
      notes: Rejected-price-action turnover shares failed. Upper-shadow DV share 120d (-0.021/+0.005/-0.021) and 250d (-0.021/+0.001/-0.021) flipped weakly in Y2. Lower-shadow share flipped (+0.008/-0.006/-0.029). The 3-sigma surprise share was strong in Y1 only (-0.036/-0.009/+0.000). The fade-day share was too
  N38 (parent N26, round 13): The age of the attention episode matters more when the episode was large relative to the stock's long-run norm. A peak defined against a one | tried 4, screened 1, accepted 0, best |incr| 0.0256, best gain -0.0004
      notes: Magnitude-weighted peak age was a copy of DV_ARGMAX60_XS (rho 0.88). Peak relative to the 250d mean was sign-stable (-0.026/-0.012/-0.012) but its gain was negative (+0.0002/-0.0004/-0.0008). The 60-minus-250 argmax rank difference flipped in Y3. The 250d z-score argmax was invalid (look-back 310). 
  N39 (parent R, round 13): A-share returns and turnover have annual seasonality (earnings-report calendars, holiday effects, the same firm-specific events each year).  | tried 4, screened 3, accepted 1, best |incr| 0.0102, best gain +0.0006
      notes: Annual seasonality produced an accepted factor: SEASON_RET20_1Y_XS (incr +0.005/+0.020/+0.006, gain +0.0000/+0.0014/+0.0005), positive, i.e. same-period-last-year returns persist. The 5d versions were negative and failed (gains ~0), because they cover the week before the year-ago target window, not 
  N40 (parent N39, round 14): Seasonality works when the lagged window lines up with the coming holding period a year ago, and it should also show up at quarterly lags (t | tried 5, screened 2, accepted 1, best |incr| 0.0207, best gain +0.0005
      notes: Annual seasonality works only when the lagged window ends exactly one year ago: SEASON_RET40_1Y_XS (lag 212, look-back 252) was accepted (incr +0.015/+0.045/+0.002, gain +0.0005/+0.0013/-0.0003). The 5d forward-aligned window (-0.009/-0.006/+0.003), quarterly lags (-0.003/+0.030/-0.010) and seasonal
  N41 (parent N29, round 14): The turnover share on event days works because it marks speculative trading. Defining event days relative to the cross-section (top 5% |retu | tried 5, screened 0, accepted 0, best |incr| 0.0108
      notes: Cross-sectional event definitions (rank(|ret|) or rank(high/low) > 0.95) came back empty: all 4 were constant or mostly missing in training, so rank-threshold conditions inside where() do not work in this engine. TAIL_DV_SHARE90 was a copy of TAIL_DV_WEIGHT120 (rho 0.89), with its signal almost all 
  N42 (parent R, round 14): How a past return was earned matters: momentum built from many small moves (continuous information, 'frog in the pan') persists, while momen | tried 5, screened 1, accepted 1, best |incr| 0.0125, best gain +0.0006
      notes: Information discreteness worked at 120d when demeaned: INFO_DISCRETE120_XS was accepted (incr -0.011/-0.008/-0.003, gain +0.0010/+0.0005/+0.0003). The raw 60d version flipped (+0.003/-0.008/-0.002). Path efficiency was ROC/SUMD in disguise (rho 0.95), and the jump-share momentum flipped in Y2 (-0.01
  N43 (parent N40, round 15): Same-period-last-year persistence is a firm-specific calendar effect (earnings reports, recurring events). It should show at other window le | tried 4, screened 1, accepted 0, best |incr| 0.0207, best gain +0.0004
      notes: Other year-ago window lengths did not add to the accepted seasonal factors. SEASON_RET10_1Y_XS (lag 242, i.e. the year-ago first two weeks) was sign-stable but NEGATIVE (-0.010/-0.014/-0.013), gain +0.0002/+0.0006/+0.0006 (mean just under threshold). The 60d version was positive in Y1/Y2 only (+0.02
  N44 (parent N42, round 15): Momentum built from many small moves persists while momentum from a few large moves reverses. The accepted 120d measure should also hold at  | tried 4, screened 0, accepted 0, best |incr| 0.0070
      notes: Information discreteness works only at 120d. The 250d (+0.015/-0.012/-0.024), 180d (-0.009/-0.005/+0.000), skip-20 100d (-0.007/+0.012/+0.012) and DV-weighted 120d (+0.013/-0.027/+0.021) versions all flipped sign. INFO_DISCRETE120_XS looks like an isolated hit, not a broad family; do not expand furt
  N45 (parent N29, round 15): Speculative event trading is also captured by how often event days happen over a full year (a count, not turnover-weighted), and by a strict | tried 3, screened 1, accepted 0, best |incr| 0.0186, best gain +0.0003
      notes: Event-day frequency (counts) does not beat turnover-weighted shares. The 250d wide-range frequency was a copy of WIDE_RANGE_DV_WEIGHT250 (rho 0.92), the 250d |ret|>7% frequency flipped (+0.004/-0.003/-0.043, signal mostly Y3). The stricter 12% wide-range DV share 250d was sign-stable (-0.008/-0.017/
  N46 (parent N40, round 16): Same-period-last-year persistence comes from the year-ago weeks just after the aligned holding window (t-241 to t-212), while the year-ago f | tried 5, screened 4, accepted 1, best |incr| 0.0303, best gain +0.0007
      notes: The year-ago weeks after the aligned window carry the seasonal signal: the 20d return at lag 222 was positive in all years (+0.028/+0.049/+0.014). The rank form was accepted (gain +0.0006/+0.0009/+0.0006) but the demeaned form failed (gain about -0.0002 every year), so the rank transform matters. Th
  N47 (parent N29, round 16): Turnover traded on days with an intraday probe toward the price limit (high far above or low far below the previous close) marks speculative | tried 4, screened 0, accepted 0, best |incr| 0.0149
      notes: Turnover share on intraday limit-probe days failed. The up-probe (-0.007/+0.003/-0.040) and down-probe (+0.007/-0.009/-0.032) 120d shares flipped sign in Y2, with most of the signal in Y3. The combined 250d probe share was a copy of WIDE_RANGE_DV_WEIGHT250 (rho 0.88), and the 7% wide-range 120d XS s
  N48 (parent R, round 16): Firm-specific recurring events (earnings reports, annual meetings, dividend dates) bring turnover and volatility bursts at the same time eac | tried 4, screened 1, accepted 0, best |incr| 0.0107
      notes: Seasonal turnover and volatility bursts were mostly unstable. Year-ago DV level (+0.003/-0.015/+0.020), year-ago wide-range DV (+0.004/+0.004/-0.010) and year-ago DV max (-0.011/-0.013/+0.018) all flipped sign. Only the year-ago relative range (lag 232, 20d, vs the 250d mean) was sign-stable and pos
  N49 (parent N46, round 17): Same-period-last-year persistence is a firm-specific calendar effect, so the character of the year-ago window should persist as well as its  | tried 5, screened 0, accepted 0, best |incr| 0.0244
      notes: The character of the year-ago window adds nothing beyond its return. The year-ago intraday return (rho 0.84), the vol-adjusted return (rho 0.97) and the excess-trend return (rho 0.90; incr +0.022/+0.023/+0.023) were copies of SEASON_RET20_LAG222_RANK. The year-ago up-day share (+0.021/+0.033/-0.016)
  N50 (parent N29, round 17): Speculative event trading shows best as the turnover share on event days. An event defined against the stock's own normal range (range more  | tried 3, screened 0, accepted 0, best |incr| 0.0176
      notes: Range-surprise event shares relative to the stock's own norm went over the depth limit (depth 9-10), so they were never tested. The joint wide-range plus |ret|>5% share was a copy of WIDE_RANGE_DV_WEIGHT250 (rho 0.93, incr -0.008/-0.012/-0.032). Event-share definitions are exhausted unless they are 
  N51 (parent R, round 17): Short-term reversal strength differs by stock: stocks whose weekly returns have reversed in the past (negative serial correlation of 5d retu | tried 3, screened 1, accepted 1, best |incr| 0.0240, best gain +0.0024
      notes: Conditional reversal gave the largest gain so far: COND_REV5_XS (120d serial correlation of 5d returns times the current 5d return) was accepted with incr -0.022/-0.030/-0.014 and gain +0.0034/+0.0022/+0.0017. The daily-return version (1d autocorrelation times the 5d sum) flipped (+0.004/+0.007/-0.0
  N52 (parent N51, round 18): Stock-specific reversal strength also works at other horizons and on market-adjusted returns: a past return weighted by the stock's own esti | tried 4, screened 0, accepted 0, best |incr| 0.0057
      notes: Conditional reversal did not carry over to other horizons or idiosyncratic returns. The 10d version with a 240d window was invalid (look-back 260). COND_REV20_XS flipped (+0.001/-0.002/-0.016), and the demeaned-return 5d version flipped (+0.000/-0.004/-0.006). The bare weekly autocorrelation was a s
  N53 (parent N14, round 18): How a stock's price has responded after its own past turnover shocks differs by stock. The historical correlation between a lagged turnover  | tried 2, screened 1, accepted 1, best |incr| 0.0120, best gain +0.0006
      notes: Stock-specific response to past turnover shocks worked: COND_DVSHOCK40_XS was accepted (incr -0.019/-0.008/-0.010, gain +0.0009/+0.0003/+0.0005). Scaling COND_REV5 by the DV shock was a structural copy (sim 0.93). The conditioning idea (historical corr of lagged shock with return, times current shoc
  N54 (parent R, round 18): Intraday mean reversion and microstructure bounce (two-day range small relative to one-day ranges, negative autocorrelation of intraday retu | tried 3, screened 1, accepted 0, best |incr| 0.0067, best gain -0.0008
      notes: Intraday mean-reversion and bounce features failed. The 2-day/1-day range ratio at 20d flipped (+0.019/-0.015/-0.013), and the 60d version was sign-stable but small (-0.003/-0.014/-0.003) with negative gains every year (-0.0003/-0.0015/-0.0006). The intraday-return autocorrelation flipped in Y3 (-0.
  N55 (parent N51, round 19): Stock-specific reversal strength (serial correlation of past multi-day returns times the current return) also holds at nearby horizons (3d,  | tried 5, screened 3, accepted 2, best |incr| 0.0179, best gain +0.0011
  N56 (parent N53, round 19): How each stock's price has responded to its own past shocks applies beyond the 5/40 turnover shock: to 10/60 and 5/20 turnover shocks and to | tried 3, screened 1, accepted 0, best |incr| 0.0141, best gain +0.0005
  N57 (parent R, round 19): Long-horizon trend quality (how linear the 120d log-price path is, signed by trend direction), the time since the 250d high, and the asymmet | tried 3, screened 0, accepted 0, best |incr| 0.0118

UCB suggestions (node, score): N55 0.0617, N29 0.0608, N46 0.0541, N14 0.0523, N51 0.0487, N26 0.0475

== Over-used sub-formulas (any candidate containing one is rejected) ==
  (abs(returns) > 0.07)
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60))
  (ts_sum(dollar_volume, 120) + 1e-06)
  (ts_sum(dollar_volume, 60) + 1e-06)
  log((high / low))
  log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)))

== Ledger: 236 candidates so far: unstable 124, checked_fail 40, correlated 33, accepted 15, empty 6, screened 6, unoriginal 4, too_complex 4, invalid 3, checked_redundant 1 ==

Strongest incremental signals so far:
  demean(delay(pct_change(close, 20), 222))  incr {'v2019': 0.0278, 'v2020': 0.0488, 'v2021': 0.0142}  [checked_fail]
  rank(delay(pct_change(close, 20), 222))  incr {'v2019': 0.0278, 'v2020': 0.0488, 'v2021': 0.0142}  [accepted]
  demean((delay(pct_change(close, 20), 222) - delay(pct_change(close, 10), 242)))  incr {'v2019': 0.0325, 'v2020': 0.0438, 'v2021': 0.0136}  [checked_fail]
  demean(delay(pct_change(close, 30), 212))  incr {'v2019': 0.0258, 'v2020': 0.0581, 'v2021': 0.0056}  [correlated]
  decay_linear(ts_zscore(log(dollar_volume), 60), 10)  incr {'v2019': -0.0419, 'v2020': -0.0225, 'v2021': -0.02}  [checked_fail]
  demean(ts_std(log(dollar_volume), 60))  incr {'v2019': -0.0379, 'v2020': -0.0439, 'v2021': 0.0041}  [unstable]
  demean(log((ts_max(dollar_volume, 60) / (ts_median(dollar_volume, 60) + 1e-06))))  incr {'v2019': -0.0402, 'v2020': -0.0518, 'v2021': 0.0149}  [unstable]
  (ts_slope(log(dollar_volume), 60) / (ts_std(log(dollar_volume), 60) + 1e-06))  incr {'v2019': -0.0216, 'v2020': -0.003, 'v2021': -0.0523}  [checked_fail]

== Previous round (19) ==
  [N55] COND_REV10_W200_XS = demean((ts_corr(pct_change(close, 10), delay(pct_change(close, 10), 10), 200) * pct_change(close, 10)))  -> accepted; incr Y1-Y3 [-0.0011, -0.0219, -0.004]; full-check gain per year [0.00057, 0.00208, 0.00062]
  [N55] COND_REV3_XS = demean((ts_corr(pct_change(close, 3), delay(pct_change(close, 3), 3), 120) * pct_change(close, 3)))  -> accepted; incr Y1-Y3 [-0.0187, -0.0239, -0.0112]; full-check gain per year [0.00055, 0.00074, 0.0003]
  [N55] COND_REV5_VWAP_XS = demean((ts_corr(pct_change(vwap, 5), delay(pct_change(vwap, 5), 5), 120) * pct_change(vwap, 5)))  -> correlated (rank correlation 0.90 with COND_REV5_XS); incr Y1-Y3 [-0.0172, -0.018, -0.0103]
  [N55] COND_REV5_DECAY_XS = demean((ts_corr(pct_change(close, 5), delay(pct_change(close, 5), 5), 120) * decay_linear(returns, 5)))  -> correlated (rank correlation 0.83 with COND_REV5_XS); incr Y1-Y3 [-0.0173, -0.0216, -0.0083]
  [N55] COND_REV5_W60_XS = demean((ts_corr(pct_change(close, 5), delay(pct_change(close, 5), 5), 60) * pct_change(close, 5)))  -> checked_fail; incr Y1-Y3 [-0.0198, -0.0134, -0.0034]; full-check gain per year [0.00233, -0.00049, -0.00048]
  [N56] COND_DVSHOCK10_60_XS = demean((ts_corr(delay(log((ts_mean(dollar_volume, 10) / ts_mean(dollar_volume, 60))), 10), pct_change(close, 10), 120) * log((ts_mean(dollar_volume, 10) / ts_mean(dollar_volume, 60)))))  -> checked_fail; incr Y1-Y3 [-0.0117, -0.0192, -0.0115]; full-check gain per year [0.00042, 0.00064, 0.00042]
  [N56] COND_DVSHOCK20_XS = demean((ts_corr(delay(log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 20))), 5), pct_change(close, 5), 120) * log((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 20)))))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0052, 0.011, -0.0101]
  [N56] COND_RANGESHOCK40_XS = demean((ts_corr(delay((ts_mean((high / low), 5) / ts_mean((high / low), 40)), 5), pct_change(close, 5), 120) * (ts_mean((high / low), 5) / ts_mean((high / low), 40))))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0274, 0.0104, -0.0174]
  [N57] TREND_QUALITY120_XS = demean((ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120))))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0126, 0.0473, -0.0246]
  [N57] HIGH_AGE250_XS = demean(ts_argmax(close, 250))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0299, 0.0339, -0.0294]
  [N57] SEMIVOL_RATIO120_XS = demean(log(((ts_std(where((returns > 0), returns, 0), 120) + 1e-06) / (ts_std(where((returns < 0), returns, 0), 120) + 1e-06))))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0089, 0.0359, -0.0212]

== Your task (round 20) ==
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
