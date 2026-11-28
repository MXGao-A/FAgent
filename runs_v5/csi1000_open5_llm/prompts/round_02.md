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

== Library: 28 factors in 12 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] IVOL60 = -(ts_std((returns - mkt_ret), 60)) | Rank IC [0.0567, 0.0572, 0.0645] | long bp [6.3, 8.11, 16.12] | turnover 0.004
        also: GAP_STD20, MKT_CORR60, LOG_DVOL60
  [2] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5
  [2] DVOL_INSTAB20 = -(ts_std(log((dollar_volume + 1)), 20)) | Rank IC [0.0666, 0.0369, 0.0215] | long bp [23.03, 12.59, -6.27] | turnover 0.037
        also: PV_CORR20
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] TREND_SHARPE60 = (ts_slope(log(close), 60) / (ts_std(returns, 60) + 1e-12)) | Rank IC [-0.02, -0.0034, -0.0548] | long bp [6.15, -11.05, 17.18] | turnover 0.002
  [1] SKEW60 = -(ts_skew(returns, 60)) | Rank IC [0.0295, 0.0106, 0.0169] | long bp [9.65, -10.72, 5.19] | turnover 0.025

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Seed library only covers short-horizon (<=20d) price momentum, volume ratios, simple range/volatility and candle shape; no nodes have been expanded yet, so no evidence exists beyond the seed families. Uncovered: volume-price correlation, liquidity/illiquidity, overnight gaps, market beta/idiosyncrat
  N1 (explore, parent R, round 1): Price-volume co-movement: stocks whose price rises on rising volume are crowded by retail chasing and subsequently rever | tried 3, accepted 1, best |IC| 0.0311
  N2 (explore, parent R, round 1): Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn a compensation premium within  | tried 3, accepted 2, best |IC| 0.0417
  N3 (explore, parent R, round 1): Overnight vs intraday return decomposition: persistent overnight gains reflect retail opening-auction demand that is ove | tried 3, accepted 1, best |IC| 0.0486
  N4 (explore, parent R, round 1): Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market beta and low market co-movement | tried 3, accepted 2, best |IC| 0.0595
  N5 (explore, parent R, round 1): Lottery preference: stocks with extreme recent up-moves, positive skew or frequent limit-ups are overpriced by retail an | tried 3, accepted 1, best |IC| 0.0542
  N6 (explore, parent R, round 1): Long-horizon reversal: A-share small caps exhibit medium/long-term reversal over 3-12 months rather than momentum. | tried 3, accepted 0, best |IC| 0.0187
  N7 (explore, parent R, round 1): Trend quality: the smoothness and efficiency of a price path, not just its direction, determines whether trends persist; | tried 3, accepted 1, best |IC| 0.0315
  N8 (explore, parent R, round 1): Intraday structure: where the close sits relative to the day's range and VWAP, averaged over days, reveals end-of-day bu | tried 3, accepted 0, best |IC| 0.0164
  N9 (explore, parent R, round 1): Volume-weighted flow: the direction of returns on heavy-volume days and the share of volume traded on down days reveal n | tried 3, accepted 0, best |IC| 0.0440
  N10 (explore, parent R, round 1): Conditional market response and volatility regime: how a stock behaves on market down days versus up days, and whether i | tried 3, accepted 0, best |IC| 0.0238

== Ledger: 30 candidates: short_only 9, accepted 8, unstable 8, weak 2, correlated 2, crowded 1 ==

