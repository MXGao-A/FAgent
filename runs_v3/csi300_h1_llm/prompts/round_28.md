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

== Library: 134 factors (20 seed + 114 mined); most recent 60 shown ==
  XSGAIN_IN_VOLSPIKE40 = ts_sum(where((ts_std(demean(returns), 5) > (1.5 * ts_std(demean(returns), 120))), max(demean(returns), 0), 0), 40)   Rank IC [-0.0154, -0.0133, -0.018]
  XSGAIN5_IN_VOLSURGE20 = ts_mean(where((ts_mean(volume, 5) > (1.5 * ts_median(volume, 60))), clip(demean(pct_change(close, 5)), 0, 1), 0), 20)   Rank IC [-0.032, -0.0252, -0.0188]
  XSCLOSEVWAP_GAIN_ON_VOLZ2_40 = ts_sum(where((ts_zscore(volume, 60) > 2), clip(demean((close / vwap)), 0, 1), 0), 40)   Rank IC [-0.0181, -0.0207, -0.0241]
  XSGAIN_IN_VOLCV10_40 = ts_sum(where(((ts_std(volume, 10) / (ts_mean(volume, 10) + 1e-12)) > 0.5), clip(demean(returns), 0, 1), 0), 40)   Rank IC [-0.0263, -0.0227, -0.0136]
  XSGAIN_ON_RANGEZ2_40 = ts_sum(where((ts_zscore(log((high / low)), 60) > 2), clip(demean(returns), 0, 1), 0), 40)   Rank IC [-0.015, -0.0174, -0.0204]
  XSGAIN_HEAVY2X_DECAY60 = decay_linear(where(((volume > (2 * ts_mean(volume, 20))) * (demean(returns) > 0)), demean(returns), 0), 60)   Rank IC [-0.0274, -0.0211, -0.0167]
  XSGAIN10_IN_SURGE10_120 = ts_mean(where((ts_mean(volume, 10) > (1.3 * ts_mean(volume, 120))), where((demean(pct_change(close, 10)) > 0), demean(pct_change(close, 10)), 0), 0), 10)   Rank IC [-0.0214, -0.0254, -0.0174]
  FAILED_SURGE20 = ts_sum(where(((high / delay(close, 1)) > 1.07), ((high - close) / delay(close, 1)), 0), 20)   Rank IC [-0.0234, -0.0121, -0.0175]
  XSGAIN_HEAVY_SKIP5 = delay(ts_sum(where(((volume > (2 * ts_mean(volume, 20))) * (demean(returns) > 0)), demean(returns), 0), 20), 5)   Rank IC [-0.0199, -0.0139, -0.0127]
  XSGAIN_EMA_IN_SURGE = ema(where((ts_mean(volume, 10) > (1.3 * ts_mean(volume, 120))), clip(demean(returns), 0, 1), 0), 20)   Rank IC [-0.0224, -0.0227, -0.0158]
  XSGAIN20_IN_SURGE20_120 = ts_mean(where((ts_mean(volume, 20) > (1.3 * ts_mean(volume, 120))), clip(demean(pct_change(close, 20)), 0, 1), 0), 20)   Rank IC [-0.0181, -0.0184, -0.0214]
  XSGAIN_X_VOLCV20_60 = ts_sum((clip(demean(returns), 0, 1) * (ts_std(volume, 20) / (ts_mean(volume, 20) + 1e-12))), 60)   Rank IC [-0.0203, -0.0104, -0.0229]
  PV_RANKCORR40 = ts_corr(close, rank(dollar_volume), 40)   Rank IC [-0.022, -0.0238, -0.0019]
  RANKMAX10_MINUS_MED60 = (ts_max(rank(returns), 10) - ts_median(rank(returns), 60))   Rank IC [-0.0213, -0.0266, -0.0157]
  XSASYM_HEAVY18_60 = ts_sum(where((volume > (1.8 * ts_mean(volume, 60))), (clip(demean(returns), 0, 0.5) + (0.5 * clip(demean(returns), -0.5, 0))), 0), 60)   Rank IC [-0.0209, -0.0195, -0.0145]
  XSGAPGAIN_HEAVYQ85_40 = ts_sum(where((volume > ts_quantile(volume, 60, 0.85)), clip(demean((open / delay(close, 1))), 0, 1), 0), 40)   Rank IC [-0.0179, -0.0116, -0.0206]
  RANKQ90_20_MINUS_MED120 = (ts_quantile(rank(returns), 20, 0.9) - ts_median(rank(returns), 120))   Rank IC [-0.0314, -0.026, -0.0301]
  XSGAIN10_IN_RANGESURGE = ts_mean(where((ts_mean(((high - low) / close), 10) > (1.3 * ts_mean(((high - low) / close), 120))), clip(demean(pct_change(close, 10)), 0, 1), 0), 20)   Rank IC [-0.0225, -0.0197, -0.02]
  UPEXCURSION_RANK_SHIFT5_60 = (ts_mean(rank(((high - open) / open)), 5) - ts_mean(rank(((high - open) / open)), 60))   Rank IC [-0.0152, -0.0121, -0.0188]
  DVRANKCHG_RET_CORR40 = ts_corr(demean(returns), delta(rank(dollar_volume), 1), 40)   Rank IC [-0.0209, -0.0156, -0.0093]
  XSGAIN10_SKIP5_IN_SURGE = where((ts_mean(volume, 15) > (1.3 * ts_mean(volume, 120))), clip(delay(demean(pct_change(close, 10)), 5), 0, 1), 0)   Rank IC [-0.0179, -0.0188, -0.0087]
  RANKQ90_PEAK_MINUS_MED120 = (ts_quantile(rank((high / delay(close, 1))), 20, 0.9) - ts_median(rank((high / delay(close, 1))), 120))   Rank IC [-0.0345, -0.0304, -0.0195]
  RANKQ90_5D_MINUS_MED120 = (ts_quantile(rank(pct_change(close, 5)), 20, 0.9) - ts_median(rank(pct_change(close, 5)), 120))   Rank IC [-0.0246, -0.0265, -0.0219]
  XSGAIN20_TSRANK_IN_SURGE = where((ts_mean(volume, 20) > (1.3 * ts_mean(volume, 120))), clip((ts_rank(demean(pct_change(close, 20)), 120) - 0.5), 0, 0.5), 0)   Rank IC [-0.0265, -0.0253, -0.02]
  XSGAIN20_IN_PERSIST_ACT = where((ts_mean((volume > ts_median(volume, 120)), 20) > 0.7), clip(demean(pct_change(close, 20)), 0, 1), 0)   Rank IC [-0.0222, -0.023, -0.0193]
  MAX_RANK_MINUS_DV_RANK10 = (rank(ts_max(demean(returns), 10)) - ts_mean(rank(dollar_volume), 10))   Rank IC [-0.0256, -0.0172, -0.0105]
  RANKQ90_GAP_MINUS_MED120 = (ts_quantile(rank(((open - delay(close, 1)) / delay(close, 1))), 20, 0.9) - ts_median(rank(((open - delay(close, 1)) / delay(close, 1))), 120))   Rank IC [-0.0219, -0.0098, -0.0196]
  XSGAIN10_IN_FLOORSURGE = ts_mean(where((ts_min(volume, 10) > ts_median(volume, 120)), clip(demean(pct_change(close, 10)), 0, 1), 0), 20)   Rank IC [-0.0131, -0.0176, -0.0203]
  RANKSTD20_MINUS_120 = (ts_std(rank(returns), 20) - ts_std(rank(returns), 120))   Rank IC [-0.0187, -0.0094, -0.0199]
  RANKQ90_CLOSEVWAP_MINUS_MED120 = (ts_quantile(rank((close / vwap)), 20, 0.9) - ts_median(rank((close / vwap)), 120))   Rank IC [-0.0208, -0.0156, -0.0282]
  RANKQ90_20D_MINUS_MED120 = (ts_quantile(rank(pct_change(close, 20)), 40, 0.9) - ts_median(rank(pct_change(close, 20)), 120))   Rank IC [-0.0178, -0.0189, -0.0236]
  RANKQ90_UPSHADOW_MINUS_MED120 = (ts_quantile(rank(((high - max(open, close)) / open)), 20, 0.9) - ts_median(rank(((high - max(open, close)) / open)), 120))   Rank IC [-0.0208, -0.0212, -0.0145]
  RANKQ90_HEAVY_MINUS_MED120 = (ts_quantile(where((volume > ts_median(volume, 60)), rank(returns), 0.5), 20, 0.9) - ts_median(rank(returns), 120))   Rank IC [-0.0152, -0.0278, -0.0064]
  HEAVY_RANK_TAIL_ASYM40 = ((ts_quantile(where((volume > (1.5 * ts_median(volume, 60))), rank(returns), 0.5), 40, 0.9) + ts_quantile(where((volume > (1.5 * ts_median(volume, 60))), rank(returns), 0.5), 40, 0.1)) - 1)   Rank IC [0.0145, 0.0166, 0.0165]
  RANKQ80_10_MINUS_MED250 = (ts_quantile(rank(returns), 10, 0.8) - ts_median(rank(returns), 250))   Rank IC [-0.0333, -0.0241, -0.0275]
  RANKQ90_DVRANK_MINUS_MED120 = (ts_quantile(rank(dollar_volume), 20, 0.9) - ts_median(rank(dollar_volume), 120))   Rank IC [-0.0253, -0.02, -0.02]
  RANKQ90_EFFICIENCY_MINUS_MED120 = (ts_quantile(rank((returns / ((high / low) - 0.999))), 20, 0.9) - ts_median(rank((returns / ((high / low) - 0.999))), 120))   Rank IC [-0.0236, -0.0201, -0.0174]
  RANKQ90_20_MINUS_Q90_120 = (ts_quantile(rank(returns), 20, 0.9) - ts_quantile(rank(returns), 120, 0.9))   Rank IC [-0.0225, -0.0136, -0.0228]
  RANKQ90_PEAK5_MINUS_MED120 = (ts_quantile(rank((ts_max(high, 5) / delay(close, 5))), 20, 0.9) - ts_median(rank((ts_max(high, 5) / delay(close, 5))), 120))   Rank IC [-0.0245, -0.0205, -0.0114]
  RANKQ90_HEAVYRET_MINUS_MED120 = (ts_quantile(rank(where((volume > ts_quantile(volume, 120, 0.8)), returns, 0)), 20, 0.9) - ts_median(rank(where((volume > ts_quantile(volume, 120, 0.8)), returns, 0)), 120))   Rank IC [-0.027, -0.0168, -0.0211]
  DVRANK_PEAK_VS_MEAN20 = (ts_max(rank(dollar_volume), 20) - ts_mean(rank(dollar_volume), 20))   Rank IC [-0.0241, -0.0239, -0.0057]
  RANKQ90_RANGE_MINUS_MED120 = (ts_quantile(rank((high / low)), 20, 0.9) - ts_median(rank((high / low)), 120))   Rank IC [-0.0189, -0.0199, -0.014]
  ACTIVE20D_RANKQ90_MINUS_MED120 = (ts_quantile(where((ts_mean(volume, 20) > ts_mean(volume, 120)), rank(pct_change(close, 20)), 0.5), 40, 0.9) - ts_median(rank(pct_change(close, 20)), 120))   Rank IC [-0.0094, -0.0323, -0.0071]
  RANKQ90_10D40_MINUS_MED200 = (ts_quantile(rank(pct_change(close, 10)), 40, 0.9) - ts_median(rank(pct_change(close, 10)), 200))   Rank IC [-0.0226, -0.0221, -0.0266]
  TSRANK_PEAKRANKQ90_120 = ts_rank(ts_quantile(rank((high / delay(close, 1))), 10, 0.9), 120)   Rank IC [-0.0291, -0.0204, -0.0177]
  RANKQ90_DVHI_RET_MINUS_MED120 = (ts_quantile(rank(where((rank(dollar_volume) > ts_quantile(rank(dollar_volume), 60, 0.8)), returns, 0)), 20, 0.9) - ts_median(rank(where((rank(dollar_volume) > ts_quantile(rank(dollar_volume), 60, 0.8)), returns, 0)), 120))   Rank IC [-0.0289, -0.0093, -0.0233]
  RANKQ90_WIDE_RET_MINUS_MED120 = (ts_quantile(rank(where(((high / low) > ts_quantile((high / low), 120, 0.8)), returns, 0)), 20, 0.9) - ts_median(rank(where(((high / low) > ts_quantile((high / low), 120, 0.8)), returns, 0)), 120))   Rank IC [-0.0235, -0.0191, -0.0183]
  RANKQ90_PEAK20_MINUS_MED120 = (ts_quantile(rank((ts_max(high, 20) / delay(close, 20))), 20, 0.9) - ts_median(rank((ts_max(high, 20) / delay(close, 20))), 120))   Rank IC [-0.0214, -0.0162, -0.0198]
  RANKQ90_BODY_MINUS_MED120 = (ts_quantile(rank(((close - open) / ((high - low) + (0.001 * close)))), 20, 0.9) - ts_median(rank(((close - open) / ((high - low) + (0.001 * close)))), 120))   Rank IC [-0.0148, -0.0207, -0.0185]
  RANKQ90_ACTIVE5D_MINUS_MED120 = (ts_quantile(rank(where((ts_mean(volume, 5) > ts_mean(volume, 60)), pct_change(close, 5), 0)), 20, 0.9) - ts_median(rank(where((ts_mean(volume, 5) > ts_mean(volume, 60)), pct_change(close, 5), 0)), 120))   Rank IC [-0.0235, -0.0086, -0.0197]
  HEAVY_INTRA_XS40 = ts_sum(where((volume > ts_quantile(volume, 120, 0.8)), demean((close / open)), 0), 40)   Rank IC [-0.0187, -0.0101, -0.0192]
  TSRANK_CLOSEVWAP_RANKQ90_120 = ts_rank(ts_quantile(rank((close / vwap)), 10, 0.9), 120)   Rank IC [-0.0187, -0.0182, -0.0207]
  TSRANK_RET5_RANKQ90_120 = ts_rank(ts_quantile(rank(pct_change(close, 5)), 10, 0.9), 120)   Rank IC [-0.0256, -0.0171, -0.0145]
  RANKQ90_CLV_MINUS_MED120 = (ts_quantile(rank(((close - low) / ((high - low) + (0.001 * close)))), 20, 0.9) - ts_median(rank(((close - low) / ((high - low) + (0.001 * close)))), 120))   Rank IC [-0.0136, -0.0198, -0.0132]
  DVJUMP_INTRA_XS40 = ts_sum(where(((rank(dollar_volume) - delay(rank(dollar_volume), 1)) > 0.2), demean((close / open)), 0), 40)   Rank IC [-0.0207, -0.011, -0.0136]
  RANKQ80_10_HEAVY_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 60, 0.8)), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))   Rank IC [-0.04, -0.0322, -0.0167]
  RANKQ90_TSRANKCLOSE20_MINUS_MED1 = (ts_quantile(rank(ts_rank(close, 20)), 20, 0.9) - ts_median(rank(ts_rank(close, 20)), 120))   Rank IC [-0.0233, -0.0226, -0.01]
  TSRANK_HEAVYRET_RANKQ90_120 = ts_rank(ts_quantile(rank(where((volume > ts_quantile(volume, 60, 0.8)), returns, 0)), 10, 0.9), 120)   Rank IC [-0.0291, -0.0148, -0.0098]
  RANKQ90_UPPATH20_40_MINUS_MED120 = (ts_quantile(rank(ts_sum(max(returns, 0), 20)), 40, 0.9) - ts_median(rank(ts_sum(max(returns, 0), 20)), 120))   Rank IC [-0.0189, -0.0157, -0.0127]
  TSRANK_RET10_RANKQ90_200 = ts_rank(ts_quantile(rank(pct_change(close, 10)), 20, 0.9), 200)   Rank IC [-0.0248, -0.0079, -0.014]

