You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The goal is a large, diverse library of individually predictive, non-redundant factors; a LightGBM model will
later combine the whole library.

Setting (fixed):
- Universe: CSI 300 index members on each day (point-in-time). Daily data.
- Target: return from the close of day t+1 to the close of day t+2 (1-day holding), from factors known at
  the close of day t.
- Data shown to you: up to the end of 2021; Y1, Y2, Y3 are the three consecutive years 2019-2021. Later periods exist
  and are never shown to you or used to make decisions.
- A candidate joins the library if: formula size <= 40 nodes and depth <= 8; structural
  similarity to every library factor < 0.9; no over-used sub-formula (listed below); its single-factor Rank IC
  has the same sign in Y1, Y2 and Y3 with mean magnitude >= 0.015; and its rank correlation with every factor
  already in the library is below 0.7. All candidates that pass join, strongest first.
- Sign does not matter (the model can use negative relationships), but stability across the three years does.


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

== Library: 45 factors (20 seed + 25 mined); most recent 60 shown ==
  RESI5 = ts_resi(close,5)/close  (seed)
  WVMA5 = ts_std(abs(close/delay(close,1)-1)*volume,5)/(ts_mean(abs(close/delay(close,1)-1)*volume,5)+1e-12)  (seed)
  RSQR5 = ts_rsquare(close,5)  (seed)
  KLEN = (high-low)/open  (seed)
  RSQR10 = ts_rsquare(close,10)  (seed)
  CORR5 = ts_corr(close,log(volume+1),5)  (seed)
  CORD5 = ts_corr(close/delay(close,1),log(volume/delay(volume,1)+1),5)  (seed)
  CORR10 = ts_corr(close,log(volume+1),10)  (seed)
  ROC60 = delay(close,60)/close  (seed)
  RESI10 = ts_resi(close,10)/close  (seed)
  VSTD5 = ts_std(volume,5)/(volume+1e-12)  (seed)
  RSQR60 = ts_rsquare(close,60)  (seed)
  CORR60 = ts_corr(close,log(volume+1),60)  (seed)
  WVMA60 = ts_std(abs(close/delay(close,1)-1)*volume,60)/(ts_mean(abs(close/delay(close,1)-1)*volume,60)+1e-12)  (seed)
  STD5 = ts_std(close,5)/close  (seed)
  RSQR20 = ts_rsquare(close,20)  (seed)
  CORD60 = ts_corr(close/delay(close,1),log(volume/delay(volume,1)+1),60)  (seed)
  CORD10 = ts_corr(close/delay(close,1),log(volume/delay(volume,1)+1),10)  (seed)
  CORR20 = ts_corr(close,log(volume+1),20)  (seed)
  KLOW = (min(open,close)-low)/open  (seed)
  DV_ZSCORE60 = ts_zscore(log((dollar_volume + 1)), 60)   Rank IC [-0.034, -0.0187, -0.0183]
  XS_REV5 = ts_sum(demean(returns), 5)   Rank IC [-0.0188, -0.0203, -0.0238]
  IVOL_DEMEAN20 = ts_std(demean(returns), 20)   Rank IC [-0.0261, -0.0057, -0.0298]
  XS_REV20_DECAY = decay_linear(demean(returns), 20)   Rank IC [-0.022, -0.0179, -0.0168]
  CLV_MEAN5 = ts_mean(((((2 * close) - high) - low) / ((high - low) + 1e-12)), 5)   Rank IC [-0.0149, -0.0116, -0.0185]
  DV_LOGSTD20 = ts_std(log((dollar_volume + 1)), 20)   Rank IC [-0.0279, -0.0255, -0.0074]
  VOL_CV60 = (ts_std(volume, 60) / (ts_mean(volume, 60) + 1e-12))   Rank IC [-0.0233, -0.0342, -0.0025]
  UPDOWN_VOL_SHARE20 = (ts_sum(where((returns > 0), volume, 0), 20) / (ts_sum(volume, 20) + 1e-12))   Rank IC [-0.0198, -0.009, -0.0174]
  WINRATE_SHIFT20_120 = (ts_mean((demean(returns) > 0), 20) - ts_mean((demean(returns) > 0), 120))   Rank IC [-0.0251, -0.0198, -0.0157]
  VOL_AUTOCORR20 = ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 20)   Rank IC [-0.0222, -0.0273, -0.0044]
  RANGE_MINUS_LIQ_RANK20 = (rank(ts_mean(((high - low) / close), 20)) - rank(ts_mean(log((dollar_volume + 1)), 20)))   Rank IC [-0.0238, -0.0117, -0.0163]
  MKT_CORR60 = ts_corr(returns, (returns - demean(returns)), 60)   Rank IC [0.0228, 0.0085, 0.017]
  XSRET_ON_ACTIVITY_SPIKE20 = ts_sum(where((abs(ts_zscore(log((dollar_volume + 1)), 20)) > 1.5), demean(returns), 0), 20)   Rank IC [-0.0198, -0.0151, -0.0129]
  IMPACT_RANKSHOCK5_60 = (rank(ts_mean((abs(returns) / (dollar_volume + 1e-12)), 5)) - rank(ts_mean((abs(returns) / (dollar_volume + 1e-12)), 60)))   Rank IC [0.0224, 0.0162, 0.0081]
  RANGE_XS_ZSCORE60 = ts_zscore(demean(log((high / low))), 60)   Rank IC [-0.0187, -0.0064, -0.0206]
  BIG_UP_FREQ_SHIFT20_120 = (ts_mean((demean(returns) > 0.03), 20) - ts_mean((demean(returns) > 0.03), 120))   Rank IC [-0.0208, -0.0151, -0.0131]
  XSRET_VW_MINUS_EW20 = ((ts_sum((demean(returns) * volume), 20) / (ts_sum(volume, 20) + 1e-12)) - ts_mean(demean(returns), 20))   Rank IC [-0.0205, -0.0114, -0.0133]
  XSRET_ON_VOLSWING20 = ts_sum(where((abs(delta(log((volume + 1)), 1)) > 0.5), demean(returns), 0), 20)   Rank IC [-0.0221, -0.0149, -0.0145]
  DVOL_COMMONALITY60 = ts_corr(delta(log((volume + 1)), 1), delta((log((volume + 1)) - demean(log((volume + 1)))), 1), 60)   Rank IC [0.0211, 0.0038, 0.0228]
  XSRET_HIGH_MINUS_LOW_ACT20 = (ts_mean(where((volume > ts_median(volume, 60)), demean(returns), 0), 20) - ts_mean(where((volume <= ts_median(volume, 60)), demean(returns), 0), 20))   Rank IC [-0.0187, -0.0163, -0.011]
  RET_TOPDECILE_FREQ20 = (ts_mean((rank(returns) > 0.9), 20) - ts_mean((rank(returns) < 0.1), 20))   Rank IC [-0.019, -0.0031, -0.0242]
  RANGE_RANK_SHIFT10_120 = (ts_mean(rank(((high - low) / close)), 10) - ts_mean(rank(((high - low) / close)), 120))   Rank IC [-0.0215, -0.0144, -0.0091]
  DV_RANK_STD60 = ts_std(rank(dollar_volume), 60)   Rank IC [-0.022, -0.0224, -0.0115]
  XS_MAX_SHIFT5_60 = (ts_max(demean(returns), 5) / (ts_max(demean(returns), 60) + 1e-12))   Rank IC [-0.019, -0.0122, -0.0239]
  DV_RANK_SHIFT5_120 = (ts_mean(rank(dollar_volume), 5) - ts_mean(rank(dollar_volume), 120))   Rank IC [-0.0214, -0.0138, -0.0172]

