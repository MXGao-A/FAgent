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

== Library: 35 factors in 23 families (family size, representative, stats) ==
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
  [1] NONLIMIT_MOM240 = ts_sum(where(((limit_up + limit_down) > 0), 0, (returns - mkt_ret)), 240) | Rank IC [0.0156, 0.0247, 0.0051] | long bp [3.58, 9.17, 3.71] | turnover 0.004 | residual IC [0.0113, 0.0154, 0.0094]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Down-market idio resilience and up-market capture are near zero or flip sign (|IC| <= 0.009); asymmetric capture of market moves carries no stable signal.
  N202 (explore, parent R, round 21): Within CSI 1000 the cap-weighted index minus the equal-weighted pool is a large-versus-small style return; a stock's exp | tried 3, accepted 0, best |IC| 0.0117
      notes: Exposure to the large-minus-small style return flips sign in 2021 and its 20/120 shift is weak (0.0117); size-style beta is unstable.
  N203 (explore, parent R, round 21): The structure of volatility regimes (how unstable volatility is, how strongly shocks cluster, and how much intraday nois | tried 3, accepted 0, best |IC| 0.0159
      notes: Vol-of-vol (0.011) and range-to-close-vol (0.011) are weak and abs-return autocorrelation was a repeat with negative 2021 long bp; volatility-regime structure adds nothing.
  N204 (explore, parent R, round 21): Liquidity resilience: how strongly a stock's price range reacts to its trading volume (its price impact elasticity) show | tried 3, accepted 0, best |IC| 0.0025
      notes: Range-volume elasticity has decent raw IC (0.02-0.034) and long bp but all residuals are ~0; price impact elasticity is spanned by Alpha158 range and volume features.
  N205 (mutate, parent N44, round 21): Instead of the size of idiosyncratic moves, going against the crowd: how often a stock rises when market breadth is very | tried 3, accepted 0, best |IC| 0.0049
      notes: Rising on low-breadth days has raw IC ~-0.02 but a mixed residual and negative 2020 long bp; contrarian-to-crowd behaviour is spanned.
  N206 (mutate, parent N1, round 21): Instead of regulatory limit closes, the stock's habitual next-day response to its own large moves (over 5%): whether big | tried 3, accepted 0, best |IC| 0.0148
      notes: Next-day idio response after big up moves is just below threshold (0.0148), after big down moves flips sign; habitual follow-through is weak.
  N207 (mutate, parent N70, round 21): Instead of volume on limit days, the share of a stock's volume traded on market down days and on days with collapsing br | tried 3, accepted 0, best |IC| 0.0052
      notes: Volume share on market-down or low-breadth days flips sign or is weak (<= 0.012); market-conditioned volume allocation has no signal.
  N208 (crossover, parent N144, round 21): Acceleration of volume-confirmed relative strength: when the cross-sectional coupling of strong returns with heavy relat | tried 3, accepted 0, best |IC| 0.0131
      notes: Shifts and slopes of rank return x rank volume coupling are redundant or weak with negative long bp in 2020-2021; volume-confirmed strength acceleration is spanned.
  N209 (crossover, parent N1, round 21): Limit events read through cross-sectional volume ranks: limit-downs on high relative volume (capitulation), follow-throu | tried 3, accepted 0, best |IC| 0.0201
      notes: Limit-down volume rank is weak, post-limit-up return-minus-volume is short_only and net limit dollar-volume rank is redundant; volume ranks on limit days do not add a long side.
  N210 (crossover, parent N122, round 21): Whether abnormal volume comes with the overnight gap or with the drift from the open to VWAP during the session shows wh | tried 3, accepted 0, best |IC| 0.0138
      notes: Gap-volume correlation is weak (0.004), open-to-VWAP volume correlation is redundant and their gap is just below threshold (0.0138); session-split volume coupling fails.
  N211 (explore, parent R, round 22): Small caps incorporate market-wide news with a lag: stocks whose returns load on yesterday's market return are slow to p | tried 3, accepted 0, best |IC| 0.0072
  N212 (explore, parent R, round 22): Anchoring on the 52-week high: investors under-react to news when price is near its yearly high and over-sell stocks far | tried 3, accepted 0, best |IC| 0.0048
  N213 (explore, parent R, round 22): Trading suspensions are information events (restructurings, announcements); stocks with recent or frequent suspensions c | tried 3, accepted 0, best |IC| 0.0113
  N214 (explore, parent R, round 22): How often the day's range straddles the previous close (two-sided trading around yesterday's anchor) measures disagreeme | tried 3, accepted 0, best |IC| 0.0113
  N215 (mutate, parent N44, round 22): Instead of short-term idio overshoot, the consistency of a stock's daily cross-sectional standing over half a year (mean | tried 3, accepted 0, best |IC| 0.0102
  N216 (mutate, parent N1, round 22): Instead of extreme limit closes, the composition of variance: how much of a stock's total squared return comes from down | tried 3, accepted 0, best |IC| 0.0047
  N217 (mutate, parent N70, round 22): Instead of volume on limit days, the stock-level predictive link between yesterday's abnormal volume and today's return  | tried 3, accepted 0, best |IC| 0.0000
  N218 (crossover, parent N44, round 22): Idiosyncratic overshoot measured on VWAP-to-VWAP returns (the average traded price rather than the noisy close) and the  | tried 3, accepted 0, best |IC| 0.0294
  N219 (crossover, parent N1, round 22): Long-horizon momentum built only from non-limit days is the clean trend, while momentum delivered through limit-up days  | tried 3, accepted 1, best |IC| 0.0125
  N220 (crossover, parent N70, round 22): Acceleration of cross-sectional attention (traded-value rank now versus the past year) interacts with price acceleration | tried 3, accepted 0, best |IC| 0.0201

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((close / vwap) - 1)
  ((high - low) + 1e-12)
  (abs(returns) / (dollar_volume + 1))
  (log(open) - delay(log(close), 1))
  (open - delay(close, 1))
  (open / delay(close, 1))
  (ts_std(returns, 60) + 1e-12)
  (volume / ts_mean(volume, 20))
  (volume / ts_mean(volume, 60))
  (volume < ts_mean(volume, 20))
  delay(log(close), 1)
  log((close / open))
  ts_std((returns - mkt_ret), 120)
  ts_std((returns - mkt_ret), 60)

