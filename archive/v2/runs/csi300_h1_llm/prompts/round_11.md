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
  QUIET_VOLUME10 = rank((ts_mean(where((abs(demean(returns)) < 0.01), dollar_volume, 0), 10) / (ts_mean(dollar_volume, 60) + 1)))  (round 5; gain per year [0.00058, 0.00114, 0.00057])
  IDIO_MOVE_SURPRISE20 = rank((abs(demean(returns)) / (ts_mean(abs(demean(returns)), 20) + 0.001)))  (round 8; gain per year [0.00105, 0.00051, 0.00033])

Current validation Rank IC per year (Y1, Y2, Y3): 0.0291, 0.0418, 0.0236; mean 0.0315. Acceptance threshold: 0.0005.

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
      notes: Gap continuation/reversal is weak and not a stable trait: 60d overnight-intraday correlation and its 10/60 shock flipped sign in Y3 (+0.0096/+0.0023/-0.0042; -0.0014/+0.0055/+0.0001); only the demeaned 20d covariance (+0.007/+0.002/+0.005) and gap follow-through mean (+0.008/+0.008/+0.0005) screened
  N11 (parent N2, round 4): Lottery preference shows up in co-skewness with the market and in the frequency (not the size) of extreme idiosyncratic up-days and the dept | tried 4, screened 3, accepted 0, best |incr| 0.0169, best gain -0.0001
      notes: Lottery frequency and tail shape give strong same-sign incr IC but no gain beyond IVOL20_XS: idio up-day count (-0.020/-0.007/-0.024) and 5% left-tail quantile (+0.011/+0.010/+0.028) failed full check (gains ~0 or negative); tail asymmetry screened (-0.012/-0.004/-0.015); co-skewness flipped sign. T
  N12 (parent R, round 4): A-share daily price limits (+/-10%) create attention and liquidity frictions: stocks that recently hit or closed near the limit, especially  | tried 4, screened 4, accepted 0, best |incr| 0.0180, best gain -0.0001
      notes: Price-limit proxies all screened with consistent negative incr IC (limit-up count -0.014/-0.008/-0.011, limit-down count -0.010/-0.007/-0.008, pinned-high -0.008/-0.008/-0.017, DV peak -0.021/-0.015/-0.018) yet full-check gains were negative (best +0.00013 in one year only); the limit/attention effe
  N13 (parent N2, round 5): Once the level of idiosyncratic risk is controlled for, the direction and consistency of recent idiosyncratic (market-demeaned) returns, sca | tried 4, screened 2, accepted 0, best |incr| 0.0160, best gain -0.0001
      notes: Direction of idiosyncratic returns is already in Alpha158 momentum/reversal: IDIO_IR20 (-0.94 with ROC20) and IDIO_REV5_SCALED60 (-0.96 with ROC5) were rejected as correlated; idio hit rate had same-sign incr IC (-0.016/-0.003/-0.016) but full-check gains ~0 (-0.0001/-0.0000/-0.0000); the 5/60 IR sh
  N14 (parent N5, round 5): Beyond the size of a liquidity shock, how strongly a stock's price moves co-vary with its trading activity (price-impact sensitivity) and wh | tried 4, screened 3, accepted 1, best |incr| 0.0141, best gain +0.0008
      notes: Volume conditioned on price behaviour works: QUIET_VOLUME10 (dollar volume on |idio|<1% days over 60d mean) accepted with incr +0.013/+0.010/+0.020 and gains +0.0006/+0.0011/+0.0006. Impact-sensitivity correlations (abs idio vs dollar volume) gave same-sign negative incr IC but ~0 gains; Amihud slop
  N15 (parent R, round 5): Stocks differ in how fast they incorporate market-wide information (price delay) and in the serial dependence of their own residual returns; | tried 5, screened 3, accepted 0, best |incr| 0.0146, best gain -0.0002
      notes: Price delay and residual autocorrelation give consistent negative incr IC (MKT_LAG_CORR60 -0.012/-0.002/-0.007, PRICE_DELAY_RATIO60 -0.018/-0.009/-0.017) but the full check was negative in all years (-0.0003/-0.0002/-0.0002); 20d idio autocorrelation was unstable; variance-ratio factor was invalid (
  N16 (parent N14, round 6): How a stock's trading activity is distributed across quiet versus large-move days (share of volume on quiet days, volume intensity on large- | tried 5, screened 2, accepted 0, best |incr| 0.0224, best gain +0.0000
      notes: Splitting volume between quiet and loud days gives strong incremental IC but no gain beyond QUIET_VOLUME10. QUIET_SHARE20 had +0.020/+0.008/+0.034 yet lost about -0.0001 in every year. LOUD_VOLUME10 had -0.026/-0.014/-0.027 with gains of about 0 (-0.00001/+0.00005/+0.00001). The 5/60 quiet-volume sh
  N17 (parent N2, round 6): The stability of idiosyncratic risk (volatility of volatility) and idiosyncratic volatility measured on high-activity days carry pricing inf | tried 4, screened 1, accepted 0, best |incr| 0.0166, best gain +0.0000
      notes: Vol-of-vol and idio vol on high-activity days add nothing beyond IVOL20_XS. IDIO_VOLVOL60 was unstable (Y3 +0.0008). HIVOL_DAY_IVOL20 screened negative (-0.018/-0.008/-0.023), but its gains were about 0. The median/mean abs-idio ratio was unstable. The range-minus-IVOL difference was structurally id
  N18 (parent R, round 6): Trading frictions visible in daily bars, namely the frequency of near-zero return days (Lesmond-style illiquidity) and the persistent positi | tried 5, screened 3, accepted 0, best |incr| 0.0094, best gain -0.0002
      notes: Daily-bar friction proxies are weak or unstable. The zero-return frequency flipped sign in Y2. The zero-return 10/60 shock screened only weakly (+0.006/+0.000/+0.003). CLOSE_VWAP_MEAN10 had negative incremental IC, but its full-check gains were mixed (-0.0003/-0.0016/+0.0014). CLOSE_VWAP_Z20 was abo
  N19 (parent N14, round 7): Beyond how much trades on quiet days, the kind of quiet day matters: volume on small down moves versus small up moves (quiet distribution ve | tried 3, screened 1, accepted 0, best |incr| 0.0194, best gain -0.0009
      notes: Kind of quiet day did not help: the only measurable test, NARROW_RANGE_VOLUME10 (range<2% volume over 60d mean), had strong positive incr IC (+0.017/+0.008/+0.034) but clearly negative full-check gains in every year (-0.0007/-0.0007/-0.0014), likely competing with QUIET_VOLUME10. The down/up quiet s
  N20 (parent N5, round 7): Following Campbell-Grossman-Wang, idiosyncratic returns made on low-volume days (liquidity-driven) reverse, while those made on high-volume  | tried 4, screened 3, accepted 0, best |incr| 0.0141, best gain +0.0000
      notes: The Campbell-Grossman-Wang volume-conditioned reversal is weak beyond Alpha158 momentum: low-volume idio returns had almost no incr IC (-0.005/-0.000/-0.001). High-volume idio returns had strong same-sign incr IC (-0.020/-0.008/-0.015) but gains of about 0 (+0.0001/+0.0000/-0.0000). The low-high spr
  N21 (parent R, round 7): The lead-lag dynamics between trading activity and returns inside each stock form a persistent trait that prices returns: whether yesterday' | tried 4, screened 2, accepted 0, best |incr| 0.0154, best gain +0.0001
      notes: The volume-return lead-lag is not a stable trait: volume-leads-return correlations flipped sign at both 20d and 60d. Attention response (yesterday's |idio| vs today's volume) had negative incr IC (-0.019/-0.014/-0.010) but negative gains. Volume autocorrelation was nearly zero in Y3 (-0.0003) and it
  N22 (parent N14, round 8): Volume that trades when the close settles near the day's average price, or when the market as a whole falls, reflects patient or defensive l | tried 3, screened 2, accepted 0, best |incr| 0.0146, best gain +0.0000
      notes: Patient/defensive volume adds nothing beyond QUIET_VOLUME10: CALM_CLOSE_VOLUME10B had same-sign positive incr IC (+0.006/+0.011/+0.013) but full-check gains ~0 (-0.00002/+0.00001/+0.00002); market-down volume share flipped sign in Y3; market-down volume intensity had negative incr IC (-0.016/-0.008/
  N23 (parent N9, round 8): Wick structure and the intraday share of volatility over several weeks show persistent selling or buying pressure and where information arri | tried 4, screened 3, accepted 0, best |incr| 0.0177, best gain -0.0005
      notes: Wick and intraday-share signals are strong in incr IC but do not convert: UPPER_SHADOW20 (-0.020/-0.003/-0.030) gave mixed gains (-0.0007/+0.0004/-0.0012); shadow imbalance flipped sign; INTRADAY_VOL_SHARE20 (-0.010/-0.008/-0.012) and PATH_EFFICIENCY10 (-0.010/-0.006/-0.001, weak Y3) screened but we
  N24 (parent R, round 8): The most recent day's idiosyncratic move, together with how surprising it is in size and how much volume came with it, predicts next-day rev | tried 3, screened 1, accepted 1, best |incr| 0.0135, best gain +0.0006
      notes: Size surprise works, direction does not: IDIO_MOVE_SURPRISE20 (today's |idio| over its 20d mean) accepted with incr -0.019/-0.011/-0.011 and gains +0.0011/+0.0005/+0.0003; raw idio return is ~KMID (0.89) and idio return x turnover flipped sign. Further surprise measures (range, multi-day, volume-rel
  N25 (parent N24, round 9): Surprise in the size of activity, not only today's idiosyncratic close move, predicts next-day returns: an unusually wide range, a sustained | tried 4, screened 2, accepted 0, best |incr| 0.0164, best gain +0.0002
      notes: Activity-size surprise beyond IDIO_MOVE_SURPRISE20 does not convert. RANGE_SURPRISE20 had strong same-sign incr IC (-0.018/-0.009/-0.022) but lost about -0.0013 in every year. The 5-day mean of the 60d idio surprise was mixed (+0.0007/-0.0002/+0.0001). MOVE_WITHOUT_VOLUME20 was structurally identica
  N26 (parent N2, round 9): Idiosyncratic risk measured at a lower frequency or in a rank-robust way captures persistent risk that the daily 20-day IVOL misses, and the | tried 3, screened 2, accepted 0, best |incr| 0.0220
      notes: Lower-frequency and robust idio risk still carries signal. IVOL_WEEKLY60 (std of demeaned 5-day returns) screened with -0.012/-0.007/-0.028, and the median-to-std ratio of idio moves screened weakly positive (+0.009/+0.004/+0.001). Neither was full-checked. The rank-based vol was ~IVOL20_XS (0.89). 
  N27 (parent R, round 9): The stability and trend of a stock's trading activity (how erratic its dollar volume is, and whether its share of market trading is rising)  | tried 4, screened 4, accepted 0, best |incr| 0.0174, best gain +0.0001
      notes: Dollar-volume stability and trend all screened, but the signal fades in Y3. DV_CV20 (-0.024/-0.025/-0.003) gave small mixed gains (+0.0003/+0.0002/-0.0001). LOGDV_STD60 gained about 0. LOGDV_SLOPE20 (-0.024/-0.019/-0.003) and DV_RANK_SHIFT20_120 (-0.015/-0.011/-0.022, the most stable) screened but w
  N28 (parent N26, round 10): Idiosyncratic risk measured over multi-day horizons or with robust quantiles captures persistent risk (and slow price drift) that daily 20-d | tried 5, screened 4, accepted 0, best |incr| 0.0193, best gain -0.0001
  N29 (parent N27, round 10): Cross-sectional rank measures of trading activity (a stock's share of index trading) are more stable than raw dollar-volume dispersion. Erra | tried 5, screened 4, accepted 0, best |incr| 0.0213, best gain -0.0001
  N30 (parent R, round 10): How a stock behaves on market-stress days (relative return and co-movement on days when the equal-weighted index falls versus rises) is a pe | tried 4, screened 1, accepted 0, best |incr| 0.0048

UCB suggestions (node, score): N2 0.0491, N5 0.0399, N14 0.0381, N24 0.0379, N26 0.0264, N16 0.0260

== Over-used sub-formulas (any candidate containing one is rejected) ==
  ((close / open) - 1)
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(dollar_volume, 60) + 1)
  log((dollar_volume + 1))
  ts_std(demean(returns), 20)

== Ledger: 127 candidates so far: checked_fail 36, unstable 32, screened 27, correlated 14, unoriginal 5, too_complex 5, accepted 4, weak 2, empty 1, invalid 1 ==

Strongest incremental signals so far:
  rank(ts_std(demean(returns), 20))  incr {'v2019': -0.0274, 'v2020': -0.0118, 'v2021': -0.0373}  [accepted]
  rank((ts_mean(where((abs(demean(returns)) > 0.03), dollar_volume, 0), 10) / (ts_mean(dollar_volume, 60) + 1)))  incr {'v2019': -0.0255, 'v2020': -0.0143, 'v2021': -0.0273}  [checked_fail]
  rank(ts_std(rank(returns), 20))  incr {'v2019': -0.021, 'v2020': -0.0066, 'v2021': -0.0384}  [correlated]
  rank(ts_zscore(rank(dollar_volume), 60))  incr {'v2019': -0.0273, 'v2020': -0.0166, 'v2021': -0.0202}  [correlated]
  rank((ts_sum(where((abs(demean(returns)) < 0.01), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1)))  incr {'v2019': 0.0195, 'v2020': 0.0084, 'v2021': 0.0341}  [checked_fail]
  rank(ts_std(rank(dollar_volume), 20))  incr {'v2019': -0.0265, 'v2020': -0.0183, 'v2021': -0.0137}  [checked_fail]
  rank((ts_mean(where((((high - low) / close) < 0.02), dollar_volume, 0), 10) / (ts_mean(dollar_volume, 60) + 1)))  incr {'v2019': 0.0166, 'v2020': 0.0081, 'v2021': 0.0335}  [checked_fail]
  rank(ts_std(demean(pct_change(close, 2)), 40))  incr {'v2019': -0.0174, 'v2020': -0.0069, 'v2021': -0.0337}  [correlated]

== Previous round (10) ==
  [N28] IVOL_WEEKLY120 = rank(ts_std(demean(pct_change(close, 5)), 120))  -> checked_fail; incr Y1-Y3 [-0.01, -0.006, -0.0292]; full-check gain per year [-3e-05, -7e-05, -4e-05]
  [N28] IVOL_2DAY40 = rank(ts_std(demean(pct_change(close, 2)), 40))  -> correlated (rank correlation 0.81 with IVOL20_XS); incr Y1-Y3 [-0.0174, -0.0069, -0.0337]
  [N28] IDIO_IQR60 = rank((ts_quantile(demean(returns), 60, 0.9) - ts_quantile(demean(returns), 60, 0.1)))  -> checked_fail; incr Y1-Y3 [-0.0142, -0.0061, -0.0311]; full-check gain per year [4e-05, -0.00042, -0.00014]
  [N28] IDIO_VARRATIO60 = (rank(ts_std(demean(pct_change(close, 5)), 60)) - rank(ts_std(demean(returns), 60)))  -> screened; incr Y1-Y3 [0.0117, 0.0029, 0.0114]
  [N28] IDIO_ABS_MEDIAN60 = rank(ts_median(abs(demean(returns)), 60))  -> screened; incr Y1-Y3 [-0.0098, -0.0032, -0.0294]
  [N29] DV_RANK_STD20 = rank(ts_std(rank(dollar_volume), 20))  -> checked_fail; incr Y1-Y3 [-0.0265, -0.0183, -0.0137]; full-check gain per year [-0.0012, -0.0009, -0.00014]
  [N29] DV_RANK_SLOPE10 = rank(ts_slope(rank(dollar_volume), 10))  -> screened; incr Y1-Y3 [-0.0106, -0.0022, -0.0133]
  [N29] DV_RANK_Z60 = rank(ts_zscore(rank(dollar_volume), 60))  -> correlated (rank correlation -0.92 with VMA60); incr Y1-Y3 [-0.0273, -0.0166, -0.0202]
  [N29] DV_MEDIAN5_120 = rank((ts_median(dollar_volume, 5) / (ts_median(dollar_volume, 120) + 1)))  -> checked_fail; incr Y1-Y3 [-0.0187, -0.0147, -0.019]; full-check gain per year [2e-05, -0.00013, -3e-05]
  [N29] DV_MIN_MAX20 = rank((ts_min(dollar_volume, 20) / (ts_max(dollar_volume, 20) + 1)))  -> screened; incr Y1-Y3 [0.0223, 0.016, 0.0034]
  [N30] MKT_DOWN_IDIO60 = rank(ts_mean(where(((returns - demean(returns)) < -0.01), demean(returns), 0), 60))  -> screened; incr Y1-Y3 [0.0022, 0.004, 0.0047]
  [N30] MKT_UP_IDIO60 = rank(ts_mean(where(((returns - demean(returns)) > 0.01), demean(returns), 0), 60))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0019, -0.0033, -0.007]
  [N30] DOWN_UP_CORR_GAP60 = rank((ts_corr(returns, min((returns - demean(returns)), 0), 60) - ts_corr(returns, max((returns - demean(returns)), 0), 60)))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0159, 0.0036, -0.0023]
  [N30] DOWNSIDE_BETA120 = rank((ts_cov(returns, min((returns - demean(returns)), 0), 120) / ((ts_std(min((returns - demean(returns)), 0), 120) * ts_std(min((returns - demean(returns)), 0), 120)) + 1e-06)))  -> too_complex (size 30 / depth 9 (max 40 / 8))

== Your task (round 11) ==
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