== Previous round (1) ==
  [N1] PV_CORR20 = -(ts_corr(close, log((volume + 1)), 20))  -> accepted; Rank IC [0.0471, 0.0385, 0.0077]; long bp [23.87, 23.51, -18.37]; turnover 0.037
  [N1] RV_CORR10 = -(ts_corr(returns, log((volume + 1)), 10))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0336, -0.0038, 0.0051]
  [N1] ABSRET_DVOL_CORR20 = -(ts_corr(abs(returns), log((dollar_volume + 1)), 20))  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC [0.0107, 0.0174, 0.0046]
  [N2] AMIHUD20 = ts_mean((abs(returns) / (dollar_volume + 1)), 20)  -> correlated (rank correlation 0.82 with LOG_DVOL60); Rank IC [0.0157, 0.021, 0.0341]; long bp [-1.92, -1.54, 6.8]; turnover 0.003
  [N2] LOG_DVOL60 = -(log((ts_mean(dollar_volume, 60) + 1)))  -> accepted; Rank IC [0.0309, 0.0323, 0.0437]; long bp [5.75, 7.06, 11.44]; turnover 0.0
  [N2] DVOL_INSTAB20 = -(ts_std(log((dollar_volume + 1)), 20))  -> accepted; Rank IC [0.0666, 0.0369, 0.0215]; long bp [23.03, 12.59, -6.27]; turnover 0.037
  [N3] GAP_MEAN20 = -(ts_mean(((open / delay(close, 1)) - 1), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0058, -0.0089, -0.0147]
  [N3] INTRA_MINUS_GAP20 = (ts_sum(((close / open) - 1), 20) - ts_sum(((open / delay(close, 1)) - 1), 20))  -> short_only (top-quintile excess {'v2019': 8.54, 'v2020': -9.19, 'v2021': -3.71} bp/day: no long-side signal); Rank IC [-0.0462, -0.0176, -0.0297]; long bp [8.54, -9.19, -3.71]; turnover 0.053
  [N3] GAP_STD20 = -(ts_std(((open / delay(close, 1)) - 1), 20))  -> accepted; Rank IC [0.0467, 0.0438, 0.0554]; long bp [-1.89, -0.33, 9.87]; turnover 0.026
  [N4] IVOL60 = -(ts_std((returns - mkt_ret), 60))  -> accepted; Rank IC [0.0567, 0.0572, 0.0645]; long bp [6.3, 8.11, 16.12]; turnover 0.004
  [N4] BETA60 = (-(ts_cov(returns, mkt_ret, 60)) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.004, 0.0233, 0.0016]
  [N4] MKT_CORR60 = -(ts_corr(returns, mkt_ret, 60))  -> accepted; Rank IC [-0.0564, -0.0288, -0.0526]; long bp [21.87, -0.67, 38.48]; turnover 0.013
  [N5] MAX20 = -(ts_max(returns, 20))  -> short_only (top-quintile excess {'v2019': 0.92, 'v2020': -8.69, 'v2021': -1.1} bp/day: no long-side signal); Rank IC [0.0584, 0.0392, 0.0554]; long bp [0.92, -8.69, -1.1]; turnover 0.041
  [N5] SKEW60 = -(ts_skew(returns, 60))  -> accepted; Rank IC [0.0295, 0.0106, 0.0169]; long bp [9.65, -10.72, 5.19]; turnover 0.025
  [N5] LIMITUP_CNT60 = (-(ts_sum(limit_up, 60)) - ts_mean((returns > 0.07), 60))  -> correlated (rank correlation 0.74 with IVOL60); Rank IC [0.0565, 0.054, 0.0521]; long bp [40.02, 22.28, 20.23]; turnover 0.012
  [N6] REV120 = -(pct_change(close, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0328, -0.0132, 0.0364]
  [N6] REV240_SKIP20 = -(((delay(close, 20) / delay(close, 240)) - 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0155, -0.0308, 0.0091]
  [N6] POS_RANK250 = -(ts_rank(close, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0301, -0.0114, 0.0307]
  [N7] TREND_R2_20 = (ts_rsquare(log(close), 20) * sign(ts_slope(log(close), 20)))  -> short_only (top-quintile excess {'v2019': 16.2, 'v2020': -31.21, 'v2021': -13.7} bp/day: no long-side signal); Rank IC [-0.0573, -0.0033, -0.007]; long bp [16.2, -31.21, -13.7]; turnover 0.018
  [N7] PATH_EFF20 = ((close - delay(close, 20)) / (ts_sum(abs(delta(close, 1)), 20) + 1e-12))  -> short_only (top-quintile excess {'v2019': 18.5, 'v2020': -23.72, 'v2021': -17.15} bp/day: no long-side signal); Rank IC [-0.0693, -0.012, -0.0132]; long bp [18.5, -23.72, -17.15]; turnover 0.065
  [N7] TREND_SHARPE60 = (ts_slope(log(close), 60) / (ts_std(returns, 60) + 1e-12))  -> accepted; Rank IC [-0.02, -0.0034, -0.0548]; long bp [6.15, -11.05, 17.18]; turnover 0.002
  [N8] CLV_MEAN10 = ts_mean(((((2 * close) - high) - low) / ((high - low) + 1e-12)), 10)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0246, 0.0158, -0.0098]
  [N8] VWAP_DEV5 = -(ts_mean(((close / vwap) - 1), 5))  -> crowded (family ROC5 already has 6 members (corr -0.53 with ROC5)); Rank IC [0.0234, 0.0089, 0.0169]; long bp [4.22, -7.12, 16.53]; turnover 0.249
  [N8] UPPER_SHADOW20 = -(ts_mean(((high - max(open, close)) / ((high - low) + 1e-12)), 20))  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [0.0087, 0.0104, 0.0024]
  [N9] VW_RET20 = (-(ts_sum((returns * volume), 20)) / (ts_sum(volume, 20) + 1e-12))  -> short_only (top-quintile excess {'v2019': 22.17, 'v2020': -15.03, 'v2021': -12.17} bp/day: no long-side signal); Rank IC [0.0756, 0.0256, 0.0308]; long bp [22.17, -15.03, -12.17]; turnover 0.064
  [N9] DOWN_VOL_SHARE20 = (ts_sum(where((returns < 0), volume, 0), 20) / (ts_sum(volume, 20) + 1e-12))  -> short_only (top-quintile excess {'v2019': 18.77, 'v2020': -5.78, 'v2021': -15.87} bp/day: no long-side signal); Rank IC [0.0465, 0.0175, 0.0008]; long bp [18.77, -5.78, -15.87]; turnover 0.067
  [N9] ABN_DVOL20_120 = -(log(((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 120) + 1)) + 1e-06)))  -> short_only (top-quintile excess {'v2019': -3.1, 'v2020': -16.27, 'v2021': 6.14} bp/day: no long-side signal); Rank IC [0.039, 0.0209, 0.054]; long bp [-3.1, -16.27, 6.14]; turnover 0.005
  [N10] DOWN_DAY_EXCESS60 = ts_mean(where((mkt_ret < 0), (returns - mkt_ret), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0282, 0.007, -0.0358]
  [N10] UP_DAY_EXCESS60 = -(ts_mean(where((mkt_ret > 0), (returns - mkt_ret), 0), 60))  -> short_only (top-quintile excess {'v2019': -12.16, 'v2020': -13.63, 'v2021': -7.13} bp/day: no long-side signal); Rank IC [0.0193, 0.0224, 0.0296]; long bp [-12.16, -13.63, -7.13]; turnover 0.014
  [N10] VOL_REGIME5_60 = (-(ts_std(returns, 5)) / (ts_std(returns, 60) + 1e-12))  -> short_only (top-quintile excess {'v2019': -8.28, 'v2020': -13.41, 'v2021': -3.9} bp/day: no long-side signal); Rank IC [0.0252, 0.0126, 0.0184]; long bp [-8.28, -13.41, -3.9]; turnover 0.209

== Your task (round 2) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market beta and low market co-movement outperform. | factors: ['-(ts_std((returns - mkt_ret), 60))', '(-(ts_cov(returns, mkt_ret, 60)) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', '-(ts_corr(returns, mkt_ret, 60))']
   - 1 x mutate N2: Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn a compensation premium within CSI 1000. | factors: ['ts_mean((abs(returns) / (dollar_volume + 1)), 20)', '-(log((ts_mean(dollar_volume, 60) + 1)))', '-(ts_std(log((dollar_volume + 1)), 20))']
   - 1 x mutate N5: Lottery preference: stocks with extreme recent up-moves, positive skew or frequent limit-ups are overpriced by retail and underperform. | factors: ['-(ts_max(returns, 20))', '-(ts_skew(returns, 60))', '(-(ts_sum(limit_up, 60)) - ts_mean((returns > 0.07), 60))']
   - 1 x crossover N4 x N5: [Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market b] x [Lottery preference: stocks with extreme recent up-moves, positive skew or frequent limit-u]
   - 1 x crossover N3 x N7: [Overnight vs intraday return decomposition: persistent overnight gains reflect retail open] x [Trend quality: the smoothness and efficiency of a price path, not just its direction, dete]
   - 1 x crossover N2 x N7: [Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn ] x [Trend quality: the smoothness and efficiency of a price path, not just its direction, dete]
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
