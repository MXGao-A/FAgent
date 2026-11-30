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

== Library: 181 factors in 112 families (family size, representative, stats) ==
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
  [4 FULL] VOL_AUTOCORR60 = -(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60)) | Rank IC [0.0232, 0.032, 0.0064] | long bp [11.76, 26.01, -11.24] | turnover 0.008
        also: VOL_TAIL_RATIO60, VOLW_IDIO_RATIO60, TAIL_FATNESS60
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
  [4 FULL] SPIKE_DAY_IDIO120 = -((ts_sum(where((volume > (2 * ts_median(volume, 60))), (returns - mkt_ret), 0), 120) / (ts_sum((volume > (2 * ts_median(volume, 60))), 120) + 1))) | Rank IC [0.0321, 0.0168, 0.0284] | long bp [5.56, 1.05, 15.79] | turnover 0.017
        also: SPIKE_DIRECTION_BAL120, IDIO_ABVOL_CORR120, HEAVY_UPSIDE_ASYM120
  [3] DVOL_INSTAB20 = -(ts_std(log((dollar_volume + 1)), 20)) | Rank IC [0.0666, 0.0369, 0.0215] | long bp [23.03, 12.59, -6.27] | turnover 0.037
        also: PV_CORR20, ATTN_RANK_PEAK_GAP120
  [3] VOL_RESPONSE60 = -(ts_corr(delay(returns, 1), log((volume + 1)), 60)) | Rank IC [0.0348, 0.03, 0.026] | long bp [10.88, 10.84, -0.14] | turnover 0.03
        also: LEVERAGE_EFFECT60, UPSHOCK_RANGE_FEEDBACK60
  [3] MAXRET_AGE120 = ts_argmax((returns - mkt_ret), 120) | Rank IC [-0.0221, -0.0211, -0.0283] | long bp [-2.37, 12.52, 8.29] | turnover 0.034
        also: VWAP_JUMP_AGE120, BEST_IDIO_WEEK_AGE120
  [3] OPEN_ABOVE_HIGH60 = -(ts_mean((open > delay(high, 1)), 60)) | Rank IC [0.0194, 0.0165, 0.0166] | long bp [8.09, 7.78, 7.08] | turnover 0.014
        also: OPEN_INSIDE_RANGE60, FILLED_GAPDOWN_FREQ120
  [3] RANGE_MKT_SENS120 = -(ts_corr(((high - low) / close), abs(index_ret), 120)) | Rank IC [-0.0435, -0.0159, -0.0164] | long bp [17.4, -8.74, 12.61] | turnover 0.008
        also: SYS_VOL_SYNC120, VOL_MKT_ABS_CORR120
  [3] ATTN_SPIKE_COUNT120 = -(ts_sum((dollar_volume > (3 * ts_median(dollar_volume, 60))), 120)) | Rank IC [0.0421, 0.0264, 0.0305] | long bp [17.97, 14.9, 10.02] | turnover 0.002
        also: DVOL_CONCENTRATION120, SCALED_JUMP_FREQ120
  [3] BOARD_LATE_SEAL250 = -((ts_sum(where((limit_up > 0.5), ((close - vwap) / vwap), 0), 250) / (ts_sum(limit_up, 250) + 1))) | Rank IC [0.0354, 0.041, 0.0276] | long bp [6.08, 15.13, 6.67] | turnover 0.005
        also: BOARD_ATTN_RANK250, PRE_BOARD_ATTN240
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5
  [2] BROKEN_LIMIT60 = -(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60)) | Rank IC [0.0429, 0.0465, 0.0465] | long bp [40.63, -4.76, nan] | turnover 0.012
        also: HEAVY_BROKEN_BOARD230
  [2] PRICE_RANGE_CORR60 = -(ts_corr(close, log((high / low)), 60)) | Rank IC [0.0496, 0.035, 0.017] | long bp [25.07, 14.94, -1.92] | turnover 0.011
        also: CLOSE_DVOL_CORR60
  [2] SPIKE_FADE120 = (ts_sum(where(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), (returns - mkt_ret), 0), 120) / (ts_sum(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), 120) + 1)) | Rank IC [-0.0304, -0.0106, -0.0294] | long bp [9.26, -9.86, 11.48] | turnover 0.013
        also: UPSHOCK_CLUSTER120
  [2] CLOSE_VWAP_PREM60 = -(ts_mean(((close - vwap) / vwap), 60)) | Rank IC [0.0362, 0.0009, 0.0288] | long bp [23.84, -5.76, 17.25] | turnover 0.018
        also: HEAVY_DAY_CLOSE_LOC60
  [2] WEEKLY_IVOL_PERSIST120 = -(ts_corr(ts_std((returns - mkt_ret), 5), delay(ts_std((returns - mkt_ret), 5), 5), 120)) | Rank IC [0.0231, 0.0314, 0.0084] | long bp [12.91, 17.78, -1.52] | turnover 0.003
        also: ATTN_LEADS_IVOL120
  [2] OVN_MOVE_SHARE60 = -((ts_sum(abs((open - delay(close, 1))), 60) / (ts_sum((high - low), 60) + 1e-06))) | Rank IC [0.0329, 0.0336, 0.0124] | long bp [12.47, 24.1, -5.4] | turnover 0.012
        also: OVN_VOL_SHARE120
  [2] SPIKE_DAY_WORST120 = ts_min(where((dollar_volume > (2 * ts_median(dollar_volume, 60))), (returns - mkt_ret), 0), 120) | Rank IC [0.0384, 0.0377, 0.0347] | long bp [8.55, 10.78, 10.68] | turnover 0.009
        also: DIP_DAY_IDIO120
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
  [1] LIMITDOWN_HEAVY_RATIO230 = (ts_sum(where((limit_down > 0.5), (volume / (ts_mean(volume, 20) + 1)), 0), 230) / (ts_sum(limit_down, 230) + 1)) | Rank IC [-0.0184, -0.0203, -0.0089] | long bp [-3.39, -0.4, 22.25] | turnover 0.005
  [1] SURGE_FAIL_FREQ120 = -(ts_mean((((high / delay(close, 1)) > 1.05) * (returns < 0)), 120)) | Rank IC [0.0296, 0.0301, 0.0289] | long bp [nan, nan, nan] | turnover 0.008
  [1] QUIET_UPDAY_SHARE60 = ts_mean(((returns > mkt_ret) * (volume < ts_median(volume, 20))), 60) | Rank IC [0.0335, 0.0213, 0.0168] | long bp [6.98, 8.08, -0.05] | turnover 0.015
  [1] WEEKLY_SURGE_FAIL120 = -(ts_mean((((ts_max(high, 5) / delay(close, 5)) > 1.1) * (pct_change(close, 5) < 0)), 120)) | Rank IC [0.0369, 0.0412, 0.0253] | long bp [nan, 11.35, nan] | turnover 0.006
  [1] WEEKLY_DIP_RECOVER120 = -(ts_mean((((ts_min(low, 5) / delay(close, 5)) < 0.9) * (pct_change(close, 5) > 0)), 120)) | Rank IC [0.0336, 0.036, 0.0299] | long bp [nan, nan, nan] | turnover 0.006
  [1] WEAKMKT_LIMITUP_SHARE250 = (ts_sum((limit_up * (index_ret < 0)), 250) / (ts_sum(limit_up, 250) + 1)) | Rank IC [-0.0304, -0.0316, -0.0128] | long bp [nan, nan, nan] | turnover 0.005
  [1] POST_BOARD_VOL_SHRINK250 = (ts_sum(where((delay(limit_up, 1) > 0.5), (volume < delay(volume, 1)), 0), 250) / (ts_sum(delay(limit_up, 1), 250) + 1)) | Rank IC [-0.0165, -0.0191, -0.0193] | long bp [nan, 11.79, 9.06] | turnover 0.006
  [1] POST_UPSHOCK_WEEK240 = -((ts_sum(where(((delay(returns, 5) - delay(mkt_ret, 5)) > 0.05), (pct_change(close, 5) - ts_sum(mkt_ret, 5)), 0), 240) / (ts_sum(((delay(returns, 5) - delay(mkt_ret, 5)) > 0.05), 240) + 1))) | Rank IC [0.0122, 0.0055, 0.0314] | long bp [0.03, -8.14, 9.01] | turnover 0.005
  [1] PANIC_DAY_RECOVERY120 = (ts_sum(where((index_ret < -0.015), ((close - low) / delay(close, 1)), 0), 120) / (ts_sum((index_ret < -0.015), 120) + 1)) | Rank IC [-0.0297, -0.0267, -0.0427] | long bp [2.36, -1.8, 14.56] | turnover 0.006
  [1] WEEKLY_VOL_CONC60 = -(ts_mean((ts_max(volume, 5) / (ts_sum(volume, 5) + 1)), 60)) | Rank IC [0.0331, 0.0291, 0.0146] | long bp [13.62, 9.73, 6.76] | turnover 0.004
  [1] MONTHLY_IDIO_TROUGH200 = ts_min((pct_change(close, 20) - ts_sum(mkt_ret, 20)), 200) | Rank IC [0.0197, 0.0313, 0.0219] | long bp [-2.42, 10.86, -3.92] | turnover 0.003
  [1] SPIKE_WORST_AGE120 = ts_argmin(where((dollar_volume > (2 * ts_median(dollar_volume, 60))), (returns - mkt_ret), 0), 120) | Rank IC [-0.0184, -0.0197, -0.0289] | long bp [6.41, 3.65, 13.31] | turnover 0.034
  [1] STYLE_CORR_SHIFT20_120 = (ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 20) - ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)) | Rank IC [-0.0365, -0.0234, -0.0036] | long bp [22.43, 14.25, -9.55] | turnover 0.048
  [1] HEAVY_RANGE_ASYM120 = (ts_sum(where(((returns > 0) * (dollar_volume > ts_median(dollar_volume, 60))), ((high / low) - 1), 0), 120) / (ts_sum(where(((returns < 0) * (dollar_volume > ts_median(dollar_volume, 60))), ((high / low) - 1), 0), 120) + 1e-06)) | Rank IC [-0.0277, -0.0094, -0.0257] | long bp [8.45, -3.3, 7.06] | turnover 0.015
  [1] NEARBOARD_ATTN120 = -(ts_mean(where(((returns > 0.07) * (1 - limit_up)), (volume / (ts_mean(volume, 20) + 1)), 0), 120)) | Rank IC [0.0148, 0.0099, 0.0366] | long bp [7.68, -2.37, 1.39] | turnover 0.005
  [1] DIP_REBOUND_FREQ120 = ts_mean((((delay(returns, 1) - delay(mkt_ret, 1)) < -0.03) * ((returns - mkt_ret) > 0.03)), 120) | Rank IC [-0.0248, -0.0322, -0.037] | long bp [nan, -0.96, 10.28] | turnover 0.005
  [1] SELLOFF_LIQUIDITY120 = (ts_sum(where((mkt_breadth < 0.3), (dollar_volume / ts_mean(dollar_volume, 20)), 0), 120) / (ts_sum((mkt_breadth < 0.3), 120) + 1)) | Rank IC [-0.0327, -0.0248, -0.0279] | long bp [1.12, -1.33, 15.01] | turnover 0.009
  [1] VOL_CONFIRMED_REVERSAL5 = -((pct_change(close, 5) * ((ts_mean(dollar_volume, 5) / ts_mean(dollar_volume, 60)) - 1))) | Rank IC [0.0392, 0.0145, 0.0133] | long bp [10.17, -5.22, 9.07] | turnover 0.334
  [1] SURGE_UP_FREQ60 = -(ts_mean(((returns > mkt_ret) * (volume > (1.5 * delay(volume, 1)))), 60)) | Rank IC [0.042, 0.0226, 0.0303] | long bp [11.33, 1.47, 0.56] | turnover 0.02
  [1] POST_SPIKE_DRIFT120 = (ts_sum(where((delay(volume, 1) > (2 * delay(ts_median(volume, 60), 1))), (returns - mkt_ret), 0), 120) / (ts_sum((delay(volume, 1) > (2 * delay(ts_median(volume, 60), 1))), 120) + 1)) | Rank IC [-0.0237, -0.0038, -0.0268] | long bp [7.63, -4.04, 10.94] | turnover 0.016
  [1] IVOL_PCTL120 = -(ts_rank(ts_std((returns - mkt_ret), 10), 120)) | Rank IC [0.0629, 0.0294, 0.0306] | long bp [13.3, -7.18, 0.47] | turnover 0.084
  [1] DIP_RECOVER_AGE120 = ts_argmax(((1 - (low / delay(close, 1))) * (returns > 0)), 120) | Rank IC [-0.0134, -0.02, -0.0295] | long bp [1.74, 8.65, 12.66] | turnover 0.032
  [1] SURGE_FAIL_AGE120 = ts_argmax((((high / delay(close, 1)) - 1) * (returns < 0)), 120) | Rank IC [-0.0147, -0.0161, -0.0226] | long bp [3.91, 0.14, 7.89] | turnover 0.034
  [1] BETA_SHIFT20_120 = -(((ts_cov(returns, mkt_ret, 20) / (ts_cov(mkt_ret, mkt_ret, 20) + 1e-08)) - (ts_cov(returns, mkt_ret, 120) / (ts_cov(mkt_ret, mkt_ret, 120) + 1e-08)))) | Rank IC [-0.0276, -0.0123, -0.0053] | long bp [15.49, 10.11, 11.96] | turnover 0.062
  [1] IDIO_AUTOCORR60 = -(ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 60)) | Rank IC [0.0293, 0.0093, 0.0142] | long bp [11.26, -4.45, 5.87] | turnover 0.026
  [1] QUIET_JUMP_FREQ120 = -(ts_mean(((abs((returns - mkt_ret)) > 0.05) * (volume < ts_median(volume, 20))), 120)) | Rank IC [0.0379, 0.0424, 0.0327] | long bp [nan, nan, nan] | turnover 0.005
  [1] TAIL_QSPREAD120 = -(((ts_quantile((returns - mkt_ret), 120, 0.95) - ts_quantile((returns - mkt_ret), 120, 0.05)) / ((ts_quantile((returns - mkt_ret), 120, 0.75) - ts_quantile((returns - mkt_ret), 120, 0.25)) + 1e-06))) | Rank IC [0.0399, 0.036, 0.0049] | long bp [15.19, 19.29, -4.87] | turnover 0.017
  [1] RALLY_NEXTDAY_IDIO120 = (ts_sum(where((delay(mkt_breadth, 1) > 0.7), (returns - mkt_ret), 0), 120) / (ts_sum((delay(mkt_breadth, 1) > 0.7), 120) + 1)) | Rank IC [-0.0405, -0.0155, -0.0058] | long bp [15.3, -5.15, -9.57] | turnover 0.013
  [1] WHIPSAW_RESOLVE120 = ts_mean(where((((high > (1.04 * delay(close, 1))) * (low < (0.96 * delay(close, 1)))) > 0.5), sign((returns - mkt_ret)), 0), 120) | Rank IC [-0.0157, -0.0235, -0.0156] | long bp [-1.33, 5.97, 5.74] | turnover 0.012
  [1] LIMIT_TOUCH_COLLAPSE250 = -(ts_sum(((high > (1.095 * delay(close, 1))) * (returns < 0.03)), 250)) | Rank IC [0.0341, 0.0407, 0.0252] | long bp [nan, nan, nan] | turnover 0.004
  [1] LIMITDOWN_TOUCH_RECOVER250 = ts_sum(((low < (0.905 * delay(close, 1))) * (returns > -0.03)), 250) | Rank IC [-0.0198, -0.0336, -0.0178] | long bp [nan, nan, nan] | turnover 0.005
  [1] IVOL_JUMP_AGE120 = ts_argmax((ts_std((returns - mkt_ret), 20) / (delay(ts_std((returns - mkt_ret), 60), 20) + 1e-06)), 120) | Rank IC [-0.0187, -0.022, -0.016] | long bp [7.26, 4.36, 11.51] | turnover 0.03
  [1] SIGN_ATTN_CORR60 = ts_corr(sign((returns - mkt_ret)), rank(dollar_volume), 60) | Rank IC [-0.0245, -0.0082, -0.0155] | long bp [3.95, -0.6, -1.37] | turnover 0.034
  [1] LEFT_TAIL_TROUGH_AGE120 = ts_argmin(ts_quantile((returns - mkt_ret), 20, 0.1), 120) | Rank IC [-0.013, -0.0147, -0.0193] | long bp [2.87, 4.08, 2.62] | turnover 0.028
  [1] POST_BOARD_DIP_SHARE250 = -((ts_sum((delay(limit_up, 1) * (low < (0.96 * delay(close, 1)))), 250) / (ts_sum(delay(limit_up, 1), 250) + 1))) | Rank IC [0.0368, 0.0337, 0.0157] | long bp [nan, 15.69, 12.28] | turnover 0.006
  [1] POST_BOARD_HEAVY_FADE250 = -((ts_sum((delay(limit_up, 1) * ((returns < 0) * (volume > delay(volume, 1)))), 250) / (ts_sum(delay(limit_up, 1), 250) + 1))) | Rank IC [0.0274, 0.0316, 0.0072] | long bp [nan, nan, nan] | turnover 0.005
  [1] SMALLDAY_IDIO120 = (ts_sum(where((index_ret < mkt_ret), (returns - mkt_ret), 0), 120) / (ts_sum((index_ret < mkt_ret), 120) + 1)) | Rank IC [-0.0447, -0.0129, -0.0042] | long bp [14.55, 3.93, 0.58] | turnover 0.006

