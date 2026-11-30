You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 1000, rebalance every 5 days, replacing up to 10 names,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 1000 members on each day (point-in-time), daily bars.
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

== Library: 22 factors in 10 families (family size, representative, stats) ==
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
  [1] IDIO_VOL60 = ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60) | Rank IC [-0.0562, -0.0557, -0.0573] | long bp [5.28, 7.51, 11.13] | turnover 0.004 | residual IC [-0.024, -0.031, -0.0127]
  [1] CORR_INDEX120 = ts_corr(returns, index_ret, 120) | Rank IC [0.0486, 0.0243, 0.0388] | long bp [15.32, -0.23, 34.51] | turnover 0.005 | residual IC [0.0147, 0.0002, 0.015]

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Root holds only the 20 short-horizon (1-20 day) Alpha158 seeds on price, volume ratio, range and price position; no evidence yet beyond them, so round 1 spreads over event flags, gaps, liquidity, market-relative, long-horizon and distribution-shape mechanisms that the seeds and Alpha158 PCs do not r
  N1 (explore, parent R, round 1): Price-limit events (limit-up closes, failed limit-up touches, limit-down closes) mark speculative attention and supply-d | tried 3, accepted 0, best |IC| 0.0441
  N2 (explore, parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor groups, and their persis | tried 3, accepted 0, best |IC| 0.0324
  N3 (explore, parent R, round 1): Liquidity level and liquidity trends earn a premium: illiquid stocks and stocks whose traded value is drying up relative | tried 3, accepted 0, best |IC| 0.0353
  N4 (explore, parent R, round 1): Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low- | tried 3, accepted 2, best |IC| 0.0226
  N5 (explore, parent R, round 1): Long-horizon (6-12 month) trend and price position carry information beyond the 5-60 day Alpha158 window. | tried 3, accepted 0, best |IC| 0.0126
  N6 (explore, parent R, round 1): The shape of the return distribution (extreme daily gains, skewness, downside asymmetry) captures lottery preference, wh | tried 3, accepted 0, best |IC| 0.0504
  N7 (explore, parent R, round 1): How volume aligns with price moves and with the VWAP reveals whether trading is informed accumulation or noisy speculati | tried 3, accepted 0, best |IC| 0.0269
  N8 (explore, parent R, round 1): Average intraday bar structure over a month (where the close and VWAP sit in the daily range, how long upper shadows are | tried 3, accepted 0, best |IC| 0.0072
  N9 (explore, parent R, round 1): Behaviour relative to the market in specific market states (down days, broad rallies) and consistency of beating the mar | tried 3, accepted 0, best |IC| 0.0205
  N10 (explore, parent R, round 1): Volatility regime shifts (recent volatility or range versus a longer baseline) and listing age signal changing uncertain | tried 3, accepted 0, best |IC| 0.0293

== Ledger: 30 candidates: short_only 10, unstable 8, redundant 7, weak 3, accepted 2 ==

== Previous round (1) ==
  [N1] LU_COUNT_60 = ts_sum(limit_up, 60)  -> redundant (residual IC [-0.0102, -0.0117, 0.0046] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0557, -0.0524, -0.0377]; long bp [nan, 75.19, nan]; turnover 0.012
  [N1] LD_MINUS_LU_20 = (ts_sum(limit_down, 20) - ts_sum(limit_up, 20))  -> short_only (top-quintile excess {'y2019': 33.84, 'y2020': -51.81, 'y2021': -32.34} bp/day: no long-side signal); Rank IC [0.0685, 0.0333, 0.0304]; long bp [33.84, -51.81, -32.34]; turnover 0.05
  [N1] LU_FAIL_20 = ts_sum(((((high / delay(close, 1)) - 1) > 0.095) * (1 - limit_up)), 20)  -> redundant (residual IC [-0.0104, -0.0075, 0.0004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0544, -0.0399, -0.0406]; long bp [nan, nan, nan]; turnover 0.042
  [N2] OVERNIGHT_MEAN20 = ts_mean(((open / delay(close, 1)) - 1), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0058, 0.0089, 0.0153]
  [N2] INTRA_MINUS_OVN20 = (ts_sum(((close / open) - 1), 20) - ts_sum(((open / delay(close, 1)) - 1), 20))  -> short_only (top-quintile excess {'y2019': 8.54, 'y2020': -9.19, 'y2021': 0.23} bp/day: no long-side signal); Rank IC [-0.0462, -0.0176, -0.0334]; long bp [8.54, -9.19, 0.23]; turnover 0.053
  [N2] GAP_INTRA_CORR60 = ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0134, 0.0019, -0.0055]
  [N3] AMIHUD20 = ts_mean((abs(returns) / (dollar_volume + 1)), 20)  -> short_only (top-quintile excess {'y2019': -1.92, 'y2020': -1.54, 'y2021': 2.29} bp/day: no long-side signal); Rank IC [0.0157, 0.021, 0.028]; long bp [-1.92, -1.54, 2.29]; turnover 0.003
  [N3] DV_TREND_20_240 = log(((ts_mean(dollar_volume, 20) + 1) / (ts_mean(dollar_volume, 240) + 1)))  -> short_only (top-quintile excess {'y2019': 3.88, 'y2020': -17.17, 'y2021': 7.42} bp/day: no long-side signal); Rank IC [-0.0414, -0.0116, -0.053]; long bp [3.88, -17.17, 7.42]; turnover 0.003
  [N3] DV_LEVEL120 = log((ts_mean(dollar_volume, 120) + 1))  -> redundant (residual IC [-0.0071, -0.0055, 0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.03, -0.0262, -0.0256]; long bp [6.98, 9.02, -5.8]; turnover 0.0
  [N4] BETA60 = (ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.004, -0.0233, 0.0024]
  [N4] CORR_INDEX120 = ts_corr(returns, index_ret, 120)  -> accepted; Rank IC [0.0486, 0.0243, 0.0388]; long bp [15.32, -0.23, 34.51]; turnover 0.005; residual IC [0.0147, 0.0002, 0.015]
  [N4] IDIO_VOL60 = ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)  -> accepted; Rank IC [-0.0562, -0.0557, -0.0573]; long bp [5.28, 7.51, 11.13]; turnover 0.004; residual IC [-0.024, -0.031, -0.0127]
  [N5] MOM_12_1 = ((delay(close, 20) / delay(close, 250)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.01, 0.0281, -0.0004]
  [N5] PRICE_POS250 = ((close - ts_min(low, 250)) / ((ts_max(high, 250) - ts_min(low, 250)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0199, 0.0162, -0.0268]
  [N5] TREND_QUALITY120 = (ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0001, 0.0185, -0.0355]
  [N6] MAX_RET20 = ts_max(returns, 20)  -> short_only (top-quintile excess {'y2019': 0.92, 'y2020': -8.69, 'y2021': -3.79} bp/day: no long-side signal); Rank IC [-0.0584, -0.0392, -0.0536]; long bp [0.92, -8.69, -3.79]; turnover 0.041
  [N6] SKEW60 = ts_skew(returns, 60)  -> redundant (residual IC [-0.0013, 0.0084, -0.0026] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0295, -0.0106, -0.019]; long bp [9.65, -10.72, 5.6]; turnover 0.025
  [N6] DOWN_UP_VOL60 = (ts_std(min(returns, 0), 60) / (ts_std(max(returns, 0), 60) + 1e-12))  -> redundant (residual IC [0.0011, -0.0068, 0.0038] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0396, 0.0128, 0.044]; long bp [12.13, -13.71, 11.43]; turnover 0.023
  [N7] ABSRET_VOL_CORR20 = ts_corr(abs(returns), log((volume + 1)), 20)  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [-0.0078, -0.0173, -0.0055]
  [N7] VWAP_DEV10 = ts_mean(((close / vwap) - 1), 10)  -> redundant (residual IC [-0.0032, -0.0004, 0.0009] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0345, -0.0011, -0.0199]; long bp [10.39, -10.35, 16.15]; turnover 0.13
  [N7] UPDAY_VOL_SHARE20 = (ts_sum(where((returns > 0), volume, 0), 20) / (ts_sum(volume, 20) + 1e-12))  -> short_only (top-quintile excess {'y2019': 15.27, 'y2020': -9.35, 'y2021': -11.29} bp/day: no long-side signal); Rank IC [-0.0483, -0.0182, -0.0141]; long bp [15.27, -9.35, -11.29]; turnover 0.067
  [N8] CLOSE_LOC20 = ts_mean(((close - low) / ((high - low) + 1e-12)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0204, 0.0111, -0.0004]
  [N8] UPPER_SHADOW20 = ts_mean(((high - max(open, close)) / ((high - low) + 1e-12)), 20)  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [-0.0087, -0.0104, -0.0024]
  [N8] VWAP_POS20 = ts_mean(((vwap - low) / ((high - low) + 1e-12)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0078, 0.0029, -0.0053]
  [N9] DOWN_MKT_REL20 = ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 20)  -> redundant (residual IC [0.0017, -0.011, -0.0051] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0557, -0.0114, -0.0195]; long bp [26.11, -4.57, 13.87]; turnover 0.056
  [N9] BREADTH_UP_REL60 = ts_sum(where((mkt_breadth > 0.6), (returns - mkt_ret), 0), 60)  -> short_only (top-quintile excess {'y2019': -10.08, 'y2020': -7.89, 'y2021': -11.67} bp/day: no long-side signal); Rank IC [-0.0132, -0.0305, -0.0177]; long bp [-10.08, -7.89, -11.67]; turnover 0.015
  [N9] BEAT_MKT_RATE60 = ts_mean((returns > mkt_ret), 60)  -> short_only (top-quintile excess {'y2019': 5.11, 'y2020': -15.69, 'y2021': 6.0} bp/day: no long-side signal); Rank IC [-0.0197, -0.0015, -0.035]; long bp [5.11, -15.69, 6.0]; turnover 0.017
  [N10] VOL_REGIME_20_120 = (ts_std(returns, 20) / (ts_std(returns, 120) + 1e-12))  -> short_only (top-quintile excess {'y2019': -15.44, 'y2020': -13.3, 'y2021': -3.58} bp/day: no long-side signal); Rank IC [-0.0253, -0.0201, -0.0412]; long bp [-15.44, -13.3, -3.58]; turnover 0.032
  [N10] RANGE_COMPRESS_5_60 = (ts_mean(((high - low) / close), 5) / (ts_mean(((high - low) / close), 60) + 1e-12))  -> short_only (top-quintile excess {'y2019': 0.24, 'y2020': -19.86, 'y2021': -9.62} bp/day: no long-side signal); Rank IC [-0.0479, -0.0183, -0.0216]; long bp [0.24, -19.86, -9.62]; turnover 0.09
  [N10] LOG_AGE = log((age + 1))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0068, 0.0107, 0.0248]

== Your task (round 2) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N6: The shape of the return distribution (extreme daily gains, skewness, downside asymmetry) captures lottery preference, which makes stocks ove | factors: ['ts_max(returns, 20)', 'ts_skew(returns, 60)', '(ts_std(min(returns, 0), 60) / (ts_std(max(returns, 0), 60) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up closes, failed limit-up touches, limit-down closes) mark speculative attention and supply-demand imbalance that | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', 'ts_sum(((((high / delay(close, 1)) - 1) > 0.095) * (1 - limit_up)), 20)']
   - 1 x crossover N4 x N1: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [Price-limit events (limit-up closes, failed limit-up touches, limit-down closes) mark spec]
   - 1 x crossover N3 x N2: [Liquidity level and liquidity trends earn a premium: illiquid stocks and stocks whose trad] x [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv]
   - 1 x crossover N6 x N2: [The shape of the return distribution (extreme daily gains, skewness, downside asymmetry) c] x [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv]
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
