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

== Library: 120 factors in 64 families (family size, representative, stats) ==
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
  [2] RANGE_MKTABS_CORR60 = -(ts_corr(((high - low) / close), abs(index_ret), 60)) | Rank IC [-0.0318, -0.0119, -0.0126] | long bp [3.04, -0.84, 3.58] | turnover 0.019
        also: ABSRET_BREADTH_EXTREME_CORR60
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
  [1] NARROW_DAY_VOL_SHARE60 = (ts_sum(where(((high / low) < ts_median((high / low), 20)), volume, 0), 60) / (ts_sum(volume, 60) + 1)) | Rank IC [0.0334, 0.0287, 0.0208] | long bp [4.17, 1.97, 1.72] | turnover 0.016
  [1] WEEKLY_SMALL_GAIN_FREQ120 = ts_mean(((ts_sum(returns, 5) > 0.005) * (ts_sum(returns, 5) < 0.04)), 120) | Rank IC [0.0253, 0.0172, 0.0303] | long bp [-0.47, 0.67, 3.23] | turnover 0.003
  [1] BEST_DAY_AGE60 = ts_argmax(returns, 60) | Rank IC [-0.0243, -0.0123, -0.0129] | long bp [1.31, -1.7, 0.87] | turnover 0.064
  [1] LOUD_UP_VOLRISE_FREQ120 = -(ts_mean((((returns > mkt_ret) * (volume > (1.5 * ts_mean(volume, 20)))) * (ts_std(returns, 5) > ts_std(returns, 20))), 120)) | Rank IC [0.034, 0.0184, 0.0185] | long bp [4.63, -0.36, 3.34] | turnover 0.006
  [1] THIN_INTRADAY_PLUNGE_FREQ120 = -(ts_mean(((low < (0.94 * delay(close, 1))) * (dollar_volume < ts_median(dollar_volume, 60))), 120)) | Rank IC [0.0241, 0.0144, 0.0143] | long bp [0.83, 0.85, nan] | turnover 0.006
  [1] WORSTDAY_DEPTH_CORR120 = -(ts_corr(ts_min(returns, 5), ts_rank((ts_mean(dollar_volume, 5) / (ts_mean((high / low), 5) - 0.999)), 60), 120)) | Rank IC [-0.0175, -0.0161, -0.014] | long bp [2.65, 4.06, 5.06] | turnover 0.003

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Weekly and annual return seasonality is noise (|IC| <= 0.008) and the gap version exceeded the look-back; prune.
  N162 (explore, parent R, round 17): Closing-price noise: stocks whose close deviates erratically from the day's vwap are subject to end-of-day marking and t | tried 3, accepted 0, best |IC| 0.0368
      notes: Close-vs-vwap dispersion is very strong and stable (IC 0.034-0.039) but crowded into the full DV_LEVEL60 family; its autocorrelation is noise; theme covered.
  N163 (explore, parent R, round 17): Price path efficiency: stocks whose net move over a month is small relative to the total distance travelled are dominate | tried 3, accepted 0, best |IC| 0.0126
      notes: Price path efficiency and chop ratios are weak (|IC| <= 0.013) and sign-flip frequency is unstable; prune.
  N164 (explore, parent R, round 17): Timing of the recent high and low: whether a stock's 40-day low came after or before its high tells whether it is in a f | tried 3, accepted 0, best |IC| 0.0212
      notes: Order of the recent high and low has real IC (0.016-0.027) but is a copy of TREND_QUALITY60 (corr 0.59-0.71); low time share is unstable; theme covered.
  N165 (mutate, parent N74, round 17): Instead of rare extreme moves, measure the frequency of small steady gains: stocks that rise often by modest amounts are | tried 3, accepted 2, best |IC| 0.0307
      notes: Small steady gains are productive: SMALL_GAIN_FREQ60 and SMALL_REL_GAIN_FREQ120 joined (IC 0.025-0.032, positive long bp all years); netting against small losses cancels the signal.
  N166 (mutate, parent N43, round 17): Instead of volatility co-moving with returns, measure the horizon structure of reversal: whether multi-day moves are fol | tried 3, accepted 0, best |IC| 0.0094
      notes: Horizon structure of reversal (2-day, weekly, vwap-change autocorrelations) is weak (|IC| <= 0.009); prune.
  N167 (mutate, parent N67, round 17): Instead of counting volume-direction days, measure whether trading value was concentrated at high or low prices over the | tried 3, accepted 0, best |IC| 0.0307
      notes: Volume-weighted vs equal-weighted price is strong (0.017-0.042) but a 0.84 copy of PV_CORR20; high-price volume share and rank covariance are weak or unstable.
  N168 (crossover, parent N43, round 17): Leverage effect through market depth: in normal stocks price impact rises after declines (liquidity dries up when prices | tried 3, accepted 0, best |IC| 0.0165
      notes: Impact-based leverage effect is unstable or too complex, and the vol-vs-depth-rank version is a 0.72 copy of VOL_DVRANK_CORR120; prune.
  N169 (crossover, parent N36, round 17): Returns made when price impact is high (thin book) are fragile and reverse, while returns made at low impact (deep book) | tried 3, accepted 2, best |IC| 0.0421
      notes: Impact-conditioned returns are very productive: THIN_THICK_RET_GAP20 (IC -0.034 to -0.053) and LOWIMPACT_UP_FREQ120 joined; deep-day relative returns are crowded in TREND_QUALITY60.
  N170 (crossover, parent N74, round 17): Extreme events judged by the volatility regime in which they occur: a crash in a calm stock is an information shock that | tried 3, accepted 0, best |IC| 0.0278
      notes: Conditioning extremes on the volatility regime is unstable (calm surges, event vol decay) or crowded into CRASH_FREQ60; prune.
  N171 (explore, parent R, round 18): The interplay between overnight and intraday returns reveals who trades a stock: when intraday trading systematically re | tried 3, accepted 0, best |IC| 0.0097
      notes: Overnight-intraday interplay is weak or unstable (|IC| <= 0.017 in one year only, ~0.01 mean, sign flips in the correlation version); prune.
  N172 (explore, parent R, round 18): How often a stock lands in the extreme tails of the daily cross-sectional return ranking measures its lottery appeal, in | tried 3, accepted 0, best |IC| 0.0327
      notes: Cross-sectional tail-rank frequencies are either empty, short-only (2020 long bp -3.4) or crowded into DV_LEVEL60 (mid-pack, IC 0.023-0.039); theme covered.
  N173 (explore, parent R, round 18): The recency of a stock's best and worst days over the last quarter tells whether attention-driven overreaction is fresh  | tried 3, accepted 1, best |IC| 0.0165
      notes: Recency of the best day joined (IC -0.012 to -0.024, thin long side); worst-day recency flips sign and the difference is weak; do not expand further.
  N174 (explore, parent R, round 18): How a stock's trading is allocated across market states matters: stocks traded heavily on market-down days absorb panic  | tried 3, accepted 0, best |IC| 0.0083
      notes: Allocation of trading across market states is noise (|IC| <= 0.015, signs flip every version); prune.
  N175 (mutate, parent N74, round 18): Instead of extreme downside events, measure orderly advance: modest gains achieved on narrow ranges, at weekly scale, or | tried 3, accepted 1, best |IC| 0.0288
      notes: Weekly small-gain frequency joined (IC 0.017-0.030); calm up-close is a -0.74 copy of LOWER_SHADOW_SUPPORT60 and market-down small gains are weak; orderly-advance theme now well covered.
  N176 (mutate, parent N43, round 18): Instead of short-horizon return-volatility co-movement, measure the leverage effect in price levels: whether a stock's v | tried 3, accepted 0, best |IC| 0.0118
      notes: Price-level leverage effect (price level or drawdown vs volatility) is weak (|IC| ~0.010-0.012) in all forms; prune.
  N177 (mutate, parent N67, round 18): Instead of the direction of volume changes, measure absorption: heavy volume on narrow-range days means large hidden ord | tried 3, accepted 1, best |IC| 0.0276
      notes: Narrow-day volume share joined (IC 0.021-0.033, positive long bp all years); loud narrow-day frequency is noise and the up/down split exceeded size limits.
  N178 (crossover, parent N36, round 18): Returns on high-volume days are informative only when made with low price impact; heavy-volume, wide-range returns are a | tried 3, accepted 0, best |IC| 0.0391
      notes: Loud wide-range relative returns are very strong (IC 0.031-0.053) but correlated with THIN_THICK_RET_GAP20 or ROC20; loud narrow-day returns are noise; theme saturated.
  N179 (crossover, parent N43, round 18): The leverage effect seen through price impact: in speculative stocks up moves happen on thin books (high impact per trad | tried 3, accepted 0, best |IC| 0.0182
      notes: Impact-based leverage effect is weak at lag 0 and crowded into LAGRET_RANGE_CORR60 at lag 1; up-impact share is a copy of DOWN_UP_DV_RATIO60; prune.
  N180 (crossover, parent N67, round 18): Count the direction of days on which volume expands while impact shrinks: up days with rising volume but a narrowing ran | tried 3, accepted 0, best |IC| 0.0266
      notes: Volume-expansion/impact-shrinkage day counts are weak or unstable; return per range on expansion days is a 0.70 copy of UPDAY_RANKGAIN_GAP60; prune.
  N181 (explore, parent R, round 19): The typical-day drift of a stock (its return with jumps trimmed away) carries persistent information flow, while the jum | tried 3, accepted 0, best |IC| 0.0278
  N182 (explore, parent R, round 19): The shape of a stock's trading-volume distribution, not its level or dispersion, reveals whether interest is steady (ins | tried 3, accepted 0, best |IC| 0.0185
  N183 (explore, parent R, round 19): Skewness of the separate return components (intraday, overnight, vwap-to-vwap) captures lottery preferences that close-t | tried 3, accepted 0, best |IC| 0.0157
  N184 (explore, parent R, round 19): The asymmetry between intraday upside excursions and downside excursions, measured from the open or prior close over lon | tried 3, accepted 0, best |IC| 0.0204
  N185 (mutate, parent N74, round 19): Instead of a stock's own crash and limit events, measure its behaviour on market-wide stress days: stocks that hold up w | tried 3, accepted 0, best |IC| 0.0163
  N186 (mutate, parent N43, round 19): Instead of how a stock's volatility co-moves with its own returns, measure volatility commonality: how much a stock's vo | tried 3, accepted 2, best |IC| 0.0261
  N187 (mutate, parent N67, round 19): Instead of counting volume expansion by return direction, count days where the volume-weighted price and the close disag | tried 3, accepted 0, best |IC| 0.0039
  N188 (crossover, parent N74, round 19): Crash events made on a thin book or with abnormally wide ranges are liquidity-driven price damage, and stocks prone to t | tried 3, accepted 1, best |IC| 0.0176
  N189 (crossover, parent N43, round 19): The leverage effect seen through market depth at the weekly scale: in normal stocks depth (traded value per unit of rang | tried 3, accepted 1, best |IC| 0.0159
  N190 (crossover, parent N43, round 19): Loud-day returns combined with the volatility regime: high-volume gains made while volatility is rising are speculative  | tried 3, accepted 1, best |IC| 0.0236

== Over-used sub-formulas (rejected) ==
  ((high - low) + (0.001 * close))
  ((high - low) / close)
  ((high - low) / vwap)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (dollar_volume < ts_median(dollar_volume, 20))
  (dollar_volume > delay(dollar_volume, 1))
  (dollar_volume > ts_mean(dollar_volume, 20))
  (log(open) - log(delay(close, 1)))
  (open / delay(close, 1))
  (ts_mean(dollar_volume, 60) + 1)
  abs((returns - mkt_ret))
  log((close / open))
  log((volume + 1))
  log(delay(close, 1))

== Ledger: 570 candidates: weak 184, unstable 140, accepted 100, crowded 53, correlated 41, short_only 24, unoriginal 10, too_complex 8, empty 6, repeat 2, invalid 2 ==

== Previous round (19) ==
  [N181] CLIPPED_RELRET_MEAN60 = ts_mean(clip((returns - mkt_ret), -0.02, 0.02), 60)  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [-0.0123, -0.0021, -0.0155]
  [N181] MEDIAN_RELRET120 = ts_median((returns - mkt_ret), 120)  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [0.0115, 0.0208, 0.0034]
  [N181] JUMP_FREE_DRIFT_GAP60 = (ts_mean(clip(returns, -0.02, 0.02), 60) - ts_mean(returns, 60))  -> correlated (rank correlation 0.76 with TAIL_QUANTILE_ASYM60); Rank IC [0.033, 0.021, 0.0294]; long bp [3.06, -2.76, 2.87]; turnover 0.021
  [N182] DV_SKEW60 = -(ts_skew(dollar_volume, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.012, 0.0154, -0.0028]
  [N182] VOL_MEDIAN_MEAN_RATIO60 = (ts_median(volume, 60) / (ts_mean(volume, 60) + 1))  -> crowded (family DV_LOGSTD60 already has 4 members (corr 0.68 with DV_LOGSTD60)); Rank IC [0.0179, 0.0245, 0.0058]; long bp [2.77, 7.37, -1.33]; turnover 0.016
  [N182] VOL_FLOOR_PEAK_RATIO120 = (ts_quantile(volume, 120, 0.2) / (ts_quantile(volume, 120, 0.8) + 1))  -> crowded (family DV_LOGSTD60 already has 4 members (corr 0.52 with DV_LOGSTD60)); Rank IC [0.023, 0.0235, 0.0091]; long bp [6.44, 5.45, 1.32]; turnover 0.003
  [N183] INTRADAY_SKEW60 = -(ts_skew((close / open), 60))  -> correlated (rank correlation 0.75 with SKEW60); Rank IC [0.0223, 0.0092, 0.0157]; long bp [1.09, -2.04, 1.39]; turnover 0.025
  [N183] OVERNIGHT_SKEW60 = -(ts_skew(((open - delay(close, 1)) / delay(close, 1)), 60))  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC [0.0102, 0.0141, 0.0001]
  [N183] VWAP_RET_SKEW60 = -(ts_skew((vwap / delay(vwap, 1)), 60))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.0195, 0.0138, 0.0095]
  [N184] UP_DOWN_EXCURSION120 = -((ts_mean((high / open), 120) - ts_mean((open / low), 120)))  -> correlated (rank correlation -0.77 with INTRADAY_MINUS_OVERNIGHT120); Rank IC [0.0245, 0.0153, 0.0208]; long bp [2.0, -0.76, 1.05]; turnover 0.006
  [N184] TAIL_EXCURSION_ASYM60 = -((ts_quantile((high / vwap), 60, 0.9) - ts_quantile((vwap / low), 60, 0.9)))  -> short_only (top-quintile excess {'v2019': 0.59, 'v2020': -0.89, 'v2021': 0.3} bp/day: no long-side signal); Rank IC [-0.0209, -0.0178, -0.0224]; long bp [0.59, -0.89, 0.3]; turnover 0.033
  [N184] SPIKE_DIP_RANK_GAP60 = -(ts_mean((rank((high / delay(close, 1))) - rank((delay(close, 1) / low))), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0109, -0.0119, 0.0014]
  [N185] STRESS_RELRET120 = (ts_sum(where((index_ret < -0.015), (returns - mkt_ret), 0), 120) / (ts_sum((index_ret < -0.015), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0002, 0.0021, 0.0023]
  [N185] POST_STRESS_RELRET120 = ts_sum(where((delay(index_ret, 1) < -0.015), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0047, 0.0033, -0.0137]
  [N185] STRESS_INTRADAY_LOW120 = ts_sum(where((index_ret < -0.015), (((low / delay(close, 1)) - 1) - mkt_ret), 0), 120)  -> short_only (top-quintile excess {'v2019': -0.72, 'v2020': -0.37, 'v2021': -0.76} bp/day: no long-side signal); Rank IC [0.0155, 0.0146, 0.0187]; long bp [-0.72, -0.37, -0.76]; turnover 0.003
  [N186] VOL_COMMONALITY120 = -(ts_corr(ts_std(returns, 5), ts_std(mkt_ret, 5), 120))  -> accepted; Rank IC [-0.0307, -0.0158, -0.0122]; long bp [2.85, 1.88, 2.39]; turnover 0.003
  [N186] IDIO_ABS_MKT_CORR60 = -(ts_corr(abs((returns - mkt_ret)), abs(index_ret), 60))  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [-0.0095, -0.0037, -0.0125]
  [N186] ABSRET_BREADTH_EXTREME_CORR60 = -(ts_corr(abs(returns), abs((mkt_breadth - 0.5)), 60))  -> accepted; Rank IC [-0.0378, -0.0227, -0.0178]; long bp [5.17, 2.69, 3.25]; turnover 0.017
  [N187] LATE_SELL_FREQ60 = -(ts_mean(((vwap > delay(close, 1)) * (close < delay(close, 1))), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0064, -0.0042, 0.0055]
  [N187] LATE_BUY_FREQ60 = ts_mean(((vwap < delay(close, 1)) * (close > delay(close, 1))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0015, 0.0059, 0.0073]
  [N187] VWAP_UP_WEAK_CLOSE_FREQ60 = -(ts_mean(((vwap > delay(vwap, 1)) * (close < vwap)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0028, -0.0061, 0.0092]
  [N188] THIN_CRASH_FREQ120 = -(ts_mean(((returns < -0.04) * (dollar_volume < ts_median(dollar_volume, 60))), 120))  -> correlated (rank correlation 0.77 with THIN_INTRADAY_PLUNGE_FREQ120); Rank IC [0.0196, 0.0156, 0.0173]; long bp [0.21, 0.51, 6.77]; turnover 0.004
  [N188] THIN_INTRADAY_PLUNGE_FREQ120 = -(ts_mean(((low < (0.94 * delay(close, 1))) * (dollar_volume < ts_median(dollar_volume, 60))), 120))  -> accepted; Rank IC [0.0241, 0.0144, 0.0143]; long bp [0.83, 0.85, nan]; turnover 0.006
  [N188] WIDE_DOWN_FREQ120 = -(ts_mean(((returns < -0.03) * ((high / low) > ((1.5 * ts_median((high / low), 60)) - 0.5))), 120))  -> too_complex (size 20 / depth 9)
  [N189] WEEKLY_RET_DEPTHRANK_CORR120 = -(ts_corr(ts_sum(returns, 5), ts_rank((ts_mean(dollar_volume, 5) / (ts_mean((high / low), 5) - 0.999)), 20), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.001, -0.0005, -0.0035]
  [N189] DEPTH_AFTER_RET_CORR120 = ts_corr(delay(ts_sum(returns, 5), 5), pct_change((ts_mean(dollar_volume, 5) / (ts_mean((high / low), 5) - 0.999)), 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0045, -0.0067, 0.0026]
  [N189] WORSTDAY_DEPTH_CORR120 = -(ts_corr(ts_min(returns, 5), ts_rank((ts_mean(dollar_volume, 5) / (ts_mean((high / low), 5) - 0.999)), 60), 120))  -> accepted; Rank IC [-0.0175, -0.0161, -0.014]; long bp [2.65, 4.06, 5.06]; turnover 0.003
  [N190] LOUD_RET_VOLCHG_CORR120 = -(ts_corr(where((volume > ts_mean(volume, 20)), returns, 0), delta(ts_std(returns, 10), 5), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0107, -0.0035, 0.0134]
  [N190] LOUD_UP_VOLRISE_FREQ120 = -(ts_mean((((returns > mkt_ret) * (volume > (1.5 * ts_mean(volume, 20)))) * (ts_std(returns, 5) > ts_std(returns, 20))), 120))  -> accepted; Rank IC [0.034, 0.0184, 0.0185]; long bp [4.63, -0.36, 3.34]; turnover 0.006
  [N190] QUIET_DOWN_CALM_FREQ120 = ts_mean((((returns < mkt_ret) * (volume < ts_mean(volume, 20))) * (ts_std(returns, 5) < ts_std(returns, 20))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0089, -0.0095, 0.0059]

== Your task (round 20) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N74: Downside price-limit and crash events: stocks that often hit the down limit, crash by more than 5%, or touch near the up limit but fail to c | factors: ['-(ts_mean(limit_down, 120))', '-(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60))', '-(ts_mean((returns < -0.05), 60))']
   - 1 x mutate N43: Return-volatility co-movement (leverage effect): in normal stocks volatility rises when prices fall, but in speculative stocks volatility ri | factors: ['-(ts_corr(returns, ((high - low) / vwap), 60))', '-(ts_corr(delay(returns, 1), ((high - low) / vwap), 60))', '-(ts_corr(ts_sum(returns, 5), ts_std(returns, 5), 120))']
   - 1 x mutate N67: Instead of the size of returns on loud days, count the direction of volume expansion: how often volume increases on up days versus down days | factors: ['(ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60))', '-(ts_corr(sign((returns - mkt_ret)), sign(delta(dollar_volume, 1)), 120))', 'ts_mean(((returns > mkt_ret) * (dollar_volume < ts_median(dollar_volume, 20))), 60)']
   - 1 x crossover N43 x N21: [Return-volatility co-movement (leverage effect): in normal stocks volatility rises when pr] x [Returns made on high-volume days are attention-driven and reverse, while returns made on q]
   - 1 x crossover N74 x N21: [Downside price-limit and crash events: stocks that often hit the down limit, crash by more] x [Returns made on high-volume days are attention-driven and reverse, while returns made on q]
   - 1 x crossover N169 x N21: [Returns made when price impact is high (thin book) are fragile and reverse, while returns ] x [Returns made on high-volume days are attention-driven and reverse, while returns made on q]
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
