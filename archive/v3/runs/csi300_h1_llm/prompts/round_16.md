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

== Library: 75 factors (20 seed + 55 mined); most recent 60 shown ==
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
  XSGAIN_IN_VOLSURGE5_20_40 = ts_sum(where((ts_mean(volume, 5) > (1.3 * ts_mean(volume, 20))), max(demean(returns), 0), 0), 40)   Rank IC [-0.0275, -0.0205, -0.0191]
  CLOSE_VWAP_MAX_HIVOL20 = ts_max(where((volume > ts_median(volume, 60)), demean((close / vwap)), 0), 20)   Rank IC [-0.0196, -0.0134, -0.0243]
  XSGAIN_IN_VOLSPIKE40 = ts_sum(where((ts_std(demean(returns), 5) > (1.5 * ts_std(demean(returns), 120))), max(demean(returns), 0), 0), 40)   Rank IC [-0.0154, -0.0133, -0.018]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Persistence (lag-1 autocorrelation) of range, abs excess return and liquidity rank is consistently negative only in Y1-Y2 and fades or flips in Y3 (|IC| <= 0.013); volatility/activity persistence is not a stable 1-day signal.
  N132 (explore, parent R, round 14): When the attention peak happened and how skewed the volume distribution is matter: a recent volume peak or a heavily rig | tried 3, accepted 0, best |IC| 0.0131
      notes: Timing of the volume peak and volume skewness are weak (<= 0.009) and the trough age flips in Y3; when attention peaked carries little information beyond activity level.
  N133 (explore, parent R, round 14): How tightly volume and volatility move together shows whether price moves come with informed trading (they move together | tried 3, accepted 1, best |IC| 0.0175
      notes: Correlation of absolute excess return with liquidity rank was accepted (-0.017/-0.025/-0.011); raw volume-range correlations are weak or flip, so the rank-based volatility-liquidity link is the useful form.
  N134 (explore, parent R, round 14): Cross-sectional return seasonality extends beyond the four most recent same-weekday lags to longer weekly lags and to mo | tried 3, accepted 0, best |IC| 0.0079
      notes: Longer weekly lags (weeks 5-8) and monthly lags flip sign in Y3 and the annual lag exceeds the look-back limit; return seasonality only works at the four most recent same-weekday lags.
  N135 (mutate, parent N96, round 14): The MAX effect exists, but normalising by own volatility repeats IVOL; normalise each day's return by that day's cross-s | tried 3, accepted 1, best |IC| 0.0207
      notes: Thresholded cross-sectional z-score MAX (excess over 2) was accepted; raw z MAX is 0.85 with VWAP_MAX10 and MAX minus 80% quantile is weak, so only the extreme-tail excess adds information.
  N136 (mutate, parent N97, round 14): Lottery demand shows in smoothed price fields; the weakest step is still the field, so use typical price against the pre | tried 3, accepted 0, best |IC| 0.0193
      notes: Vwap-gap MAX and MAX over own q90 are too correlated with VWAP_MAX10 (0.91/0.79) and close-vs-vwap MIN is weak in Y2; typical-price fields are saturated by the accepted vwap factors.
  N137 (mutate, parent N78, round 14): Reversal interacts with turnover instability, but turnover CV and log-volume std are poor measures; measure instability  | tried 3, accepted 1, best |IC| 0.0176
      notes: Gains on volume-doubling days over 40 days were accepted (-0.016/-0.015/-0.022); the unsigned decay version is just below threshold and the 5-day volume range regime fades in Y3, so the gain side carries the signal.
  N138 (crossover, parent N7, round 14): Reversal of moves made on abnormal own-volume days is asymmetric: gains and losses made on high-volume days revert diffe | tried 3, accepted 2, best |IC| 0.0248
      notes: Gains on 1.5x-median-volume days (-0.025/-0.020/-0.030) and returns above the 120-day q90 volume were both accepted; losses on high-volume days are consistently positive but just below threshold, confirming that gains made on heavy volume revert most.
  N139 (crossover, parent N7, round 14): Reversal of moves made on range-rank jump days is asymmetric between gains and losses, and the most recent volatility-ju | tried 3, accepted 1, best |IC| 0.0221
      notes: Gains on range-rank jump days over 40 days were accepted; losses on jump days are weak with a near-zero Y2 and the decay version is 0.74 with the unsigned jump factor, so again the gain side is what works.
  N140 (crossover, parent N7, round 14): Liquidity-rank shocks condition reversal in both directions: moves made while the stock's liquidity rank falls (fading i | tried 3, accepted 0, best |IC| 0.0032
      notes: Moves during liquidity-rank falls or drops and losses on rank jumps are near zero (|IC| <= 0.01); fading attention does not condition reversal, so the signal is specific to attention-rising gains.
  N141 (explore, parent R, round 15): Overnight and intraday excess returns have different investor clienteles in A-shares (retail-driven overnight gaps versu | tried 3, accepted 0, best |IC| 0.0134
  N142 (explore, parent R, round 15): The ratio of intraday range to close-to-close volatility measures microstructure noise: stocks whose prices swing widely | tried 3, accepted 0, best |IC| 0.0021
  N143 (explore, parent R, round 15): Position relative to moving averages captures technical-trader behaviour: stocks persistently above their moving average | tried 3, accepted 0, best |IC| 0.0136
  N144 (explore, parent R, round 15): Price-volume divergence: price advances not supported by rising activity (or new highs on thin volume) are fragile, whil | tried 3, accepted 0, best |IC| 0.0098
  N145 (mutate, parent N96, round 15): The MAX effect works when measured as extreme excess over a cross-sectional tail rather than own volatility; replace the | tried 3, accepted 0, best |IC| 0.0180
  N146 (mutate, parent N97, round 15): Lottery demand appears in smoothed intraday price fields; the weakest step is still the field, so use vwap relative to t | tried 3, accepted 1, best |IC| 0.0214
  N147 (mutate, parent N78, round 15): Reversal interacts with turnover instability, but single-day volume measures are saturated; measure instability as a mul | tried 3, accepted 1, best |IC| 0.0224
  N148 (crossover, parent N138, round 15): Excess-return reversal is driven by gains made on heavy volume; contrasting heavy-volume gains with quiet-day gains, and | tried 3, accepted 0, best |IC| 0.0234
  N149 (crossover, parent N138, round 15): Gains made while the stock's own trading activity is unstable or at extreme levels revert most; combine the gain-side as | tried 3, accepted 0, best |IC| 0.0221
  N150 (crossover, parent N138, round 15): Gains made while a stock's volatility spikes revert, analogous to gains on heavy volume; condition gains on short-term i | tried 3, accepted 1, best |IC| 0.0211

UCB suggestions (node, score): N138 0.0697, N7 0.0659, N11 0.0652, N73 0.0639, N63 0.0636, N25 0.0622, N3 0.0486, N130 0.0482

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((high / low) - 1)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1e-12))
  (high - max(open, close))
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(volume, 60) + 1e-12)
  (volume > ts_median(volume, 60))
  log((dollar_volume + 1))
  max(demean(returns), 0)
  rank((high / low))
  ts_std(demean(returns), 5)
  ts_std(demean(returns), 60)
  ts_sum(demean(returns), 5)