== Hypothesis tree (most recent 40 nodes) ==
  N221 (explore, parent R, round 23): Serial dependence of returns: stocks whose idiosyncratic returns trend (positive autocorrelation, weekly variance larger | tried 3, accepted 1, best |IC| 0.0176
      notes: IDIO_AUTOCORR60 was accepted with modest IC (0.029/0.009/0.014) and negative 2020 long bp; the weekly variance ratio and weekly autocorrelation were weak (|IC| < 0.011). Daily idio autocorrelation is the only usable serial-dependence signal.
  N222 (explore, parent R, round 23): Seasoning and trading interruptions: recently listed stocks still carry IPO hype and overpricing, and stocks with freque | tried 3, accepted 0, best |IC| 0.0141
      notes: Listing age (0.014) and suspension frequency (0.009) were just below the IC bar, and resumption drift was empty. Seasoning and trading interruptions are not priced in CSI 1000. Abandon.
  N223 (explore, parent R, round 23): Closing-price noise: when close-to-close returns are much noisier than VWAP-to-VWAP returns, the closing price is pushed | tried 3, accepted 0, best |IC| 0.0487
      notes: The closing-deviation magnitude had strong IC (0.039/0.056/0.052) but was short-only (2019 long bp -9.9); VWAP-vs-close noise ratios flipped sign. Closing noise finds losers, not winners.
  N224 (explore, parent R, round 23): Long-horizon reversal: small-cap A-shares that rose strongly over the past year (excluding the last month) are overvalue | tried 3, accepted 0, best |IC| 0.0124
      notes: Long-horizon reversal and the MA gap flipped sign across years, and the price percentile went over the look-back limit. Year-scale reversal is unstable in small caps. Abandon.
  N225 (mutate, parent N111, round 23): Instead of discrete daily limit events, test weekly price-volume elasticity: stocks whose weekly volume growth moves wit | tried 3, accepted 0, best |IC| 0.0122
      notes: Weekly price-volume elasticities were weak (|IC| <= 0.012) or flipped. Weekly volume-return coupling adds nothing.
  N226 (mutate, parent N30, round 23): Instead of the shape of idio return volatility, test how often a stock prints fresh 20-day extremes: frequent new lows m | tried 3, accepted 0, best |IC| 0.0040
      notes: New 20-day high and low frequencies and their balance all flipped sign (2020 vs 2021). Fresh-extreme frequency is unstable. Abandon.
  N227 (mutate, parent N145, round 23): Instead of large single-session whipsaws, test volume-weighted closing pressure (money flow): where the close sits in th | tried 3, accepted 1, best |IC| 0.0341
      notes: HEAVY_DAY_CLOSE_LOC60 was accepted (IC -0.044/-0.017/-0.042, 2020 long bp slightly negative); unweighted money flow was short-only and the close-location/volume correlation flipped. Close location only works when restricted to heavy days.
  N228 (crossover, parent N111, round 23): Quiet boards versus crowded boards: limit-ups reached on low relative volume and low cross-sectional attention are news- | tried 3, accepted 1, best |IC| 0.0203
      notes: BOARD_ATTN_RANK250 was accepted with weak IC (~0.02) and negative 2019 long bp; the quiet-board share went over the look-back limit (nested 60-day median) and the post-board week drift was weak. Keep nested windows within 252.
  N229 (crossover, parent N30, round 23): Asymmetric idio risk on attention days and outside limit days: winners have their idio upside on quiet days and no lotte | tried 3, accepted 1, best |IC| 0.0321
      notes: HEAVY_UPSIDE_ASYM120 was accepted (2020 IC only 0.004, long bp -13); non-limit idio skew flipped and the non-limit up tail was a repeat. Attention-conditioned upside asymmetry is nearly mined.
  N230 (crossover, parent N30, round 23): Asymmetry of intraday excursions: stocks whose intraday upside excursions above the prior close are more volatile and la | tried 3, accepted 0, best |IC| 0.0351
      notes: Excursion volatility asymmetry was -0.90 correlated with RET_RANGE_CORR60; high giveback and the excursion tail ratio had stable IC but were short-only. Intraday excursion asymmetry finds losers.
  N231 (explore, parent R, round 24): Tail fatness, separate from volatility level and skew: stocks whose idiosyncratic returns are dominated by a few extreme | tried 3, accepted 2, best |IC| 0.0269
      notes: TAIL_FATNESS60 and TAIL_QSPREAD120 were accepted but both decay to ~0.005-0.007 IC in 2021 with negative 2021 long bp; max-abs share flipped. Tail shape beyond volatility is thin and fading.
  N232 (explore, parent R, round 24): Volume leading idiosyncratic returns: when yesterday's trading activity predicts today's idiosyncratic return, informed  | tried 3, accepted 0, best |IC| 0.0223
      notes: Volume leading idio returns was unstable or weak; the volume-change correlation was an exact copy (-1.00) of IDIO_DVOL_CHANGE_CORR60. Abandon volume-leads-return.
  N233 (explore, parent R, round 24): Early-session drift: the move from the open to the day's VWAP shows how institutions trade through the session after the | tried 3, accepted 0, best |IC| 0.0424
      notes: Early-session drift had strong IC (-0.044/-0.030/-0.054) but was -0.93 to -0.95 correlated with EXCURSION_ASYM60 (full family); the follow-through correlation flipped. Open-to-vwap is already covered.
  N234 (explore, parent R, round 24): Volume-conditioned return persistence (Llorente et al.): idio moves on heavy volume tend to continue when they come from | tried 3, accepted 0, best |IC| 0.0134
      notes: Llorente-style volume-conditioned persistence was unstable or weak (|IC| <= 0.013) in every form. Abandon.
  N235 (mutate, parent N111, round 24): Instead of discrete limit boards, this node tests market-wide herding: stocks that draw abnormal volume on broad rally d | tried 3, accepted 1, best |IC| 0.0206
      notes: Only RALLY_NEXTDAY_IDIO120 was accepted, with fading IC and negative long bp in 2020/2021; rally-day volume and breadth-volume correlation flipped. Herding on broad rallies is a weak vein.
  N236 (mutate, parent N30, round 24): Instead of the shape of idio return risk, this node tests shifts in cross-sectional attention: stocks whose relative tra | tried 3, accepted 1, best |IC| 0.0367
      notes: ATTN_RANK_PEAK_GAP120 was accepted (stable IC ~0.03 but thin long bp); attention-rank shift and abnormal-volume rank had good IC but were short-only. Rising relative attention marks losers, not winners.
  N237 (mutate, parent N145, round 24): Instead of intraday whipsaws, this node tests close-to-close jump risk: frequent large idio jumps, especially on thin vo | tried 3, accepted 2, best |IC| 0.0377
      notes: QUIET_JUMP_FREQ120 and SCALED_JUMP_FREQ120 were accepted with stable IC 0.025-0.042; jump sign balance hit a full family. Jump frequency works; jump direction is crowded.
  N238 (crossover, parent N111, round 24): Board context and attention: limit-ups on broad rally days are beta-driven rather than stock-specific, limit-downs on he | tried 3, accepted 1, best |IC| 0.0183
      notes: PRE_BOARD_ATTN240 was accepted with weak IC (~0.018) but positive long bp every year; breadth-timed boards and limit-down attention were weak. Board context is near exhausted.
  N239 (crossover, parent N30, round 24): The shape of idio returns on attention days: winners have attention days that are neither lottery-skewed nor dominated b | tried 3, accepted 0, best |IC| 0.0239
      notes: Attention-day idio skew and tail ratio flipped sign; the spike absolute-move age was 0.75 correlated with MAXRET_AGE120. Shape of returns on spike days is not priced.
  N240 (crossover, parent N30, round 24): Asymmetric resolution of intraday excursions: winners recover more of their intraday dips than they give back of their i | tried 3, accepted 1, best |IC| 0.0455
      notes: WHIPSAW_RESOLVE120 was accepted (weak IC, negative 2019 long bp); surge giveback was strong and stable (0.043-0.048) but crowded into the IVOL60 family; dip/surge capture ratio was weak.
  N241 (explore, parent R, round 25): Capital gains overhang: the volume-weighted cost basis of recent holders relative to the current price drives dispositio | tried 3, accepted 0, best |IC| 0.0317
      notes: Capital gains overhang was a repeat with a 2020 long bp of -22; the cost-basis shift and trapped-volume share flipped sign. VWAP cost basis is not a stable long signal. Abandon.
  N242 (explore, parent R, round 25): Overnight-intraday tug of war: stocks whose overnight moves are reversed during the session (or vice versa) show a confl | tried 3, accepted 0, best |IC| 0.0073
      notes: Overnight-intraday tug of war came out as structural copies of ROC0, and the net overnight share was weak (0.007). Abandon.
  N243 (explore, parent R, round 25): Directional money flow: the share of traded value that occurs on relative down days versus relative up days reveals whet | tried 3, accepted 1, best |IC| 0.0327
      notes: Only SIGN_ATTN_CORR60 was accepted, and it is weak (long bp near zero). Down-day dollar volume share had good IC but was short-only; the down/up volume ratio fell into the full TREND_SHARPE60 family.
  N244 (explore, parent R, round 25): Where volume trades within the day's range: a vwap that sits below the range midpoint means most volume changed hands ne | tried 3, accepted 0, best |IC| 0.0216
      notes: VWAP location within the range was short-only, both unweighted and heavy-day weighted, and its follow-through flipped. Abandon VWAP-in-range.
  N245 (mutate, parent N111, round 25): Instead of discrete limit boards, test continuous intraday drift efficiency over a month: how much of the daily ranges i | tried 3, accepted 0, best |IC| 0.0303
      notes: Intraday drift efficiency had a strong 2019 IC (-0.064) but was short-only; the other two were copies of ROC0. The open-to-close path is exhausted.
  N246 (mutate, parent N30, round 25): Instead of the asymmetry of idio volatility, test exposure to market breadth: stocks that move with the fraction of risi | tried 3, accepted 0, best |IC| 0.0100
      notes: Breadth beta and breadth-idio correlations were weak or flipped (|IC| <= 0.01). Breadth exposure is not priced. Abandon.
  N247 (mutate, parent N145, round 25): Instead of large intraday whipsaws, test price stickiness: the frequency of near-zero returns, tiny ranges and indecisiv | tried 3, accepted 0, best |IC| 0.0272
      notes: Zero-return and tiny-range frequency had stable IC but were short-only; doji frequency was weak. Price stickiness finds losers.
  N248 (crossover, parent N111, round 25): Board origin and idio risk: limit-ups that arrive without a prior run-up are news-driven, and stocks whose upside comes  | tried 3, accepted 0, best |IC| 0.0434
      notes: Board origin was strong (|IC| up to 0.054) but crowded into the full LIMIT_BALANCE250 family or correlated -0.91 with LIMIT_VAR_SHARE120. Board-count variants are saturated.
  N249 (crossover, parent N111, round 25): Touched-but-failed limits and post-board whipsaws: sessions that touch the limit price intraday but close far away, and  | tried 3, accepted 2, best |IC| 0.0418
      notes: LIMIT_TOUCH_COLLAPSE250 and LIMITDOWN_TOUCH_RECOVER250 were accepted (stable IC 0.02-0.04); the post-board whipsaw was strong but fell into the full WHIPSAW family. Touched-limit outcomes still work.
  N250 (crossover, parent N30, round 25): Timing of idio risk-shape shocks: how recently a stock's monthly idio skew peaked, its left tail was worst, or its idio  | tried 3, accepted 2, best |IC| 0.0189
      notes: LEFT_TAIL_TROUGH_AGE120 and IVOL_JUMP_AGE120 were accepted, with modest IC and positive long bp; skew peak age was weak. Recency of risk shocks still adds thin, positive-long signals.
  N251 (explore, parent R, round 26): Range-based price impact: how much intraday range a stock prints per unit of traded value measures market depth. Illiqui | tried 3, accepted 0, best |IC| 0.0159
  N252 (explore, parent R, round 26): Size-style exposure inside the pool: the gap between the cap-weighted benchmark and the equal-weighted pool return is a  | tried 3, accepted 1, best |IC| 0.0206
  N253 (explore, parent R, round 26): Liquidity floor and dry-ups: stocks whose trading never dries up relative to their norm have a stable investor base, whi | tried 3, accepted 0, best |IC| 0.0304
  N254 (explore, parent R, round 26): Systematic coskewness: stocks that do well when the market makes large moves of either sign (positive coskewness) are he | tried 3, accepted 0, best |IC| 0.0097
  N255 (mutate, parent N111, round 26): Instead of discrete limit boards, test ordinary closing strength: how often a stock closes at the very top or bottom of  | tried 3, accepted 0, best |IC| 0.0286
  N256 (mutate, parent N30, round 26): Instead of the shape of total idio risk, test where a stock's risk lives: the split of volatility between the overnight  | tried 3, accepted 1, best |IC| 0.0265
  N257 (mutate, parent N145, round 26): Instead of the intraday shape of whipsaws, test the aftermath of big close-to-close moves: how much volume, range and ga | tried 3, accepted 0, best |IC| 0.0471
  N258 (crossover, parent N145, round 26): Whipsaws around limit-up events: boards started from a low open, dips on the day after a board, and heavy-volume fades a | tried 3, accepted 2, best |IC| 0.0287
  N259 (crossover, parent N30, round 26): Idio outcomes and risk on intraday excursion days: what a stock's idiosyncratic return is on days it surges or dips shar | tried 3, accepted 1, best |IC| 0.0453
  N260 (crossover, parent N111, round 26): Attention inside board chains: how volume grows on the second consecutive board, whether attention persists a week after | tried 3, accepted 0, best |IC| 0.0345

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((close - vwap) / vwap)
  ((high - low) / close)
  ((high - low) / open)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (dollar_volume / ts_mean(dollar_volume, 20))
  (high / delay(close, 1))
  (open / delay(close, 1))
  (ts_sum(limit_up, 250) + 1)
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))
  max((returns - mkt_ret), 0)
  min((returns - mkt_ret), 0)

