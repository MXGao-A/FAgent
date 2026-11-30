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

== Library: 152 factors in 82 families (family size, representative, stats) ==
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
  [3] LOUD_GAPDOWN_FREQ120 = -(ts_mean(((open < (0.97 * delay(close, 1))) * (volume > (1.5 * ts_mean(volume, 20)))), 120)) | Rank IC [0.0266, 0.0305, 0.0196] | long bp [5.58, 4.59, nan] | turnover 0.008
        also: LOUD_GAPDOWN_BUYBACK_FREQ120, GAPDOWN_RANGE_BLOWOUT_FREQ120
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
  [2] BROKEN_BOARD_FREQ60 = -(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60)) | Rank IC [0.0353, 0.0327, 0.0309] | long bp [13.99, 5.87, 3.99] | turnover 0.011
        also: LOUD_BROKEN_BOARD_FREQ120
  [2] OPEN_ABOVE_VWAP_FREQ60 = ts_mean((open > vwap), 60) | Rank IC [0.0164, 0.0139, 0.0181] | long bp [1.98, 0.93, 2.56] | turnover 0.016
        also: OPEN_PUSH_ASYM60
  [2] LOUD_QUIET_RET_GAP10 = (ts_sum(where((dollar_volume > ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 10) - ts_sum(where((dollar_volume < ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 10)) | Rank IC [-0.0444, -0.0326, -0.0296] | long bp [4.45, 4.06, 1.11] | turnover 0.126
        also: THIN_THICK_RET_GAP20
  [2] THIN_SPIKE_FREQ120 = -(ts_mean(((high > (1.07 * delay(close, 1))) * (dollar_volume < ts_mean(dollar_volume, 20))), 120)) | Rank IC [0.0274, 0.0227, 0.0172] | long bp [nan, nan, nan] | turnover 0.006
        also: QUIET_LIMITUP_FREQ120
  [2] LOUD_INTRADAY_COLLAPSE_FREQ120 = -(ts_mean(((close < (0.95 * open)) * (dollar_volume > (1.5 * ts_mean(dollar_volume, 20)))), 120)) | Rank IC [0.0183, 0.0212, 0.0197] | long bp [1.39, 1.75, 0.14] | turnover 0.007
        also: LOUD_NEAR_LIMITDOWN_FREQ120
  [2] NARROW_DAY_VOL_SHARE60 = (ts_sum(where(((high / low) < ts_median((high / low), 20)), volume, 0), 60) / (ts_sum(volume, 60) + 1)) | Rank IC [0.0334, 0.0287, 0.0208] | long bp [4.17, 1.97, 1.72] | turnover 0.016
        also: LOUD_DEPTH_SHARE60
  [2] LOUD_UP_VOLRISE_FREQ120 = -(ts_mean((((returns > mkt_ret) * (volume > (1.5 * ts_mean(volume, 20)))) * (ts_std(returns, 5) > ts_std(returns, 20))), 120)) | Rank IC [0.034, 0.0184, 0.0185] | long bp [4.63, -0.36, 3.34] | turnover 0.006
        also: LOUD_DEEP_GAIN_FREQ120
  [2] THIN_INTRADAY_PLUNGE_FREQ120 = -(ts_mean(((low < (0.94 * delay(close, 1))) * (dollar_volume < ts_median(dollar_volume, 60))), 120)) | Rank IC [0.0241, 0.0144, 0.0143] | long bp [0.83, 0.85, nan] | turnover 0.006
        also: QUIET_WEEKLY_DECLINE_FREQ120
  [2] IDIO_CRASH_UPMKT_FREQ120 = -(ts_mean((((returns - mkt_ret) < -0.04) * (mkt_ret > 0)), 120)) | Rank IC [0.0282, 0.0225, 0.0285] | long bp [3.1, 2.54, 3.36] | turnover 0.004
        also: CRASH_VOLFOLLOW_FREQ120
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
  [1] COST_BASIS_DISPERSION120 = -((ts_std(vwap, 120) / (ts_sum((vwap * volume), 120) / (ts_sum(volume, 120) + 1)))) | Rank IC [0.0241, 0.0215, 0.0276] | long bp [0.53, 1.25, 1.54] | turnover 0.001
  [1] SELLOFF_VOLUME_RESP120 = -((ts_sum(where((mkt_breadth < 0.3), (dollar_volume / (ts_mean(dollar_volume, 20) + 1)), 0), 120) / (ts_sum((mkt_breadth < 0.3), 120) + 1))) | Rank IC [0.0244, 0.0225, 0.0147] | long bp [0.66, 0.11, 3.59] | turnover 0.009
  [1] GAP_AND_GO_LOUD_FREQ120 = ts_mean((((open > (1.01 * delay(close, 1))) * (close > open)) * (volume > delay(volume, 1))), 120) | Rank IC [-0.0148, -0.0149, -0.0207] | long bp [-0.82, 0.03, 1.76] | turnover 0.005
  [1] GAIN_ERASE_FREQ120 = -(ts_mean(((delay(returns, 2) > 0.03) * (close < delay(close, 3))), 120)) | Rank IC [0.0226, 0.0211, 0.0219] | long bp [0.49, 3.28, 0.97] | turnover 0.005
  [1] DIP_RESILIENCE_FREQ120 = ts_mean(((delay(returns, 2) < -0.02) * (close > delay(close, 3))), 120) | Rank IC [-0.0188, -0.0179, -0.0258] | long bp [-0.26, -0.33, 1.55] | turnover 0.004
  [1] GAP_DEPTH_CORR120 = ts_corr(abs(((open / delay(close, 1)) - 1)), ((dollar_volume / ts_median(dollar_volume, 20)) - ((high - low) / ts_median((high - low), 20))), 120) | Rank IC [-0.0206, -0.0201, -0.0096] | long bp [3.26, 2.21, 4.35] | turnover 0.01
  [1] WEEKLY_REL_REVERSION120 = -(ts_corr((returns - mkt_ret), delay(ts_sum((returns - mkt_ret), 5), 1), 120)) | Rank IC [0.0176, 0.0128, 0.0157] | long bp [3.5, 1.19, 0.78] | turnover 0.015
  [1] ABSORBED_RET20 = ts_sum(where(((volume > delay(volume, 1)) * ((high - low) < delay((high - low), 1))), (returns - mkt_ret), 0), 20) | Rank IC [-0.0181, -0.0132, -0.014] | long bp [2.14, -0.77, 0.95] | turnover 0.056

== Hypothesis tree (most recent 40 nodes) ==
  N251 (explore, parent R, round 26): Systematic skewness (coskewness) is priced: stocks that do well when the market makes large moves of either sign offer l | tried 3, accepted 0, best |IC| 0.0108
      notes: Coskewness with squared pool or index return is weak (|IC| 0.003-0.011) and the idiosyncratic version is noise; prune.
  N252 (explore, parent R, round 26): Anchoring to the 52-week high and low: investors under-react to news that pushes a stock near its yearly high (resistanc | tried 3, accepted 0, best |IC| 0.0110
      notes: 52-week high/low anchoring (price to high, range position, near-high frequency) flips sign across years; prune.
  N253 (explore, parent R, round 26): The term structure of volatility, not its level, signals regime change: stocks whose short-term volatility is rising rel | tried 3, accepted 0, best |IC| 0.0242
      notes: Vol term structure 20/120 is strong (IC ~0.024 all years) but short_only; vol-of-vol and vol trend are below threshold; the long side does not work, so prune.
  N254 (explore, parent R, round 26): Realised signed semivariance: the split of return variance into upside and downside parts reveals jump direction; stocks | tried 3, accepted 0, best |IC| 0.0256
      notes: Signed semivariance is strong but a 0.79 copy of SKEW60, and the relative downside share is crowded into the full SKEW family; intraday RSJ was too large; theme covered.
  N255 (mutate, parent N74, round 26): Instead of single extreme price events, look at the persistence of ordinary daily direction: runs of consecutive down da | tried 3, accepted 0, best |IC| 0.0053
      notes: Consecutive relative up or down streaks and sign persistence are noise (|IC| <= 0.01, sign flips); prune.
  N256 (mutate, parent N214, round 26): Instead of the overnight gap, look at the cross-sectional rank of daily returns: the average daily rank and its consiste | tried 3, accepted 0, best |IC| 0.0364
      notes: Daily return-rank std is strong (IC ~0.036) but a repeat; the mean and median-gap of return ranks flip sign; prune.
  N257 (mutate, parent N43, round 26): Instead of how volatility co-moves with returns, measure where volume trades within the day's range: vwap above the high | tried 3, accepted 0, best |IC| 0.0143
      notes: Vwap versus range midpoint in level, shift and return-corr form is just below threshold (0.008-0.014); prune.
  N258 (crossover, parent N43, round 26): The leverage effect measured in price impact rather than in raw volatility: in speculative stocks up days come with high | tried 3, accepted 0, best |IC| 0.0215
      notes: Impact-return corr is a 0.85 copy of RET_RANGE_CORR60; lagged and up-down impact versions are weak; contemporaneous impact leverage is already covered.
  N259 (crossover, parent N214, round 26): Gaps read through the range they trigger: gap-downs that explode the day's range are panic (leverage effect) and revert, | tried 3, accepted 1, best |IC| 0.0261
      notes: GAPDOWN_RANGE_BLOWOUT_FREQ120 joined (IC -0.022 to -0.032); narrow gap-up and calm gap-down were strong-ish but crowded into the full GAP_TRAP family.
  N260 (crossover, parent N74, round 26): Failed limit approaches mean different things by liquidity: near-limit-up failures on heavy trading are distribution by  | tried 3, accepted 2, best |IC| 0.0288
      notes: LOUD_BROKEN_BOARD_FREQ120 and LOUD_NEAR_LIMITDOWN_FREQ120 joined (IC 0.021-0.030, positive long bp); the thin broken-board version is weak; heavy-volume failure works, thin-volume does not.
  N261 (explore, parent R, round 27): Return seasonality: stocks tend to repeat their relative returns on the same weekday and in the same calendar month a ye | tried 3, accepted 0, best |IC| 0.0124
      notes: Weekday and annual return seasonality is weak (|IC| <= 0.012) or unstable once excess-adjusted; prune.
  N262 (explore, parent R, round 27): IPO lock-up expiries (about 1 year and 3 years after listing) release large blocks of locked shares; the expected and ac | tried 3, accepted 0, best |IC| 0.0101
      notes: Lock-up expiry windows from listing age are noise (|IC| <= 0.010); age-based event timing carries no signal; prune.
  N263 (explore, parent R, round 27): Variance ratios show whether a stock's returns trend or mean-revert over multi-day horizons: stocks whose weekly or mont | tried 3, accepted 0, best |IC| 0.0105
      notes: Weekly and monthly variance ratios and weekly rank persistence are weak (|IC| 0.006-0.011); prune.
  N264 (explore, parent R, round 27): Frog-in-the-pan: information that arrives continuously in many small moves is under-reacted to, while information in a f | tried 3, accepted 0, best |IC| 0.0151
      notes: Frog-in-the-pan continuity is weak or unstable; the relative version has IC ~0.015 but no long side (short_only); prune.
  N265 (mutate, parent N74, round 27): Instead of how often extreme down events occur, measure short-horizon resilience: whether ordinary dips are bought back  | tried 3, accepted 2, best |IC| 0.0258
      notes: DIP_RESILIENCE_FREQ120 and GAIN_ERASE_FREQ120 joined (IC 0.018-0.026); relative dip rebound is strong but crowded into DV_LEVEL60 family; short-horizon resilience works.
  N266 (mutate, parent N214, round 27): Instead of overnight price gaps, look at the memory of trading activity: attention shocks that fade quickly are noise, w | tried 3, accepted 0, best |IC| 0.0061
      notes: Memory of trading activity (volume autocorrelation at lags 1-20, shock persistence) is noise (|IC| <= 0.006); prune.
  N267 (mutate, parent N43, round 27): Instead of return-volatility co-movement, measure where a stock sits in its yearly attention cycle: stocks trading far b | tried 3, accepted 0, best |IC| 0.0343
      notes: Attention-cycle distance is strong (trough distance IC 0.027-0.044) but crowded into VOLATILITY10 and correlated 0.73 with YOUNG_ATTENTION_PENALTY; peak age weak; theme covered.
  N268 (crossover, parent N67, round 27): Volume expansion reads differently by market depth: expanding volume absorbed by a deep book (traded value up more than  | tried 3, accepted 0, best |IC| 0.0084
      notes: Volume expansion split by depth (value vs range) is weak or unstable (|IC| <= 0.0125); prune.
  N269 (crossover, parent N43, round 27): The leverage effect seen through price impact: relative returns made on days when range is high and traded value low (th | tried 3, accepted 0, best |IC| 0.0141
      notes: Relative returns split by high or low price impact sit just below threshold (0.013-0.014); impact-conditioned returns are not enough; prune.
  N270 (crossover, parent N214, round 27): Opening gaps read differently by market depth: gaps followed by deep trading (traded value up more than range) reflect a | tried 3, accepted 1, best |IC| 0.0221
      notes: GAP_DEPTH_CORR120 joined (IC -0.010 to -0.021); deep gap-up count is a 0.77 copy of VOLRISE_GAPUP and thin gap-down is crowded into GAP_TRAP; gap families saturated.
  N271 (explore, parent R, round 28): Low nominal price attracts lottery-seeking retail investors in A-shares, so cheap and especially cheap-and-volatile stoc | tried 3, accepted 0, best |IC| 0.0114
      notes: Nominal price level, cheap-and-volatile and price-rank drift are unstable or weak (|IC| <= 0.011); low-price lottery demand carries no signal in CSI 1000; prune.
  N272 (explore, parent R, round 28): Drawdown duration, not depth, reflects how long holders have been underwater; long-duration drawdowns create persistent  | tried 3, accepted 0, best |IC| 0.0117
      notes: Drawdown duration (days since high, high-low order, underwater frequency) is weak or flips sign (|IC| <= 0.012); prune.
  N273 (explore, parent R, round 28): The shape of a stock's trading-activity and range distributions (skewness) separates steady institutional trading from e | tried 3, accepted 0, best |IC| 0.0075
      notes: Skewness of dollar volume, range and volume skew shift is noise or unstable (|IC| <= 0.008); distribution shape of activity carries no signal; prune.
  N274 (explore, parent R, round 28): The speed at which a stock's price reverts from deviations relative to its moving average measures liquidity provision q | tried 3, accepted 1, best |IC| 0.0154
      notes: WEEKLY_REL_REVERSION120 joined (IC 0.013-0.018); MA and vwap deviation reversion corr sit below threshold (~0.012); relative-return reversion at weekly scale works, price-level deviation does not.
  N275 (mutate, parent N74, round 28): Instead of extreme price events, look at volume droughts: stocks that frequently trade far below their normal activity a | tried 3, accepted 0, best |IC| 0.0117
      notes: Volume drought frequency, depth and quiet streaks are unstable or weak (|IC| <= 0.012); prune.
  N276 (mutate, parent N214, round 28): Instead of the overnight gap, compare the volume-weighted price path to the closing price path: closes systematically ma | tried 3, accepted 0, best |IC| 0.0099
      notes: Vwap-versus-close path drift and trend gap are weak or unstable (|IC| <= 0.010); prune.
  N277 (mutate, parent N43, round 28): Instead of return-volatility co-movement, measure volatility clustering at the weekly time scale: stocks whose large wee | tried 3, accepted 0, best |IC| 0.0095
      notes: Weekly persistence of absolute returns, vol and range is weak or unstable (|IC| <= 0.011); weekly vol clustering is noise; prune.
  N278 (crossover, parent N74, round 28): Crash and near-limit events read differently by the direction of volume change on the following day: crashes followed by | tried 3, accepted 1, best |IC| 0.0231
      notes: CRASH_VOLFOLLOW_FREQ120 joined (IC ~0.023 all years); crash-then-volume-dry is strong but crowded into full CRASH family; spike-fade was too deep; crash families now saturated.
  N279 (crossover, parent N214, round 28): Opening gaps read differently by market depth measured as traded value per unit of range relative to the stock's own rec | tried 3, accepted 0, best |IC| 0.0316
      notes: Deep gap-down depth-rank count is strong (IC 0.026-0.036) but crowded into full GAP_TRAP family; thin gap-up too deep; direction-depth corr is noise; gap themes saturated.
  N280 (crossover, parent N67, round 28): Volume expansion on up days is informative only when price impact is low: low-impact volume-expanding rallies are absorb | tried 3, accepted 0, best |IC| 0.0149
      notes: Low-impact volume rallies are unstable; thin push frequency just misses (0.0149); the asymmetry version is too large; prune.
  N281 (explore, parent R, round 29): The spread between the cap-weighted benchmark and the equal-weighted pool (index_ret - mkt_ret) is a within-pool size/st | tried 3, accepted 0, best |IC| 0.0116
  N282 (explore, parent R, round 29): Buy-side support during market-wide stress: stocks that recover from their intraday low and close green on broad sell-of | tried 3, accepted 0, best |IC| 0.0314
  N283 (explore, parent R, round 29): Peakedness and tail width of the daily return distribution, measured with quantiles relative to standard deviation, sepa | tried 3, accepted 0, best |IC| 0.0178
  N284 (explore, parent R, round 29): Breadth exposure: some stocks outperform in narrow rallies driven by a few hot names, others only rise in broad rallies; | tried 3, accepted 0, best |IC| 0.0155
  N285 (mutate, parent N74, round 29): Instead of a stock's own crash and limit events, measure its behaviour around systemic market crashes and rallies over a | tried 3, accepted 0, best |IC| 0.0086
  N286 (mutate, parent N214, round 29): Instead of overnight gaps, look at where the open sits within the day's range: opening at the day's low means buyers dom | tried 3, accepted 0, best |IC| 0.0086
  N287 (mutate, parent N43, round 29): Instead of how volatility responds to returns, measure how trading activity responds to past gains and losses and to mov | tried 3, accepted 0, best |IC| 0.0147
  N288 (crossover, parent N67, round 29): Volume-expansion direction read through day-over-day depth change: excess gains on days when volume expands but range co | tried 3, accepted 0, best |IC| 0.0099
  N289 (crossover, parent N67, round 29): Short-horizon cumulative excess returns split by volume direction and impact: gains made on volume-expanding, range-cont | tried 3, accepted 1, best |IC| 0.0151
  N290 (crossover, parent N43, round 29): Leverage effect at the weekly scale combined with the direction of volume growth: in speculative stocks weekly gains com | tried 3, accepted 0, best |IC| 0.0129

== Over-used sub-formulas (rejected) ==
  ((high - low) + (0.001 * close))
  ((high - low) / close)
  ((high - low) / vwap)
  ((high / low) - 0.999)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (dollar_volume > delay(dollar_volume, 1))
  (log(open) - log(delay(close, 1)))
  (open - delay(close, 1))
  (open / delay(close, 1))
  (ts_mean(dollar_volume, 60) + 1)
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  log(delay(close, 1))

== Ledger: 870 candidates: weak 309, unstable 223, accepted 132, crowded 75, correlated 51, short_only 31, too_complex 17, unoriginal 15, empty 8, repeat 4, invalid 3, overused 2 ==

== Previous round (29) ==
  [N281] STYLE_SPREAD_BETA120 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0109, 0.0061, -0.0104]
  [N281] STYLE_SPREAD_BETA_SHIFT = (ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 20) - ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120))  -> weak (mean |Rank IC| 0.0116 < 0.015); Rank IC [-0.0167, -0.0145, -0.0036]
  [N281] STYLE_UP_CAPTURE120 = (ts_sum(where((index_ret > mkt_ret), (returns - mkt_ret), 0), 120) / (ts_sum((index_ret > mkt_ret), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0003, 0.0074, -0.0096]
  [N282] MKTDOWN_LOW_REBOUND120 = (ts_sum(where((index_ret < -0.01), ((close / low) - 1), 0), 120) / (ts_sum((index_ret < -0.01), 120) + 1))  -> crowded (family DV_LEVEL60 already has 4 members (corr 0.57 with LOWER_SHADOW_SUPPORT60)); Rank IC [-0.0338, -0.0253, -0.0351]; long bp [0.93, 0.07, 3.17]; turnover 0.004
  [N282] SELLOFF_GREEN_CANDLE_FREQ120 = ts_mean(((mkt_breadth < 0.3) * (close > open)), 120)  -> crowded (family WEEKLY_MKT_CORR120 already has 4 members (corr 0.69 with LOW_BREADTH_UP_FREQ120)); Rank IC [-0.0184, -0.0088, -0.0208]; long bp [0.94, -0.49, 5.08]; turnover 0.006
  [N282] MKTUP_HIGH_FADE120 = -((ts_sum(where((index_ret > 0.01), ((high / close) - 1), 0), 120) / (ts_sum((index_ret > 0.01), 120) + 1)))  -> crowded (family DV_LEVEL60 already has 4 members (corr -0.55 with LOWER_SHADOW_SUPPORT60)); Rank IC [0.0242, 0.0207, 0.0306]; long bp [-0.72, 0.23, 1.97]; turnover 0.002
  [N283] TAIL_WIDTH_RATIO120 = ((ts_quantile(returns, 120, 0.9) - ts_quantile(returns, 120, 0.1)) / (ts_std(returns, 120) + 0.0001))  -> weak (mean |Rank IC| 0.0023 < 0.015); Rank IC [0.0034, 0.0028, 0.0006]
  [N283] CENTRAL_MASS_FREQ120 = ts_mean((abs(returns) < (0.5 * ts_std(returns, 60))), 120)  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC [0.0115, 0.0121, 0.0166]
  [N283] UPPER_TAIL_STD_RATIO120 = -((ts_quantile(returns, 120, 0.95) / (ts_std(returns, 120) + 0.0001)))  -> short_only (top-quintile excess {'v2019': 0.82, 'v2020': -3.52, 'v2021': 2.41} bp/day: no long-side signal); Rank IC [0.0225, 0.0113, 0.0196]; long bp [0.82, -3.52, 2.41]; turnover 0.017
  [N284] BREADTH_EXCESS_CORR60 = ts_corr((returns - mkt_ret), mkt_breadth, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0011, -0.0093, -0.0071]
  [N284] NARROW_RALLY_REL120 = -((ts_sum(where(((mkt_ret > 0) * (mkt_breadth < 0.5)), (returns - mkt_ret), 0), 120) / (ts_sum(((mkt_ret > 0) * (mkt_breadth < 0.5)), 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0044, -0.0051, 0.0017]
  [N284] BROAD_RALLY_FALL_FREQ120 = -(ts_mean(((mkt_breadth > 0.75) * (returns < 0)), 120))  -> crowded (family WEEKLY_MKT_CORR120 already has 4 members (corr -0.51 with WEEKLY_MKT_CORR120)); Rank IC [0.0203, 0.0083, 0.018]; long bp [1.15, -2.33, 3.07]; turnover 0.007
  [N285] SYSCRASH_REL_RET250 = (ts_sum(where((index_ret < -0.025), (returns - mkt_ret), 0), 250) / (ts_sum((index_ret < -0.025), 250) + 1))  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [0.0057, 0.0096, 0.0106]
  [N285] SYSCRASH_NEXTDAY_REL250 = (ts_sum(where((delay(index_ret, 1) < -0.025), (returns - mkt_ret), 0), 250) / (ts_sum((delay(index_ret, 1) < -0.025), 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0018, 0.0058, -0.0022]
  [N285] SYSRALLY_REL_RET250 = -((ts_sum(where((index_ret > 0.025), (returns - mkt_ret), 0), 250) / (ts_sum((index_ret > 0.025), 250) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0035, 0.0136, 0.0082]
  [N286] OPEN_AT_HIGH_SELL_FREQ120 = -(ts_mean(((open > (0.998 * high)) * (close < open)), 120))  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [-0.0065, -0.0028, -0.0122]
  [N286] OPEN_AT_LOW_BID_FREQ120 = ts_mean(((open < (1.002 * low)) * (close > open)), 120)  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [0.0113, 0.009, 0.0055]
  [N286] OPEN_EXTREME_ASYM120 = (ts_mean((open < (1.002 * low)), 120) - ts_mean((open > (0.998 * high)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.002, 0.0038, -0.0077]
  [N287] GAIN_VOLUME_RESP120 = -(ts_corr(delay(ts_sum((returns - mkt_ret), 20), 1), (volume / ts_mean(volume, 60)), 120))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.0223, 0.0195, 0.0012]
  [N287] LOSER_VOLUME_RESP120 = (ts_sum(where((delay(ts_sum(returns, 20), 1) < -0.1), (volume / ts_mean(volume, 60)), 0), 120) / (ts_sum((delay(ts_sum(returns, 20), 1) < -0.1), 120) + 1))  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC [-0.0059, -0.0065, -0.0202]
  [N287] ATTENTION_ELASTICITY120 = -(ts_corr(abs(ts_sum(returns, 5)), (ts_mean(volume, 5) / ts_mean(volume, 60)), 120))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [0.0176, 0.0085, 0.018]
  [N288] DEPTH_RELRET_CORR60 = ts_corr((returns - mkt_ret), ((dollar_volume / ts_mean(dollar_volume, 20)) - ((high - low) / ts_mean((high - low), 20))), 60)  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [-0.0141, -0.0111, -0.0046]
  [N288] DEEP_EXPANSION_UP_FREQ60 = ts_mean((((returns > mkt_ret) * (dollar_volume > delay(dollar_volume, 1))) * ((high - low) < delay((high - low), 1))), 60)  -> weak (mean |Rank IC| 0.0082 < 0.015); Rank IC [-0.0065, -0.0092, -0.009]
  [N288] FRAGILE_DOWN_FREQ60 = -(ts_mean((((returns < mkt_ret) * (dollar_volume < delay(dollar_volume, 1))) * ((high - low) > delay((high - low), 1))), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0023, 0.0027, -0.0015]
  [N289] ABSORBED_RET20 = ts_sum(where(((volume > delay(volume, 1)) * ((high - low) < delay((high - low), 1))), (returns - mkt_ret), 0), 20)  -> accepted; Rank IC [-0.0181, -0.0132, -0.014]; long bp [2.14, -0.77, 0.95]; turnover 0.056
  [N289] FRAGILE_RET20 = -(ts_sum(where(((volume < delay(volume, 1)) * ((high - low) > delay((high - low), 1))), (returns - mkt_ret), 0), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0012, -0.0056, 0.0004]
  [N289] ABSORPTION_SIGN_CORR60 = ts_corr((returns - mkt_ret), ((volume > delay(volume, 1)) - ((high - low) > delay((high - low), 1))), 60)  -> weak (mean |Rank IC| 0.0073 < 0.015); Rank IC [-0.0031, -0.0121, -0.0067]
  [N290] WEEKLY_RET_VOLGROWTH_CORR120 = -(ts_corr(ts_sum(returns, 5), (ts_sum(volume, 5) / (delay(ts_sum(volume, 5), 5) + 1)), 120))  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [0.0143, 0.0042, 0.0066]
  [N290] DOWNSIDE_VOLUME_COUPLING60 = ts_corr(min((returns - mkt_ret), 0), (volume / ts_mean(volume, 20)), 60)  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [-0.0207, -0.0047, -0.0091]
  [N290] WEEKLY_VOL_VOLUME_COUPLING120 = -(ts_corr(ts_std(returns, 5), (ts_mean(volume, 5) / ts_mean(volume, 60)), 120))  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [0.0189, 0.0101, 0.0097]

== Your task (round 30) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N74: Downside price-limit and crash events: stocks that often hit the down limit, crash by more than 5%, or touch near the up limit but fail to c | factors: ['-(ts_mean(limit_down, 120))', '-(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60))', '-(ts_mean((returns < -0.05), 60))']
   - 1 x mutate N214: How opening gaps are filled reveals the quality of overnight order flow: gap-ups that trade back below the prior close show retail overnight | factors: ['-(ts_mean(((open > (1.02 * delay(close, 1))) * (low < delay(close, 1))), 120))', 'ts_mean(((open < (0.98 * delay(close, 1))) * (high > delay(close, 1))), 120)', '-(ts_mean((abs((open - delay(close, 1))) > (0.03 * delay(close, 1))), 120))']
   - 1 x mutate N43: Return-volatility co-movement (leverage effect): in normal stocks volatility rises when prices fall, but in speculative stocks volatility ri | factors: ['-(ts_corr(returns, ((high - low) / vwap), 60))', '-(ts_corr(delay(returns, 1), ((high - low) / vwap), 60))', '-(ts_corr(ts_sum(returns, 5), ts_std(returns, 5), 120))']
   - 1 x crossover N74 x N214: [Downside price-limit and crash events: stocks that often hit the down limit, crash by more] x [How opening gaps are filled reveals the quality of overnight order flow: gap-ups that trad]
   - 1 x crossover N43 x N36: [Return-volatility co-movement (leverage effect): in normal stocks volatility rises when pr] x [Instead of price-level and volume co-movement, measure market depth: how much the trading ]
   - 1 x crossover N74 x N169: [Downside price-limit and crash events: stocks that often hit the down limit, crash by more] x [Returns made when price impact is high (thin book) are fragile and reverse, while returns ]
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
