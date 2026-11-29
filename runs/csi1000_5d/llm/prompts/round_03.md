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

== Library: 33 factors in 16 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] IVOL60 = -(ts_std((returns - mkt_ret), 60)) | Rank IC [0.0567, 0.0572, 0.0645] | long bp [6.3, 8.11, 16.12] | turnover 0.004
        also: GAP_STD20, MKT_CORR60, LOG_DVOL60
  [3] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, VMAX_RET_SIGN20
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
  [1] VMAX_AGE60 = ts_argmax(volume, 60) | Rank IC [-0.0454, -0.0179, -0.0245] | long bp [15.74, -4.47, 1.63] | turnover 0.061
  [1] LIMITDOWN_CNT60 = -(ts_sum(limit_down, 60)) | Rank IC [0.0193, 0.022, 0.0233] | long bp [nan, -65.11, nan] | turnover 0.014
  [1] VOL_AUTOCORR60 = -(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60)) | Rank IC [0.0232, 0.032, 0.0064] | long bp [11.76, 26.01, -11.24] | turnover 0.008
  [1] DELAY_SHARE60 = (abs(ts_corr(returns, delay(mkt_ret, 1), 60)) / ((abs(ts_corr(returns, delay(mkt_ret, 1), 60)) + abs(ts_corr(returns, mkt_ret, 60))) + 1e-06)) | Rank IC [-0.0226, -0.0111, -0.0234] | long bp [10.62, -1.52, 9.7] | turnover 0.069

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Seed library only covers short-horizon (<=20d) price momentum, volume ratios, simple range/volatility and candle shape; no nodes have been expanded yet, so no evidence exists beyond the seed families. Uncovered: volume-price correlation, liquidity/illiquidity, overnight gaps, market beta/idiosyncrat
  N1 (explore, parent R, round 1): Price-volume co-movement: stocks whose price rises on rising volume are crowded by retail chasing and subsequently rever | tried 3, accepted 1, best |IC| 0.0311
      notes: Only the 20-day price-level/volume correlation (PV_CORR20) worked, with IC decaying to 0.008 and long side failing in 2021; return-volume correlations at 10d and abs-return/volume were unstable or weak, so the signal lives in price-level co-movement, not daily return-volume links.
  N2 (explore, parent R, round 1): Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn a compensation premium within  | tried 3, accepted 2, best |IC| 0.0417
      notes: Strong: low traded value (LOG_DVOL60) and unstable traded value (DVOL_INSTAB20) both accepted; Amihud was 0.82 correlated with size-liquidity, so further work should use non-size liquidity proxies (price stickiness, spread estimators).
  N3 (explore, parent R, round 1): Overnight vs intraday return decomposition: persistent overnight gains reflect retail opening-auction demand that is ove | tried 3, accepted 1, best |IC| 0.0486
      notes: Gap volatility (GAP_STD20) gave stable IC ~0.05 but weak long side; mean gap was unstable and intraday-minus-gap was short-only, so the level of overnight returns is not reliably priced but its dispersion and consistency may be.
  N4 (explore, parent R, round 1): Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market beta and low market co-movement | tried 3, accepted 2, best |IC| 0.0595
      notes: Best node: IVOL60 has stable IC ~0.06 with positive long bp in all years and MKT_CORR60 adds a strong long side; beta alone was unstable, so idiosyncratic risk rather than systematic exposure drives the effect.
  N5 (explore, parent R, round 1): Lottery preference: stocks with extreme recent up-moves, positive skew or frequent limit-ups are overpriced by retail an | tried 3, accepted 1, best |IC| 0.0542
      notes: Lottery signals have strong IC (MAX20 0.05, limit-up count 0.055 with large long bp) but MAX20 is short-only and limit-up count is 0.74 correlated with IVOL60; skew alone is weak and long side flips in 2020.
  N6 (explore, parent R, round 1): Long-horizon reversal: A-share small caps exhibit medium/long-term reversal over 3-12 months rather than momentum. | tried 3, accepted 0, best |IC| 0.0187
      notes: Long-horizon reversal at 120-250 days flips sign across years in all three forms; avoid plain long-window price levels.
  N7 (explore, parent R, round 1): Trend quality: the smoothness and efficiency of a price path, not just its direction, determines whether trends persist; | tried 3, accepted 1, best |IC| 0.0315
      notes: Short-window trend smoothness (R2, path efficiency) is short-only with 2020 long side strongly negative; only the 60-day risk-adjusted slope passed, with mixed-sign long bp.
  N8 (explore, parent R, round 1): Intraday structure: where the close sits relative to the day's range and VWAP, averaged over days, reveals end-of-day bu | tried 3, accepted 0, best |IC| 0.0164
      notes: Close location value and upper shadow averages were unstable or weak; VWAP deviation was absorbed by the full ROC5 family, so intraday location mostly restates short-term reversal.
  N9 (explore, parent R, round 1): Volume-weighted flow: the direction of returns on heavy-volume days and the share of volume traded on down days reveal n | tried 3, accepted 0, best |IC| 0.0440
      notes: Volume-weighted return and down-volume share have high IC (up to 0.076) but are all short-only with negative long bp in 2020-2021; flow signals identify losers, not winners.
  N10 (explore, parent R, round 1): Conditional market response and volatility regime: how a stock behaves on market down days versus up days, and whether i | tried 3, accepted 0, best |IC| 0.0238
      notes: Conditional up/down-day excess returns and short/long vol regime were unstable or short-only; market-state conditioning on mkt_ret sign adds little beyond IVOL.
  N11 (explore, parent R, round 2): Price delay: stocks that incorporate market-wide information slowly (lagged response to the market, mean-reverting multi | tried 3, accepted 1, best |IC| 0.0190
  N12 (explore, parent R, round 2): Listing maturity and neglect: newly listed A-shares are overpriced by retail speculation and decay, while seasoned, ligh | tried 3, accepted 0, best |IC| 0.0291
  N13 (explore, parent R, round 2): Size-style exposure: the CSI 1000 cap-weighted index minus the equal-weighted pool captures a larger-vs-smaller style fa | tried 3, accepted 0, best |IC| 0.0069
  N14 (explore, parent R, round 2): Attention shock timing: the recency and persistence of volume spikes reveals retail attention cycles; stocks long past t | tried 3, accepted 3, best |IC| 0.0328
  N15 (mutate, parent N4, round 2): Liquidity and volatility commonality: stocks whose trading activity and idiosyncratic moves surge when the market is str | tried 3, accepted 0, best |IC| 0.0164
  N16 (mutate, parent N2, round 2): Non-size illiquidity: price stickiness (zero-return days), effective bid-ask bounce (Roll) and asymmetric down-side pric | tried 3, accepted 0, best |IC| 0.0225
  N17 (mutate, parent N5, round 2): Anchoring and capital-gains overhang: investors anchor on their volume-weighted cost basis and recent highs; stocks trad | tried 3, accepted 1, best |IC| 0.0317
  N18 (crossover, parent N4, round 2): Idiosyncratic lottery: the lottery effect is strongest in market-adjusted extremes scaled by each stock's own idiosyncra | tried 3, accepted 0, best |IC| 0.0291
  N19 (crossover, parent N3, round 2): Quality of the overnight and intraday paths: consistent overnight gaps reflect persistent retail auction demand that rev | tried 3, accepted 0, best |IC| 0.0315
  N20 (crossover, parent N2, round 2): Quiet trends in illiquid stocks: smooth price paths in thinly traded stocks reflect slow informed accumulation and persi | tried 3, accepted 0, best |IC| 0.0079

== Ledger: 60 candidates: unstable 21, accepted 13, short_only 13, weak 8, correlated 3, crowded 2 ==

== Previous round (2) ==
  [N11] MKT_LAG_CORR60 = ts_corr(returns, delay(mkt_ret, 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0039, 0.0005, 0.0007]
  [N11] DELAY_SHARE60 = (abs(ts_corr(returns, delay(mkt_ret, 1), 60)) / ((abs(ts_corr(returns, delay(mkt_ret, 1), 60)) + abs(ts_corr(returns, mkt_ret, 60))) + 1e-06))  -> accepted; Rank IC [-0.0226, -0.0111, -0.0234]; long bp [10.62, -1.52, 9.7]; turnover 0.069
  [N11] VARRATIO5_60 = -((ts_std(pct_change(close, 5), 60) / ((ts_std(returns, 60) * 2.236) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0044, -0.0033, 0.0003]
  [N12] AGE_LOG = log((age + 1))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0068, 0.0107, 0.0249]
  [N12] SUSP_CNT120 = -(ts_sum(suspended, 120))  -> weak (mean |Rank IC| 0.0075 < 0.015); Rank IC [0.015, 0.0029, 0.0045]
  [N12] AGE_NEGLECT60 = (rank(log((age + 1))) - rank((ts_mean(dollar_volume, 60) / (ts_mean(dollar_volume, 250) + 1))))  -> crowded (family IVOL60 already has 4 members (corr 0.58 with IVOL60)); Rank IC [0.0226, 0.0167, 0.0481]; long bp [3.28, 2.04, 16.4]; turnover 0.001
  [N13] STYLE_TILT_CORR60 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0105, 0.0042, -0.0176]
  [N13] BREADTH_EXCESS_CORR60 = -(ts_corr((returns - mkt_ret), mkt_breadth, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0045, 0.0247, 0.0005]
  [N13] STYLE_TILT_EXCESS20 = ts_mean(((returns - mkt_ret) * sign((index_ret - mkt_ret))), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0081, -0.0058, 0.0055]
  [N14] VMAX_AGE60 = ts_argmax(volume, 60)  -> accepted; Rank IC [-0.0454, -0.0179, -0.0245]; long bp [15.74, -4.47, 1.63]; turnover 0.061
  [N14] VOL_AUTOCORR60 = -(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60))  -> accepted; Rank IC [0.0232, 0.032, 0.0064]; long bp [11.76, 26.01, -11.24]; turnover 0.008
  [N14] VMAX_RET_SIGN20 = -(ts_mean(where((volume >= ts_max(volume, 20)), returns, 0), 20))  -> accepted; Rank IC [0.0559, 0.0287, 0.0137]; long bp [16.69, 7.03, -9.38]; turnover 0.056
  [N15] VOL_MKTSTRESS_CORR60 = -(ts_corr(log((volume + 1)), abs(mkt_ret), 60))  -> short_only (top-quintile excess {'v2019': 2.3, 'v2020': -9.12, 'v2021': -7.23} bp/day: no long-side signal); Rank IC [-0.0333, -0.0103, -0.0055]; long bp [2.3, -9.12, -7.23]; turnover 0.019
  [N15] DVOL_BREADTH_CORR60 = -(ts_corr(log((dollar_volume + 1)), mkt_breadth, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.029, -0.0329, 0.0129]
  [N15] IDIO_STRESS_CORR60 = -(ts_corr(abs((returns - mkt_ret)), abs(mkt_ret), 60))  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [-0.0102, -0.0044, -0.0105]
  [N16] ZERO_RET60 = ts_mean((abs(returns) < 0.002), 60)  -> short_only (top-quintile excess {'v2019': -7.15, 'v2020': 0.08, 'v2021': -2.22} bp/day: no long-side signal); Rank IC [0.0125, 0.0247, 0.0304]; long bp [-7.15, 0.08, -2.22]; turnover 0.011
  [N16] ROLL60 = -(ts_cov(returns, delay(returns, 1), 60))  -> weak (mean |Rank IC| 0.0075 < 0.015); Rank IC [0.0127, 0.0071, 0.0028]
  [N16] DOWN_IMPACT_SHARE60 = -((ts_mean(where((returns < 0), (abs(returns) / (dollar_volume + 1)), 0), 60) / (ts_mean((abs(returns) / (dollar_volume + 1)), 60) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0104, 0.0113, -0.0322]
  [N17] CGO120 = -(((close / ((ts_sum((vwap * volume), 120) / (ts_sum(volume, 120) + 1e-12)) + 1e-12)) - 1))  -> correlated (rank correlation -0.74 with TREND_SHARPE60); Rank IC [0.0445, 0.0021, 0.0485]; long bp [13.1, -22.38, 15.63]; turnover 0.018
  [N17] HIGH_PROX120 = (close / ts_max(high, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0113, 0.0197, -0.0212]
  [N17] LIMITDOWN_CNT60 = -(ts_sum(limit_down, 60))  -> accepted; Rank IC [0.0193, 0.022, 0.0233]; long bp [nan, -65.11, nan]; turnover 0.014
  [N18] IMAX_STD20_60 = -((ts_max((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 60) + 1e-12)))  -> short_only (top-quintile excess {'v2019': 19.74, 'v2020': -17.81, 'v2021': -8.87} bp/day: no long-side signal); Rank IC [0.0539, 0.0139, 0.0194]; long bp [19.74, -17.81, -8.87]; turnover 0.06
  [N18] ISKEW120 = -(ts_skew((returns - mkt_ret), 120))  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [0.0156, 0.0063, 0.0092]
  [N18] COSKEW60 = -(ts_corr((returns - mkt_ret), (mkt_ret * mkt_ret), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0023, -0.0117, 0.0176]
  [N19] GAP_SIGN_CONSIST20 = -(ts_mean(sign(((open / delay(close, 1)) - 1)), 20))  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [-0.0186, -0.0105, -0.014]
  [N19] INTRA_EFF20 = (ts_sum(((close / open) - 1), 20) / (ts_sum(abs(((close / open) - 1)), 20) + 1e-12))  -> short_only (top-quintile excess {'v2019': 16.28, 'v2020': -20.43, 'v2021': -13.56} bp/day: no long-side signal); Rank IC [-0.0649, -0.0115, -0.0181]; long bp [16.28, -20.43, -13.56]; turnover 0.058
  [N19] GAP_INTRA_CORR60 = -(ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0134, -0.0019, 0.0045]
  [N20] ILLIQ_SMOOTH60 = (rank((ts_rsquare(log(close), 60) * sign(ts_slope(log(close), 60)))) - rank(log((ts_mean(dollar_volume, 60) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0081, 0.021, -0.0053]
  [N20] DVOL_TREND_DIV60 = (rank(ts_slope(log(close), 60)) - rank(ts_slope(log((dollar_volume + 1)), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0067, 0.0104, -0.0022]
  [N20] QUIET_SHARPE20 = (rank((ts_mean(returns, 20) / (ts_std(returns, 20) + 1e-12))) - rank(ts_std(log((dollar_volume + 1)), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0169, 0.0254, 0.0058]

== Your task (round 3) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N14: Attention shock timing: the recency and persistence of volume spikes reveals retail attention cycles; stocks long past their last attention  | factors: ['ts_argmax(volume, 60)', '-(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60))', '-(ts_mean(where((volume >= ts_max(volume, 20)), returns, 0), 20))']
   - 1 x mutate N4: Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market beta and low market co-movement outperform. | factors: ['-(ts_std((returns - mkt_ret), 60))', '(-(ts_cov(returns, mkt_ret, 60)) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', '-(ts_corr(returns, mkt_ret, 60))']
   - 1 x mutate N2: Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn a compensation premium within CSI 1000. | factors: ['ts_mean((abs(returns) / (dollar_volume + 1)), 20)', '-(log((ts_mean(dollar_volume, 60) + 1)))', '-(ts_std(log((dollar_volume + 1)), 20))']
   - 1 x crossover N2 x N5: [Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn ] x [Lottery preference: stocks with extreme recent up-moves, positive skew or frequent limit-u]
   - 1 x crossover N4 x N3: [Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market b] x [Overnight vs intraday return decomposition: persistent overnight gains reflect retail open]
   - 1 x crossover N4 x N5: [Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market b] x [Lottery preference: stocks with extreme recent up-moves, positive skew or frequent limit-u]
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