== Hypothesis tree (most recent 40 nodes) ==
  N31 (explore, parent R, round 4): Stocks that respond to market-wide news with a delay (high correlation with the lagged market return) are less efficient | tried 3, accepted 0, best |IC| 0.0103
      notes: Lagged-market correlation is weak (|IC| <= 0.010) and fades after Y1; the rank-gap version was unoriginal against MKT_CORR60, so delayed price adjustment to the market is not a usable signal in CSI 300.
  N32 (explore, parent R, round 4): How concentrated a stock's recent volume is in a single day, and whether volume is trending, captures one-off attention  | tried 3, accepted 0, best |IC| 0.0154
      notes: Volume max-share has decent IC (-0.019/-0.023/-0.004) but is 0.71 correlated with DV_LOGSTD20 and fades in Y3; days since the volume max and volume slope are weak or unstable, so volume concentration only repeats activity dispersion.
  N33 (explore, parent R, round 4): The asymmetry of large idiosyncratic moves (more big up days than big down days) and the habit of closing at the high ma | tried 3, accepted 1, best |IC| 0.0163
      notes: Big-up-day frequency shift was accepted (-0.021/-0.015/-0.013); symmetric tail asymmetry and closing-at-high frequency are sign-unstable, so the information is in the change in upside outperformance frequency, not the tail balance.
  N34 (explore, parent R, round 4): The capital gains overhang relative to a turnover-weighted reference price (investors' average cost basis) drives dispos | tried 3, accepted 0, best |IC| 0.0114
      notes: Capital gains overhang against a volume-weighted cost basis is sign-unstable at 60 and 120 days (Y2 flips); the rank-gap version was too deep, so the disposition-effect story does not hold at a 1-day horizon here.
  N35 (mutate, parent N4, round 4): Price impact carries information through its direction and stability, not its level: stocks where selling moves prices m | tried 3, accepted 0, best |IC| 0.0092
      notes: Directional impact asymmetry was too complex, and impact-rank volatility and slope are unstable or weak; the level and shock of impact matter, not its dynamics.
  N36 (mutate, parent N1, round 4): Overnight gaps are informative only through how the next intraday session treats them: whether gaps are filled and how g | tried 3, accepted 0, best |IC| 0.0079
      notes: Gap-fill share, gap/intraday correlation and the gap share of the move are all weak or unstable (|IC| < 0.008); overnight gap structure carries almost no information in this universe.
  N37 (mutate, parent N9, round 4): Range information lies in its persistence and in how decisive the intraday path is, not in raw range expansion or gap vo | tried 3, accepted 0, best |IC| 0.0143
      notes: Range autocorrelation (-0.020/-0.017/-0.003) and the 5/120 range ts_rank (-0.017/-0.013/-0.013) are just below threshold; body ratio is unstable, so range persistence is close to usable and needs a different baseline or normalisation.
  N38 (crossover, parent N7, round 4): Excess-return reversal depends on how the move was distributed across trading activity: moves concentrated on heavy-volu | tried 3, accepted 1, best |IC| 0.0151
      notes: Volume-weighted minus equal-weighted excess return was accepted; quiet-day excess returns and the return-volume correlation are weak, so heavy-volume moves carry the reversal and quiet-day moves carry little.
  N39 (crossover, parent N7, round 4): Excess returns earned on days of high cross-sectional price impact (illiquid moves) revert, while those on low-impact da | tried 3, accepted 0, best |IC| 0.0104
      notes: Impact-conditioned excess returns are weak (|IC| ~0.010), and the high-impact condition gave an empty factor; conditioning reversal on daily impact rank does not add information.
  N40 (crossover, parent N7, round 4): Abnormal turnover, measured as volume relative to its own mean rather than log dollar-volume z-scores, marks attention-d | tried 3, accepted 0, best |IC| 0.0170
      notes: Volume relative to its own mean gives strong IC (~-0.022), but every variant is 0.78-0.82 correlated with WINRATE_SHIFT20_120, XS_REV20_DECAY or XSRET_ON_ACTIVITY_SPIKE20, so the plain reversal component must be taken out of the weighting.
  N41 (explore, parent R, round 5): Stocks whose excess returns co-move with squared or downside market moves (coskewness, downside correlation) carry crash | tried 3, accepted 0, best |IC| 0.0022
      notes: Coskewness, downside correlation and abs-market correlation are all sign-unstable (|IC| <= 0.018 with flips); nonlinear market exposure is not priced at a 1-day horizon in CSI 300.
  N42 (explore, parent R, round 5): How the stock's recent excess-return variation is spread (one large jump versus many small moves, and the asymmetry of i | tried 3, accepted 0, best |IC| 0.0147
      notes: Jump share and tail-quantile asymmetry are unstable; quiet-day share has large Y1/Y3 IC (0.019/0.026) but Y2 is zero, so the share of tiny moves is regime-dependent.
  N43 (explore, parent R, round 5): Commonality in liquidity (how much a stock's trading activity moves with market-wide activity) is a priced liquidity ris | tried 3, accepted 1, best |IC| 0.0159
      notes: Commonality of volume changes (DVOL_COMMONALITY60) was accepted with positive IC; levels-based commonality is unstable and the cross-sectional volume-rank shift is just below threshold (0.0145).
  N44 (explore, parent R, round 5): How a stock behaves on market stress and rally days (its excess return conditioned on large market moves) reveals defens | tried 3, accepted 0, best |IC| 0.0028
      notes: Excess returns conditioned on market up/down days and capture gaps are pure noise (|IC| < 0.009, sign flips); defensive/aggressive conditional behaviour carries no 1-day information.
  N45 (mutate, parent N4, round 5): Illiquidity shocks revert, but the weakest step was the impact field: measure impact with intraday range or excess retur | tried 3, accepted 0, best |IC| 0.0071
      notes: Replacing absolute returns with range or excess returns in the impact field, and sqrt dollar-volume scaling, destroyed the signal (|IC| <= 0.007); the impact field was not the weak step.
  N46 (mutate, parent N1, round 5): Overnight information is too noisy in sums; the weakest step is aggregation, so measure it by cross-sectional rank frequ | tried 3, accepted 0, best |IC| 0.0072
      notes: Overnight rank frequency, gap/intraday disagreement and intraday moves after gap-ups are all weak (|IC| < 0.011); overnight-gap aggregation of any kind should be dropped.
  N47 (mutate, parent N9, round 5): Range information exists but the weakest step is the range definition and baseline: use the true range (including gaps), | tried 3, accepted 0, best |IC| 0.0177
      notes: True-range z-score has strong IC but is 0.92 correlated with RANGE_XS_ZSCORE60; down-day range share is strong but 0.79 correlated with WINRATE_SHIFT20_120; median range ratio is just below threshold (0.0144).
  N48 (crossover, parent N7, round 5): Excess-return reversal is concentrated on days when trading activity swings sharply, and among stocks with erratic turno | tried 3, accepted 1, best |IC| 0.0172
      notes: Excess returns summed on large volume-swing days was accepted (-0.022/-0.015/-0.015); the rank-conditioned reversal gave an empty factor and the return/volume-swing correlation is weak.
  N49 (crossover, parent N7, round 5): Market-demeaned reversal is stronger among stocks that are illiquid relative to the cross-section, where cross-sectional | tried 3, accepted 0, best |IC| 0.0182
      notes: Illiquidity-conditioned reversal has good IC (~-0.02) but is 0.73-0.87 correlated with XS_REV20_DECAY, and multiplying reversal by an impact rank is structurally identical to XS_REV5.
  N50 (crossover, parent N7, round 5): Abnormal turnover marks attention-driven overreaction, but the plain reversal component must be removed: weight excess r | tried 3, accepted 1, best |IC| 0.0153
      notes: High-minus-low activity excess returns was accepted; the centred abnormal-volume weighting is weak (0.006) and sign-times-spike collapses to XS_REV5 structurally, so splitting by activity regime works but weighting does not.
  N51 (explore, parent R, round 6): Lottery-like demand: stocks with extreme recent single-day excess gains (MAX effect) are overpriced by retail investors  | tried 3, accepted 0, best |IC| 0.0201
      notes: Raw MAX of excess returns has strong IC (-0.025/-0.011/-0.024) but is 0.85 correlated with IVOL_DEMEAN20 and the upper-quantile version 0.77, so MAX in raw units mostly repeats idiosyncratic volatility; MAX+MIN asymmetry is weak (0.012).
  N52 (explore, parent R, round 6): Candle shadows reveal intraday rejection: persistent long upper shadows mark selling into strength (distribution) and pr | tried 3, accepted 0, best |IC| 0.0060
      notes: Upper-shadow mean, shadow asymmetry and upper-shadow rank shock are all weak or sign-unstable (|IC| <= 0.012); candle shadows carry no 1-day information in CSI 300.
  N53 (explore, parent R, round 6): Anchoring to long-run price extremes: stocks near their 52-week high are under-reacted to (anchoring), while distance fr | tried 3, accepted 0, best |IC| 0.0115
      notes: 52-week-high proximity is weak (0.0115) and position in the 52-week range and days-since-high flip sign in Y3; long-run price anchoring is Y2-only and not usable.
  N54 (explore, parent R, round 6): Instability of a stock's cross-sectional standing (how much its daily return rank jumps around) captures noise-trader ex | tried 3, accepted 1, best |IC| 0.0184
      notes: Top-minus-bottom decile frequency was accepted (-0.019/-0.003/-0.024) though Y2 is weak; rank-return std is 0.90 correlated with IVOL_DEMEAN20 and rank autocorrelation is noise, so extreme-rank frequency is the usable part.
  N55 (mutate, parent N4, round 6): Impact shocks revert, but the weakest step is mixing a raw ratio with ranks; measure daily impact purely as the gap betw | tried 3, accepted 0, best |IC| 0.0095
      notes: Pure rank-gap impact (rank |ret| minus rank liquidity) is weak or unstable in level, shock and ts_rank forms (|IC| <= 0.0095); replacing the raw impact ratio by rank gaps destroys the signal.
  N56 (mutate, parent N1, round 6): The overnight leg is noise, so the weakest step is the field: use only the intraday (open-to-close) excess move and cond | tried 3, accepted 0, best |IC| 0.0172
      notes: Intraday excess-return decay is strong (-0.023/-0.012/-0.017) but 0.76 correlated with XS_REV5; wide-body conditioning is weak and intraday/close-to-close correlation is noise, so intraday moves just repeat reversal.
  N57 (mutate, parent N9, round 6): Range persistence was close to usable; the weakest step is the baseline, so remove the market component of range before  | tried 3, accepted 1, best |IC| 0.0150
      notes: Cross-sectional range rank shift 10 vs 120 was accepted; demeaned-range autocorrelation is unstable and the 250-day ts_rank broke the look-back limit, so own-history rank shifts of range work but persistence does not.
  N58 (crossover, parent N7, round 6): Excess-return reversal depends on the activity regime in which the move happened: moves on unusually thin days (liquidit | tried 3, accepted 0, best |IC| 0.0187
      notes: Excess returns on thin days are pure noise (0.003) and the erratic split is weak with a positive sign; the volume-ratio covariance is 0.94 correlated with XSRET_VW_MINUS_EW20, so thin-day moves carry no reversal and the condition definition needs changing.
  N59 (crossover, parent N7, round 6): Excess returns earned while the stock was illiquid relative to peers (rank-based impact) overshoot and revert, while mov | tried 3, accepted 0, best |IC| 0.0089
      notes: Conditioning excess returns on rank-based impact (high minus low, liquid days, correlation) is weak or unstable (|IC| <= 0.014); daily rank impact is not a useful conditioning variable.
  N60 (crossover, parent N7, round 6): Abnormal turnover marks attention shocks, and the excess returns on the days after a volume spike (not the spike day its | tried 3, accepted 0, best |IC| 0.0131
      notes: Post-spike excess returns flip sign, signed abnormal volume is just below threshold with Y3 fade (-0.018/-0.016/-0.006), and spike-count shift is weak; the spike day itself, not the following days, carries the reversal.
  N61 (explore, parent R, round 7): The serial dependence structure of a stock's excess returns (autocorrelation, variance ratio, skewness) reflects how muc | tried 3, accepted 0, best |IC| 0.0076
  N62 (explore, parent R, round 7): Path efficiency (net price change divided by the total distance travelled) separates orderly informed trends from choppy | tried 3, accepted 0, best |IC| 0.0085
  N63 (explore, parent R, round 7): Instability and drift of a stock's cross-sectional liquidity rank capture changes in investor clientele and attention th | tried 3, accepted 2, best |IC| 0.0186
  N64 (explore, parent R, round 7): How a stock's excess-return variance splits between upside and downside, and how fat-tailed it is, captures preference f | tried 3, accepted 0, best |IC| 0.0160
  N65 (mutate, parent N51, round 7): The MAX effect exists, but the weakest step is the normalisation: MAX must be measured relative to the stock's own volat | tried 3, accepted 1, best |IC| 0.0184
  N66 (mutate, parent N4, round 7): Illiquidity is priced, but the weakest step is the illiquidity measure: use transaction-cost proxies from the price path | tried 3, accepted 0, best |IC| 0.0068
  N67 (mutate, parent N58, round 7): Activity-regime-conditioned reversal works, but the weakest step is the condition: thin versus thick days must be define | tried 3, accepted 0, best |IC| 0.0007
  N68 (crossover, parent N7, round 7): Excess-return reversal interacts with turnover instability: moves made while activity is collapsing or while volume co-m | tried 3, accepted 0, best |IC| 0.0030
  N69 (crossover, parent N7, round 7): Excess-return reversal is stronger for moves that were large relative to the stock's normal liquidity, with impact measu | tried 3, accepted 0, best |IC| 0.0098
  N70 (crossover, parent N7, round 7): Abnormal turnover signals attention shocks, and reversal concentrates in excess returns accompanied by cross-sectionally | tried 3, accepted 0, best |IC| 0.0082

UCB suggestions (node, score): N7 0.0656, N11 0.0649, N63 0.0633, N25 0.0619, N3 0.0483, N6 0.0452, N22 0.0448, N54 0.0431

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1e-12))
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(volume, 20) + 1e-12)
  (ts_mean(volume, 60) + 1e-12)
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))

