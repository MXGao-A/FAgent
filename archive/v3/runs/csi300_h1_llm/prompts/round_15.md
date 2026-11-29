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

== Library: 72 factors (20 seed + 52 mined); most recent 60 shown ==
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
  VWAP_MAX10 = ts_max(demean(((vwap / delay(vwap, 1)) - 1)), 10)   Rank IC [-0.0263, -0.0131, -0.0235]
  XSLOSS_ON_DVRANK_RISE40 = ts_sum(where(((rank(dollar_volume) > (ts_mean(rank(dollar_volume), 20) + 0.1)) * (demean(returns) < 0)), demean(returns), 0), 40)   Rank IC [0.0175, 0.0207, 0.0204]
  XSGAIN_ON_DVRANK_RISE40 = ts_sum(where(((rank(dollar_volume) > (ts_mean(rank(dollar_volume), 20) + 0.1)) * (demean(returns) > 0)), demean(returns), 0), 40)   Rank IC [-0.0284, -0.0179, -0.0234]
  CLOSE_VWAP_MAX10 = ts_max(demean((close / vwap)), 10)   Rank IC [-0.0268, -0.009, -0.0256]
  XSRET_DECAY_VOL15X60_15 = decay_linear(where((volume > (1.5 * ts_median(volume, 60))), demean(returns), 0), 15)   Rank IC [-0.0212, -0.0196, -0.0146]
  MAX_BEYOND_2SIGMA10 = max((ts_max(demean(returns), 10) - (2 * ts_std(demean(returns), 60))), 0)   Rank IC [-0.0209, -0.0144, -0.0118]
  XSGAIN_ON_VOL15X60_40 = ts_sum(where((volume > (1.5 * ts_median(volume, 60))), max(demean(returns), 0), 0), 40)   Rank IC [-0.0253, -0.0195, -0.0295]
  XSGAIN_ON_RANGERANK_JUMP40 = ts_sum(where((rank((high / low)) > (ts_mean(rank((high / low)), 20) + 0.2)), max(demean(returns), 0), 0), 40)   Rank IC [-0.0253, -0.0132, -0.0279]
  XSGAIN_ON_VOLDOUBLE40 = ts_sum(where((volume > (2 * delay(volume, 1))), max(demean(returns), 0), 0), 40)   Rank IC [-0.0158, -0.015, -0.022]
  ABSXS_DVRANK_CORR60 = ts_corr(abs(demean(returns)), rank(dollar_volume), 60)   Rank IC [-0.0165, -0.0253, -0.0106]
  ZMAX_EXCESS10 = max((ts_max(zscore(returns), 10) - 2), 0)   Rank IC [-0.0254, -0.0081, -0.018]
  XSRET_ON_VOLQ90_120_20 = ts_sum(where((volume > ts_quantile(volume, 120, 0.9)), demean(returns), 0), 20)   Rank IC [-0.0179, -0.0164, -0.0137]