== Ledger: 780 candidates: unstable 247, accepted 161, weak 109, short_only 101, correlated 58, crowded 47, unoriginal 30, invalid 11, too_complex 10, empty 3, repeat 3 ==

== Previous round (26) ==
  [N251] RANGE_IMPACT60 = ts_mean((((high - low) / close) / sqrt((dollar_volume + 1))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0046, -0.0022, 0.0045]
  [N251] RANGE_IMPACT_INSTAB60 = -((ts_std((((high - low) / close) / sqrt((dollar_volume + 1))), 60) / (ts_mean((((high - low) / close) / sqrt((dollar_volume + 1))), 60) + 1e-09)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0282, 0.0265, -0.007]
  [N251] RANGE_IMPACT_Z120 = -(ts_zscore(ts_mean((((high - low) / close) / sqrt((dollar_volume + 1))), 5), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0108, 0.0058, -0.0147]
  [N252] STYLE_BETA120 = (ts_cov((returns - mkt_ret), (index_ret - mkt_ret), 120) / (ts_cov((index_ret - mkt_ret), (index_ret - mkt_ret), 120) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.029, 0.0156, -0.0147]
  [N252] STYLE_CORR250 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0289, 0.0066, -0.0265]
  [N252] SMALLDAY_IDIO120 = (ts_sum(where((index_ret < mkt_ret), (returns - mkt_ret), 0), 120) / (ts_sum((index_ret < mkt_ret), 120) + 1))  -> accepted; Rank IC [-0.0447, -0.0129, -0.0042]; long bp [14.55, 3.93, 0.58]; turnover 0.006
  [N253] DVOL_FLOOR_RATIO60 = (ts_min(dollar_volume, 20) / (ts_mean(dollar_volume, 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.024, 0.0116, -0.0117]
  [N253] DVOL_DRYUP_FREQ120 = -(ts_mean((dollar_volume < (0.5 * ts_median(dollar_volume, 60))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.013, 0.0224, -0.0287]
  [N253] DVOL_MEDIAN_SHIFT20_120 = -((ts_median(dollar_volume, 20) / (ts_median(dollar_volume, 120) + 1)))  -> short_only (top-quintile excess {'v2019': -7.37, 'v2020': -21.72, 'v2021': 3.37} bp/day: no long-side signal); Rank IC [0.0284, 0.0156, 0.0473]; long bp [-7.37, -21.72, 3.37]; turnover 0.007
  [N254] COSKEW120 = -(ts_corr(returns, (mkt_ret * mkt_ret), 120))  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC [0.0095, 0.0055, 0.0122]
  [N254] IDIO_MKTVOL_CORR120 = -(ts_corr((returns - mkt_ret), abs(mkt_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0027, -0.0051, 0.0077]
  [N254] INDEX_COSKEW250 = -(ts_corr((returns - mkt_ret), (index_ret * index_ret), 250))  -> weak (mean |Rank IC| 0.0097 < 0.015); Rank IC [-0.0091, -0.007, -0.013]
  [N255] CLOSE_AT_HIGH_FREQ60 = ts_mean(((close > (0.995 * high)) * (1 - limit_up)), 60)  -> short_only (top-quintile excess {'v2019': -14.96, 'v2020': -2.24, 'v2021': -0.44} bp/day: no long-side signal); Rank IC [0.0141, 0.0285, 0.0432]; long bp [-14.96, -2.24, -0.44]; turnover 0.005
  [N255] CLOSE_AT_LOW_FREQ60 = -(ts_mean(((close < (1.005 * low)) * (1 - limit_down)), 60))  -> short_only (top-quintile excess {'v2019': -14.15, 'v2020': -14.06, 'v2021': 5.05} bp/day: no long-side signal); Rank IC [-0.0108, -0.0039, -0.0419]; long bp [-14.15, -14.06, 5.05]; turnover 0.005
  [N255] CLOSE_EXTREME_BAL120 = ts_mean(((close > (0.995 * high)) - (close < (1.005 * low))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0098, 0.0173, 0.001]
  [N256] OVN_VOL_SHARE120 = -((ts_std(((open - delay(close, 1)) / delay(close, 1)), 120) / (ts_std(((close - open) / delay(close, 1)), 120) + 1e-06)))  -> accepted; Rank IC [0.0284, 0.0171, 0.0026]; long bp [5.74, 15.42, -5.49]; turnover 0.008
  [N256] OVN_DOWNSIDE_SHARE120 = (ts_std(min(((open - delay(close, 1)) / delay(close, 1)), 0), 120) / (ts_std(((open - delay(close, 1)) / delay(close, 1)), 120) + 1e-06))  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC [0.0054, 0.0172, 0.0016]
  [N256] INTRA_DOWNSIDE_SHARE120 = (ts_std(min(((close - open) / delay(close, 1)), 0), 120) / (ts_std(((close - open) / delay(close, 1)), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0335, -0.0004, 0.0464]
  [N257] POST_MOVE_VOL_JUMP120 = -((ts_sum(where((delay(abs(returns), 1) > 0.05), (volume / (delay(volume, 1) + 1)), 0), 120) / (ts_sum((delay(abs(returns), 1) > 0.05), 120) + 1)))  -> crowded (family LIMIT_VAR_SHARE120 already has 4 members (corr 0.61 with LIMIT_VAR_SHARE120)); Rank IC [0.0463, 0.0243, 0.0342]; long bp [7.25, 2.39, 7.32]; turnover 0.007
  [N257] POST_MOVE_RANGE120 = -((ts_sum(where((delay(abs(returns), 1) > 0.05), ((high - low) / delay(close, 1)), 0), 120) / (ts_sum((delay(abs(returns), 1) > 0.05), 120) + 1)))  -> crowded (family WHIPSAW_COUNT120 already has 4 members (corr -0.58 with LOWER_SHADOW_FREQ120)); Rank IC [0.0523, 0.045, 0.0439]; long bp [8.76, 0.75, 5.81]; turnover 0.004
  [N257] POST_MOVE_GAP120 = -((ts_sum(where((delay(abs(returns), 1) > 0.05), abs(((open - delay(close, 1)) / delay(close, 1))), 0), 120) / (ts_sum((delay(abs(returns), 1) > 0.05), 120) + 1)))  -> too_complex (size 32 / depth 9)
  [N258] POST_BOARD_DIP_SHARE250 = -((ts_sum((delay(limit_up, 1) * (low < (0.96 * delay(close, 1)))), 250) / (ts_sum(delay(limit_up, 1), 250) + 1)))  -> accepted; Rank IC [0.0368, 0.0337, 0.0157]; long bp [nan, 15.69, 12.28]; turnover 0.006
  [N258] LOWSTART_BOARD_SHARE250 = (ts_sum((limit_up * (low < (1.02 * delay(close, 1)))), 250) / (ts_sum(limit_up, 250) + 1))  -> correlated (rank correlation -0.83 with BOARD_LATE_SEAL250); Rank IC [-0.0323, -0.0309, -0.0152]; long bp [6.31, 11.8, 5.67]; turnover 0.004
  [N258] POST_BOARD_HEAVY_FADE250 = -((ts_sum((delay(limit_up, 1) * ((returns < 0) * (volume > delay(volume, 1)))), 250) / (ts_sum(delay(limit_up, 1), 250) + 1)))  -> accepted; Rank IC [0.0274, 0.0316, 0.0072]; long bp [nan, nan, nan]; turnover 0.005
  [N259] SURGE_DAY_IDIO120 = (ts_sum(where((high > (1.05 * delay(close, 1))), (returns - mkt_ret), 0), 120) / (ts_sum((high > (1.05 * delay(close, 1))), 120) + 1))  -> correlated (rank correlation -0.70 with SPIKE_DAY_BEST120); Rank IC [-0.0509, -0.0358, -0.0493]; long bp [10.9, 7.39, 13.18]; turnover 0.011
  [N259] DIP_DAY_IDIO120 = (ts_sum(where((low < (0.95 * delay(close, 1))), (returns - mkt_ret), 0), 120) / (ts_sum((low < (0.95 * delay(close, 1))), 120) + 1))  -> accepted; Rank IC [0.028, 0.038, 0.0208]; long bp [-7.15, 11.25, -2.27]; turnover 0.007
  [N259] WHIPSAW_IDIO_VAR_SHARE120 = -((ts_sum(where((((high > (1.04 * delay(close, 1))) * (low < (0.96 * delay(close, 1)))) > 0.5), ((returns - mkt_ret) * (returns - mkt_ret)), 0), 120) / (ts_sum(((returns - mkt_ret) * (returns - mkt_ret)), 120) + 1e-06)))  -> too_complex (size 41 / depth 10)
  [N260] CHAIN_BOARD_VOL_JUMP250 = -((ts_sum(((limit_up * delay(limit_up, 1)) * (volume / (delay(volume, 1) + 1))), 250) / (ts_sum((limit_up * delay(limit_up, 1)), 250) + 1)))  -> correlated (rank correlation 0.94 with CONSEC_LIMITUP250); Rank IC [0.039, 0.0405, 0.0214]; long bp [nan, nan, nan]; turnover 0.005
  [N260] POST_BOARD_WEEK_ATTN240 = -((ts_sum(where((delay(limit_up, 5) > 0.5), (dollar_volume / (delay(dollar_volume, 5) + 1)), 0), 240) / (ts_sum(delay(limit_up, 5), 240) + 1)))  -> correlated (rank correlation 0.87 with POST_LIMITUP_VOL_JUMP230); Rank IC [0.0383, 0.0455, 0.0198]; long bp [5.83, 15.44, 5.16]; turnover 0.004
  [N260] ONEPRICE_BOARD_SHARE250 = (ts_sum((limit_up * (low > (0.98 * high))), 250) / (ts_sum(limit_up, 250) + 1))  -> crowded (family LIMIT_BALANCE250 already has 4 members (corr -0.62 with POST_LIMITUP_VOL_JUMP230)); Rank IC [-0.0248, -0.0308, -0.0135]; long bp [nan, nan, nan]; turnover 0.005

== Your task (round 27) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N111: Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that are not followed through reveal speculative board-c | factors: ['(ts_sum(where((delay(limit_up, 1) > 0.5), (returns - mkt_ret), 0), 250) / (ts_sum(delay(limit_up, 1), 250) + 1))', '-(ts_sum((limit_up * delay(limit_up, 1)), 250))', '-((ts_sum(limit_up, 20) / (ts_sum(limit_up, 250) + 1)))']
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N145: Intraday whipsaw below the board: large intraday swings that fail (surge then close down) or recover (crash then close up) reveal speculativ | factors: ['-(ts_mean((((high / delay(close, 1)) > 1.05) * (returns < 0)), 120))', 'ts_mean((((low / delay(close, 1)) < 0.96) * (returns > 0)), 120)', '-(ts_sum((((high / delay(close, 1)) > 1.04) * ((low / delay(close, 1)) < 0.96)), 120))']
   - 1 x crossover N14 x N23: [Attention shock timing: the recency and persistence of volume spikes reveals retail attent] x [Volatility feedback and clustering: stocks where range expands on up days rather than down]
   - 1 x crossover N145 x N130: [Intraday whipsaw below the board: large intraday swings that fail (surge then close down) ] x [Attention around limit-up events: limit-ups achieved on heavy relative volume, followed by]
   - 1 x crossover N30 x N23: [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ] x [Volatility feedback and clustering: stocks where range expands on up days rather than down]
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
