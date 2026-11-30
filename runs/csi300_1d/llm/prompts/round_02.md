You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 300, replace up to 5 names a day,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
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
  [1] XS_RANK_MEAN120 = ts_mean(rank(returns), 120) | Rank IC [0.0064, 0.0302, 0.0115] | long bp [2.66, 10.6, -3.71] | turnover 0.014 | residual IC [0.0043, 0.0251, 0.0035]
  [1] BREADTH_CORR60 = ts_corr(returns, mkt_breadth, 60) | Rank IC [0.0264, 0.0061, 0.0169] | long bp [2.47, -1.87, -0.13] | turnover 0.01 | residual IC [0.0176, 0.0048, 0.0068]
  [1] RANGE_VOV60 = (ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06)) | Rank IC [-0.0258, -0.0293, -0.0036] | long bp [3.44, 10.67, -0.27] | turnover 0.013 | residual IC [-0.0091, -0.0126, -0.0032]
  [1] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0053] | long bp [2.7, 14.37, -1.64] | turnover 0.005 | residual IC [0.0022, 0.0103, 0.0053]

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Round 0 only seeded 20 short-horizon (1-20 day) Alpha158 price/volume features; no expansions were tested yet, so there is no evidence beyond the fact that short momentum, reversal, volatility and volume-ratio themes are already covered and will be absorbed by the residual regression.
  N1 (explore, parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns carry different investor clienteles in A-shares; persiste | tried 3, accepted 0, best |IC| 0.0125
  N2 (explore, parent R, round 1): Price impact per unit of traded value (Amihud illiquidity) and long-horizon changes in trading value capture a liquidity | tried 3, accepted 0, best |IC| 0.0147
  N3 (explore, parent R, round 1): How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) determines its risk premium and de | tried 3, accepted 1, best |IC| 0.0113
  N4 (explore, parent R, round 1): Price-limit hits are discrete attention and constraint events in A-shares; their frequency and recency predict continuat | tried 3, accepted 0, best |IC| 0.0115
  N5 (explore, parent R, round 1): Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high proximity) contain information  | tried 3, accepted 1, best |IC| 0.0118
  N6 (explore, parent R, round 1): The shape of the return distribution (skewness, extreme daily gains, tail asymmetry) captures lottery preference, which  | tried 3, accepted 0, best |IC| 0.0084
  N7 (explore, parent R, round 1): Where volume concentrates (up versus down days, high versus low price) reveals the direction of informed accumulation or | tried 3, accepted 0, best |IC| 0.0120
  N8 (explore, parent R, round 1): Persistent intraday positioning of the close relative to VWAP and to the day's range reflects end-of-day institutional b | tried 3, accepted 0, best |IC| 0.0143
  N9 (explore, parent R, round 1): Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression brea | tried 3, accepted 1, best |IC| 0.0119
  N10 (explore, parent R, round 1): Consistency of cross-sectional outperformance (how often and how stably a stock ranks high) distinguishes durable relati | tried 3, accepted 1, best |IC| 0.0111

== Ledger: 30 candidates: weak 19, unstable 7, accepted 4 ==

