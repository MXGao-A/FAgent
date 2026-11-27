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

== Library: 60 factors (20 seed + 40 mined); most recent 60 shown ==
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
  XSRET_ON_DVRANK_JUMP20 = ts_sum(where((delta(rank(dollar_volume), 1) > 0.2), demean(returns), 0), 20)   Rank IC [-0.0284, -0.0159, -0.0191]
  RANGE_CV60 = (ts_std((high / low), 60) / (ts_mean(((high / low) - 1), 60) + 1e-12))   Rank IC [-0.0258, -0.0293, -0.0018]
  XSRET_ON_DVRANK_RISE20 = ts_sum(where((rank(dollar_volume) > (ts_mean(rank(dollar_volume), 20) + 0.1)), demean(returns), 0), 20)   Rank IC [-0.0275, -0.014, -0.0141]
  MOM_MINUS_REV_RANK = (rank((delay(close, 20) / delay(close, 120))) - rank((close / delay(close, 20))))   Rank IC [0.0178, 0.0252, 0.0113]
  XS_WEEKDAY_SEASON4 = (((delay(demean(returns), 3) + delay(demean(returns), 8)) + delay(demean(returns), 13)) + delay(demean(returns), 18))   Rank IC [-0.0167, -0.0116, -0.0213]
  VOLVOL_RANK_STD60 = ts_std(rank(ts_std(demean(returns), 5)), 60)   Rank IC [-0.0133, -0.0182, -0.0167]
  MAX_ATTN_MINUS_QUIET20 = (ts_max(where((volume > ts_median(volume, 60)), demean(returns), 0), 20) - ts_max(where((volume <= ts_median(volume, 60)), demean(returns), 0), 20))   Rank IC [-0.0196, -0.0161, -0.0225]
  TAILDAY_DECAY20 = decay_linear((demean(returns) > ts_quantile(demean(returns), 60, 0.95)), 20)   Rank IC [-0.0221, -0.014, -0.0172]
  XSRET_AT_DVRANK_PEAK20 = ts_sum(where((rank(dollar_volume) > ts_quantile(rank(dollar_volume), 120, 0.9)), demean(returns), 0), 20)   Rank IC [-0.0238, -0.0115, -0.0139]
  XSRET_ON_RANGERANK_JUMP20 = ts_sum(where((rank((high / low)) > (ts_mean(rank((high / low)), 20) + 0.2)), demean(returns), 0), 20)   Rank IC [-0.0281, -0.0162, -0.0125]
  XSRET_ON_DVRANK_SWING20 = ts_sum(where((abs(delta(rank(dollar_volume), 5)) > 0.25), demean(returns), 0), 20)   Rank IC [-0.0194, -0.0198, -0.0093]
  UPSHADOW_HIVOL20 = ts_mean(where((volume > ts_median(volume, 60)), ((high - max(open, close)) / open), 0), 20)   Rank IC [-0.0261, -0.0087, -0.0247]
  XSRET_ON_VOL2X60_40 = ts_sum(where((volume > (2 * ts_median(volume, 60))), demean(returns), 0), 40)   Rank IC [-0.0176, -0.0169, -0.0157]
  XSRET_IN_DVRANK_UNSTABLE20 = ts_sum(where((ts_std(rank(dollar_volume), 10) > 0.1), demean(returns), 0), 20)   Rank IC [-0.0181, -0.0183, -0.0102]
  IVOL_TERM_RATIO10_120 = (ts_std(demean(returns), 10) / (ts_std(demean(returns), 120) + 0.0001))   Rank IC [-0.025, -0.0067, -0.0139]

