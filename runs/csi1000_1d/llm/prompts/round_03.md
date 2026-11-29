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

== Library: 36 factors in 19 families (family size, representative, stats) ==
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
  [2] DV_LEVEL60 = -(log((ts_mean(dollar_volume, 60) + 1))) | Rank IC [0.0259, 0.02, 0.0265] | long bp [2.71, 1.56, 3.62] | turnover 0.0
        also: PRICE_VWAP_LEVEL60
  [2] PV_CORR20 = -(ts_corr(close, log((volume + 1)), 20)) | Rank IC [0.0291, 0.0247, 0.0102] | long bp [6.07, 6.36, -3.8] | turnover 0.037
        also: VOL_AUTOCORR20
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] CLOSE_VWAP10 = -(ts_mean(((close / vwap) - 1), 10)) | Rank IC [0.0264, 0.0115, 0.0171] | long bp [1.41, -1.0, 3.18] | turnover 0.13
  [1] PV_RANKCORR40 = -(ts_corr(rank(close), rank(dollar_volume), 40)) | Rank IC [0.0209, 0.0181, 0.014] | long bp [3.63, 3.83, -0.41] | turnover 0.013
  [1] SKEW60 = -(ts_skew(returns, 60)) | Rank IC [0.0239, 0.013, 0.0131] | long bp [2.41, -1.91, 0.82] | turnover 0.025
  [1] TREND_QUALITY60 = (ts_slope(log(close), 60) * ts_rsquare(log(close), 60)) | Rank IC [-0.017, -0.0071, -0.0237] | long bp [2.33, -2.14, 2.88] | turnover 0.002
  [1] DV_LOGSTD60 = -(ts_std(log((dollar_volume + 1)), 60)) | Rank IC [0.0324, 0.0353, 0.0138] | long bp [5.38, 7.46, 0.77] | turnover 0.005
  [1] VOL_CONCENTRATION20 = -((ts_max(volume, 20) / (ts_sum(volume, 20) + 1))) | Rank IC [0.0317, 0.0242, 0.007] | long bp [4.65, 5.86, -0.76] | turnover 0.081
  [1] DOWN_BETA_GAP60 = (ts_corr(where((index_ret < 0), returns, 0), index_ret, 60) - ts_corr(where((index_ret > 0), returns, 0), index_ret, 60)) | Rank IC [0.0155, 0.0156, 0.0293] | long bp [1.85, -1.84, 5.04] | turnover 0.023
  [1] INTRADAY_WINRATE20 = (ts_mean((close > open), 20) - ts_mean((open > delay(close, 1)), 20)) | Rank IC [-0.0235, -0.0141, -0.0158] | long bp [3.83, 1.24, 1.82] | turnover 0.043
  [1] IDIO_WINRATE60 = (ts_mean((returns > mkt_ret), 60) - ((0.5 * ts_std((returns - mkt_ret), 60)) * 10)) | Rank IC [0.0173, 0.0227, 0.0132] | long bp [0.49, 3.62, 1.84] | turnover 0.018

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Seed library only covers short-horizon price momentum, raw volume ratios, range and candle shape; no prior expansions exist, so this round explores 10 orthogonal mechanisms.
  N1 (explore, parent R, round 1): Price-volume co-movement: stocks whose price rises on rising volume are driven by speculative retail chasing and subsequ | tried 3, accepted 2, best |IC| 0.0249
      notes: Negative price-volume correlation works in levels (PV_CORR20, PV_RANKCORR40 accepted) but long side faded in 2021; the return/volume-change variant is absorbed by the short-term reversal family.
  N2 (explore, parent R, round 1): Overnight vs intraday return decomposition: persistent overnight gains reflect retail/informed overnight demand, while i | tried 3, accepted 1, best |IC| 0.0360
      notes: Overnight gap level is weak; gap volatility (GAP_ABS_STD20) is strong and stable but sits in the volatility family; gap-minus-intraday collapses into reversal.
  N3 (explore, parent R, round 1): Illiquidity premium: stocks with high price impact per unit traded value (Amihud) earn a premium, especially within smal | tried 3, accepted 1, best |IC| 0.0242
      notes: Raw Amihud is just below threshold; low dollar-volume level (size/liquidity proxy) is stable on both sides; Amihud change has no long-side edge.
  N4 (explore, parent R, round 1): Long-horizon anchoring: distance from the 52-week high/low and 6-12 month reversal capture slow-moving mispricing distin | tried 3, accepted 0, best |IC| 0.0162
      notes: 52-week anchoring and 6-12 month reversal are unstable in CSI 1000 for 2019-2021; long-horizon position only helps the short side.
  N5 (explore, parent R, round 1): Market exposure and idiosyncratic risk: low-beta and low-idiosyncratic-volatility stocks outperform (betting-against-bet | tried 3, accepted 1, best |IC| 0.0496
      notes: IVOL20 is the strongest factor (IC ~0.05) with positive long bp; beta itself is unstable; low market correlation has strong long bp but is crowded in the volatility family.
  N6 (explore, parent R, round 1): Lottery preference: stocks with extreme recent maximum returns, positive skew, or recent limit-up hits are overbought by | tried 3, accepted 1, best |IC| 0.0413
      notes: Lottery signals have good IC but the long side is weak: MAX_RET correlates with IVOL, limit-up counts are short-only; SKEW60 is a modest stable addition.
  N7 (explore, parent R, round 1): Trend quality: a smooth, linear price path (high R-squared, low path noise) signals gradual information diffusion that c | tried 3, accepted 1, best |IC| 0.0280
      notes: Smooth uptrends predict reversal (negative IC) rather than continuation; most trend-quality variants are short-only; only TREND_QUALITY60 has usable long bp.
  N8 (explore, parent R, round 1): VWAP positioning: where the close sits relative to the day's VWAP reveals end-of-day order imbalance and informed pressu | tried 3, accepted 1, best |IC| 0.0273
      notes: Close-below-VWAP averaged over 10 days works with moderate turnover; VWAP trend is short-only and VWAP deviation z-score is unstable.
  N9 (explore, parent R, round 1): Volatility regime: a contraction of short-term volatility relative to long-term volatility precedes calmer, better-perfo | tried 3, accepted 0, best |IC| 0.0358
      notes: Volatility contraction ratios have solid IC but repeatedly fail the long-side test; downside vol is crowded with IVOL.
  N10 (explore, parent R, round 1): Long-horizon turnover and attention: abnormally high traded value relative to a long baseline signals retail attention p | tried 3, accepted 1, best |IC| 0.0280
      notes: Abnormal attention signals rank well overall but the long leg is poor; up-day volume share was accepted; slow volume trends are short-only.
  N11 (explore, parent R, round 2): Persistent intraday shadow structure reveals supply and demand at extremes: repeated long upper shadows mark overhead se | tried 3, accepted 0, best |IC| 0.0392
  N12 (explore, parent R, round 2): Liquidity stability: stocks whose traded value is steady and predictable have deep, institutional ownership, while errat | tried 3, accepted 1, best |IC| 0.0272
  N13 (explore, parent R, round 2): Conditional relative strength: stocks that hold up on days when the market falls, rather than those that rally when it r | tried 3, accepted 0, best |IC| 0.0130
  N14 (explore, parent R, round 2): Low nominal price and listing seasoning: retail investors overpay for cheap-looking stocks and recent listings, while se | tried 3, accepted 1, best |IC| 0.0170
  N15 (mutate, parent N1, round 2): The time structure of volume, not its co-movement with price, matters: concentrated, bursty volume reflects transient sp | tried 3, accepted 2, best |IC| 0.0210
  N16 (mutate, parent N5, round 2): Speed of information incorporation: stocks that react to market news with a lag (price delay) and with asymmetric exposu | tried 3, accepted 1, best |IC| 0.0201
  N17 (mutate, parent N6, round 2): Distress and neglect rather than lottery chasing: stocks that keep making new lows or are often suspended carry governan | tried 3, accepted 0, best |IC| 0.0079
  N18 (crossover, parent N1, round 2): Lottery chasing is most harmful when extreme up-moves come with volume surges: volume-confirmed spikes mark retail frenz | tried 3, accepted 0, best |IC| 0.0401
  N19 (crossover, parent N2, round 2): How consistent the intraday and overnight return components are shows who drives the price: steady intraday gains point  | tried 3, accepted 1, best |IC| 0.0178
  N20 (crossover, parent N5, round 2): Idiosyncratic trend quality: stock-specific moves that are steady relative to idiosyncratic noise reflect gradual inform | tried 3, accepted 1, best |IC| 0.0292

== Ledger: 60 candidates: accepted 16, weak 13, unstable 11, short_only 10, crowded 5, correlated 4, unoriginal 1 ==

== Previous round (2) ==
  [N11] UPPER_SHADOW_MEAN20 = -(ts_mean(((high - max(open, close)) / close), 20))  -> crowded (family VOLATILITY10 already has 4 members (corr 0.67 with IVOL20)); Rank IC [0.0416, 0.0343, 0.0418]; long bp [0.37, -1.79, 1.85]; turnover 0.012
  [N11] LOWER_SHADOW_MEAN20 = (ts_mean(((min(open, close) - low) / close), 20) / (ts_mean(((high - low) / close), 20) + 1e-06))  -> weak (mean |Rank IC| 0.0137 < 0.015); Rank IC [0.0145, 0.0137, 0.013]
  [N11] CLOSE_LOCATION60 = ts_mean(((close - low) / ((high - low) + 1e-06)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0049, 0.0057, -0.0014]
  [N12] DV_LOGSTD60 = -(ts_std(log((dollar_volume + 1)), 60))  -> accepted; Rank IC [0.0324, 0.0353, 0.0138]; long bp [5.38, 7.46, 0.77]; turnover 0.005
  [N12] DV_MEDIAN_MEAN60 = (ts_median(dollar_volume, 60) / (ts_mean(dollar_volume, 60) + 1))  -> correlated (rank correlation 0.72 with DV_LOGSTD60); Rank IC [0.0222, 0.0263, 0.0085]; long bp [4.42, 7.25, -0.73]; turnover 0.015
  [N12] AMIHUD_STD60 = -((ts_std(((abs(returns) / (dollar_volume + 1)) * 1e+08), 60) / (ts_mean(((abs(returns) / (dollar_volume + 1)) * 1e+08), 60) + 1e-06)))  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [0.0201, 0.0085, 0.001]
  [N13] DOWN_MKT_EXCESS60 = (ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 60) / (ts_sum((mkt_ret < 0), 60) + 1))  -> weak (mean |Rank IC| 0.0111 < 0.015); Rank IC [-0.017, -0.0027, -0.0137]
  [N13] UPDOWN_CAPTURE60 = (ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 60) - ts_sum(where((mkt_ret > 0), (returns - mkt_ret), 0), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0005, 0.0078, 0.0043]
  [N13] WEAK_BREADTH_RET40 = ts_mean(where((mkt_breadth < 0.4), (returns - mkt_ret), 0), 40)  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [-0.0181, -0.0091, -0.0117]
  [N14] PRICE_LEVEL = log((ts_mean(close, 20) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0001, 0.0051, -0.0146]
  [N14] AGE_LOG = log((age + 1))  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [0.01, 0.0044, 0.0163]
  [N14] PRICE_VWAP_LEVEL60 = (rank(log((vwap + 1))) - rank(log((ts_mean(dollar_volume, 60) + 1))))  -> accepted; Rank IC [0.0192, 0.0218, 0.01]; long bp [0.66, 2.24, 0.3]; turnover 0.001
  [N15] VOL_CONCENTRATION20 = -((ts_max(volume, 20) / (ts_sum(volume, 20) + 1)))  -> accepted; Rank IC [0.0317, 0.0242, 0.007]; long bp [4.65, 5.86, -0.76]; turnover 0.081
  [N15] VOL_AUTOCORR20 = ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 20)  -> accepted; Rank IC [-0.0224, -0.0238, -0.0113]; long bp [2.82, 6.94, -1.58]; turnover 0.057
  [N15] VOL_SKEW60 = -(ts_skew(log((volume + 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0016, 0.0017, -0.0059]
  [N16] LAG_MKT_CORR60 = ts_corr(returns, delay(mkt_ret, 1), 60)  -> weak (mean |Rank IC| 0.0022 < 0.015); Rank IC [-0.0035, -0.0029, -0.0001]
  [N16] COSKEW60 = -(ts_corr(returns, (mkt_ret * mkt_ret), 60))  -> weak (mean |Rank IC| 0.0094 < 0.015); Rank IC [0.004, 0.01, 0.0143]
  [N16] DOWN_BETA_GAP60 = (ts_corr(where((index_ret < 0), returns, 0), index_ret, 60) - ts_corr(where((index_ret > 0), returns, 0), index_ret, 60))  -> accepted; Rank IC [0.0155, 0.0156, 0.0293]; long bp [1.85, -1.84, 5.04]; turnover 0.023
  [N17] NEW_LOW_FREQ60 = -(ts_mean((low <= ts_min(low, 20)), 60))  -> weak (mean |Rank IC| 0.0079 < 0.015); Rank IC [-0.0074, -0.0001, -0.0162]
  [N17] SUSP_CNT120 = -(ts_sum(suspended, 120))  -> weak (mean |Rank IC| 0.0074 < 0.015); Rank IC [0.0137, 0.0046, 0.004]
  [N17] NEW_HIGH_MINUS_LOW60 = (ts_mean((high >= ts_max(high, 60)), 60) - ts_mean((low <= ts_min(low, 60)), 60))  -> weak (mean |Rank IC| 0.0077 < 0.015); Rank IC [-0.0064, -0.0015, -0.0153]
  [N18] SPIKE_VOLUME20 = -(ts_mean(where((returns > 0.05), (volume / (ts_mean(volume, 20) + 1)), 0), 20))  -> correlated (rank correlation 0.71 with IVOL20); Rank IC [0.0487, 0.0346, 0.0369]; long bp [9.47, 10.46, 5.08]; turnover 0.04
  [N18] ABSRET_VOL_CORR40 = -(ts_corr(abs(returns), log((volume + 1)), 40))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0005, 0.0066, -0.0019]
  [N18] VOLWEIGHTED_SKEW60 = -(ts_skew((returns * (volume / (ts_mean(volume, 60) + 1))), 60))  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC [0.0137, 0.0035, 0.0072]
  [N19] INTRADAY_WINRATE20 = (ts_mean((close > open), 20) - ts_mean((open > delay(close, 1)), 20))  -> accepted; Rank IC [-0.0235, -0.0141, -0.0158]; long bp [3.83, 1.24, 1.82]; turnover 0.043
  [N19] GAP_INTRA_VOL_RATIO20 = (ts_std(((close / open) - 1), 20) / (ts_std(((open / delay(close, 1)) - 1), 20) + 1e-06))  -> unoriginal (structural similarity 0.90 with GAP_ABS_STD20)
  [N19] INTRADAY_TREND_R2 = ts_corr(ts_sum(((close / open) - 1), 20), ts_sum(((open / delay(close, 1)) - 1), 20), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0046, -0.0018, -0.0]
  [N20] IDIO_IR60 = (ts_mean((returns - mkt_ret), 60) / (ts_std((returns - mkt_ret), 60) + 1e-06))  -> correlated (rank correlation 0.84 with TREND_QUALITY60); Rank IC [-0.036, -0.0191, -0.0324]; long bp [4.67, -1.4, 4.73]; turnover 0.022
  [N20] IDIO_WINRATE60 = (ts_mean((returns > mkt_ret), 60) - ((0.5 * ts_std((returns - mkt_ret), 60)) * 10))  -> accepted; Rank IC [0.0173, 0.0227, 0.0132]; long bp [0.49, 3.62, 1.84]; turnover 0.018
  [N20] LOWVOL_TREND120 = (ts_slope(log(close), 120) / (ts_std((returns - mkt_ret), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0022, 0.0058, -0.0136]

== Your task (round 3) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N1: Price-volume co-movement: stocks whose price rises on rising volume are driven by speculative retail chasing and subsequently underperform,  | factors: ['-(ts_corr(close, log((volume + 1)), 20))', '-(ts_corr(returns, delta(log((volume + 1)), 1), 10))', '-(ts_corr(rank(close), rank(dollar_volume), 40))']
   - 1 x mutate N15: The time structure of volume, not its co-movement with price, matters: concentrated, bursty volume reflects transient speculative episodes,  | factors: ['-((ts_max(volume, 20) / (ts_sum(volume, 20) + 1)))', 'ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 20)', '-(ts_skew(log((volume + 1)), 60))']
   - 1 x mutate N5: Market exposure and idiosyncratic risk: low-beta and low-idiosyncratic-volatility stocks outperform (betting-against-beta / IVOL puzzle). | factors: ['(-(ts_cov(returns, mkt_ret, 60)) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', '-(ts_std((returns - mkt_ret), 20))', '-(ts_corr(returns, index_ret, 60))']
   - 1 x crossover N5 x N6: [Market exposure and idiosyncratic risk: low-beta and low-idiosyncratic-volatility stocks o] x [Lottery preference: stocks with extreme recent maximum returns, positive skew, or recent l]
   - 1 x crossover N15 x N2: [The time structure of volume, not its co-movement with price, matters: concentrated, burst] x [Overnight vs intraday return decomposition: persistent overnight gains reflect retail/info]
   - 1 x crossover N15 x N6: [The time structure of volume, not its co-movement with price, matters: concentrated, burst] x [Lottery preference: stocks with extreme recent maximum returns, positive skew, or recent l]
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
