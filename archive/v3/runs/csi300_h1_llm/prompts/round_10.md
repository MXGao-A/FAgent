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

== Library: 54 factors (20 seed + 34 mined); most recent 60 shown ==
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

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Excess-return autocorrelation and skewness are noise (|IC| <= 0.013, autocorr ~0.003) and the variance ratio collapses structurally to XS_REV5; serial dependence of excess returns carries no 1-day information.
  N62 (explore, parent R, round 7): Path efficiency (net price change divided by the total distance travelled) separates orderly informed trends from choppy | tried 3, accepted 0, best |IC| 0.0085
      notes: Path efficiency is weak at 60 days and flips sign in Y3 at 20 days and in the 10/60 shift; orderly-versus-choppy trend quality is not a stable signal in CSI 300.
  N63 (explore, parent R, round 7): Instability and drift of a stock's cross-sectional liquidity rank capture changes in investor clientele and attention th | tried 3, accepted 2, best |IC| 0.0186
      notes: Liquidity-rank instability (DV_RANK_STD60) and rank drift (DV_RANK_SHIFT5_120) were both accepted; the rank slope fades in Y3 (0.0139), so level shifts and dispersion of liquidity rank work but linear trends do not.
  N64 (explore, parent R, round 7): How a stock's excess-return variance splits between upside and downside, and how fat-tailed it is, captures preference f | tried 3, accepted 0, best |IC| 0.0160
      notes: Upside variance share is strong but 0.76 correlated with XS_REV20_DECAY, downside semivariance ratio is weak (0.011) and the tail ratio is structurally IVOL_DEMEAN20; variance splits mostly repeat reversal.
  N65 (mutate, parent N51, round 7): The MAX effect exists, but the weakest step is the normalisation: MAX must be measured relative to the stock's own volat | tried 3, accepted 1, best |IC| 0.0184
      notes: Short-versus-long MAX shift (XS_MAX_SHIFT5_60) was accepted; MAX over own volatility is structurally IVOL_DEMEAN20 and days-since-MAX is weak, so the change in MAX works but vol-ratio normalisation does not.
  N66 (mutate, parent N4, round 7): Illiquidity is priced, but the weakest step is the illiquidity measure: use transaction-cost proxies from the price path | tried 3, accepted 0, best |IC| 0.0068
      notes: Zero-return frequency and the Roll spread are weak or sign-unstable (|IC| <= 0.007 apart from Y3); price-path transaction-cost proxies do not capture illiquidity in large-cap CSI 300.
  N67 (mutate, parent N58, round 7): Activity-regime-conditioned reversal works, but the weakest step is the condition: thin versus thick days must be define | tried 3, accepted 0, best |IC| 0.0007
      notes: Cross-sectional rank conditions on abnormal volume give empty or unstable factors, and the narrow-range condition collapses to KLEN; rank-of-ratio conditioning is the wrong condition definition.
  N68 (crossover, parent N7, round 7): Excess-return reversal interacts with turnover instability: moves made while activity is collapsing or while volume co-m | tried 3, accepted 0, best |IC| 0.0030
      notes: Reversal conditioned on volume collapse, erratic regime or abs-excess/volume correlation is pure noise with sign flips (|IC| < 0.009); turnover-instability interaction with reversal via conditioning fails.
  N69 (crossover, parent N7, round 7): Excess-return reversal is stronger for moves that were large relative to the stock's normal liquidity, with impact measu | tried 3, accepted 0, best |IC| 0.0098
      notes: Average-impact conditioning gave an empty factor, return/liquidity-rank correlation fades after Y1 and the reversal-minus-impact rank gap is unstable; liquidity-relative move size adds nothing beyond reversal.
  N70 (crossover, parent N7, round 7): Abnormal turnover signals attention shocks, and reversal concentrates in excess returns accompanied by cross-sectionally | tried 3, accepted 0, best |IC| 0.0082
      notes: Signed abnormal turnover rank is weak with a positive sign (0.008), lagged turnover/return correlation flips, and spike-conditioned REV5 is structurally XS_REV5; signed turnover ranks do not isolate attention shocks.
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
  N82 (explore, parent R, round 9): Price-volume trend divergence: a rising volume trend without a matching price trend indicates distribution or unresolved | tried 3, accepted 0, best |IC| 0.0114
  N83 (explore, parent R, round 9): Position of the price inside its multi-week trading band (stochastic oscillator) and the instability of the close relati | tried 3, accepted 0, best |IC| 0.0193
  N84 (explore, parent R, round 9): Attention sensitivity: stocks whose trading volume reacts strongly to the size of their idiosyncratic moves are attentio | tried 3, accepted 0, best |IC| 0.0113
  N85 (mutate, parent N78, round 9): Reversal and turnover instability interact multiplicatively, not additively: the weakest step was the combination, so us | tried 3, accepted 0, best |IC| 0.0086
  N86 (mutate, parent N75, round 9): The MAX effect exists, but normalising against volatility fails; the weakest step is normalisation, so measure MAX relat | tried 3, accepted 1, best |IC| 0.0178
  N87 (mutate, parent N51, round 9): Raw MAX repeats idiosyncratic volatility; the weakest step is the missing condition, so measure MAX separately on high-a | tried 3, accepted 1, best |IC| 0.0197
  N88 (crossover, parent N7, round 9): Excess-return reversal per unit of turnover instability: moves made by stocks with stable turnover are informative, whil | tried 3, accepted 0, best |IC| 0.0145
  N89 (crossover, parent N7, round 9): Excess-return reversal is concentrated in moves made during idiosyncratic-volatility spikes, and reversal scaled by vol- | tried 3, accepted 0, best |IC| 0.0170
  N90 (crossover, parent N7, round 9): Excess-return reversal depends on liquidity-rank dynamics: moves on days of liquidity-rank collapse, or while the stock  | tried 3, accepted 1, best |IC| 0.0164

