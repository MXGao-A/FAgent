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

== Library: 79 factors in 47 families (family size, representative, stats) ==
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
  [3] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, VMAX_RET_SIGN20
  [3] VOL_AUTOCORR60 = -(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60)) | Rank IC [0.0232, 0.032, 0.0064] | long bp [11.76, 26.01, -11.24] | turnover 0.008
        also: VOL_TAIL_RATIO60, VOLW_IDIO_RATIO60
  [3] RANGE_ABSRET60 = -((ts_mean(log((high / low)), 60) / (ts_mean(abs(returns), 60) + 1e-12))) | Rank IC [-0.0231, -0.0365, -0.0195] | long bp [4.63, 19.2, 4.36] | turnover 0.018
        also: RANGE_OVERLAP60, CLV_STD60
  [3] UPVOL_PEAK_AGE120 = ts_argmax(where((returns > mkt_ret), dollar_volume, 0), 120) | Rank IC [-0.0405, -0.0241, -0.0417] | long bp [17.52, 3.21, 16.41] | turnover 0.037
        also: DOWNVOL_PEAK_AGE120, ATTN_RANKPEAK_AGE120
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
  [2] HEAVYDAY_IVOL_SHARE60 = -((ts_std(where((dollar_volume > ts_median(dollar_volume, 60)), (returns - mkt_ret), 0), 60) / (ts_std((returns - mkt_ret), 60) + 1e-06))) | Rank IC [0.0198, 0.0149, 0.0526] | long bp [-1.78, -12.5, 21.32] | turnover 0.007
        also: IVOL_TREND120
  [2] MAXRET_AGE120 = ts_argmax((returns - mkt_ret), 120) | Rank IC [-0.0221, -0.0211, -0.0283] | long bp [-2.37, 12.52, 8.29] | turnover 0.034
        also: VWAP_JUMP_AGE120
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
  [1] PRICE_RANGE_CORR60 = -(ts_corr(close, log((high / low)), 60)) | Rank IC [0.0496, 0.035, 0.017] | long bp [25.07, 14.94, -1.92] | turnover 0.011
  [1] ATTN_RANK_STD60 = -(ts_std(rank(dollar_volume), 60)) | Rank IC [0.0379, 0.0402, 0.0089] | long bp [11.24, 10.13, -4.38] | turnover 0.004
  [1] SPIKE_FADE120 = (ts_sum(where(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), (returns - mkt_ret), 0), 120) / (ts_sum(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), 120) + 1)) | Rank IC [-0.0304, -0.0106, -0.0294] | long bp [9.26, -9.86, 11.48] | turnover 0.013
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
  [1] RANGE_MKT_SENS120 = -(ts_corr(((high - low) / close), abs(index_ret), 120)) | Rank IC [-0.0435, -0.0159, -0.0164] | long bp [17.4, -8.74, 12.61] | turnover 0.008
  [1] QUIET_DAY_DRIFT60 = ts_mean(where((dollar_volume < ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 60) | Rank IC [0.0116, 0.0306, 0.0056] | long bp [-6.7, 20.56, -7.48] | turnover 0.018
  [1] CLOSE_PREM_PEAK_AGE120 = ts_argmax(((close - vwap) / vwap), 120) | Rank IC [-0.0241, -0.0259, -0.0249] | long bp [3.5, 15.44, 9.56] | turnover 0.034
  [1] SCALED_LEFT_TAIL120 = (ts_quantile((returns - mkt_ret), 120, 0.05) / (ts_std((returns - mkt_ret), 120) + 1e-06)) | Rank IC [-0.0255, -0.0129, -0.0295] | long bp [5.03, -14.97, 21.97] | turnover 0.02
  [1] WEEKLY_IVOL_PERSIST120 = -(ts_corr(ts_std((returns - mkt_ret), 5), delay(ts_std((returns - mkt_ret), 5), 5), 120)) | Rank IC [0.0231, 0.0314, 0.0084] | long bp [12.91, 17.78, -1.52] | turnover 0.003
  [1] GAPUP_PEAK_AGE120 = ts_argmax((open / delay(high, 1)), 120) | Rank IC [-0.0206, -0.017, -0.0224] | long bp [-3.06, 5.55, 7.6] | turnover 0.034
  [1] EARLY_LATE_CORR60 = ts_corr(((vwap - open) / open), ((close - vwap) / vwap), 60) | Rank IC [-0.0068, -0.0257, -0.0131] | long bp [0.0, 13.7, 6.81] | turnover 0.023

== Hypothesis tree (most recent 40 nodes) ==
  N41 (explore, parent R, round 5): Jump versus diffusive risk: stocks whose 60-day movement is dominated by a few extreme days (fat tails, mean pulled away | tried 3, accepted 0, best |IC| 0.0242
      notes: Jump share and quantile-range Gaussianity were unstable or weak (|IC| <= 0.013); the median-mean gap had decent IC but fell into the full SKEW60 family, so jump-versus-diffusion shape is just skewness again. Abandon.
  N42 (explore, parent R, round 5): Closing pressure relative to VWAP: stocks that persistently close above the day's volume-weighted price are pushed up by | tried 3, accepted 1, best |IC| 0.0220
      notes: The 60d mean close-VWAP premium was accepted (IC 0.036/0.001/0.029, long bp positive in 2019 and 2021). Its correlations with volume and its own lag were weak or unstable, so only the level of closing pressure is priced.
  N43 (explore, parent R, round 5): Opening-auction location: where the open lands within the previous day's range reflects auction demand from overnight re | tried 3, accepted 1, best |IC| 0.0175
      notes: Only the open-above-previous-high frequency passed, with small but very steady IC (~0.017) and positive long bp every year. Open location in the range and open-at-high flipped sign, so only the extreme auction-gap event carries signal.
  N44 (explore, parent R, round 5): Path persistence and drawdown pain: stocks whose price range over 60 days is small relative to their daily volatility (m | tried 3, accepted 0, best |IC| 0.0121
      notes: All three path or drawdown measures (Hurst proxy, ulcer, new-high frequency) flipped sign across years. Path persistence at 60d is not a stable signal. Abandon.
  N45 (mutate, parent N30, round 5): Asymmetric risk at the weekly horizon and in the intraday wick structure: stocks whose weekly losses are milder than wee | tried 3, accepted 1, best |IC| 0.0386
      notes: The near-limit-down count was accepted with strong, steady IC (0.03-0.046). Weekly semivolatility asymmetry flipped sign and wick asymmetry was weak, so near-limit tail events beat smooth asymmetry measures.
  N46 (mutate, parent N14, round 5): Return-event recency: instead of volume spikes, the time elapsed since a stock's largest idiosyncratic up-move, down-mov | tried 3, accepted 3, best |IC| 0.0292
      notes: All three event-recency factors were accepted (IC ~0.02-0.03), and the range-peak age had positive long bp in every year. Time since an extreme event is a productive and fairly orthogonal construction.
  N47 (mutate, parent N23, round 5): Volume as an information clock: in the mixture-of-distributions view, volume leads volatility for informed stocks, where | tried 3, accepted 0, best |IC| 0.0176
      notes: Volume leading risk flipped in 2021, the intraday-volume chase copied ROC0, and the VWAP-return correlation was unstable. The volume information clock adds nothing new.
  N48 (crossover, parent N4, round 5): Quiet illiquid stocks: the low-risk premium and the illiquidity premium combine when price risk is low relative to liqui | tried 3, accepted 1, best |IC| 0.0590
      notes: Quiet-illiquid rank composites have high IC (0.06) but correlate 0.75 with IVOL60, and price-to-liquidity risk was short-only. Only the heavy-day idio-vol share passed, and its long side was weak in 2019-2020.
  N49 (crossover, parent N30, round 5): Asymmetric range feedback: low-risk winners are stocks whose intraday range expands with idiosyncratic gains rather than | tried 3, accepted 0, best |IC| 0.0344
      notes: Range asymmetry conditioned on idiosyncratic sign either crowded into TREND_SHARPE60 or flipped sign. Directional range feedback is exhausted.
  N50 (crossover, parent N23, round 5): Liquidity feedback: in illiquid A-shares, how traded value responds to range and idiosyncratic returns reveals attention | tried 3, accepted 2, best |IC| 0.0279
      notes: Two liquidity-feedback correlations were accepted (range attracting dollar volume, idio return vs dollar-volume change), the latter with positive long bp every year. Rank-gap stability was weak. Correlations involving traded value remain productive.
  N51 (explore, parent R, round 6): Long-horizon anchoring and reversal: A-share retail investors overreact over 6-12 month horizons, so stocks that fell ov | tried 3, accepted 0, best |IC| 0.0326
      notes: Long-horizon reversal is not stable: skip-month 12m return flipped sign and 52-week range position was unstable; distance to the 52w low had IC 0.04/0.007/0.05 but was short-only (2020 long bp -22). Abandon long-horizon anchoring.
  N52 (explore, parent R, round 6): Limit-up lottery chasing: stocks that often hit the daily limit-up attract retail lottery demand and become overpriced,  | tried 3, accepted 1, best |IC| 0.0455
      notes: Limit-up frequency is strongly priced (LIMITUP_CNT120 IC 0.03-0.056, long bp positive every year) but crowded into IVOL60; the down-minus-up limit balance over 250d passed with positive long bp in all years, and post-limit-up drift was short-only.
  N53 (explore, parent R, round 6): Intraday close location: where the close sits inside the day's high-low range shows end-of-day buying or selling pressur | tried 3, accepted 1, best |IC| 0.0231
      notes: Close location mean flipped sign; only its 60d dispersion (CLV_STD60) passed, with negative long bp in 2021; close-location vs lagged return was weak, so close location matters only through its instability.
  N54 (explore, parent R, round 6): Liquidity trend: stocks whose traded value is drifting down over months are losing investor attention and become cheap,  | tried 3, accepted 0, best |IC| 0.0380
      notes: Dollar-volume trends have decent IC (0.02-0.05) but are short-only (negative long bp in 2019-2020) or unstable when using acceleration; liquidity drift identifies losers, not winners.
  N55 (mutate, parent N30, round 6): Volume-side asymmetry of risk: instead of the shape of the return distribution, the share of traded value that happens o | tried 3, accepted 0, best |IC| 0.0364
      notes: Down-day traded-value share and up/down turnover ratio had IC ~0.045 but crowded into TREND_SHARPE60 (0.62); loss-volume correlation was unstable. Volume-side asymmetry is just trend quality again.
  N56 (mutate, parent N14, round 6): Yearly attention cycle: instead of daily volume-spike timing at 60 days, the position of a stock's smoothed traded value | tried 3, accepted 0, best |IC| 0.0236
      notes: Two of three factors were invalid because nested 20d means inside 250d windows exceed the 252 look-back; the attention rank shift flipped sign in 2020. Keep nested windows within budget.
  N57 (mutate, parent N23, round 6): Volatility feedback at weekly and monthly horizons and around VWAP: instead of daily range-return correlation, the respo | tried 3, accepted 1, best |IC| 0.0286
      notes: Weekly leverage effect (lagged weekly return vs next-week vol, 120d) was accepted with positive long bp every year; the monthly version exceeded look-back and the VWAP excursion correlation was weak.
  N58 (crossover, parent N14, round 6): Quiet attention and low idiosyncratic risk combined: stocks long past their last attention spike whose idiosyncratic mov | tried 3, accepted 1, best |IC| 0.0286
      notes: Volume-weighted idio-move ratio passed with positive long bp in all years (small); the quiet-age/idio-vol rank combo crowded into IVOL60 and the quiet-day share was short-only.
  N59 (crossover, parent N30, round 6): Downside systematic and idiosyncratic risk: low-risk winners have low exposure to market declines (downside beta and dow | tried 3, accepted 0, best |IC| 0.0125
      notes: Downside beta, up/down correlation asymmetry and worst-week scaled loss were all unstable or weak (|IC| <= 0.021); systematic downside risk is not priced in CSI 1000 at these horizons. Abandon.
  N60 (crossover, parent N23, round 6): Illiquidity feedback: price impact per unit traded value (Amihud) that rises on down days, clusters over time, or foreca | tried 3, accepted 0, best |IC| 0.0164
      notes: Amihud-based feedback (return vs impact, impact clustering, impact leading range) were weak, unstable or short-only; illiquidity dynamics add little beyond levels already in the library.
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
  N72 (explore, parent R, round 8): Price efficiency: stocks whose returns are serially correlated, or whose weekly variance departs from the random-walk be | tried 3, accepted 0, best |IC| 0.0099
  N73 (explore, parent R, round 8): Capital gains overhang: the gap between the current price and the volume-weighted cost basis of recent buyers drives dis | tried 3, accepted 0, best |IC| 0.0385
  N74 (explore, parent R, round 8): Volatility regime shifts: a stock whose recent volatility is high relative to its own long-run level, or whose recent ma | tried 3, accepted 0, best |IC| 0.0293
  N75 (mutate, parent N30, round 8): Participation asymmetry across market states: instead of a stock's own return distribution, how its trading activity and | tried 3, accepted 0, best |IC| 0.0126
  N76 (mutate, parent N14, round 8): Auction-event recency: instead of volume spikes, the time since a stock's most extreme opening-auction gap or VWAP jump  | tried 3, accepted 2, best |IC| 0.0232
  N77 (mutate, parent N23, round 8): Intraday price-discovery dynamics: instead of range-return feedback, whether the session's early direction (open to VWAP | tried 3, accepted 1, best |IC| 0.0152
  N78 (crossover, parent N30, round 8): The shape of idiosyncratic downside risk, not its level: among stocks, those whose idiosyncratic left tail is mild relat | tried 3, accepted 1, best |IC| 0.0226
  N79 (crossover, parent N23, round 8): Persistence and trend of risk: combining volatility clustering with the low-risk anomaly, stocks whose idiosyncratic ris | tried 3, accepted 2, best |IC| 0.0269
  N80 (crossover, parent N14, round 8): Recency of cross-sectional and flow-weighted events: the time since a stock's peak attention rank, its peak closing-pres | tried 3, accepted 2, best |IC| 0.0315

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))

== Ledger: 240 candidates: unstable 72, accepted 59, short_only 38, weak 34, correlated 12, crowded 11, unoriginal 9, invalid 3, too_complex 2 ==

== Previous round (8) ==
  [N71] OVERNIGHT_DRIFT60 = -(ts_mean((returns - ((close - open) / open)), 60))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N71] OVN_INTRA_CORR60 = -(ts_corr((returns - ((close - open) / open)), ((close - open) / open), 60))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N71] OVN_VOL_SHARE60 = -((ts_std((returns - ((close - open) / open)), 60) / (ts_std(((close - open) / open), 60) + 1e-06)))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N72] RET_AUTOCORR60 = -(ts_corr(returns, delay(returns, 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.018, -0.0008, 0.0004]
  [N72] VARIANCE_RATIO120 = (ts_std(pct_change(close, 5), 120) / ((ts_std(returns, 120) * 2.236) + 1e-06))  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [-0.0215, -0.0007, -0.0074]
  [N72] WEEKLY_AUTOCORR120 = -(ts_corr(pct_change(close, 5), delay(pct_change(close, 5), 5), 120))  -> weak (mean |Rank IC| 0.0026 < 0.015); Rank IC [0.0019, 0.0004, 0.0054]
  [N73] CGO_VWAP60 = ((close - (ts_sum((vwap * volume), 60) / (ts_sum(volume, 60) + 1))) / close)  -> short_only (top-quintile excess {'v2019': 18.53, 'v2020': -20.79, 'v2021': -3.61} bp/day: no long-side signal); Rank IC [-0.0592, -0.0138, -0.0424]; long bp [18.53, -20.79, -3.61]; turnover 0.035
  [N73] TRAPPED_VOLUME_CORR120 = -(ts_corr(vwap, dollar_volume, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0279, 0.0402, -0.0052]
  [N73] CGO_MEDIAN_COST120 = ((close / ts_median(vwap, 120)) - 1)  -> correlated (rank correlation 0.77 with TREND_SHARPE60); Rank IC [-0.0503, -0.0107, -0.0465]; long bp [14.41, -20.23, 10.18]; turnover 0.018
  [N74] VOL_REGIME20_120 = -((ts_std(returns, 20) / (ts_std(returns, 120) + 1e-06)))  -> short_only (top-quintile excess {'v2019': -15.45, 'v2020': -13.28, 'v2021': -4.18} bp/day: no long-side signal); Rank IC [0.0253, 0.0201, 0.0391]; long bp [-15.45, -13.28, -4.18]; turnover 0.032
  [N74] VOL_POSITION120 = -(ts_rank(ts_std(returns, 20), 120))  -> short_only (top-quintile excess {'v2019': -6.95, 'v2020': -10.79, 'v2021': -11.54} bp/day: no long-side signal); Rank IC [0.0345, 0.0199, 0.0335]; long bp [-6.95, -10.79, -11.54]; turnover 0.044
  [N74] SCALED_MAX20 = -((ts_max(returns, 20) / (ts_std(returns, 120) + 1e-06)))  -> short_only (top-quintile excess {'v2019': -3.01, 'v2020': -24.31, 'v2021': -8.44} bp/day: no long-side signal); Rank IC [0.0426, 0.0098, 0.0315]; long bp [-3.01, -24.31, -8.44]; turnover 0.054
  [N75] DOWNMKT_DVOL_SHARE60 = -((ts_sum(where((mkt_ret < 0), dollar_volume, 0), 60) / (ts_sum(dollar_volume, 60) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0222, 0.0189, -0.0032]
  [N75] DOWNMKT_RANGE_SHARE60 = -((ts_sum(where((mkt_ret < 0), ((high - low) / open), 0), 60) / (ts_sum(((high - low) / open), 60) + 1e-06)))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N75] UPDOWN_MKT_DVOL_RATIO60 = (ts_mean(where((mkt_ret > 0), dollar_volume, 0), 60) / (ts_mean(where((mkt_ret < 0), dollar_volume, 0), 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0218, 0.0186, -0.0032]
  [N76] GAPUP_PEAK_AGE120 = ts_argmax((open / delay(high, 1)), 120)  -> accepted; Rank IC [-0.0206, -0.017, -0.0224]; long bp [-3.06, 5.55, 7.6]; turnover 0.034
  [N76] GAPDOWN_PEAK_AGE120 = -(ts_argmin((open / delay(low, 1)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.015, 0.0075, 0.0123]
  [N76] VWAP_JUMP_AGE120 = ts_argmax((vwap / delay(vwap, 1)), 120)  -> accepted; Rank IC [-0.0248, -0.0222, -0.0225]; long bp [5.3, 9.31, 2.61]; turnover 0.034
  [N77] INTRADAY_AUTOCORR60 = -(ts_corr(((close - open) / open), delay(((close - open) / open), 1), 60))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N77] EARLY_LATE_CORR60 = ts_corr(((vwap - open) / open), ((close - vwap) / vwap), 60)  -> accepted; Rank IC [-0.0068, -0.0257, -0.0131]; long bp [0.0, 13.7, 6.81]; turnover 0.023
  [N77] LATE_PRESSURE_CARRY60 = ts_corr(((vwap - open) / open), delay(((close - vwap) / vwap), 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0077, 0.007, 0.0034]
  [N78] SCALED_LEFT_TAIL120 = (ts_quantile((returns - mkt_ret), 120, 0.05) / (ts_std((returns - mkt_ret), 120) + 1e-06))  -> accepted; Rank IC [-0.0255, -0.0129, -0.0295]; long bp [5.03, -14.97, 21.97]; turnover 0.02
  [N78] DOWNSIDE_IVOL_REGIME20_120 = -((ts_std(min((returns - mkt_ret), 0), 20) / (ts_std(min((returns - mkt_ret), 0), 120) + 1e-06)))  -> short_only (top-quintile excess {'v2019': -8.96, 'v2020': -11.4, 'v2021': 20.18} bp/day: no long-side signal); Rank IC [0.0065, 0.0084, 0.0388]; long bp [-8.96, -11.4, 20.18]; turnover 0.041
  [N78] LOSS_VOLUME_CORR60 = -(ts_corr(min((returns - mkt_ret), 0), dollar_volume, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0106, -0.0044, 0.0114]
  [N79] WEEKLY_IVOL_PERSIST120 = -(ts_corr(ts_std((returns - mkt_ret), 5), delay(ts_std((returns - mkt_ret), 5), 5), 120))  -> accepted; Rank IC [0.0231, 0.0314, 0.0084]; long bp [12.91, 17.78, -1.52]; turnover 0.003
  [N79] RANGE_REGIME20_120 = -((ts_mean(((high - low) / open), 20) / (ts_mean(((high - low) / open), 120) + 1e-06)))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N79] IVOL_TREND120 = -(ts_slope(ts_std((returns - mkt_ret), 20), 120))  -> accepted; Rank IC [0.0158, 0.0239, 0.041]; long bp [2.25, -7.62, 17.87]; turnover 0.001
  [N80] ATTN_RANKPEAK_AGE120 = ts_argmax(rank(dollar_volume), 120)  -> accepted; Rank IC [-0.0238, -0.0247, -0.046]; long bp [-1.38, 4.32, 20.6]; turnover 0.031
  [N80] CLOSE_PREM_PEAK_AGE120 = ts_argmax(((close - vwap) / vwap), 120)  -> accepted; Rank IC [-0.0241, -0.0259, -0.0249]; long bp [3.5, 15.44, 9.56]; turnover 0.034
  [N80] SIGNED_FLOW_PEAK_AGE120 = ts_argmax((dollar_volume * (returns - mkt_ret)), 120)  -> correlated (rank correlation 0.70 with UPVOL_PEAK_AGE120); Rank IC [-0.0328, -0.0248, -0.0341]; long bp [10.28, 7.71, 11.86]; turnover 0.035

== Your task (round 9) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N14: Attention shock timing: the recency and persistence of volume spikes reveals retail attention cycles; stocks long past their last attention  | factors: ['ts_argmax(volume, 60)', '-(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60))', '-(ts_mean(where((volume >= ts_max(volume, 20)), returns, 0), 20))']
   - 1 x mutate N23: Volatility feedback and clustering: stocks where range expands on up days rather than down days, and whose idiosyncratic shocks do not clust | factors: ['ts_corr(returns, ((high - low) / delay(close, 1)), 60)', '-(ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 60))', 'ts_corr(delay(returns, 1), ((high - low) / delay(close, 1)), 60)']
   - 1 x crossover N23 x N2: [Volatility feedback and clustering: stocks where range expands on up days rather than down] x [Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn ]
   - 1 x crossover N30 x N4: [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ] x [Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market b]
   - 1 x crossover N14 x N2: [Attention shock timing: the recency and persistence of volume spikes reveals retail attent] x [Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn ]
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
