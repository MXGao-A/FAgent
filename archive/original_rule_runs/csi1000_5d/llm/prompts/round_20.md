You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 1000, rebalance every 5 days, replacing up to 10 names,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 1000 members on each day (point-in-time), daily bars.
- Target: return from the OPEN of day t+1 to the close of day t+5 (5 trading days held), from factors known at the close of day t.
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

== Library: 150 factors in 93 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, VMAX_RET_SIGN20, VOLW_RET_GAP20
  [4 FULL] IVOL60 = -(ts_std((returns - mkt_ret), 60)) | Rank IC [0.0567, 0.0572, 0.0645] | long bp [6.3, 8.11, 16.12] | turnover 0.004
        also: GAP_STD20, MKT_CORR60, LOG_DVOL60
  [4 FULL] TREND_SHARPE60 = (ts_slope(log(close), 60) / (ts_std(returns, 60) + 1e-12)) | Rank IC [-0.02, -0.0034, -0.0548] | long bp [6.15, -11.05, 17.18] | turnover 0.002
        also: ITAIL_ASYM60, FIP_ID60, EXCURSION_ASYM60
  [4 FULL] SKEW60 = -(ts_skew(returns, 60)) | Rank IC [0.0295, 0.0106, 0.0169] | long bp [9.65, -10.72, 5.19] | turnover 0.025
        also: UP_DOWN_IVOL60, RET_RANGE_CORR60, IDIO_DVOL_CHANGE_CORR60
  [4 FULL] RANGE_ABSRET60 = -((ts_mean(log((high / low)), 60) / (ts_mean(abs(returns), 60) + 1e-12))) | Rank IC [-0.0231, -0.0365, -0.0195] | long bp [4.63, 19.2, 4.36] | turnover 0.018
        also: RANGE_OVERLAP60, CLV_STD60, PREVCLOSE_STRADDLE60
  [4 FULL] HEAVYDAY_IVOL_SHARE60 = -((ts_std(where((dollar_volume > ts_median(dollar_volume, 60)), (returns - mkt_ret), 0), 60) / (ts_std((returns - mkt_ret), 60) + 1e-06))) | Rank IC [0.0198, 0.0149, 0.0526] | long bp [-1.78, -12.5, 21.32] | turnover 0.007
        also: IVOL_TREND120, ATTN_RANK_SLOPE120, MKT_CORR_TREND120
  [4 FULL] LIMIT_BALANCE250 = (ts_sum(limit_down, 250) - ts_sum(limit_up, 250)) | Rank IC [0.0374, 0.0441, 0.0265] | long bp [10.24, 10.05, 4.32] | turnover 0.003
        also: CONSEC_LIMITUP250, LIMITUP_FOLLOWTHRU250, POST_LIMITUP_VOL_JUMP230
  [4 FULL] UPVOL_PEAK_AGE120 = ts_argmax(where((returns > mkt_ret), dollar_volume, 0), 120) | Rank IC [-0.0405, -0.0241, -0.0417] | long bp [17.52, 3.21, 16.41] | turnover 0.037
        also: DOWNVOL_PEAK_AGE120, ATTN_RANKPEAK_AGE120, RISKADJ_ATTN_PEAK_AGE120
  [4 FULL] LIMIT_VAR_SHARE120 = -((ts_sum(where(((limit_up + limit_down) > 0.5), ((returns - mkt_ret) * (returns - mkt_ret)), 0), 120) / (ts_sum(((returns - mkt_ret) * (returns - mkt_ret)), 120) + 1e-06))) | Rank IC [0.0511, 0.0473, 0.0254] | long bp [9.85, 14.88, 8.61] | turnover 0.007
        also: LIMITUP_VOL_PEAK_AGE240, LIMITUP_HEAVY_RATIO230, SPIKE_DAY_BEST120
  [4 FULL] WHIPSAW_COUNT120 = -(ts_sum((((high / delay(close, 1)) > 1.04) * ((low / delay(close, 1)) < 0.96)), 120)) | Rank IC [0.0435, 0.0453, 0.0359] | long bp [nan, 0.66, nan] | turnover 0.006
        also: DIP_RECOVER_FREQ120, LOWER_SHADOW_FREQ120, SPIKE_DIP_RECOVER_SHARE120
  [3] VOL_AUTOCORR60 = -(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60)) | Rank IC [0.0232, 0.032, 0.0064] | long bp [11.76, 26.01, -11.24] | turnover 0.008
        also: VOL_TAIL_RATIO60, VOLW_IDIO_RATIO60
  [3] VOL_RESPONSE60 = -(ts_corr(delay(returns, 1), log((volume + 1)), 60)) | Rank IC [0.0348, 0.03, 0.026] | long bp [10.88, 10.84, -0.14] | turnover 0.03
        also: LEVERAGE_EFFECT60, UPSHOCK_RANGE_FEEDBACK60
  [3] MAXRET_AGE120 = ts_argmax((returns - mkt_ret), 120) | Rank IC [-0.0221, -0.0211, -0.0283] | long bp [-2.37, 12.52, 8.29] | turnover 0.034
        also: VWAP_JUMP_AGE120, BEST_IDIO_WEEK_AGE120
  [3] RANGE_MKT_SENS120 = -(ts_corr(((high - low) / close), abs(index_ret), 120)) | Rank IC [-0.0435, -0.0159, -0.0164] | long bp [17.4, -8.74, 12.61] | turnover 0.008
        also: SYS_VOL_SYNC120, VOL_MKT_ABS_CORR120
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5
  [2] DVOL_INSTAB20 = -(ts_std(log((dollar_volume + 1)), 20)) | Rank IC [0.0666, 0.0369, 0.0215] | long bp [23.03, 12.59, -6.27] | turnover 0.037
        also: PV_CORR20
  [2] BROKEN_LIMIT60 = -(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60)) | Rank IC [0.0429, 0.0465, 0.0465] | long bp [40.63, -4.76, nan] | turnover 0.012
        also: HEAVY_BROKEN_BOARD230
  [2] PRICE_RANGE_CORR60 = -(ts_corr(close, log((high / low)), 60)) | Rank IC [0.0496, 0.035, 0.017] | long bp [25.07, 14.94, -1.92] | turnover 0.011
        also: CLOSE_DVOL_CORR60
  [2] SPIKE_FADE120 = (ts_sum(where(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), (returns - mkt_ret), 0), 120) / (ts_sum(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), 120) + 1)) | Rank IC [-0.0304, -0.0106, -0.0294] | long bp [9.26, -9.86, 11.48] | turnover 0.013
        also: UPSHOCK_CLUSTER120
  [2] OPEN_ABOVE_HIGH60 = -(ts_mean((open > delay(high, 1)), 60)) | Rank IC [0.0194, 0.0165, 0.0166] | long bp [8.09, 7.78, 7.08] | turnover 0.014
        also: OPEN_INSIDE_RANGE60
  [2] WEEKLY_IVOL_PERSIST120 = -(ts_corr(ts_std((returns - mkt_ret), 5), delay(ts_std((returns - mkt_ret), 5), 5), 120)) | Rank IC [0.0231, 0.0314, 0.0084] | long bp [12.91, 17.78, -1.52] | turnover 0.003
        also: ATTN_LEADS_IVOL120
  [2] ATTN_SPIKE_COUNT120 = -(ts_sum((dollar_volume > (3 * ts_median(dollar_volume, 60))), 120)) | Rank IC [0.0421, 0.0264, 0.0305] | long bp [17.97, 14.9, 10.02] | turnover 0.002
        also: DVOL_CONCENTRATION120
  [2] SPIKE_DAY_IDIO120 = -((ts_sum(where((volume > (2 * ts_median(volume, 60))), (returns - mkt_ret), 0), 120) / (ts_sum((volume > (2 * ts_median(volume, 60))), 120) + 1))) | Rank IC [0.0321, 0.0168, 0.0284] | long bp [5.56, 1.05, 15.79] | turnover 0.017
        also: SPIKE_DIRECTION_BAL120
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] VMAX_AGE60 = ts_argmax(volume, 60) | Rank IC [-0.0454, -0.0179, -0.0245] | long bp [15.74, -4.47, 1.63] | turnover 0.061
  [1] LIMITDOWN_CNT60 = -(ts_sum(limit_down, 60)) | Rank IC [0.0193, 0.022, 0.0233] | long bp [nan, -65.11, nan] | turnover 0.014
  [1] DELAY_SHARE60 = (abs(ts_corr(returns, delay(mkt_ret, 1), 60)) / ((abs(ts_corr(returns, delay(mkt_ret, 1), 60)) + abs(ts_corr(returns, mkt_ret, 60))) + 1e-06)) | Rank IC [-0.0226, -0.0111, -0.0234] | long bp [10.62, -1.52, 9.7] | turnover 0.069
  [1] RANGE_VOLVOL60 = -((ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-12))) | Rank IC [0.0515, 0.0423, 0.0016] | long bp [30.76, 18.62, 8.16] | turnover 0.013
  [1] RANGE_VOL_CORR60 = -(ts_corr(log((high / low)), log((volume + 1)), 60)) | Rank IC [0.0416, 0.0264, 0.0125] | long bp [17.33, 7.19, 10.61] | turnover 0.017
  [1] HIGH_AGE120 = ts_argmax(high, 120) | Rank IC [-0.0289, -0.0062, -0.0286] | long bp [13.01, -9.09, 14.88] | turnover 0.032
  [1] VOL_CLUSTER60 = -(ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 60)) | Rank IC [0.0336, 0.0295, 0.0001] | long bp [18.97, 13.32, -8.75] | turnover 0.021
  [1] ATTN_RANK_STD60 = -(ts_std(rank(dollar_volume), 60)) | Rank IC [0.0379, 0.0402, 0.0089] | long bp [11.24, 10.13, -4.38] | turnover 0.004
  [1] VOL_GAP_CORR60 = -(ts_corr(delay(log((volume + 1)), 1), ((open / delay(close, 1)) - 1), 60)) | Rank IC [-0.0211, -0.0283, -0.0056] | long bp [-2.77, 13.77, 10.82] | turnover 0.024
  [1] IDIO_GAP_CONT60 = -(ts_corr(delay((returns - mkt_ret), 1), ((open / delay(close, 1)) - 1), 60)) | Rank IC [0.0196, 0.0226, 0.0121] | long bp [1.4, 1.21, -0.73] | turnover 0.021
  [1] NEAR_LIMITDOWN_CNT60 = -(ts_sum((((low / delay(close, 1)) < 0.92) * (1 - limit_down)), 60)) | Rank IC [0.0302, 0.0462, 0.0393] | long bp [14.3, 16.69, nan] | turnover 0.012
  [1] RANGE_PEAK_AGE120 = ts_argmax(((high - low) / delay(close, 1)), 120) | Rank IC [-0.0272, -0.0319, -0.0286] | long bp [5.74, 12.29, 12.69] | turnover 0.034
  [1] RANGE_ATTRACTS_DVOL60 = -(ts_corr(delay(((high - low) / close), 1), (dollar_volume / ts_mean(dollar_volume, 20)), 60)) | Rank IC [0.0359, 0.0318, 0.0161] | long bp [7.76, 10.61, -2.19] | turnover 0.022
  [1] CLOSE_VWAP_PREM60 = -(ts_mean(((close - vwap) / vwap), 60)) | Rank IC [0.0362, 0.0009, 0.0288] | long bp [23.84, -5.76, 17.25] | turnover 0.018
  [1] MINRET_AGE120 = ts_argmin((returns - mkt_ret), 120) | Rank IC [-0.0066, -0.0134, -0.0271] | long bp [-1.34, -0.88, 18.71] | turnover 0.033
  [1] WEEKLY_LEVERAGE120 = -(ts_corr(delay(pct_change(close, 5), 5), ts_std(returns, 5), 120)) | Rank IC [0.037, 0.0323, 0.0166] | long bp [15.18, 24.0, 5.15] | turnover 0.004
  [1] ILLIQ_REBUILD20_120 = (ts_mean((abs(returns) / (dollar_volume + 1)), 20) / (ts_mean((abs(returns) / (dollar_volume + 1)), 120) + 1e-12)) | Rank IC [0.0204, 0.0367, 0.0439] | long bp [-1.32, -0.67, 4.21] | turnover 0.014
  [1] QUIET_DAY_DRIFT60 = ts_mean(where((dollar_volume < ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 60) | Rank IC [0.0116, 0.0306, 0.0056] | long bp [-6.7, 20.56, -7.48] | turnover 0.018
  [1] CLOSE_PREM_PEAK_AGE120 = ts_argmax(((close - vwap) / vwap), 120) | Rank IC [-0.0241, -0.0259, -0.0249] | long bp [3.5, 15.44, 9.56] | turnover 0.034
  [1] SCALED_LEFT_TAIL120 = (ts_quantile((returns - mkt_ret), 120, 0.05) / (ts_std((returns - mkt_ret), 120) + 1e-06)) | Rank IC [-0.0255, -0.0129, -0.0295] | long bp [5.03, -14.97, 21.97] | turnover 0.02
  [1] GAPUP_PEAK_AGE120 = ts_argmax((open / delay(high, 1)), 120) | Rank IC [-0.0206, -0.017, -0.0224] | long bp [-3.06, 5.55, 7.6] | turnover 0.034
  [1] EARLY_LATE_CORR60 = ts_corr(((vwap - open) / open), ((close - vwap) / vwap), 60) | Rank IC [-0.0068, -0.0257, -0.0131] | long bp [0.0, 13.7, 6.81] | turnover 0.023
  [1] WEEKLY_RANGE_RET_CORR120 = ts_corr(pct_change(close, 5), ts_mean(((high - low) / vwap), 5), 120) | Rank IC [-0.0304, -0.0137, -0.0472] | long bp [9.89, -0.89, 22.9] | turnover 0.005
  [1] MONTHLY_SKEW200 = -(ts_skew(pct_change(close, 20), 200)) | Rank IC [0.0228, 0.028, 0.0193] | long bp [6.59, 13.58, -1.78] | turnover 0.002
  [1] VWAP_LOC_STD60 = -(ts_std(((vwap - low) / ((high - low) + 1e-06)), 60)) | Rank IC [0.019, 0.0172, 0.0248] | long bp [5.74, 6.86, 10.89] | turnover 0.011
  [1] AUCTION_VWAP_ASYM120 = (ts_std(min(((open / delay(vwap, 1)) - 1), 0), 120) / (ts_std(max(((open / delay(vwap, 1)) - 1), 0), 120) + 1e-06)) | Rank IC [0.0181, 0.0157, 0.0227] | long bp [-0.43, -8.02, 11.84] | turnover 0.013
  [1] WEEKLY_UP_TAIL120 = -((ts_max((pct_change(close, 5) - ts_sum(mkt_ret, 5)), 120) / (ts_std(returns, 120) + 1e-06))) | Rank IC [0.0483, 0.0225, 0.0313] | long bp [24.85, -2.0, 20.14] | turnover 0.012
  [1] ATTN_ABOVE_MEAN_FREQ60 = ts_mean((dollar_volume > ts_mean(dollar_volume, 20)), 60) | Rank IC [-0.0327, -0.0092, -0.0469] | long bp [11.77, -13.51, 6.77] | turnover 0.007
  [1] UNDERWATER_AREA120 = ts_mean(((close / ts_max(close, 60)) - 1), 120) | Rank IC [0.0276, 0.0482, 0.0025] | long bp [-1.87, 35.8, -6.33] | turnover 0.0
  [1] PEAK_WEEKVOL_AGE120 = ts_argmax(ts_std(returns, 5), 120) | Rank IC [-0.0133, -0.0268, -0.0302] | long bp [-1.77, 8.75, 12.84] | turnover 0.034
  [1] DOWN_RANGE_PEAK_AGE120 = ts_argmax(where((returns < mkt_ret), ((high - low) / vwap), 0), 120) | Rank IC [-0.0184, -0.0202, -0.0303] | long bp [5.67, 16.42, 13.82] | turnover 0.033
  [1] UPSIDE_DOM_AGE120 = ts_argmax((ts_std(max((returns - mkt_ret), 0), 20) / (ts_std(min((returns - mkt_ret), 0), 20) + 1e-06)), 120) | Rank IC [-0.0292, -0.0176, -0.0194] | long bp [6.72, -3.39, 2.93] | turnover 0.032
  [1] PRICE_POS_DVOL_CORR120 = -(ts_corr(ts_rank(close, 20), dollar_volume, 120)) | Rank IC [0.0192, 0.0217, 0.016] | long bp [5.95, 14.84, 4.75] | turnover 0.003
  [1] VOL_OF_VOL120 = -((ts_std(ts_std(returns, 5), 120) / (ts_mean(ts_std(returns, 5), 120) + 1e-06))) | Rank IC [0.0336, 0.0166, 0.0025] | long bp [21.17, 13.64, 4.97] | turnover 0.002
  [1] MKT_CORR_INSTAB120 = -(ts_std(ts_corr(returns, mkt_ret, 20), 120)) | Rank IC [0.0283, 0.0108, 0.0098] | long bp [8.88, -0.74, 0.08] | turnover 0.001
  [1] ATTN_RISK_COUPLING120 = -(ts_corr(dollar_volume, ts_std(returns, 5), 120)) | Rank IC [0.0294, 0.007, 0.0111] | long bp [12.49, -8.57, 5.63] | turnover 0.005
  [1] LIMITUP_RECENT_SHARE = -((ts_sum(limit_up, 20) / (ts_sum(limit_up, 250) + 1))) | Rank IC [0.0691, 0.0391, 0.0367] | long bp [nan, nan, nan] | turnover 0.044
  [1] TAIL_ASYM_PEAK_AGE120 = ts_argmax((ts_quantile((returns - mkt_ret), 20, 0.9) + ts_quantile((returns - mkt_ret), 20, 0.1)), 120) | Rank IC [-0.0304, -0.0205, -0.0311] | long bp [14.23, 1.88, 15.29] | turnover 0.032
  [1] EFFICIENCY_RATIO20 = (abs(delta(close, 20)) / (ts_sum(abs(delta(close, 1)), 20) + 1e-06)) | Rank IC [-0.0353, -0.021, -0.0128] | long bp [18.11, 14.04, 13.42] | turnover 0.196
  [1] GAPUP_FADE60 = -(ts_mean(((open > delay(close, 1)) * (close < open)), 60)) | Rank IC [-0.0276, -0.0174, -0.013] | long bp [7.73, 7.86, 6.24] | turnover 0.012
  [1] GAPDOWN_RECOVER60 = ts_mean(((open < delay(close, 1)) * (close > open)), 60) | Rank IC [-0.0198, -0.0133, -0.0181] | long bp [6.83, 4.24, 8.45] | turnover 0.013
  [1] LIMITDOWN_REBOUND250 = (ts_sum(where((delay(limit_down, 1) > 0.5), (returns - mkt_ret), 0), 250) / (ts_sum(delay(limit_down, 1), 250) + 1)) | Rank IC [0.0181, 0.0175, 0.0103] | long bp [4.85, 7.04, 15.91] | turnover 0.007
  [1] OVN_MOVE_SHARE60 = -((ts_sum(abs((open - delay(close, 1))), 60) / (ts_sum((high - low), 60) + 1e-06))) | Rank IC [0.0329, 0.0336, 0.0124] | long bp [12.47, 24.1, -5.4] | turnover 0.012
  [1] LIMITDOWN_HEAVY_RATIO230 = (ts_sum(where((limit_down > 0.5), (volume / (ts_mean(volume, 20) + 1)), 0), 230) / (ts_sum(limit_down, 230) + 1)) | Rank IC [-0.0184, -0.0203, -0.0089] | long bp [-3.39, -0.4, 22.25] | turnover 0.005
  [1] SURGE_FAIL_FREQ120 = -(ts_mean((((high / delay(close, 1)) > 1.05) * (returns < 0)), 120)) | Rank IC [0.0296, 0.0301, 0.0289] | long bp [nan, nan, nan] | turnover 0.008
  [1] QUIET_UPDAY_SHARE60 = ts_mean(((returns > mkt_ret) * (volume < ts_median(volume, 20))), 60) | Rank IC [0.0335, 0.0213, 0.0168] | long bp [6.98, 8.08, -0.05] | turnover 0.015
  [1] WEEKLY_SURGE_FAIL120 = -(ts_mean((((ts_max(high, 5) / delay(close, 5)) > 1.1) * (pct_change(close, 5) < 0)), 120)) | Rank IC [0.0369, 0.0412, 0.0253] | long bp [nan, 11.35, nan] | turnover 0.006
  [1] WEEKLY_DIP_RECOVER120 = -(ts_mean((((ts_min(low, 5) / delay(close, 5)) < 0.9) * (pct_change(close, 5) > 0)), 120)) | Rank IC [0.0336, 0.036, 0.0299] | long bp [nan, nan, nan] | turnover 0.006
  [1] WEAKMKT_LIMITUP_SHARE250 = (ts_sum((limit_up * (index_ret < 0)), 250) / (ts_sum(limit_up, 250) + 1)) | Rank IC [-0.0304, -0.0316, -0.0128] | long bp [nan, nan, nan] | turnover 0.005
  [1] POST_BOARD_VOL_SHRINK250 = (ts_sum(where((delay(limit_up, 1) > 0.5), (volume < delay(volume, 1)), 0), 250) / (ts_sum(delay(limit_up, 1), 250) + 1)) | Rank IC [-0.0165, -0.0191, -0.0193] | long bp [nan, 11.79, 9.06] | turnover 0.006
  [1] POST_UPSHOCK_WEEK240 = -((ts_sum(where(((delay(returns, 5) - delay(mkt_ret, 5)) > 0.05), (pct_change(close, 5) - ts_sum(mkt_ret, 5)), 0), 240) / (ts_sum(((delay(returns, 5) - delay(mkt_ret, 5)) > 0.05), 240) + 1))) | Rank IC [0.0122, 0.0055, 0.0314] | long bp [0.03, -8.14, 9.01] | turnover 0.005
  [1] SPIKE_DAY_WORST120 = ts_min(where((dollar_volume > (2 * ts_median(dollar_volume, 60))), (returns - mkt_ret), 0), 120) | Rank IC [0.0384, 0.0377, 0.0347] | long bp [8.55, 10.78, 10.68] | turnover 0.009
  [1] PANIC_DAY_RECOVERY120 = (ts_sum(where((index_ret < -0.015), ((close - low) / delay(close, 1)), 0), 120) / (ts_sum((index_ret < -0.015), 120) + 1)) | Rank IC [-0.0297, -0.0267, -0.0427] | long bp [2.36, -1.8, 14.56] | turnover 0.006
  [1] WEEKLY_VOL_CONC60 = -(ts_mean((ts_max(volume, 5) / (ts_sum(volume, 5) + 1)), 60)) | Rank IC [0.0331, 0.0291, 0.0146] | long bp [13.62, 9.73, 6.76] | turnover 0.004
  [1] POST_LIMITDOWN_VOL_JUMP250 = -((ts_sum(where((delay(limit_down, 1) > 0.5), (volume / (delay(volume, 1) + 1)), 0), 250) / (ts_sum(delay(limit_down, 1), 250) + 1))) | Rank IC [0.0319, 0.0189, 0.0176] | long bp [-0.89, -0.71, 61.04] | turnover 0.007
  [1] MONTHLY_IDIO_TROUGH200 = ts_min((pct_change(close, 20) - ts_sum(mkt_ret, 20)), 200) | Rank IC [0.0197, 0.0313, 0.0219] | long bp [-2.42, 10.86, -3.92] | turnover 0.003
  [1] SPIKE_WORST_AGE120 = ts_argmin(where((dollar_volume > (2 * ts_median(dollar_volume, 60))), (returns - mkt_ret), 0), 120) | Rank IC [-0.0184, -0.0197, -0.0289] | long bp [6.41, 3.65, 13.31] | turnover 0.034
  [1] STYLE_CORR_SHIFT20_120 = (ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 20) - ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)) | Rank IC [-0.0365, -0.0234, -0.0036] | long bp [22.43, 14.25, -9.55] | turnover 0.048
  [1] HEAVY_RANGE_ASYM120 = (ts_sum(where(((returns > 0) * (dollar_volume > ts_median(dollar_volume, 60))), ((high / low) - 1), 0), 120) / (ts_sum(where(((returns < 0) * (dollar_volume > ts_median(dollar_volume, 60))), ((high / low) - 1), 0), 120) + 1e-06)) | Rank IC [-0.0277, -0.0094, -0.0257] | long bp [8.45, -3.3, 7.06] | turnover 0.015
  [1] NEARBOARD_ATTN120 = -(ts_mean(where(((returns > 0.07) * (1 - limit_up)), (volume / (ts_mean(volume, 20) + 1)), 0), 120)) | Rank IC [0.0148, 0.0099, 0.0366] | long bp [7.68, -2.37, 1.39] | turnover 0.005
  [1] BOARD_LATE_SEAL250 = -((ts_sum(where((limit_up > 0.5), ((close - vwap) / vwap), 0), 250) / (ts_sum(limit_up, 250) + 1))) | Rank IC [0.0354, 0.041, 0.0276] | long bp [6.08, 15.13, 6.67] | turnover 0.005
  [1] DIP_REBOUND_FREQ120 = ts_mean((((delay(returns, 1) - delay(mkt_ret, 1)) < -0.03) * ((returns - mkt_ret) > 0.03)), 120) | Rank IC [-0.0248, -0.0322, -0.037] | long bp [nan, -0.96, 10.28] | turnover 0.005
  [1] SELLOFF_LIQUIDITY120 = (ts_sum(where((mkt_breadth < 0.3), (dollar_volume / ts_mean(dollar_volume, 20)), 0), 120) / (ts_sum((mkt_breadth < 0.3), 120) + 1)) | Rank IC [-0.0327, -0.0248, -0.0279] | long bp [1.12, -1.33, 15.01] | turnover 0.009
  [1] VOL_CONFIRMED_REVERSAL5 = -((pct_change(close, 5) * ((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)) - 1))) | Rank IC [0.0392, 0.0145, 0.0133] | long bp [10.17, -5.22, 9.07] | turnover 0.334

