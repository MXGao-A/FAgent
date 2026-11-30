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
  * it adds information beyond what the model already has: its daily rank is regressed on the principal components of
    the 158 standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position,
    price-volume correlations over 5-60 days) and on every factor already in the library; the residual's Rank IC
    ("residual IC") must have the factor's sign in Y1, Y2 and Y3 and average >= 0.005.
  Candidates that pass join strongest residual first, each one entering the regression before the next is tested.
  Most formulas that look good on their own fail here because the standard features already contain them: aim for
  information those features do not represent (other time scales, event flags, market-relative behaviour, interactions).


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

== Library: 34 factors in 22 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [2] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] INTRA_MINUS_OVERNIGHT60 = (ts_mean(log((close / open)), 60) - ts_mean(log((open / delay(close, 1))), 60)) | Rank IC [-0.0334, -0.0214, -0.0248] | long bp [3.67, 2.48, 4.21] | turnover 0.016 | residual IC [-0.0158, -0.014, -0.005]
  [1] IDIO_SHARE60 = (ts_std((returns - mkt_ret), 60) / (ts_std(returns, 60) + 1e-12)) | Rank IC [-0.0431, -0.0251, -0.0232] | long bp [6.63, 2.5, 7.67] | turnover 0.014 | residual IC [-0.0099, -0.0064, -0.0097]
  [1] LIMITUP_FREQ60 = ts_sum(limit_up, 60) | Rank IC [-0.0407, -0.0355, -0.0243] | long bp [nan, 17.2, nan] | turnover 0.012 | residual IC [-0.0119, -0.0087, -0.0002]
  [1] UP_VOL_SHARE40 = (ts_sum(where((returns > 0), volume, 0), 40) / (ts_sum(volume, 40) + 1e-12)) | Rank IC [-0.0243, -0.0155, -0.0242] | long bp [2.61, -0.32, 0.71] | turnover 0.036 | residual IC [-0.0052, -0.0055, -0.0052]
  [1] SPIKE_REJECT60 = ts_mean(where(((high / delay(close, 1)) > 1.06), ((high - close) / ((high - low) + 1e-12)), 0), 60) | Rank IC [-0.0385, -0.0355, -0.0328] | long bp [2.69, 1.43, 2.79] | turnover 0.008 | residual IC [-0.0093, -0.0089, -0.0034]
  [1] YOUNG_VOL_INTERACT = (rank(ts_std(returns, 20)) * (1 - rank(log((age + 1))))) | Rank IC [-0.0398, -0.036, -0.0409] | long bp [-0.02, -0.02, 1.71] | turnover 0.02 | residual IC [-0.0045, -0.0049, -0.0079]
  [1] VWAP_CLOSE_GAP_STD60 = ts_std(((close / vwap) - 1), 60) | Rank IC [-0.0363, -0.0383, -0.0332] | long bp [0.86, 2.1, 1.54] | turnover 0.003 | residual IC [-0.0057, -0.0124, -0.0018]
  [1] WEEKLY_SEASON5 = (((((delay(returns, 3) + delay(returns, 8)) + delay(returns, 13)) + delay(returns, 18)) + delay(returns, 23)) / 5) | Rank IC [-0.0214, -0.012, -0.0218] | long bp [3.52, -1.22, 2.78] | turnover 1.021 | residual IC [-0.0119, -0.0039, -0.0052]
  [1] IDIO_CUM_ZSCORE20_120 = ts_zscore(ts_sum((returns - mkt_ret), 20), 120) | Rank IC [-0.0483, -0.028, -0.0226] | long bp [4.45, -0.46, -1.92] | turnover 0.064 | residual IC [-0.0075, -0.0136, -0.0029]
  [1] LOUD_MINUS_QUIET_RET60 = (ts_mean(where((volume > ts_mean(volume, 20)), returns, 0), 60) - ts_mean(where((volume < ts_mean(volume, 20)), returns, 0), 60)) | Rank IC [-0.0305, -0.0247, -0.0273] | long bp [2.33, 0.88, 1.72] | turnover 0.015 | residual IC [-0.0065, -0.0066, -0.0022]
  [1] POST_LIMITUP_VOLJUMP120 = ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120) | Rank IC [-0.036, -0.0316, -0.0208] | long bp [5.12, 3.73, 9.36] | turnover 0.006 | residual IC [-0.0085, -0.0068, -0.0031]
  [1] GAPDOWN_FREQ120 = ts_mean((open < (0.97 * delay(close, 1))), 120) | Rank IC [-0.0296, -0.033, -0.0214] | long bp [1.17, 2.73, 0.51] | turnover 0.006 | residual IC [-0.0057, -0.0126, -0.0008]
  [1] RANKVOL_RANKRET_CORR60 = ts_corr(rank(returns), rank((volume / ts_mean(volume, 20))), 60) | Rank IC [-0.0265, -0.0139, -0.0179] | long bp [2.55, 0.0, 1.18] | turnover 0.026 | residual IC [-0.0134, -0.004, -0.0027]
  [1] TREND_ACCEL240 = (log((close / delay(close, 60))) - (log((delay(close, 60) / delay(close, 240))) / 3)) | Rank IC [-0.0302, -0.0213, -0.0253] | long bp [3.17, 0.79, 2.17] | turnover 0.026 | residual IC [-0.0052, -0.0082, -0.0066]

