You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 1000, replace up to 5 names a day,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 1000 members on each day (point-in-time), daily bars.
- Target: return from the close of day t+1 to the close of day t+2, from factors known at the close of day t.
- Data shown to you: up to the end of 2021; Y1, Y2, Y3 are 2019, 2020, 2021. Later periods exist and are never shown
  to you or used to make decisions.
- A candidate joins the library if ALL hold:
  * formula size <= 40 nodes, depth <= 8, look-back <= 252 days, no over-used sub-formula (listed);
  * structural similarity to every library factor < 0.9 (no re-parameterised copies);
  * single-factor Rank IC has the same sign in Y1, Y2, Y3 and mean magnitude >= 0.015;
  * long side works: after flipping the factor to its predictive sign, the top 20% of stocks beat the day's average on
    average over Y1-Y3 (reported as "long bp", basis points per day);
  * rank correlation with every library factor < 0.7;
  * its family is not full: a family is a group of factors with |rank correlation| >= 0.5; at most 4 per family.
  Candidates that pass join strongest first.


== Factor expression language ==
FIELDS (daily, per stock; prices and volume are split- and dividend-adjusted)
  open, high, low, close, volume, returns (close-to-close), vwap (volume-weighted average price),
  dollar_volume (traded value)
  limit_up, limit_down   1 if the stock closed at its daily price limit (10%, 20% for ChiNext / STAR), else 0
  suspended              1 if the stock did not trade that day, else 0
  age                    trading days since the stock's first trade
MARKET FIELDS (one value per day, the same for every stock; combine with stock fields, e.g. ts_corr)
  mkt_ret                equal-weighted average return of the pool's members
  mkt_breadth            fraction of the pool's members that rose
  index_ret              return of the pool's benchmark index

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

