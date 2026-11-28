You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 300, replace up to
5 names a day, trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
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
  open, high, low, close, volume, returns (close-to-close), vwap (proxy: (high+low+close)/3),
  dollar_volume (close * volume)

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

== Library: 21 factors in 8 families (family size, representative, stats) ==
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
  [1] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0021] | long bp [2.7, 14.37, -3.3] | turnover 0.005

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Seed library holds 20 single-member Alpha158 families, all short-horizon (<=20d) price/volume ratios; nothing yet covers volume-price correlation, overnight gaps, liquidity, long-horizon momentum, lottery/skew, trend quality or 52-week anchoring, so round 1 explores those.
  N1 (explore, parent R, round 1): The co-movement of price and volume reveals whether moves are driven by informed accumulation or by speculative crowding | tried 3, accepted 0, best |IC| 0.0142
  N2 (explore, parent R, round 1): Intermediate and long-horizon momentum, skipping the most recent month, captures slow information diffusion distinct fro | tried 3, accepted 1, best |IC| 0.0170
  N3 (explore, parent R, round 1): Long-window volatility regimes (low-volatility anomaly, downside risk, volatility instability) predict returns at a hori | tried 3, accepted 0, best |IC| 0.0129
  N4 (explore, parent R, round 1): Overnight gaps and the split between overnight and intraday returns capture different investor clienteles (retail at the | tried 3, accepted 0, best |IC| 0.0122
  N5 (explore, parent R, round 1): Liquidity level and liquidity trend carry a premium: illiquid stocks earn compensation and rising turnover signals atten | tried 3, accepted 0, best |IC| 0.0165
  N6 (explore, parent R, round 1): Persistent intraday bar structure (where the close sits in the range, shadows, close vs vwap) over a month reveals buyin | tried 3, accepted 0, best |IC| 0.0130
  N7 (explore, parent R, round 1): Trend quality (smoothness and linearity of the price path) separates durable trends from noisy ones. | tried 3, accepted 0, best |IC| 0.0119
  N8 (explore, parent R, round 1): Lottery-like return distributions (extreme daily maxima, positive skew) are overpriced by retail investors. | tried 3, accepted 0, best |IC| 0.0150
  N9 (explore, parent R, round 1): Returns earned on high-volume days carry different information than returns on quiet days; volume-weighted return condit | tried 3, accepted 0, best |IC| 0.0227
  N10 (explore, parent R, round 1): Anchoring to the 52-week high/low range causes under-reaction near highs and over-pessimism near lows. | tried 3, accepted 0, best |IC| 0.0115

== Ledger: 30 candidates: weak 13, unstable 12, short_only 3, accepted 1, correlated 1 ==

== Previous round (1) ==
  [N1] CORR_CLOSE_LOGVOL20 = ts_corr(close, log(volume), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0205, -0.022, 0.0]
  [N1] CORR_RET_DLOGVOL20 = ts_corr(returns, delta(log(volume), 1), 20)  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [-0.0202, -0.0113, -0.0072]
  [N1] CORR_ABSRET_LOGVOL20 = ts_corr(abs(returns), log(volume), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0032, -0.0086, -0.0036]
  [N2] MOM_120_20 = ((delay(close, 20) / delay(close, 120)) - 1)  -> weak (mean |Rank IC| 0.0123 < 0.015); Rank IC [0.0026, 0.0276, 0.0068]
  [N2] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1)  -> accepted; Rank IC [0.0167, 0.0322, 0.0021]; long bp [2.7, 14.37, -3.3]; turnover 0.005
  [N2] SHARPE_MOM120 = (ts_mean(returns, 120) / (ts_std(returns, 120) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0043, 0.0207, -0.0028]
  [N3] RET_VOL60 = -(ts_std(returns, 60))  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [0.0115, 0.0031, 0.024]
  [N3] DOWNSIDE_VOL60 = -(sqrt(ts_mean((min(returns, 0) * min(returns, 0)), 60)))  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [0.0077, 0.0021, 0.0209]
  [N3] VOL_OF_VOL60 = (ts_std(ts_std(returns, 5), 60) / (ts_mean(ts_std(returns, 5), 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0129, -0.0186, 0.0014]
  [N4] GAP_MEAN20 = ts_mean(((open / delay(close, 1)) - 1), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0005, 0.0011, -0.0047]
  [N4] OVERNIGHT_MINUS_INTRADAY20 = (ts_sum(log((open / delay(close, 1))), 20) - ts_sum(log((close / open)), 20))  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [0.0219, 0.0066, 0.0082]
  [N4] GAP_STD20 = ts_std(((open / delay(close, 1)) - 1), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0118, 0.0002, -0.0234]
  [N5] AMIHUD20 = log((ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-12))  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [-0.0178, -0.0115, -0.0018]
  [N5] LOG_DVOL60 = -(log((ts_mean(dollar_volume, 60) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0118, -0.0129, 0.0094]
  [N5] TURNOVER_TREND20_120 = log((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1)))  -> short_only (top-quintile excess {'v2019': -0.85, 'v2020': -0.09, 'v2021': -0.65} bp/day: no long-side signal); Rank IC [-0.0151, -0.0177, -0.0166]; long bp [-0.85, -0.09, -0.65]; turnover 0.007
  [N6] CLV_MEAN20 = ts_mean(((((2 * close) - high) - low) / ((high - low) + 1e-12)), 20)  -> weak (mean |Rank IC| 0.0092 < 0.015); Rank IC [-0.0143, -0.0016, -0.0116]
  [N6] UPPER_SHADOW_MEAN20 = ts_mean(((high - max(open, close)) / ((high - low) + 1e-12)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0031, 0.0034, 0.0114]
  [N6] CLOSE_VWAP_MEAN10 = ts_mean(((close / vwap) - 1), 10)  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [-0.0136, -0.0095, -0.0158]
  [N7] RSQ60 = ts_rsquare(log(close), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0054, 0.0034, -0.0025]
  [N7] SLOPE_X_RSQ60 = (ts_slope(log(close), 60) * ts_rsquare(log(close), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0061, 0.0106, -0.0162]
  [N7] RESI_Z20 = (ts_resi(log(close), 20) / (ts_std(returns, 20) + 1e-12))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [-0.0067, -0.0161, -0.0128]
  [N8] MAXRET20 = -(ts_mean(ts_max(returns, 5), 20))  -> weak (mean |Rank IC| 0.0150 < 0.015); Rank IC [0.0169, 0.0017, 0.0263]
  [N8] SKEW60 = -(ts_skew(returns, 60))  -> weak (mean |Rank IC| 0.0043 < 0.015); Rank IC [0.0042, 0.0084, 0.0004]
  [N8] TAIL_ASYM20 = ((ts_max(returns, 20) + ts_min(returns, 20)) / (ts_std(returns, 20) + 1e-12))  -> weak (mean |Rank IC| 0.0038 < 0.015); Rank IC [-0.0055, -0.0017, -0.0043]
  [N9] VW_RET20 = (ts_sum((returns * volume), 20) / (ts_sum(volume, 20) + 1))  -> short_only (top-quintile excess {'v2019': 1.44, 'v2020': -4.0, 'v2021': 0.33} bp/day: no long-side signal); Rank IC [-0.0236, -0.0082, -0.0148]; long bp [1.44, -4.0, 0.33]; turnover 0.06
  [N9] HIGHVOL_DAY_RET20 = ts_sum(where((volume > ts_mean(volume, 20)), returns, 0), 20)  -> correlated (rank correlation 0.77 with ROC20); Rank IC [-0.0233, -0.0118, -0.0158]; long bp [1.62, 0.36, -0.42]; turnover 0.054
  [N9] LOGVOL_Z60 = ts_zscore(log((volume + 1)), 60)  -> short_only (top-quintile excess {'v2019': 1.02, 'v2020': -1.27, 'v2021': -0.97} bp/day: no long-side signal); Rank IC [-0.0323, -0.0201, -0.0158]; long bp [1.02, -1.27, -0.97]; turnover 0.399
  [N10] HIGH252_DIST = ((close / ts_max(high, 252)) - 1)  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [0.0058, 0.0233, 0.0053]
  [N10] POS252 = ((close - ts_min(low, 252)) / ((ts_max(high, 252) - ts_min(low, 252)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0047, 0.0209, -0.0079]
  [N10] ARGMAX_ARGMIN252 = (ts_argmax(close, 252) - ts_argmin(close, 252))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0106, 0.0232, -0.0013]

== Your task (round 2) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N2: Intermediate and long-horizon momentum, skipping the most recent month, captures slow information diffusion distinct from short-term reversa | factors: ['((delay(close, 20) / delay(close, 120)) - 1)', '((delay(close, 20) / delay(close, 250)) - 1)', '(ts_mean(returns, 120) / (ts_std(returns, 120) + 1e-12))']
   - 1 x mutate N9: Returns earned on high-volume days carry different information than returns on quiet days; volume-weighted return conditions momentum on par | factors: ['(ts_sum((returns * volume), 20) / (ts_sum(volume, 20) + 1))', 'ts_sum(where((volume > ts_mean(volume, 20)), returns, 0), 20)', 'ts_zscore(log((volume + 1)), 60)']
   - 1 x mutate N5: Liquidity level and liquidity trend carry a premium: illiquid stocks earn compensation and rising turnover signals attention-driven overpric | factors: ['log((ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-12))', '-(log((ts_mean(dollar_volume, 60) + 1)))', 'log((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1)))']
   - 1 x crossover N2 x N5: [Intermediate and long-horizon momentum, skipping the most recent month, captures slow info] x [Liquidity level and liquidity trend carry a premium: illiquid stocks earn compensation and]
   - 1 x crossover N8 x N1: [Lottery-like return distributions (extreme daily maxima, positive skew) are overpriced by ] x [The co-movement of price and volume reveals whether moves are driven by informed accumulat]
   - 1 x crossover N9 x N1: [Returns earned on high-volume days carry different information than returns on quiet days;] x [The co-movement of price and volume reveals whether moves are driven by informed accumulat]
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
