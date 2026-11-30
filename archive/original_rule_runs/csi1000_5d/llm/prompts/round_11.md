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

== Library: 98 factors in 60 families (family size, representative, stats) ==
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
  [4 FULL] UPVOL_PEAK_AGE120 = ts_argmax(where((returns > mkt_ret), dollar_volume, 0), 120) | Rank IC [-0.0405, -0.0241, -0.0417] | long bp [17.52, 3.21, 16.41] | turnover 0.037
        also: DOWNVOL_PEAK_AGE120, ATTN_RANKPEAK_AGE120, RISKADJ_ATTN_PEAK_AGE120
  [3] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, VMAX_RET_SIGN20
  [3] VOL_AUTOCORR60 = -(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60)) | Rank IC [0.0232, 0.032, 0.0064] | long bp [11.76, 26.01, -11.24] | turnover 0.008
        also: VOL_TAIL_RATIO60, VOLW_IDIO_RATIO60
  [3] RANGE_ABSRET60 = -((ts_mean(log((high / low)), 60) / (ts_mean(abs(returns), 60) + 1e-12))) | Rank IC [-0.0231, -0.0365, -0.0195] | long bp [4.63, 19.2, 4.36] | turnover 0.018
        also: RANGE_OVERLAP60, CLV_STD60
  [3] MAXRET_AGE120 = ts_argmax((returns - mkt_ret), 120) | Rank IC [-0.0221, -0.0211, -0.0283] | long bp [-2.37, 12.52, 8.29] | turnover 0.034
        also: VWAP_JUMP_AGE120, BEST_IDIO_WEEK_AGE120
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
  [2] HEAVYDAY_IVOL_SHARE60 = -((ts_std(where((dollar_volume > ts_median(dollar_volume, 60)), (returns - mkt_ret), 0), 60) / (ts_std((returns - mkt_ret), 60) + 1e-06))) | Rank IC [0.0198, 0.0149, 0.0526] | long bp [-1.78, -12.5, 21.32] | turnover 0.007
        also: IVOL_TREND120
  [2] RANGE_MKT_SENS120 = -(ts_corr(((high - low) / close), abs(index_ret), 120)) | Rank IC [-0.0435, -0.0159, -0.0164] | long bp [17.4, -8.74, 12.61] | turnover 0.008
        also: SYS_VOL_SYNC120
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
  [1] LIMIT_BALANCE250 = (ts_sum(limit_down, 250) - ts_sum(limit_up, 250)) | Rank IC [0.0374, 0.0441, 0.0265] | long bp [10.24, 10.05, 4.32] | turnover 0.003
  [1] WEEKLY_LEVERAGE120 = -(ts_corr(delay(pct_change(close, 5), 5), ts_std(returns, 5), 120)) | Rank IC [0.037, 0.0323, 0.0166] | long bp [15.18, 24.0, 5.15] | turnover 0.004
  [1] ILLIQ_REBUILD20_120 = (ts_mean((abs(returns) / (dollar_volume + 1)), 20) / (ts_mean((abs(returns) / (dollar_volume + 1)), 120) + 1e-12)) | Rank IC [0.0204, 0.0367, 0.0439] | long bp [-1.32, -0.67, 4.21] | turnover 0.014
  [1] QUIET_DAY_DRIFT60 = ts_mean(where((dollar_volume < ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 60) | Rank IC [0.0116, 0.0306, 0.0056] | long bp [-6.7, 20.56, -7.48] | turnover 0.018
  [1] CLOSE_PREM_PEAK_AGE120 = ts_argmax(((close - vwap) / vwap), 120) | Rank IC [-0.0241, -0.0259, -0.0249] | long bp [3.5, 15.44, 9.56] | turnover 0.034
  [1] SCALED_LEFT_TAIL120 = (ts_quantile((returns - mkt_ret), 120, 0.05) / (ts_std((returns - mkt_ret), 120) + 1e-06)) | Rank IC [-0.0255, -0.0129, -0.0295] | long bp [5.03, -14.97, 21.97] | turnover 0.02
  [1] WEEKLY_IVOL_PERSIST120 = -(ts_corr(ts_std((returns - mkt_ret), 5), delay(ts_std((returns - mkt_ret), 5), 5), 120)) | Rank IC [0.0231, 0.0314, 0.0084] | long bp [12.91, 17.78, -1.52] | turnover 0.003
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

== Hypothesis tree (most recent 40 nodes) ==
  N61 (explore, parent R, round 7): Style exposure to the small-minus-large spread: stocks whose returns co-move with the gap between the equal-weighted poo | tried 3, accepted 0, best |IC| 0.0191
      notes: Small-minus-large style exposure did not hold: the style-spread correlation and index beta gap had IC 0.03 in 2019-2020 but flipped in 2021, and breadth sensitivity was weak. Abandon style-spread exposure.
  N62 (explore, parent R, round 7): Persistent candle-wick structure: stocks that repeatedly print long lower shadows show steady dip buying (support), whil | tried 3, accepted 0, best |IC| 0.0414
      notes: Wick measures have decent IC (upper wick 0.03-0.05) but every variant was short-only (negative long bp in 2019-2020). Candle-wick structure picks losers, not winners.
  N63 (explore, parent R, round 7): Return seasonality: stocks that did well over the same calendar window one year ago and one quarter ago tend to repeat,  | tried 3, accepted 0, best |IC| 0.0094
      notes: Annual and quarterly return seasonality flipped sign or was near zero (|IC| <= 0.03 and not stable). Seasonality is not priced in CSI 1000. Abandon.
  N64 (explore, parent R, round 7): Trading interruptions and listing seasoning: stocks with recent suspensions carry unresolved event risk and stocks recen | tried 3, accepted 0, best |IC| 0.0539
      notes: Suspension count and listing age were weak (|IC| < 0.015), and age-scaled vol was 0.88 correlated with IVOL60. Seasoning adds nothing beyond low volatility.
  N65 (mutate, parent N30, round 7): Intraday asymmetry around VWAP: instead of close-to-close idiosyncratic semivolatility, stocks whose intraday extremes l | tried 3, accepted 0, best |IC| 0.0444
      notes: VWAP wick asymmetry was short-only, the 20d high giveback crowded into IVOL60 (0.52), and weekly tail sums flipped sign. Intraday asymmetry around VWAP is exhausted.
  N66 (mutate, parent N14, round 7): Where returns happen in volume time: instead of the timing of volume spikes, the excess returns earned on quiet low-volu | tried 3, accepted 1, best |IC| 0.0159
      notes: Only quiet-day idio drift passed, and it is weak (IC 0.01/0.03/0.006, long bp negative in 2019 and 2021). The volume-weighted body copied ROC0 and the rank PV correlation flipped sign.
  N67 (mutate, parent N23, round 7): Co-skewness and market-volatility feedback: instead of a stock's own range-return feedback, how its return responds to t | tried 3, accepted 1, best |IC| 0.0253
      notes: Range sensitivity to absolute index moves passed (IC -0.04/-0.016/-0.016, mixed long side). Co-skewness was unstable and market-vol feedback weak, so only range-to-market sensitivity carries signal.
  N68 (crossover, parent N14, round 7): Signed attention-event recency: the time since a stock's biggest volume day matters differently depending on whether tha | tried 3, accepted 2, best |IC| 0.0354
      notes: Signed volume-peak recency worked: both up-volume and down-volume peak ages were accepted with positive long bp every year (down-volume age 11-15 bp). The peak-gap difference was a structural copy.
  N69 (crossover, parent N23, round 7): Low downside range feedback: low-risk winners are stocks whose intraday range does not expand when they or the market fa | tried 3, accepted 0, best |IC| 0.0344
      notes: Downside range feedback either crowded into TREND_SHARPE60 (0.65) or was unstable or weak. Range-direction feedback is closed.
  N70 (crossover, parent N14, round 7): Timing of liquidity events: the recency of a stock's worst price impact and its most illiquid day, combining attention-s | tried 3, accepted 1, best |IC| 0.0337
      notes: Illiquidity rebuild (20/120 Amihud ratio) passed with IC rising to 0.044 but a near-zero long side. Impact-peak age was unstable and the dollar-volume trough age was short-only.
  N71 (explore, parent R, round 8): Overnight versus intraday tug of war: in A-shares, overnight returns reflect retail auction demand and intraday returns  | tried 3, accepted 0, best |IC| 0.0000
      notes: All three overnight/intraday decompositions used (close-open)/open and were structural copies of ROC0; overnight vs intraday split cannot be expressed without that sub-formula. Abandon.
  N72 (explore, parent R, round 8): Price efficiency: stocks whose returns are serially correlated, or whose weekly variance departs from the random-walk be | tried 3, accepted 0, best |IC| 0.0099
      notes: Return autocorrelation flipped sign and variance-ratio / weekly autocorrelation were weak (|IC| <= 0.01); price-efficiency measures are not priced. Abandon.
  N73 (explore, parent R, round 8): Capital gains overhang: the gap between the current price and the volume-weighted cost basis of recent buyers drives dis | tried 3, accepted 0, best |IC| 0.0385
      notes: Capital-gains overhang has decent IC (0.04-0.06) but is short-only or correlated 0.77 with TREND_SHARPE60; VWAP-volume correlation flipped in 2021. Overhang is trend quality again.
  N74 (explore, parent R, round 8): Volatility regime shifts: a stock whose recent volatility is high relative to its own long-run level, or whose recent ma | tried 3, accepted 0, best |IC| 0.0293
      notes: Volatility regime shifts (20/120 vol ratio, vol rank, scaled max) have stable IC 0.02-0.04 but negative long bp every year: they identify losers only. Abandon regime-shift levels for the long book.
  N75 (mutate, parent N30, round 8): Participation asymmetry across market states: instead of a stock's own return distribution, how its trading activity and | tried 3, accepted 0, best |IC| 0.0126
      notes: Participation in down-market days flipped sign in 2021 and the range share was a RANGE copy; market-state-conditioned activity is not stable.
  N76 (mutate, parent N14, round 8): Auction-event recency: instead of volume spikes, the time since a stock's most extreme opening-auction gap or VWAP jump  | tried 3, accepted 2, best |IC| 0.0232
      notes: Gap-up peak age and VWAP-jump age were accepted (IC ~0.02 steady); gap-down trough age was unstable. Recency of upside auction events works, downside does not.
  N77 (mutate, parent N23, round 8): Intraday price-discovery dynamics: instead of range-return feedback, whether the session's early direction (open to VWAP | tried 3, accepted 1, best |IC| 0.0152
      notes: Early-vs-late session correlation was accepted with small IC and positive long bp in 2020-2021; intraday autocorrelation copied ROC0 and lagged late-pressure carry was unstable.
  N78 (crossover, parent N30, round 8): The shape of idiosyncratic downside risk, not its level: among stocks, those whose idiosyncratic left tail is mild relat | tried 3, accepted 1, best |IC| 0.0226
      notes: Scaled 5% idio left tail at 120d was accepted (long bp negative in 2020); downside-vol regime was short-only and loss-volume correlation unstable. Tail shape works only at the level, not as a regime.
  N79 (crossover, parent N23, round 8): Persistence and trend of risk: combining volatility clustering with the low-risk anomaly, stocks whose idiosyncratic ris | tried 3, accepted 2, best |IC| 0.0269
      notes: Weekly idio-vol persistence and idio-vol trend were both accepted (IC 0.016-0.041); range regime was a RANGE copy. Persistence and slope of risk add orthogonal signal.
  N80 (crossover, parent N14, round 8): Recency of cross-sectional and flow-weighted events: the time since a stock's peak attention rank, its peak closing-pres | tried 3, accepted 2, best |IC| 0.0315
      notes: Peak attention-rank age and peak closing-premium age were accepted; signed-flow peak age hit 0.70 correlation with UPVOL_PEAK_AGE120. The event-recency family is close to saturation around dollar-volume peaks.
  N81 (explore, parent R, round 9): Day-to-day range containment: stocks that frequently print inside days (range within the prior day's range) are in calm  | tried 3, accepted 0, best |IC| 0.0075
      notes: Inside/outside-day and breakdown-close frequencies were weak (|IC| <= 0.01) or flipped sign; day-to-day range containment is not priced. Abandon.
  N82 (explore, parent R, round 9): Where volume trades inside the daily range: if the VWAP sits near the day's low, most volume was absorbed at low prices  | tried 3, accepted 1, best |IC| 0.0281
      notes: Mean VWAP location in the range flipped sign and the VWAP-body gap was short-only, but the 60d dispersion of VWAP location passed with positive long bp every year (6-11 bp); like close location, only instability matters.
  N83 (explore, parent R, round 9): Cross-sectional extremity frequency: stocks that are often among the day's top or bottom decile movers are lottery-like  | tried 3, accepted 0, best |IC| 0.0326
      notes: Cross-sectional extremity: top-decile frequency was empty, the extreme balance was short-only (2020 -16.7 bp) and mid-pack frequency crowded into IVOL60 (-0.66). Extremity frequency is low-vol again. Abandon.
  N84 (explore, parent R, round 9): Resilience against the crowd: stocks that earn positive idiosyncratic returns on days when market breadth is very weak h | tried 3, accepted 0, best |IC| 0.0185
      notes: Breadth-conditioned idio returns flipped sign (weak-breadth, spread) or were short-only (broad rally, negative long bp every year). Resilience against the crowd is not stable. Abandon.
  N85 (mutate, parent N30, round 9): Asymmetry in the opening auction relative to the prior session's cost basis and at the monthly horizon: stocks whose ope | tried 3, accepted 2, best |IC| 0.0234
      notes: Auction-vs-prior-VWAP downside/upside asymmetry (IC ~0.016-0.023) and 200d monthly-return skew (IC 0.019-0.028) were accepted; the mean auction premium flipped sign. Asymmetry and long-horizon skew work, levels do not.
  N86 (mutate, parent N14, round 9): Attention synchronisation: instead of the timing of a stock's own volume spikes, whether its trading activity is driven  | tried 3, accepted 1, best |IC| 0.0301
      notes: Only the 120d dollar-volume concentration (q90/median) passed (IC 0.039/0.044/0.008, long bp negative in 2021); volume sync with market moves or breadth was weak or unstable.
  N87 (mutate, parent N23, round 9): High-volume return premium and liquidity-led volatility: unusual trading activity raises a stock's visibility and predic | tried 3, accepted 1, best |IC| 0.0304
      notes: Weekly return vs weekly range correlation over 120d was accepted (IC up to -0.047 in 2021); the high-volume return premium correlation and weekly liquidity-leads-vol were unstable.
  N88 (crossover, parent N23, round 9): Directional illiquidity: price impact measured by range per unit traded value that is much larger on down days than up d | tried 3, accepted 0, best |IC| 0.0131
      notes: Directional range-per-value impact was too complex, its trend weak and its return feedback unstable; directional illiquidity is closed.
  N89 (crossover, parent N30, round 9): Low-risk through event counts and closing-pressure stability: stocks with few large idiosyncratic crashes or jumps and s | tried 3, accepted 0, best |IC| 0.0593
      notes: Idio crash/jump frequencies and close-premium std had strong IC (0.04-0.066) but all correlated 0.74-0.84 with IVOL60; event counts are just low volatility and that family is full.
  N90 (crossover, parent N14, round 9): Attention decay in illiquid stocks: how far current traded value has fallen from its recent peak, the recency of the mos | tried 3, accepted 1, best |IC| 0.0330
      notes: 120d attention spike count was accepted with positive long bp every year (10-18 bp); the afterglow ratio was short-only and illiquidity peak age unstable.
  N91 (explore, parent R, round 10): Price-level location of trading activity: stocks where traded value concentrates at high price levels (volume rises as p | tried 3, accepted 2, best |IC| 0.0250
  N92 (explore, parent R, round 10): Drawdown dynamics: the depth and duration of a stock's time spent under its recent peak, scaled by its volatility, captu | tried 3, accepted 1, best |IC| 0.0465
  N93 (explore, parent R, round 10): Opening location inside the daily range: where the open sits between the day's low and high shows whether the session wa | tried 3, accepted 0, best |IC| 0.0278
  N94 (explore, parent R, round 10): Volume-weighted reversal: returns earned on heavy-traded days are driven by retail order flow and reverse, while equal-w | tried 3, accepted 0, best |IC| 0.0465
  N95 (mutate, parent N30, round 10): Asymmetric risk at the weekly horizon and in its persistence: instead of daily idio semivolatility, low-risk winners hav | tried 3, accepted 2, best |IC| 0.0340
  N96 (mutate, parent N14, round 10): Attention chasing and attention smoothness: instead of the timing of single volume spikes, whether traded value follows  | tried 3, accepted 1, best |IC| 0.0296
  N97 (mutate, parent N23, round 10): Volatility of volatility and systematic volatility co-movement: instead of daily range-return feedback, how erratic a st | tried 3, accepted 2, best |IC| 0.0246
  N98 (crossover, parent N23, round 10): Recency of volatility events: the time elapsed since a stock's most turbulent week or its biggest down-day range expansi | tried 3, accepted 2, best |IC| 0.0234
  N99 (crossover, parent N14, round 10): Attention relative to risk: low-risk winners are stocks whose attention events come with small price moves and whose vol | tried 3, accepted 1, best |IC| 0.0475
  N100 (crossover, parent N30, round 10): Recency of asymmetric idiosyncratic events at weekly scale: the time since a stock's best and worst idio weeks and since | tried 3, accepted 2, best |IC| 0.0290

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  min((returns - mkt_ret), 0)

== Ledger: 300 candidates: unstable 88, accepted 78, short_only 45, weak 41, correlated 18, crowded 14, unoriginal 9, too_complex 3, invalid 3, empty 1 ==

== Previous round (10) ==
  [N91] CLOSE_DVOL_CORR60 = -(ts_corr(close, dollar_volume, 60))  -> accepted; Rank IC [0.0368, 0.0326, 0.0055]; long bp [19.86, 20.34, -10.62]; turnover 0.007
  [N91] PRICE_POS_DVOL_CORR120 = -(ts_corr(ts_rank(close, 20), dollar_volume, 120))  -> accepted; Rank IC [0.0192, 0.0217, 0.016]; long bp [5.95, 14.84, 4.75]; turnover 0.003
  [N91] DRAWDOWN_DVOL_CORR120 = ts_corr((close / ts_max(close, 20)), dollar_volume, 120)  -> weak (mean |Rank IC| 0.0094 < 0.015); Rank IC [-0.0058, -0.0096, -0.0129]
  [N92] UNDERWATER_AREA120 = ts_mean(((close / ts_max(close, 60)) - 1), 120)  -> accepted; Rank IC [0.0276, 0.0482, 0.0025]; long bp [-1.87, 35.8, -6.33]; turnover 0.0
  [N92] DEEP_DD_DAYS120 = -(ts_sum((close < (0.85 * ts_max(close, 60))), 120))  -> correlated (rank correlation 0.88 with UNDERWATER_AREA120); Rank IC [0.0219, 0.0428, 0.0035]; long bp [-3.79, 27.91, -1.76]; turnover 0.0
  [N92] SCALED_MAXDD120 = (ts_min((close / ts_max(close, 60)), 120) / (ts_std(returns, 120) + 1e-06))  -> crowded (family IVOL60 already has 4 members (corr 0.64 with IVOL60)); Rank IC [0.0446, 0.0516, 0.0434]; long bp [-4.57, 8.93, 3.61]; turnover 0.001
  [N93] OPEN_LOC60 = -(ts_mean(((open - low) / ((high - low) + 1e-06)), 60))  -> short_only (top-quintile excess {'v2019': -2.05, 'v2020': -10.13, 'v2021': 2.33} bp/day: no long-side signal); Rank IC [-0.0273, -0.0174, -0.0388]; long bp [-2.05, -10.13, 2.33]; turnover 0.014
  [N93] OPEN_LOC_STD60 = -(ts_std(((open - low) / ((high - low) + 1e-06)), 60))  -> weak (mean |Rank IC| 0.0066 < 0.015); Rank IC [0.0033, 0.0092, 0.0073]
  [N93] OPEN_HIGH_FREQ60 = -(ts_mean(((high - open) < (0.002 * open)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0023, -0.001, -0.0241]
  [N94] VOLW_IDIO_REV20 = -(ts_sum(((returns - mkt_ret) * (dollar_volume / (ts_mean(dollar_volume, 60) + 1))), 20))  -> short_only (top-quintile excess {'v2019': 21.35, 'v2020': -8.26, 'v2021': -14.3} bp/day: no long-side signal); Rank IC [0.0766, 0.031, 0.0319]; long bp [21.35, -8.26, -14.3]; turnover 0.067
  [N94] EW_MINUS_VW_RET60 = (ts_mean(returns, 60) - (ts_sum((returns * dollar_volume), 60) / (ts_sum(dollar_volume, 60) + 1)))  -> short_only (top-quintile excess {'v2019': 4.91, 'v2020': -8.98, 'v2021': 1.05} bp/day: no long-side signal); Rank IC [0.0424, 0.0287, 0.0392]; long bp [4.91, -8.98, 1.05]; turnover 0.029
  [N94] PEAK_DVOL_DAY_RET60 = -(ts_mean(where((dollar_volume >= ts_max(dollar_volume, 20)), (returns - mkt_ret), 0), 60))  -> crowded (family SKEW60 already has 4 members (corr 0.58 with UP_DOWN_IVOL60)); Rank IC [0.0521, 0.037, 0.0447]; long bp [9.03, 2.71, 4.29]; turnover 0.017
  [N95] WEEKLY_IDIO_SEMI_ASYM120 = (ts_std(min((pct_change(close, 5) - ts_sum(mkt_ret, 5)), 0), 120) / (ts_std(max((pct_change(close, 5) - ts_sum(mkt_ret, 5)), 0), 120) + 1e-06))  -> correlated (rank correlation 0.72 with WEEKLY_UP_TAIL120); Rank IC [0.0396, 0.0125, 0.0416]; long bp [15.87, -13.75, 20.66]; turnover 0.004
  [N95] UPSHOCK_CLUSTER120 = -(ts_corr(max((returns - mkt_ret), 0), delay(max((returns - mkt_ret), 0), 1), 120))  -> accepted; Rank IC [0.0472, 0.0243, 0.0183]; long bp [23.42, 1.9, 7.68]; turnover 0.013
  [N95] WEEKLY_UP_TAIL120 = -((ts_max((pct_change(close, 5) - ts_sum(mkt_ret, 5)), 120) / (ts_std(returns, 120) + 1e-06)))  -> accepted; Rank IC [0.0483, 0.0225, 0.0313]; long bp [24.85, -2.0, 20.14]; turnover 0.012
  [N96] GAIN_CHASE_CORR120 = -(ts_corr(delay(pct_change(close, 5), 5), pct_change(ts_sum(dollar_volume, 5), 5), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0149, 0.025, -0.0293]
  [N96] ATTN_ABOVE_MEAN_FREQ60 = ts_mean((dollar_volume > ts_mean(dollar_volume, 20)), 60)  -> accepted; Rank IC [-0.0327, -0.0092, -0.0469]; long bp [11.77, -13.51, 6.77]; turnover 0.007
  [N96] ATTN_TREND_RSQ120 = ts_rsquare(log((dollar_volume + 1)), 120)  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [-0.0082, -0.028, -0.0079]
  [N97] VOL_OF_VOL120 = -((ts_std(ts_std(returns, 5), 120) / (ts_mean(ts_std(returns, 5), 120) + 1e-06)))  -> accepted; Rank IC [0.0336, 0.0166, 0.0025]; long bp [21.17, 13.64, 4.97]; turnover 0.002
  [N97] VOL_SPIKE_SKEW120 = -(ts_skew(ts_std(returns, 5), 120))  -> weak (mean |Rank IC| 0.0035 < 0.015); Rank IC [-0.0002, -0.0013, -0.0091]
  [N97] SYS_VOL_SYNC120 = ts_corr(ts_std(returns, 5), ts_std(mkt_ret, 5), 120)  -> accepted; Rank IC [0.0391, 0.0162, 0.0186]; long bp [8.84, 5.02, 8.42]; turnover 0.003
  [N98] PEAK_WEEKVOL_AGE120 = ts_argmax(ts_std(returns, 5), 120)  -> accepted; Rank IC [-0.0133, -0.0268, -0.0302]; long bp [-1.77, 8.75, 12.84]; turnover 0.034
  [N98] DOWN_RANGE_PEAK_AGE120 = ts_argmax(where((returns < mkt_ret), ((high - low) / vwap), 0), 120)  -> accepted; Rank IC [-0.0184, -0.0202, -0.0303]; long bp [5.67, 16.42, 13.82]; turnover 0.033
  [N98] CALM_WEEK_AGE120 = -(ts_argmin(ts_std(returns, 5), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0038, 0.0011, -0.0126]
  [N99] SPIKE_DAY_MOVE120 = -(ts_mean(where((dollar_volume > (2 * ts_median(dollar_volume, 60))), abs(returns), 0), 120))  -> correlated (rank correlation 0.80 with ATTN_SPIKE_COUNT120); Rank IC [0.0543, 0.0374, 0.0507]; long bp [17.1, 9.79, 17.24]; turnover 0.002
  [N99] RISKADJ_ATTN_PEAK_AGE120 = ts_argmax((dollar_volume / (ts_std(returns, 20) + 0.0001)), 120)  -> accepted; Rank IC [-0.0364, -0.0221, -0.0308]; long bp [11.13, 7.04, 6.66]; turnover 0.038
  [N99] XS_ATTN_VOL_COUPLING60 = -(ts_corr(rank(dollar_volume), rank(abs(returns)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.011, 0.0017, -0.0084]
  [N100] BEST_IDIO_WEEK_AGE120 = ts_argmax((pct_change(close, 5) - ts_sum(mkt_ret, 5)), 120)  -> accepted; Rank IC [-0.0263, -0.0294, -0.0314]; long bp [3.03, 11.49, 9.72]; turnover 0.034
  [N100] WORST_IDIO_WEEK_AGE120 = -(ts_argmin((pct_change(close, 5) - ts_sum(mkt_ret, 5)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0007, 0.0069, 0.0169]
  [N100] UPSIDE_DOM_AGE120 = ts_argmax((ts_std(max((returns - mkt_ret), 0), 20) / (ts_std(min((returns - mkt_ret), 0), 20) + 1e-06)), 120)  -> accepted; Rank IC [-0.0292, -0.0176, -0.0194]; long bp [6.72, -3.39, 2.93]; turnover 0.032

== Your task (round 11) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N14: Attention shock timing: the recency and persistence of volume spikes reveals retail attention cycles; stocks long past their last attention  | factors: ['ts_argmax(volume, 60)', '-(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60))', '-(ts_mean(where((volume >= ts_max(volume, 20)), returns, 0), 20))']
   - 1 x mutate N23: Volatility feedback and clustering: stocks where range expands on up days rather than down days, and whose idiosyncratic shocks do not clust | factors: ['ts_corr(returns, ((high - low) / delay(close, 1)), 60)', '-(ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 60))', 'ts_corr(delay(returns, 1), ((high - low) / delay(close, 1)), 60)']
   - 1 x crossover N30 x N23: [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ] x [Volatility feedback and clustering: stocks where range expands on up days rather than down]
   - 1 x crossover N14 x N4: [Attention shock timing: the recency and persistence of volume spikes reveals retail attent] x [Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market b]
   - 1 x crossover N23 x N4: [Volatility feedback and clustering: stocks where range expands on up days rather than down] x [Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market b]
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