== Hypothesis tree (most recent 40 nodes) ==
  N71 (explore, parent R, round 8): Cross-sectional return seasonality: a stock's excess returns tend to repeat on the same weekday and at roughly monthly l | tried 3, accepted 1, best |IC| 0.0165
      notes: Weekly-lag excess-return seasonality (XS_WEEKDAY_SEASON4) was accepted (-0.017/-0.012/-0.021); monthly-lag seasonality flips sign and dollar-volume weekday seasonality is weak, so only the weekday lag structure of returns carries information.
  N72 (explore, parent R, round 8): Intermediate-horizon momentum that skips the most recent month (the classic 6-1 and 3-0.5 month momentum) behaves differ | tried 3, accepted 1, best |IC| 0.0181
      notes: Rank gap of 20-120 momentum minus last-month return was accepted (+0.018/+0.025/+0.011); plain skip-month momentum sums are Y2-only or flip sign, so momentum only works when paired against short-term reversal in rank form.
  N73 (explore, parent R, round 8): Volatility-of-volatility: stocks whose short-term idiosyncratic risk or intraday range fluctuates strongly carry uncerta | tried 3, accepted 2, best |IC| 0.0190
      notes: Range CV (RANGE_CV60) and the std of idiosyncratic-vol rank (VOLVOL_RANK_STD60) were accepted; the raw CV of rolling idio-vol flips in Y3, so rank-based or range-based vol-of-vol works but raw ratio normalisation does not.
  N74 (explore, parent R, round 8): Intraday buying pressure (close above open) and its persistence differ from close-to-close win rates, and position relat | tried 3, accepted 0, best |IC| 0.0189
      notes: Intraday up-frequency shift is just below threshold (0.012), intraday extreme-rank frequency is strong but 0.72 correlated with RET_TOPDECILE_FREQ20, and drawdown from 60-day high flips sign; intraday direction mostly repeats close-to-close win rates.
  N75 (mutate, parent N51, round 8): The MAX effect exists, but raw MAX repeats idiosyncratic volatility; the weakest step is normalisation, so measure MAX a | tried 3, accepted 0, best |IC| 0.0216
      notes: MAX minus IVOL rank is structurally IVOL_DEMEAN20 at 20 days and unstable at 60 days, and MAX times illiquidity is 0.82 correlated with IVOL; rank-differencing against volatility is not a usable normalisation.
  N76 (mutate, parent N4, round 8): Impact shocks revert, but the weakest step is the baseline and window of the shock: compare short-run impact against a r | tried 3, accepted 0, best |IC| 0.0136
      notes: Impact shocks against median 120-day baseline (0.0136), one-day spikes (0.0084) and ts_rank versions (0.0109) all fall below threshold with consistent positive sign; the existing 5-vs-60 rank shock already captures the effect.
  N77 (mutate, parent N58, round 8): Activity-regime-conditioned reversal works, but the weakest step is the condition: define regimes by intraday range (wid | tried 3, accepted 1, best |IC| 0.0211
      notes: Excess returns on dollar-volume-rank jump days was accepted (-0.028/-0.016/-0.019); wide-range-day reversal is strong but 0.71 correlated with XSRET_VW_MINUS_EW20 and the absorption condition flips sign.
  N78 (crossover, parent N7, round 8): Excess-return reversal combines with turnover instability: past losers with erratic turnover rebound most, and moves mad | tried 3, accepted 0, best |IC| 0.0218
      notes: Rank-sum of reversal and turnover CV is 0.73 correlated with DV_LOGSTD20, the correlation form collapses to XS_REV5, and stable-turnover conditioning is weak (0.010); additive combination just repeats its components.
  N79 (crossover, parent N7, round 8): Excess-return reversal is concentrated in moves made while the stock's cross-sectional liquidity rank was drifting up, i | tried 3, accepted 1, best |IC| 0.0186
      notes: Excess returns on days when liquidity rank sits above its 20-day mean was accepted; rank-sum with dollar-volume shift is 0.78 correlated with XS_REV20_DECAY and the return/rank-delta correlation is 0.71 with CORD60.
  N80 (crossover, parent N7, round 8): Excess-return reversal is stronger for moves made on days of cross-sectional impact shocks, and impact-weighted excess r | tried 3, accepted 0, best |IC| 0.0044
      notes: Impact-jump conditioning flips sign and impact-weighted minus equal-weighted excess returns is noise (|IC| < 0.006); cross-sectional impact shocks are not a useful reversal condition and this branch should be dropped.
  N81 (explore, parent R, round 9): Attention concentration: when a stock's recent trading activity is dominated by a single burst day, the price move aroun | tried 3, accepted 0, best |IC| 0.0168
      notes: Peak-day dollar-volume share is strong in Y1-Y2 but 0.72 correlated with DV_LOGSTD20 and fades in Y3; volume skew and days-since-peak are weak, so attention concentration mostly repeats liquidity dispersion.
  N82 (explore, parent R, round 9): Price-volume trend divergence: a rising volume trend without a matching price trend indicates distribution or unresolved | tried 3, accepted 0, best |IC| 0.0114
      notes: Volume trend slope, its R-square and the price-volume slope gap all flip sign in Y3; price-volume trend divergence is not stable.
  N83 (explore, parent R, round 9): Position of the price inside its multi-week trading band (stochastic oscillator) and the instability of the close relati | tried 3, accepted 0, best |IC| 0.0193
      notes: Stochastic band position flips sign in Y2, close/vwap deviation std is 0.73 correlated with IVOL_DEMEAN20, and 60-day ts_rank of close is just weak (0.013); band position adds nothing usable.
  N84 (explore, parent R, round 9): Attention sensitivity: stocks whose trading volume reacts strongly to the size of their idiosyncratic moves are attentio | tried 3, accepted 0, best |IC| 0.0113
      notes: Volume sensitivity to absolute excess moves is weak (correlations <= 0.011) or flips in Y3 (beta form); attention sensitivity is not a 1-day signal.
  N85 (mutate, parent N78, round 9): Reversal and turnover instability interact multiplicatively, not additively: the weakest step was the combination, so us | tried 3, accepted 0, best |IC| 0.0086
      notes: Multiplicative reversal x turnover CV and turnover-CV shift flip sign; conditioning on rising turnover CV is weak (0.007); multiplicative interaction fails like additive.
  N86 (mutate, parent N75, round 9): The MAX effect exists, but normalising against volatility fails; the weakest step is normalisation, so measure MAX relat | tried 3, accepted 1, best |IC| 0.0178
      notes: Recency-weighted tail-day frequency (TAILDAY_DECAY20) was accepted; MAX per average range is weak (0.012) and rank>0.97 frequency is empty, so tail frequency against own quantile works.
  N87 (mutate, parent N51, round 9): Raw MAX repeats idiosyncratic volatility; the weakest step is the missing condition, so measure MAX separately on high-a | tried 3, accepted 1, best |IC| 0.0197
      notes: MAX on high-volume days minus MAX on quiet days was accepted; MAX on attention days alone is 0.79 with IVOL_DEMEAN20 and quiet-day MAX is weak, so the attention-minus-quiet spread is the useful part.
  N88 (crossover, parent N7, round 9): Excess-return reversal per unit of turnover instability: moves made by stocks with stable turnover are informative, whil | tried 3, accepted 0, best |IC| 0.0145
      notes: Reversal per unit of turnover CV is just below threshold (0.0145, Y2 weak); return/abnormal-volume correlation is weak and the rank gap is unstable; scaling helps slightly but needs a stabler instability measure.
  N89 (crossover, parent N7, round 9): Excess-return reversal is concentrated in moves made during idiosyncratic-volatility spikes, and reversal scaled by vol- | tried 3, accepted 0, best |IC| 0.0170
      notes: Idio-vol-spike conditioning is unstable and reversal scaled by vol-of-vol is 0.83 with XS_REV20_DECAY; range-rank volatility times reversal flips sign; vol-of-vol does not condition reversal.
  N90 (crossover, parent N7, round 9): Excess-return reversal depends on liquidity-rank dynamics: moves on days of liquidity-rank collapse, or while the stock  | tried 3, accepted 1, best |IC| 0.0164
      notes: Excess returns at dollar-volume-rank peaks (q0.9 of 120 days) were accepted; liquidity-rank drop days are unstable and the product with rank std is unoriginal; only upward liquidity-rank events carry reversal.
  N91 (explore, parent R, round 10): Overnight and intraday returns are driven by different clienteles (tug of war); stocks whose overnight gaps are systemat | tried 3, accepted 0, best |IC| 0.0078
      notes: Overnight/intraday tug-of-war is noise in CSI 300: overnight-intraday correlation is weak (0.008) and both demeaned gap mean and intraday-minus-overnight rank flip sign; drop this branch.
  N92 (explore, parent R, round 10): Capital gains overhang: the distance of the price from the turnover-weighted average cost basis of holders drives dispos | tried 3, accepted 0, best |IC| 0.0131
      notes: Capital gains overhang flips sign in Y2 at 60 and 120 days and the 20-vs-120 rank shift is weak (0.013, Y3 fades); turnover-weighted cost basis is not a stable 1-day signal.
  N93 (explore, parent R, round 10): The ratio of intraday range to close-to-close volatility measures intraday noise that is absorbed by liquidity providers | tried 3, accepted 0, best |IC| 0.0039
      notes: Range-to-close-volatility ratios flip sign at every window (|IC| <= 0.011); intraday noise absorption carries no stable information.
  N94 (explore, parent R, round 10): Lead-lag between activity and excess returns: when yesterday's trading activity predicts today's excess return the stock | tried 3, accepted 0, best |IC| 0.0139
      notes: Activity/return lead-lag correlations are weak or unstable; lagged excess return vs volume is consistent negative but just below threshold (0.0139), so lead-lag adds little.
  N95 (mutate, parent N78, round 10): Reversal interacts with turnover instability, but the weakest step was the instability measure: raw volume CV repeats DV | tried 3, accepted 1, best |IC| 0.0180
      notes: Liquidity-rank swing conditioning (5-day |delta rank| > 0.25) was accepted; covariance with rank deviation is 0.82 with XSRET_VW_MINUS_EW20 and stable-rank conditioning is empty-ish noise.
  N96 (mutate, parent N75, round 10): The MAX effect exists but volatility normalisation fails; the weakest step is normalisation, so measure MAX against the  | tried 3, accepted 0, best |IC| 0.0238
      notes: ts_rank of MAX is 0.87 with XS_MAX_SHIFT5_60, MAX share of gains flips sign and outlier-over-vol is structurally IVOL; normalising MAX by own history or vol repeats existing factors.
  N97 (mutate, parent N51, round 10): Lottery demand exists, but the weakest step was the field: close-to-close MAX repeats volatility, so use intraday high e | tried 3, accepted 0, best |IC| 0.0219
      notes: Intraday-high MAX is 0.80 with IVOL_DEMEAN20, high-minus-close MAX giveback is weak (0.005) and top-decile gain decay is empty; intraday-high fields mostly repeat volatility.
  N98 (crossover, parent N7, round 10): Reversal is concentrated in moves made on days of extreme own-turnover, and reversal scaled by a long-window, more stabl | tried 3, accepted 0, best |IC| 0.0166
      notes: Volume-at-20-day-high conditioning repeats an earlier test, reversal per long-window turnover CV is just below threshold (0.0142), and clipped abnormal-volume weighting is 0.82 with XS_REV20_DECAY.
  N99 (crossover, parent N7, round 10): Reversal depends on the volatility regime of the move: excess returns made on days when the stock's range rank jumped ab | tried 3, accepted 1, best |IC| 0.0189
      notes: Excess returns on range-rank jump days was accepted (-0.028/-0.016/-0.013); return/range-rank correlation is 0.70 with it and calm-day reversal is noise, so only high-volatility-regime moves revert.
  N100 (crossover, parent N7, round 10): Reversal of moves made during liquidity-rank rises extends to longer horizons and to attention shocks without volatility | tried 3, accepted 0, best |IC| 0.0218
      notes: Longer 60/120 liquidity-rank-rise conditioning is just below threshold (0.0142), rank-weighted decay fades in Y2, and quiet-attention conditioning is 0.79 with XSRET_ON_DVRANK_JUMP20; extensions add little.
  N101 (explore, parent R, round 11): Crash-day frequency: stocks that recently had unusually many extreme negative excess-return days (relative to their own  | tried 3, accepted 0, best |IC| 0.0116
  N102 (explore, parent R, round 11): Anchoring to the 52-week high: investors anchor on the yearly high, so proximity to and recency of that high predict ret | tried 3, accepted 0, best |IC| 0.0115
  N103 (explore, parent R, round 11): Volatility term structure: when a stock's short-term idiosyncratic volatility rises above its long-run level, temporary  | tried 3, accepted 1, best |IC| 0.0152
  N104 (explore, parent R, round 11): Candle wick asymmetry: upper shadows reflect rejected buying (selling pressure at highs) and lower shadows rejected sell | tried 3, accepted 1, best |IC| 0.0198
  N105 (mutate, parent N96, round 11): MAX matters, but normalising by volatility or own history repeats existing factors; the weakest step is normalisation, s | tried 3, accepted 0, best |IC| 0.0128
  N106 (mutate, parent N97, round 11): Lottery demand exists, but raw intraday-high extremes repeat volatility; the weakest step is the field, so use cross-sec | tried 3, accepted 0, best |IC| 0.0128
  N107 (mutate, parent N78, round 11): Reversal and turnover instability interact, but additive and multiplicative combinations fail; the weakest step is the c | tried 3, accepted 0, best |IC| 0.0139
  N108 (crossover, parent N7, round 11): Reversal concentrates in excess returns made on days of large own-turnover shocks measured as multiples of median volume | tried 3, accepted 1, best |IC| 0.0167
  N109 (crossover, parent N7, round 11): Reversal is concentrated in excess returns made while the stock's own volatility is elevated relative to its norm (time- | tried 3, accepted 0, best |IC| 0.0169
  N110 (crossover, parent N7, round 11): Reversal of moves made during liquidity-rank rises works; extend it with recency weighting and with own-level dollar-vol | tried 3, accepted 1, best |IC| 0.0194

UCB suggestions (node, score): N7 0.0658, N11 0.0651, N73 0.0638, N63 0.0634, N25 0.0621, N3 0.0485, N77 0.0459, N6 0.0453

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
  ts_max(demean(returns), 20)
  ts_std(demean(returns), 60)
  ts_sum(demean(returns), 5)

== Ledger: 330 candidates: weak 119, unstable 94, correlated 41, accepted 40, unoriginal 20, empty 8, invalid 4, too_complex 2, repeat 2 ==

== Previous round (11) ==
  [N101] CRASHDAY_DECAY20 = decay_linear((demean(returns) < ts_quantile(demean(returns), 60, 0.05)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0141, 0.0003, -0.0115]
  [N101] TAIL_ASYM_FREQ60 = (ts_mean((demean(returns) > ts_quantile(demean(returns), 120, 0.9)), 60) - ts_mean((demean(returns) < ts_quantile(demean(returns), 120, 0.1)), 60))  -> weak (mean |Rank IC| 0.0116 < 0.015); Rank IC Y1-Y3 [-0.012, -0.0111, -0.0116]
  [N101] CRASHDAY_VOL_SHARE20 = (ts_sum(where((demean(returns) < ts_quantile(demean(returns), 60, 0.1)), volume, 0), 20) / (ts_sum(volume, 20) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0049, 0.0017, -0.0066]
  [N102] HIGH52_PROX = (close / ts_max(high, 252))  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC Y1-Y3 [0.0058, 0.0233, 0.0053]
  [N102] HIGH52_RECENCY = ts_argmax(high, 252)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0105, 0.0211, -0.0061]
  [N102] ANCHOR_RANK_GAP252_20 = (rank((close / ts_max(high, 252))) - rank((close / ts_max(high, 20))))  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC Y1-Y3 [0.0102, 0.0153, 0.0015]
  [N103] IVOL_TERM_RANK5_60 = (rank(ts_std(demean(returns), 5)) - rank(ts_std(demean(returns), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0108, 0.0006, -0.0072]
  [N103] IVOL_TERM_RATIO10_120 = (ts_std(demean(returns), 10) / (ts_std(demean(returns), 120) + 0.0001))  -> accepted; Rank IC Y1-Y3 [-0.025, -0.0067, -0.0139]
  [N103] IVOL_RANK_SLOPE20 = ts_slope(rank(ts_std(demean(returns), 10)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0154, -0.0087, 0.0036]
  [N104] UPSHADOW_MEAN10 = ts_mean(((high - max(open, close)) / open), 10)  -> weak (mean |Rank IC| 0.0146 < 0.015); Rank IC Y1-Y3 [-0.0199, -0.0033, -0.0205]
  [N104] SHADOW_ASYM20 = ts_mean((((high - max(open, close)) - (min(open, close) - low)) / open), 20)  -> weak (mean |Rank IC| 0.0052 < 0.015); Rank IC Y1-Y3 [-0.0118, -0.0033, -0.0006]
  [N104] UPSHADOW_HIVOL20 = ts_mean(where((volume > ts_median(volume, 60)), ((high - max(open, close)) / open), 0), 20)  -> accepted; Rank IC Y1-Y3 [-0.0261, -0.0087, -0.0247]
  [N105] MAXMIN_SUM10 = (ts_max(demean(returns), 10) + ts_min(demean(returns), 10))  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC Y1-Y3 [-0.016, -0.0117, -0.0108]
  [N105] MAXMIN_ASYM_RATIO30 = ((ts_max(demean(returns), 30) + ts_min(demean(returns), 30)) / ((ts_max(demean(returns), 30) - ts_min(demean(returns), 30)) + 0.0001))  -> weak (mean |Rank IC| 0.0101 < 0.015); Rank IC Y1-Y3 [-0.0107, -0.0065, -0.0131]
  [N105] MAX_VS_Q90_RANK = (rank(ts_max(demean(returns), 10)) - rank(ts_quantile(demean(returns), 60, 0.9)))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.009, -0.0128, 0.0014]
  [N106] HIGHOPEN_TOPFREQ_SHIFT20_120 = (ts_mean((rank((high / open)) > 0.9), 20) - ts_mean((rank((high / open)) > 0.9), 120))  -> empty (constant or mostly missing on the training period)
  [N106] CLOSE_AT_HIGH_FREQ20 = ts_mean(((close >= (high * 0.995)) * (returns > 0)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0028, -0.0049, 0.0124]
  [N106] RETRACE_ON_TOPDAYS20 = ts_mean(where((demean(returns) > ts_quantile(demean(returns), 60, 0.9)), ((high - close) / close), 0), 20)  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC Y1-Y3 [-0.0183, -0.0079, -0.0121]
  [N107] REV10_IN_HIGH_TURNCV = where((rank((ts_std(volume, 60) / (ts_mean(volume, 120) + 1))) > 0.7), ts_mean(demean(returns), 10), 0)  -> empty (constant or mostly missing on the training period)
  [N107] REV10_IN_LOW_TURNCV = where((rank((ts_std(volume, 60) / (ts_mean(volume, 120) + 1))) < 0.3), ts_mean(demean(returns), 10), 0)  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC Y1-Y3 [-0.0168, -0.0114, -0.0135]
  [N107] REV_TURNCV_RANKPROD = (rank(ts_mean(demean(returns), 10)) * rank((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1))))  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC Y1-Y3 [-0.0119, -0.008, -0.0014]
  [N108] XSRET_ON_VOL2X20 = ts_sum(where((volume > (2 * ts_median(volume, 20))), demean(returns), 0), 20)  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC Y1-Y3 [-0.0201, -0.0162, -0.0071]
  [N108] XSRET_ON_VOL2X60_40 = ts_sum(where((volume > (2 * ts_median(volume, 60))), demean(returns), 0), 40)  -> accepted; Rank IC Y1-Y3 [-0.0176, -0.0169, -0.0157]
  [N108] XSRET_ON_THIN_DAYS20 = ts_sum(where((volume < (0.6 * ts_median(volume, 60))), demean(returns), 0), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0059, 0.0002, -0.008]
  [N109] XSRET_IN_VOLSPIKE_REGIME20 = ts_sum(where((ts_std(demean(returns), 5) > ts_std(demean(returns), 60)), demean(returns), 0), 20)  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC Y1-Y3 [-0.0141, -0.0127, -0.0117]
  [N109] XSRET_ON_OWN_WIDE_RANGE20 = ts_sum(where(((high / low) > ts_quantile((high / low), 60, 0.8)), demean(returns), 0), 20)  -> repeat (already tested in an earlier round); Rank IC Y1-Y3 [-0.0244, -0.0134, -0.013]
  [N109] XSRET_IN_RANGEVOL_REGIME20 = ts_sum(where((ts_std((high / low), 10) > ts_std((high / low), 60)), demean(returns), 0), 20)  -> weak (mean |Rank IC| 0.0106 < 0.015); Rank IC Y1-Y3 [-0.0126, -0.0058, -0.0135]
  [N110] XSRET_DVRANK_RISE_DECAY20 = decay_linear(where((rank(dollar_volume) > (ts_mean(rank(dollar_volume), 60) + 0.1)), demean(returns), 0), 20)  -> correlated (rank correlation 0.71 with XSRET_ON_DVRANK_RISE20); Rank IC Y1-Y3 [-0.0227, -0.0196, -0.0158]
  [N110] XSRET_AT_OWN_DVPEAK40 = ts_sum(where((dollar_volume > ts_quantile(dollar_volume, 120, 0.9)), demean(returns), 0), 40)  -> weak (mean |Rank IC| 0.0137 < 0.015); Rank IC Y1-Y3 [-0.0104, -0.0087, -0.0219]
  [N110] XSRET_IN_DVRANK_UNSTABLE20 = ts_sum(where((ts_std(rank(dollar_volume), 10) > 0.1), demean(returns), 0), 20)  -> accepted; Rank IC Y1-Y3 [-0.0181, -0.0183, -0.0102]

== Your task (round 12) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N96: The MAX effect exists but volatility normalisation fails; the weakest step is normalisation, so measure MAX against the  (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('unoriginal', 1)])
   - 1 x mutate N97: Lottery demand exists, but the weakest step was the field: close-to-close MAX repeats volatility, so use intraday high e (tried 3, accepted 0, rejections [('correlated', 1), ('weak', 1), ('empty', 1)])
   - 1 x mutate N78: Excess-return reversal combines with turnover instability: past losers with erratic turnover rebound most, and moves mad (tried 3, accepted 0, rejections [('correlated', 1), ('unoriginal', 1), ('weak', 1)])
   - 1 x crossover N7 x N11: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Instability of a stock's own trading activity (liquidity risk) is priced: stocks whose tur]
   - 1 x crossover N7 x N73: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Volatility-of-volatility: stocks whose short-term idiosyncratic risk or intraday range flu]
   - 1 x crossover N7 x N63: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Instability and drift of a stock's cross-sectional liquidity rank capture changes in inves]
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
