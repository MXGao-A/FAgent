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
  * rank correlation with every library factor < 0.7;
  * its family is not full: a family is a group of factors with |rank correlation| >= 0.5; at most 4 per family.
  Candidates that pass join strongest first.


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

== Library: 29 factors in 14 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5, IVOL20, GAP_ABS_STD20
  [3] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, UPDOWN_VOL20
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] DV_LEVEL60 = -(log((ts_mean(dollar_volume, 60) + 1))) | Rank IC [0.0259, 0.02, 0.0265] | long bp [2.71, 1.56, 3.62] | turnover 0.0
  [1] PV_CORR20 = -(ts_corr(close, log((volume + 1)), 20)) | Rank IC [0.0291, 0.0247, 0.0102] | long bp [6.07, 6.36, -3.8] | turnover 0.037
  [1] CLOSE_VWAP10 = -(ts_mean(((close / vwap) - 1), 10)) | Rank IC [0.0264, 0.0115, 0.0171] | long bp [1.41, -1.0, 3.18] | turnover 0.13
  [1] PV_RANKCORR40 = -(ts_corr(rank(close), rank(dollar_volume), 40)) | Rank IC [0.0209, 0.0181, 0.014] | long bp [3.63, 3.83, -0.41] | turnover 0.013
  [1] SKEW60 = -(ts_skew(returns, 60)) | Rank IC [0.0239, 0.013, 0.0131] | long bp [2.41, -1.91, 0.82] | turnover 0.025
  [1] TREND_QUALITY60 = (ts_slope(log(close), 60) * ts_rsquare(log(close), 60)) | Rank IC [-0.017, -0.0071, -0.0237] | long bp [2.33, -2.14, 2.88] | turnover 0.002

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Seed library only covers short-horizon price momentum, raw volume ratios, range and candle shape; no prior expansions exist, so this round explores 10 orthogonal mechanisms.
  N1 (explore, parent R, round 1): Price-volume co-movement: stocks whose price rises on rising volume are driven by speculative retail chasing and subsequ | tried 3, accepted 2, best |IC| 0.0249
  N2 (explore, parent R, round 1): Overnight vs intraday return decomposition: persistent overnight gains reflect retail/informed overnight demand, while i | tried 3, accepted 1, best |IC| 0.0360
  N3 (explore, parent R, round 1): Illiquidity premium: stocks with high price impact per unit traded value (Amihud) earn a premium, especially within smal | tried 3, accepted 1, best |IC| 0.0242
  N4 (explore, parent R, round 1): Long-horizon anchoring: distance from the 52-week high/low and 6-12 month reversal capture slow-moving mispricing distin | tried 3, accepted 0, best |IC| 0.0162
  N5 (explore, parent R, round 1): Market exposure and idiosyncratic risk: low-beta and low-idiosyncratic-volatility stocks outperform (betting-against-bet | tried 3, accepted 1, best |IC| 0.0496
  N6 (explore, parent R, round 1): Lottery preference: stocks with extreme recent maximum returns, positive skew, or recent limit-up hits are overbought by | tried 3, accepted 1, best |IC| 0.0413
  N7 (explore, parent R, round 1): Trend quality: a smooth, linear price path (high R-squared, low path noise) signals gradual information diffusion that c | tried 3, accepted 1, best |IC| 0.0280
  N8 (explore, parent R, round 1): VWAP positioning: where the close sits relative to the day's VWAP reveals end-of-day order imbalance and informed pressu | tried 3, accepted 1, best |IC| 0.0273
  N9 (explore, parent R, round 1): Volatility regime: a contraction of short-term volatility relative to long-term volatility precedes calmer, better-perfo | tried 3, accepted 0, best |IC| 0.0358
  N10 (explore, parent R, round 1): Long-horizon turnover and attention: abnormally high traded value relative to a long baseline signals retail attention p | tried 3, accepted 1, best |IC| 0.0280

== Ledger: 30 candidates: short_only 10, accepted 9, crowded 4, unstable 4, weak 2, correlated 1 ==

== Previous round (1) ==
  [N1] PV_CORR20 = -(ts_corr(close, log((volume + 1)), 20))  -> accepted; Rank IC [0.0291, 0.0247, 0.0102]; long bp [6.07, 6.36, -3.8]; turnover 0.037
  [N1] RV_CORR10 = -(ts_corr(returns, delta(log((volume + 1)), 1), 10))  -> crowded (family ROC5 already has 6 members (corr -0.50 with ROC10)); Rank IC [0.0375, 0.0188, 0.0185]; long bp [3.78, -0.78, -1.22]; turnover 0.096
  [N1] PV_RANKCORR40 = -(ts_corr(rank(close), rank(dollar_volume), 40))  -> accepted; Rank IC [0.0209, 0.0181, 0.014]; long bp [3.63, 3.83, -0.41]; turnover 0.013
  [N2] GAP_MEAN20 = -(ts_mean(((open / delay(close, 1)) - 1), 20))  -> weak (mean |Rank IC| 0.0067 < 0.015); Rank IC [-0.0026, -0.006, -0.0115]
  [N2] GAP_MINUS_INTRA10 = (ts_sum(((close / open) - 1), 10) - ts_sum(((open / delay(close, 1)) - 1), 10))  -> crowded (family ROC5 already has 6 members (corr 0.58 with ROC10)); Rank IC [-0.0375, -0.0218, -0.0282]; long bp [2.11, 0.52, 2.27]; turnover 0.114
  [N2] GAP_ABS_STD20 = -(ts_std(((open / delay(close, 1)) - 1), 20))  -> accepted; Rank IC [0.0387, 0.0322, 0.0372]; long bp [1.43, 0.96, 2.93]; turnover 0.026
  [N3] AMIHUD20 = log((ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-12))  -> weak (mean |Rank IC| 0.0146 < 0.015); Rank IC [0.0131, 0.0127, 0.0179]
  [N3] AMIHUD_CHG = (log((ts_mean((abs(returns) / (dollar_volume + 1)), 5) + 1e-12)) - log((ts_mean((abs(returns) / (dollar_volume + 1)), 60) + 1e-12)))  -> short_only (top-quintile excess {'v2019': 1.79, 'v2020': -2.07, 'v2021': -0.92} bp/day: no long-side signal); Rank IC [0.0338, 0.022, 0.0168]; long bp [1.79, -2.07, -0.92]; turnover 0.126
  [N3] DV_LEVEL60 = -(log((ts_mean(dollar_volume, 60) + 1)))  -> accepted; Rank IC [0.0259, 0.02, 0.0265]; long bp [2.71, 1.56, 3.62]; turnover 0.0
  [N4] HIGH252_DIST = ((close / ts_max(high, 252)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.013, 0.0012]
  [N4] REV120_SKIP20 = -(((delay(close, 20) / delay(close, 120)) - 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0014, -0.0119, 0.005]
  [N4] POS252 = -(ts_rank(close, 252))  -> short_only (top-quintile excess {'v2019': 0.68, 'v2020': -6.51, 'v2021': 1.12} bp/day: no long-side signal); Rank IC [0.0243, 0.0052, 0.0192]; long bp [0.68, -6.51, 1.12]; turnover 0.018
  [N5] BETA60 = (-(ts_cov(returns, mkt_ret, 60)) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0016, 0.0084, 0.0063]
  [N5] IVOL20 = -(ts_std((returns - mkt_ret), 20))  -> accepted; Rank IC [0.0574, 0.0444, 0.0469]; long bp [4.32, 0.39, 3.72]; turnover 0.018
  [N5] MKT_CORR60 = -(ts_corr(returns, index_ret, 60))  -> crowded (family VOLATILITY10 already has 4 members (corr -0.52 with IVOL20)); Rank IC [-0.0456, -0.0292, -0.024]; long bp [6.17, 2.54, 8.39]; turnover 0.012
  [N6] MAX_RET20 = -(ts_max(returns, 20))  -> correlated (rank correlation 0.79 with IVOL20); Rank IC [0.0476, 0.0356, 0.0407]; long bp [1.66, -2.06, 0.91]; turnover 0.041
  [N6] SKEW60 = -(ts_skew(returns, 60))  -> accepted; Rank IC [0.0239, 0.013, 0.0131]; long bp [2.41, -1.91, 0.82]; turnover 0.025
  [N6] LIMITUP_CNT60 = (-(ts_sum(limit_up, 60)) + (ts_sum(limit_down, 60) * 0.5))  -> short_only (top-quintile excess {'v2019': 1.81, 'v2020': -7.22, 'v2021': -6.18} bp/day: no long-side signal); Rank IC [0.0363, 0.0318, 0.0221]; long bp [1.81, -7.22, -6.18]; turnover 0.015
  [N7] TREND_QUALITY60 = (ts_slope(log(close), 60) * ts_rsquare(log(close), 60))  -> accepted; Rank IC [-0.017, -0.0071, -0.0237]; long bp [2.33, -2.14, 2.88]; turnover 0.002
  [N7] PATH_EFFICIENCY20 = ((close - delay(close, 20)) / (ts_sum(abs(delta(close, 1)), 20) + 1e-12))  -> short_only (top-quintile excess {'v2019': 3.87, 'v2020': -4.29, 'v2021': -2.69} bp/day: no long-side signal); Rank IC [-0.0456, -0.0196, -0.0189]; long bp [3.87, -4.29, -2.69]; turnover 0.065
  [N7] TREND_RESI_Z = (-(ts_resi(log(close), 60)) / (ts_std(log(close), 60) + 1e-12))  -> short_only (top-quintile excess {'v2019': -0.3, 'v2020': -5.15, 'v2021': -8.05} bp/day: no long-side signal); Rank IC [0.0393, 0.0192, 0.0058]; long bp [-0.3, -5.15, -8.05]; turnover 0.076
  [N8] CLOSE_VWAP10 = -(ts_mean(((close / vwap) - 1), 10))  -> accepted; Rank IC [0.0264, 0.0115, 0.0171]; long bp [1.41, -1.0, 3.18]; turnover 0.13
  [N8] VWAP_TREND5_20 = ((ts_mean(vwap, 5) / ts_mean(vwap, 20)) - 1)  -> short_only (top-quintile excess {'v2019': 2.68, 'v2020': -2.14, 'v2021': -1.56} bp/day: no long-side signal); Rank IC [-0.0396, -0.0234, -0.0188]; long bp [2.68, -2.14, -1.56]; turnover 0.025
  [N8] VWAP_DEV_Z = -(ts_zscore((close / vwap), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0087, 0.0118, 0.0]
  [N9] VOL_RATIO10_60 = (-(ts_std(returns, 10)) / (ts_std(returns, 60) + 1e-12))  -> short_only (top-quintile excess {'v2019': 0.36, 'v2020': -1.41, 'v2021': -1.69} bp/day: no long-side signal); Rank IC [0.0265, 0.0211, 0.018]; long bp [0.36, -1.41, -1.69]; turnover 0.086
  [N9] RANGE_REGIME = (-(ts_mean(((high - low) / close), 5)) / (ts_mean(((high - low) / close), 120) + 1e-12))  -> short_only (top-quintile excess {'v2019': 0.24, 'v2020': -2.95, 'v2021': -0.28} bp/day: no long-side signal); Rank IC [0.042, 0.0328, 0.0326]; long bp [0.24, -2.95, -0.28]; turnover 0.078
  [N9] DOWNSIDE_VOL20 = -(sqrt(ts_mean((min(returns, 0) * min(returns, 0)), 20)))  -> crowded (family VOLATILITY10 already has 4 members (corr 0.59 with IVOL20)); Rank IC [0.0166, 0.0247, 0.0311]; long bp [-2.61, 0.4, 2.75]; turnover 0.027
  [N10] DV_ABNORMAL20_120 = -(log(((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 120) + 1)) + 1e-12)))  -> short_only (top-quintile excess {'v2019': 0.74, 'v2020': -2.86, 'v2021': 1.8} bp/day: no long-side signal); Rank IC [0.0302, 0.0228, 0.0311]; long bp [0.74, -2.86, 1.8]; turnover 0.005
  [N10] UPDOWN_VOL20 = (ts_sum(where((returns > 0), volume, 0), 20) / (ts_sum(volume, 20) + 1))  -> accepted; Rank IC [-0.0332, -0.0195, -0.0164]; long bp [3.75, -0.84, -2.15]; turnover 0.067
  [N10] VOLUME_TREND60 = (-(ts_slope(log((volume + 1)), 60)) / (ts_mean(log((volume + 1)), 60) + 1e-12))  -> short_only (top-quintile excess {'v2019': 0.07, 'v2020': -2.89, 'v2021': 0.38} bp/day: no long-side signal); Rank IC [0.0264, 0.0182, 0.0266]; long bp [0.07, -2.89, 0.38]; turnover 0.005

== Your task (round 2) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N1: Price-volume co-movement: stocks whose price rises on rising volume are driven by speculative retail chasing and subsequently underperform,  | factors: ['-(ts_corr(close, log((volume + 1)), 20))', '-(ts_corr(returns, delta(log((volume + 1)), 1), 10))', '-(ts_corr(rank(close), rank(dollar_volume), 40))']
   - 1 x mutate N5: Market exposure and idiosyncratic risk: low-beta and low-idiosyncratic-volatility stocks outperform (betting-against-beta / IVOL puzzle). | factors: ['(-(ts_cov(returns, mkt_ret, 60)) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', '-(ts_std((returns - mkt_ret), 20))', '-(ts_corr(returns, index_ret, 60))']
   - 1 x mutate N6: Lottery preference: stocks with extreme recent maximum returns, positive skew, or recent limit-up hits are overbought by retail and underper | factors: ['-(ts_max(returns, 20))', '-(ts_skew(returns, 60))', '(-(ts_sum(limit_up, 60)) + (ts_sum(limit_down, 60) * 0.5))']
   - 1 x crossover N1 x N6: [Price-volume co-movement: stocks whose price rises on rising volume are driven by speculat] x [Lottery preference: stocks with extreme recent maximum returns, positive skew, or recent l]
   - 1 x crossover N2 x N7: [Overnight vs intraday return decomposition: persistent overnight gains reflect retail/info] x [Trend quality: a smooth, linear price path (high R-squared, low path noise) signals gradua]
   - 1 x crossover N5 x N7: [Market exposure and idiosyncratic risk: low-beta and low-idiosyncratic-volatility stocks o] x [Trend quality: a smooth, linear price path (high R-squared, low path noise) signals gradua]
   - explore: a new mechanism that no family in the library covers (parent "R").
   - mutate (orthogonal): read the given node's hypothesis and factors, then propose a DIFFERENT market mechanism
     that uses different fields or a different time scale, so that its factors are unlikely to correlate with the
     parent's. Do not re-parameterise the parent.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Look at the family table: full families are closed; under-represented themes (for example volume-price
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
