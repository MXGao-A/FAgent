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

== Library: 159 factors in 99 families (family size, representative, stats) ==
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
  [3] OPEN_ABOVE_HIGH60 = -(ts_mean((open > delay(high, 1)), 60)) | Rank IC [0.0194, 0.0165, 0.0166] | long bp [8.09, 7.78, 7.08] | turnover 0.014
        also: OPEN_INSIDE_RANGE60, FILLED_GAPDOWN_FREQ120
  [3] RANGE_MKT_SENS120 = -(ts_corr(((high - low) / close), abs(index_ret), 120)) | Rank IC [-0.0435, -0.0159, -0.0164] | long bp [17.4, -8.74, 12.61] | turnover 0.008
        also: SYS_VOL_SYNC120, VOL_MKT_ABS_CORR120
  [3] SPIKE_DAY_IDIO120 = -((ts_sum(where((volume > (2 * ts_median(volume, 60))), (returns - mkt_ret), 0), 120) / (ts_sum((volume > (2 * ts_median(volume, 60))), 120) + 1))) | Rank IC [0.0321, 0.0168, 0.0284] | long bp [5.56, 1.05, 15.79] | turnover 0.017
        also: SPIKE_DIRECTION_BAL120, IDIO_ABVOL_CORR120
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
  [2] POST_LIMITDOWN_VOL_JUMP250 = -((ts_sum(where((delay(limit_down, 1) > 0.5), (volume / (delay(volume, 1) + 1)), 0), 250) / (ts_sum(delay(limit_down, 1), 250) + 1))) | Rank IC [0.0319, 0.0189, 0.0176] | long bp [-0.89, -0.71, 61.04] | turnover 0.007
        also: POST_LIMITDOWN_RANGE240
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
  [1] MONTHLY_IDIO_TROUGH200 = ts_min((pct_change(close, 20) - ts_sum(mkt_ret, 20)), 200) | Rank IC [0.0197, 0.0313, 0.0219] | long bp [-2.42, 10.86, -3.92] | turnover 0.003
  [1] SPIKE_WORST_AGE120 = ts_argmin(where((dollar_volume > (2 * ts_median(dollar_volume, 60))), (returns - mkt_ret), 0), 120) | Rank IC [-0.0184, -0.0197, -0.0289] | long bp [6.41, 3.65, 13.31] | turnover 0.034
  [1] STYLE_CORR_SHIFT20_120 = (ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 20) - ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)) | Rank IC [-0.0365, -0.0234, -0.0036] | long bp [22.43, 14.25, -9.55] | turnover 0.048
  [1] HEAVY_RANGE_ASYM120 = (ts_sum(where(((returns > 0) * (dollar_volume > ts_median(dollar_volume, 60))), ((high / low) - 1), 0), 120) / (ts_sum(where(((returns < 0) * (dollar_volume > ts_median(dollar_volume, 60))), ((high / low) - 1), 0), 120) + 1e-06)) | Rank IC [-0.0277, -0.0094, -0.0257] | long bp [8.45, -3.3, 7.06] | turnover 0.015
  [1] NEARBOARD_ATTN120 = -(ts_mean(where(((returns > 0.07) * (1 - limit_up)), (volume / (ts_mean(volume, 20) + 1)), 0), 120)) | Rank IC [0.0148, 0.0099, 0.0366] | long bp [7.68, -2.37, 1.39] | turnover 0.005
  [1] BOARD_LATE_SEAL250 = -((ts_sum(where((limit_up > 0.5), ((close - vwap) / vwap), 0), 250) / (ts_sum(limit_up, 250) + 1))) | Rank IC [0.0354, 0.041, 0.0276] | long bp [6.08, 15.13, 6.67] | turnover 0.005
  [1] DIP_REBOUND_FREQ120 = ts_mean((((delay(returns, 1) - delay(mkt_ret, 1)) < -0.03) * ((returns - mkt_ret) > 0.03)), 120) | Rank IC [-0.0248, -0.0322, -0.037] | long bp [nan, -0.96, 10.28] | turnover 0.005
  [1] SELLOFF_LIQUIDITY120 = (ts_sum(where((mkt_breadth < 0.3), (dollar_volume / ts_mean(dollar_volume, 20)), 0), 120) / (ts_sum((mkt_breadth < 0.3), 120) + 1)) | Rank IC [-0.0327, -0.0248, -0.0279] | long bp [1.12, -1.33, 15.01] | turnover 0.009
  [1] VOL_CONFIRMED_REVERSAL5 = -((pct_change(close, 5) * ((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)) - 1))) | Rank IC [0.0392, 0.0145, 0.0133] | long bp [10.17, -5.22, 9.07] | turnover 0.334
  [1] SURGE_UP_FREQ60 = -(ts_mean(((returns > mkt_ret) * (volume > (1.5 * delay(volume, 1)))), 60)) | Rank IC [0.042, 0.0226, 0.0303] | long bp [11.33, 1.47, 0.56] | turnover 0.02
  [1] POST_SPIKE_DRIFT120 = (ts_sum(where((delay(volume, 1) > (2 * delay(ts_median(volume, 60), 1))), (returns - mkt_ret), 0), 120) / (ts_sum((delay(volume, 1) > (2 * delay(ts_median(volume, 60), 1))), 120) + 1)) | Rank IC [-0.0237, -0.0038, -0.0268] | long bp [7.63, -4.04, 10.94] | turnover 0.016
  [1] IVOL_PCTL120 = -(ts_rank(ts_std((returns - mkt_ret), 10), 120)) | Rank IC [0.0629, 0.0294, 0.0306] | long bp [13.3, -7.18, 0.47] | turnover 0.084
  [1] DIP_RECOVER_AGE120 = ts_argmax(((1 - (low / delay(close, 1))) * (returns > 0)), 120) | Rank IC [-0.0134, -0.02, -0.0295] | long bp [1.74, 8.65, 12.66] | turnover 0.032
  [1] SURGE_FAIL_AGE120 = ts_argmax((((high / delay(close, 1)) - 1) * (returns < 0)), 120) | Rank IC [-0.0147, -0.0161, -0.0226] | long bp [3.91, 0.14, 7.89] | turnover 0.034
  [1] BETA_SHIFT20_120 = -(((ts_cov(returns, mkt_ret, 20) / (ts_cov(mkt_ret, mkt_ret, 20) + 1e-08)) - (ts_cov(returns, mkt_ret, 120) / (ts_cov(mkt_ret, mkt_ret, 120) + 1e-08)))) | Rank IC [-0.0276, -0.0123, -0.0053] | long bp [15.49, 10.11, 11.96] | turnover 0.062

