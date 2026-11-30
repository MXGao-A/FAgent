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

== Library: 24 factors in 12 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Seed library holds only short-horizon (1-20d) price momentum/reversal, volume ratio, volatility and candle-shape factors; no event flags, gaps, liquidity, market-relative, long-horizon or regime factors yet, so round 1 explores those gaps.
  N1 (explore, parent R, round 1): Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aft | tried 3, accepted 1, best |IC| 0.0298
  N2 (explore, parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their pe | tried 3, accepted 1, best |IC| 0.0148
  N3 (explore, parent R, round 1): Price impact per unit of traded value (Amihud illiquidity) and its change carry an illiquidity premium and liquidity-sho | tried 3, accepted 0, best |IC| 0.0222
  N4 (explore, parent R, round 1): Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative strength predict returns via low- | tried 3, accepted 1, best |IC| 0.0143
  N5 (explore, parent R, round 1): Long-horizon trend information (12-1 month momentum, 52-week-high anchoring, trend smoothness) is priced beyond the 5-60 | tried 3, accepted 0, best |IC| 0.0077
  N6 (explore, parent R, round 1): Lottery-like return distributions (extreme daily maxima, positive skew, asymmetric tails) are overpriced by retail inves | tried 3, accepted 0, best |IC| 0.0410
  N7 (explore, parent R, round 1): How volume is distributed between up and down days, and how it co-moves with daily amplitude, reveals accumulation or di | tried 3, accepted 1, best |IC| 0.0138
  N8 (explore, parent R, round 1): Persistent intraday structure (closing above VWAP, closing location within the range, upper-shadow selling) over weeks t | tried 3, accepted 0, best |IC| 0.0109
  N9 (explore, parent R, round 1): Volatility regimes (short-versus-long volatility term structure and volatility-of-volatility) predict returns as risk is | tried 3, accepted 0, best |IC| 0.0310
  N10 (explore, parent R, round 1): Stocks' behaviour conditional on market state (down days, breadth, asymmetric up/down co-movement) reveals defensive qua | tried 3, accepted 0, best |IC| 0.0110

== Ledger: 30 candidates: weak 9, redundant 6, unstable 6, short_only 5, accepted 4 ==

== Previous round (1) ==
  [N1] LIMITUP_FREQ60 = ts_sum(limit_up, 60)  -> accepted; Rank IC [-0.0407, -0.0355, -0.0243]; long bp [nan, 17.2, nan]; turnover 0.012; residual IC [-0.0119, -0.0087, -0.0002]
  [N1] LIMIT_NET20 = (ts_sum(limit_down, 20) - ts_sum(limit_up, 20))  -> short_only (top-quintile excess {'y2019': 2.9, 'y2020': -18.03, 'y2021': -10.02} bp/day: no long-side signal); Rank IC [0.044, 0.0241, 0.0213]; long bp [2.9, -18.03, -10.02]; turnover 0.05
  [N1] LIMITUP_FADE20 = (ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))  -> redundant (residual IC [0.0084, -0.0019, 0.0015] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0439, 0.0302, 0.0251]; long bp [nan, nan, nan]; turnover 0.066
  [N2] OVERNIGHT_MOM20 = ts_sum(log((open / delay(close, 1))), 20)  -> weak (mean |Rank IC| 0.0075 < 0.015); Rank IC [0.0034, 0.0068, 0.0124]
  [N2] INTRA_MINUS_OVERNIGHT60 = (ts_mean(log((close / open)), 60) - ts_mean(log((open / delay(close, 1))), 60))  -> accepted; Rank IC [-0.0334, -0.0214, -0.0248]; long bp [3.67, 2.48, 4.21]; turnover 0.016; residual IC [-0.0158, -0.014, -0.005]
  [N2] GAP_UP_FAIL40 = ts_mean(where((open > delay(close, 1)), (close < open), 0), 40)  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC [0.0197, 0.0165, 0.0083]
  [N3] AMIHUD60 = log((ts_mean((abs(returns) / (dollar_volume + 1)), 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0036, -0.0001, 0.0096]
  [N3] AMIHUD_TREND = log(((ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-12) / (ts_mean((abs(returns) / (dollar_volume + 1)), 120) + 1e-12)))  -> redundant (residual IC [-0.0084, 0.0103, 0.0062] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0167, 0.0263, 0.0239]; long bp [-0.45, -0.19, 1.38]; turnover 0.014
  [N3] DV_REL_TREND = (rank(log((ts_mean(dollar_volume, 20) + 1))) - rank(log((ts_mean(dollar_volume, 120) + 1))))  -> short_only (top-quintile excess {'y2019': 0.96, 'y2020': -3.12, 'y2021': 1.71} bp/day: no long-side signal); Rank IC [-0.0235, -0.0176, -0.0254]; long bp [0.96, -3.12, 1.71]; turnover 0.006
  [N4] BETA_MKT60 = (ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0016, -0.0084, -0.0051]
  [N4] IDIO_SHARE60 = (ts_std((returns - mkt_ret), 60) / (ts_std(returns, 60) + 1e-12))  -> accepted; Rank IC [-0.0431, -0.0251, -0.0232]; long bp [6.63, 2.5, 7.67]; turnover 0.014; residual IC [-0.0099, -0.0064, -0.0097]
  [N4] REL_IDX_60_5 = (ts_sum((returns - index_ret), 60) - ts_sum((returns - index_ret), 5))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [-0.0188, -0.0054, -0.0187]
  [N5] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1)  -> weak (mean |Rank IC| 0.0077 < 0.015); Rank IC [0.0058, 0.0147, 0.0026]
  [N5] HIGH52_PROX = (close / ts_max(high, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.0128, 0.0024]
  [N5] TREND_QUALITY120 = (ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0031, 0.0058, -0.0123]
  [N6] MAX_RET20 = ts_max(returns, 20)  -> short_only (top-quintile excess {'y2019': 1.66, 'y2020': -2.06, 'y2021': 0.25} bp/day: no long-side signal); Rank IC [-0.0476, -0.0356, -0.0399]; long bp [1.66, -2.06, 0.25]; turnover 0.041
  [N6] SKEW60 = ts_skew(returns, 60)  -> redundant (residual IC [-0.0006, 0.0021, -0.0028] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0239, -0.013, -0.0138]; long bp [2.41, -1.91, 0.88]; turnover 0.025
  [N6] TAIL_ASYM60 = (ts_quantile(returns, 60, 0.9) + ts_quantile(returns, 60, 0.1))  -> redundant (residual IC [0.0003, 0.0014, -0.0026] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0218, -0.0141, -0.0227]; long bp [2.1, -3.22, 1.58]; turnover 0.03
  [N7] UP_VOL_SHARE40 = (ts_sum(where((returns > 0), volume, 0), 40) / (ts_sum(volume, 40) + 1e-12))  -> accepted; Rank IC [-0.0243, -0.0155, -0.0242]; long bp [2.61, -0.32, 0.71]; turnover 0.036; residual IC [-0.0052, -0.0055, -0.0052]
  [N7] RET_RELVOL_CORR120 = ts_corr(returns, (volume / ts_mean(volume, 20)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0168, 0.0012, -0.0101]
  [N7] AMP_VOL_CORR60 = ts_corr(((high / low) - 1), volume, 60)  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [-0.0206, -0.0152, -0.0057]
  [N8] CLOSE_VWAP_MEAN20 = ts_mean(((close - vwap) / vwap), 20)  -> redundant (residual IC [-0.0006, 0.0018, 0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0255, -0.0133, -0.0157]; long bp [2.96, 0.5, 2.48]; turnover 0.064
  [N8] CLV_SHIFT_20_120 = (ts_mean(((close - low) / ((high - low) + 1e-12)), 20) - ts_mean(((close - low) / ((high - low) + 1e-12)), 120))  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC [-0.015, -0.0106, -0.0072]
  [N8] UPPER_SHADOW60 = ts_mean(((high - max(open, close)) / ((high - low) + 1e-12)), 60)  -> weak (mean |Rank IC| 0.0023 < 0.015); Rank IC [-0.0011, -0.0008, -0.005]
  [N9] VOL_TERM_10_120 = (ts_std(returns, 10) / (ts_std(returns, 120) + 1e-12))  -> short_only (top-quintile excess {'y2019': -0.16, 'y2020': -1.04, 'y2021': -0.42} bp/day: no long-side signal); Rank IC [-0.0292, -0.0272, -0.0257]; long bp [-0.16, -1.04, -0.42]; turnover 0.077
  [N9] RANGE_TERM_5_60 = (ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-12))  -> short_only (top-quintile excess {'y2019': 1.44, 'y2020': -4.24, 'y2021': -0.45} bp/day: no long-side signal); Rank IC [-0.0409, -0.0255, -0.0266]; long bp [1.44, -4.24, -0.45]; turnover 0.091
  [N9] VOL_OF_VOL60 = (ts_std(ts_std(returns, 5), 60) / (ts_mean(ts_std(returns, 5), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [-0.0153, -0.0125, -0.0057]
  [N10] DOWNMKT_EXCESS60 = (ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 60) / (ts_sum((mkt_ret < 0), 60) + 1))  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [-0.017, -0.0027, -0.0133]
  [N10] BREADTH_CORR60 = ts_corr(returns, mkt_breadth, 60)  -> redundant (residual IC [0.0058, -0.0015, -0.0033] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0443, 0.0281, 0.0282]; long bp [6.05, 2.65, 6.06]; turnover 0.012
  [N10] DOWN_UP_CORR_ASYM120 = (ts_corr(min(returns, 0), min(mkt_ret, 0), 120) - ts_corr(max(returns, 0), max(mkt_ret, 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0209, -0.0075, 0.0005]

== Your task (round 2) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N2: Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their persistent divergence  | factors: ['ts_sum(log((open / delay(close, 1))), 20)', '(ts_mean(log((close / open)), 60) - ts_mean(log((open / delay(close, 1))), 60))', 'ts_mean(where((open > delay(close, 1)), (close < open), 0), 40)']
   - 1 x mutate N4: Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative strength predict returns via low-beta and idiosyncrat | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', '(ts_std((returns - mkt_ret), 60) / (ts_std(returns, 60) + 1e-12))', '(ts_sum((returns - index_ret), 60) - ts_sum((returns - index_ret), 5))']
   - 1 x crossover N1 x N4: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative str]
   - 1 x crossover N7 x N6: [How volume is distributed between up and down days, and how it co-moves with daily amplitu] x [Lottery-like return distributions (extreme daily maxima, positive skew, asymmetric tails) ]
   - 1 x crossover N2 x N6: [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv] x [Lottery-like return distributions (extreme daily maxima, positive skew, asymmetric tails) ]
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
