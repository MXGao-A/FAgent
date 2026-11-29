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

== Library: 105 factors in 53 families (family size, representative, stats) ==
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
  [4 FULL] UPVOL_DAY_FREQ_GAP60 = (ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60)) | Rank IC [-0.0235, -0.0225, -0.021] | long bp [2.94, 1.63, 1.64] | turnover 0.013
        also: UPDAY_RANKGAIN_GAP60, UP_RANGE_EXPAND_GAP60, DOWN_UP_DV_RATIO60
  [4 FULL] CRASH_FREQ60 = -(ts_mean((returns < -0.05), 60)) | Rank IC [0.0265, 0.0269, 0.0269] | long bp [1.75, -1.8, 2.85] | turnover 0.008
        also: LOUD_CRASH_FREQ120, QUIET_CRASH_FREQ120, CRASH_REBOUND_FREQ120
  [3] WEEKLY_MKT_CORR120 = -(ts_corr(ts_sum(returns, 5), ts_sum(mkt_ret, 5), 120)) | Rank IC [-0.0307, -0.0196, -0.0234] | long bp [4.31, 0.97, 5.47] | turnover 0.003
        also: PRICE_DELAY_GAP120, LOW_BREADTH_UP_FREQ120
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] PV_CORR20 = -(ts_corr(close, log((volume + 1)), 20)) | Rank IC [0.0291, 0.0247, 0.0102] | long bp [6.07, 6.36, -3.8] | turnover 0.037
        also: VOL_AUTOCORR20
  [2] PV_RANKCORR40 = -(ts_corr(rank(close), rank(dollar_volume), 40)) | Rank IC [0.0209, 0.0181, 0.014] | long bp [3.63, 3.83, -0.41] | turnover 0.013
        also: IDIO_TREND_DVRANK_CORR60
  [2] VOL_PEAK_AGE60 = ts_argmax(volume, 60) | Rank IC [-0.0314, -0.0178, -0.0194] | long bp [4.34, 0.53, 0.44] | turnover 0.061
        also: LOUD_IDIO_SHARE40
  [2] RANGE_DV_CORR40 = -(ts_corr(((high - low) / vwap), log((dollar_volume + 1)), 40)) | Rank IC [0.029, 0.019, 0.0087] | long bp [6.22, 1.25, 1.89] | turnover 0.031
        also: PRICE_RANGE_CORR40
  [2] RANGE_VOV60 = -((ts_std(((high - low) / vwap), 60) / (ts_mean(((high - low) / vwap), 60) + 1e-06))) | Rank IC [0.0288, 0.0276, 0.0032] | long bp [7.16, 4.61, 1.8] | turnover 0.012
        also: RANGE_TAIL60
  [2] QUIET_UPDAY_FREQ60 = ts_mean(((returns > mkt_ret) * (dollar_volume < ts_median(dollar_volume, 20))), 60) | Rank IC [0.0278, 0.0186, 0.015] | long bp [3.73, 2.01, 2.44] | turnover 0.016
        also: LOUD_UP_SHARE60
  [2] OPEN_ABOVE_VWAP_FREQ60 = ts_mean((open > vwap), 60) | Rank IC [0.0164, 0.0139, 0.0181] | long bp [1.98, 0.93, 2.56] | turnover 0.016
        also: OPEN_PUSH_ASYM60
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] CLOSE_VWAP10 = -(ts_mean(((close / vwap) - 1), 10)) | Rank IC [0.0264, 0.0115, 0.0171] | long bp [1.41, -1.0, 3.18] | turnover 0.13
  [1] VOL_CONCENTRATION20 = -((ts_max(volume, 20) / (ts_sum(volume, 20) + 1))) | Rank IC [0.0317, 0.0242, 0.007] | long bp [4.65, 5.86, -0.76] | turnover 0.081
  [1] DOWN_BETA_GAP60 = (ts_corr(where((index_ret < 0), returns, 0), index_ret, 60) - ts_corr(where((index_ret > 0), returns, 0), index_ret, 60)) | Rank IC [0.0155, 0.0156, 0.0293] | long bp [1.85, -1.84, 5.04] | turnover 0.023
  [1] INTRADAY_WINRATE20 = (ts_mean((close > open), 20) - ts_mean((open > delay(close, 1)), 20)) | Rank IC [-0.0235, -0.0141, -0.0158] | long bp [3.83, 1.24, 1.82] | turnover 0.043
  [1] IDIO_WINRATE60 = (ts_mean((returns > mkt_ret), 60) - ((0.5 * ts_std((returns - mkt_ret), 60)) * 10)) | Rank IC [0.0173, 0.0227, 0.0132] | long bp [0.49, 3.62, 1.84] | turnover 0.018
  [1] GAP_VOLCHG_CORR40 = -(ts_corr(((open / delay(close, 1)) - 1), delta(log((volume + 1)), 1), 40)) | Rank IC [0.0153, 0.0202, 0.0113] | long bp [0.77, 3.97, 1.35] | turnover 0.028
  [1] JUMP_SHARE60 = -((ts_sum(where((abs(returns) > (2 * ts_std(returns, 60))), abs(returns), 0), 60) / (ts_sum(abs(returns), 60) + 1e-06))) | Rank IC [0.0236, 0.0245, 0.0165] | long bp [1.34, 1.33, 1.33] | turnover 0.016
  [1] ZERO_RET_FREQ60 = ts_mean((abs(returns) < 0.003), 60) | Rank IC [0.0171, 0.0202, 0.0259] | long bp [0.07, -0.14, 1.1] | turnover 0.009
  [1] RANGE_PERSIST60 = -(ts_corr(((high - low) / close), delay(((high - low) / close), 1), 60)) | Rank IC [0.0257, 0.021, 0.0071] | long bp [5.09, 3.02, 1.97] | turnover 0.016
  [1] ABSRET_AUTOCORR60 = -(ts_corr(abs(returns), delay(abs(returns), 1), 60)) | Rank IC [0.0229, 0.0188, 0.0053] | long bp [4.68, 3.22, -0.65] | turnover 0.021
  [1] INTRADAY_MINUS_OVERNIGHT120 = (ts_mean(log((close / open)), 120) - ts_mean((log(open) - log(delay(close, 1))), 120)) | Rank IC [-0.0299, -0.0148, -0.0211] | long bp [3.9, 0.28, 4.98] | turnover 0.007
  [1] SIGN_DVCHG_CORR120 = -(ts_corr(sign((returns - mkt_ret)), sign(delta(dollar_volume, 1)), 120)) | Rank IC [0.0246, 0.0247, 0.0106] | long bp [1.28, 4.5, 0.04] | turnover 0.005
  [1] ABDV_RELRET_RANKCORR60 = -(ts_corr(rank((returns - mkt_ret)), rank((dollar_volume / (ts_mean(dollar_volume, 20) + 1))), 60)) | Rank IC [0.0272, 0.0138, 0.0187] | long bp [2.28, 0.23, 1.26] | turnover 0.027
  [1] RANGE_MKTABS_CORR60 = -(ts_corr(((high - low) / close), abs(index_ret), 60)) | Rank IC [-0.0318, -0.0119, -0.0126] | long bp [3.04, -0.84, 3.58] | turnover 0.019
  [1] BROKEN_BOARD_FREQ60 = -(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60)) | Rank IC [0.0353, 0.0327, 0.0309] | long bp [13.99, 5.87, 3.99] | turnover 0.011
  [1] LIMITDOWN_FREQ120 = -(ts_mean(limit_down, 120)) | Rank IC [0.0211, 0.0208, 0.0134] | long bp [nan, 2.09, nan] | turnover 0.007
  [1] RELRET_AUTOCORR60 = -(ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 60)) | Rank IC [0.0218, 0.0119, 0.013] | long bp [3.1, 0.04, 1.28] | turnover 0.026
  [1] LOUD_FADE_FREQ120 = -(ts_mean((((high - close) > (0.05 * delay(close, 1))) * (dollar_volume > (2 * ts_mean(dollar_volume, 20)))), 120)) | Rank IC [0.0304, 0.0334, 0.0231] | long bp [3.8, 3.63, 1.46] | turnover 0.007
  [1] DEEP_DD_FREQ250 = -(ts_mean((close < (0.7 * ts_max(close, 60))), 190)) | Rank IC [0.024, 0.0268, 0.0248] | long bp [0.67, nan, -3.83] | turnover 0.001
  [1] LOUD_GAIN_REVERSAL_FREQ120 = ts_mean((delay(((returns > mkt_ret) * (dollar_volume > (1.5 * ts_mean(dollar_volume, 20)))), 1) * (returns < mkt_ret)), 120) | Rank IC [-0.0224, -0.0187, -0.0098] | long bp [2.84, 3.06, 0.07] | turnover 0.009
  [1] CHURN_DAY_FREQ120 = -(ts_mean(((high > (1.06 * low)) * (abs(returns) < 0.01)), 120)) | Rank IC [0.027, 0.0177, 0.024] | long bp [2.0, 0.42, 0.72] | turnover 0.005
  [1] GAP_TRAP_FREQ120 = -(ts_mean(((open > (1.03 * delay(close, 1))) * (close < open)), 120)) | Rank IC [0.0221, 0.0217, 0.0123] | long bp [4.06, 3.41, nan] | turnover 0.008
  [1] WEEKLY_QUIET_RALLY_FREQ120 = ts_mean(((ts_sum(returns, 5) > 0) * (ts_sum(dollar_volume, 5) < delay(ts_sum(dollar_volume, 5), 5))), 120) | Rank IC [0.0194, 0.0199, 0.0078] | long bp [1.95, 9.09, -0.37] | turnover 0.005
  [1] LOUD_QUIET_RET_GAP10 = (ts_sum(where((dollar_volume > ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 10) - ts_sum(where((dollar_volume < ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 10)) | Rank IC [-0.0444, -0.0326, -0.0296] | long bp [4.45, 4.06, 1.11] | turnover 0.126
  [1] WEEK_RANGE_EFFICIENCY60 = -(ts_mean(((ts_max(high, 5) - ts_min(low, 5)) / (ts_sum((high - low), 5) + 0.0001)), 60)) | Rank IC [0.0178, 0.0164, 0.011] | long bp [0.82, 3.15, -1.57] | turnover 0.006
  [1] DIP_RECOVER_FREQ120 = ts_mean(((low < (0.95 * delay(close, 1))) * (close > delay(close, 1))), 120) | Rank IC [-0.0276, -0.0251, -0.0222] | long bp [nan, nan, nan] | turnover 0.007
  [1] THIN_SPIKE_FREQ120 = -(ts_mean(((high > (1.07 * delay(close, 1))) * (dollar_volume < ts_mean(dollar_volume, 20))), 120)) | Rank IC [0.0274, 0.0227, 0.0172] | long bp [nan, nan, nan] | turnover 0.006
  [1] DV_NEWHIGH_FREQ120 = -(ts_mean((dollar_volume > ts_max(delay(dollar_volume, 1), 20)), 120)) | Rank IC [0.0281, 0.0157, 0.0173] | long bp [4.79, 1.28, 1.38] | turnover 0.01

== Hypothesis tree (most recent 40 nodes) ==
  N101 (explore, parent R, round 11): Long-term reversal (De Bondt-Thaler): stocks that rallied strongly over the past year, skipping the last month, have bee | tried 3, accepted 0, best |IC| 0.0095
      notes: Long-term reversal in all three forms (skip-month price ratio, relative-return sum, win rate) flips sign in 2021 with |IC| <= 0.019; De Bondt-Thaler reversal is not stable in CSI 1000, prune.
  N102 (explore, parent R, round 11): Anchoring to the 52-week high (George-Hwang): investors use the yearly extreme as a reference point, so a stock's distan | tried 3, accepted 0, best |IC| 0.0260
      notes: 52-week-high proximity and age are sign-unstable; only the yearly amplitude had stable IC (0.023-0.030) but is crowded into the full LIMITUP_FREQ120 family, so anchoring adds nothing new, prune.
  N103 (explore, parent R, round 11): Betting against beta: leverage-constrained and lottery-seeking investors overpay for high-beta stocks, so low-beta stock | tried 3, accepted 0, best |IC| 0.0076
      notes: Beta at 120/250 days and beta drift are weak (|IC| <= 0.008); betting-against-beta carries no signal inside CSI 1000, prune.
  N104 (explore, parent R, round 11): Capital gains overhang (Grinblatt-Han): with disposition-prone retail holders, the gap between price and the volume-weig | tried 3, accepted 0, best |IC| 0.0125
      notes: Capital-gains overhang is consistently negative but weak (0.0125) and profit share / cost-basis shift flip sign; disposition-effect proxies from vwap are too noisy, prune.
  N105 (mutate, parent N74, round 11): Instead of counting daily extreme events, measure monthly-scale speculative episodes over the past year: stocks that wen | tried 3, accepted 2, best |IC| 0.0269
      notes: Monthly-scale speculative episodes are productive: max 20-day return and deep drawdown frequency joined (IC 0.024-0.029); the run-up count was a 0.85 copy of the max month return.
  N106 (mutate, parent N43, round 11): Instead of how volatility co-moves with returns, measure the dynamics of volatility regimes at a monthly scale: how unst | tried 3, accepted 0, best |IC| 0.0139
      notes: Monthly volatility-regime dynamics (vol of vol, vol-market vol correlation, vol-attention correlation) are weak or unstable; prune.
  N107 (mutate, parent N67, round 11): Instead of counting the direction of volume changes, count where trading happens relative to the day's average traded pr | tried 3, accepted 1, best |IC| 0.0161
      notes: Only open-above-vwap frequency joined (IC 0.014-0.018, positive long bp every year); close-vs-vwap counts are pure noise, so the opening auction relative to the day's price carries the information.
  N108 (crossover, parent N74, round 11): Extreme price events mean different things depending on the direction of volume: crashes on shrinking volume show no buy | tried 3, accepted 2, best |IC| 0.0290
      notes: Volume-direction-conditioned extremes work: quiet crash and loud fade frequencies joined with IC 0.022-0.033 and positive long bp every year; capitulation to new lows on volume is noise.
  N109 (crossover, parent N43, round 11): The leverage-effect inversion depends on the kind of day: on quiet days returns reflect information and should lower vol | tried 3, accepted 0, best |IC| 0.0151
      notes: Quiet/loud leverage-effect variants sit just below threshold or correlate 0.71 with RET_RANGE_CORR60; the leverage direction is saturated, prune.
  N110 (crossover, parent N67, round 11): Count what happens the day after loud and quiet gains: loud relative gains that reverse next day mark attention-driven t | tried 3, accepted 2, best |IC| 0.0262
      notes: Next-day behaviour after loud gains is productive: loud-gain reversal frequency and loud up-day share joined (IC 0.018-0.036), though 2021 long bp is thin for the reversal count; the quiet follow-through count is weak.
  N111 (explore, parent R, round 12): Listing seasoning: young (sub-new) A-shares are dominated by retail speculation and lockup-expiry supply, so they underp | tried 3, accepted 1, best |IC| 0.0292
      notes: Listing seasoning works only when combined with attention: the young-attention penalty joined (IC 0.023-0.034, but long bp negative in 2020); log age alone is a structural copy and the volatility-adjusted age is crowded into LIMITUP_FREQ120.
  N112 (explore, parent R, round 12): Close location within the daily range: stocks that habitually close near the day's high are being chased into the close  | tried 3, accepted 0, best |IC| 0.0140
      notes: Close location within the daily range is weak in every form (mean |IC| <= 0.014, 2020-2021 near zero); habitual close-near-high carries no signal, prune.
  N113 (explore, parent R, round 12): Path efficiency (Kaufman efficiency ratio): stocks whose prices zig-zag a lot for little net displacement are dominated  | tried 3, accepted 0, best |IC| 0.0124
      notes: Kaufman efficiency ratios are weak (|IC| ~0.012) and decay to 0.005 in 2021; the return-to-range version is a RANGE copy, so path efficiency is dead, prune.
  N114 (explore, parent R, round 12): Opening auction versus yesterday's average cost: when the opening price repeatedly sits above the previous day's vwap, o | tried 3, accepted 0, best |IC| 0.0354
      notes: Open versus previous vwap: the level and frequency are weak or unstable; only the dispersion has strong IC (0.034-0.037) and it is a VOLATILITY10-family copy, prune.
  N115 (mutate, parent N74, round 12): Instead of extreme close-to-close events, count failed intraday events: gap-up traps that close below the open, churning | tried 3, accepted 2, best |IC| 0.0256
      notes: Failed intraday events are productive: gap-up trap and churn-day frequencies joined (IC 0.012-0.027) though long bp is thin; next-day limit-up failure is a 0.73 copy of LIMITUP_FREQ120.
  N116 (mutate, parent N43, round 12): Instead of how volatility co-moves with returns, measure the composition of realized variance: the share coming from dow | tried 3, accepted 0, best |IC| 0.0256
      notes: Variance composition restates the SKEW60 family (down-semivariance share corr 0.79, relative version crowded) and the kurtosis proxy is noise; prune.
  N117 (mutate, parent N67, round 12): Instead of counting daily volume direction against close-to-close returns, count it against the overnight gap direction  | tried 3, accepted 1, best |IC| 0.0157
      notes: Volume direction versus overnight gaps is noise; only the weekly quiet-rally frequency joined (IC ~0.02 in 2019-2020, 0.008 in 2021, long bp negative 2021), so the weekly scale carries something but weakly.
  N118 (crossover, parent N74, round 12): Extreme events and market depth: the asymmetry of price impact between down and up days, and big moves that happen on da | tried 3, accepted 0, best |IC| 0.0142
      notes: Depth-conditioned extremes using rank(dollar_volume) < 0.3 sit just below threshold (0.011-0.014) and the impact asymmetry ratio was too complex; prune or simplify.
  N119 (crossover, parent N36, round 12): Market depth on loud versus quiet days: when price moves are as large on quiet days as on loud days, price changes are i | tried 3, accepted 0, best |IC| 0.0207
      notes: Quiet versus loud impact ratio has stable IC (0.016-0.024) but is crowded into the DV_RANK_SLOPE120 family; abs-return/abnormal-volume correlation and quiet relative-return sums are weak.
  N120 (crossover, parent N43, round 12): Leverage effect on market depth: in speculative stocks gains are followed by thinner markets (higher price impact per un | tried 3, accepted 0, best |IC| 0.0064
      notes: Lagged return versus price-impact rank correlations are noise (|IC| < 0.01, sign flips); the leverage effect on market depth carries no signal, prune.
  N121 (explore, parent R, round 13): Intraday opening location: where the open sits inside the day's range, and how far the stock pushes above its open and b | tried 3, accepted 1, best |IC| 0.0308
      notes: Opening location is productive: OPEN_PUSH_ASYM60 joined with strong stable IC (0.026-0.035); open range position is a 0.85 copy of it and upper shadow share is noise.
  N122 (explore, parent R, round 13): Within-pool size-style exposure: the gap between the cap-weighted benchmark return and the equal-weighted pool return is | tried 3, accepted 0, best |IC| 0.0028
      notes: Size-style exposure (index minus pool return) correlations are unstable in every form and window; prune.
  N123 (explore, parent R, round 13): Cross-sectional rank behaviour: a stock's typical daily rank in the pool (its median rank) and how often it lands in the | tried 3, accepted 0, best |IC| 0.0049
      notes: Cross-sectional daily-rank statistics are unstable and the top-decile count was empty; prune.
  N124 (explore, parent R, round 13): Slow information diffusion at the weekly scale: stocks that respond to market moves with a lag, or whose relative weekly | tried 3, accepted 1, best |IC| 0.0151
      notes: Only weekly range efficiency joined, and weakly (IC 0.011-0.018, negative 2021 long bp); lagged-market and weekly relative autocorrelation are unstable or weak.
  N125 (mutate, parent N74, round 13): Instead of counting long-window extreme events, use short-horizon liquidity-conditioned reversal: relative moves made on | tried 3, accepted 1, best |IC| 0.0355
      notes: Loud-minus-quiet relative return gap is the strongest new factor (IC 0.030-0.044) but has high turnover (0.126); quiet-only sums are unstable and quiet drop frequency is short-only.
  N126 (mutate, parent N43, round 13): Instead of how volatility co-moves with returns, measure how intraday price moves carry across the overnight boundary: w | tried 3, accepted 0, best |IC| 0.0095
      notes: Intraday/overnight carry correlations are noise (|IC| <= 0.01, sign flips); prune.
  N127 (mutate, parent N67, round 13): Instead of counting the direction of volume changes, count relative wins conditioned on the market's direction: stocks t | tried 3, accepted 1, best |IC| 0.0175
      notes: Low-breadth up-day frequency joined with a weak 2020 (IC -0.005); conditioning relative wins on market or index direction is otherwise weak.
  N128 (crossover, parent N74, round 13): Extreme price events matter most when they coincide with a jump in the stock's position in the pool's liquidity ranking: | tried 3, accepted 0, best |IC| 0.0209
      notes: Liquidity-rank jumps with surges are crowded into the LIMITUP_FREQ120 family and post-surge rank gain dies in 2021; prune.
  N129 (crossover, parent N43, round 13): The leverage effect expressed through market depth: in speculative stocks trading concentrates on up days (buying frenzy | tried 3, accepted 1, best |IC| 0.0168
      notes: Down/up dollar-volume ratio joined (IC 0.011-0.020, negative 2020 long bp); rank-based versions are weak or unstable.
  N130 (crossover, parent N74, round 13): What happens to volume and relative price the day after an extreme event: crashes followed by relative rebounds show buy | tried 3, accepted 1, best |IC| 0.0237
      notes: Crash-rebound frequency joined with thin long bp; surge-then-volume-fade is short-only and limit-up blowout is crowded into LIMITUP_FREQ120.
  N131 (explore, parent R, round 14): Liquidity commonality: stocks whose trading activity surges with market-wide moves are traded by momentum-chasing retail | tried 3, accepted 0, best |IC| 0.0146
  N132 (explore, parent R, round 14): The shape of a stock's trading-value distribution, not its level or dispersion, reveals attention episodes: right-skewed | tried 3, accepted 0, best |IC| 0.0190
  N133 (explore, parent R, round 14): Volume leading price: in stocks where yesterday's volume expansion is followed by today's relative gains, flows are pers | tried 3, accepted 0, best |IC| 0.0062
  N134 (explore, parent R, round 14): Intraday noise ratio: stocks whose intraday ranges are large relative to their close-to-close volatility are dominated b | tried 3, accepted 0, best |IC| 0.0102
  N135 (mutate, parent N74, round 14): Instead of close-to-close crashes and limit events, measure resilience under stress: how a stock behaves on market sell- | tried 3, accepted 1, best |IC| 0.0284
  N136 (mutate, parent N43, round 14): Instead of returns leading volatility, test volatility shocks leading returns: in speculative stocks a volatility burst  | tried 3, accepted 0, best |IC| 0.0099
  N137 (mutate, parent N67, round 14): Instead of the price direction of volume changes, measure the dynamics of volume itself: persistent volume build-ups and | tried 3, accepted 1, best |IC| 0.0204
  N138 (crossover, parent N43, round 14): The leverage effect at the weekly scale expressed through liquidity ranking: in speculative stocks weekly gains coincide | tried 3, accepted 0, best |IC| 0.0136
  N139 (crossover, parent N74, round 14): Moderate extreme moves split by the direction of volume change: 3% drops on shrinking volume are exhausted selling, whil | tried 3, accepted 0, best |IC| 0.0311
  N140 (crossover, parent N74, round 14): Extreme events measured against the stock's own depth: crashes and near-limit spikes that happen on thin trading relativ | tried 3, accepted 1, best |IC| 0.0356

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((high - low) / vwap)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (dollar_volume < ts_median(dollar_volume, 20))
  (log(open) - log(delay(close, 1)))
  (open / delay(close, 1))
  (ts_mean(dollar_volume, 60) + 1)
  abs((returns - mkt_ret))
  log((close / open))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  log(delay(close, 1))
  ts_sum((returns - mkt_ret), 5)

== Ledger: 420 candidates: weak 143, unstable 97, accepted 85, crowded 36, correlated 23, short_only 18, unoriginal 6, too_complex 5, empty 5, repeat 2 ==

== Previous round (14) ==
  [N131] DVCHG_MKTABS_CORR60 = -(ts_corr(pct_change(dollar_volume, 1), abs(mkt_ret), 60))  -> weak (mean |Rank IC| 0.0146 < 0.015); Rank IC [-0.0266, -0.01, -0.0072]
  [N131] DVRANK_BREADTH_CORR120 = -(ts_corr(rank(dollar_volume), mkt_breadth, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0111, -0.0081, 0.0138]
  [N131] DVCHG_MKTRET_CORR60 = -(ts_corr(pct_change(dollar_volume, 1), mkt_ret, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0109, -0.0098, 0.0056]
  [N132] DV_SKEW60 = -(ts_skew(dollar_volume, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.012, 0.0154, -0.0028]
  [N132] DV_MEDIAN_MEAN_RATIO60 = (ts_median(dollar_volume, 60) / (ts_mean(dollar_volume, 60) + 1))  -> repeat (already tested in an earlier round); Rank IC [0.0222, 0.0263, 0.0085]; long bp [4.42, 7.25, -0.73]; turnover 0.015
  [N132] DV_UPPER_TAIL120 = -((ts_quantile(dollar_volume, 120, 0.9) / (ts_quantile(dollar_volume, 120, 0.5) + 1)))  -> crowded (family DV_LOGSTD60 already has 4 members (corr 0.54 with VOL_BLOWOUT_FREQ120)); Rank IC [0.0203, 0.0281, 0.0077]; long bp [5.69, 8.38, -0.79]; turnover 0.005
  [N133] DVCHG_NEXT_RELRET_CORR60 = -(ts_corr(delay(pct_change(dollar_volume, 1), 1), (returns - mkt_ret), 60))  -> weak (mean |Rank IC| 0.0062 < 0.015); Rank IC [0.0101, 0.0013, 0.0071]
  [N133] ABDV_NEXTRET_CORR120 = -(ts_corr(delay((dollar_volume / (ts_mean(dollar_volume, 20) + 1)), 1), returns, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0046, -0.0059, 0.0115]
  [N133] WEEKLY_DV_LEAD_CORR120 = -(ts_corr(delay(pct_change(ts_sum(dollar_volume, 5), 5), 5), ts_sum(returns, 5), 120))  -> weak (mean |Rank IC| 0.0027 < 0.015); Rank IC [-0.0056, -0.0022, -0.0004]
  [N134] RANGE_TO_RETVOL60 = -((ts_mean(((high / low) - 1), 60) / (ts_std(returns, 60) + 0.0001)))  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [-0.0113, -0.0115, -0.0078]
  [N134] BODY_SHARE60 = ts_mean((abs((close - open)) / ((high - low) + 0.0001)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0016, -0.0117, -0.0091]
  [N134] RANGE_ABSRET_CORR60 = ts_corr((high / low), abs(returns), 60)  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [0.0152, 0.0033, 0.0073]
  [N135] DIP_RECOVER_FREQ120 = ts_mean(((low < (0.95 * delay(close, 1))) * (close > delay(close, 1))), 120)  -> accepted; Rank IC [-0.0276, -0.0251, -0.0222]; long bp [nan, nan, nan]; turnover 0.007
  [N135] GAPDOWN_FREQ120 = -(ts_mean((open < (0.97 * delay(close, 1))), 120))  -> crowded (family CRASH_FREQ60 already has 4 members (corr 0.56 with QUIET_CRASH_FREQ120)); Rank IC [0.0296, 0.033, 0.0226]; long bp [1.17, 2.73, 5.49]; turnover 0.006
  [N135] STRESS_RELRET120 = ts_sum(where((mkt_ret < -0.02), (returns - mkt_ret), 0), 120)  -> weak (mean |Rank IC| 0.0044 < 0.015); Rank IC [0.0004, 0.0065, 0.0062]
  [N136] LAGRANGE_RELRET_CORR60 = -(ts_corr(delay((high / low), 1), (returns - mkt_ret), 60))  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC [0.0117, 0.002, 0.0076]
  [N136] LAGVOL_WEEKRET_CORR120 = -(ts_corr(delay(ts_std(returns, 5), 5), ts_sum(returns, 5), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0005, 0.0073, 0.0078]
  [N136] MKTVOL_RELRET_CORR120 = -(ts_corr(delay(abs(index_ret), 1), (returns - mkt_ret), 120))  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [0.0122, 0.0089, 0.0086]
  [N137] DV_STREAK_FREQ60 = -(ts_mean(((dollar_volume > delay(dollar_volume, 1)) * (delay(dollar_volume, 1) > delay(dollar_volume, 2))), 60))  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [0.0133, 0.0091, 0.0073]
  [N137] DV_NEWHIGH_FREQ120 = -(ts_mean((dollar_volume > ts_max(delay(dollar_volume, 1), 20)), 120))  -> accepted; Rank IC [0.0281, 0.0157, 0.0173]; long bp [4.79, 1.28, 1.38]; turnover 0.01
  [N137] DV_ACCEL20 = -(ts_slope((ts_mean(dollar_volume, 5) / (ts_mean(dollar_volume, 60) + 1)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0286, 0.0163, -0.0002]
  [N138] WEEKRET_DVRANKCHG_CORR120 = -(ts_corr(ts_sum(returns, 5), delta(rank(dollar_volume), 5), 120))  -> weak (mean |Rank IC| 0.0136 < 0.015); Rank IC [0.02, 0.0172, 0.0035]
  [N138] LAG_WEEKRET_DVRANK_CORR120 = -(ts_corr(delay(ts_sum(returns, 5), 5), ts_mean(rank(dollar_volume), 5), 120))  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC [0.0136, 0.0145, 0.0073]
  [N138] ABSRET_DVRANKCHG_CORR60 = -(ts_corr(abs(returns), delta(rank(dollar_volume), 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0005, -0.0038, 0.0028]
  [N139] QUIET_DROP3_FREQ60 = ts_mean(((returns < -0.03) * (dollar_volume < delay(dollar_volume, 1))), 60)  -> crowded (family CRASH_FREQ60 already has 4 members (corr -0.58 with QUIET_CRASH_FREQ120)); Rank IC [-0.0293, -0.0337, -0.0302]; long bp [0.21, 1.65, 2.83]; turnover 0.007
  [N139] RALLY3_VOLDIR_GAP120 = (ts_mean(((returns > 0.03) * (dollar_volume < delay(dollar_volume, 1))), 120) - ts_mean(((returns > 0.03) * (dollar_volume > delay(dollar_volume, 1))), 120))  -> crowded (family DV_LEVEL60 already has 4 members (corr -0.52 with LOWER_SHADOW_SUPPORT60)); Rank IC [0.0258, 0.0204, 0.0284]; long bp [0.69, -0.73, 1.3]; turnover 0.005
  [N139] DISTRIBUTION_DAY_FREQ120 = -(ts_mean((delay(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 1) * ((returns < -0.03) * (dollar_volume > delay(dollar_volume, 1)))), 120))  -> weak (mean |Rank IC| 0.0067 < 0.015); Rank IC [0.0044, 0.0057, 0.0101]
  [N140] THIN_CRASH_INTENSITY120 = ts_sum(where((returns < -0.05), (ts_mean(dollar_volume, 20) / (dollar_volume + 1)), 0), 120)  -> crowded (family CRASH_FREQ60 already has 4 members (corr -0.69 with QUIET_CRASH_FREQ120)); Rank IC [-0.0289, -0.0236, -0.0245]; long bp [0.3, 1.18, 0.61]; turnover 0.003
  [N140] THIN_SPIKE_FREQ120 = -(ts_mean(((high > (1.07 * delay(close, 1))) * (dollar_volume < ts_mean(dollar_volume, 20))), 120))  -> accepted; Rank IC [0.0274, 0.0227, 0.0172]; long bp [nan, nan, nan]; turnover 0.006
  [N140] EXTREME_DV_SHARE120 = -((ts_sum(where((abs(returns) > 0.05), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1)))  -> crowded (family LIMITUP_FREQ120 already has 4 members (corr 0.67 with LOUD_SURGE_FREQ120)); Rank IC [0.0389, 0.0346, 0.0333]; long bp [3.24, 1.92, 1.76]; turnover 0.004

== Your task (round 15) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N74: Downside price-limit and crash events: stocks that often hit the down limit, crash by more than 5%, or touch near the up limit but fail to c | factors: ['-(ts_mean(limit_down, 120))', '-(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60))', '-(ts_mean((returns < -0.05), 60))']
   - 1 x mutate N43: Return-volatility co-movement (leverage effect): in normal stocks volatility rises when prices fall, but in speculative stocks volatility ri | factors: ['-(ts_corr(returns, ((high - low) / vwap), 60))', '-(ts_corr(delay(returns, 1), ((high - low) / vwap), 60))', '-(ts_corr(ts_sum(returns, 5), ts_std(returns, 5), 120))']
   - 1 x mutate N67: Instead of the size of returns on loud days, count the direction of volume expansion: how often volume increases on up days versus down days | factors: ['(ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60))', '-(ts_corr(sign((returns - mkt_ret)), sign(delta(dollar_volume, 1)), 120))', 'ts_mean(((returns > mkt_ret) * (dollar_volume < ts_median(dollar_volume, 20))), 60)']
   - 1 x crossover N67 x N21: [Instead of the size of returns on loud days, count the direction of volume expansion: how ] x [Returns made on high-volume days are attention-driven and reverse, while returns made on q]
   - 1 x crossover N43 x N21: [Return-volatility co-movement (leverage effect): in normal stocks volatility rises when pr] x [Returns made on high-volume days are attention-driven and reverse, while returns made on q]
   - 1 x crossover N21 x N42: [Returns made on high-volume days are attention-driven and reverse, while returns made on q] x [Cross-sectional liquidity rank dynamics: a stock climbing the pool's liquidity ranking att]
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