== Ledger: 660 candidates: weak 200, redundant 187, unstable 143, short_only 58, unoriginal 26, repeat 20, accepted 15, empty 5, too_complex 3, invalid 3 ==

== Previous round (22) ==
  [N211] LAG_MKT_LOAD120 = ts_corr(returns, delay(mkt_ret, 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0089, -0.0122, 0.0046]
  [N211] LEAD_MKT_CORR120 = ts_corr(delay(returns, 1), mkt_ret, 120)  -> weak (mean |Rank IC| 0.0048 < 0.015); Rank IC [0.0055, 0.007, 0.0019]
  [N211] LEAD_MINUS_LAG120 = (ts_corr(delay(returns, 1), index_ret, 120) - ts_corr(returns, delay(index_ret, 1), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0109, 0.0135, -0.0029]
  [N212] HIGH250_PROXIMITY = ((close / ts_max(high, 250)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.0128, 0.0024]
  [N212] DAYS_SINCE_HIGH250 = ts_argmax(high, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0083, 0.0029, -0.0021]
  [N212] HIGH250_VS_HIGH60 = ((ts_max(high, 60) / ts_max(high, 250)) - 1)  -> weak (mean |Rank IC| 0.0048 < 0.015); Rank IC [0.0004, 0.0095, 0.0046]
  [N213] SUSP_FREQ250 = ts_sum(suspended, 250)  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [-0.0161, -0.0066, -0.003]
  [N213] POST_RESUME_RET60 = ts_sum(where((delay(suspended, 1) > 0), (returns - mkt_ret), 0), 60)  -> empty (constant or mostly missing on the training period)
  [N213] RECENT_SUSP_SHARE = (ts_sum(suspended, 20) / (ts_sum(suspended, 250) + 1))  -> weak (mean |Rank IC| 0.0113 < 0.015); Rank IC [-0.0168, -0.0116, -0.0056]
  [N214] PRIORCLOSE_STRADDLE60 = ts_mean(((low < delay(close, 1)) * (high > delay(close, 1))), 60)  -> weak (mean |Rank IC| 0.0113 < 0.015); Rank IC [0.0151, 0.0119, 0.0069]
  [N214] ABOVE_PRIORCLOSE_ALLDAY60 = (ts_mean((low > delay(close, 1)), 60) - ts_mean((high < delay(close, 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0102, 0.0078, -0.0011]
  [N214] STRADDLE_SHIFT10_120 = (ts_mean(((low < delay(close, 1)) * (high > delay(close, 1))), 10) - ts_mean(((low < delay(close, 1)) * (high > delay(close, 1))), 120))  -> weak (mean |Rank IC| 0.0050 < 0.015); Rank IC [0.008, 0.0008, 0.0062]
  [N215] MEAN_DAILY_RANK120 = ts_mean(rank(returns), 120)  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [0.009, 0.0171, 0.0044]
  [N215] IDIO_SHARPE250_SKIP20 = delay((ts_mean((returns - mkt_ret), 230) / (ts_std((returns - mkt_ret), 230) + 1e-06)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0046, 0.008, -0.0053]
  [N215] RANK_WINRATE_GAP120 = (ts_mean((rank(returns) > 0.5), 120) - ts_mean(rank(returns), 120))  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [-0.009, -0.0171, -0.0044]
  [N216] DOWN_SEMIVAR_SHARE120 = (ts_sum(signed_power(min(returns, 0), 2), 120) / (ts_sum(signed_power(returns, 2), 120) + 1e-08))  -> weak (mean |Rank IC| 0.0039 < 0.015); Rank IC [0.0065, 0.003, 0.0022]
  [N216] DOWN_SEMIVAR_SHIFT20_120 = ((ts_sum(signed_power(min(returns, 0), 2), 20) / (ts_sum(signed_power(returns, 2), 20) + 1e-08)) - (ts_sum(signed_power(min(returns, 0), 2), 120) / (ts_sum(signed_power(returns, 2), 120) + 1e-08)))  -> weak (mean |Rank IC| 0.0023 < 0.015); Rank IC [-0.0041, -0.0013, -0.0015]
  [N216] IDIO_DOWN_SEMIVAR_SHARE120 = (ts_sum(signed_power(min((returns - mkt_ret), 0), 2), 120) / (ts_sum(signed_power((returns - mkt_ret), 2), 120) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0056, -0.009, 0.0005]
  [N217] LAGVOL_RET_CORR120 = ts_corr(delay((volume / ts_mean(volume, 10)), 1), returns, 120)  -> unoriginal (structural similarity 1.00 with VRATIO10)
  [N217] LAGVOLRET_RET_CORR120 = ts_corr(delay((returns * (volume / ts_mean(volume, 10))), 1), returns, 120)  -> unoriginal (structural similarity 1.00 with VRATIO10)
  [N217] LAGVOL_ABSRET_CORR120 = ts_corr(delay((volume / ts_mean(volume, 10)), 1), abs(returns), 120)  -> unoriginal (structural similarity 1.00 with VRATIO10)
  [N218] VWAP_IDIO_OVERSHOOT5 = (ts_sum(((vwap / delay(vwap, 1)) - (1 + mkt_ret)), 5) / (ts_std((returns - mkt_ret), 120) + 1e-06))  -> short_only (top-quintile excess {'y2019': -0.82, 'y2020': -1.64, 'y2021': 0.46} bp/day: no long-side signal); Rank IC [-0.0369, -0.0286, -0.0227]; long bp [-0.82, -1.64, 0.46]; turnover 0.201
  [N218] GAP_SHARE_OF_IDIO60 = (ts_sum(abs(((open - delay(close, 1)) / delay(close, 1))), 60) / (ts_sum(abs((returns - mkt_ret)), 60) + 1e-06))  -> weak (mean |Rank IC| 0.0037 < 0.015); Rank IC [0.008, 0.0002, 0.0029]
  [N218] CLOSE_MINUS_VWAP_IDIO20 = (ts_sum((returns - mkt_ret), 20) - ts_sum(((vwap / delay(vwap, 1)) - (1 + mkt_ret)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0017, -0.0096, -0.0178]
  [N219] NONLIMIT_MOM240 = ts_sum(where(((limit_up + limit_down) > 0), 0, (returns - mkt_ret)), 240)  -> accepted; Rank IC [0.0156, 0.0247, 0.0051]; long bp [3.58, 9.17, 3.71]; turnover 0.004; residual IC [0.0113, 0.0154, 0.0094]
  [N219] LIMIT_SHARE_OF_MOVE240 = (ts_sum((limit_up * returns), 240) / (ts_sum(abs(returns), 240) + 1e-06))  -> redundant (residual IC [0.0, 0.003, -0.0003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0365, -0.0351, -0.0198]; long bp [2.62, 4.5, 2.65]; turnover 0.003
  [N219] CLEAN_MOM_NOLIMIT120 = (rank(ts_sum((returns - mkt_ret), 120)) * (ts_sum(limit_up, 120) < 1))  -> weak (mean |Rank IC| 0.0125 < 0.015); Rank IC [-0.017, -0.0056, -0.0148]
  [N220] DVRANK_ACCEL20_240 = (ts_mean(rank(dollar_volume), 20) - ts_mean(rank(dollar_volume), 240))  -> redundant (residual IC [-0.0039, 0.0042, -0.0003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.031, -0.0205, -0.0287]; long bp [2.48, -3.14, 1.93]; turnover 0.003
  [N220] PRICE_MINUS_ATTENTION_ACCEL = (rank(log((close / delay(close, 60)))) - rank((ts_mean(dollar_volume, 60) / (ts_mean(dollar_volume, 240) + 1))))  -> weak (mean |Rank IC| 0.0065 < 0.015); Rank IC [-0.0131, -0.0026, -0.0038]
  [N220] LIMIT_DV_SHARE_X_DVACCEL = ((ts_sum(where((limit_up > 0), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1)) * rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1))))  -> short_only (top-quintile excess {'y2019': 1.17, 'y2020': -3.28, 'y2021': -0.9} bp/day: no long-side signal); Rank IC [-0.0253, -0.0164, -0.0185]; long bp [1.17, -3.28, -0.9]; turnover 0.022

== Your task (round 23) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N44 x N122: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
   - 1 x crossover N1 x N122: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
   - 1 x crossover N1 x N70: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [How much of a stock's volume is concentrated on limit days, and whether volume explodes th]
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