== Hypothesis tree (most recent 40 nodes) ==
  N101 (explore, parent R, round 11): Crash-day frequency: stocks that recently had unusually many extreme negative excess-return days (relative to their own  | tried 3, accepted 0, best |IC| 0.0116
      notes: Crash-day frequency is weak or unstable: decay of left-tail days nearly vanishes in Y2 (0.0003), tail asymmetry is consistent but weak (0.012) and crash-day volume share flips; the left tail carries much less than the right tail.
  N102 (explore, parent R, round 11): Anchoring to the 52-week high: investors anchor on the yearly high, so proximity to and recency of that high predict ret | tried 3, accepted 0, best |IC| 0.0115
      notes: 52-week-high anchoring is Y2-only: proximity is weak (0.012), recency flips in Y3 and the 252-vs-20 anchor rank gap is weak (0.009); drop this branch.
  N103 (explore, parent R, round 11): Volatility term structure: when a stock's short-term idiosyncratic volatility rises above its long-run level, temporary  | tried 3, accepted 1, best |IC| 0.0152
      notes: Ratio of 10-day to 120-day idio vol was accepted (-0.025/-0.007/-0.014); rank-difference and rank-slope versions flip sign, so only the raw ratio of term-structure vol works.
  N104 (explore, parent R, round 11): Candle wick asymmetry: upper shadows reflect rejected buying (selling pressure at highs) and lower shadows rejected sell | tried 3, accepted 1, best |IC| 0.0198
      notes: Upper shadow on high-volume days was accepted (-0.026/-0.009/-0.025); unconditional upper shadow is just below threshold (0.0146) and shadow asymmetry is weak, so volume conditioning is what makes wicks informative.
  N105 (mutate, parent N96, round 11): MAX matters, but normalising by volatility or own history repeats existing factors; the weakest step is normalisation, s | tried 3, accepted 0, best |IC| 0.0128
      notes: MAX+MIN sums, max-min asymmetry ratios and MAX vs own q90 rank are weak (<= 0.013) or flip; symmetric tail normalisation of MAX does not help.
  N106 (mutate, parent N97, round 11): Lottery demand exists, but raw intraday-high extremes repeat volatility; the weakest step is the field, so use cross-sec | tried 3, accepted 0, best |IC| 0.0128
      notes: Cross-sectional intraday-high extreme frequency is empty, close-at-high frequency flips and retracement on top days is weak (0.013); intraday-high fields remain unproductive.
  N107 (mutate, parent N78, round 11): Reversal and turnover instability interact, but additive and multiplicative combinations fail; the weakest step is the c | tried 3, accepted 0, best |IC| 0.0139
      notes: Turnover-CV conditioning of reversal is empty in the high bucket and weak (0.014) in the low bucket, and rank product is weak (0.007); turnover CV is a poor instability measure for reversal.
  N108 (crossover, parent N7, round 11): Reversal concentrates in excess returns made on days of large own-turnover shocks measured as multiples of median volume | tried 3, accepted 1, best |IC| 0.0167
      notes: Excess returns on 2x-median-volume days over 40 days with a 60-day baseline was accepted (-0.018/-0.017/-0.016); the 20-day baseline fades in Y3 and thin-day returns are noise.
  N109 (crossover, parent N7, round 11): Reversal is concentrated in excess returns made while the stock's own volatility is elevated relative to its norm (time- | tried 3, accepted 0, best |IC| 0.0169
      notes: Own-vol-regime conditioning is consistently negative but weak (0.013 and 0.011); the wide-range condition repeated an earlier test; time-series vol regimes add little to reversal.
  N110 (crossover, parent N7, round 11): Reversal of moves made during liquidity-rank rises works; extend it with recency weighting and with own-level dollar-vol | tried 3, accepted 1, best |IC| 0.0194
      notes: Liquidity-rank instability conditioning (10-day rank std > 0.1) was accepted; recency-weighted rise version is 0.71 with XSRET_ON_DVRANK_RISE20 and own-level dv peak is weak in Y1-Y2.
  N111 (explore, parent R, round 12): Lower shadows on high-volume days mark absorbed selling (support), the mirror of the accepted upper-shadow factor; the n | tried 3, accepted 0, best |IC| 0.0074
      notes: Lower shadow on high-volume days is structurally KLOW, net wick is weak (0.007) and rank upper shadow over 40 days is noise; only the upper-shadow side of wicks is informative.
  N112 (explore, parent R, round 12): Asymmetry of the excess-return distribution (skewness and the downside share of realised variance) is priced separately  | tried 3, accepted 0, best |IC| 0.0144
      notes: Excess-return skewness is weak at 20 and 60 days (<= 0.008); downside variance share is consistent positive but just below threshold (0.0144, Y2 weak), so asymmetry adds little beyond volatility.
  N113 (explore, parent R, round 12): Serial dependence of a stock's excess returns (autocorrelation and variance ratio) signals slow information diffusion or | tried 3, accepted 0, best |IC| 0.0040
      notes: Excess-return autocorrelation and variance ratios are weak or flip sign (|IC| <= 0.007); serial dependence is not a 1-day signal in CSI 300, drop this branch.
  N114 (explore, parent R, round 12): Path efficiency (net price move per unit of total path length) separates smooth informed trends from noisy back-and-fort | tried 3, accepted 0, best |IC| 0.0114
      notes: Path efficiency flips sign in Y3 (unsigned and shift versions); the signed version is consistent but weak (0.011), effectively a diluted reversal.
  N115 (mutate, parent N96, round 12): MAX matters, but dividing by volatility or own history repeats existing factors; the weakest step is normalisation, so m | tried 3, accepted 0, best |IC| 0.0191
      notes: Upper-tail spread is 0.81 with IVOL_DEMEAN20, peak-rank minus mean-rank and MAX recency are weak (<= 0.008); quantile and timing normalisations of MAX do not work.
  N116 (mutate, parent N97, round 12): Lottery demand exists, but intraday-high fields repeat volatility; the weakest step is still the field, so measure the e | tried 3, accepted 1, best |IC| 0.0210
      notes: VWAP-based MAX (VWAP_MAX10) was accepted; open-to-close MAX is 0.80 with it and intraday max-plus-min is weak (0.012), so the smoothed vwap field is the useful one.
  N117 (mutate, parent N78, round 12): Reversal interacts with activity instability, but turnover CV is the weakest step; replace it with liquidity-rank instab | tried 3, accepted 0, best |IC| 0.0180
      notes: Reversal per liquidity-rank std is unoriginal, the product is 0.83 with XS_REV5 and high-std regime conditioning is weak (0.0095); liquidity-rank instability as a regime does not condition reversal beyond the accepted day-level version.
  N118 (crossover, parent N7, round 12): Excess-return reversal is concentrated in moves accompanied by unstable own trading activity, measured by day-to-day vol | tried 3, accepted 0, best |IC| 0.0195
      notes: Volume-change-weighted reversal is 0.86 with XSRET_ON_VOLSWING20, volume-dispersion regime is weak and volume-drop days flip; day-to-day volume instability repeats the swing factor.
  N119 (crossover, parent N7, round 12): Reversal is concentrated in moves made when the stock's volatility rank jumps, analogous to the accepted range-rank jump | tried 3, accepted 0, best |IC| 0.0152
      notes: Vol-rank and body-rank jump versions were too deep (depth 9-10) to test, and own-big-move conditioning hits 0.70 with XSRET_VW_MINUS_EW20; needs shallower formulas.
  N120 (crossover, parent N7, round 12): Reversal of moves during liquidity-rank rises is driven by the trend and the novelty of the rise: moves during an upward | tried 3, accepted 1, best |IC| 0.0195
      notes: Losses on liquidity-rank rise days over 40 days were accepted (+0.018/+0.021/+0.020); rank-uptrend slope and new-high decay are just below threshold with Y3 fading.
  N121 (explore, parent R, round 13): Momentum acceleration: a stock whose recent price change is speeding up relative to the previous period attracts trend-c | tried 3, accepted 0, best |IC| 0.0116
      notes: Momentum acceleration is weak (10-day acceleration 0.011, excess-return slope 0.012) and the slope shift flips sign in Y3; acceleration adds nothing beyond reversal.
  N122 (explore, parent R, round 13): Drawdown depth from the recent peak captures loss aversion and forced selling: stocks far below their recent high face s | tried 3, accepted 0, best |IC| 0.0146
      notes: Drawdown and close-to-high flip sign; max drawdown depth is consistent positive but just below threshold (0.0146), so drawdown is at most a weak signal.
  N123 (explore, parent R, round 13): Jump concentration: when a stock's recent excess-return variation is dominated by one or few large days (jumpy, news-dri | tried 3, accepted 0, best |IC| 0.0097
      notes: Jump concentration (max share, Herfindahl, 2-sigma frequency) is weak or unstable (<= 0.010); how jumpy returns are carries no 1-day information.
  N124 (explore, parent R, round 13): Intraday excursion asymmetry around the open: how far the price explored above versus below the opening price reveals in | tried 3, accepted 0, best |IC| 0.0133
      notes: Open excursion skew is consistently negative but weak (0.013), driven by Y1, and the rank-gap version flips; open-anchored asymmetry is marginal.
  N125 (mutate, parent N96, round 13): The MAX effect exists, but dividing by volatility or own history repeats existing factors; replace the normalisation by  | tried 3, accepted 1, best |IC| 0.0200
      notes: MAX beyond 2-sigma was accepted (-0.021/-0.014/-0.012); the rank difference flips and the 3-day-run MAX is 0.79 with IVOL_DEMEAN20, so only a thresholded excess over vol works.
  N126 (mutate, parent N97, round 13): Lottery demand exists and the vwap field worked; the weakest step is still the field, so measure extremes of the close r | tried 3, accepted 1, best |IC| 0.0230
      notes: Close-vs-vwap MAX was accepted (-0.027/-0.009/-0.026); the vwap top-5% frequency is empty and the high-volume vwap MAX is 0.88 with VWAP_MAX10.
  N127 (mutate, parent N78, round 13): Reversal interacts with turnover instability, but turnover CV and liquidity-rank std are poor instability measures; use  | tried 3, accepted 0, best |IC| 0.0154
      notes: Log-volume erratic conditioning is empty (log of zero volume likely), the volume-range product is 0.78 with XS_REV20_DECAY and the volume-dispersion loss version is weak (0.007).
  N128 (crossover, parent N7, round 13): Excess-return reversal is concentrated in moves made under sustained or long-baseline abnormal own activity, rather than | tried 3, accepted 1, best |IC| 0.0185
      notes: Decay-weighted reversal on 1.5x-median-volume days was accepted (-0.021/-0.020/-0.015); the 120-day baseline is 0.75 with XSRET_VW_MINUS_EW20 and the sustained-volume version is weak (0.013).
  N129 (crossover, parent N7, round 13): Reversal is concentrated in moves made when the stock's volatility rank jumps or while its range rank is unstable, exten | tried 3, accepted 0, best |IC| 0.0147
      notes: Vol-rank jump conditioning is weak (0.012), and range-rank instability conditioning and product are just below threshold (0.0145/0.0147) with a weak Y2.
  N130 (crossover, parent N7, round 13): Reversal around liquidity-rank shocks depends on the joint attention-volatility shock and on the day after the shock; ga | tried 3, accepted 1, best |IC| 0.0232
      notes: Gains on liquidity-rank rise days over 40 days were accepted (-0.028/-0.018/-0.023); the joint dv-range jump is 0.75 with XSRET_ON_DVRANK_JUMP20 and the day-after-jump version is weak (0.006).
  N131 (explore, parent R, round 14): How persistent a stock's volatility and activity are (their day-to-day autocorrelation) separates information-driven clu | tried 3, accepted 0, best |IC| 0.0132
  N132 (explore, parent R, round 14): When the attention peak happened and how skewed the volume distribution is matter: a recent volume peak or a heavily rig | tried 3, accepted 0, best |IC| 0.0131
  N133 (explore, parent R, round 14): How tightly volume and volatility move together shows whether price moves come with informed trading (they move together | tried 3, accepted 1, best |IC| 0.0175
  N134 (explore, parent R, round 14): Cross-sectional return seasonality extends beyond the four most recent same-weekday lags to longer weekly lags and to mo | tried 3, accepted 0, best |IC| 0.0079
  N135 (mutate, parent N96, round 14): The MAX effect exists, but normalising by own volatility repeats IVOL; normalise each day's return by that day's cross-s | tried 3, accepted 1, best |IC| 0.0207
  N136 (mutate, parent N97, round 14): Lottery demand shows in smoothed price fields; the weakest step is still the field, so use typical price against the pre | tried 3, accepted 0, best |IC| 0.0193
  N137 (mutate, parent N78, round 14): Reversal interacts with turnover instability, but turnover CV and log-volume std are poor measures; measure instability  | tried 3, accepted 1, best |IC| 0.0176
  N138 (crossover, parent N7, round 14): Reversal of moves made on abnormal own-volume days is asymmetric: gains and losses made on high-volume days revert diffe | tried 3, accepted 2, best |IC| 0.0248
  N139 (crossover, parent N7, round 14): Reversal of moves made on range-rank jump days is asymmetric between gains and losses, and the most recent volatility-ju | tried 3, accepted 1, best |IC| 0.0221
  N140 (crossover, parent N7, round 14): Liquidity-rank shocks condition reversal in both directions: moves made while the stock's liquidity rank falls (fading i | tried 3, accepted 0, best |IC| 0.0032

UCB suggestions (node, score): N138 0.0697, N7 0.0659, N11 0.0652, N73 0.0639, N63 0.0635, N25 0.0622, N3 0.0486, N130 0.0481

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((high - low) + 1e-12)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1e-12))
  (high - max(open, close))
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(volume, 60) + 1e-12)
  log((dollar_volume + 1))
  log((high / low))
  rank((high / low))
  ts_max(demean(returns), 20)
  ts_std(demean(returns), 60)
  ts_sum(demean(returns), 5)

