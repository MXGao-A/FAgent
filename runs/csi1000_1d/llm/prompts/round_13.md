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

== Library: 96 factors in 48 families (family size, representative, stats) ==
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
  [3] UPVOL_DAY_FREQ_GAP60 = (ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60)) | Rank IC [-0.0235, -0.0225, -0.021] | long bp [2.94, 1.63, 1.64] | turnover 0.013
        also: UPDAY_RANKGAIN_GAP60, UP_RANGE_EXPAND_GAP60
  [3] CRASH_FREQ60 = -(ts_mean((returns < -0.05), 60)) | Rank IC [0.0265, 0.0269, 0.0269] | long bp [1.75, -1.8, 2.85] | turnover 0.008
        also: LOUD_CRASH_FREQ120, QUIET_CRASH_FREQ120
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
  [2] WEEKLY_MKT_CORR120 = -(ts_corr(ts_sum(returns, 5), ts_sum(mkt_ret, 5), 120)) | Rank IC [-0.0307, -0.0196, -0.0234] | long bp [4.31, 0.97, 5.47] | turnover 0.003
        also: PRICE_DELAY_GAP120
  [2] QUIET_UPDAY_FREQ60 = ts_mean(((returns > mkt_ret) * (dollar_volume < ts_median(dollar_volume, 20))), 60) | Rank IC [0.0278, 0.0186, 0.015] | long bp [3.73, 2.01, 2.44] | turnover 0.016
        also: LOUD_UP_SHARE60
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
  [1] OPEN_ABOVE_VWAP_FREQ60 = ts_mean((open > vwap), 60) | Rank IC [0.0164, 0.0139, 0.0181] | long bp [1.98, 0.93, 2.56] | turnover 0.016
  [1] CHURN_DAY_FREQ120 = -(ts_mean(((high > (1.06 * low)) * (abs(returns) < 0.01)), 120)) | Rank IC [0.027, 0.0177, 0.024] | long bp [2.0, 0.42, 0.72] | turnover 0.005
  [1] GAP_TRAP_FREQ120 = -(ts_mean(((open > (1.03 * delay(close, 1))) * (close < open)), 120)) | Rank IC [0.0221, 0.0217, 0.0123] | long bp [4.06, 3.41, nan] | turnover 0.008
  [1] WEEKLY_QUIET_RALLY_FREQ120 = ts_mean(((ts_sum(returns, 5) > 0) * (ts_sum(dollar_volume, 5) < delay(ts_sum(dollar_volume, 5), 5))), 120) | Rank IC [0.0194, 0.0199, 0.0078] | long bp [1.95, 9.09, -0.37] | turnover 0.005

