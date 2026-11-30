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
      notes: Gap-up fill and gap-down recovery frequencies have raw IC ~-0.02 but residuals ~0 (spanned by GAPDOWN_FREQ120 and Alpha158), and gap extension is weak (0.006); how gaps resolve adds nothing.
  N162 (explore, parent R, round 17): The consistency and trend of a stock's cross-sectional relative standing over months (how often it beats the pool and wh | tried 3, accepted 0, best |IC| 0.0211
      notes: Beat-market frequency flips sign, the 20/120 rank-mean shift is short_only (2020-2021 long bp negative) and the momentum-rank slope is weak (0.011); relative-standing consistency is not usable.
  N163 (explore, parent R, round 17): Anchoring to annual extremes: distance to the 250-day high and low and time since the annual high shape investor behavio | tried 3, accepted 0, best |IC| 0.0102
      notes: Distance to the 250-day high, days since the annual high and the annual range position all flip sign; anchoring to annual extremes carries no stable signal.
  N164 (explore, parent R, round 17): The shape of the distribution of trading activity and returns (volume skewness, concentration of traded value on a singl | tried 3, accepted 0, best |IC| 0.0192
      notes: Volume skew flips sign, max-day traded-value share was a repeat and 120-day return skew is redundant (mixed residual); distribution shape of activity and returns is spanned.
  N165 (mutate, parent N44, round 17): Instead of the size of idiosyncratic overshoot, the speed at which a stock absorbs market-wide news (price delay: correl | tried 3, accepted 0, best |IC| 0.0272
      notes: Lagged market and index correlations are unstable or weak and the delay gap was a repeat; price-delay measures add nothing new.
  N166 (mutate, parent N1, round 17): Instead of regulatory price-limit closes, self-made extremes: new 20-day highs and lows and the volume they come with sh | tried 3, accepted 0, best |IC| 0.0142
      notes: New-high/new-low volume ratios and their balance flip sign or are weak (0.014); self-made 20-day extremes do not substitute for regulatory limits.
  N167 (mutate, parent N70, round 17): Instead of volume on limit days, whether a stock's trading activity is driven by market-wide moves or by its own news (c | tried 3, accepted 0, best |IC| 0.0138
      notes: Volume correlation with market moves or breadth is weak/unstable and the dollar-volume rank shift is redundant with mixed residual signs; market-driven versus own-news activity is not predictive.
  N168 (crossover, parent N1, round 17): Long-horizon limit attention interacts with price curvature: limit-down history combined with accelerating recovery, and | tried 3, accepted 0, best |IC| 0.0179
      notes: Limit-down x acceleration is weak, limit-up curvature is short_only (2019 long bp -2.7) and limit attention minus momentum flips sign; long-horizon limit x curvature fails.
  N169 (crossover, parent N144, round 17): Price curvature is more informative when combined with cross-sectional attention: acceleration on rising relative volume | tried 3, accepted 0, best |IC| 0.0140
      notes: Acceleration x volume trend, ranked momentum-volume correlation and acceleration rank slope are all weak (0.009-0.014); curvature gains nothing from attention conditioning.
  N170 (crossover, parent N44, round 17): Idiosyncratic drift in the week after limit events and the share of positive idiosyncratic return earned on limit days s | tried 3, accepted 0, best |IC| 0.0101
      notes: Post-limit 5-day idio drifts are weak (0.008-0.010) and the limit share of idio return is redundant despite strong raw IC and long bp; the limit x idio area is saturated.
  N171 (explore, parent R, round 18): The signed serial dependence of daily returns (lag-1 autocorrelation and the multi-day variance ratio) reveals whether a | tried 3, accepted 0, best |IC| 0.0187
  N172 (explore, parent R, round 18): Asymmetry between the upper and lower tails of a stock's market-relative return distribution (lottery-like jumps up vers | tried 3, accepted 0, best |IC| 0.0264
  N173 (explore, parent R, round 18): Systematic risk exposure to the benchmark (market beta over half a year) and recent changes in co-movement capture the l | tried 3, accepted 0, best |IC| 0.0289
  N174 (explore, parent R, round 18): Divergence between the long-run trend of trading activity and the long-run trend of price (volume rising while price dri | tried 3, accepted 0, best |IC| 0.0060
  N175 (mutate, parent N44, round 18): Instead of the size of idiosyncratic moves, the variability of a stock's cross-sectional daily standing (how erratically | tried 3, accepted 0, best |IC| 0.0355
  N176 (mutate, parent N1, round 18): Instead of closing-price limits, the premium paid in the opening auction relative to the day's average traded price (ope | tried 3, accepted 0, best |IC| 0.0332
  N177 (mutate, parent N70, round 18): Instead of volume on limit days, the instability of a stock's cross-sectional attention (how erratically its traded-valu | tried 3, accepted 0, best |IC| 0.0227
  N178 (crossover, parent N122, round 18): The cross-sectional tug of war between overnight and intraday sessions, measured on ranked returns and conditioned on ra | tried 3, accepted 0, best |IC| 0.0009
  N179 (crossover, parent N1, round 18): Long-horizon price curvature is contaminated by limit-up days; curvature measured on non-limit returns, or curvature con | tried 3, accepted 0, best |IC| 0.0147
  N180 (crossover, parent N70, round 18): Acceleration of trading activity over long horizons, and acceleration of the share of volume traded on limit days, mark  | tried 3, accepted 0, best |IC| 0.0130

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  (abs(returns) / (dollar_volume + 1))
  (delay(limit_up, 1) > 0)
  (open - delay(close, 1))
  (open / delay(close, 1))
  (ts_std(returns, 60) + 1e-12)
  (ts_sum(volume, 60) + 1e-12)
  (volume / ts_mean(volume, 20))
  (volume < ts_mean(volume, 20))
  log((age + 1))
  log((close / open))
  log((open / delay(close, 1)))
  log((volume + 1))
  ts_std((returns - mkt_ret), 120)
  ts_std((returns - mkt_ret), 60)

== Ledger: 540 candidates: redundant 162, weak 158, unstable 115, short_only 50, unoriginal 19, repeat 15, accepted 14, empty 3, too_complex 2, invalid 2 ==

== Previous round (18) ==
  [N171] RET_AUTOCORR120 = ts_corr(returns, delay(returns, 1), 120)  -> redundant (residual IC [-0.0017, -0.0026, 0.0] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0187, -0.0152, -0.0125]; long bp [1.21, 0.05, -0.42]; turnover 0.014
  [N171] VARIANCE_RATIO5_120 = (ts_std(ts_sum(returns, 5), 120) / ((ts_std(returns, 120) * 2.236) + 1e-12))  -> weak (mean |Rank IC| 0.0098 < 0.015); Rank IC [-0.0146, -0.0058, -0.0089]
  [N171] IDIO_AUTOCORR120 = ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 120)  -> repeat (already tested in an earlier round); Rank IC [-0.0247, -0.0146, -0.0169]; long bp [3.71, -0.18, 1.24]; turnover 0.013
  [N172] IDIO_TAIL_ASYM120 = (ts_quantile((returns - mkt_ret), 120, 0.95) + ts_quantile((returns - mkt_ret), 120, 0.05))  -> redundant (residual IC [-0.0017, 0.0008, 0.004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0348, -0.0217, -0.0239]; long bp [3.71, -3.32, 4.15]; turnover 0.016
  [N172] MAX_MIN_SUM20 = (ts_max(returns, 20) + ts_min(returns, 20))  -> repeat (already tested in an earlier round); Rank IC [-0.0403, -0.0161, -0.0227]; long bp [5.42, -3.42, -1.11]; turnover 0.071
  [N172] BIGUP_MINUS_BIGDOWN_FREQ120 = (ts_mean((returns > 0.05), 120) - ts_mean((returns < -0.05), 120))  -> redundant (residual IC [0.0024, 0.0036, 0.0021] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0191, -0.0108, -0.0208]; long bp [1.23, -3.96, 4.16]; turnover 0.01
  [N173] INDEX_BETA120 = (ts_cov(returns, index_ret, 120) / ((ts_std(index_ret, 120) * ts_std(index_ret, 120)) + 1e-12))  -> weak (mean |Rank IC| 0.0045 < 0.015); Rank IC [-0.0029, -0.0061, -0.0046]
  [N173] MKT_CORR_SHIFT20_250 = (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 250))  -> repeat (already tested in an earlier round); Rank IC [0.0403, 0.0256, 0.0209]; long bp [6.01, 1.81, 7.31]; turnover 0.051
  [N173] MKT_CORR250 = ts_corr(returns, mkt_ret, 250)  -> redundant (residual IC [0.0113, -0.0011, 0.0024] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0365, 0.0208, 0.0219]; long bp [3.74, 0.66, 1.94]; turnover 0.002
  [N174] VOL_PRICE_SLOPE_GAP120 = ((ts_slope(volume, 120) / (ts_mean(volume, 120) + 1)) - (ts_slope(close, 120) / ts_mean(close, 120)))  -> redundant (residual IC [0.0037, -0.0081, -0.002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0196, -0.0281, -0.0263]; long bp [0.33, 1.95, 1.98]; turnover 0.002
  [N174] SMOOTH_PV_CORR120 = ts_corr(ts_mean(close, 5), ts_mean(volume, 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0066, -0.0174, 0.0061]
  [N174] DOWNTREND_VOL_DRYUP120 = (ts_corr(ts_mean(returns, 20), ts_mean(volume, 20), 120) * (ts_slope(close, 120) < 0))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0001, -0.0086, -0.0007]
  [N175] RANK_RET_STD60 = ts_std(rank(returns), 60)  -> repeat (already tested in an earlier round); Rank IC [-0.0387, -0.0312, -0.0367]; long bp [1.6, 0.75, 2.77]; turnover 0.004
  [N175] RANK_EXTREMITY120 = ts_mean(abs((rank(returns) - 0.5)), 120)  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [-0.009, -0.0171, -0.0044]
  [N175] RANK_RET_SKEW120 = ts_skew(rank(returns), 120)  -> weak (mean |Rank IC| 0.0132 < 0.015); Rank IC [-0.0126, -0.0198, -0.0071]
  [N176] OPEN_VWAP_PREMIUM60 = ts_mean(((open / vwap) - 1), 60)  -> redundant (residual IC [-0.01, -0.0004, -0.0003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0309, 0.0217, 0.0274]; long bp [2.58, 0.71, 2.39]; turnover 0.016
  [N176] OPEN_VWAP_ABSDEV60 = ts_mean(abs(((open / vwap) - 1)), 60)  -> short_only (top-quintile excess {'y2019': -1.14, 'y2020': -0.49, 'y2021': 0.87} bp/day: no long-side signal); Rank IC [-0.033, -0.0305, -0.0362]; long bp [-1.14, -0.49, 0.87]; turnover 0.002
  [N176] OPEN_VWAP_PREMIUM_SHIFT10_120 = (ts_mean(((open / vwap) - 1), 10) - ts_mean(((open / vwap) - 1), 120))  -> short_only (top-quintile excess {'y2019': 1.84, 'y2020': -2.99, 'y2021': -0.39} bp/day: no long-side signal); Rank IC [0.0344, 0.0181, 0.023]; long bp [1.84, -2.99, -0.39]; turnover 0.113
  [N177] DV_RANK_STD60 = ts_std(rank(dollar_volume), 60)  -> repeat (already tested in an earlier round); Rank IC [-0.0263, -0.0293, -0.0125]; long bp [2.68, 2.04, 0.2]; turnover 0.004
  [N177] DV_RANK_PEAK_GAP60 = (ts_max(rank(dollar_volume), 60) - ts_mean(rank(dollar_volume), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0008, -0.0072, 0.0034]
  [N177] ATTN_FOLLOWS_RET60 = ts_corr(rank(dollar_volume), delay(rank(returns), 1), 60)  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [-0.02, -0.0103, -0.012]
  [N178] RANK_ON_ID_CORR60 = ts_corr(rank(((open - delay(close, 1)) / delay(close, 1))), rank(((close - open) / open)), 60)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N178] RANK_ID_VOL60_CORR60 = ts_corr(rank(((close - open) / open)), rank((volume / (ts_mean(volume, 60) + 1))), 60)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N178] TUG_OF_WAR_FREQ60 = (ts_mean(((open > delay(close, 1)) * (close < open)), 60) - ts_mean(((open < delay(close, 1)) * (close > open)), 60))  -> redundant (residual IC [-0.0024, 0.0032, 0.0019] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0209, 0.0158, 0.0119]; long bp [2.7, 2.77, 2.71]; turnover 0.011
  [N179] NONLIMIT_ACCEL240 = (ts_sum(where((limit_up > 0), 0, returns), 60) - (ts_sum(where((limit_up > 0), 0, returns), 240) / 4))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [-0.0161, -0.0093, -0.0186]
  [N179] LIMIT_ATTN_X_ACCEL = (rank(ts_sum(limit_up, 240)) * rank((log((close / delay(close, 60))) - (log((delay(close, 60) / delay(close, 240))) / 3))))  -> unoriginal (structural similarity 1.00 with TREND_ACCEL240)
  [N179] ACCEL_IF_LIMITED120 = where((ts_sum(limit_up, 120) > 0), (log((close / delay(close, 20))) - (log((delay(close, 20) / delay(close, 120))) / 5)), 0)  -> redundant (residual IC [0.0004, -0.0013, -0.0029] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0331, -0.0243, -0.0174]; long bp [2.83, -0.8, -1.38]; turnover 0.119
  [N180] LIMITVOL_SHARE_ACCEL = ((ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1)) - (ts_sum(where((limit_up > 0), volume, 0), 240) / (ts_sum(volume, 240) + 1)))  -> weak (mean |Rank IC| 0.0116 < 0.015); Rank IC [-0.0144, -0.0112, -0.0093]
  [N180] VOLUME_CURVATURE240 = (log((ts_mean(volume, 20) / (ts_mean(volume, 60) + 1))) - (log((ts_mean(volume, 60) / (ts_mean(volume, 240) + 1))) / 2))  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [-0.02, -0.0081, -0.0108]
  [N180] ACCEL_X_LIMITVOL120 = (rank((log((close / delay(close, 60))) - (log((delay(close, 60) / delay(close, 240))) / 3))) * rank((ts_sum(where((limit_up > 0), volume, 0), 120) / (ts_sum(volume, 120) + 1))))  -> unoriginal (structural similarity 1.00 with TREND_ACCEL240)

== Your task (round 19) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N44 x N144: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [Trend acceleration (the curvature of the price path: recent momentum against earlier momen]
   - 1 x crossover N1 x N122: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
   - 1 x crossover N1 x N2: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv]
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
