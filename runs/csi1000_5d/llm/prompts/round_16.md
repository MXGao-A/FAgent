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

== Library: 127 factors in 75 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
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
  [3] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, VMAX_RET_SIGN20
  [3] VOL_AUTOCORR60 = -(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60)) | Rank IC [0.0232, 0.032, 0.0064] | long bp [11.76, 26.01, -11.24] | turnover 0.008
        also: VOL_TAIL_RATIO60, VOLW_IDIO_RATIO60
  [3] VOL_RESPONSE60 = -(ts_corr(delay(returns, 1), log((volume + 1)), 60)) | Rank IC [0.0348, 0.03, 0.026] | long bp [10.88, 10.84, -0.14] | turnover 0.03
        also: LEVERAGE_EFFECT60, UPSHOCK_RANGE_FEEDBACK60
  [3] MAXRET_AGE120 = ts_argmax((returns - mkt_ret), 120) | Rank IC [-0.0221, -0.0211, -0.0283] | long bp [-2.37, 12.52, 8.29] | turnover 0.034
        also: VWAP_JUMP_AGE120, BEST_IDIO_WEEK_AGE120
  [3] RANGE_MKT_SENS120 = -(ts_corr(((high - low) / close), abs(index_ret), 120)) | Rank IC [-0.0435, -0.0159, -0.0164] | long bp [17.4, -8.74, 12.61] | turnover 0.008
        also: SYS_VOL_SYNC120, VOL_MKT_ABS_CORR120
  [3] LIMIT_VAR_SHARE120 = -((ts_sum(where(((limit_up + limit_down) > 0.5), ((returns - mkt_ret) * (returns - mkt_ret)), 0), 120) / (ts_sum(((returns - mkt_ret) * (returns - mkt_ret)), 120) + 1e-06))) | Rank IC [0.0511, 0.0473, 0.0254] | long bp [9.85, 14.88, 8.61] | turnover 0.007
        also: LIMITUP_VOL_PEAK_AGE240, LIMITUP_HEAVY_RATIO230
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
  [2] WEEKLY_IVOL_PERSIST120 = -(ts_corr(ts_std((returns - mkt_ret), 5), delay(ts_std((returns - mkt_ret), 5), 5), 120)) | Rank IC [0.0231, 0.0314, 0.0084] | long bp [12.91, 17.78, -1.52] | turnover 0.003
        also: ATTN_LEADS_IVOL120
  [2] ATTN_SPIKE_COUNT120 = -(ts_sum((dollar_volume > (3 * ts_median(dollar_volume, 60))), 120)) | Rank IC [0.0421, 0.0264, 0.0305] | long bp [17.97, 14.9, 10.02] | turnover 0.002
        also: DVOL_CONCENTRATION120
  [2] WHIPSAW_COUNT120 = -(ts_sum((((high / delay(close, 1)) > 1.04) * ((low / delay(close, 1)) < 0.96)), 120)) | Rank IC [0.0435, 0.0453, 0.0359] | long bp [nan, 0.66, nan] | turnover 0.006
        also: DIP_RECOVER_FREQ120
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
  [1] OPEN_ABOVE_HIGH60 = -(ts_mean((open > delay(high, 1)), 60)) | Rank IC [0.0194, 0.0165, 0.0166] | long bp [8.09, 7.78, 7.08] | turnover 0.014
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

