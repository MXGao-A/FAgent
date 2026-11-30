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
      notes: VWAP position in the range flips sign (60d) or is weak (10/120 shift 0.0126); its 60d std has stable raw IC ~-0.019 but a residual with mixed signs. VWAP-in-range location is spanned.
  N192 (explore, parent R, round 20): Returns show monthly seasonality: a stock tends to repeat its relative performance at the same point of the monthly cycl | tried 3, accepted 0, best |IC| 0.0023
      notes: Monthly-lag seasonality on raw and idio returns flips sign (|IC| ~0.005) and the intraday weekly version broke the size limit; monthly seasonality carries no signal.
  N193 (explore, parent R, round 20): Frog-in-the-pan: a price move built from many small same-direction days (continuous information) is underreacted to and  | tried 3, accepted 0, best |IC| 0.0144
      notes: Frog-in-the-pan discreteness is weak (0.005-0.014) in raw, idio and momentum-interaction forms; information continuity adds nothing.
  N194 (explore, parent R, round 20): The asymmetry of intraday excursions away from the open (how far price is pushed up versus down after the open), average | tried 3, accepted 0, best |IC| 0.0260
      notes: Open-excursion balance and down-excursion std have strong raw IC (~-0.03) but residuals ~0, and the 10/120 shift is short_only; intraday excursion asymmetry is spanned by the K-bar features.
  N195 (mutate, parent N44, round 20): Instead of the size of idiosyncratic returns, the bar-pattern structure of the range: inside days (range contained in th | tried 3, accepted 0, best |IC| 0.0024
      notes: Inside/outside day frequencies are ~0 and flip sign; bar-pattern containment has no signal.
  N196 (mutate, parent N1, round 20): Instead of extreme limit closes, the opposite end of the move distribution: price stickiness (days with almost no price  | tried 3, accepted 0, best |IC| 0.0167
      notes: Zero-return frequency has positive raw IC (~0.016) but negative long bp every year (short_only); narrow-range and shift versions are weak. Price stickiness only flags losers.
  N197 (mutate, parent N70, round 20): Instead of volume on limit days, the timing of activity peaks: how long ago the stock's volume peak occurred and whether | tried 3, accepted 0, best |IC| 0.0224
      notes: Volume-peak recency was a repeat, trough-minus-peak is redundant (residual mixed) and the volume/price peak gap flips sign; activity-peak timing is spanned.
  N198 (crossover, parent N1, round 20): Price-limit events are resolved differently across sessions: the overnight gap after a limit-up, the intraday follow-thr | tried 3, accepted 0, best |IC| 0.0203
      notes: Post-limit-up overnight sum is short_only, post-limit-down intraday copied ROC0 and failed limit touches are redundant despite good long bp; limit resolution by session is spanned.
  N199 (crossover, parent N44, round 20): Idiosyncratic overshoot reverts differently by session: the cross-sectionally demeaned overnight return reflects retail- | tried 3, accepted 0, best |IC| 0.0099
      notes: Demeaned overnight z-score and overnight-idio correlation are weak (0.007-0.010) and the intraday version copied ROC0; session-split idio overshoot fails.
  N200 (crossover, parent N144, round 20): Trend acceleration differs by session: acceleration built from overnight gaps reflects retail attention and reverses, wh | tried 3, accepted 0, best |IC| 0.0045
      notes: Overnight acceleration is weak (0.0045) and anything with intraday (close-open)/open is a structural copy of ROC0; session acceleration fails and intraday returns should be avoided.
  N201 (explore, parent R, round 21): Asymmetric capture of market moves: stocks that hold up on sharply falling market days but do not chase sharply rising d | tried 3, accepted 0, best |IC| 0.0089
  N202 (explore, parent R, round 21): Within CSI 1000 the cap-weighted index minus the equal-weighted pool is a large-versus-small style return; a stock's exp | tried 3, accepted 0, best |IC| 0.0117
  N203 (explore, parent R, round 21): The structure of volatility regimes (how unstable volatility is, how strongly shocks cluster, and how much intraday nois | tried 3, accepted 0, best |IC| 0.0159
  N204 (explore, parent R, round 21): Liquidity resilience: how strongly a stock's price range reacts to its trading volume (its price impact elasticity) show | tried 3, accepted 0, best |IC| 0.0025
  N205 (mutate, parent N44, round 21): Instead of the size of idiosyncratic moves, going against the crowd: how often a stock rises when market breadth is very | tried 3, accepted 0, best |IC| 0.0049
  N206 (mutate, parent N1, round 21): Instead of regulatory limit closes, the stock's habitual next-day response to its own large moves (over 5%): whether big | tried 3, accepted 0, best |IC| 0.0148
  N207 (mutate, parent N70, round 21): Instead of volume on limit days, the share of a stock's volume traded on market down days and on days with collapsing br | tried 3, accepted 0, best |IC| 0.0052
  N208 (crossover, parent N144, round 21): Acceleration of volume-confirmed relative strength: when the cross-sectional coupling of strong returns with heavy relat | tried 3, accepted 0, best |IC| 0.0131
  N209 (crossover, parent N1, round 21): Limit events read through cross-sectional volume ranks: limit-downs on high relative volume (capitulation), follow-throu | tried 3, accepted 0, best |IC| 0.0201
  N210 (crossover, parent N122, round 21): Whether abnormal volume comes with the overnight gap or with the drift from the open to VWAP during the session shows wh | tried 3, accepted 0, best |IC| 0.0138

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((close / vwap) - 1)
  ((high - low) + 1e-12)
  (abs(returns) / (dollar_volume + 1))
  (log(open) - delay(log(close), 1))
  (open / delay(close, 1))
  (ts_std(returns, 60) + 1e-12)
  (ts_sum(volume, 60) + 1e-12)
  (volume / ts_mean(volume, 20))
  (volume / ts_mean(volume, 60))
  (volume < ts_mean(volume, 20))
  delay(log(close), 1)
  log((close / open))
  log((volume + 1))
  ts_std((returns - mkt_ret), 60)

== Ledger: 630 candidates: weak 187, redundant 185, unstable 135, short_only 56, unoriginal 23, repeat 20, accepted 14, empty 4, too_complex 3, invalid 3 ==

== Previous round (21) ==
  [N201] DOWNMKT_IDIO_RESIL120 = ts_mean(where((mkt_ret < -0.01), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0006, 0.0063, 0.0005]
  [N201] UPMKT_IDIO_CAPTURE120 = ts_mean(where((mkt_ret > 0.01), (returns - mkt_ret), 0), 120)  -> weak (mean |Rank IC| 0.0089 < 0.015); Rank IC [-0.0073, -0.0096, -0.0099]
  [N201] CAPTURE_ASYM120 = (ts_mean(where((mkt_ret < -0.01), (returns - mkt_ret), 0), 120) - ts_mean(where((mkt_ret > 0.01), (returns - mkt_ret), 0), 120))  -> weak (mean |Rank IC| 0.0064 < 0.015); Rank IC [0.0045, 0.0091, 0.0057]
  [N202] SIZE_STYLE_CORR120 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0109, 0.0061, -0.0065]
  [N202] SIZE_STYLE_COV120 = ts_cov(returns, (index_ret - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0134, 0.0115, -0.001]
  [N202] SIZE_STYLE_SHIFT20_120 = (ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 20) - ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120))  -> weak (mean |Rank IC| 0.0117 < 0.015); Rank IC [-0.0167, -0.0145, -0.0039]
  [N203] VOL_OF_VOL120 = (ts_std(ts_std(returns, 5), 120) / (ts_mean(ts_std(returns, 5), 120) + 1e-12))  -> weak (mean |Rank IC| 0.0114 < 0.015); Rank IC [-0.0155, -0.0135, -0.0051]
  [N203] ABSRET_AUTOCORR60 = ts_corr(abs(returns), delay(abs(returns), 1), 60)  -> repeat (already tested in an earlier round); Rank IC [-0.0229, -0.0188, -0.0061]; long bp [4.68, 3.22, -0.43]; turnover 0.021
  [N203] RANGE_TO_CLOSEVOL60 = (ts_mean(((high - low) / close), 60) / (ts_std(returns, 60) + 0.001))  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC [0.0118, 0.0118, 0.0084]
  [N204] RANGE_LOGVOL_CORR60 = ts_corr(((high - low) / close), log((volume + 1)), 60)  -> redundant (residual IC [-0.0025, 0.003, -0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0265, -0.0215, -0.0119]; long bp [3.88, 1.9, 3.14]; turnover 0.017
  [N204] RANGE_VOL_RANKCORR60 = ts_corr(rank(((high - low) / close)), rank((volume / ts_mean(volume, 60))), 60)  -> redundant (residual IC [-0.0072, -0.0013, 0.0009] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0251, -0.0198, -0.0069]; long bp [2.2, 3.25, 0.76]; turnover 0.015
  [N204] RANGE_EXCESS_OVER_VOL10_120 = ((ts_mean(((high - low) / close), 10) / ts_mean(((high - low) / close), 120)) - (ts_mean(volume, 10) / ts_mean(volume, 120)))  -> redundant (residual IC [-0.0015, 0.0009, 0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0343, 0.0205, 0.0235]; long bp [3.8, -0.52, 0.82]; turnover 0.019
  [N205] AGAINST_CROWD_UP120 = ts_mean(where((mkt_breadth < 0.35), (returns > 0), 0), 120)  -> redundant (residual IC [-0.0013, 0.0031, -0.0027] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0216, -0.006, -0.0201]; long bp [1.28, -2.48, 3.58]; turnover 0.005
  [N205] AGAINST_CROWD_DOWN120 = ts_mean(where((mkt_breadth > 0.65), (returns < 0), 0), 120)  -> redundant (residual IC [-0.0003, 0.0012, -0.0064] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0202, -0.0077, -0.0198]; long bp [0.26, -2.35, 3.88]; turnover 0.006
  [N205] BREADTH_CONTRA_NET120 = (ts_mean(where((mkt_breadth < 0.35), (returns > 0), 0), 120) - ts_mean(where((mkt_breadth > 0.65), (returns < 0), 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0076, 0.0002, -0.0074]
  [N206] POST_BIGUP_NEXT_IDIO120 = ts_mean(where((delay(returns, 1) > 0.05), (returns - mkt_ret), 0), 120)  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC [-0.0175, -0.0139, -0.013]
  [N206] POST_BIGDOWN_NEXT_IDIO120 = ts_mean(where((delay(returns, 1) < -0.05), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0038, 0.0121, -0.0002]
  [N206] BIGMOVE_FOLLOW_NET120 = ts_mean(((sign(delay(returns, 1)) * (abs(delay(returns, 1)) > 0.05)) * (returns - mkt_ret)), 120)  -> redundant (residual IC [0.0005, -0.0033, 0.0002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0165, -0.0194, -0.0092]; long bp [1.83, 0.51, -1.38]; turnover 0.014
  [N207] MKTDOWN_VOL_SHARE120 = (ts_sum(where((mkt_ret < 0), volume, 0), 120) / (ts_sum(volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0107, -0.0124, 0.0076]
  [N207] LOWBREADTH_DV_EXCESS60 = ((ts_sum(where((mkt_breadth < 0.3), dollar_volume, 0), 60) / (ts_sum(dollar_volume, 60) + 1)) - ts_mean((mkt_breadth < 0.3), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0048, -0.0093, 0.0003]
  [N207] MKTDOWN_VOL_SHARE_SHIFT20_120 = ((ts_sum(where((mkt_ret < 0), volume, 0), 20) / (ts_sum(volume, 20) + 1)) - (ts_sum(where((mkt_ret < 0), volume, 0), 120) / (ts_sum(volume, 120) + 1)))  -> weak (mean |Rank IC| 0.0035 < 0.015); Rank IC [-0.0007, -0.0032, -0.0065]
  [N208] PV_RANKPROD_ACCEL20_120 = (ts_mean((rank(returns) * rank((volume / ts_mean(volume, 60)))), 20) - ts_mean((rank(returns) * rank((volume / ts_mean(volume, 60)))), 120))  -> redundant (residual IC [0.0041, 0.0029, -0.0018] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0265, -0.0142, -0.0174]; long bp [3.35, -1.05, 0.46]; turnover 0.071
  [N208] PV_RANKCORR_SHIFT20_120 = (ts_corr(rank(returns), rank((volume / ts_mean(volume, 60))), 20) - ts_corr(rank(returns), rank((volume / ts_mean(volume, 60))), 120))  -> weak (mean |Rank IC| 0.0131 < 0.015); Rank IC [-0.0223, -0.0068, -0.0101]
  [N208] PV_RANKPROD_SLOPE60 = ts_slope((rank(returns) * rank((volume / ts_mean(volume, 60)))), 60)  -> redundant (residual IC [0.0012, -0.0006, -0.0057] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0232, -0.0117, -0.0123]; long bp [1.98, -0.66, -1.01]; turnover 0.077
  [N209] LIMITDOWN_VOLRANK120 = ts_sum((limit_down * rank((volume / ts_mean(volume, 60)))), 120)  -> weak (mean |Rank IC| 0.0063 < 0.015); Rank IC [-0.0075, -0.0053, -0.0062]
  [N209] POSTLIMITUP_RET_MINUS_VOL120 = ts_sum((delay(limit_up, 1) * (rank(returns) - rank((volume / ts_mean(volume, 60))))), 120)  -> short_only (top-quintile excess {'y2019': -4.0, 'y2020': 5.53, 'y2021': -3.03} bp/day: no long-side signal); Rank IC [0.025, 0.0234, 0.012]; long bp [-4.0, 5.53, -3.03]; turnover 0.01
  [N209] LIMIT_NET_DVRANK120 = ts_sum(((limit_up - limit_down) * rank(dollar_volume)), 120)  -> redundant (residual IC [-0.0034, -0.0003, 0.0002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0265, -0.0223, -0.0157]; long bp [2.34, 1.17, -0.97]; turnover 0.01
  [N210] GAP_VOL_RANKCORR60 = ts_corr(rank((open / delay(close, 1))), rank((volume / ts_mean(volume, 60))), 60)  -> weak (mean |Rank IC| 0.0043 < 0.015); Rank IC [0.0036, 0.0076, 0.0018]
  [N210] OPEN_VWAP_VOL_RANKCORR60 = ts_corr(rank((vwap / open)), rank((volume / ts_mean(volume, 60))), 60)  -> redundant (residual IC [-0.002, 0.0019, 0.0001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0262, -0.0116, -0.0166]; long bp [1.12, -1.0, 2.03]; turnover 0.031
  [N210] SESSION_VOLCORR_GAP60 = (ts_corr(rank((vwap / open)), rank((volume / ts_mean(volume, 60))), 60) - ts_corr(rank((open / delay(close, 1))), rank((volume / ts_mean(volume, 60))), 60))  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [-0.0184, -0.0119, -0.011]

== Your task (round 22) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N44 x N2: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv]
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
