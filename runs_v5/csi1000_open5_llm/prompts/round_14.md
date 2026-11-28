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

== Library: 117 factors in 69 families (family size, representative, stats) ==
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
  [2] VOL_RESPONSE60 = -(ts_corr(delay(returns, 1), log((volume + 1)), 60)) | Rank IC [0.0348, 0.03, 0.026] | long bp [10.88, 10.84, -0.14] | turnover 0.03
        also: LEVERAGE_EFFECT60
  [2] PRICE_RANGE_CORR60 = -(ts_corr(close, log((high / low)), 60)) | Rank IC [0.0496, 0.035, 0.017] | long bp [25.07, 14.94, -1.92] | turnover 0.011
        also: CLOSE_DVOL_CORR60
  [2] SPIKE_FADE120 = (ts_sum(where(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), (returns - mkt_ret), 0), 120) / (ts_sum(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), 120) + 1)) | Rank IC [-0.0304, -0.0106, -0.0294] | long bp [9.26, -9.86, 11.48] | turnover 0.013
        also: UPSHOCK_CLUSTER120
  [2] WEEKLY_IVOL_PERSIST120 = -(ts_corr(ts_std((returns - mkt_ret), 5), delay(ts_std((returns - mkt_ret), 5), 5), 120)) | Rank IC [0.0231, 0.0314, 0.0084] | long bp [12.91, 17.78, -1.52] | turnover 0.003
        also: ATTN_LEADS_IVOL120
  [2] ATTN_SPIKE_COUNT120 = -(ts_sum((dollar_volume > (3 * ts_median(dollar_volume, 60))), 120)) | Rank IC [0.0421, 0.0264, 0.0305] | long bp [17.97, 14.9, 10.02] | turnover 0.002
        also: DVOL_CONCENTRATION120
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] VMAX_AGE60 = ts_argmax(volume, 60) | Rank IC [-0.0454, -0.0179, -0.0245] | long bp [15.74, -4.47, 1.63] | turnover 0.061
  [1] LIMITDOWN_CNT60 = -(ts_sum(limit_down, 60)) | Rank IC [0.0193, 0.022, 0.0233] | long bp [nan, -65.11, nan] | turnover 0.014
  [1] DELAY_SHARE60 = (abs(ts_corr(returns, delay(mkt_ret, 1), 60)) / ((abs(ts_corr(returns, delay(mkt_ret, 1), 60)) + abs(ts_corr(returns, mkt_ret, 60))) + 1e-06)) | Rank IC [-0.0226, -0.0111, -0.0234] | long bp [10.62, -1.52, 9.7] | turnover 0.069
  [1] BROKEN_LIMIT60 = -(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60)) | Rank IC [0.0429, 0.0465, 0.0465] | long bp [40.63, -4.76, nan] | turnover 0.012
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

