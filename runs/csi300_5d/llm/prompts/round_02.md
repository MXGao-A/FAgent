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

== Library: 20 factors in 7 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Round 0 only seeded 20 short-horizon Alpha158 price/volume factors; no expansions evaluated yet, so no evidence beyond the fact that 5-20 day momentum, volume ratio, range and price-position themes are already covered.
  N1 (explore, parent R, round 1): Price-limit events (limit-up / limit-down hits) are discrete attention and order-imbalance shocks whose aftermath is not | tried 3, accepted 0, best |IC| 0.0130
  N2 (explore, parent R, round 1): Stocks' systematic exposure to the market (beta, downside beta) and their risk-adjusted relative strength versus the ben | tried 3, accepted 0, best |IC| 0.0132
  N3 (explore, parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their ac | tried 3, accepted 0, best |IC| 0.0147
  N4 (explore, parent R, round 1): Liquidity level and liquidity trend (Amihud price impact, traded value relative to its own yearly norm) carry an illiqui | tried 3, accepted 0, best |IC| 0.0163
  N5 (explore, parent R, round 1): Long-horizon price information (12-1 momentum, 52-week-high proximity, yearly price rank) operates on time scales beyond | tried 3, accepted 0, best |IC| 0.0318
  N6 (explore, parent R, round 1): Lottery-like return distributions (extreme maximum daily return, positive skewness, co-skewness with the market) are ove | tried 3, accepted 0, best |IC| 0.0083
  N7 (explore, parent R, round 1): Returns realised on high-volume days versus low-volume days, and the gain relative to the volume-weighted cost basis, se | tried 3, accepted 0, best |IC| 0.0173
  N8 (explore, parent R, round 1): Persistent intraday microstructure (close relative to VWAP, upper and lower shadows averaged over weeks) reveals late-se | tried 3, accepted 0, best |IC| 0.0130
  N9 (explore, parent R, round 1): Volatility regimes (short versus long realised volatility, idiosyncratic volatility, downside share of volatility) predi | tried 3, accepted 0, best |IC| 0.0110
  N10 (explore, parent R, round 1): Trend quality (how smooth and consistent a price path is) predicts continuation better than raw return magnitude. | tried 3, accepted 0, best |IC| 0.0126

== Ledger: 30 candidates: unstable 23, weak 6, redundant 1 ==

== Previous round (1) ==
  [N1] LIMITUP_CNT60 = ts_sum(limit_up, 60)  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [-0.0144, -0.0158, -0.0088]
  [N1] LIMITUP_RECENCY120 = ts_argmax(limit_up, 120)  -> weak (mean |Rank IC| 0.0114 < 0.015); Rank IC [-0.0081, -0.011, -0.0152]
  [N1] LIMITDOWN_CNT120 = ts_sum(limit_down, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0026, -0.001, 0.0061]
  [N2] BETA120 = (ts_cov(returns, mkt_ret, 120) / ((ts_std(mkt_ret, 120) * ts_std(mkt_ret, 120)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0177, 0.0157, -0.0064]
  [N2] DOWNSIDE_BETA120 = (ts_cov(returns, min(mkt_ret, 0), 120) / ((ts_std(min(mkt_ret, 0), 120) * ts_std(min(mkt_ret, 0), 120)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0074, 0.0283, -0.0123]
  [N2] INFO_RATIO60 = (ts_mean((returns - index_ret), 60) / (ts_std((returns - index_ret), 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0203, 0.0245, -0.0439]
  [N3] OVERNIGHT_MOM20 = ts_mean(((open / delay(close, 1)) - 1), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.01, 0.0066, -0.0248]
  [N3] INTRADAY_MOM20 = ts_mean(((close / open) - 1), 20)  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [-0.036, -0.0012, -0.0068]
  [N3] GAP_TUGWAR20 = (ts_mean(((open / delay(close, 1)) - 1), 20) - ts_mean(((close / open) - 1), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0265, 0.0057, -0.0037]
  [N4] AMIHUD20 = ts_mean((abs(returns) / (dollar_volume + 1)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0319, -0.023, 0.0087]
  [N4] DVOL_TREND_20_240 = log((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0169, 0.0107, -0.0262]
  [N4] LOG_DVOL120 = -(log((ts_mean(dollar_volume, 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0296, -0.0334, 0.014]
  [N5] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.03, 0.0688, -0.0034]
  [N5] HIGH52_PROX = (close / ts_max(high, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0059, 0.0448, -0.0128]
  [N5] PRICE_RANK250 = ts_rank(close, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.005, 0.0426, -0.0149]
  [N6] MAX_RET20 = ts_max(returns, 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0064, 0.0041, -0.0225]
  [N6] SKEW60 = ts_skew(returns, 60)  -> weak (mean |Rank IC| 0.0079 < 0.015); Rank IC [-0.0048, -0.0112, -0.0078]
  [N6] COSKEW60 = ts_corr(returns, (mkt_ret * mkt_ret), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0182, -0.0126, -0.0244]
  [N7] HIVOL_RET20 = ts_sum(where((volume > ts_mean(volume, 20)), returns, 0), 20)  -> redundant (residual IC [-0.0004, -0.0066, 0.0015] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0378, -0.0084, -0.0179]; long bp [15.08, -8.42, -2.27]; turnover 0.054
  [N7] LOWVOL_RET20 = ts_sum(where((volume < ts_mean(volume, 20)), returns, 0), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0074, 0.0065, 0.002]
  [N7] CGO60 = ((close / (ts_sum((vwap * volume), 60) / (ts_sum(volume, 60) + 1e-12))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0227, 0.0141, -0.0434]
  [N8] CLOSE_VWAP20 = ts_mean(((close / vwap) - 1), 20)  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [-0.0127, -0.0078, -0.0186]
  [N8] UPSHADOW20 = ts_mean(((high - max(open, close)) / ((high - low) + 1e-12)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0089, 0.0123, 0.0185]
  [N8] LOWSHADOW20 = ts_mean(((min(open, close) - low) / ((high - low) + 1e-12)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0035, 0.0101, -0.0053]
  [N9] VOL_RATIO_10_120 = (ts_std(returns, 10) / (ts_std(returns, 120) + 1e-12))  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [-0.0139, -0.0144, -0.0048]
  [N9] IDIO_VOL60 = ts_std((returns - mkt_ret), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0017, 0.0155, -0.0272]
  [N9] DOWNVOL_SHARE60 = (ts_std(min(returns, 0), 60) / (ts_std(returns, 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0059, -0.0094, 0.0271]
  [N10] TREND_R2_60 = (ts_rsquare(log(close), 60) * sign(ts_slope(log(close), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0038, 0.0296, -0.0533]
  [N10] EFFICIENCY20 = (delta(close, 20) / (ts_sum(abs(delta(close, 1)), 20) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0369, 0.0081, -0.009]
  [N10] BEAT_MKT_FRAC60 = ts_mean((returns > mkt_ret), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0028, 0.0362, -0.0323]

== Your task (round 2) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N5: Long-horizon price information (12-1 momentum, 52-week-high proximity, yearly price rank) operates on time scales beyond Alpha158's 60-day m | factors: ['((delay(close, 20) / delay(close, 250)) - 1)', '(close / ts_max(high, 250))', 'ts_rank(close, 250)']
   - 1 x mutate N7: Returns realised on high-volume days versus low-volume days, and the gain relative to the volume-weighted cost basis, separate informed flow | factors: ['ts_sum(where((volume > ts_mean(volume, 20)), returns, 0), 20)', 'ts_sum(where((volume < ts_mean(volume, 20)), returns, 0), 20)', '((close / (ts_sum((vwap * volume), 60) / (ts_sum(volume, 60) + 1e-12))) - 1)']
   - 1 x mutate N4: Liquidity level and liquidity trend (Amihud price impact, traded value relative to its own yearly norm) carry an illiquidity premium and att | factors: ['ts_mean((abs(returns) / (dollar_volume + 1)), 20)', 'log((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1)))', '-(log((ts_mean(dollar_volume, 120) + 1)))']
   - 1 x crossover N5 x N4: [Long-horizon price information (12-1 momentum, 52-week-high proximity, yearly price rank) ] x [Liquidity level and liquidity trend (Amihud price impact, traded value relative to its own]
   - 1 x crossover N3 x N2: [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv] x [Stocks' systematic exposure to the market (beta, downside beta) and their risk-adjusted re]
   - 1 x crossover N7 x N2: [Returns realised on high-volume days versus low-volume days, and the gain relative to the ] x [Stocks' systematic exposure to the market (beta, downside beta) and their risk-adjusted re]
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