== Hypothesis tree (most recent 40 nodes) ==
  N81 (explore, parent R, round 9): Variance ratio: stocks whose multi-day returns are less volatile than daily volatility implies (negative return autocorr | tried 3, accepted 1, best |IC| 0.0156
      notes: Variance ratios on raw returns are noise (|IC| < 0.005, sign-unstable); only the daily market-relative return autocorrelation joined, with thin long bp in 2020, so the reversal-tendency signal lives at lag 1 only.
  N82 (explore, parent R, round 9): Crisis resilience: stocks that hold up on market-stress days (low breadth, sharp index falls) have committed holders and | tried 3, accepted 0, best |IC| 0.0087
      notes: Crisis resilience on breadth or index-stress days is weak or sign-unstable (|IC| <= 0.009 in every form); stress-day relative performance carries no signal in CSI 1000, prune.
  N83 (explore, parent R, round 9): Volatility term structure: a stock whose recent volatility is far above its own long-run level is in a temporary specula | tried 3, accepted 0, best |IC| 0.0318
      notes: Volatility term structure has strong stable IC (0.025-0.036) but the top quintile does not beat the average in any year; volatility-regime spikes are a short-side effect only, prune for this long-only setup.
  N84 (explore, parent R, round 9): Gap fade versus gap follow-through: when overnight gaps are systematically reversed during the day, overnight demand com | tried 3, accepted 0, best |IC| 0.0065
      notes: Gap fade versus follow-through (gap-intraday correlation, gap fill and gap-down recovery rates) is weak or sign-unstable; overnight gap behaviour adds nothing, prune.
  N85 (mutate, parent N74, round 9): Instead of counting close-to-close extreme events, measure how a stock recovers from its drawdowns: the time and distanc | tried 3, accepted 1, best |IC| 0.0265
      notes: Only the deep-intraday-rebound frequency joined (IC -0.024 to -0.029, long bp positive every year but thin); worst-day age is weak and drawdown position is sign-unstable.
  N86 (mutate, parent N43, round 9): Instead of how a stock's volatility co-moves with its own returns, measure flow beta: how strongly its trading activity  | tried 3, accepted 0, best |IC| 0.0114
      notes: Flow beta (dv-rank response to market return or breadth) is sign-unstable or weak in all three forms; market-driven trading activity carries no signal, prune.
  N87 (mutate, parent N67, round 9): Instead of counting the direction of volume changes, count streaks in price direction: stocks whose relative returns com | tried 3, accepted 0, best |IC| 0.0034
      notes: Streak or sign-persistence counts of relative, intraday or weekly returns are pure noise (|IC| < 0.01); counting price-direction streaks is dead, prune.
  N88 (crossover, parent N67, round 9): Count the direction of liquidity-rank changes: stocks that climb the pool's liquidity ranking mainly on up days attract  | tried 3, accepted 2, best |IC| 0.0233
      notes: Liquidity-rank direction counting is productive: up-day rank-gain gap and quiet-rank up-day frequency joined with stable IC 0.02-0.026 and positive long bp every year; the sign-correlation version is just under threshold.
  N89 (crossover, parent N74, round 9): Extreme price events are interpreted differently depending on trading volume: big gains on loud days are attention spike | tried 3, accepted 2, best |IC| 0.0326
      notes: Volume-conditioned extreme events work: loud surge and loud crash frequencies joined (IC 0.023-0.039), the surge version with positive long bp every year; quiet big-move share is weak.
  N90 (crossover, parent N43, round 9): Return-attention co-movement: in speculative stocks yesterday's gain raises today's share of the pool's trading and vola | tried 3, accepted 0, best |IC| 0.0157
      notes: Return-attention co-movement is either crowded into the full LAGRET_RANGE_CORR60 family or weak/unstable; this direction is saturated.
  N91 (explore, parent R, round 10): Systematic skewness (Harvey-Siddique coskewness): stocks whose returns rise when the market makes large moves of either  | tried 3, accepted 0, best |IC| 0.0020
      notes: Coskewness with squared market return or breadth extremity is pure noise (|IC| <= 0.004, sign flips); systematic skewness carries no signal in CSI 1000, prune.
  N92 (explore, parent R, round 10): Return seasonality (Heston-Sadka): a stock's relative performance in the same calendar window one year earlier predicts  | tried 3, accepted 0, best |IC| 0.0106
      notes: Same-window-last-year relative return works in 2019-2020 (IC ~0.016) but vanishes in 2021; return seasonality is not stable, prune.
  N93 (explore, parent R, round 10): Overnight versus intraday variance composition: overnight price changes reflect news and informed repricing, while intra | tried 3, accepted 0, best |IC| 0.0142
      notes: Overnight versus intraday variance composition is consistently negative but decays to ~0.004 in 2021 and the range version is a RANGE copy; prune.
  N94 (explore, parent R, round 10): Information discreteness (frog-in-the-pan): investors under-react to information that arrives in many small continuous m | tried 3, accepted 0, best |IC| 0.0198
      notes: Signed information discreteness has stable IC (~0.02) but is crowded into the full TREND_QUALITY60 family; unsigned or small-move versions are weak.
  N95 (mutate, parent N74, round 10): Instead of extreme price events, count extreme liquidity events: days when trading dries up or makes new lows mark negle | tried 3, accepted 1, best |IC| 0.0210
      notes: Only the volume blowout frequency joined (IC 0.015-0.025, long bp positive every year); dry-up and new-low liquidity counts flip sign in 2021.
  N96 (mutate, parent N43, round 10): Instead of how volatility co-moves with returns, measure volume-volatility elasticity: whether trading activity responds | tried 3, accepted 0, best |IC| 0.0138
      notes: Volume-volatility elasticity is weak in every form (best 0.014 for the gain/loss response gap); prune.
  N97 (mutate, parent N67, round 10): Instead of counting the direction of volume expansion, count the direction of price-range and price-level breaks: whethe | tried 3, accepted 1, best |IC| 0.0188
      notes: Up-day range-expansion gap joined (IC 0.015-0.022, thin long bp in 2020); absorption days and breakout counts are noise.
  N98 (crossover, parent N67, round 10): Count whether gains come with deteriorating or improving market depth: rallies on which the stock's illiquidity rank ris | tried 3, accepted 0, best |IC| 0.0072
      notes: Illiquidity changes on rallies are weak (|IC| <= 0.01) and the triple-condition version came out empty; prune.
  N99 (crossover, parent N43, round 10): The leverage-effect inversion is concentrated on loud days: when gains made on high-volume days are followed by rising v | tried 3, accepted 0, best |IC| 0.0139
      notes: Loud-day leverage effects sit just below threshold (0.013-0.014) with a weak 2020; the RANGE-based version was a structural copy.
  N100 (crossover, parent N74, round 10): Extreme price events mean different things depending on market depth: big moves on thin, illiquid days are transient imp | tried 3, accepted 0, best |IC| 0.0151
      notes: Depth-conditioned extremes either restate DV_LEVEL60 (corr -0.80) or are weak; triple-boolean products came out empty, so keep conditions to two terms.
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
  N112 (explore, parent R, round 12): Close location within the daily range: stocks that habitually close near the day's high are being chased into the close  | tried 3, accepted 0, best |IC| 0.0140
  N113 (explore, parent R, round 12): Path efficiency (Kaufman efficiency ratio): stocks whose prices zig-zag a lot for little net displacement are dominated  | tried 3, accepted 0, best |IC| 0.0124
  N114 (explore, parent R, round 12): Opening auction versus yesterday's average cost: when the opening price repeatedly sits above the previous day's vwap, o | tried 3, accepted 0, best |IC| 0.0354
  N115 (mutate, parent N74, round 12): Instead of extreme close-to-close events, count failed intraday events: gap-up traps that close below the open, churning | tried 3, accepted 2, best |IC| 0.0256
  N116 (mutate, parent N43, round 12): Instead of how volatility co-moves with returns, measure the composition of realized variance: the share coming from dow | tried 3, accepted 0, best |IC| 0.0256
  N117 (mutate, parent N67, round 12): Instead of counting daily volume direction against close-to-close returns, count it against the overnight gap direction  | tried 3, accepted 1, best |IC| 0.0157
  N118 (crossover, parent N74, round 12): Extreme events and market depth: the asymmetry of price impact between down and up days, and big moves that happen on da | tried 3, accepted 0, best |IC| 0.0142
  N119 (crossover, parent N36, round 12): Market depth on loud versus quiet days: when price moves are as large on quiet days as on loud days, price changes are i | tried 3, accepted 0, best |IC| 0.0207
  N120 (crossover, parent N43, round 12): Leverage effect on market depth: in speculative stocks gains are followed by thinner markets (higher price impact per un | tried 3, accepted 0, best |IC| 0.0064

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((high - low) / vwap)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))

