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

== Library: 138 factors in 84 families (family size, representative, stats) ==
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
  [2] OPEN_ABOVE_HIGH60 = -(ts_mean((open > delay(high, 1)), 60)) | Rank IC [0.0194, 0.0165, 0.0166] | long bp [8.09, 7.78, 7.08] | turnover 0.014
        also: OPEN_INSIDE_RANGE60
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

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Price stickiness had decent IC, but raw flat-day frequency was short-only, the idio version crowded into the full IVOL60 family (corr 0.64), and the vol-scaled version was weak. Flat days are low-vol in disguise. Abandon.
  N142 (explore, parent R, round 15): Open-at-extreme candles: sessions that open at the day's high and sell off all day mark distribution by informed sellers | tried 3, accepted 0, best |IC| 0.0049
      notes: Open-at-high, open-at-low and close-at-low frequencies were weak or flipped sign (|IC| <= 0.025). Open-at-extreme candles carry no stable signal. Abandon.
  N143 (explore, parent R, round 15): Volume dry-up: stocks whose volume frequently sinks to multi-week lows have exhausted selling and speculative interest,  | tried 3, accepted 0, best |IC| 0.0300
      notes: Volume dry-up frequency flipped sign, volume-floor rise was short-only and dry-up-day drift was weak. Volume lows are not informative. Abandon.
  N144 (explore, parent R, round 15): Weekly volume-price interaction: stocks whose weekly price gains come with weekly volume surges are attention-driven and | tried 3, accepted 0, best |IC| 0.0122
      notes: Weekly and monthly volume-price correlations and volume-leads-return were all weak or unstable (|IC| <= 0.023). Correlating weekly volume with returns adds nothing. Abandon.
  N145 (mutate, parent N111, round 15): Intraday whipsaw below the board: large intraday swings that fail (surge then close down) or recover (crash then close u | tried 3, accepted 3, best |IC| 0.0416
      notes: All three whipsaw factors were accepted with steady IC (0.03-0.045 every year): surge-fail, dip-recover and whipsaw count. Long bp is often nan because of ties in the counts. Productive vein; try other time scales.
  N146 (mutate, parent N30, round 15): Support and resistance tests: rather than asymmetric return volatility, how stocks react when they break their 20-day lo | tried 3, accepted 0, best |IC| 0.0044
      notes: Breakdown, false-breakdown and rejected-breakout frequencies all flipped sign. Support and resistance tests are regime-dependent. Abandon.
  N147 (mutate, parent N14, round 15): Attention churn and volume-direction alignment: instead of spike timing, how erratically a stock's attention rank jumps  | tried 3, accepted 1, best |IC| 0.0289
      notes: Quiet up-day share was accepted (IC 0.034/0.021/0.017, long bp flat in 2021). Volume-sign alignment crowded into SKEW60 and attention-rank churn was weak.
  N148 (crossover, parent N14, round 15): Volatility on attention days: stocks whose range and idiosyncratic moves concentrate on volume-spike days are driven by  | tried 3, accepted 2, best |IC| 0.0346
      notes: Spike-day idio return and spike direction balance were accepted (IC 0.012-0.032). Spike range share was 0.87 correlated with ATTN_SPIKE_COUNT120. Conditioning on volume spikes works when it uses signed idio returns.
  N149 (crossover, parent N30, round 15): Asymmetric range feedback after idiosyncratic moves: low-risk winners have ranges that do not blow up after idio up-days | tried 3, accepted 1, best |IC| 0.0269
      notes: Upshock-to-range feedback was accepted with positive long bp every year (10-20 bp). Downshock feedback flipped and the asymmetry copied the upshock factor. Only the upside feedback works.
  N150 (crossover, parent N23, round 15): Volatility-squeeze recency: the time since a stock's narrowest-range day and how often it prints narrow-range days measu | tried 3, accepted 0, best |IC| 0.0163
      notes: Squeeze age was weak, NR7 frequency flipped and range compression was short-only. Volatility-squeeze recency is not priced. Abandon.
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
  N162 (explore, parent R, round 17): Open location relative to the previous day's full range: opens below yesterday's low show overnight capitulation, opens  | tried 3, accepted 1, best |IC| 0.0229
  N163 (explore, parent R, round 17): Attention regime and its weekly burstiness: stocks whose recent traded value is high relative to their own half-year nor | tried 3, accepted 1, best |IC| 0.0405
  N164 (explore, parent R, round 17): Conditional performance on large index moves: stocks that hold up on index down days and do not over-capture index up da | tried 3, accepted 0, best |IC| 0.0166
  N165 (mutate, parent N111, round 17): Instead of discrete limit boards, this node tests streaks of consecutive idiosyncratic outperformance or underperformanc | tried 3, accepted 0, best |IC| 0.0105
  N166 (mutate, parent N30, round 17): Instead of the up/down asymmetry of idio risk, this node tests the volatility term structure: stocks whose short-horizon | tried 3, accepted 0, best |IC| 0.0394
  N167 (mutate, parent N145, round 17): Instead of the stock's own whipsaws, this node tests intraday behaviour on market panic and euphoria days: stocks that r | tried 3, accepted 1, best |IC| 0.0330
  N168 (crossover, parent N30, round 17): Attention timing meets asymmetric idio risk: whether a stock's attention peak preceded or followed its best idio day, ho | tried 3, accepted 1, best |IC| 0.0369
  N169 (crossover, parent N14, round 17): Attention spikes and limit events: whether volume spikes are limit-driven, whether attention stays elevated in the weeks | tried 3, accepted 1, best |IC| 0.0372
  N170 (crossover, parent N111, round 17): How often large idiosyncratic moves lock the limit: the share of big up moves that hit the board measures board-chasing  | tried 3, accepted 0, best |IC| 0.0402

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((close / open) - 1)
  ((high - low) + 1e-06)
  ((high - low) / close)
  ((high - low) / vwap)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  (ts_std(returns, 120) + 1e-06)
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  max((returns - mkt_ret), 0)
  min((returns - mkt_ret), 0)

== Ledger: 510 candidates: unstable 163, accepted 118, weak 71, short_only 67, correlated 35, crowded 28, unoriginal 17, invalid 6, too_complex 4, empty 1 ==

== Previous round (17) ==
  [N161] IDIO_KURT60 = -((ts_mean(signed_power((returns - mkt_ret), 4), 60) / (signed_power(ts_std((returns - mkt_ret), 60), 4) + 1e-12)))  -> correlated (rank correlation 0.89 with UP_DOWN_IVOL60); Rank IC [0.0296, 0.0083, 0.0211]; long bp [11.3, -9.89, 13.11]; turnover 0.027
  [N161] JUMP_CONC60 = -((ts_max(((returns - mkt_ret) * (returns - mkt_ret)), 60) / (ts_sum(((returns - mkt_ret) * (returns - mkt_ret)), 60) + 1e-06)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0006, -0.0042, -0.0085]
  [N161] WEEKLY_KURT120 = -((ts_mean(signed_power((pct_change(close, 5) - ts_sum(mkt_ret, 5)), 4), 120) / (signed_power(ts_std((pct_change(close, 5) - ts_sum(mkt_ret, 5)), 120), 4) + 1e-12)))  -> correlated (rank correlation 0.80 with WEEKLY_UP_TAIL120); Rank IC [0.0391, 0.0166, 0.0345]; long bp [14.01, -13.56, 19.44]; turnover 0.007
  [N162] OPEN_BELOW_LOW60 = -(ts_mean((open < delay(low, 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0205, 0.0343, -0.0004]
  [N162] OPEN_INSIDE_RANGE60 = ts_mean(((open < delay(high, 1)) * (open > delay(low, 1))), 60)  -> accepted; Rank IC [0.0251, 0.0342, 0.0083]; long bp [12.23, 23.43, -8.36]; turnover 0.012
  [N162] GAPUP_FILL60 = ts_mean(((open > delay(close, 1)) * (low < delay(close, 1))), 60)  -> correlated (rank correlation -0.75 with GAPUP_FADE60); Rank IC [0.0287, 0.0261, 0.0138]; long bp [8.98, 13.94, -3.13]; turnover 0.01
  [N163] DVOL_REGIME20_120 = -((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 120) + 1)))  -> short_only (top-quintile excess {'v2019': -3.1, 'v2020': -16.27, 'v2021': 6.14} bp/day: no long-side signal); Rank IC [0.039, 0.0209, 0.054]; long bp [-3.1, -16.27, 6.14]; turnover 0.005
  [N163] WEEKLY_VOL_CONC60 = -(ts_mean((ts_max(volume, 5) / (ts_sum(volume, 5) + 1)), 60))  -> accepted; Rank IC [0.0331, 0.0291, 0.0146]; long bp [13.62, 9.73, 6.76]; turnover 0.004
  [N163] DVOL_PCTL240 = -(ts_rank(ts_mean(dollar_volume, 5), 240))  -> short_only (top-quintile excess {'v2019': 11.92, 'v2020': -23.81, 'v2021': -6.82} bp/day: no long-side signal); Rank IC [0.0656, 0.0161, 0.0399]; long bp [11.92, -23.81, -6.82]; turnover 0.029
  [N164] DOWNMKT_RESILIENCE120 = (ts_sum(where((index_ret < -0.01), (returns - index_ret), 0), 120) / (ts_sum((index_ret < -0.01), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0007, 0.0217, -0.0147]
  [N164] UPMKT_CAPTURE120 = -((ts_sum(where((index_ret > 0.01), (returns - index_ret), 0), 120) / (ts_sum((index_ret > 0.01), 120) + 1)))  -> short_only (top-quintile excess {'v2019': -7.09, 'v2020': -9.89, 'v2021': -7.86} bp/day: no long-side signal); Rank IC [0.009, 0.0192, 0.0215]; long bp [-7.09, -9.89, -7.86]; turnover 0.004
  [N164] BETA_ASYM_CORR120 = -((ts_corr(returns, min(index_ret, 0), 120) - ts_corr(returns, max(index_ret, 0), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.01, -0.0057, -0.0089]
  [N165] IDIO_UPSTREAK3_120 = -(ts_mean(((((returns - mkt_ret) > 0) * ((delay(returns, 1) - delay(mkt_ret, 1)) > 0)) * ((delay(returns, 2) - delay(mkt_ret, 2)) > 0)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0088, -0.0142, 0.0173]
  [N165] IDIO_DOWNSTREAK3_120 = ts_mean(((((returns - mkt_ret) < 0) * ((delay(returns, 1) - delay(mkt_ret, 1)) < 0)) * ((delay(returns, 2) - delay(mkt_ret, 2)) < 0)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0003, -0.0181, 0.016]
  [N165] STREAK_RECENCY120 = ts_argmax(((((returns - mkt_ret) > 0) * ((delay(returns, 1) - delay(mkt_ret, 1)) > 0)) * ((delay(returns, 2) - delay(mkt_ret, 2)) > 0)), 120)  -> weak (mean |Rank IC| 0.0105 < 0.015); Rank IC [-0.0058, -0.0221, -0.0035]
  [N166] IVOL_TERM10_120 = -((ts_std((returns - mkt_ret), 10) / (ts_std((returns - mkt_ret), 120) + 1e-06)))  -> short_only (top-quintile excess {'v2019': 8.36, 'v2020': -12.57, 'v2021': 2.66} bp/day: no long-side signal); Rank IC [0.0567, 0.0268, 0.0347]; long bp [8.36, -12.57, 2.66]; turnover 0.072
  [N166] RANGE_TERM10_120 = -((ts_mean(((high - low) / delay(close, 1)), 10) / (ts_mean(((high - low) / delay(close, 1)), 120) + 1e-06)))  -> short_only (top-quintile excess {'v2019': -8.99, 'v2020': -16.15, 'v2021': -7.22} bp/day: no long-side signal); Rank IC [0.0465, 0.0309, 0.0354]; long bp [-8.99, -16.15, -7.22]; turnover 0.03
  [N166] VWAP_MOVE_TERM10_120 = -((ts_mean(abs(pct_change(vwap, 1)), 10) / (ts_mean(abs(pct_change(vwap, 1)), 120) + 1e-06)))  -> short_only (top-quintile excess {'v2019': -3.98, 'v2020': -13.7, 'v2021': -2.75} bp/day: no long-side signal); Rank IC [0.0368, 0.0191, 0.0309]; long bp [-3.98, -13.7, -2.75]; turnover 0.065
  [N167] PANIC_DAY_RECOVERY120 = (ts_sum(where((index_ret < -0.015), ((close - low) / delay(close, 1)), 0), 120) / (ts_sum((index_ret < -0.015), 120) + 1))  -> accepted; Rank IC [-0.0297, -0.0267, -0.0427]; long bp [2.36, -1.8, 14.56]; turnover 0.006
  [N167] EUPHORIA_GIVEBACK120 = -((ts_sum(where((index_ret > 0.015), ((high - close) / delay(close, 1)), 0), 120) / (ts_sum((index_ret > 0.015), 120) + 1)))  -> short_only (top-quintile excess {'v2019': -5.66, 'v2020': -3.62, 'v2021': -0.12} bp/day: no long-side signal); Rank IC [0.023, 0.0236, 0.0361]; long bp [-5.66, -3.62, -0.12]; turnover 0.003
  [N167] PANIC_DAY_DEPTH120 = (ts_sum(where((index_ret < -0.015), (((low / delay(close, 1)) - 1) - index_ret), 0), 120) / (ts_sum((index_ret < -0.015), 120) + 1))  -> short_only (top-quintile excess {'v2019': -6.94, 'v2020': 0.09, 'v2021': -6.16} bp/day: no long-side signal); Rank IC [0.018, 0.0316, 0.0212]; long bp [-6.94, 0.09, -6.16]; turnover 0.003
  [N168] ATTN_PEAK_LEAD120 = (ts_argmax(dollar_volume, 120) - ts_argmax((returns - mkt_ret), 120))  -> unoriginal (structural similarity 1.00 with MAXRET_AGE120)
  [N168] SPIKE_DAY_WORST120 = ts_min(where((dollar_volume > (2 * ts_median(dollar_volume, 60))), (returns - mkt_ret), 0), 120)  -> accepted; Rank IC [0.0384, 0.0377, 0.0347]; long bp [8.55, 10.78, 10.68]; turnover 0.009
  [N168] ATTN_DAY_SKEW120 = -(ts_skew(where((dollar_volume > ts_median(dollar_volume, 60)), (returns - mkt_ret), 0), 120))  -> weak (mean |Rank IC| 0.0063 < 0.015); Rank IC [0.0109, 0.0015, 0.0066]
  [N169] LIMIT_DRIVEN_SPIKE_SHARE120 = -((ts_sum(((volume > (2 * ts_median(volume, 60))) * (ts_max((limit_up + limit_down), 3) > 0.5)), 120) / (ts_sum((volume > (2 * ts_median(volume, 60))), 120) + 1)))  -> correlated (rank correlation 0.82 with LIMIT_VAR_SHARE120); Rank IC [0.0437, 0.0419, 0.0261]; long bp [11.99, 16.84, 25.37]; turnover 0.005
  [N169] POST_BOARD_ATTN_PERSIST250 = -((ts_sum(where((ts_max(delay(limit_up, 1), 20) > 0.5), (dollar_volume > (2 * ts_median(dollar_volume, 60))), 0), 250) / (ts_sum(ts_max(delay(limit_up, 1), 20), 250) + 1)))  -> invalid (look-back 310 > 252 days)
  [N169] POST_LIMITDOWN_VOL_JUMP250 = -((ts_sum(where((delay(limit_down, 1) > 0.5), (volume / (delay(volume, 1) + 1)), 0), 250) / (ts_sum(delay(limit_down, 1), 250) + 1)))  -> accepted; Rank IC [0.0319, 0.0189, 0.0176]; long bp [-0.89, -0.71, 61.04]; turnover 0.007
  [N170] BOARD_LOCK_RATE250 = -((ts_sum(limit_up, 250) / (ts_sum(((returns - mkt_ret) > 0.05), 250) + 1)))  -> crowded (family LIMIT_BALANCE250 already has 4 members (corr 0.69 with POST_LIMITUP_VOL_JUMP230)); Rank IC [0.0382, 0.0425, 0.0131]; long bp [7.01, 15.91, 9.99]; turnover 0.003
  [N170] DOWN_LOCK_RATE250 = -((ts_sum(limit_down, 250) / (ts_sum(((returns - mkt_ret) < -0.05), 250) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0075, -0.0146, 0.0059]
  [N170] POST_BOARD_VAR_SHARE240 = -((ts_std(where((ts_max(delay(limit_up, 1), 10) > 0.5), (returns - mkt_ret), 0), 240) / (ts_std((returns - mkt_ret), 240) + 1e-06)))  -> correlated (rank correlation 0.74 with POST_LIMITUP_VOL_JUMP230); Rank IC [0.0467, 0.0511, 0.0228]; long bp [7.0, 18.49, 4.87]; turnover 0.001

== Your task (round 18) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N111: Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that are not followed through reveal speculative board-c | factors: ['(ts_sum(where((delay(limit_up, 1) > 0.5), (returns - mkt_ret), 0), 250) / (ts_sum(delay(limit_up, 1), 250) + 1))', '-(ts_sum((limit_up * delay(limit_up, 1)), 250))', '-((ts_sum(limit_up, 20) / (ts_sum(limit_up, 250) + 1)))']
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N145: Intraday whipsaw below the board: large intraday swings that fail (surge then close down) or recover (crash then close up) reveal speculativ | factors: ['-(ts_mean((((high / delay(close, 1)) > 1.05) * (returns < 0)), 120))', 'ts_mean((((low / delay(close, 1)) < 0.96) * (returns > 0)), 120)', '-(ts_sum((((high / delay(close, 1)) > 1.04) * ((low / delay(close, 1)) < 0.96)), 120))']
   - 1 x crossover N130 x N23: [Attention around limit-up events: limit-ups achieved on heavy relative volume, followed by] x [Volatility feedback and clustering: stocks where range expands on up days rather than down]
   - 1 x crossover N30 x N14: [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ] x [Attention shock timing: the recency and persistence of volume spikes reveals retail attent]
   - 1 x crossover N145 x N14: [Intraday whipsaw below the board: large intraday swings that fail (surge then close down) ] x [Attention shock timing: the recency and persistence of volume spikes reveals retail attent]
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
