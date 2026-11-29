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

== Library: 139 factors in 73 families (family size, representative, stats) ==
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
  [4 FULL] WEEKLY_MKT_CORR120 = -(ts_corr(ts_sum(returns, 5), ts_sum(mkt_ret, 5), 120)) | Rank IC [-0.0307, -0.0196, -0.0234] | long bp [4.31, 0.97, 5.47] | turnover 0.003
        also: PRICE_DELAY_GAP120, LOW_BREADTH_UP_FREQ120, VOL_COMMONALITY120
  [4 FULL] UPVOL_DAY_FREQ_GAP60 = (ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60)) | Rank IC [-0.0235, -0.0225, -0.021] | long bp [2.94, 1.63, 1.64] | turnover 0.013
        also: UPDAY_RANKGAIN_GAP60, UP_RANGE_EXPAND_GAP60, DOWN_UP_DV_RATIO60
  [4 FULL] CRASH_FREQ60 = -(ts_mean((returns < -0.05), 60)) | Rank IC [0.0265, 0.0269, 0.0269] | long bp [1.75, -1.8, 2.85] | turnover 0.008
        also: LOUD_CRASH_FREQ120, QUIET_CRASH_FREQ120, CRASH_REBOUND_FREQ120
  [4 FULL] GAP_TRAP_FREQ120 = -(ts_mean(((open > (1.03 * delay(close, 1))) * (close < open)), 120)) | Rank IC [0.0221, 0.0217, 0.0123] | long bp [4.06, 3.41, nan] | turnover 0.008
        also: BIG_GAP_FREQ120, GAPDOWN_FILL_FREQ120, VOLRISE_GAPUP_FREQ120
  [3] PV_RANKCORR40 = -(ts_corr(rank(close), rank(dollar_volume), 40)) | Rank IC [0.0209, 0.0181, 0.014] | long bp [3.63, 3.83, -0.41] | turnover 0.013
        also: IDIO_TREND_DVRANK_CORR60, DEPTH_PRICE_RANKCORR60
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] PV_CORR20 = -(ts_corr(close, log((volume + 1)), 20)) | Rank IC [0.0291, 0.0247, 0.0102] | long bp [6.07, 6.36, -3.8] | turnover 0.037
        also: VOL_AUTOCORR20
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
  [2] ABDV_RELRET_RANKCORR60 = -(ts_corr(rank((returns - mkt_ret)), rank((dollar_volume / (ts_mean(dollar_volume, 20) + 1))), 60)) | Rank IC [0.0272, 0.0138, 0.0187] | long bp [2.28, 0.23, 1.26] | turnover 0.027
        also: RELRET_IMPACT_CORR60
  [2] RANGE_MKTABS_CORR60 = -(ts_corr(((high - low) / close), abs(index_ret), 60)) | Rank IC [-0.0318, -0.0119, -0.0126] | long bp [3.04, -0.84, 3.58] | turnover 0.019
        also: ABSRET_BREADTH_EXTREME_CORR60
  [2] OPEN_ABOVE_VWAP_FREQ60 = ts_mean((open > vwap), 60) | Rank IC [0.0164, 0.0139, 0.0181] | long bp [1.98, 0.93, 2.56] | turnover 0.016
        also: OPEN_PUSH_ASYM60
  [2] LOUD_QUIET_RET_GAP10 = (ts_sum(where((dollar_volume > ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 10) - ts_sum(where((dollar_volume < ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 10)) | Rank IC [-0.0444, -0.0326, -0.0296] | long bp [4.45, 4.06, 1.11] | turnover 0.126
        also: THIN_THICK_RET_GAP20
  [2] THIN_SPIKE_FREQ120 = -(ts_mean(((high > (1.07 * delay(close, 1))) * (dollar_volume < ts_mean(dollar_volume, 20))), 120)) | Rank IC [0.0274, 0.0227, 0.0172] | long bp [nan, nan, nan] | turnover 0.006
        also: QUIET_LIMITUP_FREQ120
  [2] NARROW_DAY_VOL_SHARE60 = (ts_sum(where(((high / low) < ts_median((high / low), 20)), volume, 0), 60) / (ts_sum(volume, 60) + 1)) | Rank IC [0.0334, 0.0287, 0.0208] | long bp [4.17, 1.97, 1.72] | turnover 0.016
        also: LOUD_DEPTH_SHARE60
  [2] LOUD_UP_VOLRISE_FREQ120 = -(ts_mean((((returns > mkt_ret) * (volume > (1.5 * ts_mean(volume, 20)))) * (ts_std(returns, 5) > ts_std(returns, 20))), 120)) | Rank IC [0.034, 0.0184, 0.0185] | long bp [4.63, -0.36, 3.34] | turnover 0.006
        also: LOUD_DEEP_GAIN_FREQ120
  [2] THIN_INTRADAY_PLUNGE_FREQ120 = -(ts_mean(((low < (0.94 * delay(close, 1))) * (dollar_volume < ts_median(dollar_volume, 60))), 120)) | Rank IC [0.0241, 0.0144, 0.0143] | long bp [0.83, 0.85, nan] | turnover 0.006
        also: QUIET_WEEKLY_DECLINE_FREQ120
  [2] LOUD_GAPDOWN_FREQ120 = -(ts_mean(((open < (0.97 * delay(close, 1))) * (volume > (1.5 * ts_mean(volume, 20)))), 120)) | Rank IC [0.0266, 0.0305, 0.0196] | long bp [5.58, 4.59, nan] | turnover 0.008
        also: LOUD_GAPDOWN_BUYBACK_FREQ120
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
  [1] BROKEN_BOARD_FREQ60 = -(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60)) | Rank IC [0.0353, 0.0327, 0.0309] | long bp [13.99, 5.87, 3.99] | turnover 0.011
  [1] LIMITDOWN_FREQ120 = -(ts_mean(limit_down, 120)) | Rank IC [0.0211, 0.0208, 0.0134] | long bp [nan, 2.09, nan] | turnover 0.007
  [1] RELRET_AUTOCORR60 = -(ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 60)) | Rank IC [0.0218, 0.0119, 0.013] | long bp [3.1, 0.04, 1.28] | turnover 0.026
  [1] LOUD_FADE_FREQ120 = -(ts_mean((((high - close) > (0.05 * delay(close, 1))) * (dollar_volume > (2 * ts_mean(dollar_volume, 20)))), 120)) | Rank IC [0.0304, 0.0334, 0.0231] | long bp [3.8, 3.63, 1.46] | turnover 0.007
  [1] DEEP_DD_FREQ250 = -(ts_mean((close < (0.7 * ts_max(close, 60))), 190)) | Rank IC [0.024, 0.0268, 0.0248] | long bp [0.67, nan, -3.83] | turnover 0.001
  [1] LOUD_GAIN_REVERSAL_FREQ120 = ts_mean((delay(((returns > mkt_ret) * (dollar_volume > (1.5 * ts_mean(dollar_volume, 20)))), 1) * (returns < mkt_ret)), 120) | Rank IC [-0.0224, -0.0187, -0.0098] | long bp [2.84, 3.06, 0.07] | turnover 0.009
  [1] CHURN_DAY_FREQ120 = -(ts_mean(((high > (1.06 * low)) * (abs(returns) < 0.01)), 120)) | Rank IC [0.027, 0.0177, 0.024] | long bp [2.0, 0.42, 0.72] | turnover 0.005
  [1] WEEKLY_QUIET_RALLY_FREQ120 = ts_mean(((ts_sum(returns, 5) > 0) * (ts_sum(dollar_volume, 5) < delay(ts_sum(dollar_volume, 5), 5))), 120) | Rank IC [0.0194, 0.0199, 0.0078] | long bp [1.95, 9.09, -0.37] | turnover 0.005
  [1] WEEK_RANGE_EFFICIENCY60 = -(ts_mean(((ts_max(high, 5) - ts_min(low, 5)) / (ts_sum((high - low), 5) + 0.0001)), 60)) | Rank IC [0.0178, 0.0164, 0.011] | long bp [0.82, 3.15, -1.57] | turnover 0.006
  [1] DIP_RECOVER_FREQ120 = ts_mean(((low < (0.95 * delay(close, 1))) * (close > delay(close, 1))), 120) | Rank IC [-0.0276, -0.0251, -0.0222] | long bp [nan, nan, nan] | turnover 0.007
  [1] DV_NEWHIGH_FREQ120 = -(ts_mean((dollar_volume > ts_max(delay(dollar_volume, 1), 20)), 120)) | Rank IC [0.0281, 0.0157, 0.0173] | long bp [4.79, 1.28, 1.38] | turnover 0.01
  [1] CRASH_VOLSPIKE_FREQ120 = -(ts_mean(((returns < -0.03) * (ts_std(returns, 5) > (1.5 * ts_std(returns, 60)))), 120)) | Rank IC [0.0212, 0.0218, 0.0202] | long bp [3.52, 0.95, 3.04] | turnover 0.007
  [1] LOUD_INTRADAY_COLLAPSE_FREQ120 = -(ts_mean(((close < (0.95 * open)) * (dollar_volume > (1.5 * ts_mean(dollar_volume, 20)))), 120)) | Rank IC [0.0183, 0.0212, 0.0197] | long bp [1.39, 1.75, 0.14] | turnover 0.007
  [1] VOL_DVRANK_CORR120 = -(ts_corr(ts_std(returns, 5), rank(dollar_volume), 120)) | Rank IC [0.0205, 0.0251, 0.0072] | long bp [4.02, 3.54, 0.61] | turnover 0.008
  [1] SMALL_GAIN_FREQ60 = ts_mean(((returns > 0.002) * (returns < 0.02)), 60) | Rank IC [0.0249, 0.0265, 0.0296] | long bp [0.9, 2.65, 3.1] | turnover 0.01
  [1] LOWIMPACT_UP_FREQ120 = ts_mean(((returns > mkt_ret) * ((high / low) < ts_median((high / low), 60))), 120) | Rank IC [0.0251, 0.021, 0.0157] | long bp [1.88, 3.07, 3.15] | turnover 0.006
  [1] WEEKLY_SMALL_GAIN_FREQ120 = ts_mean(((ts_sum(returns, 5) > 0.005) * (ts_sum(returns, 5) < 0.04)), 120) | Rank IC [0.0253, 0.0172, 0.0303] | long bp [-0.47, 0.67, 3.23] | turnover 0.003
  [1] BEST_DAY_AGE60 = ts_argmax(returns, 60) | Rank IC [-0.0243, -0.0123, -0.0129] | long bp [1.31, -1.7, 0.87] | turnover 0.064
  [1] WORSTDAY_DEPTH_CORR120 = -(ts_corr(ts_min(returns, 5), ts_rank((ts_mean(dollar_volume, 5) / (ts_mean((high / low), 5) - 0.999)), 60), 120)) | Rank IC [-0.0175, -0.0161, -0.014] | long bp [2.65, 4.06, 5.06] | turnover 0.003
  [1] PRICE_RANK_STABILITY120 = -(ts_std(rank(close), 120)) | Rank IC [0.0276, 0.0186, 0.017] | long bp [1.24, 1.37, -2.44] | turnover 0.001
  [1] VWAP_LOCATION_STD60 = -(ts_std((((vwap / low) - 1) / ((high / low) - 0.999)), 60)) | Rank IC [0.0182, 0.018, 0.0215] | long bp [1.1, 0.95, 2.14] | turnover 0.011
  [1] COMOVE_SURGE20_120 = -((ts_corr(returns, index_ret, 20) - ts_corr(returns, index_ret, 120))) | Rank IC [-0.0379, -0.0213, -0.013] | long bp [5.51, 0.88, 2.52] | turnover 0.054
  [1] LOUD_WEEKLY_CRASH_FREQ120 = -(ts_mean(((ts_sum(returns, 5) < -0.1) * (ts_mean(volume, 5) > (1.5 * ts_mean(volume, 60)))), 120)) | Rank IC [0.0206, 0.0203, 0.0165] | long bp [nan, 5.58, nan] | turnover 0.006
  [1] GAPUP_FILL_FREQ120 = -(ts_mean(((open > (1.02 * delay(close, 1))) * (low < delay(close, 1))), 120)) | Rank IC [0.0226, 0.0162, 0.0183] | long bp [1.3, 1.24, 0.89] | turnover 0.006
  [1] CRASH_SUPPORT_FREQ120 = ts_mean(((returns < -0.05) * (close > (1.03 * low))), 120) | Rank IC [-0.018, -0.0181, -0.0169] | long bp [nan, nan, nan] | turnover 0.007
  [1] QUIET_CLOSE_ABOVE_VWAP_FREQ120 = ts_mean(((close > vwap) * (dollar_volume < ts_median(dollar_volume, 60))), 120) | Rank IC [0.012, 0.0086, 0.0255] | long bp [-0.52, -1.79, 2.91] | turnover 0.003
  [1] LOUD_CLOSE_BELOW_VWAP_FREQ120 = -(ts_mean(((close < vwap) * (dollar_volume > (1.5 * ts_mean(dollar_volume, 20)))), 120)) | Rank IC [0.0155, 0.0187, 0.0117] | long bp [0.81, 2.0, 1.04] | turnover 0.008

== Hypothesis tree (most recent 40 nodes) ==
  N191 (explore, parent R, round 20): Where the close sits inside the daily range, measured persistently, reveals end-of-day order imbalance: stocks that rout | tried 3, accepted 0, best |IC| 0.0138
      notes: Close location within the daily range is weak or unstable (|IC| <= 0.014, sign flips in the mean version); prune.
  N192 (explore, parent R, round 20): Opening gaps that jump entirely beyond the previous day's range signal overnight overreaction by retail order flow; stoc | tried 3, accepted 0, best |IC| 0.0134
      notes: Gaps beyond the prior day's range are weak (|IC| 0.007-0.013); gap-through netting does not help; prune.
  N193 (explore, parent R, round 20): Inside days (range contained within the prior day's range) mark orderly consolidation and balanced supply and demand, wh | tried 3, accepted 0, best |IC| 0.0144
      notes: Inside/outside day frequencies are pure noise (IC ~0) and higher-low frequency is just below threshold (0.014); prune.
  N194 (explore, parent R, round 20): Nominal share price matters to retail investors in China: low-priced stocks attract lottery-seeking buyers who overpay,  | tried 3, accepted 1, best |IC| 0.0211
      notes: Price level itself is unstable, but PRICE_RANK_STABILITY120 joined (IC 0.017-0.028) with a negative 2021 long side; do not expand further.
  N195 (mutate, parent N74, round 20): Instead of single extreme events, measure return streaks: long runs of consecutive down or up days reveal persistent ord | tried 3, accepted 0, best |IC| 0.0063
      notes: Return streaks (win/lose runs, continuation gap) are noise (|IC| <= 0.007); prune.
  N196 (mutate, parent N43, round 20): Instead of how volatility co-moves with returns, compare volatility measured at different sampling points: close-to-clos | tried 3, accepted 0, best |IC| 0.0099
      notes: Volatility measured at different sampling points (close-close vs range, vwap, overnight share) is weak (|IC| <= 0.010); prune.
  N197 (mutate, parent N67, round 20): Instead of counting volume-direction days, measure where within the day's range the volume was traded and whether volume | tried 3, accepted 0, best |IC| 0.0106
      notes: Where in the range volume traded and volume-rank lead are weak (<0.011) and rally volume dry-up flips sign; prune.
  N198 (crossover, parent N43, round 20): The leverage effect differs by trading intensity: loud-day returns that are followed by rising volatility indicate specu | tried 3, accepted 0, best |IC| 0.0139
      notes: Loud-day returns followed by volatility changes are just below threshold (0.013-0.014) and quiet version flips sign; prune.
  N199 (crossover, parent N74, round 20): Price-limit and gap events mean different things depending on volume: a limit-up sealed on low volume shows conviction w | tried 3, accepted 2, best |IC| 0.0256
      notes: Volume-conditioned limit and gap events work: QUIET_LIMITUP_FREQ120 and LOUD_GAPDOWN_FREQ120 joined; loud limit-down is just below threshold.
  N200 (crossover, parent N169, round 20): Price impact per unit of relative volume, split by return direction, shows whether up or down moves happen on thin books | tried 3, accepted 1, best |IC| 0.0259
      notes: RELRET_IMPACT_CORR60 joined (IC -0.017 to -0.036, weak 2020 long side); up-impact per volume is a -0.73 copy of LOWER_SHADOW_SUPPORT60; quiet-wide returns are noise.
  N201 (explore, parent R, round 21): Anchoring on the 52-week high and low: investors use the yearly extreme as a reference point, so a stock's distance from | tried 3, accepted 0, best |IC| 0.0247
      notes: 52-week anchoring fails: proximity to the yearly high and its age flip sign, and distance from the yearly low has IC -0.013 to -0.031 but a negative 2020 long side (short-only); prune.
  N202 (explore, parent R, round 21): Range compression: when daily ranges shrink relative to their long-run norm and highs and lows converge, supply and dema | tried 3, accepted 0, best |IC| 0.0340
      notes: Range compression has strong IC (0.03-0.04) but is short-only (negative 2020/2021 long bp); the narrowest-range age is weak; the signal sits in the short leg, so prune.
  N203 (explore, parent R, round 21): Where the volume-weighted price sits inside the daily range reveals whether the bulk of the day's trading happened at th | tried 3, accepted 1, best |IC| 0.0192
      notes: VWAP location stability joined (IC 0.018-0.022, positive long bp all years); the mean location flips sign and the vwap-mid gap is just below threshold; do not expand further.
  N204 (explore, parent R, round 21): Alignment of the price peak and the volume peak: when the highest close of a window coincides with the heaviest trading  | tried 3, accepted 0, best |IC| 0.0078
      notes: Alignment of price and volume peaks is noise (|IC| <= 0.011, sign flips); prune.
  N205 (mutate, parent N74, round 21): Instead of single-day extreme events, measure how a stock behaves after multi-day declines: declines that end with dryin | tried 3, accepted 0, best |IC| 0.0128
      notes: Behaviour after multi-day declines is weak or unstable (selling exhaustion 0.013, post-drop drift and orderly decline flip sign); prune.
  N206 (mutate, parent N43, round 21): Instead of how volatility co-moves with returns, measure the dynamics of volatility itself: its trend, its own volatilit | tried 3, accepted 0, best |IC| 0.0219
      notes: Volatility dynamics (trend, vol of vol) are just below threshold (0.013); the semivariance ratio is a 0.88 copy of SKEW60; prune.
  N207 (mutate, parent N67, round 21): Instead of counting volume direction against the stock's own returns, measure how trading activity responds to market-wi | tried 3, accepted 0, best |IC| 0.0136
      notes: Responses of trading activity to market-wide moves are weak or unstable (breadth and idio-variance correlations flip sign); prune.
  N208 (crossover, parent N169, round 21): Changes in market depth (traded value per unit of range) that accompany relative returns show whether moves are supporte | tried 3, accepted 1, best |IC| 0.0158
      notes: DEPTH_PRICE_RANKCORR60 joined (IC -0.010 to -0.019, weak 2021 long side); depth-change vs relative return is noise and the thin-gain reversal was too deep.
  N209 (crossover, parent N43, round 21): The leverage effect expressed through depth on down versus up days: in normal stocks the book stays deep on declines (bu | tried 3, accepted 0, best |IC| 0.0000
      notes: Depth-based leverage effect could not be tested: all three versions exceeded size or depth limits; any retry must use a shallow rank-based depth proxy.
  N210 (crossover, parent N36, round 21): Quiet days with abnormally wide ranges (thin book) and loud days made on deep books carry opposite information: thin wid | tried 3, accepted 2, best |IC| 0.0268
      notes: Productive: LOUD_DEEP_GAIN_FREQ120 and LOUD_DEPTH_SHARE60 joined (positive long bp all years); thin-wide-day frequency was too deep.
  N211 (explore, parent R, round 22): Returns have memory at horizons beyond a month: the return from 1 to 6 months ago reverses in a retail market, the same  | tried 3, accepted 0, best |IC| 0.0054
      notes: Long-horizon return memory (seasonal month, skip-month momentum, weekly autocorr) is unstable or weak (|IC| <= 0.014, sign flips); prune.
  N212 (explore, parent R, round 22): Rejection at highs reveals overhead supply: stocks that frequently break above their recent high only to close down, or  | tried 3, accepted 0, best |IC| 0.0325
      notes: Upper-shadow frequency is strong (IC 0.031-0.036) but crowded into the full LIMITUP_FREQ120 family; failed and held breakouts flip sign; prune.
  N213 (explore, parent R, round 22): Systematic exposure is mispriced: high-beta stocks are bid up by leverage-constrained and lottery-seeking investors, sto | tried 3, accepted 1, best |IC| 0.0241
      notes: COMOVE_SURGE20_120 joined (IC -0.013 to -0.038, positive long bp all years); beta covariance is weak and down-market relative return flips sign; theme covered.
  N214 (explore, parent R, round 22): How opening gaps are filled reveals the quality of overnight order flow: gap-ups that trade back below the prior close s | tried 3, accepted 3, best |IC| 0.0305
      notes: Very productive: GAPUP_FILL, GAPDOWN_FILL and BIG_GAP frequencies all joined (IC 0.016-0.034); gap theme now has a 3-member family, expand only with different conditioning.
  N215 (mutate, parent N74, round 22): Instead of extreme price events, measure extreme trading neglect: stocks that often fall into deep volume dry-ups are ig | tried 3, accepted 0, best |IC| 0.0171
      notes: Volume dry-up frequencies flip sign; volume floor stability is a 0.70 copy of VOL_BLOWOUT_FREQ120; prune.
  N216 (mutate, parent N43, round 22): Instead of how volatility co-moves with returns, measure the path structure of prices: the variance ratio and path effic | tried 3, accepted 0, best |IC| 0.0101
      notes: Path structure (variance ratio, path efficiency, vwap roughness) is weak or unstable (|IC| <= 0.010); prune.
  N217 (mutate, parent N67, round 22): Instead of counting the direction of daily volume changes, compare the slow trends of price and volume: prices rising wh | tried 3, accepted 0, best |IC| 0.0137
      notes: Slow price-volume trend divergence and attention regimes are just below threshold (0.012-0.014) or flip sign; prune.
  N218 (crossover, parent N74, round 22): Extreme moves at the weekly scale mean different things by volume: loud weekly crashes are capitulation by attention-dri | tried 3, accepted 2, best |IC| 0.0289
      notes: LOUD_WEEKLY_CRASH_FREQ120 and QUIET_WEEKLY_DECLINE_FREQ120 joined; loud weekly surge is strong but crowded into the LIMITUP family; theme near saturation.
  N219 (crossover, parent N43, round 22): The leverage effect seen through a shallow cross-sectional thinness rank (range rank minus traded-value rank): in normal | tried 3, accepted 0, best |IC| 0.0073
      notes: The shallow thinness rank (range rank minus value rank) carries no signal in any form (|IC| <= 0.010); prune the thinness-rank proxy.
  N220 (crossover, parent N67, round 22): Count the direction of days on deep versus thin books: relative gains made on days when the stock is cross-sectionally d | tried 3, accepted 0, best |IC| 0.0221
      notes: Deep-vs-thin direction counts are noise or flip sign; thin surge frequency has IC 0.017-0.028 but is short-only; prune.
  N221 (explore, parent R, round 23): The shape of the return distribution's tails, separate from its volatility and skew, matters: fat-tailed stocks whose ri | tried 3, accepted 0, best |IC| 0.0084
  N222 (explore, parent R, round 23): Where the close settles relative to the day's vwap on heavy versus light trading days reveals who controls the order boo | tried 3, accepted 2, best |IC| 0.0154
  N223 (explore, parent R, round 23): New 20-day highs and lows mean different things by volume: new highs made on light volume reflect supply exhaustion and  | tried 3, accepted 0, best |IC| 0.0042
  N224 (explore, parent R, round 23): End-of-day price marking: stocks whose close deviates erratically from the day's vwap, and whose closing deviations are  | tried 3, accepted 0, best |IC| 0.0368
  N225 (mutate, parent N74, round 23): Instead of extreme price events, look at extreme volume events and what follows them: volume blowouts that collapse the  | tried 3, accepted 0, best |IC| 0.0119
  N226 (mutate, parent N214, round 23): Instead of the size of the overnight gap, look at whether the opening price becomes the day's extreme: opening at the hi | tried 3, accepted 0, best |IC| 0.0038
  N227 (mutate, parent N43, round 23): Instead of contemporaneous return-volatility co-movement, measure what volatility predicts next: in speculative stocks p | tried 3, accepted 0, best |IC| 0.0141
  N228 (crossover, parent N74, round 23): Crash events reveal more when combined with liquidity: crashes on cross-sectionally illiquid books are liquidity damage  | tried 3, accepted 1, best |IC| 0.0217
  N229 (crossover, parent N214, round 23): Opening gaps on thin books are fragile while gaps absorbed by heavy trading are informative: gap-ups on light traded val | tried 3, accepted 1, best |IC| 0.0322
  N230 (crossover, parent N214, round 23): Gaps and volatility interact: in speculative stocks up-gaps arrive with expanding intraday ranges and in rising-volatili | tried 3, accepted 1, best |IC| 0.0220

== Over-used sub-formulas (rejected) ==
  ((high - low) + (0.001 * close))
  ((high - low) / close)
  ((high - low) / vwap)
  ((high / low) - 0.999)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (dollar_volume < ts_median(dollar_volume, 20))
  (dollar_volume > delay(dollar_volume, 1))
  (log(open) - log(delay(close, 1)))
  (open / delay(close, 1))
  (ts_mean(dollar_volume, 60) + 1)
  log((close / open))
  log((dollar_volume + 1))
  log((volume + 1))
  log(delay(close, 1))

== Ledger: 690 candidates: weak 232, unstable 176, accepted 119, crowded 56, correlated 45, short_only 28, too_complex 13, unoriginal 10, empty 6, repeat 3, invalid 2 ==

== Previous round (23) ==
  [N221] TAIL_WIDTH_RATIO120 = ((ts_quantile(returns, 120, 0.9) - ts_quantile(returns, 120, 0.1)) / (ts_std(returns, 120) + 0.0001))  -> weak (mean |Rank IC| 0.0023 < 0.015); Rank IC [0.0034, 0.0028, 0.0006]
  [N221] MAD_STD_RATIO60 = (ts_mean(abs(returns), 60) / (ts_std(returns, 60) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0021, -0.0019, -0.0002]
  [N221] IQR_TO_RANGE120 = ((ts_quantile(returns, 120, 0.75) - ts_quantile(returns, 120, 0.25)) / ((ts_max(returns, 120) - ts_min(returns, 120)) + 0.0001))  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [-0.0137, -0.0054, -0.006]
  [N222] LOUD_CLOSE_BELOW_VWAP_FREQ120 = -(ts_mean(((close < vwap) * (dollar_volume > (1.5 * ts_mean(dollar_volume, 20)))), 120))  -> accepted; Rank IC [0.0155, 0.0187, 0.0117]; long bp [0.81, 2.0, 1.04]; turnover 0.008
  [N222] QUIET_CLOSE_ABOVE_VWAP_FREQ120 = ts_mean(((close > vwap) * (dollar_volume < ts_median(dollar_volume, 60))), 120)  -> accepted; Rank IC [0.012, 0.0086, 0.0255]; long bp [-0.52, -1.79, 2.91]; turnover 0.003
  [N222] LOUD_CLOSE_VWAP_GAP120 = (ts_sum(where((dollar_volume > (1.5 * ts_mean(dollar_volume, 20))), ((close / vwap) - 1), 0), 120) / (ts_sum((dollar_volume > (1.5 * ts_mean(dollar_volume, 20))), 120) + 1))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [-0.0207, -0.0051, -0.0178]
  [N223] QUIET_NEWHIGH_FREQ120 = ts_mean(((close >= ts_max(close, 20)) * (dollar_volume < ts_mean(dollar_volume, 20))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0066, 0.0103, -0.0044]
  [N223] LOUD_NEWLOW_FREQ120 = -(ts_mean(((close <= ts_min(close, 20)) * (dollar_volume > (1.5 * ts_mean(dollar_volume, 20)))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.003, 0.0044, 0.0024]
  [N223] QUIET_NEWLOW_FREQ120 = ts_mean(((close <= ts_min(close, 20)) * (dollar_volume < ts_mean(dollar_volume, 20))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0048, -0.0122, 0.0057]
  [N224] CLOSE_VWAP_DISPERSION60 = -(ts_std(((close / vwap) - 1), 60))  -> repeat (already tested in an earlier round); Rank IC [0.0363, 0.0383, 0.0357]; long bp [0.86, 2.1, 2.43]; turnover 0.003
  [N224] CLOSE_MARK_GIVEBACK60 = -(ts_corr(delay(((close / vwap) - 1), 1), ((vwap / delay(close, 1)) - 1), 60))  -> weak (mean |Rank IC| 0.0093 < 0.015); Rank IC [0.011, 0.0105, 0.0064]
  [N224] CLOSE_VWAP_PERSIST60 = ts_corr(((close / vwap) - 1), delay(((close / vwap) - 1), 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0022, -0.0035, -0.0006]
  [N225] PUMP_COLLAPSE_FREQ120 = -(ts_mean(((delay(dollar_volume, 1) > (3 * ts_mean(dollar_volume, 60))) * (dollar_volume < (0.6 * delay(dollar_volume, 1)))), 120))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [0.0148, 0.0152, 0.0057]
  [N225] ABSORPTION_DAY_FREQ120 = ts_mean(((volume > (2 * ts_mean(volume, 20))) * (abs(returns) < 0.01)), 120)  -> weak (mean |Rank IC| 0.0050 < 0.015); Rank IC [-0.0081, -0.0057, -0.0013]
  [N225] POST_SPIKE_DRIFT120 = ts_sum(where((delay(volume, 1) > (2 * ts_mean(volume, 20))), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0008, 0.0058, -0.0062]
  [N226] OPEN_AT_HIGH_FREQ120 = -(ts_mean((open >= (0.998 * high)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0009, 0.0033, -0.0112]
  [N226] OPEN_AT_LOW_FREQ120 = ts_mean((open <= (1.002 * low)), 120)  -> weak (mean |Rank IC| 0.0038 < 0.015); Rank IC [0.0046, 0.0026, 0.0043]
  [N226] OPEN_RANGE_LOCATION60 = -(ts_mean(((open - low) / ((high - low) + (0.01 * open))), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.004, 0.0031, 0.0087]
  [N227] LAGVOL_DV_CORR120 = -(ts_corr(delay(ts_std(returns, 5), 5), (ts_mean(dollar_volume, 5) / (ts_mean(dollar_volume, 60) + 1)), 120))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0166, 0.0123, 0.0133]
  [N227] VOL_FEEDBACK120 = -(ts_corr(delay(ts_std(returns, 5), 5), ts_sum(returns, 5), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0005, 0.0073, 0.0078]
  [N227] LAGRANGE_RELRET_CORR60 = -(ts_corr(delay((high / low), 1), (returns - mkt_ret), 60))  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC [0.0117, 0.002, 0.0076]
  [N228] ILLIQ_CRASH_FREQ120 = -(ts_mean(((returns < -0.04) * (rank(dollar_volume) < 0.3)), 120))  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC [0.0075, 0.0133, 0.0145]
  [N228] DRY_FOLLOWTHROUGH_FREQ120 = -(ts_mean(((delay((returns < -0.05), 1) * (returns < 0)) * (volume < delay(volume, 1))), 120))  -> crowded (family CRASH_FREQ60 already has 4 members (corr 0.59 with LOUD_CRASH_FREQ120)); Rank IC [0.0212, 0.0247, 0.0191]; long bp [-0.05, 3.93, 0.25]; turnover 0.006
  [N228] CRASH_SUPPORT_FREQ120 = ts_mean(((returns < -0.05) * (close > (1.03 * low))), 120)  -> accepted; Rank IC [-0.018, -0.0181, -0.0169]; long bp [nan, nan, nan]; turnover 0.007
  [N229] THIN_GAPUP_FREQ120 = -(ts_mean(((open > (1.02 * delay(close, 1))) * (dollar_volume < ts_median(dollar_volume, 60))), 120))  -> weak (mean |Rank IC| 0.0113 < 0.015); Rank IC [0.0164, 0.0084, 0.009]
  [N229] LOUD_GAPDOWN_BUYBACK_FREQ120 = ts_mean((((open < (0.98 * delay(close, 1))) * (close > open)) * (volume > (1.5 * ts_mean(volume, 20)))), 120)  -> accepted; Rank IC [-0.0306, -0.0297, -0.0199]; long bp [nan, 4.62, nan]; turnover 0.008
  [N229] WIDE_GAP_FREQ120 = -(ts_mean(((abs((open - delay(close, 1))) > (0.02 * delay(close, 1))) * (high > (1.06 * low))), 120))  -> correlated (rank correlation 0.76 with BIG_GAP_FREQ120); Rank IC [0.0342, 0.033, 0.0293]; long bp [2.37, 1.82, 2.56]; turnover 0.003
  [N230] GAP_RANGE_CORR60 = -(ts_corr(((open - delay(close, 1)) / delay(close, 1)), (high / low), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0043, -0.0006, -0.001]
  [N230] LAGVOL_GAP_CORR120 = -(ts_corr(delay(ts_std(returns, 5), 1), ((open - delay(close, 1)) / delay(close, 1)), 120))  -> weak (mean |Rank IC| 0.0035 < 0.015); Rank IC [-0.0022, -0.0058, -0.0024]
  [N230] VOLRISE_GAPUP_FREQ120 = -(ts_mean(((open > (1.02 * delay(close, 1))) * (ts_std(returns, 5) > ts_std(returns, 20))), 120))  -> accepted; Rank IC [0.0251, 0.0201, 0.0207]; long bp [1.49, 1.09, 1.34]; turnover 0.005

== Your task (round 24) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N74: Downside price-limit and crash events: stocks that often hit the down limit, crash by more than 5%, or touch near the up limit but fail to c | factors: ['-(ts_mean(limit_down, 120))', '-(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60))', '-(ts_mean((returns < -0.05), 60))']
   - 1 x mutate N214: How opening gaps are filled reveals the quality of overnight order flow: gap-ups that trade back below the prior close show retail overnight | factors: ['-(ts_mean(((open > (1.02 * delay(close, 1))) * (low < delay(close, 1))), 120))', 'ts_mean(((open < (0.98 * delay(close, 1))) * (high > delay(close, 1))), 120)', '-(ts_mean((abs((open - delay(close, 1))) > (0.03 * delay(close, 1))), 120))']
   - 1 x mutate N43: Return-volatility co-movement (leverage effect): in normal stocks volatility rises when prices fall, but in speculative stocks volatility ri | factors: ['-(ts_corr(returns, ((high - low) / vwap), 60))', '-(ts_corr(delay(returns, 1), ((high - low) / vwap), 60))', '-(ts_corr(ts_sum(returns, 5), ts_std(returns, 5), 120))']
   - 1 x crossover N74 x N169: [Downside price-limit and crash events: stocks that often hit the down limit, crash by more] x [Returns made when price impact is high (thin book) are fragile and reverse, while returns ]
   - 1 x crossover N214 x N67: [How opening gaps are filled reveals the quality of overnight order flow: gap-ups that trad] x [Instead of the size of returns on loud days, count the direction of volume expansion: how ]
   - 1 x crossover N214 x N43: [How opening gaps are filled reveals the quality of overnight order flow: gap-ups that trad] x [Return-volatility co-movement (leverage effect): in normal stocks volatility rises when pr]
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