== Ledger: 360 candidates: weak 125, unstable 78, accepted 76, crowded 28, correlated 22, short_only 16, unoriginal 6, too_complex 5, empty 3, repeat 1 ==

== Previous round (12) ==
  [N111] AGE_LOG = log((age + 1))  -> unoriginal (structural similarity 1.00 with AGE_PER_LIMITUP240)
  [N111] YOUNG_ATTENTION_PENALTY = -(((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 120) + 1)) / log((age + 2))))  -> accepted; Rank IC [0.0314, 0.0228, 0.0335]; long bp [1.29, -3.16, 1.94]; turnover 0.005
  [N111] AGE_VOL_ADJ = (log((age + 1)) - (20 * ts_std(returns, 60)))  -> crowded (family LIMITUP_FREQ120 already has 4 members (corr 0.55 with AGE_PER_LIMITUP240)); Rank IC [0.0248, 0.0208, 0.0325]; long bp [1.35, 1.33, 3.5]; turnover 0.001
  [N112] CLV_MEAN20 = -(ts_mean(((close - low) / ((high - low) + 0.0001)), 20))  -> weak (mean |Rank IC| 0.0073 < 0.015); Rank IC [0.0153, 0.0032, 0.0034]
  [N112] CLV_STD60 = -(ts_std(((close - low) / ((high - low) + 0.0001)), 60))  -> weak (mean |Rank IC| 0.0101 < 0.015); Rank IC [0.0099, 0.0153, 0.005]
  [N112] CLV_DVRANK_CORR60 = -(ts_corr(((close - low) / ((high - low) + 0.0001)), rank(dollar_volume), 60))  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [0.0146, 0.0092, 0.0183]
  [N113] EFFICIENCY_RATIO20 = -((abs(delta(close, 20)) / (ts_sum(abs(delta(close, 1)), 20) + 1e-06)))  -> weak (mean |Rank IC| 0.0124 < 0.015); Rank IC [0.0196, 0.0126, 0.005]
  [N113] EFFICIENCY_RATIO60 = -((abs(delta(close, 60)) / (ts_sum(abs(delta(close, 1)), 60) + 1e-06)))  -> weak (mean |Rank IC| 0.0121 < 0.015); Rank IC [0.0151, 0.0162, 0.0051]
  [N113] RET_TO_RANGE_RATIO20 = -((ts_std(returns, 20) / (ts_mean(((high - low) / open), 20) + 1e-06)))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N114] OPEN_PREV_VWAP_GAP20 = -(ts_mean(((open / delay(vwap, 1)) - 1), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0156, 0.0008, -0.0025]
  [N114] OPEN_PREV_VWAP_FREQ60 = -(ts_mean((open > delay(vwap, 1)), 60))  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [-0.0098, -0.0169, -0.0077]
  [N114] OPEN_PREV_VWAP_STD60 = -(ts_std((open / delay(vwap, 1)), 60))  -> crowded (family VOLATILITY10 already has 4 members (corr 0.66 with GAP_ABS_STD20)); Rank IC [0.0344, 0.0371, 0.0347]; long bp [0.78, 1.31, 3.48]; turnover 0.005
  [N115] GAP_TRAP_FREQ120 = -(ts_mean(((open > (1.03 * delay(close, 1))) * (close < open)), 120))  -> accepted; Rank IC [0.0221, 0.0217, 0.0123]; long bp [4.06, 3.41, nan]; turnover 0.008
  [N115] CHURN_DAY_FREQ120 = -(ts_mean(((high > (1.06 * low)) * (abs(returns) < 0.01)), 120))  -> accepted; Rank IC [0.027, 0.0177, 0.024]; long bp [2.0, 0.42, 0.72]; turnover 0.005
  [N115] LIMITUP_NEXT_FAIL120 = -(ts_mean((delay(limit_up, 1) * (returns < 0)), 120))  -> correlated (rank correlation 0.73 with LIMITUP_FREQ120); Rank IC [0.0327, 0.0297, 0.0144]; long bp [nan, nan, nan]; turnover 0.008
  [N116] DOWN_SEMIVAR_SHARE60 = (ts_sum((min(returns, 0) * min(returns, 0)), 60) / (ts_sum((returns * returns), 60) + 1e-08))  -> correlated (rank correlation 0.79 with SKEW60); Rank IC [0.0314, 0.017, 0.0283]; long bp [3.14, -3.72, 2.83]; turnover 0.023
  [N116] REL_DOWN_SEMIVAR_SHARE120 = (ts_sum((min((returns - mkt_ret), 0) * min((returns - mkt_ret), 0)), 120) / (ts_sum(((returns - mkt_ret) * (returns - mkt_ret)), 120) + 1e-08))  -> crowded (family SKEW60 already has 4 members (corr 0.55 with WEEKLY_RET_VOL_CORR120)); Rank IC [0.0255, 0.0132, 0.0224]; long bp [2.29, -4.37, 4.51]; turnover 0.014
  [N116] RET_KURT_PROXY60 = -((ts_mean(((returns * returns) * (returns * returns)), 60) / ((ts_mean((returns * returns), 60) * ts_mean((returns * returns), 60)) + 1e-12)))  -> weak (mean |Rank IC| 0.0036 < 0.015); Rank IC [-0.004, -0.0065, -0.0003]
  [N117] GAPUP_VOL_EXPAND_GAP60 = -((ts_mean(((open > delay(close, 1)) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((open < delay(close, 1)) * (dollar_volume > delay(dollar_volume, 1))), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0046, 0.0, -0.0014]
  [N117] WEEKLY_QUIET_RALLY_FREQ120 = ts_mean(((ts_sum(returns, 5) > 0) * (ts_sum(dollar_volume, 5) < delay(ts_sum(dollar_volume, 5), 5))), 120)  -> accepted; Rank IC [0.0194, 0.0199, 0.0078]; long bp [1.95, 9.09, -0.37]; turnover 0.005
  [N117] LOUD_WEAK_CLOSE_FREQ60 = ts_mean(((close < vwap) * (dollar_volume > ts_mean(dollar_volume, 20))), 60)  -> weak (mean |Rank IC| 0.0113 < 0.015); Rank IC [-0.0099, -0.0071, -0.017]
  [N118] ILLIQ_DOWN_UP_ASYM60 = -(((ts_sum(where((returns < 0), -(returns), 0), 60) / (ts_sum(where((returns < 0), dollar_volume, 0), 60) + 1)) / ((ts_sum(where((returns > 0), returns, 0), 60) / (ts_sum(where((returns > 0), dollar_volume, 0), 60) + 1)) + 1e-12)))  -> too_complex (size 43 / depth 9)
  [N118] THIN_SURGE_FREQ120 = -(ts_mean(((returns > 0.05) * (rank(dollar_volume) < 0.3)), 120))  -> weak (mean |Rank IC| 0.0142 < 0.015); Rank IC [0.014, 0.0139, 0.0146]
  [N118] THIN_CRASH_FREQ120 = ts_mean(((returns < -0.05) * (rank(dollar_volume) < 0.3)), 120)  -> weak (mean |Rank IC| 0.0114 < 0.015); Rank IC [-0.0085, -0.0128, -0.0129]
  [N119] QUIET_LOUD_IMPACT_RATIO60 = -((ts_mean(where((dollar_volume < ts_median(dollar_volume, 20)), abs(returns), 0), 60) / (ts_mean(where((dollar_volume >= ts_median(dollar_volume, 20)), abs(returns), 0), 60) + 1e-06)))  -> crowded (family DV_RANK_SLOPE120 already has 4 members (corr -0.58 with YOUNG_ATTENTION_PENALTY)); Rank IC [-0.0242, -0.0155, -0.0224]; long bp [3.55, -3.35, 3.23]; turnover 0.01
  [N119] ABSRET_ABDV_CORR60 = ts_corr(abs(returns), (dollar_volume / (ts_mean(dollar_volume, 20) + 1)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0055, -0.0045, 0.0]
  [N119] QUIET_RELRET_SUM60 = ts_sum(where((dollar_volume < ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 60)  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0148, 0.0185, 0.009]
  [N120] LAGRET_IMPACT_RANK_CORR60 = -(ts_corr(delay(returns, 1), rank((abs(returns) / (dollar_volume + 1))), 60))  -> weak (mean |Rank IC| 0.0064 < 0.015); Rank IC [-0.0097, -0.0007, -0.0087]
  [N120] WEEKLY_RET_IMPACT_CORR120 = -(ts_corr(ts_sum(returns, 5), ts_mean(rank((abs(returns) / (dollar_volume + 1))), 5), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0, -0.0063, -0.0022]
  [N120] DOWN_IMPACT_RESPONSE60 = ts_corr(min(delay(returns, 1), 0), rank((abs(returns) / (dollar_volume + 1))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0023, -0.0057, -0.0009]

== Your task (round 13) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N74: Downside price-limit and crash events: stocks that often hit the down limit, crash by more than 5%, or touch near the up limit but fail to c | factors: ['-(ts_mean(limit_down, 120))', '-(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60))', '-(ts_mean((returns < -0.05), 60))']
   - 1 x mutate N43: Return-volatility co-movement (leverage effect): in normal stocks volatility rises when prices fall, but in speculative stocks volatility ri | factors: ['-(ts_corr(returns, ((high - low) / vwap), 60))', '-(ts_corr(delay(returns, 1), ((high - low) / vwap), 60))', '-(ts_corr(ts_sum(returns, 5), ts_std(returns, 5), 120))']
   - 1 x mutate N67: Instead of the size of returns on loud days, count the direction of volume expansion: how often volume increases on up days versus down days | factors: ['(ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60))', '-(ts_corr(sign((returns - mkt_ret)), sign(delta(dollar_volume, 1)), 120))', 'ts_mean(((returns > mkt_ret) * (dollar_volume < ts_median(dollar_volume, 20))), 60)']
   - 1 x crossover N74 x N42: [Downside price-limit and crash events: stocks that often hit the down limit, crash by more] x [Cross-sectional liquidity rank dynamics: a stock climbing the pool's liquidity ranking att]
   - 1 x crossover N43 x N36: [Return-volatility co-movement (leverage effect): in normal stocks volatility rises when pr] x [Instead of price-level and volume co-movement, measure market depth: how much the trading ]
   - 1 x crossover N74 x N67: [Downside price-limit and crash events: stocks that often hit the down limit, crash by more] x [Instead of the size of returns on loud days, count the direction of volume expansion: how ]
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
