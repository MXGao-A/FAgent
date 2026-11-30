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

== Library: 32 factors in 20 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N81 (explore, parent R, round 9): Trend quality, meaning how efficiently price travels from start to end of a window rather than how far it travels, separ | tried 3, accepted 0, best |IC| 0.0118
      notes: Path efficiency is weak (0.0118) and fades in 2021, the signed smooth-return ratio has raw IC -0.03 but zero residual and a negative 2020 long side, and trend R2 flips sign; trend quality is spanned by Alpha158 momentum.
  N82 (explore, parent R, round 9): Price stickiness and absorption: days on which the stock barely moves (zero-return days, tiny ranges, or heavy volume wi | tried 3, accepted 0, best |IC| 0.0170
      notes: Zero-return frequency has a stable positive raw IC (0.013-0.021) but no long side, tiny-range frequency is structurally RANGE and heavy-volume absorption is near zero; price stickiness is a short-side signal at best.
  N83 (explore, parent R, round 9): How much a stock is traded on market-wide down days relative to up days shows whether it is a liquidity source sold in p | tried 3, accepted 0, best |IC| 0.0079
      notes: Down-market volume ratio flips in 2021 and sell-off relative volume has raw IC -0.02 with positive long bp but residual near zero; trading on market down days is spanned by Alpha158 volume ratios.
  N84 (explore, parent R, round 9): Multi-day candle patterns (inside days, outside days, rising lows) describe range compression and expansion relative to  | tried 3, accepted 0, best |IC| 0.0134
      notes: Inside-day and outside-day frequencies are sign-unstable and near zero, and the higher-low balance is weak (0.0134) and decays after 2019; multi-day candle patterns carry no stable information.
  N85 (mutate, parent N44, round 9): Instead of the size of idiosyncratic moves, the timing of extreme days (how recently the worst return, best return or pe | tried 3, accepted 0, best |IC| 0.0224
      notes: Days since the worst return is unstable, days since the best return is redundant with a negative 2020 long side, and days since the volume peak was a repeat; timing of extreme days is spanned.
  N86 (mutate, parent N1, round 9): Instead of price limits, volume extremes at the low end (volume drying up relative to its recent peak) mark seller exhau | tried 3, accepted 0, best |IC| 0.0089
      notes: Volume dry-up ratios flip sign and the 120-day volume percentile has strong raw IC (-0.05) but zero residual; low-end volume extremes are captured by Alpha158 volume features.
  N87 (mutate, parent N70, round 9): Instead of volume on limit days, the location within the day's range at which the bulk of volume trades (VWAP relative t | tried 3, accepted 0, best |IC| 0.0057
      notes: VWAP position in the range is weak, and its std and the high-VWAP gap have raw IC -0.017 to -0.035 but zero residual next to VWAP_CLOSE_GAP_STD60 and RANGE; intraday volume location is exhausted.
  N88 (crossover, parent N70, round 9): After a limit-up, whether the next days trade on quiet or loud volume separates locked-in conviction (quiet follow-throu | tried 3, accepted 0, best |IC| 0.0123
      notes: Post-limit-up quiet returns and the loud-minus-quiet split are weak (<= 0.0123), and the quiet follow-through frequency is redundant with undefined long bp; follow-through volume after limits adds nothing.
  N89 (crossover, parent N44, round 9): Changes in a stock's idiosyncratic share of risk, and idiosyncratic overshoot measured over a medium horizon against the | tried 3, accepted 0, best |IC| 0.0029
      notes: Changes in idiosyncratic share, index-relative 40-day z-scores and 60-day scaled idio drift all have raw IC -0.02 to -0.037 but residuals near zero with mixed signs; medium-horizon idio overshoot is saturated by IDIO_CUM_ZSCORE20_120 and IDIO_SHARE60.
  N90 (crossover, parent N1, round 9): Stocks with a recent history of price-limit events behave differently on quiet days: quiet drift after limit-downs refle | tried 3, accepted 0, best |IC| 0.0111
      notes: Quiet-day drift after limit-downs or excluding limits is weak (positive IC 0.008-0.011), and the limit x quiet-return interaction is zero; quiet drift around limits is not usable.
  N91 (explore, parent R, round 10): Asymmetric co-movement with the market (higher correlation in down markets than up markets, and co-skewness with squared | tried 3, accepted 0, best |IC| 0.0026
      notes: Downside-minus-upside correlation, co-skewness and down-market relative return all have |IC| < 0.006 with sign flips; asymmetric market co-movement carries no usable information.
  N92 (explore, parent R, round 10): The spread between the equal-weighted pool return and the benchmark index return is a small-cap style factor; a stock's  | tried 3, accepted 0, best |IC| 0.0062
      notes: Correlation with the pool-minus-index size spread is near zero and sign-unstable (best 0.0062); small-cap style exposure does not predict next-day relative returns.
  N93 (explore, parent R, round 10): The asymmetry of the return distribution over half a year (downside semi-deviation share, tail asymmetry, balance of lar | tried 3, accepted 0, best |IC| 0.0190
      notes: Downside semi-deviation share was a repeat, tail quantile asymmetry is weak (0.0133) and big-move balance has positive raw IC 0.02 but a negative 2020 long side and residual near zero; half-year return asymmetry is spanned.
  N94 (explore, parent R, round 10): The lead-lag between volume and volatility shows whether trading is informed (volume leads price moves) or reactive (vol | tried 3, accepted 0, best |IC| 0.0138
      notes: Volume-leads-volatility is just below threshold (0.0138) and the volume/|return| correlations flip sign; volume-volatility lead-lag is not stable.
  N95 (mutate, parent N44, round 10): Instead of short-term idiosyncratic overshoot, a stock's relative performance during rare market-wide panic and euphoria | tried 3, accepted 0, best |IC| 0.0071
      notes: Relative performance on panic and euphoria days is weak or sign-unstable (|IC| <= 0.012), probably because such days are too rare in a 250-day window.
  N96 (mutate, parent N1, round 10): Instead of price-limit events, the concentration of trading and price movement in a few days (volume Herfindahl, jump sh | tried 3, accepted 0, best |IC| 0.0049
      notes: Volume HHI, jump share of variance and max-day dollar-volume share have raw IC -0.024 to -0.039 with positive long bp, but residuals are near zero or mixed-signed; concentration of activity is spanned by volatility and volume-ratio features.
  N97 (mutate, parent N70, round 10): Instead of volume around limit days, the calendar seasonality of volume and volatility (same weekday and same position i | tried 3, accepted 0, best |IC| 0.0039
      notes: Weekday and monthly seasonality of volume, absolute returns and returns are all near zero (<= 0.004); calendar seasonality beyond WEEKLY_SEASON5 is empty.
  N98 (crossover, parent N70, round 10): Limit-ups sealed from the open (one-price boards driven by overnight news) differ from boards built intraday by day trad | tried 3, accepted 0, best |IC| 0.0124
      notes: Intraday-built board share has good raw IC (-0.036) and long bp but residual flips sign in 2020, sealed boards are weak, and gap-up volume jumps are redundant; board type adds nothing beyond LIMITUP_FREQ60.
  N99 (crossover, parent N1, round 10): Price-limit events mean different things for market-synchronous stocks (theme or sector-wide limits) and idiosyncratic s | tried 3, accepted 0, best |IC| 0.0101
      notes: Limit x beta interactions are weak (0.0068) or structurally identical to LIMITUP_FREQ60, and post-limit index-relative return is weak (0.0101); market synchrony of limits is uninformative.
  N100 (crossover, parent N44, round 10): Whether a stock's idiosyncratic shocks and its market co-movement are realised during the trading session or overnight t | tried 3, accepted 0, best |IC| 0.0084
      notes: Intraday beta gap is weak, and the idiosyncratic intraday agreement and intraday idio z-score have strong raw IC (-0.04/-0.05) but zero residual; the session split of idiosyncratic shocks is spanned by ROC0 and IDIO factors.
  N101 (explore, parent R, round 11): Price impact per unit of traded value (Amihud illiquidity), its recent change and its asymmetry between down and up days | tried 3, accepted 0, best |IC| 0.0069
      notes: Amihud level is sign-unstable (IC near 0), the 20/120 shift has positive raw IC 0.017-0.026 but residual flips sign and long bp is negative in 2019-2020, and down/up asymmetry is weak; price impact per traded value is spanned by volume and volatility features.
  N102 (explore, parent R, round 11): Volatility regimes measured across very different time scales (two weeks against a full year) and the instability of vol | tried 3, accepted 0, best |IC| 0.0362
      notes: Short-vs-annual volatility regime and 5/120 range compression have strong stable raw IC (-0.03 to -0.04) but negative 2020 long side (short_only); vol-of-vol is weak; volatility regimes only identify losers.
  N103 (explore, parent R, round 11): Slow shifts in trading attention over a full year (traded value now against its annual level, the trend of liquidity and | tried 3, accepted 0, best |IC| 0.0042
      notes: Annual dollar-volume shifts, trends and rank drift reach raw IC -0.03 but residuals are near zero with mixed signs and 2020 long bp is negative; slow attention shifts are spanned by Alpha158 volume ratios.
  N104 (explore, parent R, round 11): Long-window intraday structure, specifically the balance of lower versus upper shadows and how often the stock breaks th | tried 3, accepted 0, best |IC| 0.0176
      notes: Lower-minus-upper shadow balance has a stable positive raw IC (~0.018) but no long side, while close breaks and opens at the extreme are weak; long-window shadow structure is a short-side signal.
  N105 (mutate, parent N44, round 11): Instead of the size of idiosyncratic return overshoot, the outcome of tests of the 20-day trading range (intraday breaks | tried 3, accepted 0, best |IC| 0.0071
      notes: Failed breakouts, failed breakdowns and their balance all change sign across years (|IC| <= 0.016); 20-day range tests carry no stable information.
  N106 (mutate, parent N1, round 11): Instead of price-limit closes, trading suspensions and resumptions are a different constrained-price-discovery event: in | tried 3, accepted 0, best |IC| 0.0086
      notes: Suspension counts are weak (0.0086) and decay, post-resume returns are mostly missing in CSI 1000, and the resume volume jump exceeded the look-back limit; suspension events are too rare to use.
  N107 (mutate, parent N70, round 11): Instead of volume around limit days, the persistence of trading volume itself (how strongly today's volume depends on ye | tried 3, accepted 0, best |IC| 0.0136
      notes: Volume autocorrelation and its change are just below threshold (0.013-0.014) with a fading 2021, and 5-day dollar-volume autocorrelation is unstable; volume persistence is weak.
  N108 (crossover, parent N44, round 11): Idiosyncratic overshoot scaled by idiosyncratic risk is most informative on days with abnormal volume or right after lim | tried 3, accepted 0, best |IC| 0.0152
      notes: Idio overshoot scaled by risk on limit or spike days is short-only or redundant (residual near zero), and volume-weighted idio z-score has raw IC -0.05 but no residual; event-conditioned idio overshoot is saturated.
  N109 (crossover, parent N1, round 11): Extreme moves and limit events carry different information depending on whether they go with or against the market: stro | tried 3, accepted 0, best |IC| 0.0146
      notes: Strong-day-on-weak-breadth frequency has raw IC -0.036 but zero residual and undefined long side, limit-down-on-up-market share is just below threshold (0.0146), and limit-index correlation is weak; market-conditioned extremes add nothing.
  N110 (crossover, parent N70, round 11): Volume behaviour around limit-up boards combined with market co-movement: boards on heavy volume during weak-breadth day | tried 3, accepted 0, best |IC| 0.0240
      notes: Post-limit market correlation has positive raw IC 0.024-0.038 with good long bp (~5) but residual mixed-sign, weak-breadth limit volume is redundant and limit attention rank is short-only; limit x market combinations are spanned by LIMITUP_FREQ60.
  N111 (explore, parent R, round 12): Medium-to-long horizon (12-minus-1 month) momentum, a time scale beyond Alpha158's 60-day windows, captures slow diffusi | tried 3, accepted 0, best |IC| 0.0084
  N112 (explore, parent R, round 12): Whether a stock's trading activity is driven by market-wide moves or by its own news (the correlation of its traded valu | tried 3, accepted 0, best |IC| 0.0138
  N113 (explore, parent R, round 12): The day AFTER an abnormal-volume news day reveals whether the market under- or over-reacted: post-news drift in the same | tried 3, accepted 0, best |IC| 0.0067
  N114 (explore, parent R, round 12): Anchoring to the 52-week high and low makes investors under-react near the annual high and over-sell far from it; the an | tried 3, accepted 0, best |IC| 0.0240
  N115 (mutate, parent N44, round 12): Instead of the size of idiosyncratic overshoot, the frequency with which a stock beats the market over a year (hit rate) | tried 3, accepted 0, best |IC| 0.0053
  N116 (mutate, parent N1, round 12): Instead of closes at the price limit, large intraday swings that do not reach the limit (intraday crashes from the high  | tried 3, accepted 0, best |IC| 0.0017
  N117 (mutate, parent N70, round 12): Instead of volume on limit days, the shape of a stock's volume distribution over half a year (skew, upper tail and floor | tried 3, accepted 0, best |IC| 0.0034
  N118 (crossover, parent N44, round 12): Market-relative (cross-sectionally ranked) overnight and intraday returns, and the gap between them, isolate idiosyncrat | tried 3, accepted 0, best |IC| 0.0061
  N119 (crossover, parent N2, round 12): How a stock's overnight and intraday returns respond to the previous day's market move measures delayed price adjustment | tried 3, accepted 0, best |IC| 0.0140
  N120 (crossover, parent N1, round 12): Price-limit outcomes combined with the overnight gap reveal whether overnight news was confirmed in the session: big gap | tried 3, accepted 0, best |IC| 0.0023

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  (open - delay(close, 1))
  (open / delay(close, 1))
  (ts_sum(volume, 60) + 1e-12)
  (volume < ts_mean(volume, 20))
  log((age + 1))
  log((close / open))
  log((dollar_volume + 1))
  log((open / delay(close, 1)))
  log((volume + 1))
  ts_std((returns - mkt_ret), 120)

== Ledger: 360 candidates: redundant 121, weak 94, unstable 81, short_only 33, accepted 12, unoriginal 11, repeat 4, empty 2, too_complex 1, invalid 1 ==

== Previous round (12) ==
  [N111] MOM12_1 = ((delay(close, 20) / delay(close, 240)) - 1)  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [0.0076, 0.0152, 0.0024]
  [N111] IDIO_MOM12_1 = delay(ts_sum((returns - mkt_ret), 220), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0065, 0.0108, -0.0031]
  [N111] IDIO_SHARPE12_1 = (delay(ts_sum((returns - mkt_ret), 220), 20) / (ts_std((returns - mkt_ret), 240) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0048, 0.0082, -0.0062]
  [N112] DV_MKTABS_CORR120 = ts_corr(log((dollar_volume + 1)), abs(mkt_ret), 120)  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [0.0315, 0.0084, 0.0015]
  [N112] DV_BREADTH_CORR120 = ts_corr(log((dollar_volume + 1)), mkt_breadth, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.021, 0.0166, -0.0169]
  [N112] DV_IDIOABS_CORR120 = ts_corr(log((dollar_volume + 1)), abs((returns - mkt_ret)), 120)  -> weak (mean |Rank IC| 0.0066 < 0.015); Rank IC [-0.0064, -0.0078, -0.0056]
  [N113] POST_SPIKE_DRIFT120 = ts_mean(where((delay(volume, 1) > (2.5 * delay(ts_mean(volume, 60), 1))), (returns - mkt_ret), 0), 120)  -> weak (mean |Rank IC| 0.0067 < 0.015); Rank IC [-0.0069, -0.0022, -0.0111]
  [N113] SPIKE_DAY_SIGN120 = ts_mean(where((volume > (2.5 * ts_mean(volume, 60))), sign((returns - mkt_ret)), 0), 120)  -> redundant (residual IC [-0.0048, -0.0039, -0.0006] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.023, -0.0155, -0.0129]; long bp [1.73, 2.01, 2.8]; turnover 0.009
  [N113] SPIKE_FOLLOWTHROUGH120 = ts_mean(where((delay(volume, 1) > (2.5 * delay(ts_mean(volume, 60), 1))), (sign(returns) * sign(delay(returns, 1))), 0), 120)  -> weak (mean |Rank IC| 0.0043 < 0.015); Rank IC [-0.0043, -0.0048, -0.0039]
  [N114] HIGH52_PROX = ((close / ts_max(high, 250)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.0128, 0.0024]
  [N114] LOW52_DIST = ((close / ts_min(low, 250)) - 1)  -> short_only (top-quintile excess {'y2019': 0.54, 'y2020': -4.75, 'y2021': 1.58} bp/day: no long-side signal); Rank IC [-0.0308, -0.0131, -0.0281]; long bp [0.54, -4.75, 1.58]; turnover 0.01
  [N114] DAYS_SINCE_HIGH250 = ts_argmax(close, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0069, 0.0031, -0.0023]
  [N115] OUTPERF_FREQ250 = ts_mean((returns > mkt_ret), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0066, 0.0142, -0.0048]
  [N115] OUTPERF_FREQ_SHIFT20_250 = (ts_mean((returns > mkt_ret), 20) - ts_mean((returns > mkt_ret), 250))  -> redundant (residual IC [-0.0022, -0.005, -0.0043] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0312, -0.0208, -0.0176]; long bp [1.82, -1.1, 0.61]; turnover 0.06
  [N115] HIT_MINUS_MAG120 = (rank(ts_mean((returns > mkt_ret), 120)) - rank(ts_sum((returns - mkt_ret), 120)))  -> redundant (residual IC [-0.0001, 0.0023, 0.0036] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.023, 0.0171, 0.0122]; long bp [2.41, -2.07, 3.03]; turnover 0.014
  [N116] INTRADAY_CRASH120 = ts_mean((close < (0.93 * high)), 120)  -> redundant (residual IC [-0.0043, 0.0011, 0.0036] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0292, -0.028, -0.0225]; long bp [0.57, 2.96, -0.58]; turnover 0.004
  [N116] V_RECOVERY120 = ts_mean(((low < (0.96 * delay(close, 1))) * (close > delay(close, 1))), 120)  -> redundant (residual IC [-0.0031, 0.0027, -0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0303, -0.0266, -0.024]; long bp [10.17, 4.26, nan]; turnover 0.005
  [N116] DIP_TAIL120 = ts_quantile((low / delay(close, 1)), 120, 0.1)  -> redundant (residual IC [0.0085, -0.0042, 0.0007] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0324, 0.0281, 0.0277]; long bp [-0.02, 2.01, -0.76]; turnover 0.002
  [N117] DV_SKEW120 = ts_skew(log((dollar_volume + 1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0035, -0.0055, 0.003]
  [N117] VOL_TAIL_RATIO120 = (ts_quantile(volume, 120, 0.9) / (ts_median(volume, 120) + 1))  -> redundant (residual IC [-0.0042, -0.0064, 0.0005] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0191, -0.0249, -0.0082]; long bp [6.06, 6.53, 2.29]; turnover 0.005
  [N117] VOL_FLOOR_RATIO120 = (ts_quantile(volume, 120, 0.1) / (ts_median(volume, 120) + 1))  -> redundant (residual IC [0.0091, 0.0027, -0.0058] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0232, 0.0206, 0.008]; long bp [5.57, 4.54, -0.91]; turnover 0.004
  [N118] OVN_RANK_MEAN60 = ts_mean(rank((log(open) - delay(log(close), 1))), 60)  -> redundant (residual IC [0.003, 0.0091, -0.0003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0229, 0.0222, 0.0127]; long bp [2.6, 6.37, 2.69]; turnover 0.011
  [N118] OVN_RANK_SHIFT20_120 = (ts_mean(rank((log(open) - delay(log(close), 1))), 20) - ts_mean(rank((log(open) - delay(log(close), 1))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0059, -0.0, 0.0124]
  [N118] INTRA_OVN_RANK_GAP60 = ts_mean((rank((close / open)) - rank((log(open) - delay(log(close), 1)))), 60)  -> redundant (residual IC [0.001, -0.0057, -0.0004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0244, -0.02, -0.0163]; long bp [3.27, 3.94, 2.59]; turnover 0.012
  [N119] OVN_LAGMKT_CORR120 = ts_corr((log(open) - delay(log(close), 1)), delay(mkt_ret, 1), 120)  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [-0.016, -0.0076, -0.0069]
  [N119] INTRA_LAGIDX_CORR120 = ts_corr((close / open), delay(index_ret, 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0014, -0.0109, 0.0091]
  [N119] OVN_BREADTH_CORR120 = ts_corr((log(open) - delay(log(close), 1)), mkt_breadth, 120)  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [0.0239, 0.0149, 0.0031]
  [N120] GAPUP_FAIL120 = ts_mean(((open > (1.05 * delay(close, 1))) * (1 - limit_up)), 120)  -> redundant (residual IC [0.0044, -0.0059, -0.0003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0169, -0.0206, -0.0127]; long bp [nan, nan, nan]; turnover 0.009
  [N120] LIMITUP_FROM_DOWN_OPEN120 = ts_mean((limit_up * (open < delay(close, 1))), 120)  -> redundant (residual IC [-0.0055, 0.0012, 0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0325, -0.0255, -0.0176]; long bp [nan, nan, nan]; turnover 0.008
  [N120] GAPDOWN_LIFTED120 = ts_mean((((open < (0.97 * delay(close, 1))) * (close > open)) * (1 - limit_down)), 120)  -> redundant (residual IC [0.0001, -0.0086, 0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0256, -0.0312, -0.0171]; long bp [-2.09, 0.64, nan]; turnover 0.007

== Your task (round 13) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N44 x N41: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [Returns earned on quiet (below-normal volume) days come from slow information diffusion an]
   - 1 x crossover N1 x N2: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv]
   - 1 x crossover N44 x N70: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [How much of a stock's volume is concentrated on limit days, and whether volume explodes th]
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
