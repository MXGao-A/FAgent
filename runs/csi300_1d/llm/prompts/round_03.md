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

== Library: 24 factors in 10 families (family size, representative, stats) ==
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
  [2] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0021] | long bp [2.7, 14.37, -3.3] | turnover 0.005
        also: MOM_LOWATTN
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] MKT_CORR60 = -(ts_corr(returns, (returns - demean(returns)), 60)) | Rank IC [-0.0228, -0.0085, -0.017] | long bp [2.32, -1.99, 1.14] | turnover 0.013
  [1] HIGHVOL_MINUS_LOWVOL_RET20 = ts_sum(where((volume > ts_mean(volume, 20)), returns, -(returns)), 20) | Rank IC [-0.0187, -0.0131, -0.0148] | long bp [1.82, 0.72, 0.02] | turnover 0.051

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Seed library holds 20 single-member Alpha158 families, all short-horizon (<=20d) price/volume ratios; nothing yet covers volume-price correlation, overnight gaps, liquidity, long-horizon momentum, lottery/skew, trend quality or 52-week anchoring, so round 1 explores those.
  N1 (explore, parent R, round 1): The co-movement of price and volume reveals whether moves are driven by informed accumulation or by speculative crowding | tried 3, accepted 0, best |IC| 0.0142
      notes: Raw price-volume correlations were negative in Y1-Y2 but vanished in 2021 (CORR_CLOSE_LOGVOL20 0.0 in Y3); signal is real but weak and regime-dependent, so it is better used conditioned on return extremes or volume surprises than as a plain 20d correlation.
  N2 (explore, parent R, round 1): Intermediate and long-horizon momentum, skipping the most recent month, captures slow information diffusion distinct fro | tried 3, accepted 1, best |IC| 0.0170
      notes: Only the 12-1 month window worked (MOM_250_20 accepted, IC weak in 2021, long bp negative in Y3); 6-1 momentum and Sharpe momentum were weak/unstable, so price-only momentum is near exhausted and other sources of slow drift (overnight returns, holder cost basis) should be tried.
  N3 (explore, parent R, round 1): Long-window volatility regimes (low-volatility anomaly, downside risk, volatility instability) predict returns at a hori | tried 3, accepted 0, best |IC| 0.0129
      notes: Low long-window volatility had the right sign every year (RET_VOL60, DOWNSIDE_VOL60) but magnitude ~0.01; volatility level is largely covered by the RANGE family, so a different risk notion (market beta/co-movement) is the more promising next step.
  N4 (explore, parent R, round 1): Overnight gaps and the split between overnight and intraday returns capture different investor clienteles (retail at the | tried 3, accepted 0, best |IC| 0.0122
      notes: Gap means and gap volatility flipped sign; only overnight-minus-intraday kept a consistent sign but with weak 2020-21 IC, suggesting overnight returns need a longer horizon to carry clientele information.
  N5 (explore, parent R, round 1): Liquidity level and liquidity trend carry a premium: illiquid stocks earn compensation and rising turnover signals atten | tried 3, accepted 0, best |IC| 0.0165
      notes: Turnover trend had very stable negative IC (-0.015 to -0.018) but no long side; Amihud and dollar-volume level were weak/unstable; liquidity information sits on the short side, so pair it with a long-side driver such as momentum.
  N6 (explore, parent R, round 1): Persistent intraday bar structure (where the close sits in the range, shadows, close vs vwap) over a month reveals buyin | tried 3, accepted 0, best |IC| 0.0130
      notes: Month-averaged bar-structure measures (CLV, shadows, close-vwap) were consistently negative but weak (~0.01), likely subsumed by the full ROC0 family; little room left here.
  N7 (explore, parent R, round 1): Trend quality (smoothness and linearity of the price path) separates durable trends from noisy ones. | tried 3, accepted 0, best |IC| 0.0119
      notes: R-squared and slope-times-R2 trend quality were unstable; residual z-score weak; linear-fit trend quality does not add to momentum in CSI 300, path efficiency/variance ratio may be a cleaner test.
  N8 (explore, parent R, round 1): Lottery-like return distributions (extreme daily maxima, positive skew) are overpriced by retail investors. | tried 3, accepted 0, best |IC| 0.0150
      notes: MAXRET20 had right sign all three years and hit exactly 0.015 mean, but Y2 was near zero; skew and tail asymmetry were useless; lottery effect is present but needs a volume/attention conditioner to strengthen.
  N9 (explore, parent R, round 1): Returns earned on high-volume days carry different information than returns on quiet days; volume-weighted return condit | tried 3, accepted 0, best |IC| 0.0227
      notes: Best node by IC: volume-weighted return and volume z-score had stable negative IC (up to -0.032) but were short_only or correlated with ROC20; volume shocks mark losers, so the next step must isolate the long side or orthogonalise from plain returns.
  N10 (explore, parent R, round 1): Anchoring to the 52-week high/low range causes under-reaction near highs and over-pessimism near lows. | tried 3, accepted 0, best |IC| 0.0115
      notes: 52-week anchoring measures had positive IC driven by 2020 and decayed or flipped in 2021; anchoring to price extremes is unstable, volume-weighted cost-basis anchors may be more robust.
  N11 (explore, parent R, round 2): Low market beta / low co-movement with the index is underpriced (betting-against-beta), because leverage-constrained and | tried 3, accepted 1, best |IC| 0.0161
  N12 (explore, parent R, round 2): Price-path efficiency (variance ratio and return autocorrelation) separates stocks whose prices move in persistent infor | tried 3, accepted 0, best |IC| 0.0085
  N13 (explore, parent R, round 2): The ratio of intraday range to close-to-close volatility measures intraday noise and disagreement that does not translat | tried 3, accepted 0, best |IC| 0.0078
  N14 (explore, parent R, round 2): Consistency of cross-sectional outperformance (how often and how steadily a stock beats its peers) captures persistent f | tried 3, accepted 0, best |IC| 0.0204
  N15 (mutate, parent N2, round 2): Slow information diffusion is carried by the overnight component of returns: institutional and informed orders cluster a | tried 3, accepted 0, best |IC| 0.0127
  N16 (mutate, parent N9, round 2): The direction of volume, not its level, matters: stocks where trading volume concentrates on up days are being accumulat | tried 3, accepted 0, best |IC| 0.0099
  N17 (mutate, parent N5, round 2): Capital-gains overhang: investors anchor to their volume-weighted purchase price, and the disposition effect makes stock | tried 3, accepted 0, best |IC| 0.0114
  N18 (crossover, parent N2, round 2): Long-horizon momentum is strongest when it is accompanied by low or falling attention: winners that are not crowded (no  | tried 3, accepted 1, best |IC| 0.0240
  N19 (crossover, parent N8, round 2): Lottery overpricing is concentrated where extreme up-moves are accompanied by speculative volume; extreme returns on hig | tried 3, accepted 0, best |IC| 0.0183
  N20 (crossover, parent N9, round 2): The interaction of volume surprises with subsequent price direction separates informed from liquidity trading: returns o | tried 3, accepted 1, best |IC| 0.0155

== Ledger: 60 candidates: unstable 29, weak 20, accepted 4, short_only 4, correlated 2, unoriginal 1 ==

== Previous round (2) ==
  [N11] MKT_CORR60 = -(ts_corr(returns, (returns - demean(returns)), 60))  -> accepted; Rank IC [-0.0228, -0.0085, -0.017]; long bp [2.32, -1.99, 1.14]; turnover 0.013
  [N11] BETA120 = -((ts_cov(returns, (returns - demean(returns)), 120) / (ts_cov((returns - demean(returns)), (returns - demean(returns)), 120) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0055, -0.0027, 0.0072]
  [N11] DOWN_BETA_CORR60 = -(ts_corr(returns, min((returns - demean(returns)), 0), 60))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [-0.0141, -0.0135, -0.0152]
  [N12] VARRATIO5_60 = (ts_std(pct_change(close, 5), 60) / ((ts_std(returns, 60) * 2.236) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0016, -0.0065, 0.0055]
  [N12] EFFICIENCY20 = (abs(delta(close, 20)) / (ts_sum(abs(delta(close, 1)), 20) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0169, -0.0107, 0.0021]
  [N12] AUTOCORR60 = -(ts_corr(returns, delay(returns, 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0011, 0.0039, -0.0003]
  [N13] RANGE_TO_VOL20 = -((ts_mean(log((high / low)), 20) / (ts_std(returns, 20) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0052, -0.0046, -0.0081]
  [N13] RANGE_RET_CORR60 = -(ts_corr(log((high / low)), abs(returns), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0041, 0.0089, 0.001]
  [N13] OPEN_CLOSE_RANGE_SHARE60 = ts_mean((abs((close - open)) / ((high - low) + 1e-12)), 60)  -> weak (mean |Rank IC| 0.0078 < 0.015); Rank IC [-0.0006, -0.0088, -0.014]
  [N14] XS_WINRATE60 = ts_mean((demean(returns) > 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0012, 0.0151, -0.0106]
  [N14] XS_RANK_STABILITY60 = -(ts_std(rank(returns), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0125, -0.0, 0.0234]
  [N14] XS_RANK_TREND120 = (ts_mean(rank(returns), 120) - ts_mean(rank(returns), 20))  -> correlated (rank correlation -0.74 with ROC20); Rank IC [0.0232, 0.0226, 0.0153]; long bp [0.52, 3.94, 0.28]; turnover 0.072
  [N15] OVN_MOM120 = ts_sum(log((open / delay(close, 1))), 120)  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC [0.0135, 0.0115, 0.0023]
  [N15] INTRA_MOM120_NEG = -(ts_sum(log((close / open)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0185, -0.0105, -0.0008]
  [N15] OVN_RANK_MEAN60 = ts_mean(rank((open / delay(close, 1))), 60)  -> weak (mean |Rank IC| 0.0127 < 0.015); Rank IC [0.0162, 0.0142, 0.0078]
  [N16] UPVOL_SHARE60 = (ts_sum(where((returns > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0123, 0.0016, -0.0191]
  [N16] DOWNVOL_INTENSITY20_120 = -((ts_mean(where((returns < 0), volume, 0), 20) / (ts_mean(volume, 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0062, 0.0059, 0.0085]
  [N16] VOL_SKEW60 = -(ts_skew(log((volume + 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0021, 0.0215, -0.0074]
  [N17] CGO60 = ((close / (ts_sum((vwap * volume), 60) / (ts_sum(volume, 60) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0153, 0.0009, -0.0197]
  [N17] CGO_DECAY120 = ((close / (decay_linear((vwap * volume), 120) / (decay_linear(volume, 120) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0118, 0.0046, -0.0149]
  [N17] COST_DISPERSION60 = -((ts_std(vwap, 60) / (ts_mean(vwap, 60) + 1e-12)))  -> weak (mean |Rank IC| 0.0088 < 0.015); Rank IC [0.0104, 0.001, 0.015]
  [N18] MOM_LOWATTN = (rank((delay(close, 20) / delay(close, 250))) - rank(log((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1)))))  -> accepted; Rank IC [0.0249, 0.0337, 0.0133]; long bp [1.41, 9.48, -2.79]; turnover 0.007
  [N18] MOM_PER_TURNOVER120 = (((delay(close, 20) / delay(close, 120)) - 1) / (log((ts_mean(dollar_volume, 120) + 1)) + 1e-12))  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [0.0026, 0.0275, 0.0064]
  [N18] MOM_X_ILLIQ250 = (((delay(close, 20) / delay(close, 250)) - 1) * rank(ts_mean((abs(returns) / (dollar_volume + 1)), 60)))  -> unoriginal (structural similarity 1.00 with MOM_250_20)
  [N19] MAX_VOLWEIGHTED_RET20 = -(ts_max(((returns * volume) / (ts_mean(volume, 20) + 1)), 20))  -> short_only (top-quintile excess {'v2019': -2.4, 'v2020': -5.19, 'v2021': -0.14} bp/day: no long-side signal); Rank IC [0.0194, 0.0155, 0.0199]; long bp [-2.4, -5.19, -0.14]; turnover 0.05
  [N19] UPRET_VOL_CORR60 = -(ts_corr(max(returns, 0), log((volume + 1)), 60))  -> weak (mean |Rank IC| 0.0047 < 0.015); Rank IC [0.0027, 0.0066, 0.0047]
  [N19] VOLW_SKEW60 = -(ts_skew(((returns * volume) / (ts_mean(volume, 60) + 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0069, 0.0072, -0.0016]
  [N20] HIGHVOL_MINUS_LOWVOL_RET20 = ts_sum(where((volume > ts_mean(volume, 20)), returns, -(returns)), 20)  -> accepted; Rank IC [-0.0187, -0.0131, -0.0148]; long bp [1.82, 0.72, 0.02]; turnover 0.051
  [N20] LAGVOL_RET_CORR60 = ts_corr(returns, delay((volume / (ts_mean(volume, 20) + 1)), 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0039, 0.0084, 0.0048]
  [N20] XS_RET_VOL_RANKCORR20 = ts_corr(rank(returns), rank((volume / (ts_mean(volume, 20) + 1))), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0203, 0.0011, -0.0126]

== Your task (round 3) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N18: Long-horizon momentum is strongest when it is accompanied by low or falling attention: winners that are not crowded (no turnover surge) cont | factors: ['(rank((delay(close, 20) / delay(close, 250))) - rank(log((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1)))))', '(((delay(close, 20) / delay(close, 120)) - 1) / (log((ts_mean(dollar_volume, 120) + 1)) + 1e-12))', '(((delay(close, 20) / delay(close, 250)) - 1) * rank(ts_mean((abs(returns) / (dollar_volume + 1)), 60)))']
   - 1 x mutate N2: Intermediate and long-horizon momentum, skipping the most recent month, captures slow information diffusion distinct from short-term reversa | factors: ['((delay(close, 20) / delay(close, 120)) - 1)', '((delay(close, 20) / delay(close, 250)) - 1)', '(ts_mean(returns, 120) / (ts_std(returns, 120) + 1e-12))']
   - 1 x mutate N11: Low market beta / low co-movement with the index is underpriced (betting-against-beta), because leverage-constrained and retail investors bi | factors: ['-(ts_corr(returns, (returns - demean(returns)), 60))', '-((ts_cov(returns, (returns - demean(returns)), 120) / (ts_cov((returns - demean(returns)), (returns - demean(returns)), 120) + 1e-12)))', '-(ts_corr(returns, min((returns - demean(returns)), 0), 60))']
   - 1 x crossover N11 x N20: [Low market beta / low co-movement with the index is underpriced (betting-against-beta), be] x [The interaction of volume surprises with subsequent price direction separates informed fro]
   - 1 x crossover N2 x N9: [Intermediate and long-horizon momentum, skipping the most recent month, captures slow info] x [Returns earned on high-volume days carry different information than returns on quiet days;]
   - 1 x crossover N2 x N20: [Intermediate and long-horizon momentum, skipping the most recent month, captures slow info] x [The interaction of volume surprises with subsequent price direction separates informed fro]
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
