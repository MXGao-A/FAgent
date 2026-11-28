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

== Library: 83 factors in 41 families (family size, representative, stats) ==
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
  [4 FULL] LAGRET_RANGE_CORR60 = -(ts_corr(delay(returns, 1), ((high - low) / vwap), 60)) | Rank IC [0.0224, 0.0247, 0.0156] | long bp [4.85, 5.07, 3.29] | turnover 0.024
        also: VOL_CHASE60, LAGRET_DVSTD_CORR60, LAGRET_DVRANK_CHG_CORR60
  [3] DV_LOGSTD60 = -(ts_std(log((dollar_volume + 1)), 60)) | Rank IC [0.0324, 0.0353, 0.0138] | long bp [5.38, 7.46, 0.77] | turnover 0.005
        also: RANGE_PER_DV_SLOPE60, DV_RANK_STD60
  [3] DV_RANK_SLOPE120 = -(ts_slope(rank(dollar_volume), 120)) | Rank IC [0.0168, 0.0195, 0.023] | long bp [0.8, -0.85, 2.08] | turnover 0.007
        also: ILLIQ_RANK_SLOPE120, QUIET_RANK_UPDAY_FREQ60
  [3] LIMITUP_FREQ120 = -(ts_mean(limit_up, 120)) | Rank IC [0.0396, 0.0328, 0.0228] | long bp [5.01, 3.53, 8.89] | turnover 0.005
        also: AGE_PER_LIMITUP240, LOUD_SURGE_FREQ120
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
  [2] UPVOL_DAY_FREQ_GAP60 = (ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60)) | Rank IC [-0.0235, -0.0225, -0.021] | long bp [2.94, 1.63, 1.64] | turnover 0.013
        also: UPDAY_RANKGAIN_GAP60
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
  N51 (explore, parent R, round 6): Price-limit events are the purest retail-attention markers in A-shares: stocks that often hit the up limit attract specu | tried 3, accepted 1, best |IC| 0.0340
      notes: Limit-up frequency over 120 days joined with the strongest stats of the round (IC 0.023-0.040, long bp positive every year); the combined up+down touch count is a 0.87 copy and the recency ratio is crowded into the volatility family, so the limit theme is now covered by one factor.
  N52 (explore, parent R, round 6): Anchoring on the 52-week high: investors under-react to news for stocks near their yearly high and over-sell stocks far  | tried 3, accepted 0, best |IC| 0.0109
      notes: 52-week-high anchoring (proximity, range position, high age) is sign-unstable with |IC| < 0.016; the anchoring effect does not exist in CSI 1000, so prune this branch.
  N53 (explore, parent R, round 6): Betting against beta: constrained and lottery-seeking investors overpay for high-beta, market-synchronous stocks, so low | tried 3, accepted 1, best |IC| 0.0341
      notes: Low-beta works only through correlation: weekly market correlation at 120 days joined (long bp positive every year), daily 60-day correlation is strong but crowded into the volatility family, and covariance-based index beta is noise.
  N54 (explore, parent R, round 6): Intermediate-horizon price history (months 2-12) and deviation from the long-term log-price trend capture slow over- or  | tried 3, accepted 0, best |IC| 0.0297
      notes: 12-1 momentum and mean return rank are weak; the deviation from the 240-day log trend is strong (IC ~0.03) but crowded into TREND_QUALITY60, so long-horizon price history only restates trend quality.
  N55 (mutate, parent N43, round 6): Instead of how volatility co-moves with returns, measure how persistent volatility shocks are: stocks whose turbulence c | tried 3, accepted 2, best |IC| 0.0179
      notes: Volatility persistence is productive at the daily horizon: |return| and range autocorrelation both joined, though IC fades in 2021; the weekly-std version is weak.
  N56 (mutate, parent N36, round 6): Instead of range per unit of traded value, measure transient execution cost from price-path shape: how far the close str | tried 3, accepted 0, best |IC| 0.0278
      notes: Price-path execution cost proxies are sign-unstable except the median |close/vwap - 1|, which has strong IC but no long side; transient cost lives in the short leg.
  N57 (mutate, parent N21, round 6): Instead of conditioning returns on the stock's own volume distribution, condition on cross-sectional attention and its a | tried 3, accepted 0, best |IC| 0.0333
      notes: Cross-sectional attention conditioning failed: the rank-gated version was empty, the dv-scaled relative return is a 0.95 copy of ROC20, and post-spike drift is unstable.
  N58 (crossover, parent N36, round 6): Combine market depth with price-volume co-movement in changes rather than levels: stocks whose returns and range expansi | tried 3, accepted 0, best |IC| 0.0199
      notes: Return vs dv-change correlation has a decent stable IC but is crowded into TREND_QUALITY60; change-on-change and ts_rank versions are weak, so working in changes adds little.
  N59 (crossover, parent N43, round 6): Combine return-volatility co-movement with volume: stocks whose returns co-move with the instability of their own tradin | tried 3, accepted 1, best |IC| 0.0164
      notes: Only the lagged return vs short-window dv-instability correlation joined, with thin long bp; weekly and rank-change variants are weak or crowded into SKEW60.
  N60 (crossover, parent N21, round 6): Combine loud-day reversal with market depth: price movement that occurs on high-volume or low-depth days is transient at | tried 3, accepted 0, best |IC| 0.0298
      notes: Loud-day range share and loud-day efficiency are strong but are 0.76-0.93 copies of existing loud-day factors, and thin-day returns are weak; loud-day reversal is saturated.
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
  N82 (explore, parent R, round 9): Crisis resilience: stocks that hold up on market-stress days (low breadth, sharp index falls) have committed holders and | tried 3, accepted 0, best |IC| 0.0087
  N83 (explore, parent R, round 9): Volatility term structure: a stock whose recent volatility is far above its own long-run level is in a temporary specula | tried 3, accepted 0, best |IC| 0.0318
  N84 (explore, parent R, round 9): Gap fade versus gap follow-through: when overnight gaps are systematically reversed during the day, overnight demand com | tried 3, accepted 0, best |IC| 0.0065
  N85 (mutate, parent N74, round 9): Instead of counting close-to-close extreme events, measure how a stock recovers from its drawdowns: the time and distanc | tried 3, accepted 1, best |IC| 0.0265
  N86 (mutate, parent N43, round 9): Instead of how a stock's volatility co-moves with its own returns, measure flow beta: how strongly its trading activity  | tried 3, accepted 0, best |IC| 0.0114
  N87 (mutate, parent N67, round 9): Instead of counting the direction of volume changes, count streaks in price direction: stocks whose relative returns com | tried 3, accepted 0, best |IC| 0.0034
  N88 (crossover, parent N67, round 9): Count the direction of liquidity-rank changes: stocks that climb the pool's liquidity ranking mainly on up days attract  | tried 3, accepted 2, best |IC| 0.0233
  N89 (crossover, parent N74, round 9): Extreme price events are interpreted differently depending on trading volume: big gains on loud days are attention spike | tried 3, accepted 2, best |IC| 0.0326
  N90 (crossover, parent N43, round 9): Return-attention co-movement: in speculative stocks yesterday's gain raises today's share of the pool's trading and vola | tried 3, accepted 0, best |IC| 0.0157

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((high - low) / vwap)
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))

