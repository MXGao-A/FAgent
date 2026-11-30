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
      notes: Downside-upside correlation gap flips sign, coskewness is just below threshold (0.0149) and breadth-minus-return correlation is weak (0.007); higher-moment market co-movement is not usable.
  N142 (explore, parent R, round 15): Return seasonality at monthly and annual horizons: a stock's relative return at the same point of the monthly cycle and  | tried 3, accepted 0, best |IC| 0.0042
      notes: Annual and monthly return seasonality (raw and idiosyncratic) is weak (<0.005) or flips sign; only the existing weekly lag structure carries anything.
  N143 (explore, parent R, round 15): Where within the day's high-low range the volume actually traded (VWAP relative to the range midpoint and to the open an | tried 3, accepted 0, best |IC| 0.0191
      notes: VWAP position within the range has raw IC ~0.015-0.02 but is weak at 20 days and short_only at 60 days (negative 2019-2020 long bp); where volume trades intraday only identifies losers.
  N144 (explore, parent R, round 15): Trend acceleration (the curvature of the price path: recent momentum against earlier momentum, and short slope against a | tried 3, accepted 1, best |IC| 0.0254
      notes: TREND_ACCEL240 was accepted (residual IC -0.005/-0.008/-0.007); short-horizon acceleration and slope shift have strong raw IC but negative 2020-2021 long bp, so only the long-horizon curvature works on the long side.
  N145 (mutate, parent N44, round 15): Instead of idiosyncratic return overshoot, the effective bid-ask spread estimated from daily high-low and close patterns | tried 3, accepted 0, best |IC| 0.0014
      notes: Corwin-Schultz spread has strong raw IC -0.036 but zero residual, Roll spread is unstable and the AR spread was too complex; spread estimators are spanned by range and volatility features.
  N146 (mutate, parent N1, round 15): Instead of closes at the price limit, days on which the price barely moves (zero-return or tiny-range days, the Lesmond  | tried 3, accepted 0, best |IC| 0.0167
      notes: Flat-day frequency is short_only, tiny-range frequency flips sign and the flat-frequency shift is weak; zero-return illiquidity flags do not pick winners.
  N147 (mutate, parent N70, round 15): Instead of volume on limit days, the momentum life cycle: the interaction of medium-term price performance with the tren | tried 3, accepted 0, best |IC| 0.0108
      notes: Momentum x attention interactions are weak (<=0.011) or unstable; the momentum life cycle carries no stable signal in CSI 1000.
  N148 (crossover, parent N70, round 15): Whether abnormal volume arrives with overnight or intraday price moves (and whether volume-weighted intraday returns dif | tried 3, accepted 0, best |IC| 0.0033
      notes: Overnight-volume correlation collapsed to a VRATIO10 copy, and volume-weighted intraday returns (all days or limit-up days) have raw IC 0.02-0.03 but residuals ~0; volume x session split is spanned.
  N149 (crossover, parent N1, round 15): The session behaviour around limit events (intraday return the day after a limit-down, failed openings at the limit-up p | tried 3, accepted 0, best |IC| 0.0148
      notes: Post-limit-down intraday return, failed limit openings and limit-up overnight share are all weak (0.007-0.0148); limit-session behaviour is exhausted.
  N150 (crossover, parent N2, round 15): Overnight and intraday returns co-move with the benchmark differently: the gap between intraday and overnight market cor | tried 3, accepted 0, best |IC| 0.0144
      notes: Intraday/overnight benchmark correlation gap and overnight return on weak-breadth days are just below threshold (~0.014) and the down-vs-up market intraday gap flips sign; session-level market co-movement is marginal.
  N151 (explore, parent R, round 16): Volatility regime structure beyond the 5-60 day level: short volatility relative to half-year volatility, the volatility | tried 3, accepted 0, best |IC| 0.0274
      notes: Short/long vol compression has strong raw IC (-0.026 to -0.029) but is short_only (long bp negative every year); vol-of-vol is weak (0.011) and downside semivariance share is redundant with 2020 long bp -4.4; volatility regimes only flag losers.
  N152 (explore, parent R, round 16): Amihud price impact (absolute return per unit of traded value) at long horizons, its recent shock, and its asymmetry bet | tried 3, accepted 0, best |IC| 0.0259
      notes: Amihud level and down-share flip sign; the 10/120 Amihud shock has IC ~0.026 but no long side (2019-2020 long bp negative); price impact does not pick winners.
  N153 (explore, parent R, round 16): How a stock behaves relative to the pool on market stress days (benchmark crashes, very low breadth) versus strong rally | tried 3, accepted 0, best |IC| 0.0055
      notes: Relative returns on crash, weak-breadth and rally days are all weak (<=0.0055) or unstable; market-stress behaviour carries no signal.
  N154 (explore, parent R, round 16): Exposure to the small-cap style (the equal-weighted pool minus the benchmark index) and recent changes in that exposure  | tried 3, accepted 0, best |IC| 0.0080
      notes: Small-cap style beta, EW-minus-index correlation and style correlation shift are unstable or weak (<0.008); style exposure is not predictive inside CSI 1000.
  N155 (mutate, parent N44, round 16): Instead of the size of idiosyncratic overshoot, the persistence of shocks (autocorrelation of absolute returns and of da | tried 3, accepted 0, best |IC| 0.0080
      notes: Absolute-return and range autocorrelation have raw IC ~-0.026 with good long bp but residuals are mixed-sign; lag-5 version is weak; shock persistence is spanned by volatility features.
  N156 (mutate, parent N1, round 16): Instead of short-window limit-up closes, rarer structural trading events over a year (suspensions, limit-down crashes, a | tried 3, accepted 0, best |IC| 0.0086
      notes: Suspension frequency is weak, annual limit-down frequency is redundant (residual 2021 ~0) and breakout frequency exceeded the look-back limit; rare structural events add little.
  N157 (mutate, parent N70, round 16): Instead of volume on limit days, the dynamics of trading activity itself (volume persistence, the long-run trend in trad | tried 3, accepted 0, best |IC| 0.0150
      notes: Volume autocorrelation sits exactly at threshold (0.0150), dollar-volume trend is redundant with mixed residual signs and volume-absret correlation is empty; activity dynamics are marginal.
  N158 (crossover, parent N1, round 16): Limit-up events interact with the curvature of the price path: accelerating limit-up frequency, limit-ups that come afte | tried 3, accepted 0, best |IC| 0.0125
      notes: Limit-up acceleration is weak (0.0125), pre-limit run-up is redundant and limit x acceleration rank product is unstable; limit-up x curvature interactions fail.
  N159 (crossover, parent N44, round 16): Idiosyncratic moves are more likely to reverse when they come with ranked abnormal trading activity: the cross-sectional | tried 3, accepted 0, best |IC| 0.0050
      notes: Ranked idio-vs-dollar-volume correlation is redundant, volume-weighted idio reversal collapsed to VRATIO10 and ranked idio vs lagged range is weak; ranked activity x idio is exhausted.
  N160 (crossover, parent N44, round 16): Short-term idiosyncratic overshoot reverts more strongly in stocks carrying recent price-limit attention, and the idiosy | tried 3, accepted 0, best |IC| 0.0104
      notes: Limit-attention-scaled idio reversal copies LIMITUP_FREQ60, post-limit-down idio drift is weak (0.0104) and limit-up idio drawdown has huge raw IC but zero residual and erratic long bp; limit x idio is saturated.
  N161 (explore, parent R, round 17): How overnight gaps resolve during the session (up-gaps that get filled versus gaps that extend) reveals whether opening  | tried 3, accepted 0, best |IC| 0.0063
  N162 (explore, parent R, round 17): The consistency and trend of a stock's cross-sectional relative standing over months (how often it beats the pool and wh | tried 3, accepted 0, best |IC| 0.0211
  N163 (explore, parent R, round 17): Anchoring to annual extremes: distance to the 250-day high and low and time since the annual high shape investor behavio | tried 3, accepted 0, best |IC| 0.0102
  N164 (explore, parent R, round 17): The shape of the distribution of trading activity and returns (volume skewness, concentration of traded value on a singl | tried 3, accepted 0, best |IC| 0.0192
  N165 (mutate, parent N44, round 17): Instead of the size of idiosyncratic overshoot, the speed at which a stock absorbs market-wide news (price delay: correl | tried 3, accepted 0, best |IC| 0.0272
  N166 (mutate, parent N1, round 17): Instead of regulatory price-limit closes, self-made extremes: new 20-day highs and lows and the volume they come with sh | tried 3, accepted 0, best |IC| 0.0142
  N167 (mutate, parent N70, round 17): Instead of volume on limit days, whether a stock's trading activity is driven by market-wide moves or by its own news (c | tried 3, accepted 0, best |IC| 0.0138
  N168 (crossover, parent N1, round 17): Long-horizon limit attention interacts with price curvature: limit-down history combined with accelerating recovery, and | tried 3, accepted 0, best |IC| 0.0179
  N169 (crossover, parent N144, round 17): Price curvature is more informative when combined with cross-sectional attention: acceleration on rising relative volume | tried 3, accepted 0, best |IC| 0.0140
  N170 (crossover, parent N44, round 17): Idiosyncratic drift in the week after limit events and the share of positive idiosyncratic return earned on limit days s | tried 3, accepted 0, best |IC| 0.0101

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  (abs(returns) / (dollar_volume + 1))
  (delay(limit_up, 1) > 0)
  (open / delay(close, 1))
  (ts_std(returns, 60) + 1e-12)
  (ts_sum(volume, 60) + 1e-12)
  (volume / ts_mean(volume, 20))
  (volume < ts_mean(volume, 20))
  abs((returns - mkt_ret))
  log((age + 1))
  log((close / open))
  log((open / delay(close, 1)))
  log((volume + 1))
  ts_std((returns - mkt_ret), 120)
  ts_std((returns - mkt_ret), 60)

== Ledger: 510 candidates: redundant 154, weak 150, unstable 112, short_only 48, unoriginal 15, accepted 14, repeat 10, empty 3, too_complex 2, invalid 2 ==

== Previous round (17) ==
  [N161] GAPUP_FILL_FREQ120 = ts_mean(((open > (1.02 * delay(close, 1))) * (low < delay(close, 1))), 120)  -> redundant (residual IC [-0.0019, -0.0052, 0.0021] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0226, -0.0162, -0.0162]; long bp [1.3, 1.24, -0.07]; turnover 0.006
  [N161] GAPUP_EXTENSION60 = ts_mean(where((open > (1.01 * delay(close, 1))), ((close / open) - 1), 0), 60)  -> weak (mean |Rank IC| 0.0063 < 0.015); Rank IC [-0.0057, -0.0062, -0.0069]
  [N161] GAPDOWN_RECOVERY120 = ts_mean(((open < (0.98 * delay(close, 1))) * (close > delay(close, 1))), 120)  -> redundant (residual IC [0.0008, 0.0022, 0.0001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0234, -0.0255, -0.0202]; long bp [-2.15, 2.95, nan]; turnover 0.007
  [N162] BEAT_MKT_FREQ120 = ts_mean((returns > mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0028, 0.0075, -0.0058]
  [N162] REL_RANK_MEAN20_120 = (ts_mean(rank(returns), 20) - ts_mean(rank(returns), 120))  -> short_only (top-quintile excess {'y2019': 1.23, 'y2020': -0.97, 'y2021': -1.54} bp/day: no long-side signal); Rank IC [-0.0304, -0.0184, -0.0144]; long bp [1.23, -0.97, -1.54]; turnover 0.072
  [N162] MOM_RANK_SLOPE120 = ts_slope(rank((close / delay(close, 60))), 120)  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC [-0.0061, -0.0137, -0.0125]
  [N163] HIGH250_RATIO = ((close / ts_max(high, 250)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.0128, 0.0024]
  [N163] DAYS_SINCE_HIGH250 = ts_argmax(close, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0069, 0.0031, -0.0023]
  [N163] HIGH_LOW250_POS = ((close - ts_min(low, 250)) / ((ts_max(high, 250) - ts_min(low, 250)) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0156, 0.0002, -0.0151]
  [N164] VOL_SKEW60 = ts_skew(volume, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0075, -0.0112, 0.0025]
  [N164] DV_MAXSHARE60 = (ts_max(dollar_volume, 60) / (ts_sum(dollar_volume, 60) + 1))  -> repeat (already tested in an earlier round); Rank IC [-0.0237, -0.027, -0.0069]; long bp [5.08, 7.95, 1.81]; turnover 0.025
  [N164] RET_SKEW120 = ts_skew(returns, 120)  -> redundant (residual IC [-0.0026, 0.0037, -0.0036] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0228, -0.0099, -0.0147]; long bp [1.6, -2.24, 2.05]; turnover 0.013
  [N165] LAG_MKT_CORR120 = ts_corr(returns, delay(mkt_ret, 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0089, -0.0122, 0.0046]
  [N165] LAG_INDEX_CORR60 = ts_corr(returns, delay(index_ret, 1), 60)  -> weak (mean |Rank IC| 0.0020 < 0.015); Rank IC [-0.0035, -0.0022, -0.0002]
  [N165] DELAY_GAP120 = (ts_corr(returns, delay(mkt_ret, 1), 120) - ts_corr(returns, mkt_ret, 120))  -> repeat (already tested in an earlier round); Rank IC [-0.0375, -0.0258, -0.0184]; long bp [3.49, 1.37, 3.98]; turnover 0.007
  [N166] NEWLOW_VOLRATIO120 = ts_mean(where((close <= ts_min(close, 20)), (volume / (ts_mean(volume, 60) + 1)), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0048, -0.0058, -0.0013]
  [N166] NEWHIGH_MINUS_NEWLOW120 = (ts_mean((close >= ts_max(close, 20)), 120) - ts_mean((close <= ts_min(close, 20)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0002, 0.0104, -0.0057]
  [N166] NEWHIGH_VOLRATIO120 = ts_mean(where((close >= ts_max(close, 20)), (volume / (ts_mean(volume, 60) + 1)), 0), 120)  -> weak (mean |Rank IC| 0.0142 < 0.015); Rank IC [-0.0181, -0.009, -0.0156]
  [N167] VOL_MKTMOVE_CORR60 = ts_corr(volume, abs(mkt_ret), 60)  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [0.0273, 0.0099, 0.0043]
  [N167] VOL_BREADTH_CORR60 = ts_corr(volume, mkt_breadth, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0171, 0.0218, -0.0042]
  [N167] ATTN_RANK_SHIFT20_120 = (ts_mean(rank(dollar_volume), 20) - ts_mean(rank(dollar_volume), 120))  -> redundant (residual IC [0.0027, 0.0014, -0.0032] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0271, -0.0231, -0.0315]; long bp [1.6, -2.96, 2.29]; turnover 0.004
  [N168] LIMITDOWN_X_ACCEL120 = (ts_sum(limit_down, 120) * (log((close / delay(close, 20))) - (log((delay(close, 20) / delay(close, 120))) / 5)))  -> weak (mean |Rank IC| 0.0125 < 0.015); Rank IC [-0.0175, -0.0157, -0.0044]
  [N168] LIMITUP_CURVATURE120 = ts_mean(where((limit_up > 0), (log((close / delay(close, 60))) - log((delay(close, 60) / delay(close, 120)))), 0), 120)  -> short_only (top-quintile excess {'y2019': -2.73, 'y2020': 0.49, 'y2021': 0.69} bp/day: no long-side signal); Rank IC [-0.0193, -0.0216, -0.0129]; long bp [-2.73, 0.49, 0.69]; turnover 0.011
  [N168] LIMIT_ATTN_MINUS_MOM = (rank(ts_sum(limit_up, 240)) - rank(log((close / delay(close, 60)))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0023, -0.0128, 0.0034]
  [N169] ACCEL_X_VOLTREND = (rank((log((close / delay(close, 60))) - (log((delay(close, 60) / delay(close, 180))) / 2))) * rank((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1))))  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [-0.016, -0.0125, -0.0134]
  [N169] RANKMOM_RANKVOL_CORR120 = ts_corr(rank(log((close / delay(close, 20)))), rank((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1))), 120)  -> weak (mean |Rank IC| 0.0113 < 0.015); Rank IC [-0.0098, -0.011, -0.0132]
  [N169] ACCEL_RANK_SLOPE60 = ts_slope(rank((log((close / delay(close, 20))) - log((delay(close, 20) / delay(close, 60))))), 60)  -> weak (mean |Rank IC| 0.0085 < 0.015); Rank IC [-0.0187, -0.0025, -0.0043]
  [N170] POST_LIMITDOWN_DRIFT5_240 = ts_mean(where((delay(limit_down, 5) > 0), ts_sum((returns - mkt_ret), 5), 0), 240)  -> weak (mean |Rank IC| 0.0101 < 0.015); Rank IC [0.0165, 0.0065, 0.0072]
  [N170] POST_LIMITUP_DRIFT5_240 = ts_mean(where((delay(limit_up, 5) > 0), ts_sum((returns - mkt_ret), 5), 0), 240)  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC [-0.0049, -0.0045, -0.0156]
  [N170] LIMIT_SHARE_OF_IDIO120 = (ts_sum(where((limit_up > 0), (returns - mkt_ret), 0), 120) / (ts_sum(where((returns > mkt_ret), (returns - mkt_ret), 0), 120) + 1e-12))  -> redundant (residual IC [-0.0063, -0.0016, 0.004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0369, -0.0324, -0.02]; long bp [5.09, 3.59, 8.46]; turnover 0.006

== Your task (round 18) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N122 x N2: [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ] x [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv]
   - 1 x crossover N1 x N144: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Trend acceleration (the curvature of the price path: recent momentum against earlier momen]
   - 1 x crossover N70 x N144: [How much of a stock's volume is concentrated on limit days, and whether volume explodes th] x [Trend acceleration (the curvature of the price path: recent momentum against earlier momen]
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