== Hypothesis tree (most recent 40 nodes) ==
  N111 (explore, parent R, round 12): Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that are not followed through reveal | tried 3, accepted 3, best |IC| 0.0483
      notes: All three limit-up board factors were accepted (consecutive limit-ups IC 0.043/0.045/0.025, recent limit-up share IC 0.069/0.039/0.037, follow-through IC ~-0.02); long bp is nan for the count factors because of ties, so the signal sits mostly in avoiding board-chasing names. Productive vein.
  N112 (explore, parent R, round 12): Systematic higher moments and style exposure: stocks whose idiosyncratic returns co-move with squared or cubed market mo | tried 3, accepted 0, best |IC| 0.0080
      notes: Idio coskewness, cokurtosis and index-style exposure all flipped sign across years (|IC| <= 0.026); systematic higher moments are not priced. Abandon.
  N113 (explore, parent R, round 12): Listing seasoning and governance events: young listings in A-shares are overpriced and drift down, shares approaching th | tried 3, accepted 0, best |IC| 0.0141
      notes: Listing age, lock-up proximity and suspension count were all weak (|IC| 0.009-0.014); seasoning and governance-event proxies carry little signal. Abandon.
  N114 (explore, parent R, round 12): Anchoring on the prior close: how often a stock's whole trading range stays above or below yesterday's close, or straddl | tried 3, accepted 1, best |IC| 0.0193
      notes: Only the prior-close straddle frequency passed (IC 0.026/0.023/0.009, long bp negative in 2021); holding above or failing to reach the prior close was weak or unstable.
  N115 (mutate, parent N30, round 12): Asymmetric systematic exposure instead of asymmetric idiosyncratic volatility: stocks that follow the market down more t | tried 3, accepted 0, best |IC| 0.0223
      notes: Down/up semibeta, capture and correlation gap all flipped sign; asymmetric systematic exposure is not stable. Abandon.
  N116 (mutate, parent N14, round 12): Volume at price extremes instead of volume-spike timing: heavy trading when the price hits a 20-day low marks capitulati | tried 3, accepted 0, best |IC| 0.0174
      notes: Volume share at 20d lows/highs and stretch-volume correlation had IC ~0.02-0.03 in 2019/2021 but flipped in 2020; volume at price extremes is regime-dependent.
  N117 (mutate, parent N23, round 12): Path efficiency instead of range-return feedback: stocks whose price path is smooth and directional (high efficiency, lo | tried 3, accepted 1, best |IC| 0.0230
      notes: 20d efficiency ratio was accepted with positive long bp every year (13-18 bp) but very high turnover (0.196); weekly efficiency and choppiness were unstable.
  N118 (crossover, parent N30, round 12): Recency of lottery-like episodes: the time since a stock's return distribution was most right-skewed or most upside-asym | tried 3, accepted 1, best |IC| 0.0273
      notes: Only the quantile tail-asymmetry peak age was accepted (IC ~-0.02 to -0.03); skew peak age and scaled max peak age were weak. Recency works only with robust quantile asymmetry.
  N119 (crossover, parent N46, round 12): Recency of risk peaks combined with low risk: stocks whose idiosyncratic volatility or beta peaked long ago and that are | tried 3, accepted 0, best |IC| 0.0318
      notes: IVOL peak age was strong but crowded into the full HEAVYDAY_IVOL family, the blend copied MAXRET_AGE120 structurally and beta peak age flipped. Risk-peak recency is covered.
  N120 (crossover, parent N14, round 12): Order of attention and price events: whether a stock's attention peak came before or after its biggest idiosyncratic mov | tried 3, accepted 0, best |IC| 0.0296
      notes: Attention/price peak order was structurally a copy, newsless attention age crowded into the full UPVOL_PEAK_AGE family, and quiet jump age was weak. Peak-age factors are saturated; move away from ts_argmax.
  N121 (explore, parent R, round 13): Serial dependence of returns: stocks whose returns are negatively autocorrelated (mean-reverting, noise-dominated) at da | tried 3, accepted 0, best |IC| 0.0099
      notes: Serial dependence failed: daily autocorrelation flipped sign, and the weekly autocorrelation and variance ratio were weak (|IC| <= 0.01). Return autocorrelation is not priced in CSI 1000. Abandon.
  N122 (explore, parent R, round 13): Intermediate-horizon relative strength: performance over the past six months excluding the latest month, and the consist | tried 3, accepted 0, best |IC| 0.0061
      notes: Skip-month momentum, idio win rate and residual momentum Sharpe all flipped sign (positive in 2020, negative in 2021). Intermediate-horizon relative strength depends on the regime. Abandon.
  N123 (explore, parent R, round 13): Gap follow-through: whether overnight gaps are faded or extended during the session reveals the balance between overnigh | tried 3, accepted 2, best |IC| 0.0193
      notes: Gap-up fade and gap-down recovery frequencies were accepted with modest but steady IC (0.013-0.028) and positive long bp every year (4-9 bp). The sign-agreement correlation was unstable. Counting gap events works, correlating them does not.
  N124 (explore, parent R, round 13): Candlestick shadow structure over months: persistent lower shadows mark intraday support buying, persistent upper shadow | tried 3, accepted 0, best |IC| 0.0127
      notes: Shadow structure was weak or unstable: lower-shadow dominance reached IC 0.013, and upper-shadow mean and body-share dispersion were near zero. Candlestick shadows over months carry little signal. Abandon.
  N125 (mutate, parent N111, round 13): Near-limit speculative heat without hitting the board: strong up days that stop short of the limit, intraday surges that | tried 3, accepted 0, best |IC| 0.0501
      notes: Near-limit heat had the strongest IC of the round (0.02-0.054, positive long bp), but all three factors crowded into the full IVOL60 family (corr 0.53-0.63). Big-up-day counts are idio volatility in disguise.
  N126 (mutate, parent N30, round 13): Asymmetry in the distribution of trading activity and auction prices rather than of returns: right-skewed traded value,  | tried 3, accepted 0, best |IC| 0.0216
      notes: Dollar-volume skew flipped in 2021, range skew was a structural copy of RANGE because it used (high-low)/open, and auction skew was 0.91 correlated with AUCTION_VWAP_ASYM120. Avoid (high-low)/open as an ingredient.
  N127 (mutate, parent N14, round 13): Attention driven by the market rather than by the stock: stocks whose volume surges on large index moves or on index dow | tried 3, accepted 1, best |IC| 0.0188
      notes: Only the volume vs |index_ret| correlation was accepted, and its IC fades (-0.044/-0.009/-0.004). Down-market volume share flipped and the volume-leads-idio correlation was weak. Market-driven attention is thin.
  N128 (crossover, parent N111, round 13): Limit events and low risk: the part of a stock's idiosyncratic variance generated by limit days, the behaviour after lim | tried 3, accepted 2, best |IC| 0.0413
      notes: Limit-day variance share (IC 0.025-0.051, positive long bp every year) and limit-down rebound were accepted. The post-limit-up range factor was unoriginal because it used (high-low)/open.
  N129 (crossover, parent N30, round 13): Asymmetric volatility feedback to the market and to own up-moves: low-risk winners have ranges that do not blow up when  | tried 3, accepted 0, best |IC| 0.0223
      notes: Two range factors were structural copies of RANGE, and up-day body efficiency was short-only. Range-based asymmetric feedback is exhausted under this structural check.
  N130 (crossover, parent N111, round 13): Attention around limit-up events: limit-ups achieved on heavy relative volume, followed by next-day volume frenzies, or  | tried 3, accepted 3, best |IC| 0.0325
      notes: All three factors were accepted: heavy-volume limit-up ratio, post-limit-up volume jump and limit-up volume peak age (IC 0.01-0.046, positive long bp every year). Attention conditioned on limit events is a productive vein.
  N131 (explore, parent R, round 14): Overnight versus intraday return split: in A-shares, retail buyers push prices up in the call auction and institutions t | tried 3, accepted 1, best |IC| 0.0263
      notes: Overnight drift was weak (|IC| 0.011) and the overnight-intraday tug was a structural copy of ROC0; only the overnight move share of range was accepted (IC 0.033/0.034/0.012, long bp negative in 2021). Gap magnitude relative to range works, signed overnight drift does not.
  N132 (explore, parent R, round 14): Capital gains overhang: the gap between the current price and the volume-weighted cost basis of recent holders shapes se | tried 3, accepted 0, best |IC| 0.0317
      notes: Capital gains overhang (CGO120) had IC -0.045/-0.002/-0.049 but was 0.74 correlated with TREND_SHARPE60; the vol-adjusted and cost-basis-shift versions flipped sign. Cost-basis gap is trend quality again.
  N133 (explore, parent R, round 14): Sensitivity to market breadth: stocks whose idiosyncratic returns and volume rise with the fraction of stocks advancing  | tried 3, accepted 0, best |IC| 0.0202
      notes: Breadth sensitivity of idio returns and volume was weak or flipped sign (|IC| <= 0.039, unstable). Market-breadth exposure is not priced. Abandon.
  N134 (explore, parent R, round 14): Where the session trades inside its range: a VWAP that sits persistently in the upper half of the daily range means buye | tried 3, accepted 0, best |IC| 0.0401
      notes: VWAP and close location inside the range flipped sign; open-VWAP premium had strong IC but was -0.93 correlated with EXCURSION_ASYM60. Range location is either unstable or already covered.
  N135 (mutate, parent N111, round 14): Market-wide euphoria rather than stock-level boards: stocks that outperform on hot days, when most of the market rises,  | tried 3, accepted 0, best |IC| 0.0150
      notes: Hot-day and cold-day idio performance and hot-day volume ratio were unstable or short-only. Market-wide euphoria conditioning adds nothing. Abandon.
  N136 (mutate, parent N30, round 14): Asymmetric price impact instead of asymmetric return volatility: stocks whose prices jump on thin buying but need heavy  | tried 3, accepted 0, best |IC| 0.0302
      notes: Up/down price-impact asymmetry flipped sign at daily and weekly scales; thin-volume upside tail had stable IC (~0.03) but crowded into the full IVOL60 family. Impact asymmetry is unstable.
  N137 (mutate, parent N14, round 14): Volume elasticity rather than spike timing: stocks whose trading volume reacts strongly to their own price moves are att | tried 3, accepted 0, best |IC| 0.0121
      notes: Volume elasticity to |returns| and its idiosyncratic version flipped sign, and volume decay speed was weak (0.012). Volume elasticity is not priced. Abandon.
  N138 (crossover, parent N30, round 14): Recency-weighted asymmetric shocks without argmax: low-risk winners have had few recent volatility-scaled upside shocks  | tried 3, accepted 0, best |IC| 0.0498
      notes: Decayed upshock counts were the strongest factors (IC up to 0.064) but crowded into the full IVOL60 and SKEW60 families; recent max rank was short-only. Upside shock frequency is idio volatility/skew in disguise.
  N139 (crossover, parent N111, round 14): Attention build-up before limit-up boards: limit-ups that come after a volume run-up (pre-heated speculation) and limit- | tried 3, accepted 0, best |IC| 0.0428
      notes: Pre-limit-up volume build-up, limit-up dollar-volume share and spike-on-board ratio all had good IC (0.02-0.05) but were 0.72-0.78 correlated with existing limit factors. Limit-up attention is saturated.
  N140 (crossover, parent N111, round 14): Volume-qualified board outcomes: follow-through after heavy-volume limit-ups, broken boards on heavy volume, and heavily | tried 3, accepted 2, best |IC| 0.0358
      notes: Heavy broken-board count and limit-down heavy-volume ratio were accepted (IC 0.009-0.046); the heavy follow-through factor was too deep. Volume-qualified board outcomes work, but the limit vein is now near saturation.
  N141 (explore, parent R, round 15): Price stickiness: stocks with many near-zero-return days are neglected and illiquid in the Lesmond sense, and earn a neg | tried 3, accepted 0, best |IC| 0.0357
  N142 (explore, parent R, round 15): Open-at-extreme candles: sessions that open at the day's high and sell off all day mark distribution by informed sellers | tried 3, accepted 0, best |IC| 0.0049
  N143 (explore, parent R, round 15): Volume dry-up: stocks whose volume frequently sinks to multi-week lows have exhausted selling and speculative interest,  | tried 3, accepted 0, best |IC| 0.0300
  N144 (explore, parent R, round 15): Weekly volume-price interaction: stocks whose weekly price gains come with weekly volume surges are attention-driven and | tried 3, accepted 0, best |IC| 0.0122
  N145 (mutate, parent N111, round 15): Intraday whipsaw below the board: large intraday swings that fail (surge then close down) or recover (crash then close u | tried 3, accepted 3, best |IC| 0.0416
  N146 (mutate, parent N30, round 15): Support and resistance tests: rather than asymmetric return volatility, how stocks react when they break their 20-day lo | tried 3, accepted 0, best |IC| 0.0044
  N147 (mutate, parent N14, round 15): Attention churn and volume-direction alignment: instead of spike timing, how erratically a stock's attention rank jumps  | tried 3, accepted 1, best |IC| 0.0289
  N148 (crossover, parent N14, round 15): Volatility on attention days: stocks whose range and idiosyncratic moves concentrate on volume-spike days are driven by  | tried 3, accepted 2, best |IC| 0.0346
  N149 (crossover, parent N30, round 15): Asymmetric range feedback after idiosyncratic moves: low-risk winners have ranges that do not blow up after idio up-days | tried 3, accepted 1, best |IC| 0.0269
  N150 (crossover, parent N23, round 15): Volatility-squeeze recency: the time since a stock's narrowest-range day and how often it prints narrow-range days measu | tried 3, accepted 0, best |IC| 0.0163

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((high - low) + 1e-06)
  ((high - low) / close)
  ((high - low) / vwap)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  (ts_mean(volume, 20) + 1)
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  min((returns - mkt_ret), 0)

== Ledger: 450 candidates: unstable 142, accepted 107, weak 68, short_only 54, correlated 27, crowded 26, unoriginal 16, invalid 5, too_complex 4, empty 1 ==

== Previous round (15) ==
  [N141] FLAT_DAY_FREQ60 = ts_mean((abs(returns) < 0.003), 60)  -> short_only (top-quintile excess {'v2019': -3.74, 'v2020': -1.23, 'v2021': 1.21} bp/day: no long-side signal); Rank IC [0.0168, 0.0292, 0.0356]; long bp [-3.74, -1.23, 1.21]; turnover 0.009
  [N141] IDIO_FLAT_FREQ60 = ts_mean((((returns - mkt_ret) < 0.003) * ((returns - mkt_ret) > -0.003)), 60)  -> crowded (family IVOL60 already has 4 members (corr 0.64 with IVOL60)); Rank IC [0.0302, 0.0329, 0.0439]; long bp [1.94, 4.4, 9.38]; turnover 0.009
  [N141] FLAT_VOLSCALED_FREQ120 = ts_mean((abs(returns) < (0.2 * ts_std(returns, 120))), 120)  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [0.0065, 0.0117, 0.0252]
  [N142] OPEN_AT_HIGH_FREQ60 = -(ts_mean((open >= (high * 0.999)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0048, 0.0016, -0.0139]
  [N142] OPEN_AT_LOW_FREQ60 = ts_mean((open <= (low * 1.001)), 60)  -> weak (mean |Rank IC| 0.0042 < 0.015); Rank IC [-0.0042, -0.0011, -0.0072]
  [N142] CLOSE_AT_LOW_FREQ60 = -(ts_mean(((close <= (low * 1.002)) * (1 - limit_down)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0005, 0.0108, -0.0249]
  [N143] VOL_DRYUP_FREQ60 = ts_mean((volume <= ts_min(volume, 20)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0097, -0.0062, 0.027]
  [N143] VOL_FLOOR_RISE120 = (ts_min(volume, 20) / (ts_min(volume, 120) + 1))  -> short_only (top-quintile excess {'v2019': -13.15, 'v2020': 2.24, 'v2021': 0.31} bp/day: no long-side signal); Rank IC [-0.0098, -0.0431, -0.0372]; long bp [-13.15, 2.24, 0.31]; turnover 0.021
  [N143] DRYUP_DAY_DRIFT120 = (ts_sum(where((volume <= ts_min(volume, 20)), (returns - mkt_ret), 0), 120) / (ts_sum((volume <= ts_min(volume, 20)), 120) + 1))  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC [0.006, 0.0126, 0.0122]
  [N144] WEEKLY_PV_CORR120 = -(ts_corr(pct_change(close, 5), pct_change(ts_sum(volume, 5), 5), 120))  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [0.0231, 0.0029, 0.0107]
  [N144] VOL_LEADS_WEEKLY_RET120 = -(ts_corr(delay(pct_change(ts_sum(volume, 5), 5), 5), pct_change(close, 5), 120))  -> weak (mean |Rank IC| 0.0044 < 0.015); Rank IC [-0.0068, -0.0058, -0.0006]
  [N144] MONTHLY_DVOL_RET_CORR200 = -(ts_corr(pct_change(close, 20), pct_change(ts_sum(dollar_volume, 20), 20), 200))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0037, 0.0086, 0.005]
  [N145] SURGE_FAIL_FREQ120 = -(ts_mean((((high / delay(close, 1)) > 1.05) * (returns < 0)), 120))  -> accepted; Rank IC [0.0296, 0.0301, 0.0289]; long bp [nan, nan, nan]; turnover 0.008
  [N145] DIP_RECOVER_FREQ120 = ts_mean((((low / delay(close, 1)) < 0.96) * (returns > 0)), 120)  -> accepted; Rank IC [-0.0369, -0.0374, -0.0383]; long bp [34.76, 21.43, nan]; turnover 0.005
  [N145] WHIPSAW_COUNT120 = -(ts_sum((((high / delay(close, 1)) > 1.04) * ((low / delay(close, 1)) < 0.96)), 120))  -> accepted; Rank IC [0.0435, 0.0453, 0.0359]; long bp [nan, 0.66, nan]; turnover 0.006
  [N146] BREAKDOWN_FREQ120 = -(ts_mean((close < delay(ts_min(low, 20), 1)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0021, 0.0249, -0.0225]
  [N146] FALSE_BREAKDOWN120 = ts_mean(((low < delay(ts_min(low, 20), 1)) * (close > delay(close, 1))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0001, -0.0123, 0.0086]
  [N146] REJECTED_BREAKOUT120 = -(ts_mean(((high > delay(ts_max(high, 20), 1)) * (close < open)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0054, -0.0255, 0.0176]
  [N147] VOL_SIGN_ALIGN60 = -(ts_mean((sign((returns - mkt_ret)) * sign(delta(volume, 1))), 60))  -> crowded (family SKEW60 already has 4 members (corr 0.54 with IDIO_DVOL_CHANGE_CORR60)); Rank IC [0.026, 0.04, 0.0206]; long bp [-0.31, 20.08, -7.74]; turnover 0.012
  [N147] ATTN_RANK_CHURN60 = -(ts_mean(abs(delta(rank(dollar_volume), 1)), 60))  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [0.0105, 0.0103, 0.0053]
  [N147] QUIET_UPDAY_SHARE60 = ts_mean(((returns > mkt_ret) * (volume < ts_median(volume, 20))), 60)  -> accepted; Rank IC [0.0335, 0.0213, 0.0168]; long bp [6.98, 8.08, -0.05]; turnover 0.015
  [N148] SPIKE_RANGE_SHARE120 = -((ts_sum(where((volume > (2 * ts_median(volume, 60))), ((high / low) - 1), 0), 120) / (ts_sum(((high / low) - 1), 120) + 1e-06)))  -> correlated (rank correlation 0.87 with ATTN_SPIKE_COUNT120); Rank IC [0.045, 0.0297, 0.0292]; long bp [20.2, 16.47, 13.53]; turnover 0.002
  [N148] SPIKE_DAY_IDIO120 = -((ts_sum(where((volume > (2 * ts_median(volume, 60))), (returns - mkt_ret), 0), 120) / (ts_sum((volume > (2 * ts_median(volume, 60))), 120) + 1)))  -> accepted; Rank IC [0.0321, 0.0168, 0.0284]; long bp [5.56, 1.05, 15.79]; turnover 0.017
  [N148] SPIKE_DIRECTION_BAL120 = (ts_sum(((volume > (2 * ts_median(volume, 60))) * (returns < mkt_ret)), 120) - ts_sum(((volume > (2 * ts_median(volume, 60))) * (returns > mkt_ret)), 120))  -> accepted; Rank IC [0.0254, 0.0124, 0.0236]; long bp [1.06, -8.88, 12.73]; turnover 0.011
  [N149] UPSHOCK_RANGE_FEEDBACK60 = -(ts_corr(delay(max((returns - mkt_ret), 0), 1), (high / low), 60))  -> accepted; Rank IC [0.0372, 0.0265, 0.0169]; long bp [19.53, 17.96, 10.05]; turnover 0.023
  [N149] DOWNSHOCK_RANGE_FEEDBACK60 = -(ts_corr(delay(max((mkt_ret - returns), 0), 1), (high / low), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0008, 0.001, -0.0159]
  [N149] RANGE_FEEDBACK_ASYM60 = (ts_corr(delay(max((mkt_ret - returns), 0), 1), (high / low), 60) - ts_corr(delay(max((returns - mkt_ret), 0), 1), (high / low), 60))  -> correlated (rank correlation 0.84 with UPSHOCK_RANGE_FEEDBACK60); Rank IC [0.0267, 0.0181, 0.0198]; long bp [10.56, 13.76, 10.44]; turnover 0.026
  [N150] SQUEEZE_AGE60 = ts_argmin((high / low), 60)  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [0.0088, 0.007, 0.0147]
  [N150] NR7_FREQ60 = ts_mean(((high / low) <= ts_min((high / low), 7)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0057, -0.0159, 0.0035]
  [N150] RANGE_COMPRESSION120 = -(((ts_min((high / low), 10) - 1) / (ts_median((high / low), 120) - 0.999)))  -> short_only (top-quintile excess {'v2019': -17.63, 'v2020': -26.41, 'v2021': -13.83} bp/day: no long-side signal); Rank IC [0.0167, 0.0122, 0.02]; long bp [-17.63, -26.41, -13.83]; turnover 0.067

== Your task (round 16) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N111: Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that are not followed through reveal speculative board-c | factors: ['(ts_sum(where((delay(limit_up, 1) > 0.5), (returns - mkt_ret), 0), 250) / (ts_sum(delay(limit_up, 1), 250) + 1))', '-(ts_sum((limit_up * delay(limit_up, 1)), 250))', '-((ts_sum(limit_up, 20) / (ts_sum(limit_up, 250) + 1)))']
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N145: Intraday whipsaw below the board: large intraday swings that fail (surge then close down) or recover (crash then close up) reveal speculativ | factors: ['-(ts_mean((((high / delay(close, 1)) > 1.05) * (returns < 0)), 120))', 'ts_mean((((low / delay(close, 1)) < 0.96) * (returns > 0)), 120)', '-(ts_sum((((high / delay(close, 1)) > 1.04) * ((low / delay(close, 1)) < 0.96)), 120))']
   - 1 x crossover N30 x N14: [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ] x [Attention shock timing: the recency and persistence of volume spikes reveals retail attent]
   - 1 x crossover N111 x N130: [Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that a] x [Attention around limit-up events: limit-ups achieved on heavy relative volume, followed by]
   - 1 x crossover N111 x N30: [Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that a] x [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ]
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