== Ledger: 270 candidates: weak 89, accepted 63, unstable 55, crowded 22, correlated 17, short_only 16, too_complex 4, unoriginal 2, empty 1, repeat 1 ==

== Previous round (9) ==
  [N81] VARIANCE_RATIO5_60 = -((ts_std(ts_sum(returns, 5), 60) / ((ts_std(returns, 60) * 2.236) + 1e-06)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0044, -0.0004, 0.003]
  [N81] VARIANCE_RATIO20_120 = -((ts_std(ts_sum(returns, 20), 120) / ((ts_std(returns, 120) * 4.472) + 1e-06)))  -> weak (mean |Rank IC| 0.0042 < 0.015); Rank IC [0.0018, 0.0026, 0.0081]
  [N81] RELRET_AUTOCORR60 = -(ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 60))  -> accepted; Rank IC [0.0218, 0.0119, 0.013]; long bp [3.1, 0.04, 1.28]; turnover 0.026
  [N82] PANIC_DAY_RELRET120 = ts_mean(where((mkt_breadth < 0.25), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0007, 0.0088, 0.0029]
  [N82] STRESS_WINRATE120 = (ts_sum(((index_ret < -0.01) * (returns > mkt_ret)), 120) / (ts_sum((index_ret < -0.01), 120) + 1))  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [0.0069, 0.0122, 0.0069]
  [N82] UPDOWN_BREADTH_GAP120 = (ts_mean(where((mkt_breadth < 0.3), (returns - mkt_ret), 0), 120) - ts_mean(where((mkt_breadth > 0.7), (returns - mkt_ret), 0), 120))  -> weak (mean |Rank IC| 0.0049 < 0.015); Rank IC [0.003, 0.0093, 0.0025]
  [N83] VOL_TERM10_120 = -((ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06)))  -> short_only (top-quintile excess {'v2019': -0.16, 'v2020': -1.05, 'v2021': -0.39} bp/day: no long-side signal); Rank IC [0.0292, 0.0272, 0.0249]; long bp [-0.16, -1.05, -0.39]; turnover 0.077
  [N83] RANGE_TERM20_240 = -((ts_mean(log((high / low)), 20) / (ts_mean(log((high / low)), 240) + 1e-06)))  -> short_only (top-quintile excess {'v2019': 0.21, 'v2020': -3.97, 'v2021': 0.83} bp/day: no long-side signal); Rank IC [0.0361, 0.0263, 0.033]; long bp [0.21, -3.97, 0.83]; turnover 0.009
  [N83] VOL_TERM_SLOPE60 = -(ts_slope((ts_std(returns, 20) / (ts_std(returns, 120) + 1e-06)), 60))  -> weak (mean |Rank IC| 0.0069 < 0.015); Rank IC [0.01, 0.0002, 0.0104]
  [N84] GAP_INTRADAY_CORR60 = ts_corr((log(open) - log(delay(close, 1))), log((close / open)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0106, 0.002, -0.0002]
  [N84] GAPUP_FILL_FREQ120 = -((ts_sum(((open > (delay(close, 1) * 1.01)) * (low < delay(close, 1))), 120) / (ts_sum((open > (delay(close, 1) * 1.01)), 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0031, -0.0003, 0.0127]
  [N84] GAPDOWN_RECOVERY120 = (ts_sum(((open < (delay(close, 1) * 0.99)) * (close > open)), 120) / (ts_sum((open < (delay(close, 1) * 0.99)), 120) + 1))  -> weak (mean |Rank IC| 0.0065 < 0.015); Rank IC [-0.0044, -0.0023, -0.0129]
  [N85] WORST_DAY_AGE120 = ts_argmin(returns, 120)  -> weak (mean |Rank IC| 0.0076 < 0.015); Rank IC [-0.0001, -0.0094, -0.0132]
  [N85] INTRADAY_REBOUND_FREQ60 = ts_mean(((low < (delay(close, 1) * 0.96)) * (close > ((high + low) / 2))), 60)  -> accepted; Rank IC [-0.0287, -0.0265, -0.0242]; long bp [0.43, 3.45, 0.38]; turnover 0.009
  [N85] DRAWDOWN_RECOVERY60 = (((close - ts_min(low, 60)) / ((ts_max(high, 60) - ts_min(low, 60)) + (0.001 * close))) - ts_rank(returns, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0145, 0.0062, -0.0119]
  [N86] DVRANK_MKT_CORR60 = -(ts_corr(delta(rank(dollar_volume), 1), mkt_ret, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0065, -0.0004, 0.0025]
  [N86] DVRANK_BREADTH_CORR120 = -(ts_corr(rank(dollar_volume), mkt_breadth, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0111, -0.0081, 0.0138]
  [N86] UPMKT_DVRANK_GAP60 = -(((ts_mean(where((mkt_ret > 0.01), rank(dollar_volume), 0), 60) / (ts_mean((mkt_ret > 0.01), 60) + 0.01)) - ts_mean(rank(dollar_volume), 60)))  -> weak (mean |Rank IC| 0.0114 < 0.015); Rank IC [-0.0192, -0.0111, -0.0038]
  [N87] RELRET_SIGN_PERSIST60 = -(ts_mean((((returns - mkt_ret) * delay((returns - mkt_ret), 1)) > 0), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0065, -0.0001, -0.0033]
  [N87] INTRADAY_SIGN_PERSIST60 = -(ts_mean((((close - open) * delay((close - open), 1)) > 0), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0018, -0.0014, 0.0097]
  [N87] WEEKLY_SIGN_PERSIST120 = -(ts_mean(((ts_sum((returns - mkt_ret), 5) * delay(ts_sum((returns - mkt_ret), 5), 5)) > 0), 120))  -> weak (mean |Rank IC| 0.0034 < 0.015); Rank IC [0.0043, 0.0051, 0.0007]
  [N88] UPDAY_RANKGAIN_GAP60 = -((ts_mean(((returns > mkt_ret) * (delta(rank(dollar_volume), 1) > 0)), 60) - ts_mean(((returns < mkt_ret) * (delta(rank(dollar_volume), 1) > 0)), 60)))  -> accepted; Rank IC [0.0258, 0.0202, 0.024]; long bp [2.59, 1.61, 1.17]; turnover 0.015
  [N88] RANKGAIN_RELRET_SIGN_CORR120 = -(ts_corr(sign((returns - mkt_ret)), sign(delta(rank(dollar_volume), 5)), 120))  -> weak (mean |Rank IC| 0.0133 < 0.015); Rank IC [0.0159, 0.0143, 0.0098]
  [N88] QUIET_RANK_UPDAY_FREQ60 = ts_mean(((returns > mkt_ret) * (rank(dollar_volume) < ts_mean(rank(dollar_volume), 60))), 60)  -> accepted; Rank IC [0.0216, 0.0216, 0.0263]; long bp [2.5, 0.76, 3.93]; turnover 0.009
  [N89] LOUD_SURGE_FREQ120 = -(ts_mean(((returns > 0.05) * (dollar_volume > (2 * ts_mean(dollar_volume, 20)))), 120))  -> accepted; Rank IC [0.0391, 0.0309, 0.0279]; long bp [4.34, 1.75, 2.27]; turnover 0.006
  [N89] LOUD_CRASH_FREQ120 = -(ts_mean(((returns < -0.05) * (dollar_volume > ts_mean(dollar_volume, 20))), 120))  -> accepted; Rank IC [0.0233, 0.0248, 0.026]; long bp [-0.01, 2.42, 1.45]; turnover 0.004
  [N89] QUIET_BIGMOVE_SHARE120 = (ts_sum(((abs(returns) > 0.04) * (dollar_volume < ts_median(dollar_volume, 20))), 120) / (ts_sum((abs(returns) > 0.04), 120) + 1))  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [-0.0084, -0.0074, -0.0138]
  [N90] LAGRELRET_DVRANK_CORR60 = -(ts_corr(delay((returns - mkt_ret), 1), rank(dollar_volume), 60))  -> crowded (family LAGRET_RANGE_CORR60 already has 4 members (corr 0.57 with VOL_CHASE60)); Rank IC [0.0214, 0.0112, 0.0145]; long bp [4.11, 0.95, 1.89]; turnover 0.037
  [N90] LAGRET_RANGERANK_CHG_CORR60 = -(ts_corr(delay(returns, 1), delta(rank(log((high / low))), 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0016, 0.008, -0.0034]
  [N90] RELRET_ABSRANK_LEAD_CORR120 = -(ts_corr(delay(ts_sum((returns - mkt_ret), 5), 5), ts_mean(rank(abs(returns)), 5), 120))  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [0.0139, 0.0202, 0.0025]

== Your task (round 10) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N74: Downside price-limit and crash events: stocks that often hit the down limit, crash by more than 5%, or touch near the up limit but fail to c | factors: ['-(ts_mean(limit_down, 120))', '-(ts_mean(((high > (delay(close, 1) * 1.09)) * (limit_up < 1)), 60))', '-(ts_mean((returns < -0.05), 60))']
   - 1 x mutate N43: Return-volatility co-movement (leverage effect): in normal stocks volatility rises when prices fall, but in speculative stocks volatility ri | factors: ['-(ts_corr(returns, ((high - low) / vwap), 60))', '-(ts_corr(delay(returns, 1), ((high - low) / vwap), 60))', '-(ts_corr(ts_sum(returns, 5), ts_std(returns, 5), 120))']
   - 1 x mutate N67: Instead of the size of returns on loud days, count the direction of volume expansion: how often volume increases on up days versus down days | factors: ['(ts_mean(((returns > 0) * (dollar_volume > delay(dollar_volume, 1))), 60) - ts_mean(((returns < 0) * (dollar_volume > delay(dollar_volume, 1))), 60))', '-(ts_corr(sign((returns - mkt_ret)), sign(delta(dollar_volume, 1)), 120))', 'ts_mean(((returns > mkt_ret) * (dollar_volume < ts_median(dollar_volume, 20))), 60)']
   - 1 x crossover N67 x N36: [Instead of the size of returns on loud days, count the direction of volume expansion: how ] x [Instead of price-level and volume co-movement, measure market depth: how much the trading ]
   - 1 x crossover N43 x N21: [Return-volatility co-movement (leverage effect): in normal stocks volatility rises when pr] x [Returns made on high-volume days are attention-driven and reverse, while returns made on q]
   - 1 x crossover N74 x N36: [Downside price-limit and crash events: stocks that often hit the down limit, crash by more] x [Instead of price-level and volume co-movement, measure market depth: how much the trading ]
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