== Ledger: 450 candidates: weak 165, unstable 120, correlated 63, accepted 55, unoriginal 24, empty 11, invalid 5, too_complex 5, repeat 2 ==

== Previous round (15) ==
  [N141] INTRADAY_XS_SUM10 = ts_sum(demean(log((close / open))), 10)  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC Y1-Y3 [-0.0214, -0.0063, -0.0126]
  [N141] OVERNIGHT_XS_SUM10 = ts_sum(demean((log(open) - delay(log(close), 1))), 10)  -> weak (mean |Rank IC| 0.0021 < 0.015); Rank IC Y1-Y3 [-0.0004, -0.0055, -0.0004]
  [N141] ON_ID_CORR20 = ts_corr((log(open) - delay(log(close), 1)), log((close / open)), 20)  -> weak (mean |Rank IC| 0.0078 < 0.015); Rank IC Y1-Y3 [0.0132, 0.0071, 0.0032]
  [N142] RANGE_TO_CCVOL20 = (ts_mean(((high / low) - 1), 20) / (ts_std(returns, 20) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0066, 0.0039, 0.0064]
  [N142] RANGE_VS_CCVOL_RANK60 = (rank(ts_mean((high / low), 60)) - rank(ts_std(returns, 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0036, 0.0118, -0.0024]
  [N142] ABSRET_RANGE_SHARE20 = ts_mean((abs(returns) / (((high / low) - 1) + 0.001)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0028, 0.0021, -0.0113]
  [N143] ABOVE_MA20_FREQ20 = ts_mean((close > ts_mean(close, 20)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0185, 0.0062, -0.0094]
  [N143] MA_RATIO5_60 = ((ts_mean(close, 5) / ts_mean(close, 60)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0151, 0.001, -0.0152]
  [N143] MA_DIST_ZSCORE60 = ts_zscore((close / ts_mean(close, 20)), 60)  -> weak (mean |Rank IC| 0.0136 < 0.015); Rank IC Y1-Y3 [-0.0165, -0.0183, -0.006]
  [N144] PV_DIVERGE_RANK20 = (rank((close / delay(close, 20))) - rank((ts_mean(volume, 5) / ts_mean(volume, 60))))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0004, 0.0027, 0.0003]
  [N144] XSRET_DVRANK_CORR20 = ts_corr(demean(returns), rank(dollar_volume), 20)  -> weak (mean |Rank IC| 0.0098 < 0.015); Rank IC Y1-Y3 [-0.0191, -0.0018, -0.0084]
  [N144] NEWHIGH_THINVOL_FREQ60 = ts_mean(((close >= ts_max(close, 20)) * (volume < ts_median(volume, 60))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0068, 0.02, -0.0034]
  [N145] ZEXCESS_SUM20 = ts_sum(max((zscore(returns) - 2), 0), 20)  -> correlated (rank correlation 0.77 with IVOL_DEMEAN20); Rank IC Y1-Y3 [-0.0249, -0.0092, -0.02]
  [N145] TOP2PCT_FREQ40 = ts_mean((rank(returns) > 0.98), 40)  -> empty (constant or mostly missing on the training period)
  [N145] MAX_BEYOND_RANGE10 = ts_max((demean(returns) - demean(((high / low) - 1))), 10)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0004, -0.0072, 0.0077]
  [N146] VWAP_OPEN_MAX10 = ts_max(demean((vwap / open)), 10)  -> correlated (rank correlation 0.83 with VWAP_MAX10); Rank IC Y1-Y3 [-0.0209, -0.0071, -0.0226]
  [N146] CLOSE_PREVVWAP_MAX10 = ts_max(demean((close / delay(vwap, 1))), 10)  -> correlated (rank correlation 0.91 with VWAP_MAX10); Rank IC Y1-Y3 [-0.0252, -0.0138, -0.0253]
  [N146] CLOSE_VWAP_MAX_HIVOL20 = ts_max(where((volume > ts_median(volume, 60)), demean((close / vwap)), 0), 20)  -> accepted; Rank IC Y1-Y3 [-0.0196, -0.0134, -0.0243]
  [N147] XSGAIN_IN_VOLSURGE5_20_40 = ts_sum(where((ts_mean(volume, 5) > (1.3 * ts_mean(volume, 20))), max(demean(returns), 0), 0), 40)  -> accepted; Rank IC Y1-Y3 [-0.0275, -0.0205, -0.0191]
  [N147] XSRET_IN_VOLSURGE5_20_20 = ts_sum(where((ts_mean(volume, 5) > (1.3 * ts_mean(volume, 20))), demean(returns), 0), 20)  -> weak (mean |Rank IC| 0.0078 < 0.015); Rank IC Y1-Y3 [-0.0112, -0.0056, -0.0066]
  [N147] XSGAIN_ON_VOLHALF40 = ts_sum(where((volume < (0.5 * delay(volume, 1))), max(demean(returns), 0), 0), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.003, -0.0008, 0.0029]
  [N148] XSGAIN_HIVOL_MINUS_LOVOL40 = (ts_sum(where((volume > (1.5 * ts_median(volume, 60))), max(demean(returns), 0), 0), 40) - ts_sum(where((volume < ts_median(volume, 60)), max(demean(returns), 0), 0), 40))  -> unoriginal (structural similarity 1.00 with XSGAIN_ON_VOL15X60_40)
  [N148] XSGAIN_HIVOL_SHARE40 = (ts_sum(where((volume > (1.5 * ts_median(volume, 60))), max(demean(returns), 0), 0), 40) / (ts_sum(max(demean(returns), 0), 40) + 0.001))  -> unoriginal (structural similarity 1.00 with XSGAIN_ON_VOL15X60_40)
  [N148] XSGAIN_VOLWEIGHTED20 = (ts_sum((max(demean(returns), 0) * volume), 20) / (ts_sum(volume, 20) + 1e-12))  -> correlated (rank correlation 0.80 with IVOL_DEMEAN20); Rank IC Y1-Y3 [-0.0294, -0.0126, -0.0281]
  [N149] XSGAIN_IN_DVRANK_UNSTABLE40 = ts_sum(where((ts_std(rank(dollar_volume), 10) > 0.1), max(demean(returns), 0), 0), 40)  -> correlated (rank correlation 0.79 with XSGAIN_ON_DVRANK_RISE40); Rank IC Y1-Y3 [-0.0254, -0.0197, -0.0213]
  [N149] XSGAIN_AT_DVRANK_PEAK40 = ts_sum(where((rank(dollar_volume) > ts_quantile(rank(dollar_volume), 120, 0.9)), max(demean(returns), 0), 0), 40)  -> correlated (rank correlation 0.75 with XSGAIN_ON_VOL15X60_40); Rank IC Y1-Y3 [-0.0196, -0.0053, -0.0213]
  [N149] XSGAIN_ON_VOLZ2_40 = ts_sum(where((ts_zscore(volume, 60) > 2), max(demean(returns), 0), 0), 40)  -> correlated (rank correlation 0.75 with XSGAIN_ON_VOL15X60_40); Rank IC Y1-Y3 [-0.018, -0.0182, -0.0243]
  [N150] XSGAIN_IN_VOLSPIKE40 = ts_sum(where((ts_std(demean(returns), 5) > (1.5 * ts_std(demean(returns), 120))), max(demean(returns), 0), 0), 40)  -> accepted; Rank IC Y1-Y3 [-0.0154, -0.0133, -0.018]
  [N150] XSGAIN_ON_WIDERANGE40 = ts_sum(where((((high / low) - 1) > (2 * ts_median(((high / low) - 1), 60))), max(demean(returns), 0), 0), 40)  -> correlated (rank correlation 0.74 with XSGAIN_ON_VOL15X60_40); Rank IC Y1-Y3 [-0.0213, -0.02, -0.0221]
  [N150] XSGAIN_ON_VOL_RANGE_SHOCK40 = ts_sum(where(((volume > (1.5 * ts_median(volume, 60))) * (((high / low) - 1) > (1.5 * ts_median(((high / low) - 1), 60)))), max(demean(returns), 0), 0), 40)  -> too_complex (size 31 / depth 9)

== Your task (round 16) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N96: The MAX effect exists but volatility normalisation fails; the weakest step is normalisation, so measure MAX against the  (tried 3, accepted 0, rejections [('correlated', 1), ('unstable', 1), ('unoriginal', 1)])
   - 1 x mutate N148: Excess-return reversal is driven by gains made on heavy volume; contrasting heavy-volume gains with quiet-day gains, and (tried 3, accepted 0, rejections [('unoriginal', 2), ('correlated', 1)])
   - 1 x mutate N149: Gains made while the stock's own trading activity is unstable or at extreme levels revert most; combine the gain-side as (tried 3, accepted 0, rejections [('correlated', 3)])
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