== Previous round (1) ==
  [N1] OVN_MOM20 = ts_sum(log((open / delay(close, 1))), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0003, 0.0014, -0.0048]
  [N1] INTRA_MINUS_OVN20 = (ts_sum(log((close / open)), 20) - ts_sum(log((open / delay(close, 1))), 20))  -> weak (mean |Rank IC| 0.0125 < 0.015); Rank IC [-0.0219, -0.0066, -0.0089]
  [N1] GAP_INTRA_CORR40 = ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.013, 0.0023, -0.0031]
  [N2] AMIHUD60 = log((ts_mean((abs(returns) / (dollar_volume + 1)), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [-0.0212, -0.0169, -0.006]
  [N2] DV_TREND20_120 = log((ts_mean(dollar_volume, 20) / ts_mean(dollar_volume, 120)))  -> weak (mean |Rank IC| 0.0137 < 0.015); Rank IC [-0.014, -0.0097, -0.0174]
  [N2] AMIHUD_CHANGE = log(((ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-12) / (ts_mean((abs(returns) / (dollar_volume + 1)), 120) + 1e-12)))  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC [0.0092, 0.0118, 0.0145]
  [N3] MKT_CORR120 = ts_corr(returns, mkt_ret, 120)  -> weak (mean |Rank IC| 0.0113 < 0.015); Rank IC [0.0189, 0.0036, 0.0113]
  [N3] DOWN_CAPTURE60 = (ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 60) / (ts_sum((mkt_ret < 0), 60) + 1))  -> weak (mean |Rank IC| 0.0049 < 0.015); Rank IC [-0.0129, -0.0005, -0.0012]
  [N3] BREADTH_CORR60 = ts_corr(returns, mkt_breadth, 60)  -> accepted; Rank IC [0.0264, 0.0061, 0.0169]; long bp [2.47, -1.87, -0.13]; turnover 0.01; residual IC [0.0176, 0.0048, 0.0068]
  [N4] LIMITUP_COUNT60 = ts_sum(limit_up, 60)  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [-0.0135, -0.0124, -0.0086]
  [N4] LIMIT_NET120 = ts_sum((limit_up - limit_down), 120)  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [-0.009, -0.0099, -0.0107]
  [N4] DAYS_SINCE_LIMITUP = where((ts_sum(limit_up, 60) > 0), ts_argmax(limit_up, 60), 60)  -> weak (mean |Rank IC| 0.0101 < 0.015); Rank IC [0.0118, 0.0104, 0.0082]
  [N5] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1)  -> accepted; Rank IC [0.0167, 0.0322, 0.0053]; long bp [2.7, 14.37, -1.64]; turnover 0.005; residual IC [0.0022, 0.0103, 0.0053]
  [N5] TREND_QUALITY120 = (ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [0.0061, 0.0226, 0.0024]
  [N5] HIGH252_PROX = ((close / ts_max(high, 252)) - 1)  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC [0.0058, 0.0233, 0.0063]
  [N6] RET_SKEW60 = ts_skew(returns, 60)  -> weak (mean |Rank IC| 0.0046 < 0.015); Rank IC [-0.0042, -0.0084, -0.0011]
  [N6] MAX_RET20 = (ts_max(returns, 20) / (ts_std(returns, 60) + 1e-06))  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [-0.0087, -0.0064, -0.0101]
  [N6] TAIL_ASYM120 = (ts_quantile(returns, 120, 0.9) + ts_quantile(returns, 120, 0.1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0045, 0.0129, -0.0058]
  [N7] VW_RET_GAP20 = ((ts_sum((returns * dollar_volume), 20) / (ts_sum(dollar_volume, 20) + 1)) - ts_mean(returns, 20))  -> weak (mean |Rank IC| 0.0120 < 0.015); Rank IC [-0.015, -0.0063, -0.0148]
  [N7] UPVOL_SHARE120 = (ts_sum(where((returns > 0), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.012, 0.0089, -0.0066]
  [N7] VOL_ABSRET_CORR60 = ts_corr(abs(returns), log((dollar_volume + 1)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.012, -0.0031, -0.0034]
  [N8] CLOSE_VWAP10 = ts_mean(((close / vwap) - 1), 10)  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC [-0.0136, -0.0095, -0.0172]
  [N8] UPPER_SHADOW20 = ts_mean(((high - max(open, close)) / close), 20)  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [-0.0198, -0.0005, -0.0225]
  [N8] CLV_MEAN20 = ts_mean(((((2 * close) - high) - low) / ((high - low) + 1e-12)), 20)  -> weak (mean |Rank IC| 0.0094 < 0.015); Rank IC [-0.0143, -0.0016, -0.0123]
  [N9] VOL_RATIO10_120 = (ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))  -> weak (mean |Rank IC| 0.0095 < 0.015); Rank IC [-0.014, -0.0077, -0.0068]
  [N9] RANGE_EXPAND5_60 = (ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [-0.0124, -0.0072, -0.0161]
  [N9] RANGE_VOV60 = (ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06))  -> accepted; Rank IC [-0.0258, -0.0293, -0.0036]; long bp [3.44, 10.67, -0.27]; turnover 0.013; residual IC [-0.0091, -0.0126, -0.0032]
  [N10] BEAT_IDX_FREQ60 = ts_mean((returns > index_ret), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.005, 0.0156, -0.0087]
  [N10] XS_RANK_MEAN120 = ts_mean(rank(returns), 120)  -> accepted; Rank IC [0.0064, 0.0302, 0.0115]; long bp [2.66, 10.6, -3.71]; turnover 0.014; residual IC [0.0043, 0.0251, 0.0035]
  [N10] XS_RANK_STD60 = ts_std(rank(returns), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0125, 0.0, -0.0209]

== Your task (round 2) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N9: Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression breakouts that predict f | factors: ['(ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))', '(ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06))', '(ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06))']
   - 1 x mutate N5: Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high proximity) contain information beyond the 5-60 day  | factors: ['((delay(close, 20) / delay(close, 250)) - 1)', '(ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))', '((close / ts_max(high, 252)) - 1)']
   - 1 x mutate N3: How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) determines its risk premium and defensive quality, whi | factors: ['ts_corr(returns, mkt_ret, 120)', '(ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 60) / (ts_sum((mkt_ret < 0), 60) + 1))', 'ts_corr(returns, mkt_breadth, 60)']
   - 1 x crossover N9 x N3: [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N10 x N2: [Consistency of cross-sectional outperformance (how often and how stably a stock ranks high] x [Price impact per unit of traded value (Amihud illiquidity) and long-horizon changes in tra]
   - 1 x crossover N5 x N2: [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p] x [Price impact per unit of traded value (Amihud illiquidity) and long-horizon changes in tra]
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