== Hypothesis tree (most recent 40 nodes) ==
  N231 (explore, parent R, round 24): Concentration of recent trading in a single burst day (attention shock) rather than steady activity marks transient reta | tried 3, accepted 1, best |IC| 0.0179
      notes: Liquidity-rank peak vs 20-day mean was accepted (-0.024/-0.024/-0.006, weak Y3); raw volume peak share is 0.71 with DV_LOGSTD20 and 5v60 peak ratio is weak (0.008). Burst concentration only works in rank space.
  N232 (explore, parent R, round 24): Anchoring on the 52-week high and low makes investors under- or over-react near those reference prices. | tried 3, accepted 0, best |IC| 0.0115
      notes: 52-week anchoring fails: high proximity is weak (0.012, Y2-driven), position in the 252-day range flips, and the rank-shift version exceeds the look-back limit. Drop.
  N233 (explore, parent R, round 24): Lead-lag between abnormal volume and the next day's excess return reveals whether volume shocks carry information that i | tried 3, accepted 0, best |IC| 0.0094
      notes: Volume-return lead-lag correlations are weak (0.005-0.009) or flip; lagged volume shocks carry no stable next-day information. Drop.
  N234 (explore, parent R, round 24): Path efficiency (net move divided by total distance travelled) separates clean directional moves from choppy noise; effi | tried 3, accepted 0, best |IC| 0.0171
      notes: Path efficiency is weak (0.008) or flips in rank-shift form; signed excess efficiency is 0.81 with XS_REV20_DECAY. Efficiency restates reversal.
  N235 (mutate, parent N156, round 24): Heavy-volume days set reference prices for the investors who traded on them; the weakest step was measuring gains, so in | tried 3, accepted 0, best |IC| 0.0144
      notes: Heavy-day reference prices are weak: overhang 0.005, cushion just below threshold (0.014, consistently negative); the 120-day version exceeds look-back. Reference-price idea is marginal.
  N236 (mutate, parent N96, round 24): The MAX effect is relative to each stock's own history; the weakest step is the normaliser, so compare the recent extrem | tried 3, accepted 0, best |IC| 0.0242
      notes: Own-history MAX normalisers collapse onto existing factors: q95-250 baseline is 0.75 with MAX_ATTN_MINUS_QUIET20, z-score q90 is 0.84 with RANKQ90_20_MINUS_MED120, ts-rank weekly max is a repeat.
  N237 (mutate, parent N176, round 24): MAX collapses onto IVOL because both rank stocks by dispersion; the weakest step is the normalisation, so subtract the v | tried 3, accepted 0, best |IC| 0.0083
      notes: Subtracting the volatility rank from MAX kills the signal (0.008) or is unoriginal (IVOL_DEMEAN20); peak minus range rank flips. MAX's content is largely volatility.
  N238 (crossover, parent N206, round 24): Rank-space q90-minus-baseline normalisation works and gains on heavy volume and at weekly-to-monthly horizons revert; ap | tried 3, accepted 1, best |IC| 0.0216
      notes: Heavy-day (q80 volume) return rank q90 was accepted (-0.027/-0.017/-0.021); up-week liquidity q90 dies in Y3 and the 60-day q90 exceeds look-back.
  N239 (crossover, parent N206, round 24): Rank-space upper tails revert and conditions must enter inside the ranked field; apply q90 to returns on liquidity-risin | tried 3, accepted 1, best |IC| 0.0163
      notes: Active-20d return rank q90 accepted but Y1/Y3 weak (-0.009/-0.032/-0.007); liquidity-rising gate is 0.94 with the heavy version and Sharpe scaling is 0.88 with the plain 20-day version.
  N240 (crossover, parent N206, round 24): Rank-space q90-minus-median transfers to stretch fields; apply it to daily range, rebound from the recent low and multi- | tried 3, accepted 1, best |IC| 0.0186
      notes: Daily range rank q90 accepted (-0.019/-0.020/-0.014); rebound-off-low is 0.77 with the 5-day peak version and the 10-day range version is weak (0.010).
  N241 (explore, parent R, round 25): Overnight and intraday returns are driven by different investor clienteles (overnight by retail order flow at the open,  | tried 3, accepted 0, best |IC| 0.0123
      notes: Overnight-versus-intraday clientele measures fail: the overnight-minus-intraday sum is weak after Y1 (0.022/0.006/0.009); the overnight-intraday correlation and volatility ratio flip. Drop.
  N242 (explore, parent R, round 25): The share of trading that occurs on down days relative to up days reveals whether volume is distribution (selling into w | tried 3, accepted 0, best |IC| 0.0147
      notes: Down-day volume share is consistently positive but below threshold (0.024/0.011/0.009); the liquidity-rank slope dies in Y3 (-0.002) and up-minus-down liquidity rank flips. Distribution volume is marginal.
  N243 (explore, parent R, round 25): The shape of a stock's own volume distribution (how skewed and how high its quiet-day floor is) distinguishes steady ins | tried 3, accepted 0, best |IC| 0.0145
      notes: Volume-distribution shape is weak or unstable: log-volume skew flips, the quiet-floor ratio is weak (0.008) and volume-ratio rank dispersion is just below threshold (0.0145, consistently negative).
  N244 (explore, parent R, round 25): Opening gaps that are faded intraday versus gaps that extend reveal whether the open overshoots; repeated large gaps tha | tried 3, accepted 0, best |IC| 0.0060
      notes: Gap fade and extension measures are empty of signal (0.005-0.006) or flip; also the gap field (open / delay(close,1)) is over-used. Drop.
  N245 (mutate, parent N156, round 25): Heavy-volume gains revert, but close-to-close gain magnitudes are saturated; the weakest step is the field, so measure w | tried 3, accepted 1, best |IC| 0.0182
      notes: Heavy-day (q80 120-day volume) intraday excess return was accepted (-0.019/-0.010/-0.019); heavy upper shadow is 0.73 with XSGAIN_ON_VOL15X60_40 and heavy-day range rank mean flips. New intraday fields on heavy days can still pass.
  N246 (mutate, parent N236, round 25): The MAX effect is relative to each stock's own history, but subtracting own quantiles collapses onto existing factors; t | tried 3, accepted 1, best |IC| 0.0232
      notes: A time-series rank of the 10-day peak rank q90 over 120 days was accepted (-0.029/-0.020/-0.018); ts-zscore versions of return rank q90 and rank max collapse onto existing factors (0.72-0.86). The ts_rank normaliser on the peak field is what works.
  N247 (mutate, parent N96, round 25): The MAX effect exists but volatility normalisation fails; the weakest step is the field, so apply rank-space upper-tail  | tried 3, accepted 1, best |IC| 0.0299
      notes: Body-per-range rank q90 was accepted (-0.015/-0.021/-0.019); intraday and vwap-change rank q90 are 0.74-0.80 with RANKQ90_20_MINUS_MED120. Fields too close to close-to-close returns collapse.
  N248 (crossover, parent N206, round 25): Rank-space upper-tail normalisation works and excess returns revert at weekly-to-monthly horizons; apply it to intermedi | tried 3, accepted 2, best |IC| 0.0247
      notes: 10-day return rank q90 over 40 minus 200-day median and the active-5d gated q90 were accepted; the 3-day version is 0.85 with the 5-day one. Horizons 5/10/20 are now all covered.
  N249 (crossover, parent N206, round 25): Rank-space upper tails revert and heavy-activity conditions must enter inside the ranked field; define activity by liqui | tried 3, accepted 2, best |IC| 0.0222
      notes: Conditions inside the ranked field work: liquidity-rank-high returns and wide-range-day returns q90 were both accepted; heavy close/vwap is 0.75 with RANKQ90_HEAVYRET_MINUS_MED120.
  N250 (crossover, parent N206, round 25): Rank-space q90-minus-median transfers to multi-day stretch fields; apply it to the 20-day peak excursion, the upside-onl | tried 3, accepted 1, best |IC| 0.0191
      notes: 20-day peak excursion rank q90 was accepted (-0.021/-0.016/-0.020); upside-path and vwap-deviation versions failed for an infrastructure error (mmap) and remain untested.
  N251 (explore, parent R, round 26): Where the close sits inside the daily range (close location value) measures end-of-day buying pressure; stocks that repe | tried 3, accepted 1, best |IC| 0.0155
      notes: CLV rank q90 minus 120-day median was accepted (-0.014/-0.020/-0.013); the CLV rank shift is just below threshold (0.014) and the heavy-day CLV mean is weak (0.007). Close location only works as a rank-space upper tail.
  N252 (explore, parent R, round 26): A temporary rise in price impact per unit of trading (Amihud illiquidity) relative to the stock's own norm signals thin, | tried 3, accepted 0, best |IC| 0.0110
      notes: Amihud illiquidity fails in every form: the rank shift (0.0105, positive), rank q90 (0.007) and the signed-impact sum (0.011, fading by Y3). Drop.
  N253 (explore, parent R, round 26): The lower tail of a stock's cross-sectional return rank relative to its own history (recent capitulation days) carries i | tried 3, accepted 0, best |IC| 0.0096
      notes: Lower-tail rank measures flip sign (q10 of returns and of low/prev close) and the tail-skew difference is weak (0.010); capitulation tails carry no stable signal, unlike upper tails.
  N254 (explore, parent R, round 26): Price-volume divergence (prices near recent highs without matching trading activity, or rank-space co-movement of return | tried 3, accepted 0, best |IC| 0.0106
      notes: Price-volume divergence flips sign in all three forms (return/volume-ratio corr, price minus DV ts-rank, DV rank at highs). Drop.
  N255 (mutate, parent N156, round 26): Heavy-volume gains revert, but close-to-close gain magnitudes are saturated; the weakest step is the field, so measure i | tried 3, accepted 1, best |IC| 0.0202
      notes: Liquidity-rank jump day intraday excess return was accepted (-0.021/-0.011/-0.014); heavy-day peak and 5-day stretch are 0.78-0.82 with existing heavy-day factors.
  N256 (mutate, parent N236, round 26): The MAX effect is relative to each stock's own history; the ts_rank normaliser on the peak field works, so the weakest s | tried 3, accepted 2, best |IC| 0.0192
      notes: ts_rank of rank q90 transfers: close/vwap and 5-day return versions were accepted; the efficiency version is just below threshold (0.0147).
  N257 (mutate, parent N96, round 26): The MAX effect survives in rank space; the weakest step is the field, so apply rank-space q90-minus-median to fields far | tried 3, accepted 0, best |IC| 0.0142
      notes: Fields far from close-to-close returns weaken: high/vwap (0.014) and near-5-day-high (0.014, Y3-driven) are weak, and low-hold flips. The field must carry upside stretch.
  N258 (crossover, parent N206, round 26): Rank-space own-history normalisation works, and heavy-volume gains and weekly-to-monthly gains revert; put heavy-volume  | tried 3, accepted 0, best |IC| 0.0189
      notes: Heavy-gated multi-day fields collapse onto existing gated factors (0.72-0.77); the liquidity-rise gated 10-day q90 is weak (0.014).
  N259 (crossover, parent N206, round 26): Rank-space upper-tail normalisation works and heavy-volume and weekly gains revert; replace the median baseline with an  | tried 3, accepted 0, best |IC| 0.0233
      notes: Wide-range gated 5-day and 20-day stretch vs 20-day MA are 0.79-0.84 with existing factors; heavy q90 minus all-day q90 flips sign. Differencing against an all-day baseline destroys the signal.
  N260 (crossover, parent N206, round 26): Rank-space q90-minus-median transfers to multi-day stretch fields; apply it to the cumulative upside path, the deviation | tried 3, accepted 0, best |IC| 0.0247
      notes: The upside-path and vwap-deviation versions were repeats of earlier tests, and the 10-day range-position version was too complex (42 nodes) because of the epsilon term; simpler stretch fields are still untested.
  N261 (explore, parent R, round 27): Stocks whose excess returns are serially correlated day to day, or whose multi-day variance exceeds the scaled daily var | tried 3, accepted 0, best |IC| 0.0029
  N262 (explore, parent R, round 27): How a stock's realized variance splits between upside and downside moves, and how skewed its intraday returns are, revea | tried 3, accepted 0, best |IC| 0.0082
  N263 (explore, parent R, round 27): Volatility compression and an unstable range (volatility of volatility) mark stocks where uncertainty is mispriced: a sq | tried 3, accepted 0, best |IC| 0.0185
  N264 (explore, parent R, round 27): Where the open sits inside the daily range, and how consistently the close finishes above the day's average price, show  | tried 3, accepted 0, best |IC| 0.0092
  N265 (mutate, parent N260, round 27): Rank-space q90-minus-median transfers to multi-day stretch fields; the weakest step was formula size and repeats, so use | tried 3, accepted 1, best |IC| 0.0219
  N266 (mutate, parent N156, round 27): Heavy-volume gains revert; the weakest step is how heavy volume is defined, so define it idiosyncratically (relative to  | tried 3, accepted 0, best |IC| 0.0120
  N267 (mutate, parent N236, round 27): The MAX effect is relative to each stock's own history; subtracting quantiles collapses onto existing factors but the ts | tried 3, accepted 1, best |IC| 0.0191
  N268 (crossover, parent N206, round 27): Combine own-history rank-space normalisation with heavy-volume weekly-to-monthly reversal: rank tails of returns earned  | tried 3, accepted 1, best |IC| 0.0179
  N269 (crossover, parent N206, round 27): The strongest rank-space form is a short q80 against a very long median (RANKQ80_10_MINUS_MED250); transfer this short-t | tried 3, accepted 1, best |IC| 0.0296
  N270 (crossover, parent N206, round 27): Apply rank-space q90-minus-median to multi-day stretch fields not yet covered: the number of up days, the largest single | tried 3, accepted 1, best |IC| 0.0158

UCB suggestions (node, score): N206 0.0933, N168 0.0869, N218 0.0747, N229 0.0735, N138 0.0699, N248 0.0698, N249 0.0674, N216 0.0667

== Over-used sub-formulas (rejected) ==
  (1.5 * ts_median(volume, 60))
  (2 * ts_mean(volume, 20))
  (demean(returns) > 0)
  (open / delay(close, 1))
  (returns - demean(returns))
  (volume > (1.5 * ts_median(volume, 60)))
  (volume > (2 * ts_mean(volume, 20)))
  (volume > ts_median(volume, 60))
  clip(demean(returns), 0, 0.5)
  clip(demean(returns), 0, 1)
  log((dollar_volume + 1))
  log((high / low))
  max(demean(returns), 0)
  rank((high / low))
  ts_quantile(volume, 60, 0.85)

== Ledger: 810 candidates: weak 278, unstable 184, correlated 150, accepted 114, unoriginal 41, empty 19, invalid 9, too_complex 9, repeat 6 ==

== Previous round (27) ==
  [N261] XSRET_AUTOCORR60 = ts_corr(demean(returns), delay(demean(returns), 1), 60)  -> weak (mean |Rank IC| 0.0029 < 0.015); Rank IC Y1-Y3 [-0.0043, -0.0038, -0.0007]
  [N261] VARIANCE_RATIO5_60 = (ts_std(pct_change(close, 5), 60) / ((2.236 * ts_std(returns, 60)) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0016, -0.0065, 0.0055]
  [N261] RANKRET_AUTOCORR40 = ts_corr(rank(returns), delay(rank(returns), 1), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0026, -0.0002, 0.0003]
  [N262] UPSEMI_SHARE40 = (ts_sum(signed_power(clip(demean(returns), 0, 0.5), 2), 40) / (ts_sum(signed_power(demean(returns), 2), 40) + 1e-08))  -> weak (mean |Rank IC| 0.0082 < 0.015); Rank IC Y1-Y3 [-0.0068, -0.0046, -0.0132]
  [N262] INTRADAY_SKEW40 = ts_skew((close / open), 40)  -> weak (mean |Rank IC| 0.0038 < 0.015); Rank IC Y1-Y3 [-0.0008, -0.008, -0.0025]
  [N262] RANKRET_SKEW60 = ts_skew(rank(returns), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [-0.0085, -0.0204, 0.0053]
  [N263] RANGE_COMPRESS5_120 = (ts_mean(log((high / low)), 5) / (ts_mean(log((high / low)), 120) + 1e-08))  -> weak (mean |Rank IC| 0.0127 < 0.015); Rank IC Y1-Y3 [-0.0129, -0.011, -0.0141]
  [N263] RANGE_CV60 = (ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-08))  -> correlated (rank correlation 1.00 with RANGE_CV60); Rank IC Y1-Y3 [-0.0255, -0.0293, -0.0006]
  [N263] XSVOL_RATIO10_120 = (ts_std(demean(returns), 10) / (ts_std(demean(returns), 120) + 1e-08))  -> correlated (rank correlation 1.00 with IVOL_TERM_RATIO10_120); Rank IC Y1-Y3 [-0.025, -0.0067, -0.0138]
  [N264] OPEN_POS_XS20 = ts_mean(demean(((open - low) / ((high - low) + (0.001 * close)))), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC Y1-Y3 [0.0177, -0.0035, -0.001]
  [N264] CLOSE_ABOVE_VWAP_FREQ20 = ts_mean(sign((close - vwap)), 20)  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC Y1-Y3 [-0.0163, -0.0011, -0.0088]
  [N264] OPEN_POS_SHIFT5_60 = (ts_mean(rank(((open - low) / ((high - low) + (0.001 * close)))), 5) - ts_mean(rank(((open - low) / ((high - low) + (0.001 * close)))), 60))  -> weak (mean |Rank IC| 0.0092 < 0.015); Rank IC Y1-Y3 [0.0102, 0.0059, 0.0114]
  [N265] RANKQ90_STOCH10_MINUS_MED120 = (ts_quantile(rank(((close - ts_min(low, 10)) / (ts_max(high, 10) - ts_min(low, 10)))), 20, 0.9) - ts_median(rank(((close - ts_min(low, 10)) / (ts_max(high, 10) - ts_min(low, 10)))), 120))  -> correlated (rank correlation 0.72 with RANKQ90_TSRANKCLOSE20_MINUS_MED1); Rank IC Y1-Y3 [-0.0215, -0.0215, -0.0109]
  [N265] RANKQ90_TSRANKCLOSE20_MINUS_MED120 = (ts_quantile(rank(ts_rank(close, 20)), 20, 0.9) - ts_median(rank(ts_rank(close, 20)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0233, -0.0226, -0.01]
  [N265] RANKQ90_SLOPE10_MINUS_MED120 = (ts_quantile(rank((ts_slope(close, 10) / close)), 20, 0.9) - ts_median(rank((ts_slope(close, 10) / close)), 120))  -> correlated (rank correlation 0.84 with RANKQ90_5D_MINUS_MED120); Rank IC Y1-Y3 [-0.0212, -0.0252, -0.0194]
  [N266] XSRET_ON_IDIOVOL_SURGE40 = ts_sum(where((rank((volume / ts_mean(volume, 60))) > 0.9), demean(returns), 0), 40)  -> empty (constant or mostly missing on the training period)
  [N266] HEAVY_FOLLOW_XS40 = ts_sum(where(delay((volume > ts_quantile(volume, 120, 0.8)), 1), demean(returns), 0), 40)  -> weak (mean |Rank IC| 0.0078 < 0.015); Rank IC Y1-Y3 [-0.0113, -0.0029, -0.0091]
  [N266] HEAVY_CONSEC_XS40 = ts_sum(where(((volume > ts_quantile(volume, 120, 0.8)) * (delay(volume, 1) > ts_quantile(volume, 120, 0.8))), demean(returns), 0), 40)  -> weak (mean |Rank IC| 0.0120 < 0.015); Rank IC Y1-Y3 [-0.0122, -0.0109, -0.0129]
  [N267] TSRANK_RET10_RANKQ90_200 = ts_rank(ts_quantile(rank(pct_change(close, 10)), 20, 0.9), 200)  -> accepted; Rank IC Y1-Y3 [-0.0248, -0.0079, -0.014]
  [N267] TSRANK_UPWICK_RANKQ90_120 = ts_rank(ts_quantile(rank((high / max(open, close))), 10, 0.9), 120)  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC Y1-Y3 [-0.0196, -0.0121, -0.0089]
  [N267] TSRANK_DVRANK_Q90_120 = ts_rank(ts_quantile(rank(dollar_volume), 10, 0.9), 120)  -> correlated (rank correlation 0.83 with DV_RANK_SHIFT5_120); Rank IC Y1-Y3 [-0.0257, -0.0157, -0.0158]
  [N268] TSRANK_HEAVYRET_RANKQ90_120 = ts_rank(ts_quantile(rank(where((volume > ts_quantile(volume, 60, 0.8)), returns, 0)), 10, 0.9), 120)  -> accepted; Rank IC Y1-Y3 [-0.0291, -0.0148, -0.0098]
  [N268] RANKQ90_SURGE10D_MINUS_MED120 = (ts_quantile(rank(where((ts_mean(volume, 10) > (1.3 * ts_mean(volume, 60))), pct_change(close, 10), 0)), 20, 0.9) - ts_median(rank(where((ts_mean(volume, 10) > (1.3 * ts_mean(volume, 60))), pct_change(close, 10), 0)), 120))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC Y1-Y3 [-0.0091, -0.017, -0.018]
  [N268] RANKQ90_DVJUMP_RET_MINUS_MED120 = (ts_quantile(rank(where(((rank(dollar_volume) - delay(rank(dollar_volume), 1)) > 0.1), returns, 0)), 20, 0.9) - ts_median(rank(where(((rank(dollar_volume) - delay(rank(dollar_volume), 1)) > 0.1), returns, 0)), 120))  -> too_complex (size 32 / depth 9)
  [N269] RANKQ80_10_PEAK_MINUS_MED240 = (ts_quantile(rank((high / delay(close, 1))), 10, 0.8) - ts_median(rank((high / delay(close, 1))), 240))  -> correlated (rank correlation 0.77 with TSRANK_PEAKRANKQ90_120); Rank IC Y1-Y3 [-0.0373, -0.0248, -0.0143]
  [N269] RANKQ80_10_WEEK_MINUS_MED240 = (ts_quantile(rank(pct_change(close, 5)), 10, 0.8) - ts_median(rank(pct_change(close, 5)), 240))  -> correlated (rank correlation 0.84 with TSRANK_RET5_RANKQ90_120); Rank IC Y1-Y3 [-0.0262, -0.0241, -0.017]
  [N269] RANKQ80_10_HEAVY_MINUS_MED180 = (ts_quantile(rank(where((volume > ts_quantile(volume, 60, 0.8)), returns, 0)), 10, 0.8) - ts_median(rank(returns), 180))  -> accepted; Rank IC Y1-Y3 [-0.04, -0.0322, -0.0167]
  [N270] RANKQ90_UPDAYS10_MINUS_MED120 = (ts_quantile(rank(ts_sum((returns > 0), 10)), 20, 0.9) - ts_median(rank(ts_sum((returns > 0), 10)), 120))  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC Y1-Y3 [-0.0167, -0.0173, -0.0045]
  [N270] RANKQ90_MAXRET5_MINUS_MED120 = (ts_quantile(rank(ts_max(returns, 5)), 20, 0.9) - ts_median(rank(ts_max(returns, 5)), 120))  -> correlated (rank correlation 0.73 with RANKQ90_PEAK5_MINUS_MED120); Rank IC Y1-Y3 [-0.0211, -0.0185, -0.0073]
  [N270] RANKQ90_UPPATH20_40_MINUS_MED120 = (ts_quantile(rank(ts_sum(max(returns, 0), 20)), 40, 0.9) - ts_median(rank(ts_sum(max(returns, 0), 20)), 120))  -> accepted; Rank IC Y1-Y3 [-0.0189, -0.0157, -0.0127]

== Your task (round 28) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N260: Rank-space q90-minus-median transfers to multi-day stretch fields; apply it to the cumulative upside path, the deviation (tried 3, accepted 0, rejections [('repeat', 2), ('too_complex', 1)])
   - 1 x mutate N156: Heavy-volume gains revert, but contrasting them with quiet-day gains is structurally the same factor; the weakest step i (tried 3, accepted 0, rejections [('correlated', 3)])
   - 1 x mutate N236: The MAX effect is relative to each stock's own history; the weakest step is the normaliser, so compare the recent extrem (tried 3, accepted 0, rejections [('correlated', 2), ('repeat', 1)])
   - 1 x crossover N206 x N168: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Heavy-volume gains revert, and excess-return reversal works at weekly-to-monthly horizons;]
   - 1 x crossover N206 x N218: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Rank-space upper-tail normalisation works, and heavy-volume moves and weekly-to-monthly ga]
   - 1 x crossover N206 x N229: [The MAX effect survives only when normalised in rank space against the stock's own history] x [Rank-space q90-minus-median transfers to new fields; apply it to multi-day stretch fields ]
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
