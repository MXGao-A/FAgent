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

== Library: 85 factors in 41 families (family size, representative, stats) ==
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
  [3] DV_RANK_SLOPE120 = -(ts_slope(rank(dollar_volume), 120)) | Rank IC [0.0168, 0.0195, 0.023] | long bp [0.8, -0.85, 2.08] | turnover 0.007
        also: ILLIQ_RANK_SLOPE120, QUIET_RANK_UPDAY_FREQ60
  [3] LIMITUP_FREQ120 = -(ts_mean(limit_up, 120)) | Rank IC [0.0396, 0.0328, 0.0228] | long bp [5.01, 3.53, 8.89] | turnover 0.005
        also: AGE_PER_LIMITUP240, LOUD_SURGE_FREQ120
  [3] UPVOL_DAY_FREQ_GAP60 = (ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60)) | Rank IC [-0.0235, -0.0225, -0.021] | long bp [2.94, 1.63, 1.64] | turnover 0.013
        also: UPDAY_RANKGAIN_GAP60, UP_RANGE_EXPAND_GAP60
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
  [2] CRASH_FREQ60 = -(ts_mean((returns < -0.05), 60)) | Rank IC [0.0265, 0.0269, 0.0269] | long bp [1.75, -1.8, 2.85] | turnover 0.008
        also: LOUD_CRASH_FREQ120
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
  [1] QUIET_UPDAY_FREQ60 = ts_mean(((returns > mkt_ret) * (dollar_volume < ts_median(dollar_volume, 20))), 60) | Rank IC [0.0278, 0.0186, 0.015] | long bp [3.73, 2.01, 2.44] | turnover 0.016
  [1] SIGN_DVCHG_CORR120 = -(ts_corr(sign((returns - mkt_ret)), sign(delta(dollar_volume, 1)), 120)) | Rank IC [0.0246, 0.0247, 0.0106] | long bp [1.28, 4.5, 0.04] | turnover 0.005
  [1] ABDV_RELRET_RANKCORR60 = -(ts_corr(rank((returns - mkt_ret)), rank((dollar_volume / (ts_mean(dollar_volume, 20) + 1))), 60)) | Rank IC [0.0272, 0.0138, 0.0187] | long bp [2.28, 0.23, 1.26] | turnover 0.027
  [1] RANGE_MKTABS_CORR60 = -(ts_corr(((high - low) / close), abs(index_ret), 60)) | Rank IC [-0.0318, -0.0119, -0.0126] | long bp [3.04, -0.84, 3.58] | turnover 0.019
  [1] BROKEN_BOARD_FREQ60 = -(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60)) | Rank IC [0.0353, 0.0327, 0.0309] | long bp [13.99, 5.87, 3.99] | turnover 0.011
  [1] LIMITDOWN_FREQ120 = -(ts_mean(limit_down, 120)) | Rank IC [0.0211, 0.0208, 0.0134] | long bp [nan, 2.09, nan] | turnover 0.007
  [1] RELRET_AUTOCORR60 = -(ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 60)) | Rank IC [0.0218, 0.0119, 0.013] | long bp [3.1, 0.04, 1.28] | turnover 0.026