== Hypothesis tree (most recent 40 nodes) ==
  N91 (explore, parent R, round 10): Price-level location of trading activity: stocks where traded value concentrates at high price levels (volume rises as p | tried 3, accepted 2, best |IC| 0.0250
      notes: Price-level location of trading activity worked: close-dvol correlation (IC 0.037/0.033/0.006, long bp negative in 2021) and 20d price-rank vs dvol correlation at 120d (IC ~0.02 steady, positive long bp every year) were accepted; the drawdown-dvol correlation was weak.
  N92 (explore, parent R, round 10): Drawdown dynamics: the depth and duration of a stock's time spent under its recent peak, scaled by its volatility, captu | tried 3, accepted 1, best |IC| 0.0465
      notes: Underwater area was accepted, driven mostly by 2020 (IC 0.048, long bp 35.8) with near-zero 2021; deep-drawdown day count copied it (0.88) and volatility-scaled max drawdown crowded into IVOL60. Drawdown depth works only unscaled.
  N93 (explore, parent R, round 10): Opening location inside the daily range: where the open sits between the day's low and high shows whether the session wa | tried 3, accepted 0, best |IC| 0.0278
      notes: Opening location in the range was short-only, its dispersion weak and the open-at-high frequency unstable. Open location inside the daily range carries no long-side signal. Abandon.
  N94 (explore, parent R, round 10): Volume-weighted reversal: returns earned on heavy-traded days are driven by retail order flow and reverse, while equal-w | tried 3, accepted 0, best |IC| 0.0465
      notes: Volume-weighted reversal had strong IC (up to 0.077) but was short-only, and the peak-volume-day return crowded into the SKEW60 family. Heavy-day return reversal picks losers only.
  N95 (mutate, parent N30, round 10): Asymmetric risk at the weekly horizon and in its persistence: instead of daily idio semivolatility, low-risk winners hav | tried 3, accepted 2, best |IC| 0.0340
      notes: Weekly up-tail (scaled max weekly idio return) and upshock clustering were accepted (IC 0.018-0.048); weekly idio semivol asymmetry was 0.72 correlated with the weekly up-tail. Upside tail at weekly scale is the working ingredient.
  N96 (mutate, parent N14, round 10): Attention chasing and attention smoothness: instead of the timing of single volume spikes, whether traded value follows  | tried 3, accepted 1, best |IC| 0.0296
      notes: Frequency of above-mean attention days was accepted (IC -0.033/-0.009/-0.047, long bp negative in 2020); gain-chasing flipped sign in 2021 and attention trend R-squared was just below threshold.
  N97 (mutate, parent N23, round 10): Volatility of volatility and systematic volatility co-movement: instead of daily range-return feedback, how erratic a st | tried 3, accepted 2, best |IC| 0.0246
      notes: Vol-of-vol (positive long bp every year, IC fading to 0.003 in 2021) and systematic vol sync (IC 0.016-0.039, long bp 5-9 every year) were accepted; skew of weekly vol was weak.
  N98 (crossover, parent N23, round 10): Recency of volatility events: the time elapsed since a stock's most turbulent week or its biggest down-day range expansi | tried 3, accepted 2, best |IC| 0.0234
      notes: Peak weekly-vol age and down-day range peak age were accepted (IC ~-0.02 to -0.03); calm-week age was unstable. Recency of turbulence works, recency of calm does not.
  N99 (crossover, parent N14, round 10): Attention relative to risk: low-risk winners are stocks whose attention events come with small price moves and whose vol | tried 3, accepted 1, best |IC| 0.0475
      notes: Risk-adjusted attention peak age was accepted (positive long bp every year); spike-day absolute move copied ATTN_SPIKE_COUNT120 (0.80) and cross-sectional attention-move coupling flipped sign.
  N100 (crossover, parent N30, round 10): Recency of asymmetric idiosyncratic events at weekly scale: the time since a stock's best and worst idio weeks and since | tried 3, accepted 2, best |IC| 0.0290
      notes: Best idio week age and upside-dominance peak age were accepted (IC ~-0.02 to -0.03); worst idio week age was unstable, again showing upside-event recency works while downside does not.
  N101 (explore, parent R, round 11): Closing-price noise: when a stock's close-to-close returns are much noisier than its VWAP-to-VWAP returns, the closing p | tried 3, accepted 0, best |IC| 0.0117
      notes: Close-vs-VWAP noise ratio and close/VWAP return correlation flipped sign and the divergence measure was weak (|IC| 0.012); closing-price noise is not priced. Abandon.
  N102 (explore, parent R, round 11): Tail thickness relative to dispersion: stocks whose return distribution is fat-tailed (a few huge moves dominate their v | tried 3, accepted 0, best |IC| 0.0160
      notes: Tail-width ratio had a consistent sign but was short-only (long bp negative in 2020-2021); IQR/std was weak and range peak-to-median flipped in 2021. Tail thickness gives no long-side edge. Abandon.
  N103 (explore, parent R, round 11): Breakout behaviour near long-run highs: stocks trading close to their 250-day high and that frequently set new short-ter | tried 3, accepted 0, best |IC| 0.0155
      notes: 250d-high proximity, new-high frequency and vol-adjusted proximity all flipped sign (positive in 2020, negative in 2019/2021); breakout behaviour is regime-dependent. Abandon.
  N104 (explore, parent R, round 11): Long-horizon liquidity trend: a stock whose traded value is steadily rising relative to its own one-year norm is attract | tried 3, accepted 0, best |IC| 0.0347
      notes: Long-horizon liquidity trend has real IC (0.02-0.05) but the slope copies IVOL_TREND120 (0.74) and the 20/250 level shift is short-only; volume floor was unstable. Liquidity trend is already covered.
  N105 (mutate, parent N30, round 11): Asymmetric participation instead of asymmetric return volatility: stocks where selling days come with heavy volume relat | tried 3, accepted 0, best |IC| 0.0363
      notes: Down/up dollar-volume ratio was strong but crowded into the full TREND_SHARPE60 family (0.63); down-volume peak and panic-volume correlation flipped sign. Participation asymmetry is trend quality again.
  N106 (mutate, parent N14, round 11): Slow attention migration in the cross-section: rather than the timing of single volume spikes, the months-long drift of  | tried 3, accepted 1, best |IC| 0.0363
      notes: Cross-sectional attention-rank slope over 120d was accepted (IC 0.022-0.047, long bp weak in 2020); the 20/250 rank gap was short-only and rank-change lead flipped. Slow attention drift works only as a slope.
  N107 (mutate, parent N23, round 11): Performance across market-volatility regimes: instead of a stock's own range-return feedback, whether its idiosyncratic  | tried 3, accepted 0, best |IC| 0.0147
      notes: Two of three factors were invalid by look-back (nested windows over 252) and index-drop resilience was weak (0.015); market-volatility regime performance not established. Watch nested window lengths.
  N108 (crossover, parent N30, round 11): Asymmetric volatility feedback: low-risk winners are stocks whose intraday range expands on idiosyncratic up days rather | tried 3, accepted 0, best |IC| 0.0355
      notes: Up/down range ratio was strong but crowded into TREND_SHARPE60 (0.65); downshock clustering weak and upside range coupling flipped. Directional range asymmetry is trend quality.
  N109 (crossover, parent N14, round 11): Attention events and systematic risk: the recency of a stock's peak co-movement with the market and the coupling of its  | tried 3, accepted 2, best |IC| 0.0223
      notes: Attention-risk coupling and attention-leads-idio-vol were both accepted (IC 0.007-0.032); peak market-coupling age was weak. Coupling of attention with risk adds signal, systematic-coupling recency does not.
  N110 (crossover, parent N23, round 11): Stability of systematic exposure: low-risk winners have stable market coupling and do not see their market correlation t | tried 3, accepted 2, best |IC| 0.0260
      notes: Market-correlation instability and trend were both accepted (trend has positive long bp every year, 5-21 bp); VWAP range leverage flipped. Dynamics of systematic exposure are a productive vein.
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
  N122 (explore, parent R, round 13): Intermediate-horizon relative strength: performance over the past six months excluding the latest month, and the consist | tried 3, accepted 0, best |IC| 0.0061
  N123 (explore, parent R, round 13): Gap follow-through: whether overnight gaps are faded or extended during the session reveals the balance between overnigh | tried 3, accepted 2, best |IC| 0.0193
  N124 (explore, parent R, round 13): Candlestick shadow structure over months: persistent lower shadows mark intraday support buying, persistent upper shadow | tried 3, accepted 0, best |IC| 0.0127
  N125 (mutate, parent N111, round 13): Near-limit speculative heat without hitting the board: strong up days that stop short of the limit, intraday surges that | tried 3, accepted 0, best |IC| 0.0501
  N126 (mutate, parent N30, round 13): Asymmetry in the distribution of trading activity and auction prices rather than of returns: right-skewed traded value,  | tried 3, accepted 0, best |IC| 0.0216
  N127 (mutate, parent N14, round 13): Attention driven by the market rather than by the stock: stocks whose volume surges on large index moves or on index dow | tried 3, accepted 1, best |IC| 0.0188
  N128 (crossover, parent N111, round 13): Limit events and low risk: the part of a stock's idiosyncratic variance generated by limit days, the behaviour after lim | tried 3, accepted 2, best |IC| 0.0413
  N129 (crossover, parent N30, round 13): Asymmetric volatility feedback to the market and to own up-moves: low-risk winners have ranges that do not blow up when  | tried 3, accepted 0, best |IC| 0.0223
  N130 (crossover, parent N111, round 13): Attention around limit-up events: limit-ups achieved on heavy relative volume, followed by next-day volume frenzies, or  | tried 3, accepted 3, best |IC| 0.0325

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((high - low) / close)
  ((high - low) / vwap)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  min((returns - mkt_ret), 0)

== Ledger: 390 candidates: unstable 121, accepted 97, weak 58, short_only 49, crowded 21, correlated 20, unoriginal 15, invalid 5, too_complex 3, empty 1 ==

== Previous round (13) ==
  [N121] RET_AUTOCORR60 = -(ts_corr(returns, delay(returns, 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.018, -0.0008, 0.0004]
  [N121] WEEKLY_AUTOCORR120 = -(ts_corr(pct_change(close, 5), delay(pct_change(close, 5), 5), 120))  -> weak (mean |Rank IC| 0.0026 < 0.015); Rank IC [0.0019, 0.0004, 0.0054]
  [N121] VARIANCE_RATIO120 = -((ts_std(pct_change(close, 5), 120) / ((ts_std(returns, 120) * 2.236) + 1e-06)))  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [0.0215, 0.0007, 0.0074]
  [N122] MOM_SKIP120 = ((delay(close, 20) / delay(close, 120)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0027, 0.0293, -0.0277]
  [N122] IDIO_WINRATE120 = ts_mean((returns > mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0044, 0.0178, -0.0211]
  [N122] RESID_MOM_SHARPE120 = ((ts_sum((returns - mkt_ret), 120) - ts_sum((returns - mkt_ret), 20)) / (ts_std((returns - mkt_ret), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.003, 0.0186, -0.0338]
  [N123] GAPUP_FADE60 = -(ts_mean(((open > delay(close, 1)) * (close < open)), 60))  -> accepted; Rank IC [-0.0276, -0.0174, -0.013]; long bp [7.73, 7.86, 6.24]; turnover 0.012
  [N123] GAPDOWN_RECOVER60 = ts_mean(((open < delay(close, 1)) * (close > open)), 60)  -> accepted; Rank IC [-0.0198, -0.0133, -0.0181]; long bp [6.83, 4.24, 8.45]; turnover 0.013
  [N123] GAP_SESSION_AGREE120 = -(ts_corr(sign((open - delay(close, 1))), sign((close - open)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0008, 0.0094, -0.0002]
  [N124] LOWER_SHADOW_DOM60 = ts_mean(((min(open, close) - low) > (high - max(open, close))), 60)  -> weak (mean |Rank IC| 0.0127 < 0.015); Rank IC [0.0117, 0.0198, 0.0065]
  [N124] UPPER_SHADOW_MEAN60 = -(ts_mean(((high - max(open, close)) / ((high - low) + 1e-06)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0004, -0.0028, 0.0045]
  [N124] BODY_SHARE_STD60 = -(ts_std((abs((close - open)) / ((high - low) + 1e-06)), 60))  -> weak (mean |Rank IC| 0.0089 < 0.015); Rank IC [0.0094, 0.0145, 0.0027]
  [N125] HOT_CLOSE_CNT60 = -(ts_sum(((returns > 0.06) * (1 - limit_up)), 60))  -> crowded (family IVOL60 already has 4 members (corr 0.53 with IVOL60)); Rank IC [0.0235, 0.0189, 0.0484]; long bp [33.7, 15.58, 27.15]; turnover 0.01
  [N125] SURGE_GIVEBACK120 = ts_mean(where(((high / delay(close, 1)) > 1.05), ((close - high) / high), 0), 120)  -> crowded (family IVOL60 already has 4 members (corr 0.61 with IVOL60)); Rank IC [0.0476, 0.0458, 0.0427]; long bp [4.99, 2.12, 4.94]; turnover 0.002
  [N125] BIGUP_DVOL_SHARE120 = -((ts_sum(where((returns > 0.05), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1)))  -> crowded (family IVOL60 already has 4 members (corr 0.63 with IVOL60)); Rank IC [0.0541, 0.0434, 0.0528]; long bp [12.22, 1.62, 9.97]; turnover 0.006
  [N126] DVOL_SKEW120 = -(ts_skew(sqrt(dollar_volume), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0216, 0.023, -0.0133]
  [N126] RANGE_SKEW60 = -(ts_skew(((high - low) / open), 60))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N126] AUCTION_SKEW120 = -(ts_skew((open / delay(vwap, 1)), 120))  -> correlated (rank correlation 0.91 with AUCTION_VWAP_ASYM120); Rank IC [0.0184, 0.0286, 0.0177]; long bp [-0.5, 3.01, 9.24]; turnover 0.014
  [N127] VOL_MKT_ABS_CORR120 = -(ts_corr(volume, abs(index_ret), 120))  -> accepted; Rank IC [-0.0439, -0.0085, -0.0039]; long bp [12.11, -8.49, 0.23]; turnover 0.01
  [N127] DOWNMKT_VOL_SHARE120 = -((ts_sum(where((index_ret < 0), volume, 0), 120) / (ts_sum(volume, 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0148, 0.0159, -0.0113]
  [N127] VOL_LEADS_IDIO120 = -(ts_corr(delay((volume / ts_mean(volume, 20)), 1), (returns - mkt_ret), 120))  -> weak (mean |Rank IC| 0.0123 < 0.015); Rank IC [0.0202, 0.0023, 0.0143]
  [N128] LIMIT_VAR_SHARE120 = -((ts_sum(where(((limit_up + limit_down) > 0.5), ((returns - mkt_ret) * (returns - mkt_ret)), 0), 120) / (ts_sum(((returns - mkt_ret) * (returns - mkt_ret)), 120) + 1e-06)))  -> accepted; Rank IC [0.0511, 0.0473, 0.0254]; long bp [9.85, 14.88, 8.61]; turnover 0.007
  [N128] LIMITDOWN_REBOUND250 = (ts_sum(where((delay(limit_down, 1) > 0.5), (returns - mkt_ret), 0), 250) / (ts_sum(delay(limit_down, 1), 250) + 1))  -> accepted; Rank IC [0.0181, 0.0175, 0.0103]; long bp [4.85, 7.04, 15.91]; turnover 0.007
  [N128] POST_LIMITUP_RANGE250 = -((ts_sum(where((delay(limit_up, 1) > 0.5), ((high - low) / open), 0), 250) / (ts_sum(delay(limit_up, 1), 250) + 1)))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N129] RANGE_DOWNMKT_CORR120 = ts_corr(((high - low) / open), min(index_ret, 0), 120)  -> unoriginal (structural similarity 1.00 with RANGE)
  [N129] RANGE_LEADS_UPIDIO120 = -(ts_corr(delay(((high - low) / open), 1), max((returns - mkt_ret), 0), 120))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N129] UPDAY_BODY_EFF120 = ts_mean(where((returns > mkt_ret), ((close - open) / ((high - low) + 1e-06)), 0), 120)  -> short_only (top-quintile excess {'v2019': -10.81, 'v2020': -4.86, 'v2021': -3.0} bp/day: no long-side signal); Rank IC [-0.0183, -0.0116, -0.0369]; long bp [-10.81, -4.86, -3.0]; turnover 0.004
  [N130] LIMITUP_HEAVY_RATIO230 = -((ts_sum(where((limit_up > 0.5), (dollar_volume / ts_mean(dollar_volume, 20)), 0), 230) / (ts_sum(limit_up, 230) + 1)))  -> accepted; Rank IC [0.0343, 0.0257, 0.0093]; long bp [8.11, 13.51, 6.9]; turnover 0.005
  [N130] POST_LIMITUP_VOL_JUMP230 = -((ts_sum(where((delay(limit_up, 1) > 0.5), (volume / (delay(volume, 1) + 1)), 0), 230) / (ts_sum(delay(limit_up, 1), 230) + 1)))  -> accepted; Rank IC [0.0379, 0.0459, 0.0138]; long bp [7.14, 19.39, 11.19]; turnover 0.005
  [N130] LIMITUP_VOL_PEAK_AGE240 = ts_argmax(where((limit_up > 0.5), volume, 0), 240)  -> accepted; Rank IC [-0.043, -0.0281, -0.0176]; long bp [7.22, 8.33, 2.07]; turnover 0.014

== Your task (round 14) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N111: Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that are not followed through reveal speculative board-c | factors: ['(ts_sum(where((delay(limit_up, 1) > 0.5), (returns - mkt_ret), 0), 250) / (ts_sum(delay(limit_up, 1), 250) + 1))', '-(ts_sum((limit_up * delay(limit_up, 1)), 250))', '-((ts_sum(limit_up, 20) / (ts_sum(limit_up, 250) + 1)))']
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N14: Attention shock timing: the recency and persistence of volume spikes reveals retail attention cycles; stocks long past their last attention  | factors: ['ts_argmax(volume, 60)', '-(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60))', '-(ts_mean(where((volume >= ts_max(volume, 20)), returns, 0), 20))']
   - 1 x crossover N30 x N46: [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ] x [Return-event recency: instead of volume spikes, the time elapsed since a stock's largest i]
   - 1 x crossover N111 x N14: [Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that a] x [Attention shock timing: the recency and persistence of volume spikes reveals retail attent]
   - 1 x crossover N111 x N130: [Limit-up board dynamics: in A-shares, chains of consecutive limit-ups and limit-ups that a] x [Attention around limit-up events: limit-ups achieved on heavy relative volume, followed by]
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