== Hypothesis tree (most recent 40 nodes) ==
  N151 (explore, parent R, round 16): Volume-weighted versus equal-weighted returns: when a stock's gains come on its heaviest-volume days, the move is driven | tried 3, accepted 1, best |IC| 0.0368
      notes: Only VOLW_RET_GAP20 was accepted (IC 0.053/0.021/0.028), and its long bp was negative in 2020-21. The 60-day dollar-volume version and the up-day dollar-volume share had stable IC but were short-only. Volume-weighted return gaps mostly find losers.
  N152 (explore, parent R, round 16): Trend linearity and deviation from trend: stocks whose prices move along very linear paths attract trend-following retai | tried 3, accepted 0, best |IC| 0.0184
      notes: Trend R-squared, trend residual z-score and trendiness frequency all flipped sign with |IC| < 0.06. Trend linearity is not priced. Abandon.
  N153 (explore, parent R, round 16): Yearly price anchors: investors anchor on the 52-week high and low. Stocks near their yearly high are underreacted-to wi | tried 3, accepted 0, best |IC| 0.0326
      notes: The gap to the 52-week high and its vol-adjusted version flipped sign; the run-up from the 52-week low had IC 0.04/0.007/0.05 but was short-only. Yearly anchors do not help the long side.
  N154 (explore, parent R, round 16): Session (open-to-close) return structure: stocks that persistently rise during the continuous session are bid by intrada | tried 3, accepted 0, best |IC| 0.0392
      notes: White-candle frequency was short-only, intraday Sharpe was 0.83 correlated with EXCURSION_ASYM60 and intraday variance share was near zero. Session return structure is already covered.
  N155 (mutate, parent N111, round 16): Instead of limit boards, this node tests the weekly aftermath of large non-limit idiosyncratic shocks: big idio drops th | tried 3, accepted 1, best |IC| 0.0164
      notes: Only the post-upshock week was accepted, with weak IC (0.012/0.006/0.031). The post-downshock and next-session versions flipped sign. Shock aftermath is thin.
  N156 (mutate, parent N30, round 16): Instead of asymmetric daily idio risk, this node tests monthly-scale return dynamics: stocks whose monthly idio returns  | tried 3, accepted 0, best |IC| 0.0070
      notes: Monthly autocorrelation, week-versus-month correlation and monthly reversal frequency were all near zero and unstable. Monthly return dynamics are dead. Abandon.
  N157 (mutate, parent N145, round 16): This node moves the whipsaw idea from daily to weekly swings: stocks that surge more than 10% within a week but end the  | tried 3, accepted 2, best |IC| 0.0400
      notes: Weekly surge-fail and dip-recover were accepted (IC 0.025-0.041 every year). Weekly probe excess had stable IC but was short-only. Whipsaw works at the weekly scale too.
  N158 (crossover, parent N30, round 16): Low-risk winners have upside idiosyncratic moves that do not depend on attention spikes and downside moves that happen q | tried 3, accepted 0, best |IC| 0.0329
      notes: Spike upside share was strong but 0.77 correlated with ATTN_SPIKE_COUNT120; the quiet-day downside share was weak and the quiet upside tail was unstable. Splitting by attention adds little beyond spike counts.
  N159 (crossover, parent N111, round 16): The context of a limit-up board shows whether it is news or speculation. Boards in previously neglected stocks or on dow | tried 3, accepted 2, best |IC| 0.0249
      notes: Weak-market limit-up share and post-board volume shrink were accepted (IC 0.013-0.032); the neglected-stock limit-up share flipped sign. Board context helps, but the IC is modest.
  N160 (crossover, parent N111, round 16): Limit events shape the asymmetric risk profile. Stocks that give back heavily in the week after a limit-up, or whose dow | tried 3, accepted 0, best |IC| 0.0328
      notes: Post-board giveback was crowded into the full LIMIT_BALANCE250 family, the limit-down downside share was 0.74 correlated with LIMITDOWN_HEAVY_RATIO230 and the non-board semi ratio flipped sign. Limit x asymmetry is saturated.
  N161 (explore, parent R, round 17): Tail heaviness separate from variance and skew: stocks whose idiosyncratic returns come in rare, concentrated jumps (hig | tried 3, accepted 0, best |IC| 0.0301
      notes: Idio kurtosis was 0.89 correlated with UP_DOWN_IVOL60 and weekly kurtosis 0.80 with WEEKLY_UP_TAIL120; jump concentration was unstable. Tail heaviness is skew/vol in disguise. Abandon.
  N162 (explore, parent R, round 17): Open location relative to the previous day's full range: opens below yesterday's low show overnight capitulation, opens  | tried 3, accepted 1, best |IC| 0.0229
      notes: Open-inside-range was accepted (IC 0.025/0.034/0.008, long bp negative in 2021); open-below-low flipped sign and gap-up fill was -0.75 correlated with GAPUP_FADE60. Open location vein is thin.
  N163 (explore, parent R, round 17): Attention regime and its weekly burstiness: stocks whose recent traded value is high relative to their own half-year nor | tried 3, accepted 1, best |IC| 0.0405
      notes: Weekly volume concentration was accepted with positive long bp every year; 20/120 dollar-volume regime and 240-day volume percentile had good IC but were short-only. Attention level finds losers, attention burstiness finds winners.
  N164 (explore, parent R, round 17): Conditional performance on large index moves: stocks that hold up on index down days and do not over-capture index up da | tried 3, accepted 0, best |IC| 0.0166
      notes: Down-market resilience and beta asymmetry flipped sign; up-market capture was short-only. Conditional index-move performance is not priced. Abandon.
  N165 (mutate, parent N111, round 17): Instead of discrete limit boards, this node tests streaks of consecutive idiosyncratic outperformance or underperformanc | tried 3, accepted 0, best |IC| 0.0105
      notes: Three-day idio up/down streak frequencies flipped sign and streak recency was weak (0.011). Streaks are dead. Abandon.
  N166 (mutate, parent N30, round 17): Instead of the up/down asymmetry of idio risk, this node tests the volatility term structure: stocks whose short-horizon | tried 3, accepted 0, best |IC| 0.0394
      notes: Short/long idio vol, range and VWAP-move term structures all had stable IC (0.02-0.057) but were short-only every year. Vol term structure only identifies losers.
  N167 (mutate, parent N145, round 17): Instead of the stock's own whipsaws, this node tests intraday behaviour on market panic and euphoria days: stocks that r | tried 3, accepted 1, best |IC| 0.0330
      notes: Panic-day recovery was accepted (IC -0.030/-0.027/-0.043); euphoria giveback and panic-day depth had stable IC but were short-only. Market-stress conditioning works only for the recovery side.
  N168 (crossover, parent N30, round 17): Attention timing meets asymmetric idio risk: whether a stock's attention peak preceded or followed its best idio day, ho | tried 3, accepted 1, best |IC| 0.0369
      notes: Spike-day worst idio return was accepted with steady IC (~0.035-0.038) and positive long bp every year; attention-peak lead was a structural copy of MAXRET_AGE120 and attention-day skew was weak. Extremes on spike days are productive.
  N169 (crossover, parent N14, round 17): Attention spikes and limit events: whether volume spikes are limit-driven, whether attention stays elevated in the weeks | tried 3, accepted 1, best |IC| 0.0372
      notes: Post limit-down volume jump was accepted; limit-driven spike share was 0.82 correlated with LIMIT_VAR_SHARE120 and the post-board persistence factor exceeded the look-back limit.
  N170 (crossover, parent N111, round 17): How often large idiosyncratic moves lock the limit: the share of big up moves that hit the board measures board-chasing  | tried 3, accepted 0, best |IC| 0.0402
      notes: Board lock rate was crowded into the full LIMIT_BALANCE250 family, down lock rate was unstable and post-board variance share was 0.74 correlated with POST_LIMITUP_VOL_JUMP230. Limit vein is saturated; stop.
  N171 (explore, parent R, round 18): Serial dependence of daily returns: stocks with strongly negative return autocovariance (Roll-type bounce) or low varian | tried 3, accepted 0, best |IC| 0.0228
      notes: Roll spread was unstable, idio autocorrelation was 0.74 correlated with UPSHOCK_CLUSTER120 and the variance ratio was weak. Serial dependence is already covered or not priced. Abandon.
  N172 (explore, parent R, round 18): Listing seasoning: recently listed stocks carry a speculative premium, high volatility and retail attention that decays  | tried 3, accepted 0, best |IC| 0.0473
      notes: Listing age and the young-stock run-up were weak (|IC| < 0.015); the age-scaled vol penalty was 0.80 correlated with IVOL60. Seasoning is low vol in disguise. Abandon.
  N173 (explore, parent R, round 18): Candle shadow balance: persistent long upper shadows (especially on heavy volume) mark overhead supply and distribution, | tried 3, accepted 1, best |IC| 0.0507
      notes: Lower-shadow frequency was accepted (IC -0.036/-0.037/-0.043). Shadow balance and heavy-day upper shadows had stable IC but were short-only. Upper shadows find losers; only lower-shadow frequency helps.
  N174 (explore, parent R, round 18): Large-versus-small style exposure inside the pool: the benchmark index is cap-weighted while mkt_ret is equal-weighted,  | tried 3, accepted 1, best |IC| 0.0212
      notes: Style-correlation shift (20 vs 120 days) was accepted, but IC fades to -0.004 in 2021; style correlation and style beta levels flipped sign. Style exposure is fragile.
  N175 (mutate, parent N111, round 18): Instead of discrete limit boards, this node tests the consistency of relative strength at weekly and monthly scales: ste | tried 3, accepted 1, best |IC| 0.0306
      notes: Monthly idio trough was accepted (IC 0.020/0.031/0.022, long bp mixed); weekly win rate flipped and rank stability crowded into the IVOL60 family. Relative-strength consistency is thin.
  N176 (mutate, parent N30, round 18): Instead of daily asymmetric idio risk, this node tests annual return and attention seasonality: stocks repeat their rela | tried 3, accepted 0, best |IC| 0.0255
      notes: Annual return seasonality flipped sign and seasonal attention was short-only. Seasonality is dead in CSI 1000. Abandon.
  N177 (mutate, parent N145, round 18): Instead of single-day intraday whipsaws, this node tests the shape of multi-day price paths: whether weekly peaks tend t | tried 3, accepted 0, best |IC| 0.0187
      notes: Weekly peak/trough timing and path order were weak, unstable or short-only. Multi-day path shape is not priced. Abandon.
  N178 (crossover, parent N130, round 18): Attention-driven volatility feedback: when heavy-volume up days carry much larger ranges than heavy-volume down days, or | tried 3, accepted 2, best |IC| 0.0310
      notes: Heavy-day range asymmetry and near-board attention were accepted with modest IC; post-upshock range crowded into the full LIMIT_VAR_SHARE120 family.
  N179 (crossover, parent N30, round 18): Asymmetric idio risk on attention versus quiet days: low-risk winners have no lottery-like upside on volume spikes, no h | tried 3, accepted 2, best |IC| 0.0456
      notes: Spike-day best idio return was accepted with strong steady IC (0.050/0.044/0.043) and positive long bp every year; spike-worst age was also accepted. The quiet-day worst crowded into WHIPSAW_COUNT120. Extremes on attention days are a productive vein.
  N180 (crossover, parent N145, round 18): Whipsaws on attention days: when volume spikes coincide with failed surges or weak closes, retail chasers are being sold | tried 3, accepted 1, best |IC| 0.0379
      notes: Spike-day dip-recover share was accepted (IC ~-0.036 to -0.041); the surge-fail share was -0.84 correlated with SURGE_FAIL_FREQ120 and the weak-close share flipped. Whipsaw on attention days mostly repeats plain whipsaw counts.
  N181 (explore, parent R, round 19): Overnight versus intraday tug of war: in A-shares retail traders buy at the open (overnight gains) while institutions tr | tried 3, accepted 0, best |IC| 0.0366
  N182 (explore, parent R, round 19): Flow sensitivity to market breadth: stocks whose trading activity surges when the market broadly rises are traded by mom | tried 3, accepted 1, best |IC| 0.0285
  N183 (explore, parent R, round 19): Where in the daily range volume trades: when VWAP sits below the range midpoint, most volume trades near the lows (accum | tried 3, accepted 0, best |IC| 0.0235
  N184 (explore, parent R, round 19): Opening auction mispricing against the session VWAP: stocks whose open price is regularly above the day's VWAP are overp | tried 3, accepted 0, best |IC| 0.0401
  N185 (mutate, parent N111, round 19): Instead of stock-level limit events, this node tests market-wide breadth events: stocks that rise when the market is bro | tried 3, accepted 0, best |IC| 0.0183
  N186 (mutate, parent N30, round 19): Instead of the up/down shape of idio risk, this node tests liquidity through volume-induced reversals (Pastor-Stambaugh) | tried 3, accepted 1, best |IC| 0.0223
  N187 (mutate, parent N145, round 19): Instead of swings within one session, this node tests two-day reversals: a big idio up day followed by a big idio down d | tried 3, accepted 1, best |IC| 0.0449
  N188 (crossover, parent N111, round 19): Attention build-up before limit events: limit-ups preceded by rising traded value are pumped speculation that fades, lim | tried 3, accepted 0, best |IC| 0.0401
  N189 (crossover, parent N30, round 19): The quality of limit-up boards: one-price boards with a narrow intraday range and early sealing are news-driven, while b | tried 3, accepted 1, best |IC| 0.0347
  N190 (crossover, parent N30, round 19): Jumps measured in units of the prevailing volatility: lottery-like stocks print idio up days that are many sigmas above  | tried 3, accepted 0, best |IC| 0.0203

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((close / open) - 1)
  ((high - low) + 1e-06)
  ((high - low) / close)
  ((high - low) / vwap)
  ((open / delay(close, 1)) - 1)
  (2 * ts_median(dollar_volume, 60))
  (delay(returns, 1) - delay(mkt_ret, 1))
  (dollar_volume / ts_mean(dollar_volume, 20))
  (dollar_volume > (2 * ts_median(dollar_volume, 60)))
  (open / delay(close, 1))
  (pct_change(close, 5) - ts_sum(mkt_ret, 5))
  abs((returns - mkt_ret))
  log((high / low))
  max((returns - mkt_ret), 0)

== Ledger: 570 candidates: unstable 178, accepted 130, weak 81, short_only 73, correlated 41, crowded 34, unoriginal 17, invalid 9, too_complex 5, empty 1, repeat 1 ==

== Previous round (19) ==
  [N181] OVN_INTRA_CORR60 = ts_corr((log(open) - delay(log(close), 1)), (log(close) - log(open)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0135, 0.0016, -0.0043]
  [N181] OVN_DRIFT60 = -(ts_sum((log(open) - delay(log(close), 1)), 60))  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [-0.0165, -0.015, -0.0073]
  [N181] INTRA_OVN_SPREAD60 = (ts_sum((log(close) - log(open)), 60) - ts_sum((log(open) - delay(log(close), 1)), 60))  -> correlated (rank correlation -0.76 with EXCURSION_ASYM60); Rank IC [-0.0441, -0.0225, -0.0433]; long bp [11.2, -0.56, 11.05]; turnover 0.016
  [N182] FLOW_BREADTH_CORR120 = -(ts_corr((dollar_volume / ts_mean(dollar_volume, 20)), mkt_breadth, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0366, -0.0398, 0.011]
  [N182] ATTN_RANK_MKT_CORR120 = -(ts_corr(rank(dollar_volume), mkt_ret, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0112, -0.0087, 0.0227]
  [N182] SELLOFF_LIQUIDITY120 = (ts_sum(where((mkt_breadth < 0.3), (dollar_volume / ts_mean(dollar_volume, 20)), 0), 120) / (ts_sum((mkt_breadth < 0.3), 120) + 1))  -> accepted; Rank IC [-0.0327, -0.0248, -0.0279]; long bp [1.12, -1.33, 15.01]; turnover 0.009
  [N183] VWAP_MID_BIAS60 = -(ts_mean(((vwap - ((high + low) / 2)) / close), 60))  -> short_only (top-quintile excess {'v2019': 1.94, 'v2020': -12.43, 'v2021': 4.42} bp/day: no long-side signal); Rank IC [0.0122, 0.0063, 0.0266]; long bp [1.94, -12.43, 4.42]; turnover 0.017
  [N183] HEAVY_VWAP_MID_BIAS60 = -(ts_mean(where((dollar_volume > ts_median(dollar_volume, 20)), ((vwap - ((high + low) / 2)) / close), 0), 60))  -> short_only (top-quintile excess {'v2019': 0.62, 'v2020': -9.64, 'v2021': 6.23} bp/day: no long-side signal); Rank IC [0.0209, 0.0149, 0.0348]; long bp [0.62, -9.64, 6.23]; turnover 0.019
  [N183] VWAP_MID_RET_CORR60 = -(ts_corr(((vwap - ((high + low) / 2)) / close), (returns - mkt_ret), 60))  -> weak (mean |Rank IC| 0.0137 < 0.015); Rank IC [0.0072, 0.0059, 0.0279]
  [N184] OPEN_VWAP_PREM60 = -(ts_mean(((open - vwap) / vwap), 60))  -> repeat (already tested in an earlier round); Rank IC [-0.0426, -0.0274, -0.0503]; long bp [6.42, -4.28, 9.18]; turnover 0.016
  [N184] OPEN_VWAP_PREM_FREQ60 = -(ts_mean((((open - vwap) / vwap) > 0.01), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0031, 0.022, 0.0216]
  [N184] OPEN_PREM_ATTN_CORR60 = -(ts_corr(((open - vwap) / vwap), (dollar_volume / ts_mean(dollar_volume, 20)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0187, 0.0043, -0.0226]
  [N185] LOWBREADTH_UP_SHARE120 = (ts_sum(((returns > 0) * (mkt_breadth < 0.3)), 120) / (ts_sum((mkt_breadth < 0.3), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0193, 0.0007, -0.0364]
  [N185] HIGHBREADTH_DOWN_SHARE120 = -((ts_sum(((returns < 0) * (mkt_breadth > 0.7)), 120) / (ts_sum((mkt_breadth > 0.7), 120) + 1)))  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC [0.014, 0.0048, 0.0257]
  [N185] BREADTH_IDIO_CORR120 = -(ts_corr((returns - mkt_ret), mkt_breadth, 120))  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [0.0026, 0.0264, 0.001]
  [N186] PS_FLOW_REVERSAL120 = -(ts_corr((returns - mkt_ret), delay((sign((returns - mkt_ret)) * (dollar_volume / ts_mean(dollar_volume, 20))), 1), 120))  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [0.0189, 0.0082, 0.0142]
  [N186] VOL_CONFIRMED_REVERSAL5 = -((pct_change(close, 5) * ((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)) - 1)))  -> accepted; Rank IC [0.0392, 0.0145, 0.0133]; long bp [10.17, -5.22, 9.07]; turnover 0.334
  [N186] ATTN_WEIGHTED_REVERSAL60 = -(ts_corr((returns - mkt_ret), delay(((returns - mkt_ret) * rank(dollar_volume)), 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0055, -0.0108, -0.0045]
  [N187] SPIKE_REVERSE_FREQ120 = -(ts_mean((((delay(returns, 1) - delay(mkt_ret, 1)) > 0.03) * ((returns - mkt_ret) < -0.03)), 120))  -> crowded (family IVOL60 already has 4 members (corr 0.51 with IVOL60)); Rank IC [0.044, 0.0392, 0.036]; long bp [13.57, 15.17, -1.76]; turnover 0.005
  [N187] DIP_REBOUND_FREQ120 = ts_mean((((delay(returns, 1) - delay(mkt_ret, 1)) < -0.03) * ((returns - mkt_ret) > 0.03)), 120)  -> accepted; Rank IC [-0.0248, -0.0322, -0.037]; long bp [nan, -0.96, 10.28]; turnover 0.005
  [N187] REVERSAL_PAIR_FREQ120 = -(ts_mean((((returns - mkt_ret) * (delay(returns, 1) - delay(mkt_ret, 1))) < -0.0009), 120))  -> crowded (family IVOL60 already has 4 members (corr 0.68 with IVOL60)); Rank IC [0.0435, 0.0431, 0.048]; long bp [4.16, 9.05, 2.2]; turnover 0.002
  [N188] PREBOARD_ATTN250 = -((ts_sum(where((limit_up > 0.5), (delay(dollar_volume, 1) / ts_mean(dollar_volume, 60)), 0), 250) / (ts_sum(limit_up, 250) + 1)))  -> invalid (look-back 310 > 252 days)
  [N188] HEAVY_LIMITDOWN_AGE240 = ts_argmax((limit_down * (dollar_volume / ts_mean(dollar_volume, 20))), 240)  -> invalid (look-back 260 > 252 days)
  [N188] BOARD_PER_SPIKE120 = (ts_sum(limit_up, 120) / (ts_sum((dollar_volume > (2 * ts_median(dollar_volume, 60))), 120) + 1))  -> correlated (rank correlation -0.79 with LIMIT_VAR_SHARE120); Rank IC [-0.0512, -0.0431, -0.0259]; long bp [19.74, 15.76, 40.98]; turnover 0.008
  [N189] BOARD_RANGE_RATIO250 = -(((ts_sum(where((limit_up > 0.5), ((high / low) - 1), 0), 250) / (ts_sum(limit_up, 250) + 1)) / (ts_mean(((high / low) - 1), 250) + 1e-06)))  -> correlated (rank correlation 0.79 with BOARD_LATE_SEAL250); Rank IC [0.0301, 0.0206, 0.0034]; long bp [5.55, 7.75, 2.96]; turnover 0.005
  [N189] BOARD_LATE_SEAL250 = -((ts_sum(where((limit_up > 0.5), ((close - vwap) / vwap), 0), 250) / (ts_sum(limit_up, 250) + 1)))  -> accepted; Rank IC [0.0354, 0.041, 0.0276]; long bp [6.08, 15.13, 6.67]; turnover 0.005
  [N189] POST_BOARD_DOWNSIDE250 = (ts_sum(where((delay(ts_sum(limit_up, 5), 1) > 0.5), (min(returns, mkt_ret) - mkt_ret), 0), 250) / (ts_sum((delay(ts_sum(limit_up, 5), 1) > 0.5), 250) + 1))  -> invalid (look-back 256 > 252 days)
  [N190] SIGMA_JUMP_MAX120 = -(ts_max(((returns - mkt_ret) / (delay(ts_std(returns, 20), 1) + 0.0001)), 120))  -> crowded (family LIMIT_VAR_SHARE120 already has 4 members (corr 0.52 with SPIKE_DAY_BEST120)); Rank IC [0.0339, 0.0109, 0.0162]; long bp [18.77, -5.35, 12.21]; turnover 0.011
  [N190] SIGMA_JUMP_MIN120 = ts_min(((returns - mkt_ret) / (delay(ts_std(returns, 20), 1) + 0.0001)), 120)  -> weak (mean |Rank IC| 0.0096 < 0.015); Rank IC [0.012, 0.0155, 0.0013]
  [N190] RANGE_SURPRISE_DIRECTION120 = -(ts_corr((returns - mkt_ret), (((high - low) / close) / (delay(ts_mean(((high - low) / close), 20), 1) + 0.0001)), 120))  -> too_complex (size 23 / depth 9)

== Your task (round 20) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N111: Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that are not followed through reveal speculative board-c | factors: ['(ts_sum(where((delay(limit_up, 1) > 0.5), (returns - mkt_ret), 0), 250) / (ts_sum(delay(limit_up, 1), 250) + 1))', '-(ts_sum((limit_up * delay(limit_up, 1)), 250))', '-((ts_sum(limit_up, 20) / (ts_sum(limit_up, 250) + 1)))']
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N145: Intraday whipsaw below the board: large intraday swings that fail (surge then close down) or recover (crash then close up) reveal speculativ | factors: ['-(ts_mean((((high / delay(close, 1)) > 1.05) * (returns < 0)), 120))', 'ts_mean((((low / delay(close, 1)) < 0.96) * (returns > 0)), 120)', '-(ts_sum((((high / delay(close, 1)) > 1.04) * ((low / delay(close, 1)) < 0.96)), 120))']
   - 1 x crossover N30 x N23: [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ] x [Volatility feedback and clustering: stocks where range expands on up days rather than down]
   - 1 x crossover N111 x N23: [Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that a] x [Volatility feedback and clustering: stocks where range expands on up days rather than down]
   - 1 x crossover N14 x N23: [Attention shock timing: the recency and persistence of volume spikes reveals retail attent] x [Volatility feedback and clustering: stocks where range expands on up days rather than down]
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
