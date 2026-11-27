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

== Library: 35 factors (20 seed + 15 mined); most recent 60 shown ==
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

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha20 seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Root only; no expansions tried yet. Seed library is dominated by close-volume correlations, trend R-squared, residuals and short-window volatility, so new mechanisms should avoid plain close-volume correlation and trend-fit shapes.
  N1 (explore, parent R, round 1): Short-term reversal in A-shares is concentrated in the overnight vs intraday split: overnight gaps and intraday moves re | tried 3, accepted 0, best |IC| 0.0184
      notes: Raw overnight mean is sign-unstable and raw intraday mean is just XS_REV5 in disguise (corr 0.88); market-wide overnight moves likely contaminate the signal, so cross-sectional demeaning and the overnight/intraday interaction are untested.
  N2 (explore, parent R, round 1): Lottery-like stocks with extreme recent daily returns are overpriced and subsequently underperform (MAX effect). | tried 3, accepted 0, best |IC| 0.0154
      notes: MAX effect is captured by IVOL_DEMEAN20 (corr 0.76); max+min spread and skew are weak, so lottery features add little beyond volatility in CSI 300.
  N3 (explore, parent R, round 1): Abnormal turnover relative to its own history signals attention shocks that predict subsequent reversal. | tried 3, accepted 1, best |IC| 0.0237
      notes: Abnormal dollar-volume z-score works (IC -0.034/-0.019/-0.018) and absorbs simple volume ratios and ts_rank (corr 0.71-0.79); further gains need conditioning, not new volume ratios.
  N4 (explore, parent R, round 1): Illiquid stocks (high price impact per unit traded) earn a premium and impact shocks revert. | tried 3, accepted 0, best |IC| 0.0188
      notes: Amihud level is weak and decaying in Y3; the 5/60 impact shock has stable positive IC (0.021/0.014/0.006) just below threshold, suggesting a more robust (median, different window) shock definition.
  N5 (explore, parent R, round 1): Where the close sits within the daily high-low range reflects end-of-day buying pressure that partially reverts. | tried 3, accepted 1, best |IC| 0.0150
      notes: CLV_MEAN5 accepted with stable negative IC; upper shadow and 20-day channel position are weak, so the information sits in the short-horizon daily close location.
  N6 (explore, parent R, round 1): Idiosyncratic volatility relative to the market is negatively priced and its shocks are informative. | tried 3, accepted 1, best |IC| 0.0205
      notes: Demeaned-return volatility accepted but Y2 is weak (-0.006); vol ratios and downside share are unstable or weak, so vol shape adds little while level dominates.
  N7 (explore, parent R, round 1): Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing market moves. | tried 3, accepted 2, best |IC| 0.0210
      notes: Most productive node: two market-demeaned reversal factors accepted with very stable IC; VWAP deviation is redundant with XS_REV5, so new value must come from conditioning the reversal.
  N8 (explore, parent R, round 1): Volume-conditioned returns: price moves on high volume persist while those on low volume revert. | tried 3, accepted 0, best |IC| 0.0142
      notes: Volume-weighted and low-volume-conditioned returns are weak; the high-volume persistence story is not supported on raw returns and should be retried with demeaned returns and abnormal-volume conditioning.
  N9 (explore, parent R, round 1): Gap and intraday range behaviour: high-low range expansion and gap volatility capture uncertainty that is priced. | tried 3, accepted 0, best |IC| 0.0184
      notes: Parkinson range is just volatility (corr 0.85 with IVOL); gap std is unstable and range shock weak, so range must be normalised by close-to-close volatility to isolate a new component.
  N10 (explore, parent R, round 1): Distance to long-horizon extremes (anchoring) and medium-term momentum excluding the latest month predict returns. | tried 3, accepted 0, best |IC| 0.0123
      notes: 52-week-high distance and 120-20 momentum have positive but Y2-concentrated IC (weak); days-since-max is unstable; anchoring/momentum is not reliable in this universe at daily horizon.
  N11 (explore, parent R, round 2): Instability of a stock's own trading activity (liquidity risk) is priced: stocks whose turnover is erratic earn lower su | tried 3, accepted 2, best |IC| 0.0203
      notes: Productive: log dollar-volume std (20d) and volume CV (60d) accepted with negative IC, though both fade in one year (Y3 for DV_LOGSTD20, Y3 for VOL_CV60); volume skew is sign-unstable, so dispersion level, not shape, carries the signal.
  N12 (explore, parent R, round 2): The efficiency of the recent price path (trend versus noise) predicts returns: choppy, mean-reverting paths differ from  | tried 3, accepted 0, best |IC| 0.0084
      notes: Path efficiency and return autocorrelation are weak or unstable (|IC| < 0.013); variance ratio failed only because sqrt of a constant is invalid, so constants must be written as literals (e.g. 2.236).
  N13 (explore, parent R, round 2): How strongly trading volume responds to absolute price moves (volume-volatility elasticity) reveals disagreement and ret | tried 3, accepted 1, best |IC| 0.0154
      notes: Correlation of volume with absolute moves or range is unstable/weak, but up-day volume share was accepted (-0.020/-0.009/-0.017), so directional volume asymmetry matters more than volume-volatility elasticity.
  N14 (explore, parent R, round 2): Intraday price formation relative to the day's typical price (open and close versus vwap proxy) captures where informed  | tried 3, accepted 0, best |IC| 0.0126
      notes: Open/close vs vwap deviations are weak (best -0.013 for demeaned close-vwap); open-vwap has positive but Y1-concentrated IC; the vwap proxy adds little beyond CLV and reversal.
  N15 (mutate, parent N4, round 2): Price-impact shocks revert, but the shock must be measured robustly: use medians and an intermediate window so single ex | tried 3, accepted 0, best |IC| 0.0120
      notes: Median-based impact shocks are weaker than the original 5/60 mean shock (|IC| 0.006-0.012); robustifying did not help, so the impact level/shock mechanism needs cross-sectional normalisation or a different conditioning.
  N16 (mutate, parent N1, round 2): Overnight versus intraday reversal only becomes stable once market-wide overnight moves are removed and the two componen | tried 3, accepted 0, best |IC| 0.0107
      notes: Demeaned overnight sums are pure noise (|IC| < 0.005); intraday-minus-overnight has the right sign but Y2 collapses (-0.002), so overnight information is too noisy at 10-20 day sums.
  N17 (mutate, parent N9, round 2): Range and gap behaviour carry information only after normalising by close-to-close volatility, isolating intraday noise  | tried 3, accepted 0, best |IC| 0.0134
      notes: Range normalised by close-to-close vol is unstable; plain range z-score (-0.017/-0.005/-0.018) is close to threshold, suggesting own-history range shocks with a longer baseline may pass.
  N18 (crossover, parent N7, round 2): Market-demeaned reversal is stronger when the excess return occurred on abnormally high turnover (attention-driven overr | tried 3, accepted 0, best |IC| 0.0168
      notes: High-volume-conditioned reversal is strong (-0.024/-0.013/-0.014) but 0.72 correlated with XS_REV20_DECAY; DV-zscore-weighted reversal was structurally identical to DV_ZSCORE60, so conditioning must change the structure more.
  N19 (crossover, parent N7, round 2): The shape of the idiosyncratic return distribution (asymmetry and recent change in idiosyncratic volatility), rather tha | tried 3, accepted 0, best |IC| 0.0133
      notes: Idiosyncratic skew is dead (|IC| 0.004); IVOL shock 5/60 is close (-0.020/-0.002/-0.018) but Y2-weak; t-stat reversal is untested due to invalid sqrt constant.
  N20 (crossover, parent N7, round 2): End-of-day buying pressure (close location) relative to the cross-section, and conditioned on volume or direction, rever | tried 3, accepted 0, best |IC| 0.0096
      notes: Cross-sectionally demeaned and volume-weighted CLV are weak (~0.009); CLV information is fully captured by CLV_MEAN5 and short-horizon reversal.
  N21 (explore, parent R, round 3): Systematic co-movement with the market (beta and correlation to the equal-weighted index) is priced in CSI 300, with hig | tried 3, accepted 1, best |IC| 0.0161
  N22 (explore, parent R, round 3): The frequency (not magnitude) of outperforming days captures persistent retail buying and investor attention, which reve | tried 3, accepted 1, best |IC| 0.0202
  N23 (explore, parent R, round 3): Liquidity level and long-run turnover trend (size/attention proxies) are priced: heavily traded, rising-attention stocks | tried 3, accepted 1, best |IC| 0.0180
  N24 (explore, parent R, round 3): Drawdown from the recent peak, scaled by the stock's own volatility, measures capitulation versus overextension at short | tried 3, accepted 0, best |IC| 0.0124
  N25 (mutate, parent N4, round 3): Price-impact shocks revert, but impact must be compared across stocks (cross-sectional rank) rather than in raw levels,  | tried 3, accepted 2, best |IC| 0.0173
  N26 (mutate, parent N1, round 3): Overnight vs intraday information is real but noisy; it becomes usable only when measured with short windows and rank/vo | tried 3, accepted 0, best |IC| 0.0083
  N27 (mutate, parent N9, round 3): Range expansion carries information as a shock against the stock's own longer history (and relative to the market), not  | tried 3, accepted 1, best |IC| 0.0152
  N28 (crossover, parent N7, round 3): Market-demeaned reversal is stronger in stocks whose trading activity is erratic, and returns earned on abnormal-activit | tried 3, accepted 1, best |IC| 0.0159
  N29 (crossover, parent N7, round 3): Excess-return reversal depends on attention: moves on quiet (below-normal turnover) days drift, while losers with attent | tried 3, accepted 0, best |IC| 0.0000
  N30 (crossover, parent N7, round 3): Reversal is about the significance of the excess move relative to idiosyncratic volatility, and the variance-weighted di | tried 3, accepted 0, best |IC| 0.0175

UCB suggestions (node, score): N7 0.0652, N11 0.0645, N25 0.0615, N3 0.0479, N6 0.0448, N22 0.0444, N23 0.0422, N21 0.0403

== Over-used sub-formulas (rejected) ==
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  log((dollar_volume + 1))

== Ledger: 90 candidates: weak 38, unstable 17, accepted 15, correlated 10, unoriginal 7, invalid 3 ==

== Previous round (3) ==
  [N21] MKT_CORR60 = ts_corr(returns, (returns - demean(returns)), 60)  -> accepted; Rank IC Y1-Y3 [0.0228, 0.0085, 0.017]
  [N21] MKT_BETA20 = (ts_cov(returns, (returns - demean(returns)), 20) / ((ts_std((returns - demean(returns)), 20) * ts_std((returns - demean(returns)), 20)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0093, 0.0054, -0.0009]
  [N21] MKT_R2_GAP = (ts_corr(returns, (returns - demean(returns)), 20) - ts_corr(returns, (returns - demean(returns)), 120))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC Y1-Y3 [0.0212, 0.0072, 0.0139]
  [N22] XS_WINRATE20 = ts_mean((demean(returns) > 0), 20)  -> weak (mean |Rank IC| 0.0114 < 0.015); Rank IC Y1-Y3 [-0.017, -0.0039, -0.0133]
  [N22] UP_CANDLE_SHARE10 = ts_mean((close > open), 10)  -> weak (mean |Rank IC| 0.0111 < 0.015); Rank IC Y1-Y3 [-0.0168, -0.0014, -0.0151]
  [N22] WINRATE_SHIFT20_120 = (ts_mean((demean(returns) > 0), 20) - ts_mean((demean(returns) > 0), 120))  -> accepted; Rank IC Y1-Y3 [-0.0251, -0.0198, -0.0157]
  [N23] LOG_DV_MEAN60 = ts_mean(log((dollar_volume + 1)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0147, 0.0155, -0.0088]
  [N23] DV_LEVEL_RANK250 = ts_rank(ts_mean(log((dollar_volume + 1)), 20), 250)  -> invalid (look-back 270 > 252 days)
  [N23] VOL_AUTOCORR20 = ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 20)  -> accepted; Rank IC Y1-Y3 [-0.0222, -0.0273, -0.0044]
  [N24] DD20_VOLADJ = (((close / ts_max(high, 20)) - 1) / (ts_std(returns, 20) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0141, 0.0025, -0.0165]
  [N24] RUNUP20_VOLADJ = (((close / ts_min(low, 20)) - 1) / (ts_std(returns, 20) + 1e-12))  -> weak (mean |Rank IC| 0.0124 < 0.015); Rank IC Y1-Y3 [-0.0155, -0.0084, -0.0134]
  [N24] DAYS_SINCE_LOW10 = ts_argmin(low, 10)  -> weak (mean |Rank IC| 0.0105 < 0.015); Rank IC Y1-Y3 [0.0164, 0.0088, 0.0063]
  [N25] IMPACT_RANKSHOCK5_60 = (rank(ts_mean((abs(returns) / (dollar_volume + 1e-12)), 5)) - rank(ts_mean((abs(returns) / (dollar_volume + 1e-12)), 60)))  -> accepted; Rank IC Y1-Y3 [0.0224, 0.0162, 0.0081]
  [N25] IMPACT_TSZ120 = ts_zscore(log((ts_mean((abs(returns) / (dollar_volume + 1e-12)), 5) + 1e-15)), 120)  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC Y1-Y3 [0.0143, 0.0109, 0.0083]
  [N25] RANGE_MINUS_LIQ_RANK20 = (rank(ts_mean(((high - low) / close), 20)) - rank(ts_mean(log((dollar_volume + 1)), 20)))  -> accepted; Rank IC Y1-Y3 [-0.0238, -0.0117, -0.0163]
  [N26] INTRA_OVN_RANKDIFF10 = (rank(ts_mean(((close / open) - 1), 10)) - rank(ts_mean(((open / delay(close, 1)) - 1), 10)))  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC Y1-Y3 [-0.0149, -0.0002, -0.0099]
  [N26] OVN_XS_TSTAT5 = (ts_sum(demean(((open / delay(close, 1)) - 1)), 5) / (ts_std(((open / delay(close, 1)) - 1), 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0024, -0.008, -0.0057]
  [N26] OVN_POS_SHARE20 = ts_mean((demean(((open / delay(close, 1)) - 1)) > 0), 20)  -> weak (mean |Rank IC| 0.0052 < 0.015); Rank IC Y1-Y3 [0.0051, 0.0065, 0.0039]
  [N27] RANGE_SHOCK5_60 = (log((ts_mean(log((high / low)), 5) + 1e-06)) - log((ts_median(log((high / low)), 60) + 1e-06)))  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC Y1-Y3 [-0.0143, -0.0097, -0.0166]
  [N27] RANGE_XS_ZSCORE60 = ts_zscore(demean(log((high / low))), 60)  -> accepted; Rank IC Y1-Y3 [-0.0187, -0.0064, -0.0206]
  [N27] RANGE_RANK_SHIFT5_60 = (ts_mean(rank(log((high / low))), 5) - ts_mean(rank(log((high / low))), 60))  -> weak (mean |Rank IC| 0.0132 < 0.015); Rank IC Y1-Y3 [-0.015, -0.0063, -0.0182]
  [N28] XSREV10_X_DVSTD60 = (rank(ts_sum(demean(returns), 10)) * rank(ts_std(log((dollar_volume + 1)), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0068, -0.0097, 0.0004]
  [N28] XSRET_ON_ACTIVITY_SPIKE20 = ts_sum(where((abs(ts_zscore(log((dollar_volume + 1)), 20)) > 1.5), demean(returns), 0), 20)  -> accepted; Rank IC Y1-Y3 [-0.0198, -0.0151, -0.0129]
  [N28] IVOL_PER_DVSTD20 = (ts_std(demean(returns), 20) / (ts_std(log((dollar_volume + 1)), 20) + 1e-06))  -> unoriginal (structural similarity 1.00 with IVOL_DEMEAN20)
  [N29] QUIET_XS_RET10 = ts_sum(where((ts_zscore(log((dollar_volume + 1)), 60) < 0), demean(returns), 0), 10)  -> unoriginal (structural similarity 1.00 with DV_ZSCORE60)
  [N29] ATTN_X_LOSER5 = (rank(ts_zscore(log((dollar_volume + 1)), 60)) * rank(-(ts_sum(demean(returns), 5))))  -> unoriginal (structural similarity 1.00 with DV_ZSCORE60)
  [N29] DVZ_CHANGE5 = delta(ts_zscore(log((dollar_volume + 1)), 60), 5)  -> unoriginal (structural similarity 1.00 with DV_ZSCORE60)
  [N30] XS_REV_TSTAT10_60 = (ts_sum(demean(returns), 10) / (ts_std(demean(returns), 60) + 1e-12))  -> correlated (rank correlation 0.86 with XS_REV20_DECAY); Rank IC Y1-Y3 [-0.0209, -0.0152, -0.0165]
  [N30] XSREV20_X_IVOL = (ts_sum(demean(returns), 20) * rank(ts_std(demean(returns), 20)))  -> unoriginal (structural similarity 1.00 with IVOL_DEMEAN20)
  [N30] IVAR_DIRECTION20 = (ts_mean(signed_power(demean(returns), 2), 20) / (ts_mean((demean(returns) * demean(returns)), 20) + 1e-12))  -> correlated (rank correlation 0.76 with XS_REV20_DECAY); Rank IC Y1-Y3 [-0.0201, -0.0119, -0.0161]

== Your task (round 4) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Illiquid stocks (high price impact per unit traded) earn a premium and impact shocks revert. (tried 3, accepted 0, rejections [('weak', 2), ('correlated', 1)])
   - 1 x mutate N1: Short-term reversal in A-shares is concentrated in the overnight vs intraday split: overnight gaps and intraday moves re (tried 3, accepted 0, rejections [('unstable', 1), ('correlated', 1), ('weak', 1)])
   - 1 x mutate N9: Gap and intraday range behaviour: high-low range expansion and gap volatility capture uncertainty that is priced. (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('weak', 1)])
   - 1 x crossover N7 x N11: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Instability of a stock's own trading activity (liquidity risk) is priced: stocks whose tur]
   - 1 x crossover N7 x N25: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Price-impact shocks revert, but impact must be compared across stocks (cross-sectional ran]
   - 1 x crossover N7 x N3: [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke] x [Abnormal turnover relative to its own history signals attention shocks that predict subseq]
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