== Ledger: 210 candidates: weak 80, unstable 56, accepted 25, correlated 24, unoriginal 15, invalid 4, empty 4, too_complex 2 ==

== Previous round (7) ==
  [N61] XS_RET_AUTOCORR60 = ts_corr(demean(returns), delay(demean(returns), 1), 60)  -> weak (mean |Rank IC| 0.0029 < 0.015); Rank IC Y1-Y3 [-0.0043, -0.0038, -0.0007]
  [N61] XS_VARRATIO5_60 = (ts_std(ts_sum(demean(returns), 5), 60) / ((ts_std(demean(returns), 60) * 2.236) + 1e-12))  -> unoriginal (structural similarity 1.00 with XS_REV5)
  [N61] XS_SKEW60 = ts_skew(demean(returns), 60)  -> weak (mean |Rank IC| 0.0076 < 0.015); Rank IC Y1-Y3 [-0.0129, -0.0081, -0.0018]
  [N62] PATH_EFF20 = (abs((close - delay(close, 20))) / (ts_sum(abs((close - delay(close, 1))), 20) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0169, -0.0107, 0.0021]
  [N62] PATH_EFF60 = (abs((close - delay(close, 60))) / (ts_sum(abs((close - delay(close, 1))), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0070 < 0.015); Rank IC Y1-Y3 [-0.0101, -0.002, -0.0089]
  [N62] PATH_EFF_SHIFT10_60 = ((abs((close - delay(close, 10))) / (ts_sum(abs((close - delay(close, 1))), 10) + 1e-12)) - (abs((close - delay(close, 60))) / (ts_sum(abs((close - delay(close, 1))), 60) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.007, -0.008, 0.0008]
  [N63] DV_RANK_STD60 = ts_std(rank(dollar_volume), 60)  -> accepted; Rank IC Y1-Y3 [-0.022, -0.0224, -0.0115]
  [N63] DV_RANK_SLOPE20 = ts_slope(rank(dollar_volume), 20)  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC Y1-Y3 [-0.0205, -0.0191, -0.0022]
  [N63] DV_RANK_SHIFT5_120 = (ts_mean(rank(dollar_volume), 5) - ts_mean(rank(dollar_volume), 120))  -> accepted; Rank IC Y1-Y3 [-0.0214, -0.0138, -0.0172]
  [N64] UPVAR_SHARE20 = (ts_sum(where((demean(returns) > 0), (demean(returns) * demean(returns)), 0), 20) / (ts_sum((demean(returns) * demean(returns)), 20) + 1e-12))  -> correlated (rank correlation 0.76 with XS_REV20_DECAY); Rank IC Y1-Y3 [-0.0201, -0.0119, -0.0161]
  [N64] DOWNSEMI_RATIO60 = (ts_std(min(demean(returns), 0), 60) / (ts_std(demean(returns), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC Y1-Y3 [0.0167, 0.0039, 0.0117]
  [N64] XS_TAIL_RATIO20 = (ts_mean(abs(demean(returns)), 20) / (ts_std(demean(returns), 20) + 1e-12))  -> unoriginal (structural similarity 1.00 with IVOL_DEMEAN20)
  [N65] XS_MAX_OVER_VOL20 = (ts_max(demean(returns), 20) / (ts_std(demean(returns), 20) + 1e-12))  -> unoriginal (structural similarity 1.00 with IVOL_DEMEAN20)
  [N65] XS_MAX_ARGMAX20 = ts_argmax(demean(returns), 20)  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC Y1-Y3 [-0.0103, -0.0085, -0.0054]
  [N65] XS_MAX_SHIFT5_60 = (ts_max(demean(returns), 5) / (ts_max(demean(returns), 60) + 1e-12))  -> accepted; Rank IC Y1-Y3 [-0.019, -0.0122, -0.0239]
  [N66] ZERO_RET_FREQ60 = ts_mean((abs(returns) < 0.002), 60)  -> weak (mean |Rank IC| 0.0068 < 0.015); Rank IC Y1-Y3 [0.003, 0.0004, 0.0171]
  [N66] ROLL_SPREAD60 = sqrt(max(-(ts_cov(returns, delay(returns, 1), 60)), 0))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0029, 0.0031, -0.0066]
  [N66] ZERO_RET_SHIFT20_120 = (ts_mean((abs(returns) < 0.003), 20) - ts_mean((abs(returns) < 0.003), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0012, -0.0012, 0.0039]
  [N67] XSRET_ON_XS_THICK10 = ts_sum(where((rank((volume / (ts_mean(volume, 20) + 1e-12))) > 0.8), demean(returns), 0), 10)  -> empty (constant or mostly missing on the training period)
  [N67] XSRET_ON_XS_THIN20 = ts_sum(where((rank((volume / (ts_mean(volume, 20) + 1e-12))) < 0.2), demean(returns), 0), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0023, -0.0007, 0.0009]
  [N67] XSRET_ON_NARROW_RANGE20 = ts_sum(where((rank(((high - low) / open)) < 0.3), demean(returns), 0), 20)  -> unoriginal (structural similarity 1.00 with KLEN)
  [N68] ABSXS_VOLRATIO_CORR20 = ts_corr(abs(demean(returns)), (volume / (ts_mean(volume, 20) + 1e-12)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0067, 0.0019, -0.0043]
  [N68] XSRET_ON_VOL_COLLAPSE20 = ts_sum(where((volume < (0.5 * delay(volume, 1))), demean(returns), 0), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0028, -0.0027, -0.0029]
  [N68] XSREV10_IN_ERRATIC_REGIME = where(((ts_std(volume, 20) / (ts_mean(volume, 20) + 1e-12)) > (ts_std(volume, 120) / (ts_mean(volume, 120) + 1e-12))), ts_sum(demean(returns), 10), 0)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0063, -0.0081, -0.0024]
  [N69] XSRET_ON_HIGH_AVGIMPACT20 = ts_sum(where((rank((abs(returns) / (ts_mean(dollar_volume, 20) + 1e-12))) > 0.8), demean(returns), 0), 20)  -> empty (constant or mostly missing on the training period)
  [N69] XSRET_LIQRANK_CORR20 = ts_corr(demean(returns), rank(dollar_volume), 20)  -> weak (mean |Rank IC| 0.0098 < 0.015); Rank IC Y1-Y3 [-0.0191, -0.0018, -0.0084]
  [N69] REV_RANK_MINUS_LIQ_RANK20 = (rank(ts_sum(demean(returns), 20)) - rank((ts_mean(abs(returns), 20) / (ts_mean(dollar_volume, 20) + 1e-12))))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0052, 0.0008, -0.0101]
  [N70] SIGNED_ABTURN_RANK20 = ts_mean(((rank((volume / (ts_mean(volume, 60) + 1e-12))) - 0.5) * sign(demean(returns))), 20)  -> weak (mean |Rank IC| 0.0082 < 0.015); Rank IC Y1-Y3 [0.0093, 0.0032, 0.0122]
  [N70] LAG_ABTURN_RET_CORR60 = ts_corr(delay((volume / (ts_mean(volume, 60) + 1e-12)), 1), demean(returns), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0068, 0.0083, 0.0001]
  [N70] REV5_ON_TURN_SURGE = where(((volume / (ts_mean(volume, 60) + 1e-12)) > 1.5), ts_sum(demean(returns), 5), 0)  -> unoriginal (structural similarity 1.00 with XS_REV5)

== Your task (round 8) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N51: Lottery-like demand: stocks with extreme recent single-day excess gains (MAX effect) are overpriced by retail investors  (tried 3, accepted 0, rejections [('correlated', 2), ('weak', 1)])
   - 1 x mutate N4: Illiquid stocks (high price impact per unit traded) earn a premium and impact shocks revert. (tried 3, accepted 0, rejections [('weak', 2), ('correlated', 1)])
   - 1 x mutate N58: Excess-return reversal depends on the activity regime in which the move happened: moves on unusually thin days (liquidit (tried 3, accepted 0, rejections [('weak', 2), ('correlated', 1)])
   - 1 x crossover N7 x N11: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Instability of a stock's own trading activity (liquidity risk) is priced: stocks whose tur]
   - 1 x crossover N7 x N63: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Instability and drift of a stock's cross-sectional liquidity rank capture changes in inves]
   - 1 x crossover N7 x N25: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Price-impact shocks revert, but impact must be compared across stocks (cross-sectional ran]
   - explore: a new mechanism not yet in the tree (parent "R") or a new direction under any node.
   - mutate: take the given node, identify its weakest step (the hypothesis, the choice of fields, the window, the
     normalisation, or a missing condition) using its rejection reasons, and rewrite only that step.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Factors in the library are only useful if they are NOT correlated with what is already there, so prefer new
   mechanisms, new field combinations, new windows and conditional versions over small variants.
3. For every factor, "mechanism" must say in one sentence how the formula tests the expansion's hypothesis.

Reply with a single JSON object and nothing else:
{
  "notes": [{"node": "N3", "note": "..."}],
  "expansions": [
    {"op": "explore|mutate|crossover", "parent": "R or node id", "second_parent": "node id for crossover, else empty",
      "hypothesis": "one or two sentences", "reason": "why it should predict returns",
      "factors": [{"name": "UPPER_CASE", "expression": "...", "mechanism": "..."}]}
  ]
}