== Ledger: 420 candidates: weak 159, unstable 111, correlated 55, accepted 52, unoriginal 22, empty 10, invalid 5, too_complex 4, repeat 2 ==

== Previous round (14) ==
  [N131] RANGE_AUTOCORR20 = ts_corr((high / low), delay((high / low), 1), 20)  -> weak (mean |Rank IC| 0.0132 < 0.015); Rank IC Y1-Y3 [-0.0198, -0.017, -0.0027]
  [N131] ABSXS_AUTOCORR60 = ts_corr(abs(demean(returns)), delay(abs(demean(returns)), 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0131, -0.0217, 0.0031]
  [N131] DVRANK_AUTOCORR60 = ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 1), 60)  -> weak (mean |Rank IC| 0.0114 < 0.015); Rank IC Y1-Y3 [-0.0117, -0.0192, -0.0033]
  [N132] VOL_PEAK_AGE20 = ts_argmax(volume, 20)  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC Y1-Y3 [-0.0085, -0.0143, -0.0046]
  [N132] VOL_SKEW20 = ts_skew(volume, 20)  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC Y1-Y3 [-0.0045, -0.0165, -0.0003]
  [N132] VOL_TROUGH_AGE20 = ts_argmin(volume, 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0237, 0.016, -0.0004]
  [N133] VOL_RANGE_RANKCORR20 = ts_corr(rank(volume), rank((high / low)), 20)  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC Y1-Y3 [-0.0199, -0.0163, -0.0039]
  [N133] VOL_RANGE_CORR60 = ts_corr(volume, (high / low), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0019, -0.0153, 0.0006]
  [N133] ABSXS_DVRANK_CORR60 = ts_corr(abs(demean(returns)), rank(dollar_volume), 60)  -> accepted; Rank IC Y1-Y3 [-0.0165, -0.0253, -0.0106]
  [N134] XS_WEEKDAY_SEASON_W5_8 = (((delay(demean(returns), 23) + delay(demean(returns), 28)) + delay(demean(returns), 33)) + delay(demean(returns), 38))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.015, 0.0175, -0.0087]
  [N134] XS_MONTH_SEASON4 = (((delay(demean(returns), 19) + delay(demean(returns), 40)) + delay(demean(returns), 61)) + delay(demean(returns), 82))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0044, 0.0071, -0.0022]
  [N134] XS_ANNUAL_SEASON10 = ts_mean(delay(demean(returns), 245), 10)  -> invalid (look-back 255 > 252 days)
  [N135] ZMAX10 = ts_max(zscore(returns), 10)  -> correlated (rank correlation 0.85 with VWAP_MAX10); Rank IC Y1-Y3 [-0.0253, -0.0117, -0.0252]
  [N135] MAX_SPIKE_GAP10 = (ts_max(demean(returns), 10) - ts_quantile(demean(returns), 10, 0.8))  -> weak (mean |Rank IC| 0.0131 < 0.015); Rank IC Y1-Y3 [-0.0172, -0.007, -0.0151]
  [N135] ZMAX_EXCESS10 = max((ts_max(zscore(returns), 10) - 2), 0)  -> accepted; Rank IC Y1-Y3 [-0.0254, -0.0081, -0.018]
  [N136] VWAP_GAP_MAX10 = ts_max(demean((vwap / delay(close, 1))), 10)  -> correlated (rank correlation 0.91 with VWAP_MAX10); Rank IC Y1-Y3 [-0.0252, -0.0101, -0.0227]
  [N136] CLOSE_VWAP_MIN10 = ts_min(demean((close / vwap)), 10)  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC Y1-Y3 [0.0183, 0.0037, 0.0164]
  [N136] VWAP_MAX_OVER_Q90_60 = (ts_max(demean((vwap / delay(vwap, 1))), 10) - ts_quantile(demean((vwap / delay(vwap, 1))), 60, 0.9))  -> correlated (rank correlation 0.79 with VWAP_MAX10); Rank IC Y1-Y3 [-0.0223, -0.014, -0.0143]
  [N137] XSGAIN_ON_VOLDOUBLE40 = ts_sum(where((volume > (2 * delay(volume, 1))), max(demean(returns), 0), 0), 40)  -> accepted; Rank IC Y1-Y3 [-0.0158, -0.015, -0.022]
  [N137] XSRET_ON_VOLRANGE5_20 = ts_sum(where((ts_max(volume, 5) > (3 * ts_min(volume, 5))), demean(returns), 0), 20)  -> weak (mean |Rank IC| 0.0094 < 0.015); Rank IC Y1-Y3 [-0.0167, -0.0108, -0.0006]
  [N137] XSRET_DECAY_VOLDOUBLE20 = decay_linear(where((volume > (2 * delay(volume, 1))), demean(returns), 0), 20)  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC Y1-Y3 [-0.0154, -0.0136, -0.0126]
  [N138] XSGAIN_ON_VOL15X60_40 = ts_sum(where((volume > (1.5 * ts_median(volume, 60))), max(demean(returns), 0), 0), 40)  -> accepted; Rank IC Y1-Y3 [-0.0253, -0.0195, -0.0295]
  [N138] XSLOSS_ON_VOL15X60_40 = ts_sum(where((volume > (1.5 * ts_median(volume, 60))), min(demean(returns), 0), 0), 40)  -> weak (mean |Rank IC| 0.0149 < 0.015); Rank IC Y1-Y3 [0.0127, 0.0116, 0.0204]
  [N138] XSRET_ON_VOLQ90_120_20 = ts_sum(where((volume > ts_quantile(volume, 120, 0.9)), demean(returns), 0), 20)  -> accepted; Rank IC Y1-Y3 [-0.0179, -0.0164, -0.0137]
  [N139] XSGAIN_ON_RANGERANK_JUMP40 = ts_sum(where((rank((high / low)) > (ts_mean(rank((high / low)), 20) + 0.2)), max(demean(returns), 0), 0), 40)  -> accepted; Rank IC Y1-Y3 [-0.0253, -0.0132, -0.0279]
  [N139] XSLOSS_ON_RANGERANK_JUMP40 = ts_sum(where((rank((high / low)) > (ts_mean(rank((high / low)), 20) + 0.2)), min(demean(returns), 0), 0), 40)  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC Y1-Y3 [0.0137, 0.0018, 0.0234]
  [N139] XSRET_DECAY_RANGERANK_JUMP15 = decay_linear(where((rank((high / low)) > (ts_mean(rank((high / low)), 20) + 0.2)), demean(returns), 0), 15)  -> correlated (rank correlation 0.74 with XSRET_ON_RANGERANK_JUMP20); Rank IC Y1-Y3 [-0.0244, -0.0204, -0.0093]
  [N140] XSRET_ON_DVRANK_FALL20 = ts_sum(where((rank(dollar_volume) < (ts_mean(rank(dollar_volume), 20) - 0.1)), demean(returns), 0), 20)  -> weak (mean |Rank IC| 0.0016 < 0.015); Rank IC Y1-Y3 [0.0016, 0.0001, 0.0032]
  [N140] XSRET_ON_DVRANK_DROP20 = ts_sum(where((delta(rank(dollar_volume), 1) < -0.2), demean(returns), 0), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0095, -0.005, -0.0011]
  [N140] XSLOSS_ON_DVRANK_JUMP40 = ts_sum(where((delta(rank(dollar_volume), 1) > 0.2), min(demean(returns), 0), 0), 40)  -> weak (mean |Rank IC| 0.0032 < 0.015); Rank IC Y1-Y3 [0.0009, 0.0011, 0.0076]