== Hypothesis tree (most recent 40 nodes) ==
  N111 (explore, parent R, round 12): Medium-to-long horizon (12-minus-1 month) momentum, a time scale beyond Alpha158's 60-day windows, captures slow diffusi | tried 3, accepted 0, best |IC| 0.0084
      notes: 12-minus-1 month momentum is weak (raw IC <= 0.015) and its idiosyncratic and Sharpe-scaled versions flip sign in 2021; slow momentum carries no stable information in CSI 1000.
  N112 (explore, parent R, round 12): Whether a stock's trading activity is driven by market-wide moves or by its own news (the correlation of its traded valu | tried 3, accepted 0, best |IC| 0.0138
      notes: Correlations of traded value with |mkt_ret|, breadth and |idio return| are weak or flip sign (2021 decays to ~0); market- vs news-driven attention is not usable.
  N113 (explore, parent R, round 12): The day AFTER an abnormal-volume news day reveals whether the market under- or over-reacted: post-news drift in the same | tried 3, accepted 0, best |IC| 0.0067
      notes: Post-spike drift and follow-through are weak (<0.007), and the signed spike-day frequency has raw IC -0.02 with positive long bp but residual below 0.005; abnormal-volume day aftermath is spanned.
  N114 (explore, parent R, round 12): Anchoring to the 52-week high and low makes investors under-react near the annual high and over-sell far from it; the an | tried 3, accepted 0, best |IC| 0.0240
      notes: 52-week high proximity and days since the annual high flip sign, while distance from the annual low is short_only with negative 2020 long bp; annual anchoring adds nothing on the long side.
  N115 (mutate, parent N44, round 12): Instead of the size of idiosyncratic overshoot, the frequency with which a stock beats the market over a year (hit rate) | tried 3, accepted 0, best |IC| 0.0053
      notes: Annual outperformance hit rate is unstable, and its 20/250 shift and hit-minus-magnitude have raw IC 0.02-0.03 but residuals near zero; hit-rate information is spanned by momentum features.
  N116 (mutate, parent N1, round 12): Instead of closes at the price limit, large intraday swings that do not reach the limit (intraday crashes from the high  | tried 3, accepted 0, best |IC| 0.0017
      notes: Intraday crash, V-recovery and dip-tail frequencies all have raw IC ~0.03 but residuals near zero with mixed signs; large non-limit intraday swings are spanned by RANGE and volatility features.
  N117 (mutate, parent N70, round 12): Instead of volume on limit days, the shape of a stock's volume distribution over half a year (skew, upper tail and floor | tried 3, accepted 0, best |IC| 0.0034
      notes: Volume skew is unstable and the volume tail and floor ratios have raw IC ~0.02 with good long bp but residuals flip sign; the shape of the volume distribution is spanned by volume ratios.
  N118 (crossover, parent N44, round 12): Market-relative (cross-sectionally ranked) overnight and intraday returns, and the gap between them, isolate idiosyncrat | tried 3, accepted 0, best |IC| 0.0061
      notes: Cross-sectionally ranked overnight returns have raw IC ~0.02 and good long bp but residual flips sign in 2021, and the ranked intraday-overnight gap is redundant with INTRA_MINUS_OVERNIGHT60.
  N119 (crossover, parent N2, round 12): How a stock's overnight and intraday returns respond to the previous day's market move measures delayed price adjustment | tried 3, accepted 0, best |IC| 0.0140
      notes: Overnight and intraday responses to the lagged market or breadth are weak (<= 0.014) and decay toward 2021; delayed price adjustment to market moves is not usable.
  N120 (crossover, parent N1, round 12): Price-limit outcomes combined with the overnight gap reveal whether overnight news was confirmed in the session: big gap | tried 3, accepted 0, best |IC| 0.0023
      notes: Gap-up failures, limit-ups from down opens and lifted gap-downs have raw IC -0.017 to -0.033 but residuals near zero and mostly undefined long bp; limit x gap events are spanned by LIMITUP_FREQ60 and GAPDOWN_FREQ120.
  N121 (explore, parent R, round 13): How erratic a stock's daily cross-sectional standing is (frequency in the extreme tails of the daily return ranking, and | tried 3, accepted 0, best |IC| 0.0355
      notes: Ranked-return dispersion was a repeat, and tail frequency/balance (|IC| ~0.016) are short_only with 2020 long bp -3.37; erratic cross-sectional standing only identifies losers.
  N122 (explore, parent R, round 13): Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with relative gains or losses, and  | tried 3, accepted 1, best |IC| 0.0227
      notes: RANKVOL_RANKRET_CORR60 was accepted (residual IC -0.013/-0.004/-0.003, weak in 2020-2021), lagged volume vs idio return is weak and ranked dollar-volume dispersion was a repeat; ranked contemporaneous volume-return coupling is the only working piece.
  N123 (explore, parent R, round 13): Long-horizon market beta and recent shifts in market co-movement (beta and correlation now versus over a year) capture t | tried 3, accepted 0, best |IC| 0.0090
      notes: Annual beta and beta shift are weak (<0.01); correlation drop 20 vs 250 has strong raw IC 0.02-0.04 with good long bp but zero residual; long-horizon co-movement is spanned by Alpha158 correlations and IDIO_SHARE60.
  N124 (explore, parent R, round 13): The direction of intraday probing (how far price explores above the open relative to below it) and whether wide-range da | tried 3, accepted 0, best |IC| 0.0146
      notes: Up-probe share is just below threshold (0.0146), range-direction correlation is redundant and low-hold frequency is empty; intraday probing direction adds nothing.
  N125 (mutate, parent N44, round 13): Instead of the size of idiosyncratic overshoot, the serial memory of returns (daily and weekly autocorrelation, variance | tried 3, accepted 0, best |IC| 0.0187
      notes: Variance ratio and weekly autocorrelation are weak (~0.01) and idio autocorrelation was a repeat; serial return memory carries no new information.
  N126 (mutate, parent N1, round 13): Instead of closes at the price limit, lottery-like extreme returns below the limit (top-percentile days in the cross-sec | tried 3, accepted 0, best |IC| 0.0163
      notes: Max-return-over-vol is short_only (2020 long bp -5) and max-min asymmetry is redundant; the non-limit top-5% flag came out empty; lottery-like extremes only identify losers.
  N127 (mutate, parent N70, round 13): Instead of volume around limit days, the elasticity between volume and price range (how much the price moves per unit of | tried 3, accepted 0, best |IC| 0.0159
      notes: Volume-range and volume-close-position correlations are just below threshold (0.0138) and range per volume surprise is short_only; volume-range elasticity is weak.
  N128 (crossover, parent N44, round 13): Idiosyncratic returns earned on quiet (below-normal volume) days, scaled by idiosyncratic risk, isolate slow information | tried 3, accepted 0, best |IC| 0.0110
      notes: Quiet-day idio sums and z-scores are weak (~0.01) and the quiet-minus-loud idio gap has raw IC 0.02 but mixed-sign residual; quiet-day information is spanned by LOUD_MINUS_QUIET_RET60.
  N129 (crossover, parent N1, round 13): The overnight and intraday returns on the day after a price-limit close show whether the constrained demand or supply sp | tried 3, accepted 0, best |IC| 0.0203
      notes: Post-limit-up overnight return is short_only, post-limit-up intraday return is unstable, and post-limit-down overnight is redundant with 2021 residual flip; next-day limit aftermath is spanned.
  N130 (crossover, parent N44, round 13): The share of trading volume and idiosyncratic return concentrated on extreme idiosyncratic days or limit-up days shows w | tried 3, accepted 0, best |IC| 0.0147
      notes: Volume share on extreme idio days and idio share on limit-up days are redundant (residual ~0) and scaled post-limit idio return is just below threshold; concentration on extreme days is saturated by LIMITUP_FREQ60 and IDIO factors.
  N131 (explore, parent R, round 14): Trend quality over half a year to a year (Kaufman efficiency ratio: net move divided by the total path length) separates | tried 3, accepted 0, best |IC| 0.0117
      notes: Kaufman efficiency ratios at 20-250 days are weak (|IC| 0.007-0.012) and the signed version fades in 2020; trend quality over long windows carries no stable information.
  N132 (explore, parent R, round 14): The absolute liquidity level of a stock (its average traded value, a size and attention proxy) and liquidity relative to | tried 3, accepted 0, best |IC| 0.0211
      notes: Liquidity level rank has raw IC -0.02 and liquidity-minus-vol +0.02 but residuals are ~0, and the 20/250 median dollar-volume shift is short_only (2020 long bp -4.2); liquidity level is spanned by Alpha158 volume and volatility.
  N133 (explore, parent R, round 14): Persistent end-of-day pressure, measured by where the close sits relative to the day's VWAP over several weeks, reveals  | tried 3, accepted 0, best |IC| 0.0182
      notes: Close-vs-VWAP mean was a repeat, its sign frequency flips sign and the 5/60 shift is weak (0.013); persistent end-of-day pressure adds nothing beyond VWAP_CLOSE_GAP_STD60.
  N134 (explore, parent R, round 14): The decomposition of risk into intraday noise versus close-to-close movement (range-based volatility relative to return  | tried 3, accepted 0, best |IC| 0.0110
      notes: Range-to-return-vol, intraday and overnight vol shares are all weak (<= 0.011); the split of risk into intraday noise versus close-to-close movement is not predictive.
  N135 (mutate, parent N44, round 14): Instead of idiosyncratic return overshoot, the capital gain or loss of the average holder (price relative to the volume- | tried 3, accepted 0, best |IC| 0.0115
      notes: Capital gains overhang vs 120-day VWAP has raw IC -0.02 but residual mixed-sign and 2020 long bp -4; 250-day version is weak and the shift flips sign; CGO is spanned by price-position features.
  N136 (mutate, parent N1, round 14): Instead of closes at the regulatory price limit, closes pinned at the day's own high or low (a soft, self-imposed limit  | tried 3, accepted 0, best |IC| 0.0071
      notes: Close-at-high and close-at-low frequencies flip sign across years and their balance is weak (0.005); soft self-imposed limits carry no information.
  N137 (mutate, parent N70, round 14): Instead of volume on limit days, how much a stock is traded on benchmark-down days versus benchmark-up days reveals whet | tried 3, accepted 0, best |IC| 0.0090
      notes: Volume share on benchmark-down days is weak or unstable, and loud down-market relative return is redundant (residual ~0) with negative 2020 long bp; market-conditioned volume adds nothing.
  N138 (crossover, parent N1, round 14): Limit-up boards achieved against a falling benchmark are idiosyncratic attention shocks, while boards in up markets are  | tried 3, accepted 0, best |IC| 0.0046
      notes: Limit-ups against a falling index and limit net x index correlation have raw IC -0.02 to -0.03 but zero residual, and non-limit relative return flips sign; limit x market interactions are spanned by LIMITUP_FREQ60.
  N139 (crossover, parent N44, round 14): Idiosyncratic overshoot measured only on non-limit days, or only on days with an abrupt volume jump versus the previous  | tried 3, accepted 0, best |IC| 0.0027
      notes: Idio overshoot on non-limit days or volume-jump days is redundant (residual <= 0.005, mixed sign) or unstable; the N44 overshoot family is saturated.
  N140 (crossover, parent N44, round 14): Cross-sectional rank interactions between daily standing and other ranked activity measures (intraday range, day-over-da | tried 3, accepted 0, best |IC| 0.0026
      notes: Ranked return correlations with ranked range and ranked volume change are redundant (residual ~0), and the 10/20 variant is a copy of VRATIO10; cross-sectional rank interactions are exhausted after RANKVOL_RANKRET_CORR60.
  N141 (explore, parent R, round 15): Higher-moment co-movement with the market (asymmetric downside versus upside correlation, coskewness, and sensitivity to | tried 3, accepted 0, best |IC| 0.0149
  N142 (explore, parent R, round 15): Return seasonality at monthly and annual horizons: a stock's relative return at the same point of the monthly cycle and  | tried 3, accepted 0, best |IC| 0.0042
  N143 (explore, parent R, round 15): Where within the day's high-low range the volume actually traded (VWAP relative to the range midpoint and to the open an | tried 3, accepted 0, best |IC| 0.0191
  N144 (explore, parent R, round 15): Trend acceleration (the curvature of the price path: recent momentum against earlier momentum, and short slope against a | tried 3, accepted 1, best |IC| 0.0254
  N145 (mutate, parent N44, round 15): Instead of idiosyncratic return overshoot, the effective bid-ask spread estimated from daily high-low and close patterns | tried 3, accepted 0, best |IC| 0.0014
  N146 (mutate, parent N1, round 15): Instead of closes at the price limit, days on which the price barely moves (zero-return or tiny-range days, the Lesmond  | tried 3, accepted 0, best |IC| 0.0167
  N147 (mutate, parent N70, round 15): Instead of volume on limit days, the momentum life cycle: the interaction of medium-term price performance with the tren | tried 3, accepted 0, best |IC| 0.0108
  N148 (crossover, parent N70, round 15): Whether abnormal volume arrives with overnight or intraday price moves (and whether volume-weighted intraday returns dif | tried 3, accepted 0, best |IC| 0.0033
  N149 (crossover, parent N1, round 15): The session behaviour around limit events (intraday return the day after a limit-down, failed openings at the limit-up p | tried 3, accepted 0, best |IC| 0.0148
  N150 (crossover, parent N2, round 15): Overnight and intraday returns co-move with the benchmark differently: the gap between intraday and overnight market cor | tried 3, accepted 0, best |IC| 0.0144

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  (delay(limit_up, 1) > 0)
  (open - delay(close, 1))
  (open / delay(close, 1))
  (ts_sum(volume, 60) + 1e-12)
  (volume / ts_mean(volume, 20))
  (volume < ts_mean(volume, 20))
  abs((returns - mkt_ret))
  log((age + 1))
  log((close / open))
  log((dollar_volume + 1))
  log((open / delay(close, 1)))
  log((volume + 1))
  ts_std((returns - mkt_ret), 120)
  ts_std((returns - mkt_ret), 60)

== Ledger: 450 candidates: redundant 141, weak 128, unstable 96, short_only 44, accepted 14, unoriginal 13, repeat 8, empty 3, too_complex 2, invalid 1 ==

== Previous round (15) ==
  [N141] DOWN_UP_CORR_GAP120 = (ts_corr(returns, min(mkt_ret, 0), 120) - ts_corr(returns, max(mkt_ret, 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.0044, 0.0055]
  [N141] COSKEW120 = (ts_mean(((returns - ts_mean(returns, 120)) * ((mkt_ret - ts_mean(mkt_ret, 120)) * (mkt_ret - ts_mean(mkt_ret, 120)))), 120) / ((ts_std(returns, 120) * (ts_std(mkt_ret, 120) * ts_std(mkt_ret, 120))) + 1e-12))  -> weak (mean |Rank IC| 0.0149 < 0.015); Rank IC [-0.0191, -0.0115, -0.0142]
  [N141] BREADTH_MINUS_RET_CORR120 = (ts_corr(returns, mkt_breadth, 120) - ts_corr(returns, mkt_ret, 120))  -> weak (mean |Rank IC| 0.0070 < 0.015); Rank IC [-0.0083, -0.009, -0.0036]
  [N142] ANNUAL_SEASON5 = delay(ts_mean(returns, 5), 243)  -> weak (mean |Rank IC| 0.0035 < 0.015); Rank IC [-0.0045, -0.0049, -0.0011]
  [N142] ANNUAL_SEASON_REL9 = delay(ts_mean((returns - mkt_ret), 9), 240)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0015, -0.0005, 0.0053]
  [N142] MONTHLY_SEASON_IDIO4 = ((((delay((returns - mkt_ret), 19) + delay((returns - mkt_ret), 40)) + delay((returns - mkt_ret), 61)) + delay((returns - mkt_ret), 82)) / 4)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0082, 0.0018, -0.0061]
  [N143] VWAP_MID_POS20 = ts_mean(((((2 * vwap) - high) - low) / (high + low)), 20)  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [-0.0223, -0.0087, -0.0121]
  [N143] VWAP_MID_POS_VW60 = (ts_sum((volume * ((((2 * vwap) - high) - low) / (high + low))), 60) / (ts_sum(volume, 60) + 1))  -> short_only (top-quintile excess {'y2019': -1.29, 'y2020': -3.26, 'y2021': 2.98} bp/day: no long-side signal); Rank IC [-0.0159, -0.0135, -0.016]; long bp [-1.29, -3.26, 2.98]; turnover 0.024
  [N143] VWAP_HUMP60 = ts_mean(((((2 * vwap) - open) - close) / (open + close)), 60)  -> short_only (top-quintile excess {'y2019': -0.33, 'y2020': -1.16, 'y2021': 0.18} bp/day: no long-side signal); Rank IC [-0.0177, -0.018, -0.0215]; long bp [-0.33, -1.16, 0.18]; turnover 0.012
  [N144] TREND_ACCEL60 = (((close / delay(close, 30)) - 1) - ((delay(close, 30) / delay(close, 60)) - 1))  -> short_only (top-quintile excess {'y2019': 1.24, 'y2020': -2.19, 'y2021': -3.81} bp/day: no long-side signal); Rank IC [-0.0293, -0.0193, -0.0142]; long bp [1.24, -2.19, -3.81]; turnover 0.059
  [N144] TREND_ACCEL240 = (log((close / delay(close, 60))) - (log((delay(close, 60) / delay(close, 240))) / 3))  -> accepted; Rank IC [-0.0302, -0.0213, -0.0253]; long bp [3.17, 0.79, 2.17]; turnover 0.026; residual IC [-0.0052, -0.0082, -0.0066]
  [N144] SLOPE_SHIFT20_120 = ((ts_slope(close, 20) / ts_mean(close, 20)) - (ts_slope(close, 120) / ts_mean(close, 120)))  -> short_only (top-quintile excess {'y2019': 3.52, 'y2020': -1.42, 'y2021': -2.29} bp/day: no long-side signal); Rank IC [-0.0392, -0.0215, -0.0154]; long bp [3.52, -1.42, -2.29]; turnover 0.016
  [N145] CS_SPREAD60 = ts_mean((log((max(high, delay(high, 1)) / min(low, delay(low, 1)))) - ((log((high / low)) + log((delay(high, 1) / delay(low, 1)))) / 2)), 60)  -> redundant (residual IC [0.0017, 0.0049, -0.0031] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0377, -0.0363, -0.0363]; long bp [0.3, 0.89, 1.68]; turnover 0.002
  [N145] ROLL_SPREAD60 = (sqrt(max(-(ts_cov(delta(close, 1), delay(delta(close, 1), 1), 60)), 0)) / close)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0069, -0.0031, 0.0005]
  [N145] AR_SPREAD60 = ts_mean(max((((delay(close, 1) - ((delay(high, 1) + delay(low, 1)) / 2)) / delay(close, 1)) * ((delay(close, 1) - ((high + low) / 2)) / delay(close, 1))), 0), 60)  -> too_complex (size 35 / depth 9)
  [N146] FLAT_DAY_FREQ120 = ts_mean((abs(returns) < 0.002), 120)  -> short_only (top-quintile excess {'y2019': -1.17, 'y2020': -0.05, 'y2021': -0.91} bp/day: no long-side signal); Rank IC [0.0147, 0.0153, 0.02]; long bp [-1.17, -0.05, -0.91]; turnover 0.004
  [N146] TINY_RANGE_FREQ60 = ts_mean(((high / low) < 1.01), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0117, -0.004, 0.014]
  [N146] FLAT_FREQ_SHIFT20_120 = (ts_mean((abs(returns) < 0.003), 20) - ts_mean((abs(returns) < 0.003), 120))  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [0.0136, 0.005, 0.012]
  [N147] QUIET_WINNER120 = (rank((close / delay(close, 120))) * (1 - rank((ts_mean(dollar_volume, 20) / ts_mean(dollar_volume, 120)))))  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC [-0.0198, -0.0015, -0.011]
  [N147] MOM_MINUS_ATTENTION_SHIFT = (rank(ts_sum(returns, 120)) - rank((ts_mean(dollar_volume, 60) / ts_mean(dollar_volume, 250))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0085, 0.0081, 0.0043]
  [N147] STEADY_VOL_TREND = (rank((delay(close, 20) / delay(close, 250))) * (1 - rank((ts_std(volume, 60) / ts_mean(volume, 60)))))  -> weak (mean |Rank IC| 0.0058 < 0.015); Rank IC [0.0044, 0.0128, 0.0002]
  [N148] OVN_VOLSURPRISE_CORR60 = ts_corr((delay(close, 1) / open), (volume / ts_mean(volume, 10)), 60)  -> unoriginal (structural similarity 1.00 with VRATIO10)
  [N148] VW_MINUS_EW_INTRADAY60 = ((ts_sum((volume * ((close / open) - 1)), 60) / (ts_sum(volume, 60) + 1)) - ts_mean(((close / open) - 1), 60))  -> redundant (residual IC [-0.0068, -0.0, -0.0022] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0299, -0.0213, -0.0254]; long bp [1.37, -0.01, -0.06]; turnover 0.026
  [N148] LIMITUP_INTRADAY_VW120 = (ts_sum(where((limit_up > 0), (volume * ((close / open) - 1)), 0), 120) / (ts_sum(where((limit_up > 0), volume, 0), 120) + 1))  -> redundant (residual IC [-0.0046, 0.0031, -0.004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0262, -0.0186, -0.019]; long bp [5.35, 3.87, 7.57]; turnover 0.011
  [N149] POST_LIMITDOWN_INTRA120 = ts_mean(where((delay(limit_down, 1) > 0), ((close / open) - 1), 0), 120)  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [-0.0137, -0.0046, -0.0034]
  [N149] OPEN_LIMIT_FAIL120 = ts_sum(((open > (1.09 * delay(close, 1))) * (limit_up < 1)), 120)  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC [-0.0098, -0.0137, -0.0075]
  [N149] LIMITUP_OVN_SHARE120 = (ts_sum((limit_up * (1 - (delay(close, 1) / open))), 120) / (ts_sum((limit_up * returns), 120) + 0.01))  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC [-0.0195, -0.0162, -0.0086]
  [N150] INTRA_OVN_MKTCORR_GAP60 = (ts_corr((close / open), index_ret, 60) + ts_corr((delay(close, 1) / open), index_ret, 60))  -> weak (mean |Rank IC| 0.0132 < 0.015); Rank IC [0.019, 0.0068, 0.0138]
  [N150] INTRA_DOWNMKT_MINUS_UPMKT60 = (ts_mean(where((index_ret < 0), ((close / open) - 1), 0), 60) - ts_mean(where((index_ret > 0), ((close / open) - 1), 0), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.0088, 0.0056]
  [N150] OVN_ON_WEAK_BREADTH120 = ts_mean(where((mkt_breadth < 0.3), (1 - (delay(close, 1) / open)), 0), 120)  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [0.0152, 0.0174, 0.0105]

== Your task (round 16) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N1 x N144: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Trend acceleration (the curvature of the price path: recent momentum against earlier momen]
   - 1 x crossover N44 x N122: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
   - 1 x crossover N44 x N1: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra]
   - explore: a new mechanism that no family in the library covers (parent "R").
   - mutate (orthogonal): read the given node's hypothesis and factors, then propose a DIFFERENT market mechanism
     that uses different fields or a different time scale, so that its factors are unlikely to correlate with the
     parent's. Do not re-parameterise the parent.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Look at the library table: full families (original rule) are closed; under-represented themes (for example volume-price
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