== Hypothesis tree (most recent 40 nodes) ==
  N61 (explore, parent R, round 7): Price delay (Hou-Moskowitz): neglected stocks take time to absorb market-wide news, so their returns load on yesterday's | tried 3, accepted 1, best |IC| 0.0262
      notes: Price delay works only as a gap between lagged and same-day index correlation (PRICE_DELAY_GAP120 joined, long bp positive every year); raw lagged-market correlations at daily or weekly scale are noise.
  N62 (explore, parent R, round 7): Overnight-intraday tug of war (Lou-Polk-Skouras): retail and sentiment-driven demand shows in persistent overnight gains | tried 3, accepted 1, best |IC| 0.0219
      notes: Intraday-minus-overnight mean return over 120 days joined with a stable negative IC; the overnight share was too deep and the overnight-intraday lead correlation is just below threshold.
  N63 (explore, parent R, round 7): Listing seasoning: recently listed A-shares stay overpriced by retail speculation for years after IPO, and the overprici | tried 3, accepted 1, best |IC| 0.0313
      notes: Age alone is weak but age net of limit-up history joined (IC 0.025-0.036, long bp positive every year); age minus liquidity rank restates DV_LEVEL60.
  N64 (explore, parent R, round 7): Stock-specific reversal tendency: some stocks systematically reverse their past month's idiosyncratic move (overreaction | tried 3, accepted 0, best |IC| 0.0145
      notes: Stock-specific reversal tendency is consistently negative but just under the 0.015 threshold in all three forms; the branch is weak, prune.
  N65 (mutate, parent N43, round 7): Instead of how a stock's volatility co-moves with its own returns, measure fear sensitivity: how much its trading range  | tried 3, accepted 1, best |IC| 0.0188
      notes: Range sensitivity to absolute index moves joined (IC -0.012 to -0.032, long bp negative in 2020); breadth-based and down-market range shares are sign-unstable.
  N66 (mutate, parent N36, round 7): Instead of how far the range expands per unit of traded value, measure where in the range the traded value settles: volu | tried 3, accepted 0, best |IC| 0.0142
      notes: Where in the range the close and traded value settle (CLV-based money flow) is weak or unstable; close-location measures carry little signal, prune.
  N67 (mutate, parent N21, round 7): Instead of the size of returns on loud days, count the direction of volume expansion: how often volume increases on up d | tried 3, accepted 3, best |IC| 0.0223
      notes: Best node of round 7: all three directional volume-expansion factors joined with stable IC and positive long bp in most years; volume-direction counting is productive.
  N68 (crossover, parent N36, round 7): Combine market depth with liquidity-rank dynamics: stocks whose cross-sectional illiquidity rank (range per unit traded  | tried 3, accepted 1, best |IC| 0.0211
      notes: Only the 120-day slope of the range-per-liquidity rank joined (negative long bp in 2019-2020); rank std and short rank-gap versions are unstable.
  N69 (crossover, parent N21, round 7): Combine loud-day reversal with price-volume co-movement: when a stock's price level tracks its abnormal volume, the pric | tried 3, accepted 1, best |IC| 0.0199
      notes: Abnormal-volume vs relative-return rank correlation joined; price vs abnormal volume is just below threshold and loud-day price position is crowded into TREND_QUALITY60.
  N70 (crossover, parent N36, round 7): Combine market depth with price-level co-movement at a weekly horizon: stocks whose price rises together with weekly ran | tried 3, accepted 0, best |IC| 0.0088
      notes: Weekly price-level vs range or depth correlations are weak or unstable; the weekly horizon kills the depth signal, prune.
  N71 (explore, parent R, round 8): Style exposure: stocks whose relative returns co-move with the large-cap-minus-equal-weight spread (index_ret - mkt_ret) | tried 3, accepted 0, best |IC| 0.0041
      notes: Style-spread exposure (relative return vs index_ret - mkt_ret) and breadth-minus-market correlation are sign-unstable or near zero (|IC| <= 0.009); size-style tilt carries no signal inside CSI 1000, prune.
  N72 (explore, parent R, round 8): Lottery MAX effect (Bali-Cakici-Whitelaw): stocks with extreme recent single-day gains relative to their normal volatili | tried 3, accepted 0, best |IC| 0.0476
      notes: MAX effect is very strong (IC 0.04-0.06) but the raw max idio return is a 0.87 copy of IVOL20, max+min asymmetry is crowded into ROC20 and the vol-scaled tail is short-only; lottery demand is already captured by volatility and momentum families.
  N73 (explore, parent R, round 8): Intraday timing of trading: when the volume-weighted price sits far above the open (morning buying pressure) versus far  | tried 3, accepted 0, best |IC| 0.0317
      notes: Morning drive (vwap vs open) has strong IC but is -0.73 correlated with ROC20 and has no long side; late-minus-early is short-only and vwap range position is weak, so intraday timing lives in the short leg.
  N74 (explore, parent R, round 8): Downside price-limit and crash events: stocks that often hit the down limit, crash by more than 5%, or touch near the up | tried 3, accepted 3, best |IC| 0.0330
      notes: Best node of round 8: limit-down frequency, broken-board frequency and crash frequency all joined; broken-board has the strongest long bp (4-14 bp every year), so extreme-event counting is productive.
  N75 (mutate, parent N43, round 8): Instead of how volatility co-moves with returns, measure intraday excursion asymmetry: how far prices spike above versus | tried 3, accepted 1, best |IC| 0.0290
      notes: Lower-shadow support joined with stable IC (-0.024 to -0.033) though long bp is negative in 2019-2020; semi-range asymmetry is strong but crowded into TREND_QUALITY60 and upper-shadow vs dv rank is weak.
  N76 (mutate, parent N67, round 8): Instead of the direction of volume changes, measure the shape of the volume distribution itself: bursty, right-skewed tr | tried 3, accepted 0, best |IC| 0.0190
      notes: Shape of the dollar-volume distribution (skew, dry-up ratio) is sign-unstable and median/mean was a repeat; volume-distribution shape adds nothing, prune.
  N77 (mutate, parent N36, round 8): Instead of range per unit traded value, measure the resilience of liquidity: how quickly a stock's traded value recovers | tried 3, accepted 0, best |IC| 0.0287
      notes: Liquidity resilience: dv persistence is noise, dv rank drawdown restates DV_LEVEL60 and dv z-score mean is 0.71 with LOUD_IDIO_SHARE40; no independent resilience signal.
  N78 (crossover, parent N43, round 8): Combine return-volatility co-movement with liquidity-rank dynamics: stocks whose returns rise together with their cross- | tried 3, accepted 1, best |IC| 0.0181
      notes: Only lagged return vs 5-day dv-rank change joined (IC 0.013-0.024, long bp positive every year); illiquidity-rank and weekly range-rank correlations are weak.
  N79 (crossover, parent N36, round 8): Combine market depth with liquidity-rank dynamics: the trajectory of a stock's cross-sectional depth rank (liquidity ran | tried 3, accepted 0, best |IC| 0.0107
      notes: Depth-rank trajectory (shift, min, range-dv rank correlation) is sign-unstable in every form; cross-sectional depth rank dynamics are dead, prune.
  N80 (crossover, parent N67, round 8): Combine volume-direction counting with loud-day reversal: relative returns earned on volume-expansion days are attention | tried 3, accepted 0, best |IC| 0.0371
      notes: Relative returns on dv-expansion days are very strong and stable (IC 0.033-0.041, positive long bp every year) but crowded into the full TREND_QUALITY60 family; the loud-down frequency count is weak.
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
  N92 (explore, parent R, round 10): Return seasonality (Heston-Sadka): a stock's relative performance in the same calendar window one year earlier predicts  | tried 3, accepted 0, best |IC| 0.0106
  N93 (explore, parent R, round 10): Overnight versus intraday variance composition: overnight price changes reflect news and informed repricing, while intra | tried 3, accepted 0, best |IC| 0.0142
  N94 (explore, parent R, round 10): Information discreteness (frog-in-the-pan): investors under-react to information that arrives in many small continuous m | tried 3, accepted 0, best |IC| 0.0198
  N95 (mutate, parent N74, round 10): Instead of extreme price events, count extreme liquidity events: days when trading dries up or makes new lows mark negle | tried 3, accepted 1, best |IC| 0.0210
  N96 (mutate, parent N43, round 10): Instead of how volatility co-moves with returns, measure volume-volatility elasticity: whether trading activity responds | tried 3, accepted 0, best |IC| 0.0138
  N97 (mutate, parent N67, round 10): Instead of counting the direction of volume expansion, count the direction of price-range and price-level breaks: whethe | tried 3, accepted 1, best |IC| 0.0188
  N98 (crossover, parent N67, round 10): Count whether gains come with deteriorating or improving market depth: rallies on which the stock's illiquidity rank ris | tried 3, accepted 0, best |IC| 0.0072
  N99 (crossover, parent N43, round 10): The leverage-effect inversion is concentrated on loud days: when gains made on high-volume days are followed by rising v | tried 3, accepted 0, best |IC| 0.0139
  N100 (crossover, parent N74, round 10): Extreme price events mean different things depending on market depth: big moves on thin, illiquid days are transient imp | tried 3, accepted 0, best |IC| 0.0151

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((high - low) / vwap)
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))