== Library: 112 factors in 58 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, UPDOWN_VOL20, VWRET_GAP20
  [4 FULL] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5, IVOL20, GAP_ABS_STD20
  [4 FULL] DV_LEVEL60 = -(log((ts_mean(dollar_volume, 60) + 1))) | Rank IC [0.0259, 0.02, 0.0265] | long bp [2.71, 1.56, 3.62] | turnover 0.0
        also: PRICE_VWAP_LEVEL60, LOWER_SHADOW_SUPPORT60, INTRADAY_REBOUND_FREQ60
  [4 FULL] SKEW60 = -(ts_skew(returns, 60)) | Rank IC [0.0239, 0.013, 0.0131] | long bp [2.41, -1.91, 0.82] | turnover 0.025
        also: RET_RANGE_CORR60, RET_DVRANK_SLOPE60, WEEKLY_RET_VOL_CORR120
  [4 FULL] TREND_QUALITY60 = (ts_slope(log(close), 60) * ts_rsquare(log(close), 60)) | Rank IC [-0.017, -0.0071, -0.0237] | long bp [2.33, -2.14, 2.88] | turnover 0.002
        also: LOUD_DAY_RET40, VOLPEAK_DAY_RET60, TAIL_QUANTILE_ASYM60
  [4 FULL] DV_LOGSTD60 = -(ts_std(log((dollar_volume + 1)), 60)) | Rank IC [0.0324, 0.0353, 0.0138] | long bp [5.38, 7.46, 0.77] | turnover 0.005
        also: RANGE_PER_DV_SLOPE60, DV_RANK_STD60, VOL_BLOWOUT_FREQ120
  [4 FULL] LAGRET_RANGE_CORR60 = -(ts_corr(delay(returns, 1), ((high - low) / vwap), 60)) | Rank IC [0.0224, 0.0247, 0.0156] | long bp [4.85, 5.07, 3.29] | turnover 0.024
        also: VOL_CHASE60, LAGRET_DVSTD_CORR60, LAGRET_DVRANK_CHG_CORR60
  [4 FULL] DV_RANK_SLOPE120 = -(ts_slope(rank(dollar_volume), 120)) | Rank IC [0.0168, 0.0195, 0.023] | long bp [0.8, -0.85, 2.08] | turnover 0.007
        also: ILLIQ_RANK_SLOPE120, QUIET_RANK_UPDAY_FREQ60, YOUNG_ATTENTION_PENALTY
  [4 FULL] LIMITUP_FREQ120 = -(ts_mean(limit_up, 120)) | Rank IC [0.0396, 0.0328, 0.0228] | long bp [5.01, 3.53, 8.89] | turnover 0.005
        also: AGE_PER_LIMITUP240, LOUD_SURGE_FREQ120, MAX_MONTH_RET250
  [4 FULL] UPVOL_DAY_FREQ_GAP60 = (ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60)) | Rank IC [-0.0235, -0.0225, -0.021] | long bp [2.94, 1.63, 1.64] | turnover 0.013
        also: UPDAY_RANKGAIN_GAP60, UP_RANGE_EXPAND_GAP60, DOWN_UP_DV_RATIO60
  [4 FULL] CRASH_FREQ60 = -(ts_mean((returns < -0.05), 60)) | Rank IC [0.0265, 0.0269, 0.0269] | long bp [1.75, -1.8, 2.85] | turnover 0.008
        also: LOUD_CRASH_FREQ120, QUIET_CRASH_FREQ120, CRASH_REBOUND_FREQ120
  [3] WEEKLY_MKT_CORR120 = -(ts_corr(ts_sum(returns, 5), ts_sum(mkt_ret, 5), 120)) | Rank IC [-0.0307, -0.0196, -0.0234] | long bp [4.31, 0.97, 5.47] | turnover 0.003
        also: PRICE_DELAY_GAP120, LOW_BREADTH_UP_FREQ120
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] PV_CORR20 = -(ts_corr(close, log((volume + 1)), 20)) | Rank IC [0.0291, 0.0247, 0.0102] | long bp [6.07, 6.36, -3.8] | turnover 0.037
        also: VOL_AUTOCORR20
  [2] PV_RANKCORR40 = -(ts_corr(rank(close), rank(dollar_volume), 40)) | Rank IC [0.0209, 0.0181, 0.014] | long bp [3.63, 3.83, -0.41] | turnover 0.013
        also: IDIO_TREND_DVRANK_CORR60
  [2] IDIO_WINRATE60 = (ts_mean((returns > mkt_ret), 60) - ((0.5 * ts_std((returns - mkt_ret), 60)) * 10)) | Rank IC [0.0173, 0.0227, 0.0132] | long bp [0.49, 3.62, 1.84] | turnover 0.018
        also: SMALL_REL_GAIN_FREQ120
  [2] VOL_PEAK_AGE60 = ts_argmax(volume, 60) | Rank IC [-0.0314, -0.0178, -0.0194] | long bp [4.34, 0.53, 0.44] | turnover 0.061
        also: LOUD_IDIO_SHARE40
  [2] RANGE_DV_CORR40 = -(ts_corr(((high - low) / vwap), log((dollar_volume + 1)), 40)) | Rank IC [0.029, 0.019, 0.0087] | long bp [6.22, 1.25, 1.89] | turnover 0.031
        also: PRICE_RANGE_CORR40
  [2] RANGE_VOV60 = -((ts_std(((high - low) / vwap), 60) / (ts_mean(((high - low) / vwap), 60) + 1e-06))) | Rank IC [0.0288, 0.0276, 0.0032] | long bp [7.16, 4.61, 1.8] | turnover 0.012
        also: RANGE_TAIL60
  [2] QUIET_UPDAY_FREQ60 = ts_mean(((returns > mkt_ret) * (dollar_volume < ts_median(dollar_volume, 20))), 60) | Rank IC [0.0278, 0.0186, 0.015] | long bp [3.73, 2.01, 2.44] | turnover 0.016
        also: LOUD_UP_SHARE60
  [2] OPEN_ABOVE_VWAP_FREQ60 = ts_mean((open > vwap), 60) | Rank IC [0.0164, 0.0139, 0.0181] | long bp [1.98, 0.93, 2.56] | turnover 0.016
        also: OPEN_PUSH_ASYM60
  [2] LOUD_QUIET_RET_GAP10 = (ts_sum(where((dollar_volume > ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 10) - ts_sum(where((dollar_volume < ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 10)) | Rank IC [-0.0444, -0.0326, -0.0296] | long bp [4.45, 4.06, 1.11] | turnover 0.126
        also: THIN_THICK_RET_GAP20
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] CLOSE_VWAP10 = -(ts_mean(((close / vwap) - 1), 10)) | Rank IC [0.0264, 0.0115, 0.0171] | long bp [1.41, -1.0, 3.18] | turnover 0.13
  [1] VOL_CONCENTRATION20 = -((ts_max(volume, 20) / (ts_sum(volume, 20) + 1))) | Rank IC [0.0317, 0.0242, 0.007] | long bp [4.65, 5.86, -0.76] | turnover 0.081
  [1] DOWN_BETA_GAP60 = (ts_corr(where((index_ret < 0), returns, 0), index_ret, 60) - ts_corr(where((index_ret > 0), returns, 0), index_ret, 60)) | Rank IC [0.0155, 0.0156, 0.0293] | long bp [1.85, -1.84, 5.04] | turnover 0.023
  [1] INTRADAY_WINRATE20 = (ts_mean((close > open), 20) - ts_mean((open > delay(close, 1)), 20)) | Rank IC [-0.0235, -0.0141, -0.0158] | long bp [3.83, 1.24, 1.82] | turnover 0.043
  [1] GAP_VOLCHG_CORR40 = -(ts_corr(((open / delay(close, 1)) - 1), delta(log((volume + 1)), 1), 40)) | Rank IC [0.0153, 0.0202, 0.0113] | long bp [0.77, 3.97, 1.35] | turnover 0.028
  [1] JUMP_SHARE60 = -((ts_sum(where((abs(returns) > (2 * ts_std(returns, 60))), abs(returns), 0), 60) / (ts_sum(abs(returns), 60) + 1e-06))) | Rank IC [0.0236, 0.0245, 0.0165] | long bp [1.34, 1.33, 1.33] | turnover 0.016
  [1] ZERO_RET_FREQ60 = ts_mean((abs(returns) < 0.003), 60) | Rank IC [0.0171, 0.0202, 0.0259] | long bp [0.07, -0.14, 1.1] | turnover 0.009
  [1] RANGE_PERSIST60 = -(ts_corr(((high - low) / close), delay(((high - low) / close), 1), 60)) | Rank IC [0.0257, 0.021, 0.0071] | long bp [5.09, 3.02, 1.97] | turnover 0.016
  [1] ABSRET_AUTOCORR60 = -(ts_corr(abs(returns), delay(abs(returns), 1), 60)) | Rank IC [0.0229, 0.0188, 0.0053] | long bp [4.68, 3.22, -0.65] | turnover 0.021
  [1] INTRADAY_MINUS_OVERNIGHT120 = (ts_mean(log((close / open)), 120) - ts_mean((log(open) - log(delay(close, 1))), 120)) | Rank IC [-0.0299, -0.0148, -0.0211] | long bp [3.9, 0.28, 4.98] | turnover 0.007
  [1] SIGN_DVCHG_CORR120 = -(ts_corr(sign((returns - mkt_ret)), sign(delta(dollar_volume, 1)), 120)) | Rank IC [0.0246, 0.0247, 0.0106] | long bp [1.28, 4.5, 0.04] | turnover 0.005
  [1] ABDV_RELRET_RANKCORR60 = -(ts_corr(rank((returns - mkt_ret)), rank((dollar_volume / (ts_mean(dollar_volume, 20) + 1))), 60)) | Rank IC [0.0272, 0.0138, 0.0187] | long bp [2.28, 0.23, 1.26] | turnover 0.027
  [1] RANGE_MKTABS_CORR60 = -(ts_corr(((high - low) / close), abs(index_ret), 60)) | Rank IC [-0.0318, -0.0119, -0.0126] | long bp [3.04, -0.84, 3.58] | turnover 0.019
  [1] BROKEN_BOARD_FREQ60 = -(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60)) | Rank IC [0.0353, 0.0327, 0.0309] | long bp [13.99, 5.87, 3.99] | turnover 0.011
  [1] LIMITDOWN_FREQ120 = -(ts_mean(limit_down, 120)) | Rank IC [0.0211, 0.0208, 0.0134] | long bp [nan, 2.09, nan] | turnover 0.007
  [1] RELRET_AUTOCORR60 = -(ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 60)) | Rank IC [0.0218, 0.0119, 0.013] | long bp [3.1, 0.04, 1.28] | turnover 0.026
  [1] LOUD_FADE_FREQ120 = -(ts_mean((((high - close) > (0.05 * delay(close, 1))) * (dollar_volume > (2 * ts_mean(dollar_volume, 20)))), 120)) | Rank IC [0.0304, 0.0334, 0.0231] | long bp [3.8, 3.63, 1.46] | turnover 0.007
  [1] DEEP_DD_FREQ250 = -(ts_mean((close < (0.7 * ts_max(close, 60))), 190)) | Rank IC [0.024, 0.0268, 0.0248] | long bp [0.67, nan, -3.83] | turnover 0.001
  [1] LOUD_GAIN_REVERSAL_FREQ120 = ts_mean((delay(((returns > mkt_ret) * (dollar_volume > (1.5 * ts_mean(dollar_volume, 20)))), 1) * (returns < mkt_ret)), 120) | Rank IC [-0.0224, -0.0187, -0.0098] | long bp [2.84, 3.06, 0.07] | turnover 0.009
  [1] CHURN_DAY_FREQ120 = -(ts_mean(((high > (1.06 * low)) * (abs(returns) < 0.01)), 120)) | Rank IC [0.027, 0.0177, 0.024] | long bp [2.0, 0.42, 0.72] | turnover 0.005
  [1] GAP_TRAP_FREQ120 = -(ts_mean(((open > (1.03 * delay(close, 1))) * (close < open)), 120)) | Rank IC [0.0221, 0.0217, 0.0123] | long bp [4.06, 3.41, nan] | turnover 0.008
  [1] WEEKLY_QUIET_RALLY_FREQ120 = ts_mean(((ts_sum(returns, 5) > 0) * (ts_sum(dollar_volume, 5) < delay(ts_sum(dollar_volume, 5), 5))), 120) | Rank IC [0.0194, 0.0199, 0.0078] | long bp [1.95, 9.09, -0.37] | turnover 0.005
  [1] WEEK_RANGE_EFFICIENCY60 = -(ts_mean(((ts_max(high, 5) - ts_min(low, 5)) / (ts_sum((high - low), 5) + 0.0001)), 60)) | Rank IC [0.0178, 0.0164, 0.011] | long bp [0.82, 3.15, -1.57] | turnover 0.006
  [1] DIP_RECOVER_FREQ120 = ts_mean(((low < (0.95 * delay(close, 1))) * (close > delay(close, 1))), 120) | Rank IC [-0.0276, -0.0251, -0.0222] | long bp [nan, nan, nan] | turnover 0.007
  [1] THIN_SPIKE_FREQ120 = -(ts_mean(((high > (1.07 * delay(close, 1))) * (dollar_volume < ts_mean(dollar_volume, 20))), 120)) | Rank IC [0.0274, 0.0227, 0.0172] | long bp [nan, nan, nan] | turnover 0.006
  [1] DV_NEWHIGH_FREQ120 = -(ts_mean((dollar_volume > ts_max(delay(dollar_volume, 1), 20)), 120)) | Rank IC [0.0281, 0.0157, 0.0173] | long bp [4.79, 1.28, 1.38] | turnover 0.01
  [1] CRASH_VOLSPIKE_FREQ120 = -(ts_mean(((returns < -0.03) * (ts_std(returns, 5) > (1.5 * ts_std(returns, 60)))), 120)) | Rank IC [0.0212, 0.0218, 0.0202] | long bp [3.52, 0.95, 3.04] | turnover 0.007
  [1] LOUD_INTRADAY_COLLAPSE_FREQ120 = -(ts_mean(((close < (0.95 * open)) * (dollar_volume > (1.5 * ts_mean(dollar_volume, 20)))), 120)) | Rank IC [0.0183, 0.0212, 0.0197] | long bp [1.39, 1.75, 0.14] | turnover 0.007
  [1] VOL_DVRANK_CORR120 = -(ts_corr(ts_std(returns, 5), rank(dollar_volume), 120)) | Rank IC [0.0205, 0.0251, 0.0072] | long bp [4.02, 3.54, 0.61] | turnover 0.008
  [1] SMALL_GAIN_FREQ60 = ts_mean(((returns > 0.002) * (returns < 0.02)), 60) | Rank IC [0.0249, 0.0265, 0.0296] | long bp [0.9, 2.65, 3.1] | turnover 0.01
  [1] LOWIMPACT_UP_FREQ120 = ts_mean(((returns > mkt_ret) * ((high / low) < ts_median((high / low), 60))), 120) | Rank IC [0.0251, 0.021, 0.0157] | long bp [1.88, 3.07, 3.15] | turnover 0.006

== Hypothesis tree (most recent 40 nodes) ==
  N131 (explore, parent R, round 14): Liquidity commonality: stocks whose trading activity surges with market-wide moves are traded by momentum-chasing retail | tried 3, accepted 0, best |IC| 0.0146
      notes: Liquidity commonality is weak or unstable: dollar-volume change vs market abs return has |IC| 0.015 decaying to 0.007 in 2021, and the breadth and market-return versions flip sign; prune.
  N132 (explore, parent R, round 14): The shape of a stock's trading-value distribution, not its level or dispersion, reveals attention episodes: right-skewed | tried 3, accepted 0, best |IC| 0.0190
      notes: Shape of the dollar-volume distribution adds nothing new: skew flips sign in 2021, median/mean is a repeat, and the upper-tail ratio is crowded into the full DV_LOGSTD60 family; prune.
  N133 (explore, parent R, round 14): Volume leading price: in stocks where yesterday's volume expansion is followed by today's relative gains, flows are pers | tried 3, accepted 0, best |IC| 0.0062
      notes: Volume leading price is noise at daily and weekly scales (|IC| <= 0.01, sign flips); prune.
  N134 (explore, parent R, round 14): Intraday noise ratio: stocks whose intraday ranges are large relative to their close-to-close volatility are dominated b | tried 3, accepted 0, best |IC| 0.0102
      notes: Intraday noise ratio (range vs return vol, body share, range/abs-return corr) is weak (|IC| ~0.01) or unstable; prune.
  N135 (mutate, parent N74, round 14): Instead of close-to-close crashes and limit events, measure resilience under stress: how a stock behaves on market sell- | tried 3, accepted 1, best |IC| 0.0284
      notes: Resilience under stress partly works: dip-recover frequency joined (IC -0.022 to -0.028, long bp unavailable), gap-down frequency is strong but crowded into CRASH_FREQ60, and stress-day relative returns are noise.
  N136 (mutate, parent N43, round 14): Instead of returns leading volatility, test volatility shocks leading returns: in speculative stocks a volatility burst  | tried 3, accepted 0, best |IC| 0.0099
      notes: Volatility shocks leading returns are noise (|IC| <= 0.01, sign flips) at daily and weekly scales; prune.
  N137 (mutate, parent N67, round 14): Instead of the price direction of volume changes, measure the dynamics of volume itself: persistent volume build-ups and | tried 3, accepted 1, best |IC| 0.0204
      notes: Volume dynamics: only dollar-volume new-high frequency joined (IC 0.016-0.028); volume streaks are weak and volume acceleration dies in 2021.
  N138 (crossover, parent N43, round 14): The leverage effect at the weekly scale expressed through liquidity ranking: in speculative stocks weekly gains coincide | tried 3, accepted 0, best |IC| 0.0136
      notes: Weekly leverage effect through liquidity ranking is weak (0.012-0.014, fading in 2021) or unstable; prune.
  N139 (crossover, parent N74, round 14): Moderate extreme moves split by the direction of volume change: 3% drops on shrinking volume are exhausted selling, whil | tried 3, accepted 0, best |IC| 0.0311
      notes: 3% moves split by volume direction have strong stable IC (0.020-0.034) but are crowded into the CRASH_FREQ60 and DV_LEVEL60 families; the distribution-day pattern is noise.
  N140 (crossover, parent N74, round 14): Extreme events measured against the stock's own depth: crashes and near-limit spikes that happen on thin trading relativ | tried 3, accepted 1, best |IC| 0.0356
      notes: Depth-relative extremes are productive: thin spike frequency joined; thin crash intensity is crowded in CRASH_FREQ60 and extreme-move dollar-volume share is very strong (0.033-0.039) but crowded in LIMITUP_FREQ120.
  N141 (explore, parent R, round 15): Range compression and expansion bars: stocks that frequently trade inside the previous day's range are in quiet consolid | tried 3, accepted 0, best |IC| 0.0032
      notes: Inside, outside and narrow-range bar frequencies are pure noise (|IC| <= 0.008, sign flips every year); range compression/expansion bars carry no signal, prune.
  N142 (explore, parent R, round 15): Unfilled gaps relative to the previous day's full range: opens beyond yesterday's high signal urgent buying that retail  | tried 3, accepted 0, best |IC| 0.0115
      notes: Unfilled gaps versus the prior day's full range are weak (|IC| <= 0.012) or unstable; only breakdown-recover hints at the dip-recover signal already in the library, prune.
  N143 (explore, parent R, round 15): Direction persistence of daily returns: stocks whose up days come in runs are being chased by trend-following retail, wh | tried 3, accepted 0, best |IC| 0.0068
      notes: Return-direction runs and sign persistence are weak (|IC| <= 0.007); daily direction persistence has no predictive content, prune.
  N144 (explore, parent R, round 15): Euphoria sensitivity: stocks that outperform and attract trading on days of extreme market breadth are the retail favour | tried 3, accepted 0, best |IC| 0.0303
      notes: Euphoria-day relative returns and dollar-volume share are weak or unstable; return correlation with breadth is strong (IC 0.023-0.041) but a 0.80 copy of PRICE_DELAY_GAP120, so the theme is already covered.
  N145 (mutate, parent N74, round 15): Instead of close-to-close crash and limit events, measure intraday closing pressure and liquidity droughts: closes far b | tried 3, accepted 0, best |IC| 0.0336
      notes: Closes far from vwap are strong and stable (late ramp IC 0.030-0.038, late dump 0.019-0.027, good long bp) but crowded into the full LIMITUP_FREQ120 and CRASH_FREQ60 families; dry-up frequency flips in 2021.
  N146 (mutate, parent N43, round 15): Instead of how volatility co-moves with returns, measure the time-scale structure of volatility: whether weekly variance | tried 3, accepted 0, best |IC| 0.0100
      notes: Variance ratios across time scales are weak (|IC| ~0.010), the intraday variance share is a ROC0 structural copy and the monthly version exceeded the look-back; prune.
  N147 (mutate, parent N67, round 15): Instead of the direction of volume changes, measure price breakouts against the previous day's extremes: frequent closes | tried 3, accepted 0, best |IC| 0.0150
      notes: Breakouts against prior-day extremes are weak or unstable; close-above-prior-high has modest IC but is crowded into UPVOL_DAY_FREQ_GAP60 with negative 2020 long bp; prune.
  N148 (crossover, parent N67, round 15): Returns earned on days when trading expands versus days when it contracts: gains on expanding volume are attention-drive | tried 3, accepted 0, best |IC| 0.0408
      notes: Returns on expanding versus contracting volume are very strong (IC 0.033-0.050) but crowded into ROC20 and TREND_QUALITY60 families; open-close based versions are ROC0 copies.
  N149 (crossover, parent N43, round 15): The leverage effect on loud days: in speculative stocks, high-volume up days come with wide ranges (frenzy) while in nor | tried 3, accepted 0, best |IC| 0.0101
      notes: Loud-day range versions are RANGE structural copies and the weekly return/abnormal-volume correlation is weak (0.010); prune.
  N150 (crossover, parent N21, round 15): Returns earned while a stock climbs the pool's liquidity ranking are attention-driven and reverse, while returns earned  | tried 3, accepted 0, best |IC| 0.0405
      notes: Returns while climbing the liquidity ranking are strong (IC 0.034-0.051) but crowded in ROC20 or 0.75-correlated with VOLPEAK_DAY_RET60; illiquid relative returns are short-only.
  N151 (explore, parent R, round 16): Co-skewness: stocks whose returns are high when the market makes large moves of either sign offer lottery-like convexity | tried 3, accepted 0, best |IC| 0.0095
      notes: Co-skewness with squared or absolute market moves is weak at daily and weekly scales (|IC| <= 0.013, decaying to near 0 in 2021); prune.
  N152 (explore, parent R, round 16): Betting against beta and beta instability: high-beta stocks are overpriced by leverage-constrained retail investors, and | tried 3, accepted 0, best |IC| 0.0134
      notes: Beta level and beta shifts are weak (|IC| < 0.01); beta instability has 0.023 in 2019 but decays to 0.006 by 2021; prune.
  N153 (explore, parent R, round 16): Where volume trades inside the daily range: a vwap near the top of the range means most of the day's volume was bought a | tried 3, accepted 0, best |IC| 0.0061
      notes: Where vwap sits inside the daily range is pure noise (|IC| <= 0.012, sign flips); prune.
  N154 (explore, parent R, round 16): Long-horizon price anchoring: intermediate (12-1 month) momentum, the distance from the one-year high and time since tha | tried 3, accepted 0, best |IC| 0.0055
      notes: Long-horizon anchoring (12-1 momentum, distance from the annual high, days since the peak) flips sign every year; prune.
  N155 (mutate, parent N74, round 16): Instead of discrete crash and limit events, measure continuous regime shifts: stocks whose short-term volatility, range  | tried 3, accepted 0, best |IC| 0.0272
      notes: Volatility and range regime ratios have strong stable IC (0.021-0.035) but no long side, and the dollar-volume regime is a 0.82 copy of YOUNG_ATTENTION_PENALTY; short-only theme.
  N156 (mutate, parent N43, round 16): Instead of how volatility co-moves with returns, measure the uncertainty of volatility itself: stocks whose return volat | tried 3, accepted 0, best |IC| 0.0108
      notes: Vol-of-vol, vol persistence and vol skew are weak or unstable (|IC| <= 0.016, fading); prune.
  N157 (mutate, parent N67, round 16): Instead of counting the direction of volume changes, measure the cost basis of recent volume: the capital-gains overhang | tried 3, accepted 0, best |IC| 0.0284
      notes: Capital-gains overhang is strong but 0.75-0.76 correlated with ROC20 and TREND_QUALITY60; the trapped-volume share is noise.
  N158 (crossover, parent N43, round 16): Leverage effect expressed through liquidity: in speculative stocks rising volatility attracts trading (liquidity rank ri | tried 3, accepted 1, best |IC| 0.0176
      notes: Volatility vs liquidity-rank correlation joined (IC 0.007-0.025, weak 2021); weekly impact and down-move versions flip sign.
  N159 (crossover, parent N74, round 16): Big moves split by trading intensity: the net direction of large moves on heavy volume is attention-driven and reverses, | tried 3, accepted 1, best |IC| 0.0279
      notes: Loud intraday collapse frequency joined with stable IC around 0.02 but thin long bp; loud big-move net is a 0.72 copy of LOUD_SURGE_FREQ120 and the quiet version is weak.
  N160 (crossover, parent N74, round 16): Volatility response to extreme events: in normal stocks volatility subsides after a surge, but in speculative stocks sur | tried 3, accepted 1, best |IC| 0.0329
      notes: Crash plus volatility-spike frequency joined (IC 0.020-0.022); post-event volatility ratios are very strong but crowded into the full LIMITUP_FREQ120 and CRASH_FREQ60 families.
  N161 (explore, parent R, round 17): Return seasonality: stocks tend to repeat their relative performance at the same point of the weekly and annual cycle (s | tried 3, accepted 0, best |IC| 0.0067
  N162 (explore, parent R, round 17): Closing-price noise: stocks whose close deviates erratically from the day's vwap are subject to end-of-day marking and t | tried 3, accepted 0, best |IC| 0.0368
  N163 (explore, parent R, round 17): Price path efficiency: stocks whose net move over a month is small relative to the total distance travelled are dominate | tried 3, accepted 0, best |IC| 0.0126
  N164 (explore, parent R, round 17): Timing of the recent high and low: whether a stock's 40-day low came after or before its high tells whether it is in a f | tried 3, accepted 0, best |IC| 0.0212
  N165 (mutate, parent N74, round 17): Instead of rare extreme moves, measure the frequency of small steady gains: stocks that rise often by modest amounts are | tried 3, accepted 2, best |IC| 0.0307
  N166 (mutate, parent N43, round 17): Instead of volatility co-moving with returns, measure the horizon structure of reversal: whether multi-day moves are fol | tried 3, accepted 0, best |IC| 0.0094
  N167 (mutate, parent N67, round 17): Instead of counting volume-direction days, measure whether trading value was concentrated at high or low prices over the | tried 3, accepted 0, best |IC| 0.0307
  N168 (crossover, parent N43, round 17): Leverage effect through market depth: in normal stocks price impact rises after declines (liquidity dries up when prices | tried 3, accepted 0, best |IC| 0.0165
  N169 (crossover, parent N36, round 17): Returns made when price impact is high (thin book) are fragile and reverse, while returns made at low impact (deep book) | tried 3, accepted 2, best |IC| 0.0421
  N170 (crossover, parent N74, round 17): Extreme events judged by the volatility regime in which they occur: a crash in a calm stock is an information shock that | tried 3, accepted 0, best |IC| 0.0278

== Over-used sub-formulas (rejected) ==
  ((high - low) + (0.001 * close))
  ((high - low) / close)
  ((high - low) / vwap)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (dollar_volume < ts_median(dollar_volume, 20))
  (dollar_volume > delay(dollar_volume, 1))
  (dollar_volume > ts_mean(dollar_volume, 20))
  (open / delay(close, 1))
  (ts_mean(dollar_volume, 60) + 1)
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  ts_sum((returns - mkt_ret), 5)

== Ledger: 510 candidates: weak 169, unstable 122, accepted 92, crowded 49, correlated 32, short_only 21, unoriginal 10, too_complex 6, empty 5, repeat 2, invalid 2 ==

== Previous round (17) ==
  [N161] WEEKDAY_SEASON_RET = (((delay(returns, 3) + delay(returns, 8)) + (delay(returns, 13) + delay(returns, 18))) - (4 * ts_mean(returns, 20)))  -> weak (mean |Rank IC| 0.0067 < 0.015); Rank IC [-0.0076, -0.0028, -0.0096]
  [N161] ANNUAL_SEASON_RET10 = delay(ts_sum((returns - mkt_ret), 10), 238)  -> weak (mean |Rank IC| 0.0024 < 0.015); Rank IC [0.0005, 0.0027, 0.004]
  [N161] ANNUAL_SEASON_GAP = (delay(ts_mean((returns - mkt_ret), 10), 238) - delay(ts_mean((returns - mkt_ret), 60), 200))  -> invalid (look-back 260 > 252 days)
  [N162] CLOSE_VWAP_STD60 = -(ts_std(((close / vwap) - 1), 60))  -> crowded (family DV_LEVEL60 already has 4 members (corr -0.69 with LOWER_SHADOW_SUPPORT60)); Rank IC [0.0363, 0.0383, 0.0357]; long bp [0.86, 2.1, 2.43]; turnover 0.003
  [N162] CLOSE_VWAP_ABS_MEAN40 = -(ts_mean(abs(log((close / vwap))), 40))  -> crowded (family DV_LEVEL60 already has 4 members (corr -0.67 with LOWER_SHADOW_SUPPORT60)); Rank IC [0.0344, 0.0343, 0.0388]; long bp [-1.02, 0.99, 2.44]; turnover 0.004
  [N162] CLOSE_VWAP_AUTOCORR60 = -(ts_corr((close / vwap), delay((close / vwap), 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0022, 0.0035, 0.0006]
  [N163] PATH_EFFICIENCY20_MEAN120 = ts_mean((abs(delta(close, 20)) / (ts_sum(abs(delta(close, 1)), 20) + 0.0001)), 120)  -> weak (mean |Rank IC| 0.0077 < 0.015); Rank IC [-0.0069, -0.0049, -0.0112]
  [N163] CHOP_RATIO60 = -((ts_sum(abs(returns), 60) / ((abs(ts_sum(returns, 60)) + ts_std(returns, 60)) + 0.01)))  -> weak (mean |Rank IC| 0.0126 < 0.015); Rank IC [-0.0153, -0.016, -0.0066]
  [N163] SIGNFLIP_FREQ60 = -(ts_mean(((returns * delay(returns, 1)) < 0), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0057, -0.0014, 0.0068]
  [N164] HIGH_LOW_ORDER40 = (ts_argmax(high, 40) - ts_argmin(low, 40))  -> crowded (family TREND_QUALITY60 already has 4 members (corr 0.59 with TREND_QUALITY60)); Rank IC [-0.0273, -0.0156, -0.0206]; long bp [4.22, 0.25, 0.65]; turnover 0.044
  [N164] LOW_AGE_RANK60 = (rank(ts_argmin(low, 60)) - rank(ts_argmax(high, 60)))  -> correlated (rank correlation -0.71 with TREND_QUALITY60); Rank IC [0.0208, 0.0086, 0.0226]; long bp [2.55, -1.91, 1.61]; turnover 0.036
  [N164] LOW_TIME_SHARE120 = ts_mean((low <= ts_min(low, 20)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0014, -0.0096, 0.0042]
  [N165] SMALL_GAIN_FREQ60 = ts_mean(((returns > 0.002) * (returns < 0.02)), 60)  -> accepted; Rank IC [0.0249, 0.0265, 0.0296]; long bp [0.9, 2.65, 3.1]; turnover 0.01
  [N165] SMALL_GAIN_MINUS_LOSS60 = (ts_mean(((returns > 0.002) * (returns < 0.02)), 60) - ts_mean(((returns < -0.002) * (returns > -0.02)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.001, 0.0017, -0.001]
  [N165] SMALL_REL_GAIN_FREQ120 = ts_mean((((returns - mkt_ret) > 0) * ((returns - mkt_ret) < 0.015)), 120)  -> accepted; Rank IC [0.032, 0.0277, 0.0324]; long bp [0.93, 1.88, 2.39]; turnover 0.004
  [N166] TWO_DAY_AUTOCORR120 = -(ts_corr(ts_sum(returns, 2), delay(ts_sum(returns, 2), 2), 120))  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [0.014, 0.0041, 0.007]
  [N166] WEEKLY_REL_AUTOCORR120 = -(ts_corr(ts_mean((returns - mkt_ret), 5), delay(ts_mean((returns - mkt_ret), 5), 5), 120))  -> weak (mean |Rank IC| 0.0094 < 0.015); Rank IC [0.0116, 0.0102, 0.0063]
  [N166] RET_VWAPCHG_CORR60 = -(ts_corr(returns, delay((close / vwap), 1), 60))  -> weak (mean |Rank IC| 0.0074 < 0.015); Rank IC [0.0082, 0.0088, 0.0053]
  [N167] VW_VS_EW_PRICE20 = -((((ts_sum(dollar_volume, 20) / (ts_sum(volume, 20) + 1)) / ts_mean(vwap, 20)) - 1))  -> correlated (rank correlation 0.84 with PV_CORR20); Rank IC [0.0418, 0.0333, 0.017]; long bp [5.97, 6.38, -2.29]; turnover 0.039
  [N167] VOL_PRICE_RANKCOV60 = -(ts_cov(ts_rank(vwap, 60), ts_rank(volume, 60), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0034, 0.0056, -0.0045]
  [N167] HIGHPRICE_VOL_SHARE60 = -((ts_sum(where((vwap > ts_mean(vwap, 60)), volume, 0), 60) / (ts_sum(volume, 60) + 1)))  -> weak (mean |Rank IC| 0.0105 < 0.015); Rank IC [0.0071, 0.0058, 0.0186]
  [N168] RET_IMPACT_CHG_CORR120 = -(ts_corr(ts_sum(returns, 5), delta((ts_mean((high / low), 5) / (ts_mean(dollar_volume, 5) + 1)), 5), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0086, 0.0029, -0.0081]
  [N168] UPDAY_IMPACT_GAP60 = -((ts_mean(where((returns > 0), (abs(returns) / sqrt((dollar_volume + 1))), 0), 60) / (ts_mean(where((returns < 0), (abs(returns) / sqrt((dollar_volume + 1))), 0), 60) + 1e-08)))  -> too_complex (size 32 / depth 9)
  [N168] VOL_DEPTHRANK_CORR120 = -(ts_corr(ts_std(returns, 10), rank((volume / (ts_mean(volume, 120) + 1))), 120))  -> correlated (rank correlation 0.72 with VOL_DVRANK_CORR120); Rank IC [0.0194, 0.0192, 0.0108]; long bp [2.79, 1.62, 2.51]; turnover 0.006
  [N169] THIN_THICK_RET_GAP20 = -((ts_sum(where((ts_rank(sqrt(dollar_volume), 20) < 0.4), (returns - mkt_ret), 0), 20) - ts_sum(where((ts_rank(sqrt(dollar_volume), 20) > 0.6), (returns - mkt_ret), 0), 20)))  -> accepted; Rank IC [-0.0529, -0.0394, -0.034]; long bp [6.42, 4.04, 1.02]; turnover 0.059
  [N169] DEEP_REL_RET60 = (ts_mean(where((volume > ts_quantile(volume, 60, 0.7)), (returns - mkt_ret), 0), 60) / (ts_std(returns, 60) + 0.001))  -> crowded (family TREND_QUALITY60 already has 4 members (corr -0.63 with LOUD_DAY_RET40)); Rank IC [-0.0392, -0.0249, -0.0276]; long bp [4.31, 0.55, 2.81]; turnover 0.024
  [N169] LOWIMPACT_UP_FREQ120 = ts_mean(((returns > mkt_ret) * ((high / low) < ts_median((high / low), 60))), 120)  -> accepted; Rank IC [0.0251, 0.021, 0.0157]; long bp [1.88, 3.07, 3.15]; turnover 0.006
  [N170] CALM_SURGE_FREQ120 = -(ts_mean(((returns > 0.05) * (delay(ts_std(returns, 20), 1) < 0.02)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0028, -0.0013, -0.0036]
  [N170] STORM_CRASH_SHARE120 = (ts_mean(((returns < -0.04) * (delay(ts_std(returns, 20), 1) > 0.035)), 120) - ts_mean(((returns < -0.04) * (delay(ts_std(returns, 20), 1) < 0.02)), 120))  -> crowded (family CRASH_FREQ60 already has 4 members (corr -0.57 with QUIET_CRASH_FREQ120)); Rank IC [-0.0346, -0.0245, -0.0242]; long bp [3.44, 0.9, 0.61]; turnover 0.002
  [N170] EVENT_VOL_DECAY60 = -(ts_corr(abs(delay(returns, 1)), (ts_std(returns, 5) - delay(ts_std(returns, 5), 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0069, 0.0034, -0.0053]

== Your task (round 18) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N74: Downside price-limit and crash events: stocks that often hit the down limit, crash by more than 5%, or touch near the up limit but fail to c | factors: ['-(ts_mean(limit_down, 120))', '-(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60))', '-(ts_mean((returns < -0.05), 60))']
   - 1 x mutate N43: Return-volatility co-movement (leverage effect): in normal stocks volatility rises when prices fall, but in speculative stocks volatility ri | factors: ['-(ts_corr(returns, ((high - low) / vwap), 60))', '-(ts_corr(delay(returns, 1), ((high - low) / vwap), 60))', '-(ts_corr(ts_sum(returns, 5), ts_std(returns, 5), 120))']
   - 1 x mutate N67: Instead of the size of returns on loud days, count the direction of volume expansion: how often volume increases on up days versus down days | factors: ['(ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60))', '-(ts_corr(sign((returns - mkt_ret)), sign(delta(dollar_volume, 1)), 120))', 'ts_mean(((returns > mkt_ret) * (dollar_volume < ts_median(dollar_volume, 20))), 60)']
   - 1 x crossover N36 x N21: [Instead of price-level and volume co-movement, measure market depth: how much the trading ] x [Returns made on high-volume days are attention-driven and reverse, while returns made on q]
   - 1 x crossover N43 x N169: [Return-volatility co-movement (leverage effect): in normal stocks volatility rises when pr] x [Returns made when price impact is high (thin book) are fragile and reverse, while returns ]
   - 1 x crossover N67 x N169: [Instead of the size of returns on loud days, count the direction of volume expansion: how ] x [Returns made when price impact is high (thin book) are fragile and reverse, while returns ]
   - explore: a new mechanism that no family in the library covers (parent "R").
   - mutate (orthogonal): read the given node's hypothesis and factors, then propose a DIFFERENT market mechanism
     that uses different fields or a different time scale, so that its factors are unlikely to correlate with the
     parent's. Do not re-parameterise the parent.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Look at the family table: full families are closed; under-represented themes (for example volume-price
   interaction, intraday structure open/high/low/close, liquidity, volatility regimes, gaps, trend quality,
   cross-sectional relative strength) are where new factors can still join.
3. For every factor, "mechanism" must say in one sentence how the formula tests the hypothesis and why the
   top-ranked stocks should outperform.

Reply with a single JSON object and nothing else:
{
  "notes": [{"node": "N3", "note": "..."}],
  "expansions": [
    {"op": "explore|mutate|crossover", "parent": "R or node id", "second_parent": "node id for crossover, else empty",
      "hypothesis": "one or two sentences", "reason": "why it should predict returns",
      "factors": [{"name": "UPPER_CASE", "expression": "...", "mechanism": "..."}]}
  ]
}