UCB suggestions (node, score): N7 0.0657, N11 0.0650, N73 0.0637, N63 0.0634, N25 0.0620, N3 0.0484, N77 0.0459, N6 0.0453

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
  ts_sum(demean(returns), 5)

== Ledger: 270 candidates: weak 97, unstable 75, correlated 34, accepted 34, unoriginal 19, empty 5, invalid 4, too_complex 2 ==

== Previous round (9) ==
  [N81] DV_PEAK_SHARE20 = (ts_max(dollar_volume, 20) / (ts_sum(dollar_volume, 20) + 1e-12))  -> correlated (rank correlation 0.72 with DV_LOGSTD20); Rank IC Y1-Y3 [-0.0213, -0.0249, -0.0043]
  [N81] VOL_SKEW20 = ts_skew(volume, 20)  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC Y1-Y3 [-0.0045, -0.0165, -0.0003]
  [N81] DV_PEAK_AGE20 = ts_argmax(dollar_volume, 20)  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC Y1-Y3 [-0.0106, -0.0142, -0.0064]
  [N82] VOL_SLOPE_NORM20 = (ts_slope(volume, 20) / (ts_median(volume, 120) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0182, -0.0182, 0.0023]
  [N82] PRICE_VOL_SLOPE_GAP20 = (rank((ts_slope(close, 20) / close)) - rank((ts_slope(volume, 20) / (ts_median(volume, 120) + 1e-12))))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0012, 0.0079, -0.0098]
  [N82] VOL_TREND_RSQ20 = ts_rsquare(volume, 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.009, -0.0047, 0.0037]
  [N83] STOCH_POS60 = ((close - ts_min(low, 60)) / ((ts_max(high, 60) - ts_min(low, 60)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0112, 0.0099, -0.0202]
  [N83] CLOSE_VWAP_DEV_STD20 = ts_std((close / vwap), 20)  -> correlated (rank correlation 0.73 with IVOL_DEMEAN20); Rank IC Y1-Y3 [-0.021, -0.0102, -0.0267]
  [N83] CLOSE_TSRANK60 = ts_rank(close, 60)  -> weak (mean |Rank IC| 0.0131 < 0.015); Rank IC Y1-Y3 [-0.0175, -0.0033, -0.0185]
  [N84] ABSXS_VOL_CORR60 = ts_corr(abs(demean(returns)), volume, 60)  -> weak (mean |Rank IC| 0.0048 < 0.015); Rank IC Y1-Y3 [-0.0033, -0.002, -0.009]
  [N84] ABSXS_DVRANK_CORR20 = ts_corr(abs(demean(returns)), rank(dollar_volume), 20)  -> weak (mean |Rank IC| 0.0113 < 0.015); Rank IC Y1-Y3 [-0.0133, -0.0154, -0.0052]
  [N84] VOL_RESP_BETA60 = (ts_cov(abs(demean(returns)), (volume / (ts_median(volume, 60) + 1)), 60) / ((ts_std(abs(demean(returns)), 60) * ts_std(abs(demean(returns)), 60)) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0087, -0.0222, 0.0051]
  [N85] REV10_X_TURNCV20 = (rank(ts_mean(demean(returns), 10)) * rank((ts_std(volume, 20) / (ts_median(volume, 20) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0004, -0.0125, 0.0045]
  [N85] XSRET_IN_TURNCV_RISE20 = ts_sum(where(((ts_std(volume, 5) / (ts_median(volume, 20) + 1)) > (ts_std(volume, 60) / (ts_median(volume, 60) + 1))), demean(returns), 0), 20)  -> weak (mean |Rank IC| 0.0070 < 0.015); Rank IC Y1-Y3 [-0.0095, -0.0076, -0.0039]
  [N85] TURNCV_SHIFT10_60 = ((ts_std(volume, 10) / (ts_median(volume, 10) + 1)) - (ts_std(volume, 60) / (ts_median(volume, 60) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0122, 0.0141, -0.0004]
  [N86] MAX_PER_RANGE20 = (ts_max(demean(returns), 20) / (ts_mean(((high / low) - 1), 20) + 0.0001))  -> weak (mean |Rank IC| 0.0117 < 0.015); Rank IC Y1-Y3 [-0.0185, -0.0103, -0.0063]
  [N86] TAILDAY_DECAY20 = decay_linear((demean(returns) > ts_quantile(demean(returns), 60, 0.95)), 20)  -> accepted; Rank IC Y1-Y3 [-0.0221, -0.014, -0.0172]
  [N86] MAX_RANK_FREQ20 = ts_mean((rank(returns) > 0.97), 20)  -> empty (constant or mostly missing on the training period)
  [N87] MAX_ATTN20 = ts_max(where((volume > ts_median(volume, 60)), demean(returns), 0), 20)  -> correlated (rank correlation 0.79 with IVOL_DEMEAN20); Rank IC Y1-Y3 [-0.0225, -0.0109, -0.0258]
  [N87] MAX_QUIET20 = ts_max(where((volume <= ts_median(volume, 60)), demean(returns), 0), 20)  -> weak (mean |Rank IC| 0.0066 < 0.015); Rank IC Y1-Y3 [0.0029, 0.0149, 0.002]
  [N87] MAX_ATTN_MINUS_QUIET20 = (ts_max(where((volume > ts_median(volume, 60)), demean(returns), 0), 20) - ts_max(where((volume <= ts_median(volume, 60)), demean(returns), 0), 20))  -> accepted; Rank IC Y1-Y3 [-0.0196, -0.0161, -0.0225]
  [N88] REV20_PER_TURNCV = (ts_mean(demean(returns), 20) / ((ts_std(volume, 20) / (ts_median(volume, 60) + 1)) + 0.5))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC Y1-Y3 [-0.0201, -0.0087, -0.0146]
  [N88] XSRET_ABNVOL_CORR20 = ts_corr(demean(returns), abs(((volume / (ts_median(volume, 20) + 1)) - 1)), 20)  -> weak (mean |Rank IC| 0.0093 < 0.015); Rank IC Y1-Y3 [-0.0107, -0.0139, -0.0032]
  [N88] REV10_MINUS_TURNCV_RANK = (rank(ts_mean(demean(returns), 10)) - rank((ts_std(volume, 10) / (ts_median(volume, 60) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0005, 0.0116, -0.0041]
  [N89] XSRET_ON_IVOL_SPIKE20 = ts_sum(where((ts_std(demean(returns), 5) > (1.5 * ts_std(demean(returns), 60))), demean(returns), 0), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0001, -0.0112, -0.0091]
  [N89] REV20_PER_VOLVOL60 = (ts_mean(demean(returns), 20) / (ts_std(ts_std(demean(returns), 5), 60) + 0.0001))  -> correlated (rank correlation 0.83 with XS_REV20_DECAY); Rank IC Y1-Y3 [-0.0218, -0.0121, -0.0172]
  [N89] RANGE_RANKVOL_X_REV10 = (rank(ts_std(rank((high / low)), 20)) * rank(ts_mean(demean(returns), 10)))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0042, 0.0001, 0.0117]
  [N90] XSRET_ON_DVRANK_DROP20 = ts_sum(where((delta(rank(dollar_volume), 1) < -0.2), demean(returns), 0), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0095, -0.005, -0.0011]
  [N90] XSRET_AT_DVRANK_PEAK20 = ts_sum(where((rank(dollar_volume) > ts_quantile(rank(dollar_volume), 120, 0.9)), demean(returns), 0), 20)  -> accepted; Rank IC Y1-Y3 [-0.0238, -0.0115, -0.0139]
  [N90] REV20_X_DVRANK_STD60 = (ts_mean(demean(returns), 20) * rank(ts_std(rank(dollar_volume), 60)))  -> unoriginal (structural similarity 1.00 with DV_RANK_STD60)

== Your task (round 10) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N78: Excess-return reversal combines with turnover instability: past losers with erratic turnover rebound most, and moves mad (tried 3, accepted 0, rejections [('correlated', 1), ('unoriginal', 1), ('weak', 1)])
   - 1 x mutate N75: The MAX effect exists, but raw MAX repeats idiosyncratic volatility; the weakest step is normalisation, so measure MAX a (tried 3, accepted 0, rejections [('unoriginal', 1), ('unstable', 1), ('correlated', 1)])
   - 1 x mutate N51: Lottery-like demand: stocks with extreme recent single-day excess gains (MAX effect) are overpriced by retail investors  (tried 3, accepted 0, rejections [('correlated', 2), ('weak', 1)])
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