== Hypothesis tree (most recent 40 nodes) ==
  N181 (explore, parent R, round 19): Overnight versus intraday tug of war: in A-shares retail traders buy at the open (overnight gains) while institutions tr | tried 3, accepted 0, best |IC| 0.0366
      notes: Overnight-intraday correlation was unstable, overnight drift was weak (0.013) and the intraday-minus-overnight spread was -0.76 correlated with EXCURSION_ASYM60. The overnight/intraday split is already covered. Abandon.
  N182 (explore, parent R, round 19): Flow sensitivity to market breadth: stocks whose trading activity surges when the market broadly rises are traded by mom | tried 3, accepted 1, best |IC| 0.0285
      notes: Only SELLOFF_LIQUIDITY120 was accepted (IC -0.033/-0.025/-0.028, long bp positive only in 2021). Flow-breadth and attention-rank market correlations flipped sign in 2021. Breadth conditioning works only through liquidity on selloff days.
  N183 (explore, parent R, round 19): Where in the daily range volume trades: when VWAP sits below the range midpoint, most volume trades near the lows (accum | tried 3, accepted 0, best |IC| 0.0235
      notes: VWAP-vs-midpoint bias had stable but small IC and was short-only (2020 long bp about -10 to -12). Its return correlation was weak. Where volume trades in the range does not pick winners.
  N184 (explore, parent R, round 19): Opening auction mispricing against the session VWAP: stocks whose open price is regularly above the day's VWAP are overp | tried 3, accepted 0, best |IC| 0.0401
      notes: Open-vs-VWAP premium had already been tested; its frequency and attention-coupled versions flipped sign. The auction-premium vein is exhausted.
  N185 (mutate, parent N111, round 19): Instead of stock-level limit events, this node tests market-wide breadth events: stocks that rise when the market is bro | tried 3, accepted 0, best |IC| 0.0183
      notes: Breadth-event up/down shares and breadth-idio correlation were weak or unstable (|IC| <= 0.015). Market breadth events are not priced at the stock level. Abandon.
  N186 (mutate, parent N30, round 19): Instead of the up/down shape of idio risk, this node tests liquidity through volume-induced reversals (Pastor-Stambaugh) | tried 3, accepted 1, best |IC| 0.0223
      notes: VOL_CONFIRMED_REVERSAL5 was accepted, but its turnover is very high (0.33) and IC is 0.039/0.015/0.013. Pastor-Stambaugh-style correlations were weak or unstable. Volume-induced reversal works only as a short-horizon level.
  N187 (mutate, parent N145, round 19): Instead of swings within one session, this node tests two-day reversals: a big idio up day followed by a big idio down d | tried 3, accepted 1, best |IC| 0.0449
      notes: DIP_REBOUND_FREQ120 was accepted (IC -0.025/-0.032/-0.037). Spike-reverse and reversal-pair frequencies were strong (about 0.04-0.048) but crowded into the full IVOL60 family. Two-day reversals are mostly idio vol.
  N188 (crossover, parent N111, round 19): Attention build-up before limit events: limit-ups preceded by rising traded value are pumped speculation that fades, lim | tried 3, accepted 0, best |IC| 0.0401
      notes: Two factors were invalid because their look-back exceeded 252 days. Board-per-spike was -0.79 correlated with LIMIT_VAR_SHARE120. Limit x attention is saturated; keep windows <= 240 when delays are nested.
  N189 (crossover, parent N30, round 19): The quality of limit-up boards: one-price boards with a narrow intraday range and early sealing are news-driven, while b | tried 3, accepted 1, best |IC| 0.0347
      notes: BOARD_LATE_SEAL250 was accepted (IC 0.035/0.041/0.028, positive long bp every year). The board range ratio was 0.79 correlated with it and post-board downside exceeded the look-back limit. Board quality has been mined.
  N190 (crossover, parent N30, round 19): Jumps measured in units of the prevailing volatility: lottery-like stocks print idio up days that are many sigmas above  | tried 3, accepted 0, best |IC| 0.0203
      notes: The sigma-scaled max jump was crowded into the LIMIT_VAR_SHARE120 family, the sigma min was weak and the range surprise exceeded the depth limit. Vol-normalised jumps add nothing new. Abandon.
  N191 (explore, parent R, round 20): Cost basis and the chip distribution: when the current price sits far above the volume-weighted average cost of recent h | tried 3, accepted 0, best |IC| 0.0385
      notes: CGO60 had strong IC in 2019/2021 (0.059/0.042) but was short-only (2020 long bp -20.8); chip-ratio and cost-basis drift flipped sign. Cost basis finds losers, not winners. Abandon.
  N192 (explore, parent R, round 20): Coskewness: stocks whose idiosyncratic returns are high on extreme market days (squared market moves) act as hedges agai | tried 3, accepted 0, best |IC| 0.0046
      notes: All three coskewness variants had |IC| < 0.015 and changed sign. Coskewness is not priced in CSI 1000. Abandon.
  N193 (explore, parent R, round 20): Price stickiness: stocks that often close flat, print doji candles or move exactly with the market are neglected by spec | tried 3, accepted 0, best |IC| 0.0328
      notes: Zero-return and flat-idio frequencies had stable IC (up to 0.045) but were short-only; doji frequency was weak. Price stickiness only identifies losers. Abandon.
  N194 (explore, parent R, round 20): Asymmetric and unstable price impact: when selling moves the price more per yuan traded than buying, or when illiquidity | tried 3, accepted 0, best |IC| 0.0272
      notes: Impact asymmetry flipped sign and illiquidity instability was weak; the illiquidity-market beta was good (long bp ~14 every year) but crowded into the full IVOL60 family. Price impact is vol in disguise.
  N195 (mutate, parent N111, round 20): Instead of limit boards, this node tests non-limit candle extremes: closes exactly at the day's high (chased into the cl | tried 3, accepted 0, best |IC| 0.0170
      notes: Close-at-high frequency was short-only (long bp negative every year); close-at-low and open-at-low were unstable. Non-limit candle extremes do not pick winners. Abandon.
  N196 (mutate, parent N30, round 20): Instead of the asymmetry of idio return volatility, this node tests the asymmetry of traded volume: where volume is conc | tried 3, accepted 0, best |IC| 0.0384
      notes: Down-day volume share had IC 0.050/0.022/0.044 but crowded into TREND_SHARPE60; signed volume balance was short-only and attention ratio weak. Volume asymmetry repeats trend/idio vol.
  N197 (mutate, parent N145, round 20): Instead of single-day whipsaws against the previous close, this node tests two-bar range patterns: inside days and narro | tried 3, accepted 0, best |IC| 0.0055
      notes: Inside, outside and NR7 frequencies were all weak or unstable (|IC| < 0.014). Two-bar range patterns are not priced. Abandon.
  N198 (crossover, parent N30, round 20): Asymmetric idio risk measured with ranges: low-risk winners have their wide ranges on idio-down days and no explosive ra | tried 3, accepted 0, best |IC| 0.0000
      notes: All three factors were rejected as structural copies of RANGE because they used (high - low) / open. Any range must avoid that sub-tree; use high / low instead.
  N199 (crossover, parent N111, round 20): Range around limit events: wide, contested ranges on the day after a limit-up show distribution, wide ranges before a bo | tried 3, accepted 0, best |IC| 0.0000
      notes: All three were structural copies of RANGE due to (high - low) / open; the idea itself is untested. Retry only with a high / low range.
  N200 (crossover, parent N14, round 20): Attention spikes and range feedback: volume spikes that come with wide ranges, range shocks without volume, and spikes t | tried 3, accepted 0, best |IC| 0.0000
      notes: Same failure: (high - low) / open made all three unoriginal. Never use that range form again.
  N201 (explore, parent R, round 21): Typical-day relative strength: the median idiosyncratic day and the average cross-sectional daily rank measure steady ou | tried 3, accepted 0, best |IC| 0.0085
      notes: Median idio day and average daily rank both flipped sign (2020 positive, 2019/2021 negative); top-decile frequency was empty. Typical-day relative strength is not priced. Abandon.
  N202 (explore, parent R, round 21): Trend linearity and anchoring: how well log price fits a straight line, where it sits versus its 52-week high and how fa | tried 3, accepted 0, best |IC| 0.0184
      notes: Trend R-square, 52-week-high proximity and trend residual z-score all flipped sign; the residual z-score was strong in 2019 (0.057) but negative in 2021. Trend linearity and anchoring are unstable. Abandon.
  N203 (explore, parent R, round 21): Breakout quality: new 20-day highs on light volume and 20-day lows on heavy volume, and whether breakouts hold over the  | tried 3, accepted 0, best |IC| 0.0049
      notes: Light breakouts, heavy breakdowns and breakout hold rates were all unstable with |IC| <= 0.024. Breakout quality does not predict in CSI 1000. Abandon.
  N204 (explore, parent R, round 21): Liquidity droughts and the shape of the traded-value distribution: stocks with frequent very thin days or a wide gap bet | tried 3, accepted 0, best |IC| 0.0353
      notes: Drought frequency and dvol skew flipped in 2021; the dvol quantile spread was strong (0.048/0.045/0.013, long bp positive) but 0.86 correlated with DVOL_CONCENTRATION120. The traded-value distribution shape is already covered.
  N205 (mutate, parent N111, round 21): Instead of limit boards, test day-over-day volume dynamics on relative down days: pullbacks on shrinking volume signal a | tried 3, accepted 1, best |IC| 0.0316
      notes: SURGE_UP_FREQ60 was accepted (IC 0.042/0.023/0.030) though its long bp is thin after 2019; surge-down was short-only and shrinking pullbacks weak. Only volume surges on up days carry signal.
  N206 (mutate, parent N30, round 21): Instead of the asymmetry of idio return volatility, test two-bar close breakouts: how often the close clears yesterday's | tried 3, accepted 0, best |IC| 0.0268
      notes: Close above the prior high crowded into TREND_SHARPE60; close below the prior low and the break balance flipped sign. Two-bar close breakouts repeat trend quality. Abandon.
  N207 (mutate, parent N145, round 21): Instead of single-session whipsaws, test multi-day gap persistence: breakaway gaps above yesterday's high that stay unfi | tried 3, accepted 1, best |IC| 0.0209
      notes: FILLED_GAPDOWN_FREQ120 was accepted with modest IC (-0.025/-0.028/-0.010) and long bp negative in 2021; unfilled gaps were weak or unstable. Gap persistence is a thin vein.
  N208 (crossover, parent N14, round 21): Attention spikes timed around limit-ups: spikes that come the day after a board are retail chasing, and the volume decay | tried 3, accepted 0, best |IC| 0.0377
      notes: Spike-after-board share was strong (0.041/0.049/0.023) but 0.73 correlated with POST_LIMITUP_VOL_JUMP230; two factors were too complex (depth 9). Board-timed attention is saturated; watch the depth.
  N209 (crossover, parent N30, round 21): Upside lottery risk outside limit days and the share of downside concentrated on attention days: low-risk winners have n | tried 3, accepted 1, best |IC| 0.0321
      notes: POST_SPIKE_DRIFT120 was accepted (2020 IC only -0.004); the non-board up tail crowded into IVOL60 and the spike downside share was -0.79 correlated with ATTN_SPIKE_COUNT120. Spike-conditioned idio returns are nearly mined.
  N210 (crossover, parent N130, round 21): Range feedback around boards and near-boards measured with high / low: range expansion after a board shows contested dis | tried 3, accepted 0, best |IC| 0.0428
      notes: Post-board range expansion had strong IC (0.048/0.053/0.027) but was 0.78 correlated with POST_LIMITUP_VOL_JUMP230; the near-board range share copied NEARBOARD_ATTN120 and one factor was too complex. Range around boards repeats board attention.
  N211 (explore, parent R, round 22): Idiosyncratic performance conditional on the market regime: stocks that hold up on index crash days, or that lead on lar | tried 3, accepted 0, best |IC| 0.0159
  N212 (explore, parent R, round 22): Asymmetric market exposure: stocks with high upside capture and low downside capture relative to the equal-weighted pool | tried 3, accepted 1, best |IC| 0.0171
  N213 (explore, parent R, round 22): Long-horizon attention growth: a stock whose base liquidity has risen steadily over months is being slowly accumulated,  | tried 3, accepted 0, best |IC| 0.0352
  N214 (explore, parent R, round 22): Closing location and support: stocks that persistently close in the upper part of the daily range, above the prior day's | tried 3, accepted 0, best |IC| 0.0132
  N215 (mutate, parent N111, round 22): Instead of discrete limit boards, test ordinary return streaks: runs of three or more consecutive up days or down days,  | tried 3, accepted 0, best |IC| 0.0062
  N216 (mutate, parent N30, round 22): Instead of daily idio risk asymmetry, test medium-term idiosyncratic momentum that skips the last month, and how consist | tried 3, accepted 0, best |IC| 0.0360
  N217 (mutate, parent N145, round 22): Instead of single-session whipsaws, test volatility regime position: where the current range and idio volatility sit rel | tried 3, accepted 1, best |IC| 0.0410
  N218 (crossover, parent N111, round 22): Range feedback around limit events and big non-limit moves: wide contested ranges on the day before a limit-up, wide ran | tried 3, accepted 1, best |IC| 0.0398
  N219 (crossover, parent N30, round 22): Asymmetric idio outcomes timed around attention: the week-long idio drift after volume spikes, the ordering of best and  | tried 3, accepted 1, best |IC| 0.0168
  N220 (crossover, parent N145, round 22): Timing and attention of below-board whipsaws: how recently the stock printed its largest failed surge or dip recovery, a | tried 3, accepted 2, best |IC| 0.0280

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((high - low) + 1e-06)
  ((high - low) / open)
  ((high - low) / vwap)
  ((high / low) - 1)
  ((open / delay(close, 1)) - 1)
  (2 * ts_median(dollar_volume, 60))
  (abs(returns) / (dollar_volume + 1))
  (dollar_volume / ts_mean(dollar_volume, 20))
  (dollar_volume > (2 * ts_median(dollar_volume, 60)))
  (open / delay(close, 1))
  (pct_change(close, 5) - ts_sum(mkt_ret, 5))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))