== Your task (round 15) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N96: The MAX effect exists but volatility normalisation fails; the weakest step is normalisation, so measure MAX against the  (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('unoriginal', 1)])
   - 1 x mutate N97: Lottery demand exists, but the weakest step was the field: close-to-close MAX repeats volatility, so use intraday high e (tried 3, accepted 0, rejections [('correlated', 1), ('weak', 1), ('empty', 1)])
   - 1 x mutate N78: Excess-return reversal combines with turnover instability: past losers with erratic turnover rebound most, and moves mad (tried 3, accepted 0, rejections [('correlated', 1), ('unoriginal', 1), ('weak', 1)])
   - 1 x crossover N138 x N7: [Reversal of moves made on abnormal own-volume days is asymmetric: gains and losses made on] x [Cross-sectional excess return reversal at 1-week to 1-month horizons, after removing marke]
   - 1 x crossover N138 x N11: [Reversal of moves made on abnormal own-volume days is asymmetric: gains and losses made on] x [Instability of a stock's own trading activity (liquidity risk) is priced: stocks whose tur]
   - 1 x crossover N138 x N73: [Reversal of moves made on abnormal own-volume days is asymmetric: gains and losses made on] x [Volatility-of-volatility: stocks whose short-term idiosyncratic risk or intraday range flu]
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
