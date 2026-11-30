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

== Library: 33 factors in 21 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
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
  N122 (explore, parent R, round 13): Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with relative gains or losses, and  | tried 3, accepted 1, best |IC| 0.0227
  N123 (explore, parent R, round 13): Long-horizon market beta and recent shifts in market co-movement (beta and correlation now versus over a year) capture t | tried 3, accepted 0, best |IC| 0.0090
  N124 (explore, parent R, round 13): The direction of intraday probing (how far price explores above the open relative to below it) and whether wide-range da | tried 3, accepted 0, best |IC| 0.0146
  N125 (mutate, parent N44, round 13): Instead of the size of idiosyncratic overshoot, the serial memory of returns (daily and weekly autocorrelation, variance | tried 3, accepted 0, best |IC| 0.0187
  N126 (mutate, parent N1, round 13): Instead of closes at the price limit, lottery-like extreme returns below the limit (top-percentile days in the cross-sec | tried 3, accepted 0, best |IC| 0.0163
  N127 (mutate, parent N70, round 13): Instead of volume around limit days, the elasticity between volume and price range (how much the price moves per unit of | tried 3, accepted 0, best |IC| 0.0159
  N128 (crossover, parent N44, round 13): Idiosyncratic returns earned on quiet (below-normal volume) days, scaled by idiosyncratic risk, isolate slow information | tried 3, accepted 0, best |IC| 0.0110
  N129 (crossover, parent N1, round 13): The overnight and intraday returns on the day after a price-limit close show whether the constrained demand or supply sp | tried 3, accepted 0, best |IC| 0.0203
  N130 (crossover, parent N44, round 13): The share of trading volume and idiosyncratic return concentrated on extreme idiosyncratic days or limit-up days shows w | tried 3, accepted 0, best |IC| 0.0147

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

== Ledger: 390 candidates: redundant 128, weak 106, unstable 82, short_only 38, accepted 13, unoriginal 11, repeat 7, empty 3, too_complex 1, invalid 1 ==

== Previous round (13) ==
  [N121] RANK_RET_STD60 = ts_std(rank(returns), 60)  -> repeat (already tested in an earlier round); Rank IC [-0.0387, -0.0312, -0.0367]; long bp [1.6, 0.75, 2.77]; turnover 0.004
  [N121] RANK_TAIL_FREQ60 = ts_mean(((rank(returns) > 0.9) + (rank(returns) < 0.1)), 60)  -> short_only (top-quintile excess {'y2019': 1.07, 'y2020': -3.37, 'y2021': 0.83} bp/day: no long-side signal); Rank IC [0.0156, 0.0083, 0.023]; long bp [1.07, -3.37, 0.83]; turnover 0.017
  [N121] RANK_TAIL_BALANCE60 = (ts_mean((rank(returns) > 0.9), 60) - ts_mean((rank(returns) < 0.1), 60))  -> short_only (top-quintile excess {'y2019': 1.07, 'y2020': -3.37, 'y2021': 0.83} bp/day: no long-side signal); Rank IC [-0.0156, -0.0083, -0.023]; long bp [1.07, -3.37, 0.83]; turnover 0.017
  [N122] RANKVOL_RANKRET_CORR60 = ts_corr(rank(returns), rank((volume / ts_mean(volume, 20))), 60)  -> accepted; Rank IC [-0.0265, -0.0139, -0.0179]; long bp [2.55, 0.0, 1.18]; turnover 0.026; residual IC [-0.0134, -0.004, -0.0027]
  [N122] VOL_LEAD_IDIO_CORR60 = ts_corr(delay((volume / ts_mean(volume, 20)), 1), (returns - mkt_ret), 60)  -> weak (mean |Rank IC| 0.0077 < 0.015); Rank IC [-0.0162, -0.0018, -0.0052]
  [N122] DV_RANK_STD60 = ts_std(rank(dollar_volume), 60)  -> repeat (already tested in an earlier round); Rank IC [-0.0263, -0.0293, -0.0125]; long bp [2.68, 2.04, 0.2]; turnover 0.004
  [N123] BETA250 = (ts_cov(returns, mkt_ret, 250) / ((ts_std(mkt_ret, 250) * ts_std(mkt_ret, 250)) + 1e-12))  -> weak (mean |Rank IC| 0.0070 < 0.015); Rank IC [-0.0027, -0.0122, -0.0061]
  [N123] CORR_DROP20_250 = (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 250))  -> redundant (residual IC [0.0011, 0.0083, -0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0403, 0.0256, 0.0209]; long bp [6.01, 1.81, 7.31]; turnover 0.051
  [N123] BETA_SHIFT20_250 = ((ts_cov(returns, mkt_ret, 20) / ((ts_std(mkt_ret, 20) * ts_std(mkt_ret, 20)) + 1e-12)) - (ts_cov(returns, mkt_ret, 250) / ((ts_std(mkt_ret, 250) * ts_std(mkt_ret, 250)) + 1e-12)))  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC [0.0156, 0.0074, 0.004]
  [N124] UP_PROBE_SHARE60 = ts_mean(((high - open) / ((high - low) + (0.0001 * close))), 60)  -> weak (mean |Rank IC| 0.0146 < 0.015); Rank IC [-0.0125, -0.0108, -0.0205]
  [N124] RANGE_DIRECTION_CORR60 = ts_corr((high / low), (close / open), 60)  -> redundant (residual IC [-0.0033, -0.0003, -0.0012] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0308, -0.0152, -0.0248]; long bp [2.73, 0.19, 1.56]; turnover 0.023
  [N124] LOW_HOLD_FREQ60 = ts_mean((low > delay(close, 1)), 60)  -> weak (mean |Rank IC| 0.0043 < 0.015); Rank IC [-0.0036, -0.0016, -0.0077]
  [N125] VR5_120 = (ts_std(ts_sum(returns, 5), 120) / ((2.236 * ts_std(returns, 120)) + 1e-12))  -> weak (mean |Rank IC| 0.0098 < 0.015); Rank IC [-0.0146, -0.0058, -0.0089]
  [N125] IDIO_AUTOCORR120 = ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 120)  -> repeat (already tested in an earlier round); Rank IC [-0.0247, -0.0146, -0.0169]; long bp [3.71, -0.18, 1.24]; turnover 0.013
  [N125] WEEKLY_AUTOCORR240 = ts_corr(ts_sum(returns, 5), delay(ts_sum(returns, 5), 5), 240)  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC [-0.01, -0.0062, -0.0159]
  [N126] TOP5PCT_NONLIMIT_FREQ60 = ts_mean(((rank(returns) > 0.95) * (1 - limit_up)), 60)  -> empty (constant or mostly missing on the training period)
  [N126] MAX_OVER_VOL20 = (ts_max(returns, 20) / (ts_std(returns, 20) + 1e-12))  -> short_only (top-quintile excess {'y2019': 2.69, 'y2020': -5.04, 'y2021': -1.08} bp/day: no long-side signal); Rank IC [-0.0283, -0.0077, -0.0129]; long bp [2.69, -5.04, -1.08]; turnover 0.084
  [N126] MAX_MIN_ASYM20 = ((ts_max(returns, 20) + ts_min(returns, 20)) / (ts_std(returns, 20) + 1e-12))  -> redundant (residual IC [0.0044, 0.0025, -0.0005] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0376, -0.012, -0.0179]; long bp [6.46, -4.01, -1.26]; turnover 0.077
  [N127] VOL_RANGE_CORR60 = ts_corr(volume, (high / low), 60)  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [-0.0206, -0.0152, -0.0057]
  [N127] RANGE_PER_VOLSURPRISE60 = ts_mean((((high / low) - 1) / ((volume / ts_mean(volume, 60)) + 0.1)), 60)  -> short_only (top-quintile excess {'y2019': -2.5, 'y2020': 0.76, 'y2021': -1.67} bp/day: no long-side signal); Rank IC [-0.0166, -0.0134, -0.0176]; long bp [-2.5, 0.76, -1.67]; turnover 0.0
  [N127] VOL_CLOSEPOS_CORR60 = ts_corr((volume / ts_mean(volume, 20)), ((close - low) / ((high - low) + (0.0001 * close))), 60)  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [-0.0163, -0.0073, -0.0177]
  [N128] QUIET_IDIO_SCALED20 = (ts_sum(where((volume < (0.8 * ts_mean(volume, 40))), (returns - mkt_ret), 0), 20) / (ts_std((returns - mkt_ret), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0097 < 0.015); Rank IC [-0.0143, -0.0033, -0.0115]
  [N128] QUIET_LOUD_IDIO_GAP60 = ((ts_mean(where((volume < (0.8 * ts_mean(volume, 40))), (returns - mkt_ret), 0), 60) - ts_mean(where((volume > (1.25 * ts_mean(volume, 40))), (returns - mkt_ret), 0), 60)) / (ts_std((returns - mkt_ret), 60) + 1e-12))  -> redundant (residual IC [-0.0028, 0.0073, -0.0057] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0293, 0.0208, 0.0111]; long bp [2.66, 2.88, 0.51]; turnover 0.023
  [N128] QUIET_IDIO_ZSCORE20_120 = ts_zscore(ts_sum(where((volume < (0.8 * ts_mean(volume, 40))), (returns - mkt_ret), 0), 20), 120)  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [-0.0209, -0.0072, -0.0048]
  [N129] POST_LIMITUP_OVN120 = ts_mean(where((delay(limit_up, 1) > 0), (log(open) - delay(log(close), 1)), 0), 120)  -> short_only (top-quintile excess {'y2019': -0.4, 'y2020': -1.23, 'y2021': -1.36} bp/day: no long-side signal); Rank IC [-0.023, -0.022, -0.016]; long bp [-0.4, -1.23, -1.36]; turnover 0.011
  [N129] POST_LIMITUP_INTRA120 = ts_mean(where((delay(limit_up, 1) > 0), ((close / open) - 1), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0029, 0.0041, -0.008]
  [N129] POST_LIMITDOWN_OVN120 = ts_mean(where((delay(limit_down, 1) > 0), (log(open) - delay(log(close), 1)), 0), 120)  -> redundant (residual IC [0.0067, 0.0066, -0.0015] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0201, 0.0186, 0.011]; long bp [4.79, 2.84, -1.23]; turnover 0.009
  [N130] BIG_IDIO_VOL_SHARE120 = (ts_sum(where((abs((returns - mkt_ret)) > (2 * ts_std((returns - mkt_ret), 60))), volume, 0), 120) / (ts_sum(volume, 120) + 1))  -> redundant (residual IC [0.0004, 0.0012, 0.0048] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0223, -0.0186, -0.0148]; long bp [3.03, 0.75, 3.13]; turnover 0.011
  [N130] LIMITUP_IDIO_SHARE60 = (ts_sum((limit_up * (returns - mkt_ret)), 60) / (ts_sum(abs((returns - mkt_ret)), 60) + 1e-12))  -> redundant (residual IC [-0.0012, -0.0024, -0.0003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0394, -0.0345, -0.0234]; long bp [nan, 17.36, nan]; turnover 0.014
  [N130] POST_LIMITUP_IDIO_SCALED120 = (ts_mean(where((delay(limit_up, 1) > 0), (returns - mkt_ret), 0), 120) / (ts_std((returns - mkt_ret), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [-0.0171, -0.0116, -0.0153]

== Your task (round 14) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N1 x N4: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative str]
   - 1 x crossover N44 x N70: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [How much of a stock's volume is concentrated on limit days, and whether volume explodes th]
   - 1 x crossover N44 x N122: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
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
