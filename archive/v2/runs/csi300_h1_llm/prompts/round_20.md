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
  IVOL10_X_IDIOILLIQ20 = (rank(ts_std(demean(returns), 10)) * rank(ts_mean((abs(demean(returns)) / (dollar_volume + 1)), 20)))  (round 12; gain per year [0.00057, 0.00059, 0.00069])

Current validation Rank IC per year (Y1, Y2, Y3): 0.0296, 0.0424, 0.0243; mean 0.0321. Acceptance threshold: 0.0005.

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
      notes: Multi-day and robust idio risk keeps strong incr IC but does not convert beyond IVOL20_XS: IVOL_WEEKLY120 (-0.010/-0.006/-0.029) lost slightly in all years (-0.00003/-0.00007/-0.00004); IDIO_IQR60 (-0.014/-0.006/-0.031) gains +0.00004/-0.0004/-0.0001; IVOL_2DAY40 was correlated 0.81 with IVOL20_XS. 
  N29 (parent N27, round 10): Cross-sectional rank measures of trading activity (a stock's share of index trading) are more stable than raw dollar-volume dispersion. Erra | tried 5, screened 4, accepted 0, best |incr| 0.0213, best gain -0.0001
      notes: Rank-based activity measures screen strongly but compete with VMA/VSTD and the accepted liquidity factors: DV_RANK_STD20 (-0.027/-0.018/-0.014) lost clearly (-0.0012/-0.0009/-0.0001); DV_MEDIAN5_120 (-0.019/-0.015/-0.019) gained ~0; DV_RANK_Z60 correlated -0.92 with VMA60. DV_MIN_MAX20 (+0.022/+0.01
  N30 (parent R, round 10): How a stock behaves on market-stress days (relative return and co-movement on days when the equal-weighted index falls versus rises) is a pe | tried 4, screened 1, accepted 0, best |incr| 0.0048
      notes: Market-stress behaviour is weak: MKT_DOWN_IDIO60 screened only marginally (+0.002/+0.004/+0.005); MKT_UP_IDIO60 and the down/up correlation gap flipped sign; downside beta was too complex. Conditional-on-market-direction traits do not look like a stable priced characteristic here.
  N31 (parent N2, round 11): The idiosyncratic-volatility and lottery effects are conditional: high idio risk predicts low returns mainly when combined with illiquidity, | tried 4, screened 3, accepted 0, best |incr| 0.0177, best gain +0.0003
      notes: Conditional IVOL gave strong same-sign incr IC, but only the illiquidity interaction converted at all. IVOL10_X_ILLIQ20 (-0.013 in every year) gained a very steady +0.00033/+0.00033/+0.00032, just below the 0.0005 threshold. The reversal interaction (IVOL60_X_REV5, +0.014/+0.010/+0.029) lost clearly
  N32 (parent N24, round 11): Today's idiosyncratic size surprise predicts reversal more strongly when it comes with a volume shock or runs against the recent idiosyncrat | tried 3, screened 1, accepted 0, best |incr| 0.0034
      notes: Conditioning the size surprise on direction or volume did not add anything. SURPRISE60_X_VOLSHOCK screened only weakly (-0.005/-0.001/-0.005) and was not full-checked. MOVE_VS_TREND20 flipped sign (-0.002/+0.002/-0.001). The signed surprise was too deep (depth 9). IDIO_MOVE_SURPRISE20 already seems 
  N33 (parent R, round 11): Returns relate non-monotonically to short-horizon reversal, activity shocks and range position: both extremes behave alike (U-shape), and mo | tried 4, screened 1, accepted 0, best |incr| 0.0184, best gain -0.0000
      notes: The U-shape transforms are almost exactly rank-equivalent to Alpha158 features: |REV5-0.5| was 0.98 with ROC5, |VOLSHOCK-0.5| 0.99 with VMA20 and |RSV20-0.5| -1.00 with RSV20. The ridge model's rank-correlation screen treats abs(rank-0.5) as monotone with the original. MOM20_X_DVTREND had strong inc
  N34 (parent N31, round 12): The IVOL-illiquidity interaction is a real conditional effect: idiosyncratic risk is priced most where the stock is hard to trade. Measuring | tried 5, screened 5, accepted 1, best |incr| 0.0217, best gain +0.0006
      notes: All 5 IVOL x illiquidity/size variants screened with negative incr IC in every year. IVOL10_X_IDIOILLIQ20 was accepted (incr -0.013/-0.013/-0.017, gains +0.0006/+0.0006/+0.0007, very steady). The additive IVOL10 minus DV-rank had the strongest incr IC (-0.030/-0.019/-0.016) but lost badly in Y1/Y2 (
  N35 (parent N14, round 12): How volume trades depends on how price behaves, and two kinds of day may be informative beyond quiet-day volume. On absorption days volume i | tried 4, screened 2, accepted 0, best |incr| 0.0143, best gain -0.0003
      notes: Volume split by day type adds nothing beyond QUIET_VOLUME10. ABSORPTION_VOLUME20 screened but was weak in Y2 (-0.011/-0.002/-0.024). The absorption-day count and the reversal-day DV share flipped sign. CONTINUATION_DV_INTENSITY10 had same-sign incr IC (-0.014/-0.009/-0.020) but lost in all years (-0
  N36 (parent R, round 12): Investor attention decays over time, so how long ago a stock's most recent attention event happened (its peak dollar volume or largest idios | tried 5, screened 4, accepted 0, best |incr| 0.0160, best gain +0.0000
      notes: Attention recency screens but does not convert. DAYS_SINCE_DV_PEAK60 had incr -0.017/-0.013/-0.019 with gains of about 0 (+0.00002/-0.00001/+0.00002). The DV-trough recency (+0.012/+0.001/+0.021) and the idio-shock recency (-0.014/-0.006/-0.003) were weak in one year. DV_PEAK_RECENCY_RANK20 was weak
  N37 (parent N34, round 13): The conditional pricing of risk where trading is hard goes beyond 10-day IVOL. Lottery-like maxima, multi-week idio risk and drying-up tradi | tried 5, screened 3, accepted 0, best |incr| 0.0126, best gain -0.0003
      notes: Other risk measures did not convert when interacted with illiquidity. MAXIDIO20_X_IDIOILLIQ60 had same-sign incr IC (-0.010/-0.013/-0.014) but lost in every year (-0.00015/-0.00045/-0.00025). The rank-vol x rank-illiq variant lost more (-0.0001/-0.0006/-0.0013). Weekly IVOL x median illiq was weak i
  N38 (parent N5, round 13): Liquidity shocks measured robustly (medians, cross-sectional ranks, idiosyncratic moves) and at different horizons carry information beyond  | tried 4, screened 2, accepted 0, best |incr| 0.0106, best gain +0.0000
      notes: Robust and rank-based liquidity shocks are weak. The idio Amihud median shock 10/120 screened (+0.002/+0.011/+0.004). The range-illiquidity median shock had a steady incr IC (+0.012/+0.008/+0.013) but gained about 0 (-0.00002/+0.00002/+0.00001), so it is redundant with AMIHUD_SHOCK5_60. The illiquid
  N39 (parent R, round 13): How bursty a stock's trading and price activity is (the skewness and upper-tail concentration of dollar volume, range and absolute idio move | tried 5, screened 1, accepted 0, best |incr| 0.0143, best gain +0.0001
      notes: Burstiness of activity is unstable. The skew and tail ratio of dollar volume, of DV rank and of range all flipped sign in Y3 (Y1/Y2 negative, Y3 positive). Only ABS_IDIO_TAIL_RATIO60 was stable (-0.011/-0.012/-0.015), and its gains were small but positive in every year (+0.00009/+0.00019/+0.00014), 
  N40 (parent N34, round 14): The IVOL x illiquidity effect is robust to how illiquidity is measured. Two proxies should add to the accepted IVOL10_X_IDIOILLIQ20 because  | tried 5, screened 2, accepted 0, best |incr| 0.0149, best gain +0.0000
      notes: Other illiquidity proxies did not add to IVOL10_X_IDIOILLIQ20. Aggregate idio illiquidity at 20d (0.98), sqrt-impact at 20d (0.85) and low DV median (0.86) were rejected as correlated with it. The two longer-window variants that screened had negative incr IC in every year, but their gains were mixed
  N41 (parent N5, round 14): A liquidity shock measured with square-root price impact (|idio| over sqrt dollar volume, short window versus long window) captures the same | tried 4, screened 1, accepted 0, best |incr| 0.0179, best gain -0.0001
      notes: Square-root and aggregate price-impact shocks are unstable. In all three shock variants Y2 was positive and Y1/Y3 negative (SQRTIMPACT_SHOCK5_60 -0.0075/+0.0077/-0.0074), the opposite of AMIHUD_SHOCK5_60's sign. DV_RANK_SHIFT5_60 screened strongly (-0.023/-0.010/-0.021) but lost in all years (-0.000
  N42 (parent R, round 14): Market depth relative to risk (how much dollar volume a stock absorbs per unit of volatility or range) and the elasticity of range to tradin | tried 4, screened 1, accepted 0, best |incr| 0.0116, best gain -0.0001
      notes: Depth relative to risk flips sign in Y3: DV per IVOL went +0.022/+0.013/-0.004, DV per range +0.014/+0.010/-0.006, and the range-DV rank correlation -0.018/-0.018/+0.001, so it behaves like the size/liquidity levels in N3. IDIO_DVRANK_CORR40 screened but was weak in Y3 (-0.002), and its gains were a
  N43 (parent N34, round 15): Idiosyncratic risk is priced more negatively when it is paired with a second friction or lottery feature that the 10d IVOL x 20d idio-illiqu | tried 4, screened 3, accepted 0, best |incr| 0.0115, best gain +0.0000
      notes: Second frictions paired with IVOL did not add to IVOL10_X_IDIOILLIQ20. IVOL30 x 52-week-high distance flipped sign in Y3 (-0.007/-0.016/+0.004). IVOL5 x 5d idio illiquidity was weak in Y1 (-0.0007) and gained only -0.0001/+0.0002/+0.0000. IVOL40 x 120d median illiquidity gained in Y1 (+0.00055) but 
  N44 (parent N39, round 15): How concentrated idiosyncratic moves are in a few extreme days, measured robustly on absolute idio moves, is a stable negative predictor tha | tried 4, screened 0, accepted 0, best |incr| 0.0126
      notes: Concentration of idio moves in a few extreme days is not stable. The 120d max/mean ratio, the 40d top-day share and 60d idio kurtosis all flipped sign in Y3 (Y1/Y2 negative, Y3 slightly positive), the same pattern as the burstiness measures in N39. The q90/median ratio was a repeat of ABS_IDIO_TAIL_
  N45 (parent R, round 15): Where volume traded in price relative to the equal-weighted path (a volume-weighted cost basis against a simple average, and the volume-weig | tried 5, screened 1, accepted 0, best |incr| 0.0118, best gain -0.0000
      notes: Volume-weighted cost basis is mostly in Alpha158. The VW vs EW price at 20d and 60d correlated 0.80/0.84 with CORR20/CORR60 and also flipped sign in Y3. The 120d CGO correlated -0.85 with ROC60, and the 20/120 cost-basis gap correlated 0.81 with BETA60. Only the VW minus EW idio return screened (-0.
  N46 (parent N2, round 16): Idiosyncratic risk that comes from the intraday session (open-to-close) and risk that comes from overnight gaps are priced differently. The  | tried 4, screened 1, accepted 0, best |incr| 0.0240, best gain +0.0001
      notes: Splitting IVOL into intraday and overnight sessions is redundant with IVOL20_XS. INTRA_IVOL20 had rank correlation 0.95 with IVOL20_XS. OVN_IVOL20 had strong incr IC (-0.020/-0.008/-0.029) but gained only +0.0001/+0.0000/+0.0001. The intraday-minus-overnight difference and the intraday share of IVOL
  N47 (parent N34, round 16): IVOL is priced where trading is hard, and the effect is strongest when both conditions hold together. A joint-extreme form (minimum of the t | tried 3, screened 2, accepted 0, best |incr| 0.0240, best gain -0.0004
      notes: Joint-extreme forms of IVOL x illiquidity compete with the accepted product and do not add to it. IVOL15_MIN_MEDILLIQ20 had the strongest incr IC (-0.027/-0.017/-0.028) but lost clearly (-0.0025/-0.0021/-0.0003). The triple product with size surprise flipped sign in Y2. The 10d decayed product lost 
  N48 (parent R, round 16): How persistent a stock's volatility is (volatility clustering: whether a large idiosyncratic move is followed by more large moves) is a stab | tried 4, screened 1, accepted 0, best |incr| 0.0096, best gain -0.0001
      notes: Volatility clustering is not a stable trait. The 60d autocorrelation of abs idio moves, of range and of the rank of abs idio moves all had negative incr IC in Y1/Y2 and flipped positive in Y3 (+0.005/+0.001/+0.006). The 120d weekly persistence was weak in Y3 (-0.0004) and gained -0.0003 to +0.00003.
  N49 (parent N34, round 17): IVOL is priced where trading is hard, and the accepted 10d/20d product does not cover the horizons where this holds. Very short-term IVOL wi | tried 4, screened 3, accepted 0, best |incr| 0.0133, best gain -0.0000
      notes: Other horizons of IVOL x illiquidity did not add to IVOL10_X_IDIOILLIQ20. Three variants screened negative in every year but failed the full check: IVOL5_X_MEDILLIQ60 (-0.0003/+0.0003/-0.0001), IVOL30_X_LOWSIZE120 (+0.0005/-0.0008/-0.0007) and MEDIDIO10_X_AGGILLIQ40 (+0.0001/-0.0003/-0.0003). IVOL40
  N50 (parent N24, round 17): The size-surprise reversal also shows up in rank form, with a one-day lag and over a 2-day window, and it is strongest in thinly traded stoc | tried 4, screened 2, accepted 0, best |incr| 0.0134, best gain -0.0001
      notes: Size-surprise variants are redundant or unstable. The rank form correlated 0.98 with IDIO_MOVE_SURPRISE20. The 1-day lagged surprise flipped sign in Y2 (+0.0003). TWO_DAY_SURPRISE60 (-0.019/-0.005/-0.017) lost in 2 of 3 years. SURPRISE40_X_LOWSIZE60 screened (-0.009/-0.011/-0.005) but was not full-c
  N51 (parent R, round 17): Failed breakouts and breakdowns (an intraday push through the 20-day high or low that does not hold at the close) and where the open sits in | tried 4, screened 1, accepted 0, best |incr| 0.0083
      notes: Failed breakouts and breakdowns are unstable: all three breakout measures flipped sign in Y2. Only the position of the open within the prior day's range (GAP_POS_PRIOR_RANGE20) screened, with a consistent negative incr IC (-0.008/-0.002/-0.014), weak in Y2. That suggests the opening auction carries 
  N52 (parent N51, round 18): Where the open lands relative to the prior day's range shows overnight demand pressure from retail. Opens that are high in the prior range,  | tried 5, screened 3, accepted 0, best |incr| 0.0084
      notes: Open position in the prior range gives a weak but consistent negative signal. GAP_POS_PRIOR_RANGE10 screened with the steadiest incr IC so far for this idea (-0.0076/-0.0096/-0.0080). OPEN_ABOVE_PRIOR_HIGH_FREQ40 (-0.0027/-0.0092/-0.0108) and OPEN_OUTSIDE_RANGE_FREQ20 (-0.0008/-0.0046/-0.0119) scree
  N53 (parent R, round 18): Large idiosyncratic jump days carry news that the market under-reacts to, so the signed sum of recent jump-day idiosyncratic returns predict | tried 4, screened 0, accepted 0, best |incr| 0.0000
      notes: Not tested: all 4 jump-drift formulas were too deep (depth 9), because the jump threshold 3*ts_mean(abs(demean(returns)),d) inside where() inside ts_sum inside rank uses up the depth budget. A test needs a shallower threshold (e.g. abs(zscore(returns)) > c) or no outer rank.
  N54 (parent N2, round 18): Idiosyncratic risk measured in cross-sectional z-score units (each day's move divided by that day's dispersion) removes market-wide dispersi | tried 4, screened 4, accepted 0, best |incr| 0.0179, best gain -0.0000
      notes: Z-score-unit idio risk screened in every form but gives nothing beyond IVOL20_XS. ZIVOL_MEDIAN40 (-0.014/-0.004/-0.033), ZTAIL_FREQ60 (-0.018/-0.007/-0.028) and ZUPTAIL_FREQ60 (-0.019/-0.006/-0.028) all failed the full check with gains of 0 to -0.0003 in every year. ZQUIET_FREQ40 was about 0 in Y2. 
  N55 (parent R, round 19): Effective bid-ask spread estimated from daily bars (Corwin-Schultz high-low, Abdi-Ranaldo close-vs-midrange, Roll serial covariance) is a tr | tried 4, screened 2, accepted 0, best |incr| 0.0198, best gain +0.0003
  N56 (parent N34, round 19): IVOL is priced more negatively when liquidity is drying up right now (recent dollar volume well below its longer-run median), so interacting | tried 3, screened 2, accepted 0, best |incr| 0.0078, best gain +0.0000
  N57 (parent N52, round 19): Opening-auction pressure (opens high in or above the prior day's range) reflects retail overnight demand that later reverses. Robust medians | tried 4, screened 1, accepted 0, best |incr| 0.0037

UCB suggestions (node, score): N2 0.0493, N34 0.0455, N5 0.0401, N14 0.0383, N24 0.0381, N47 0.0287

== Over-used sub-formulas (any candidate containing one is rejected) ==
  ((close / open) - 1)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (abs(demean(returns)) / (dollar_volume + 1))
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(dollar_volume, 20) + 1)
  (ts_mean(dollar_volume, 60) + 1)
  log((dollar_volume + 1))
  ts_mean(abs(demean(returns)), 20)
  ts_mean(abs(demean(returns)), 60)
  ts_std(demean(returns), 10)
  ts_std(demean(returns), 20)
  ts_std(demean(returns), 60)

== Ledger: 239 candidates so far: checked_fail 71, unstable 67, screened 43, correlated 26, too_complex 12, weak 6, unoriginal 6, accepted 5, empty 1, invalid 1, repeat 1 ==

Strongest incremental signals so far:
  rank(ts_std(demean(returns), 20))  incr {'v2019': -0.0274, 'v2020': -0.0118, 'v2021': -0.0373}  [accepted]
  rank(ts_std(demean(log((close / open))), 20))  incr {'v2019': -0.026, 'v2020': -0.0099, 'v2021': -0.0361}  [correlated]
  min(rank(ts_std(demean(returns), 15)), rank((ts_median(abs(demean(returns)), 20) / (ts_median(dollar_volume, 20) + 1))))  incr {'v2019': -0.027, 'v2020': -0.017, 'v2021': -0.028}  [checked_fail]
  rank((ts_mean(where((abs(demean(returns)) > 0.03), dollar_volume, 0), 10) / (ts_mean(dollar_volume, 60) + 1)))  incr {'v2019': -0.0255, 'v2020': -0.0143, 'v2021': -0.0273}  [checked_fail]
  rank(ts_std(rank(returns), 20))  incr {'v2019': -0.021, 'v2020': -0.0066, 'v2021': -0.0384}  [correlated]
  (rank(ts_std(demean(returns), 10)) - rank(ts_median(dollar_volume, 60)))  incr {'v2019': -0.0302, 'v2020': -0.0186, 'v2021': -0.0162}  [checked_fail]
  rank(ts_zscore(rank(dollar_volume), 60))  incr {'v2019': -0.0273, 'v2020': -0.0166, 'v2021': -0.0202}  [correlated]
  rank((ts_sum(where((abs(demean(returns)) < 0.01), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1)))  incr {'v2019': 0.0195, 'v2020': 0.0084, 'v2021': 0.0341}  [checked_fail]

== Previous round (19) ==
  [N55] CS_TWO_DAY_RANGE_EXCESS20 = rank(ts_mean((log((max(high, delay(high, 1)) / min(low, delay(low, 1)))) - log((high / low))), 20))  -> checked_fail; incr Y1-Y3 [-0.016, -0.008, -0.0354]; full-check gain per year [-7e-05, -0.00036, -0.00283]
  [N55] CS_GAMMA_BETA20 = ts_mean((signed_power(log((max(high, delay(high, 1)) / min(low, delay(low, 1)))), 2) / ((signed_power(log((high / low)), 2) + signed_power(delay(log((high / low)), 1), 2)) + 0.0001)), 20)  -> too_complex (size 34 / depth 9 (max 40 / 8))
  [N55] AR_SPREAD20 = rank(ts_mean((max((delay((close - vwap), 1) * (delay(close, 1) - vwap)), 0) / (close * close)), 20))  -> checked_fail; incr Y1-Y3 [-0.0185, -0.0059, -0.0297]; full-check gain per year [0.00053, 0.00014, 0.00015]
  [N55] ROLL_SPREAD40 = rank(max(-(ts_cov(returns, delay(returns, 1), 40)), 0))  -> weak (mean |incremental Rank IC| 0.0021 < 0.003); incr Y1-Y3 [-0.0005, -0.0008, -0.0051]
  [N56] IVOL15_X_DVDRY5_60 = (rank(ts_std(demean(returns), 15)) * rank((ts_median(dollar_volume, 60) / (ts_mean(dollar_volume, 5) + 1))))  -> checked_fail; incr Y1-Y3 [0.01, 0.0119, 0.0015]; full-check gain per year [0.00017, -0.0002, -6e-05]
  [N56] IVOL25_X_DVDRY10_120 = (rank(ts_std(demean(returns), 25)) * rank((ts_mean(dollar_volume, 120) / (ts_mean(dollar_volume, 10) + 1))))  -> weak (mean |incremental Rank IC| 0.0028 < 0.003); incr Y1-Y3 [0.0026, 0.0056, 0.0002]
  [N56] MEDIDIO10_X_DVDRY5_60 = (rank(ts_median(abs(demean(returns)), 10)) * rank((ts_median(dollar_volume, 60) / (ts_median(dollar_volume, 5) + 1))))  -> checked_fail; incr Y1-Y3 [0.0067, 0.0102, 0.0028]; full-check gain per year [4e-05, -4e-05, 1e-05]
  [N57] GAP_POS_PRIOR_RANGE_MED20 = rank(ts_median(clip(((open - delay(low, 1)) / ((delay(high, 1) - delay(low, 1)) + 0.0001)), -1, 2), 20))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0048, 0.0057, -0.009]
  [N57] OPEN_BELOW_PRIOR_LOW_FREQ40 = rank(ts_mean((open < delay(low, 1)), 40))  -> screened; incr Y1-Y3 [-0.0023, -0.0007, -0.0066]
  [N57] GAP_POS_STD20 = rank(ts_std(clip(((open - delay(low, 1)) / ((delay(high, 1) - delay(low, 1)) + 0.0001)), -1, 2), 20))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [0.0023, -0.002, -0.0113]
  [N57] GAP_POS_MED10_X_IVOL15 = (rank(ts_median(((open - delay(low, 1)) / ((delay(high, 1) - delay(low, 1)) + 0.0001)), 10)) * rank(ts_std(demean(returns), 15)))  -> unstable (incremental Rank IC changes sign across validation years); incr Y1-Y3 [-0.0014, 0.0052, 0.0016]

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