== Ledger: 660 candidates: unstable 215, accepted 139, weak 88, short_only 86, correlated 48, crowded 38, unoriginal 26, invalid 9, too_complex 8, empty 2, repeat 1 ==

== Previous round (22) ==
  [N211] CRASH_DAY_IDIO120 = (ts_sum(where((index_ret < -0.015), (returns - mkt_ret), 0), 120) / (ts_sum((index_ret < -0.015), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0019, 0.0176, -0.0036]
  [N211] RALLY_DAY_IDIO120 = -((ts_sum(where((index_ret > 0.015), (returns - mkt_ret), 0), 120) / (ts_sum((index_ret > 0.015), 120) + 1)))  -> short_only (top-quintile excess {'v2019': -7.41, 'v2020': -1.02, 'v2021': -10.21} bp/day: no long-side signal); Rank IC [0.0093, 0.0215, 0.0168]; long bp [-7.41, -1.02, -10.21]; turnover 0.004
  [N211] NARROW_RALLY_IDIO120 = (ts_sum(where(((index_ret > 0) * (mkt_breadth < 0.5)), (returns - mkt_ret), 0), 120) / (ts_sum(((index_ret > 0) * (mkt_breadth < 0.5)), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0068, 0.0113, -0.0123]
  [N212] DOWNSIDE_CORR_GAP120 = (ts_corr(returns, min(mkt_ret, 0), 120) - ts_corr(returns, max(mkt_ret, 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.011, 0.001, 0.0102]
  [N212] CAPTURE_SPREAD120 = ((ts_sum(where((mkt_ret > 0), returns, 0), 120) / ts_sum(where((mkt_ret > 0), mkt_ret, 0), 120)) - (ts_sum(where((mkt_ret < 0), returns, 0), 120) / ts_sum(where((mkt_ret < 0), mkt_ret, 0), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0243, 0.0143, -0.0414]
  [N212] BETA_SHIFT20_120 = -(((ts_cov(returns, mkt_ret, 20) / (ts_cov(mkt_ret, mkt_ret, 20) + 1e-08)) - (ts_cov(returns, mkt_ret, 120) / (ts_cov(mkt_ret, mkt_ret, 120) + 1e-08))))  -> accepted; Rank IC [-0.0276, -0.0123, -0.0053]; long bp [15.49, 10.11, 11.96]; turnover 0.062
  [N213] DVOL_GROWTH20_240 = -(log((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1))))  -> short_only (top-quintile excess {'v2019': 3.88, 'v2020': -17.17, 'v2021': 7.88} bp/day: no long-side signal); Rank IC [0.0414, 0.0116, 0.0527]; long bp [3.88, -17.17, 7.88]; turnover 0.003
  [N213] VOL_FLOOR_RISE20_120 = (ts_quantile(volume, 20, 0.2) / (ts_quantile(volume, 120, 0.2) + 1))  -> short_only (top-quintile excess {'v2019': -14.58, 'v2020': -19.98, 'v2021': 2.81} bp/day: no long-side signal); Rank IC [-0.0163, -0.0153, -0.0434]; long bp [-14.58, -19.98, 2.81]; turnover 0.01
  [N213] VOL_TREND_T60 = (ts_slope(log((volume + 1)), 60) / (ts_std(log((volume + 1)), 60) + 1e-06))  -> short_only (top-quintile excess {'v2019': 3.12, 'v2020': -14.28, 'v2021': 5.97} bp/day: no long-side signal); Rank IC [-0.0378, -0.0142, -0.039]; long bp [3.12, -14.28, 5.97]; turnover 0.005
  [N214] CLV_MEAN60 = ts_mean(((close - low) / ((high - low) + 1e-06)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0091, 0.0181, -0.0152]
  [N214] CLOSE_ABOVE_PRIOR_MID60 = ts_mean((close > ((delay(high, 1) + delay(low, 1)) / 2)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.017, 0.0082, -0.0306]
  [N214] SUPPORTED_PULLBACK60 = ts_mean(((low > delay(low, 1)) * (returns < mkt_ret)), 60)  -> weak (mean |Rank IC| 0.0132 < 0.015); Rank IC [0.0088, 0.0137, 0.0172]
  [N215] UP_STREAK3_FREQ120 = -(ts_mean((((returns > 0) * (delay(returns, 1) > 0)) * (delay(returns, 2) > 0)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0106, -0.0064, 0.0145]
  [N215] DOWN_STREAK3_FREQ120 = ts_mean((((returns < 0) * (delay(returns, 1) < 0)) * (delay(returns, 2) < 0)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0029, -0.0092, 0.001]
  [N215] STREAK_BALANCE120 = ts_mean(((((returns < 0) * (delay(returns, 1) < 0)) * (delay(returns, 2) < 0)) - (((returns > 0) * (delay(returns, 1) > 0)) * (delay(returns, 2) > 0))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0087, -0.0107, 0.0099]
  [N216] IDIO_MOM_SKIP20 = delay(ts_sum((returns - mkt_ret), 100), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0, 0.0245, -0.0294]
  [N216] IDIO_MONTH_WINRATE120 = ts_mean((ts_sum((returns - mkt_ret), 20) > 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0072, 0.0155, -0.0334]
  [N216] IDIO_ACCEL20_120 = -((ts_sum((returns - mkt_ret), 20) - (ts_sum((returns - mkt_ret), 120) / 6)))  -> short_only (top-quintile excess {'v2019': 20.33, 'v2020': -4.05, 'v2021': -23.34} bp/day: no long-side signal); Rank IC [0.0684, 0.0296, 0.01]; long bp [20.33, -4.05, -23.34]; turnover 0.063
  [N217] RANGE_COMPRESS5_60 = -((ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06)))  -> short_only (top-quintile excess {'v2019': 0.35, 'v2020': -20.42, 'v2021': -10.05} bp/day: no long-side signal); Rank IC [0.0478, 0.0181, 0.0186]; long bp [0.35, -20.42, -10.05]; turnover 0.091
  [N217] IVOL_PCTL120 = -(ts_rank(ts_std((returns - mkt_ret), 10), 120))  -> accepted; Rank IC [0.0629, 0.0294, 0.0306]; long bp [13.3, -7.18, 0.47]; turnover 0.084
  [N217] RANGE_ZSCORE20_120 = -(ts_zscore(ts_mean(((high / low) - 1), 20), 120))  -> short_only (top-quintile excess {'v2019': 1.13, 'v2020': -10.78, 'v2021': -5.71} bp/day: no long-side signal); Rank IC [0.0478, 0.0234, 0.0436]; long bp [1.13, -10.78, -5.71]; turnover 0.013
  [N218] PRE_BOARD_RANGE240 = -((ts_sum(where((limit_up > 0.5), ((delay(high, 1) / delay(low, 1)) - 1), 0), 240) / (ts_sum(limit_up, 240) + 1)))  -> correlated (rank correlation 0.75 with BOARD_LATE_SEAL250); Rank IC [0.0431, 0.0496, 0.0268]; long bp [6.53, 16.15, 8.54]; turnover 0.004
  [N218] POST_LIMITDOWN_RANGE240 = (ts_sum(where((delay(limit_down, 1) > 0.5), ((high / low) - 1), 0), 240) / (ts_sum(delay(limit_down, 1), 240) + 1))  -> accepted; Rank IC [-0.0266, -0.0295, -0.0167]; long bp [-0.99, 5.8, 14.68]; turnover 0.005
  [N218] BIGMOVE_RANGE_ASYM120 = -((ts_sum(where(((returns > 0.05) * (1 - limit_up)), ((high / low) - 1), 0), 120) / (ts_sum(where((returns < -0.05), ((high / low) - 1), 0), 120) + 0.001)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0066, -0.0264, 0.0184]
  [N219] POST_SPIKE_WEEK_IDIO180 = (ts_sum(where(delay((volume > (2 * ts_median(volume, 60))), 5), (pct_change(close, 5) - ts_sum(mkt_ret, 5)), 0), 180) / (ts_sum(delay((volume > (2 * ts_median(volume, 60))), 5), 180) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0232, -0.0, -0.0271]
  [N219] BEST_WORST_ORDER60 = (ts_argmax((returns - mkt_ret), 60) - ts_argmin((returns - mkt_ret), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0231, -0.0108, 0.0007]
  [N219] IDIO_ABVOL_CORR120 = -(ts_corr((returns - mkt_ret), (volume / (ts_median(volume, 60) + 1)), 120))  -> accepted; Rank IC [0.0277, 0.0055, 0.0152]; long bp [9.46, -3.07, 9.17]; turnover 0.018
  [N220] SURGE_FAIL_AGE120 = ts_argmax((((high / delay(close, 1)) - 1) * (returns < 0)), 120)  -> accepted; Rank IC [-0.0147, -0.0161, -0.0226]; long bp [3.91, 0.14, 7.89]; turnover 0.034
  [N220] DIP_RECOVER_AGE120 = ts_argmax(((1 - (low / delay(close, 1))) * (returns > 0)), 120)  -> accepted; Rank IC [-0.0134, -0.02, -0.0295]; long bp [1.74, 8.65, 12.66]; turnover 0.032
  [N220] FAILED_SURGE_ATTN120 = (ts_sum(where((((high / delay(close, 1)) > 1.05) * (returns < 0)), (volume / ts_median(volume, 60)), 0), 120) / (ts_sum((((high / delay(close, 1)) > 1.05) * (returns < 0)), 120) + 1))  -> correlated (rank correlation -0.96 with SURGE_FAIL_FREQ120); Rank IC [-0.0299, -0.0291, -0.0251]; long bp [nan, nan, nan]; turnover 0.009

== Your task (round 23) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N111: Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that are not followed through reveal speculative board-c | factors: ['(ts_sum(where((delay(limit_up, 1) > 0.5), (returns - mkt_ret), 0), 250) / (ts_sum(delay(limit_up, 1), 250) + 1))', '-(ts_sum((limit_up * delay(limit_up, 1)), 250))', '-((ts_sum(limit_up, 20) / (ts_sum(limit_up, 250) + 1)))']
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N145: Intraday whipsaw below the board: large intraday swings that fail (surge then close down) or recover (crash then close up) reveal speculativ | factors: ['-(ts_mean((((high / delay(close, 1)) > 1.05) * (returns < 0)), 120))', 'ts_mean((((low / delay(close, 1)) < 0.96) * (returns > 0)), 120)', '-(ts_sum((((high / delay(close, 1)) > 1.04) * ((low / delay(close, 1)) < 0.96)), 120))']
   - 1 x crossover N111 x N130: [Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that a] x [Attention around limit-up events: limit-ups achieved on heavy relative volume, followed by]
   - 1 x crossover N30 x N130: [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ] x [Attention around limit-up events: limit-ups achieved on heavy relative volume, followed by]
   - 1 x crossover N30 x N145: [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ] x [Intraday whipsaw below the board: large intraday swings that fail (surge then close down) ]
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
