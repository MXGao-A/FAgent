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
      notes: Lag-1 return autocorrelation has raw IC ~-0.015 to -0.019 but its residual is ~0 and 2021 long bp is negative; the variance ratio is weak (0.0098). Serial dependence is already covered by reversal features.
  N172 (explore, parent R, round 18): Asymmetry between the upper and lower tails of a stock's market-relative return distribution (lottery-like jumps up vers | tried 3, accepted 0, best |IC| 0.0264
      notes: Idio tail asymmetry and big-up-minus-big-down frequency have raw IC up to 0.035, but residuals have mixed signs and 2020 long bp is negative. Tail asymmetry is spanned by max/min and volatility features.
  N173 (explore, parent R, round 18): Systematic risk exposure to the benchmark (market beta over half a year) and recent changes in co-movement capture the l | tried 3, accepted 0, best |IC| 0.0289
      notes: 120-day index beta is weak (0.0045). 250-day market correlation has positive raw IC (0.02-0.037), but its residual is only positive in 2019. Co-movement is largely spanned.
  N174 (explore, parent R, round 18): Divergence between the long-run trend of trading activity and the long-run trend of price (volume rising while price dri | tried 3, accepted 0, best |IC| 0.0060
      notes: The gap between the volume trend slope and the price trend slope is redundant (residual mixed). The smoothed price-volume correlation and the conditional dry-up both flip sign. Long-run volume-price divergence fails.
  N175 (mutate, parent N44, round 18): Instead of the size of idiosyncratic moves, the variability of a stock's cross-sectional daily standing (how erratically | tried 3, accepted 0, best |IC| 0.0355
      notes: Rank-return extremity and skew are weak (0.010-0.013), and rank-return std was a repeat. How erratic a stock's cross-sectional standing is adds nothing beyond volatility.
  N176 (mutate, parent N1, round 18): Instead of closing-price limits, the premium paid in the opening auction relative to the day's average traded price (ope | tried 3, accepted 0, best |IC| 0.0332
      notes: The open-vwap premium has a stable raw IC of 0.022-0.031, but its residual is ~0 after 2019. The absolute deviation and the 10/120 shift are short_only. The opening-auction premium does not pick winners.
  N177 (mutate, parent N70, round 18): Instead of volume on limit days, the instability of a stock's cross-sectional attention (how erratically its traded-valu | tried 3, accepted 0, best |IC| 0.0227
      notes: The dollar-volume rank peak gap is unstable, and attention-follows-return is just below threshold (0.0141). Instability of attention is marginal.
  N178 (crossover, parent N122, round 18): The cross-sectional tug of war between overnight and intraday sessions, measured on ranked returns and conditioned on ra | tried 3, accepted 0, best |IC| 0.0009
      notes: Ranked session correlations were structural copies of ROC0. The tug-of-war frequency has a very stable long bp (~2.7 every year), but its residual is ~0. Session tug of war is spanned.
  N179 (crossover, parent N1, round 18): Long-horizon price curvature is contaminated by limit-up days; curvature measured on non-limit returns, or curvature con | tried 3, accepted 0, best |IC| 0.0147
      notes: Non-limit acceleration is just below threshold (0.0147). Limit-conditioned acceleration variants are either structural copies of TREND_ACCEL240 or redundant with negative 2020-2021 long bp.
  N180 (crossover, parent N70, round 18): Acceleration of trading activity over long horizons, and acceleration of the share of volume traded on limit days, mark  | tried 3, accepted 0, best |IC| 0.0130
      notes: Acceleration of the limit-volume share (0.0116) and volume curvature (0.013) are weak, and the rank product copies TREND_ACCEL240. Activity acceleration fails.
  N181 (explore, parent R, round 19): How often a stock closes at its intraday high or low (strong or weak closes), counted over months, reveals persistent la | tried 3, accepted 0, best |IC| 0.0071
      notes: Strong-close and weak-close frequencies flip sign across years (2021 positive) and their balance is weak (0.0047); closing location counted over months carries no stable signal.
  N182 (explore, parent R, round 19): The absolute level of traded value (a liquidity and size proxy) within CSI 1000 carries a size or illiquidity premium, w | tried 3, accepted 0, best |IC| 0.0195
      notes: The traded-value level was a repeat, its 60-day rank minimum is weak (0.0067), and illiquid x low-vol has strong raw IC (0.025-0.033) but a residual with mixed signs; the liquidity level is spanned by the volume and volatility features.
  N183 (explore, parent R, round 19): Trend quality (how efficient and linear the price path is, not how large the move is) separates information-driven trend | tried 3, accepted 0, best |IC| 0.0118
      notes: The efficiency ratio and its 20/120 shift are weak (0.010-0.012) and signed R-squared flips sign; trend quality measured by path efficiency adds nothing.
  N184 (explore, parent R, round 19): The capital-gains overhang (price relative to the volume-weighted average cost basis of recent holders) drives dispositi | tried 3, accepted 0, best |IC| 0.0216
      notes: The 120-day capital-gains overhang was a repeat with negative 2020 long bp; the 250-day and shift versions are weak (~0.011) because 2020 IC is ~0; the cost-basis overhang is unstable.
  N185 (mutate, parent N44, round 19): Instead of the size of market-relative return shocks, the persistent tilt of the close relative to the day's VWAP shows  | tried 3, accepted 0, best |IC| 0.0182
      notes: Close-VWAP tilt was a repeat, close-above-VWAP frequency flips sign and the 5/60 tilt shift is weak (0.013); the close-VWAP area is saturated (sub-formula now over-used).
  N186 (mutate, parent N1, round 19): Instead of closing-price limits, the opening drive (days on which the open is the day's low, so buyers dominate from the | tried 3, accepted 0, best |IC| 0.0056
      notes: Open-at-low and open-at-high frequencies are near zero (0.001-0.006) and their balance flips sign; the opening drive has no signal.
  N187 (mutate, parent N70, round 19): Instead of volume on limit days, the depth of volume dry-ups (how low trading falls relative to its normal or peak level | tried 3, accepted 0, best |IC| 0.0206
      notes: Volume floor/peak and low-quantile volume ratios have good raw IC and long bp but residuals of mixed sign (spanned by VSTD/VRATIO), and the recent dry-up is short_only; dry-up depth is spanned.
  N188 (crossover, parent N44, round 19): Price-path curvature measured on market-relative returns isolates stock-specific acceleration from market-wide accelerat | tried 3, accepted 0, best |IC| 0.0028
      notes: Market-relative acceleration and the slope of cumulative idio return have raw IC ~0.02-0.03 but residuals <=0.003 (copies of TREND_ACCEL240 and IDIO_CUM_ZSCORE); the z-score version broke the look-back limit.
  N189 (crossover, parent N1, round 19): How much cross-sectional attention a stock draws on its limit days (the rank of its traded value or abnormal volume on l | tried 3, accepted 0, best |IC| 0.0239
      notes: Limit-up traded-value rank is short_only, limit-down quiet volume is redundant, and the top-5% return volume rank is empty; attention rank on limit days does not add a long side.
  N190 (crossover, parent N1, round 19): Price-limit days split differently across sessions: how firmly a limit-up was sealed (VWAP close to the limit close) and | tried 3, accepted 0, best |IC| 0.0086
      notes: Limit-up seal gap and post-limit-down overnight gap have strong raw IC and very large long bp (12-16 bp) in some years but residuals with mixed signs; post-limit-up intraday VWAP flips sign. Limit x session structure is promising on the long side but mostly spanned.
  N191 (explore, parent R, round 20): Where the day's volume-weighted price sits inside the high-low range (VWAP near the low means most trading happened at c | tried 3, accepted 0, best |IC| 0.0126
  N192 (explore, parent R, round 20): Returns show monthly seasonality: a stock tends to repeat its relative performance at the same point of the monthly cycl | tried 3, accepted 0, best |IC| 0.0023
  N193 (explore, parent R, round 20): Frog-in-the-pan: a price move built from many small same-direction days (continuous information) is underreacted to and  | tried 3, accepted 0, best |IC| 0.0144
  N194 (explore, parent R, round 20): The asymmetry of intraday excursions away from the open (how far price is pushed up versus down after the open), average | tried 3, accepted 0, best |IC| 0.0260
  N195 (mutate, parent N44, round 20): Instead of the size of idiosyncratic returns, the bar-pattern structure of the range: inside days (range contained in th | tried 3, accepted 0, best |IC| 0.0024
  N196 (mutate, parent N1, round 20): Instead of extreme limit closes, the opposite end of the move distribution: price stickiness (days with almost no price  | tried 3, accepted 0, best |IC| 0.0167
  N197 (mutate, parent N70, round 20): Instead of volume on limit days, the timing of activity peaks: how long ago the stock's volume peak occurred and whether | tried 3, accepted 0, best |IC| 0.0224
  N198 (crossover, parent N1, round 20): Price-limit events are resolved differently across sessions: the overnight gap after a limit-up, the intraday follow-thr | tried 3, accepted 0, best |IC| 0.0203
  N199 (crossover, parent N44, round 20): Idiosyncratic overshoot reverts differently by session: the cross-sectionally demeaned overnight return reflects retail- | tried 3, accepted 0, best |IC| 0.0099
  N200 (crossover, parent N144, round 20): Trend acceleration differs by session: acceleration built from overnight gaps reflects retail attention and reverses, wh | tried 3, accepted 0, best |IC| 0.0045

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((close / vwap) - 1)
  ((high - low) + 1e-12)
  (abs(returns) / (dollar_volume + 1))
  (delay(limit_up, 1) > 0)
  (log(open) - delay(log(close), 1))
  (open - delay(close, 1))
  (ts_std(returns, 60) + 1e-12)
  (ts_sum(volume, 60) + 1e-12)
  (volume / ts_mean(volume, 20))
  (volume < ts_mean(volume, 20))
  delay(log(close), 1)
  log((close / open))
  ts_std((returns - mkt_ret), 120)
  ts_std((returns - mkt_ret), 60)

== Ledger: 600 candidates: weak 176, redundant 175, unstable 128, short_only 55, unoriginal 23, repeat 19, accepted 14, empty 4, too_complex 3, invalid 3 ==

== Previous round (20) ==
  [N191] VWAP_RANGE_POS60 = ts_mean(((vwap - low) / ((high - low) + (0.001 * close))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0006, -0.0013, -0.0139]
  [N191] VWAP_RANGE_POS_SHIFT10_120 = (ts_mean(((vwap - low) / ((high - low) + (0.001 * close))), 10) - ts_mean(((vwap - low) / ((high - low) + (0.001 * close))), 120))  -> weak (mean |Rank IC| 0.0126 < 0.015); Rank IC [-0.0142, -0.0097, -0.014]
  [N191] VWAP_RANGE_POS_STD60 = ts_std(((vwap - low) / ((high - low) + (0.001 * close))), 60)  -> redundant (residual IC [0.0025, 0.0013, -0.0084] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0182, -0.018, -0.0208]; long bp [1.18, 1.0, 1.87]; turnover 0.011
  [N192] MONTHLY_SEASON5 = (((((delay(returns, 19) + delay(returns, 40)) + delay(returns, 61)) + delay(returns, 82)) + delay(returns, 103)) / 5)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0061, 0.0041, -0.005]
  [N192] MONTHLY_SEASON_IDIO5 = (((((delay((returns - mkt_ret), 19) + delay((returns - mkt_ret), 40)) + delay((returns - mkt_ret), 61)) + delay((returns - mkt_ret), 82)) + delay((returns - mkt_ret), 103)) / 5)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0061, 0.0041, -0.005]
  [N192] WEEKLY_SEASON_INTRADAY5 = (((((delay(((close - open) / open), 3) + delay(((close - open) / open), 8)) + delay(((close - open) / open), 13)) + delay(((close - open) / open), 18)) + delay(((close - open) / open), 23)) / 5)  -> too_complex (size 41 / depth 9)
  [N193] INFO_DISCRETENESS120 = (sign(delta(close, 120)) * (ts_mean((returns < 0), 120) - ts_mean((returns > 0), 120)))  -> weak (mean |Rank IC| 0.0055 < 0.015); Rank IC [0.0082, 0.0081, 0.0002]
  [N193] IDIO_INFO_DISCRETENESS120 = (sign(ts_sum((returns - mkt_ret), 120)) * (ts_mean(((returns - mkt_ret) < 0), 120) - ts_mean(((returns - mkt_ret) > 0), 120)))  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [-0.0176, -0.0121, -0.0135]
  [N193] INFO_DISCRETENESS_X_MOM = (rank(log((delay(close, 20) / delay(close, 140)))) * (1 - rank((sign(delta(close, 120)) * (ts_mean((returns < 0), 120) - ts_mean((returns > 0), 120))))))  -> weak (mean |Rank IC| 0.0048 < 0.015); Rank IC [0.0032, 0.0102, 0.0011]
  [N194] OPEN_EXCURSION_BAL60 = (ts_mean(((high + low) - (2 * open)), 60) / (ts_mean((high - low), 60) + (0.001 * close)))  -> redundant (residual IC [0.0077, -0.0011, -0.0003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0304, -0.0196, -0.0286]; long bp [2.45, -0.54, 2.13]; turnover 0.016
  [N194] DOWN_EXCURSION_STD60 = ts_std(((open - low) / open), 60)  -> redundant (residual IC [-0.0004, -0.0008, -0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0283, -0.0322, -0.029]; long bp [-0.62, 2.51, 1.56]; turnover 0.005
  [N194] OPEN_EXCURSION_SHIFT10_120 = (ts_mean((((high + low) - (2 * open)) / open), 10) - ts_mean((((high + low) - (2 * open)) / open), 120))  -> short_only (top-quintile excess {'y2019': 1.57, 'y2020': -2.55, 'y2021': -0.88} bp/day: no long-side signal); Rank IC [-0.0347, -0.0201, -0.0233]; long bp [1.57, -2.55, -0.88]; turnover 0.109
  [N195] INSIDE_DAY_FREQ60 = ts_mean(((high < delay(high, 1)) * (low > delay(low, 1))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0, -0.0055, -0.0013]
  [N195] OUTSIDE_DAY_FREQ60 = ts_mean(((high > delay(high, 1)) * (low < delay(low, 1))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0017, -0.0048, -0.0042]
  [N195] INSIDE_MINUS_OUTSIDE120 = (ts_mean(((high < delay(high, 1)) * (low > delay(low, 1))), 120) - ts_mean(((high > delay(high, 1)) * (low < delay(low, 1))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0035, -0.0031, 0.0002]
  [N196] ZERO_RET_FREQ120 = ts_mean((abs(returns) < 0.002), 120)  -> short_only (top-quintile excess {'y2019': -1.17, 'y2020': -0.05, 'y2021': -0.91} bp/day: no long-side signal); Rank IC [0.0147, 0.0153, 0.02]; long bp [-1.17, -0.05, -0.91]; turnover 0.004
  [N196] NARROW_RANGE_FREQ60 = ts_mean((((high - low) / close) < 0.015), 60)  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC [0.0066, 0.0047, 0.0242]
  [N196] ZERO_RET_SHIFT20_120 = (ts_mean((abs(returns) < 0.002), 20) - ts_mean((abs(returns) < 0.002), 120))  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [0.0112, 0.0054, 0.0093]
  [N197] VOL_PEAK_RECENCY120 = ts_argmax(volume, 120)  -> repeat (already tested in an earlier round); Rank IC [-0.0232, -0.0211, -0.0229]; long bp [2.16, 3.51, 3.9]; turnover 0.036
  [N197] VOL_TROUGH_MINUS_PEAK120 = (ts_argmin(volume, 120) - ts_argmax(volume, 120))  -> redundant (residual IC [-0.0041, 0.0022, 0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0126, 0.0159, 0.0222]; long bp [-1.11, 2.02, 6.33]; turnover 0.024
  [N197] DV_PEAK_MINUS_PRICE_PEAK60 = (ts_argmax(dollar_volume, 60) - ts_argmax(close, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0104, -0.0076, 0.0038]
  [N198] POST_LIMITUP_OVERNIGHT_LOG120 = ts_sum((delay(limit_up, 1) * (log(open) - delay(log(close), 1))), 120)  -> short_only (top-quintile excess {'y2019': -0.4, 'y2020': -1.23, 'y2021': -1.36} bp/day: no long-side signal); Rank IC [-0.023, -0.022, -0.016]; long bp [-0.4, -1.23, -1.36]; turnover 0.011
  [N198] POST_LIMITDOWN_INTRADAY120 = ts_sum((delay(limit_down, 1) * ((close - open) / open)), 120)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N198] FAILED_LIMIT_TOUCH120 = ts_sum(((high > (1.095 * delay(close, 1))) * (1 - limit_up)), 120)  -> redundant (residual IC [-0.0021, -0.0012, 0.0034] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0294, -0.0261, -0.0244]; long bp [3.11, 2.24, 1.27]; turnover 0.005
  [N199] IDIO_OVERNIGHT_Z20 = (ts_sum(demean((log(open) - delay(log(close), 1))), 20) / (ts_std(demean((log(open) - delay(log(close), 1))), 120) + 1e-12))  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC [0.0035, 0.005, 0.0128]
  [N199] IDIO_INTRADAY_ZSCORE10_120 = ts_zscore(ts_sum(demean(((close - open) / open)), 10), 120)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N199] IDIO_OVERNIGHT_SHARE_CORR60 = ts_corr(demean((log(open) - delay(log(close), 1))), (returns - mkt_ret), 60)  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [-0.0118, -0.0134, -0.0046]
  [N200] OVERNIGHT_ACCEL240 = (ts_sum((log(open) - delay(log(close), 1)), 60) - (ts_sum((log(open) - delay(log(close), 1)), 240) / 4))  -> weak (mean |Rank IC| 0.0045 < 0.015); Rank IC [0.0022, 0.0061, 0.0052]
  [N200] INTRADAY_ACCEL240 = (ts_sum(((close - open) / open), 60) - (ts_sum(((close - open) / open), 240) / 4))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N200] SESSION_ACCEL_GAP240 = ((ts_sum(((close - open) / open), 60) - (ts_sum(((close - open) / open), 240) / 4)) - (ts_sum((log(open) - delay(log(close), 1)), 60) - (ts_sum((log(open) - delay(log(close), 1)), 240) / 4)))  -> unoriginal (structural similarity 1.00 with ROC0)

== Your task (round 21) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N144 x N122: [Trend acceleration (the curvature of the price path: recent momentum against earlier momen] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
   - 1 x crossover N1 x N122: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
   - 1 x crossover N122 x N2: [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ] x [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv]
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
