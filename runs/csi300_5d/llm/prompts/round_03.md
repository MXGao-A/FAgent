You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 300, rebalance every 5 days, replacing up to 10 names,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
- Target: return from the OPEN of day t+1 to the close of day t+5 (5 trading days held), from factors known at the close of day t.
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

== Library: 24 factors in 11 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] RANGE = (high - low) / open | seed
        also: VOLATILITY5, VOLATILITY10, RET_VOL5
  [2] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] VOL_ABSMKT_CORR60 = ts_corr(log((volume + 1)), abs(mkt_ret), 60) | Rank IC [0.0355, 0.0068, 0.0271] | long bp [9.76, -11.38, 2.26] | turnover 0.02 | residual IC [0.005, 0.0093, 0.0177]
  [1] QUIET_HIGH52 = (rank((close / ts_max(high, 250))) - rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1)))) | Rank IC [0.0165, 0.0302, 0.0132] | long bp [-0.53, 13.38, 2.65] | turnover 0.016 | residual IC [0.0121, 0.0059, 0.0092]
  [1] FAILED_LIMITUP60 = ts_sum(((((high / delay(close, 1)) - 1) > 0.095) * (1 - limit_up)), 60) | Rank IC [-0.0147, -0.0119, -0.0245] | long bp [nan, nan, nan] | turnover 0.014 | residual IC [-0.0042, -0.0087, -0.0054]
  [1] SPIKE_DAY_RET60 = ts_sum(where((volume > (2 * ts_mean(volume, 120))), (returns - mkt_ret), 0), 60) | Rank IC [-0.0317, -0.037, -0.0212] | long bp [10.73, 0.6, 9.01] | turnover 0.02 | residual IC [-0.0008, -0.0139, -0.0018]

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Round 0 only seeded 20 short-horizon Alpha158 price/volume factors; no expansions evaluated yet, so no evidence beyond the fact that 5-20 day momentum, volume ratio, range and price-position themes are already covered.
  N1 (explore, parent R, round 1): Price-limit events (limit-up / limit-down hits) are discrete attention and order-imbalance shocks whose aftermath is not | tried 3, accepted 0, best |IC| 0.0130
      notes: Limit-up counts and recency were the most sign-stable signals (negative in all three years) but too weak (|IC| 0.011-0.013); limit-down counts are noise. Limit events may work better as interactions such as a failed limit attempt or a limit with a volume spike than as raw counts.
  N2 (explore, parent R, round 1): Stocks' systematic exposure to the market (beta, downside beta) and their risk-adjusted relative strength versus the ben | tried 3, accepted 0, best |IC| 0.0132
      notes: Beta, downside beta and information ratio all flip sign in 2021 (Y3). Plain market exposure is a regime bet, not a stable cross-sectional premium, so later market-relative ideas should be conditional, for example on down-market days, rather than full-sample exposures.
  N3 (explore, parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their ac | tried 3, accepted 0, best |IC| 0.0147
      notes: Intraday momentum is negative in all three years but weak (0.0147). Overnight momentum and the gap tug-of-war flip sign. The intraday-reversal side is the only usable part, and it probably needs market conditioning or event conditioning.
  N4 (explore, parent R, round 1): Liquidity level and liquidity trend (Amihud price impact, traded value relative to its own yearly norm) carry an illiqui | tried 3, accepted 0, best |IC| 0.0163
      notes: Amihud, liquidity trend and size-like liquidity level all flip in one year (size flips in 2021). Liquidity level is a regime-dependent size proxy. The time-series structure of volume (persistence, burstiness) has not been tested yet.
  N5 (explore, parent R, round 1): Long-horizon price information (12-1 momentum, 52-week-high proximity, yearly price rank) operates on time scales beyond | tried 3, accepted 0, best |IC| 0.0318
      notes: Best raw magnitude (12-1 momentum 0.03-0.07 in 2019-2020) but every factor reverses in 2021, the year the crowded large-cap trend unwound. Long-horizon price level alone is regime-bound, so the next step is an event-driven drift mechanism, or crowding conditioning via liquidity.
  N6 (explore, parent R, round 1): Lottery-like return distributions (extreme maximum daily return, positive skewness, co-skewness with the market) are ove | tried 3, accepted 0, best |IC| 0.0083
      notes: Lottery measures are weak or unstable. Skewness is consistently negative but only about 0.008, and max return flips. Among CSI 300 large caps, lottery demand is too small an effect.
  N7 (explore, parent R, round 1): Returns realised on high-volume days versus low-volume days, and the gain relative to the volume-weighted cost basis, se | tried 3, accepted 0, best |IC| 0.0173
      notes: High-volume-day return sum is negative in all years (mean 0.021) with positive 2019 long bp, but its residual IC is about 0, so Alpha158 volume/return features already span it at 20 days. Low-volume returns and CGO are unstable. Use longer windows or market-adjusted returns to escape the span.
  N8 (explore, parent R, round 1): Persistent intraday microstructure (close relative to VWAP, upper and lower shadows averaged over weeks) reveals late-se | tried 3, accepted 0, best |IC| 0.0130
      notes: Close-vs-VWAP over 20 days is negative in every year but weak (0.013). Shadows are unstable. A persistent close above VWAP signals mild reversal, so it may help as an ingredient but not on its own.
  N9 (explore, parent R, round 1): Volatility regimes (short versus long realised volatility, idiosyncratic volatility, downside share of volatility) predi | tried 3, accepted 0, best |IC| 0.0110
      notes: The short/long volatility ratio is negative in every year but weak (0.011). Idiosyncratic volatility and downside share flip. Volatility level is regime-dependent, and volatility structure (autocorrelation, range vs close-to-close) is untested.
  N10 (explore, parent R, round 1): Trend quality (how smooth and consistent a price path is) predicts continuation better than raw return magnitude. | tried 3, accepted 0, best |IC| 0.0126
      notes: Trend R2, efficiency and beat-market fraction swing strongly with the 2020 momentum regime and flip in 2021. Trend smoothness behaves like momentum and has the same year-3 instability.
  N11 (explore, parent R, round 2): The serial-correlation structure of a stock's returns (short-lag autocorrelation, variance ratio, gap-vs-session reversa | tried 3, accepted 0, best |IC| 0.0058
  N12 (explore, parent R, round 2): Discrete trading-activity shocks (days with volume far above the stock's half-year norm, and how recently the peak-volum | tried 3, accepted 1, best |IC| 0.0064
  N13 (explore, parent R, round 2): Failed price-limit attempts and large gaps are order-imbalance events: a stock that touches the limit-up band intraday b | tried 3, accepted 1, best |IC| 0.0064
  N14 (explore, parent R, round 2): The ratio of intraday range-based volatility to close-to-close volatility, plus the share of the daily range captured by | tried 3, accepted 0, best |IC| 0.0151
  N15 (mutate, parent N5, round 2): Instead of the long-horizon price level, drift after discrete news-like events (large overnight gaps, ideally with heavy | tried 3, accepted 0, best |IC| 0.0139
  N16 (mutate, parent N7, round 2): Whether a stock's trading activity is synchronised with market-wide moves or driven by stock-specific events shows the t | tried 3, accepted 1, best |IC| 0.0162
  N17 (mutate, parent N4, round 2): The time-series structure of trading volume (persistence, burstiness, trend steepness relative to its noise) separates s | tried 3, accepted 0, best |IC| 0.0204
  N18 (crossover, parent N5, round 2): Long-horizon winners underreact to information only while they are not crowded: long-term strength combined with flat or | tried 3, accepted 1, best |IC| 0.0101
  N19 (crossover, parent N3, round 2): How a stock's overnight and intraday returns relate to the market separates investor clienteles: overnight demand that h | tried 3, accepted 0, best |IC| 0.0227
  N20 (crossover, parent N7, round 2): Volume-conditioned returns become more informative once they are market-adjusted and measured over longer windows: heavy | tried 3, accepted 0, best |IC| 0.0219

== Ledger: 60 candidates: unstable 37, weak 9, redundant 7, accepted 4, short_only 3 ==

== Previous round (2) ==
  [N11] RET_AUTOCORR60 = ts_corr(returns, delay(returns, 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0013, 0.0005, 0.0179]
  [N11] VARIANCE_RATIO5_60 = (ts_std(ts_sum(returns, 5), 60) / ((ts_std(returns, 60) * 2.236) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.007, -0.0109, 0.0247]
  [N11] GAP_SESSION_CORR60 = ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0165, 0.0078, -0.0068]
  [N12] VOL_SPIKE_CNT20 = ts_sum((volume > (2 * ts_mean(volume, 120))), 20)  -> redundant (residual IC [0.0018, -0.0029, 0.0041] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0326, -0.0524, -0.0197]; long bp [70.94, 68.84, -12.69]; turnover 0.03
  [N12] VOL_PEAK_RECENCY60 = ts_argmax(volume, 60)  -> redundant (residual IC [-0.0063, 0.0075, -0.0068] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0289, -0.0229, -0.0192]; long bp [18.74, 8.37, 11.0]; turnover 0.064
  [N12] SPIKE_DAY_RET60 = ts_sum(where((volume > (2 * ts_mean(volume, 120))), (returns - mkt_ret), 0), 60)  -> accepted; Rank IC [-0.0317, -0.037, -0.0212]; long bp [10.73, 0.6, 9.01]; turnover 0.02; residual IC [-0.0008, -0.0139, -0.0018]
  [N13] FAILED_LIMITUP60 = ts_sum(((((high / delay(close, 1)) - 1) > 0.095) * (1 - limit_up)), 60)  -> accepted; Rank IC [-0.0147, -0.0119, -0.0245]; long bp [nan, nan, nan]; turnover 0.014; residual IC [-0.0042, -0.0087, -0.0054]
  [N13] BIG_GAPUP_CNT60 = ts_sum((((open / delay(close, 1)) - 1) > 0.03), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0088, 0.006, -0.0137]
  [N13] INTRADAY_CRASH_RECOVERY60 = ts_sum(((((low / delay(close, 1)) - 1) < -0.05) * (close > open)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0086, 0.0049, -0.0038]
  [N14] RANGE_TO_CCVOL20 = (ts_mean(log((high / low)), 20) / (ts_std(returns, 20) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0071, 0.0073, 0.0105]
  [N14] BODY_SHARE60 = (ts_sum(abs((close - open)), 60) / (ts_sum((high - low), 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0025, -0.0261, -0.0117]
  [N14] VWAP_DEV_STD20 = ts_std(((close / vwap) - 1), 20)  -> short_only (top-quintile excess {'y2019': -12.66, 'y2020': -29.65, 'y2021': 6.53} bp/day: no long-side signal); Rank IC [-0.0178, -0.0017, -0.0259]; long bp [-12.66, -29.65, 6.53]; turnover 0.014
  [N15] GAP_EVENT_DRIFT60 = ts_sum(where((abs(((open / delay(close, 1)) - 1)) > 0.03), (sign(((open / delay(close, 1)) - 1)) * (volume / ts_mean(volume, 60))), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0013, 0.0093, -0.0206]
  [N15] GAP_EVENT_SESSION60 = ts_sum(where((abs(((open / delay(close, 1)) - 1)) > 0.03), ((close / open) - 1), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0008, 0.0031, 0.0077]
  [N15] EVENT_IDIO_RET120 = (ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 120) - ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 20))  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [-0.0258, -0.0028, -0.013]
  [N16] VOL_ABSMKT_CORR60 = ts_corr(log((volume + 1)), abs(mkt_ret), 60)  -> accepted; Rank IC [0.0355, 0.0068, 0.0271]; long bp [9.76, -11.38, 2.26]; turnover 0.02; residual IC [0.005, 0.0093, 0.0177]
  [N16] VOL_BREADTH_CORR60 = ts_corr(log((volume + 1)), mkt_breadth, 60)  -> redundant (residual IC [0.0135, -0.0013, 0.0078] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.045, 0.0174, 0.0026]; long bp [25.84, 13.37, -8.66]; turnover 0.023
  [N16] IDIO_SHOCK_SIGN20 = ts_sum(where((abs((returns - mkt_ret)) > (2 * ts_std((returns - mkt_ret), 60))), sign((returns - mkt_ret)), 0), 20)  -> short_only (top-quintile excess {'y2019': 1.25, 'y2020': 8.85, 'y2021': -19.47} bp/day: no long-side signal); Rank IC [-0.0215, -0.015, -0.0122]; long bp [1.25, 8.85, -19.47]; turnover 0.053
  [N17] VOL_AUTOCORR60 = ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60)  -> redundant (residual IC [-0.006, -0.0195, 0.005] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0411, -0.0565, -0.001]; long bp [12.41, 43.72, 3.52]; turnover 0.01
  [N17] VOL_SKEW60 = ts_skew(volume, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.03, -0.0434, 0.0123]
  [N17] VOL_TREND_TSTAT120 = (ts_slope(log((volume + 1)), 120) / (ts_std(log((volume + 1)), 120) + 1e-12))  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [-0.0036, -0.0176, -0.0177]
  [N18] QUIET_MOM_250_20 = (rank((delay(close, 20) / delay(close, 250))) * rank(-(log((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1))))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0135, -0.0345, -0.0094]
  [N18] QUIET_HIGH52 = (rank((close / ts_max(high, 250))) - rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1))))  -> accepted; Rank IC [0.0165, 0.0302, 0.0132]; long bp [-0.53, 13.38, 2.65]; turnover 0.016; residual IC [0.0121, 0.0059, 0.0092]
  [N18] MOM_PER_IMPACT120 = (((delay(close, 20) / delay(close, 120)) - 1) * rank(ts_mean((abs(returns) / (dollar_volume + 1)), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0054, -0.0198, 0.0043]
  [N19] OVN_DOWNMKT60 = ts_mean(where((index_ret < 0), ((open / delay(close, 1)) - 1), 0), 60)  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [-0.0089, -0.0139, -0.0162]
  [N19] INTRADAY_IDX_CORR60 = ts_corr(((close / open) - 1), index_ret, 60)  -> short_only (top-quintile excess {'y2019': 0.75, 'y2020': -9.32, 'y2021': -3.3} bp/day: no long-side signal); Rank IC [0.0338, 0.0112, 0.023]; long bp [0.75, -9.32, -3.3]; turnover 0.01
  [N19] INTRADAY_REL_DOWNMKT60 = ts_mean(where((mkt_breadth < 0.4), (((close / open) - 1) - mkt_ret), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.04, 0.002, -0.0213]
  [N20] HIVOL_IDIO_RET60 = ts_sum(where((volume > ts_mean(volume, 20)), (returns - mkt_ret), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0268, 0.0079, -0.0469]
  [N20] WEAKMKT_ACCUM120 = ts_sum(where(((mkt_breadth < 0.4) * (volume > ts_mean(volume, 20))), (returns - mkt_ret), 0), 120)  -> redundant (residual IC [-0.0137, -0.0195, 0.0145] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0578, -0.0128, -0.0069]; long bp [29.17, 16.41, 18.03]; turnover 0.007
  [N20] VOLRATIO_IDIO_CORR60 = ts_corr((volume / ts_mean(volume, 20)), (returns - mkt_ret), 60)  -> redundant (residual IC [-0.0086, 0.0186, 0.0028] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0438, -0.0105, -0.0175]; long bp [8.8, -9.13, 5.32]; turnover 0.018

== Your task (round 3) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N16: Whether a stock's trading activity is synchronised with market-wide moves or driven by stock-specific events shows the type of flow: idiosyn | factors: ['ts_corr(log((volume + 1)), abs(mkt_ret), 60)', 'ts_corr(log((volume + 1)), mkt_breadth, 60)', 'ts_sum(where((abs((returns - mkt_ret)) > (2 * ts_std((returns - mkt_ret), 60))), sign((returns - mkt_ret)), 0), 20)']
   - 1 x mutate N18: Long-horizon winners underreact to information only while they are not crowded: long-term strength combined with flat or falling trading act | factors: ['(rank((delay(close, 20) / delay(close, 250))) * rank(-(log((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1))))))', '(rank((close / ts_max(high, 250))) - rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1))))', '(((delay(close, 20) / delay(close, 120)) - 1) * rank(ts_mean((abs(returns) / (dollar_volume + 1)), 120)))']
   - 1 x mutate N13: Failed price-limit attempts and large gaps are order-imbalance events: a stock that touches the limit-up band intraday but closes below it r | factors: ['ts_sum(((((high / delay(close, 1)) - 1) > 0.095) * (1 - limit_up)), 60)', 'ts_sum((((open / delay(close, 1)) - 1) > 0.03), 60)', 'ts_sum(((((low / delay(close, 1)) - 1) < -0.05) * (close > open)), 60)']
   - 1 x crossover N13 x N12: [Failed price-limit attempts and large gaps are order-imbalance events: a stock that touche] x [Discrete trading-activity shocks (days with volume far above the stock's half-year norm, a]
   - 1 x crossover N18 x N5: [Long-horizon winners underreact to information only while they are not crowded: long-term ] x [Long-horizon price information (12-1 momentum, 52-week-high proximity, yearly price rank) ]
   - 1 x crossover N18 x N12: [Long-horizon winners underreact to information only while they are not crowded: long-term ] x [Discrete trading-activity shocks (days with volume far above the stock's half-year norm, a]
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