== Ledger: 300 candidates: weak 103, accepted 65, unstable 63, crowded 23, correlated 18, short_only 16, unoriginal 4, too_complex 4, empty 3, repeat 1 ==

== Previous round (10) ==
  [N91] COSKEW_MKT120 = -(ts_corr((returns - mkt_ret), (mkt_ret * mkt_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0025, -0.0009, 0.0029]
  [N91] COSKEW_BREADTH120 = -(ts_corr((returns - mkt_ret), abs((mkt_breadth - 0.5)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0014, 0.0017, 0.0008]
  [N91] WEEKLY_COSKEW120 = -(ts_corr(ts_sum((returns - mkt_ret), 5), ts_sum((mkt_ret * mkt_ret), 5), 120))  -> weak (mean |Rank IC| 0.0020 < 0.015); Rank IC [0.004, 0.0001, 0.0019]
  [N92] SEASONAL_RELRET20 = delay(ts_sum((returns - mkt_ret), 20), 222)  -> weak (mean |Rank IC| 0.0106 < 0.015); Rank IC [0.0159, 0.0154, 0.0006]
  [N92] SEASONAL_WINRATE20 = delay(ts_mean((returns > mkt_ret), 20), 222)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0137, 0.0116, -0.0037]
  [N92] SEASONAL_RELRET10_GAP = (delay(ts_sum((returns - mkt_ret), 10), 232) - ts_mean((returns - mkt_ret), 240))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.007, 0.0168, -0.0002]
  [N93] OVERNIGHT_VAR_SHARE60 = (ts_std((log(open) - log(delay(close, 1))), 60) / (ts_std(log((close / open)), 60) + 1e-06))  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [-0.0157, -0.0049, -0.0046]
  [N93] OVERNIGHT_ABS_RATIO120 = (ts_mean(abs((log(open) - log(delay(close, 1)))), 120) / (ts_mean(abs(log((close / open))), 120) + 0.0001))  -> weak (mean |Rank IC| 0.0142 < 0.015); Rank IC [-0.0223, -0.017, -0.0033]
  [N93] RANGE_TO_VOL60 = -((ts_mean(((high - low) / open), 60) / (ts_std(returns, 60) + 1e-06)))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N94] INFO_DISCRETE60 = (sign(ts_sum((returns - mkt_ret), 60)) * (ts_mean((returns < mkt_ret), 60) - ts_mean((returns > mkt_ret), 60)))  -> crowded (family TREND_QUALITY60 already has 4 members (corr 0.53 with TREND_QUALITY60)); Rank IC [-0.0213, -0.0173, -0.0207]; long bp [1.84, -1.94, 1.72]; turnover 0.097
  [N94] INFO_DISCRETE120 = -((sign(delta(close, 120)) * (ts_mean((returns < 0), 120) - ts_mean((returns > 0), 120))))  -> weak (mean |Rank IC| 0.0056 < 0.015); Rank IC [-0.0082, -0.0081, -0.0006]
  [N94] SMALL_MOVE_DRIFT60 = ts_sum(where((abs((returns - mkt_ret)) < 0.02), (returns - mkt_ret), 0), 60)  -> weak (mean |Rank IC| 0.0085 < 0.015); Rank IC [-0.0081, -0.0028, -0.0145]
  [N95] DV_DROUGHT_FREQ120 = ts_mean((dollar_volume < (0.5 * ts_mean(dollar_volume, 60))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0059, -0.01, 0.0135]
  [N95] DV_NEWLOW_FREQ120 = ts_mean((dollar_volume < ts_min(delay(dollar_volume, 1), 20)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0015, -0.0019, 0.0142]
  [N95] VOL_BLOWOUT_FREQ120 = -(ts_mean((volume > (3 * ts_mean(volume, 60))), 120))  -> accepted; Rank IC [0.025, 0.023, 0.015]; long bp [5.67, 3.42, 1.02]; turnover 0.004
  [N96] ABSRET_ABDV_CORR60 = ts_corr(abs((returns - mkt_ret)), (dollar_volume / (ts_mean(dollar_volume, 20) + 1)), 60)  -> weak (mean |Rank IC| 0.0047 < 0.015); Rank IC [-0.0066, -0.0034, -0.004]
  [N96] ABSRET_DVRANK_CORR120 = ts_corr(rank(abs(returns)), rank(dollar_volume), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0013, -0.0046, 0.0078]
  [N96] GAIN_LOSS_VOLRESP_GAP60 = -((ts_corr(max((returns - mkt_ret), 0), (dollar_volume / (ts_mean(dollar_volume, 20) + 1)), 60) - ts_corr(max((mkt_ret - returns), 0), (dollar_volume / (ts_mean(dollar_volume, 20) + 1)), 60)))  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [0.0243, 0.0059, 0.0112]
  [N97] UP_RANGE_EXPAND_GAP60 = -((ts_mean(((returns > mkt_ret) * ((high / low) > delay((high / low), 1))), 60) - ts_mean(((returns < mkt_ret) * ((high / low) > delay((high / low), 1))), 60)))  -> accepted; Rank IC [0.0218, 0.0146, 0.02]; long bp [2.84, -0.27, 1.16]; turnover 0.019
  [N97] ABSORPTION_FREQ60 = ts_mean(((dollar_volume > delay(dollar_volume, 1)) * ((high / low) < delay((high / low), 1))), 60)  -> weak (mean |Rank IC| 0.0012 < 0.015); Rank IC [0.0018, 0.0009, 0.0009]
  [N97] BREAKOUT_BREAKDOWN_GAP120 = (ts_mean((high > ts_max(delay(high, 1), 20)), 120) - ts_mean((low < ts_min(delay(low, 1), 20)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0031, 0.0096, -0.0089]
  [N98] RELRET_ILLIQCHG_SIGN_CORR120 = -(ts_corr(sign((returns - mkt_ret)), sign(delta((rank((high / low)) - rank(dollar_volume)), 1)), 120))  -> weak (mean |Rank IC| 0.0069 < 0.015); Rank IC [0.0101, 0.0067, 0.004]
  [N98] UPDAY_ILLIQ_GAP60 = -((ts_mean(where((returns > mkt_ret), (rank(abs(returns)) - rank(dollar_volume)), 0), 60) - ts_mean(where((returns < mkt_ret), (rank(abs(returns)) - rank(dollar_volume)), 0), 60)))  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [0.0082, 0.0015, 0.012]
  [N98] THIN_RALLY_FREQ60 = -(ts_mean((((returns > mkt_ret) * (rank(dollar_volume) < ts_mean(rank(dollar_volume), 20))) * (rank((high / low)) > 0.6)), 60))  -> empty (constant or mostly missing on the training period)
  [N99] LOUD_LAGRET_ABSRET_CORR60 = -(ts_corr(where((delay(dollar_volume, 1) > delay(ts_mean(dollar_volume, 20), 1)), delay(returns, 1), 0), abs(returns), 60))  -> weak (mean |Rank IC| 0.0131 < 0.015); Rank IC [0.0182, 0.0149, 0.0063]
  [N99] QUIET_RET_RANGE_CORR60 = -(ts_corr(where((dollar_volume < ts_median(dollar_volume, 20)), returns, 0), ((high - low) / open), 60))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N99] WEEKLY_LOUDRET_VOL_CORR120 = -(ts_corr(ts_sum((returns * (dollar_volume > ts_mean(dollar_volume, 20))), 5), ts_std(returns, 5), 120))  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [0.0189, 0.0058, 0.0171]
  [N100] BIGMOVE_DVRANK120 = (ts_sum(where((abs(returns) > 0.05), rank(dollar_volume), 0), 120) / (ts_sum((abs(returns) > 0.05), 120) + 1))  -> correlated (rank correlation -0.80 with DV_LEVEL60); Rank IC [-0.0172, -0.0123, -0.0157]; long bp [3.97, 2.03, -0.04]; turnover 0.001
  [N100] THIN_SURGE_FREQ120 = -(ts_mean(((returns > 0.05) * (rank(dollar_volume) < ts_mean(rank(dollar_volume), 60))), 120))  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC [0.0133, 0.0121, 0.0099]
  [N100] SPIKE_FADE_DEPTH120 = -(ts_mean((((high > (delay(close, 1) * 1.06)) * (close < (high * 0.97))) * (rank(dollar_volume) > 0.5)), 120))  -> empty (constant or mostly missing on the training period)

== Your task (round 11) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N74: Downside price-limit and crash events: stocks that often hit the down limit, crash by more than 5%, or touch near the up limit but fail to c | factors: ['-(ts_mean(limit_down, 120))', '-(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60))', '-(ts_mean((returns < -0.05), 60))']
   - 1 x mutate N43: Return-volatility co-movement (leverage effect): in normal stocks volatility rises when prices fall, but in speculative stocks volatility ri | factors: ['-(ts_corr(returns, ((high - low) / vwap), 60))', '-(ts_corr(delay(returns, 1), ((high - low) / vwap), 60))', '-(ts_corr(ts_sum(returns, 5), ts_std(returns, 5), 120))']
   - 1 x mutate N67: Instead of the size of returns on loud days, count the direction of volume expansion: how often volume increases on up days versus down days | factors: ['(ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60))', '-(ts_corr(sign((returns - mkt_ret)), sign(delta(dollar_volume, 1)), 120))', 'ts_mean(((returns > mkt_ret) * (dollar_volume < ts_median(dollar_volume, 20))), 60)']
   - 1 x crossover N74 x N67: [Downside price-limit and crash events: stocks that often hit the down limit, crash by more] x [Instead of the size of returns on loud days, count the direction of volume expansion: how ]
   - 1 x crossover N43 x N21: [Return-volatility co-movement (leverage effect): in normal stocks volatility rises when pr] x [Returns made on high-volume days are attention-driven and reverse, while returns made on q]
   - 1 x crossover N67 x N21: [Instead of the size of returns on loud days, count the direction of volume expansion: how ] x [Returns made on high-volume days are attention-driven and reverse, while returns made on q]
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
