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

== Library: 42 factors in 21 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, UPDOWN_VOL20, VWRET_GAP20
  [4 FULL] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5, IVOL20, GAP_ABS_STD20
  [4 FULL] TREND_QUALITY60 = (ts_slope(log(close), 60) * ts_rsquare(log(close), 60)) | Rank IC [-0.017, -0.0071, -0.0237] | long bp [2.33, -2.14, 2.88] | turnover 0.002
        also: LOUD_DAY_RET40, VOLPEAK_DAY_RET60, TAIL_QUANTILE_ASYM60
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
  [1] DV_LOGSTD60 = -(ts_std(log((dollar_volume + 1)), 60)) | Rank IC [0.0324, 0.0353, 0.0138] | long bp [5.38, 7.46, 0.77] | turnover 0.005
  [1] VOL_CONCENTRATION20 = -((ts_max(volume, 20) / (ts_sum(volume, 20) + 1))) | Rank IC [0.0317, 0.0242, 0.007] | long bp [4.65, 5.86, -0.76] | turnover 0.081
  [1] DOWN_BETA_GAP60 = (ts_corr(where((index_ret < 0), returns, 0), index_ret, 60) - ts_corr(where((index_ret > 0), returns, 0), index_ret, 60)) | Rank IC [0.0155, 0.0156, 0.0293] | long bp [1.85, -1.84, 5.04] | turnover 0.023
  [1] INTRADAY_WINRATE20 = (ts_mean((close > open), 20) - ts_mean((open > delay(close, 1)), 20)) | Rank IC [-0.0235, -0.0141, -0.0158] | long bp [3.83, 1.24, 1.82] | turnover 0.043
  [1] IDIO_WINRATE60 = (ts_mean((returns > mkt_ret), 60) - ((0.5 * ts_std((returns - mkt_ret), 60)) * 10)) | Rank IC [0.0173, 0.0227, 0.0132] | long bp [0.49, 3.62, 1.84] | turnover 0.018
  [1] VOL_PEAK_AGE60 = ts_argmax(volume, 60) | Rank IC [-0.0314, -0.0178, -0.0194] | long bp [4.34, 0.53, 0.44] | turnover 0.061
  [1] GAP_VOLCHG_CORR40 = -(ts_corr(((open / delay(close, 1)) - 1), delta(log((volume + 1)), 1), 40)) | Rank IC [0.0153, 0.0202, 0.0113] | long bp [0.77, 3.97, 1.35] | turnover 0.028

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
      notes: Upper-shadow mean has strong stable IC (~0.04) but is 0.67 correlated with IVOL20 and blocked by the full volatility family; lower-shadow and close-location are weak or unstable, so shadow structure mostly restates volatility.
  N12 (explore, parent R, round 2): Liquidity stability: stocks whose traded value is steady and predictable have deep, institutional ownership, while errat | tried 3, accepted 1, best |IC| 0.0272
      notes: Liquidity stability works: DV_LOGSTD60 accepted with IC 0.03 and strong long bp in 2019-2020; median/mean variant is a near-copy (0.72 corr) and Amihud stability is weak.
  N13 (explore, parent R, round 2): Conditional relative strength: stocks that hold up on days when the market falls, rather than those that rally when it r | tried 3, accepted 0, best |IC| 0.0130
      notes: Conditional down-market relative strength is consistently negative but below the IC threshold; up/down capture is unstable, so this mechanism is weak in CSI 1000.
  N14 (explore, parent R, round 2): Low nominal price and listing seasoning: retail investors overpay for cheap-looking stocks and recent listings, while se | tried 3, accepted 1, best |IC| 0.0170
      notes: Nominal price level and age alone are weak or unstable; only the vwap-minus-liquidity rank spread was accepted, with thin long bp.
  N15 (mutate, parent N1, round 2): The time structure of volume, not its co-movement with price, matters: concentrated, bursty volume reflects transient sp | tried 3, accepted 2, best |IC| 0.0210
      notes: Volume time structure is productive: concentration and log-volume autocorrelation both accepted with good 2019-2020 long bp that fades in 2021; volume skew is noise.
  N16 (mutate, parent N5, round 2): Speed of information incorporation: stocks that react to market news with a lag (price delay) and with asymmetric exposu | tried 3, accepted 1, best |IC| 0.0201
      notes: Lagged market correlation and coskew carry no signal; only the downside-vs-upside beta gap was accepted, and its long side is uneven (negative in 2020).
  N17 (mutate, parent N6, round 2): Distress and neglect rather than lottery chasing: stocks that keep making new lows or are often suspended carry governan | tried 3, accepted 0, best |IC| 0.0079
      notes: Distress and neglect proxies (new-low frequency, suspension counts) are all weak (|IC| < 0.01); this branch looks unproductive.
  N18 (crossover, parent N1, round 2): Lottery chasing is most harmful when extreme up-moves come with volume surges: volume-confirmed spikes mark retail frenz | tried 3, accepted 0, best |IC| 0.0401
      notes: Volume-confirmed spikes give the strongest long bp seen so far (9-10 bp) but are 0.71 correlated with IVOL20; the signal needs to be orthogonalised against volatility to join.
  N19 (crossover, parent N2, round 2): How consistent the intraday and overnight return components are shows who drives the price: steady intraday gains point  | tried 3, accepted 1, best |IC| 0.0178
      notes: The intraday-minus-overnight win-rate gap was accepted with a stable negative IC; gap/intraday vol ratio duplicates GAP_ABS_STD20, and the rolling-sum correlation is noise.
  N20 (crossover, parent N5, round 2): Idiosyncratic trend quality: stock-specific moves that are steady relative to idiosyncratic noise reflect gradual inform | tried 3, accepted 1, best |IC| 0.0292
      notes: Idiosyncratic information ratio is strong but duplicates TREND_QUALITY60 (0.84); the win-rate minus idio-vol blend was accepted; the long-horizon slope/vol ratio is unstable.
  N21 (explore, parent R, round 3): Returns made on high-volume days are attention-driven and reverse, while returns made on quiet days reflect gradual info | tried 3, accepted 2, best |IC| 0.0367
  N22 (explore, parent R, round 3): How gaps resolve during the session reveals who wins the open-auction fight: gap-ups that get sold off show distribution | tried 3, accepted 0, best |IC| 0.0128
  N23 (explore, parent R, round 3): A stock's daily cross-sectional return rank, unlike its raw return, shows relative-strength persistence and consistency  | tried 3, accepted 0, best |IC| 0.0364
  N24 (explore, parent R, round 3): Where volume trades within the day's range (VWAP location) and how the open is priced against VWAP reveal hidden accumul | tried 3, accepted 0, best |IC| 0.0309
  N25 (mutate, parent N1, round 3): Instead of the stock's own price-volume co-movement, the sensitivity of its trading activity to market-wide sentiment (b | tried 3, accepted 0, best |IC| 0.0140
  N26 (mutate, parent N15, round 3): The timing of volume and price peaks, rather than their concentration, matters: a long-past volume peak means attention  | tried 3, accepted 1, best |IC| 0.0229
  N27 (mutate, parent N5, round 3): Exposure to the small-cap style spread (equal-weighted pool return minus benchmark return), not market beta, prices crow | tried 3, accepted 0, best |IC| 0.0041
  N28 (crossover, parent N5, round 3): Lottery features measured relative to a stock's own idiosyncratic volatility (tail shape rather than tail size) are over | tried 3, accepted 1, best |IC| 0.0221
  N29 (crossover, parent N15, round 3): Overnight gaps that coincide with volume surges are attention-driven and reverse, while gaps on normal volume reflect in | tried 3, accepted 1, best |IC| 0.0156
  N30 (crossover, parent N15, round 3): Lottery-type spikes are most mispriced when they coincide with the stock's volume peak, because concentrated speculative | tried 3, accepted 1, best |IC| 0.0298

== Over-used sub-formulas (rejected) ==
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  log((volume + 1))

== Ledger: 90 candidates: weak 25, accepted 22, unstable 18, short_only 10, crowded 8, correlated 5, unoriginal 2 ==

== Previous round (3) ==
  [N21] VWRET_GAP20 = -(((ts_sum((returns * volume), 20) / (ts_sum(volume, 20) + 1)) - ts_mean(returns, 20)))  -> accepted; Rank IC [0.0408, 0.0228, 0.0256]; long bp [4.45, -0.9, -0.87]; turnover 0.071
  [N21] QUIET_DAY_RET40 = ts_mean(where((volume < ts_median(volume, 20)), (returns - mkt_ret), 0), 40)  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [0.0131, 0.0111, 0.0089]
  [N21] LOUD_DAY_RET40 = -(ts_mean(where((volume > ts_quantile(volume, 20, 0.8)), (returns - mkt_ret), 0), 40))  -> accepted; Rank IC [0.0451, 0.0319, 0.0331]; long bp [4.79, 2.32, 2.01]; turnover 0.024
  [N22] GAP_FADE_RATE40 = -(ts_mean(((open > (delay(close, 1) * 1.005)) * (close < open)), 40))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0005, 0.0012, 0.0138]
  [N22] GAP_INTRA_CORR40 = ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0098, 0.002, -0.0005]
  [N22] GAPDOWN_RECOVERY40 = ts_mean(where((open < delay(close, 1)), ((close - open) / (abs((open - delay(close, 1))) + (0.001 * close))), 0), 40)  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC [-0.0169, -0.0097, -0.0118]
  [N23] RANKRET_AUTOCORR40 = ts_corr(rank(returns), delay(rank(returns), 1), 40)  -> weak (mean |Rank IC| 0.0080 < 0.015); Rank IC [-0.0145, -0.0052, -0.0043]
  [N23] RANKRET_STD60 = -(ts_std(rank(returns), 60))  -> crowded (family VOLATILITY10 already has 4 members (corr 0.68 with IVOL20)); Rank IC [0.0387, 0.0312, 0.0393]; long bp [1.6, 0.75, 3.68]; turnover 0.004
  [N23] RANK_RET_MINUS_VOLSURGE20 = ts_mean((rank(returns) - rank((volume / (ts_mean(volume, 20) + 1)))), 20)  -> weak (mean |Rank IC| 0.0126 < 0.015); Rank IC [0.0205, 0.0119, 0.0053]
  [N24] VWAP_RANGE_POS20 = ts_mean(((vwap - low) / ((high - low) + (0.001 * close))), 20)  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [-0.0126, -0.0087, -0.0154]
  [N24] OPEN_VWAP_PREMIUM20 = -(ts_mean(((open / vwap) - 1), 20))  -> correlated (rank correlation 0.73 with ROC20); Rank IC [-0.0429, -0.023, -0.0267]; long bp [2.7, -1.45, -0.04]; turnover 0.052
  [N24] VWAP_CLOSE_TREND_GAP20 = (ts_slope(log(vwap), 20) - ts_slope(log(close), 20))  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [0.0148, 0.0086, 0.0066]
  [N25] DV_BREADTH_CORR60 = -(ts_corr(log((dollar_volume + 1)), mkt_breadth, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0176, -0.0235, 0.0073]
  [N25] VOLCHG_ABSMKT_CORR40 = -(ts_corr(delta(log((volume + 1)), 1), abs(mkt_ret), 40))  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [-0.0259, -0.0094, -0.0067]
  [N25] DV_MKTMOM_CORR60 = -(ts_corr(log((dollar_volume + 1)), ts_mean(mkt_ret, 5), 60))  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC [-0.0109, -0.0082, -0.008]
  [N26] VOL_PEAK_AGE60 = ts_argmax(volume, 60)  -> accepted; Rank IC [-0.0314, -0.0178, -0.0194]; long bp [4.34, 0.53, 0.44]; turnover 0.061
  [N26] VOLPEAK_PRICEPEAK_LAG60 = (ts_argmax(volume, 60) - ts_argmax(close, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0099, -0.0063, 0.0063]
  [N26] DV_TROUGH_AGE60 = ts_argmin(dollar_volume, 60)  -> weak (mean |Rank IC| 0.0125 < 0.015); Rank IC [0.0122, 0.008, 0.0174]
  [N27] STYLE_SPREAD_CORR60 = -(ts_corr((returns - mkt_ret), (mkt_ret - index_ret), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0044, 0.0025, -0.0089]
  [N27] STYLE_SPREAD_CORR120 = -(ts_corr(returns, (mkt_ret - index_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0011, 0.0142, -0.0069]
  [N27] BREADTH_MINUS_MKT_CORR60 = (ts_corr(returns, mkt_breadth, 60) - ts_corr(returns, mkt_ret, 60))  -> weak (mean |Rank IC| 0.0041 < 0.015); Rank IC [-0.0068, -0.0047, -0.0007]
  [N28] IDIO_MAX_ZSCORE20 = -((ts_max((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 20) + 1e-06)))  -> crowded (family ROC20 already has 4 members (corr 0.54 with VWRET_GAP20)); Rank IC [0.0297, 0.0161, 0.0124]; long bp [5.15, -2.26, -1.74]; turnover 0.086
  [N28] EXTREME_ASYM20 = -(((ts_max(returns, 20) + ts_min(returns, 20)) / (ts_std(returns, 20) + 1e-06)))  -> crowded (family ROC20 already has 4 members (corr 0.65 with VWRET_GAP20)); Rank IC [0.0376, 0.012, 0.0168]; long bp [6.46, -4.01, -1.48]; turnover 0.077
  [N28] TAIL_QUANTILE_ASYM60 = -(((ts_quantile(returns, 60, 0.95) + ts_quantile(returns, 60, 0.05)) / (ts_std(returns, 60) + 1e-06)))  -> accepted; Rank IC [0.0209, 0.0129, 0.0268]; long bp [1.51, -3.8, 2.3]; turnover 0.03
  [N29] GAPSIZE_VOL_CORR40 = -(ts_corr(abs(((open / delay(close, 1)) - 1)), log((volume + 1)), 40))  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [0.0062, 0.0127, 0.0116]
  [N29] VOLWEIGHTED_GAP20 = -(ts_mean((((open / delay(close, 1)) - 1) * (volume / (ts_mean(volume, 20) + 1))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0044, -0.002, -0.0051]
  [N29] GAP_VOLCHG_CORR40 = -(ts_corr(((open / delay(close, 1)) - 1), delta(log((volume + 1)), 1), 40))  -> accepted; Rank IC [0.0153, 0.0202, 0.0113]; long bp [0.77, 3.97, 1.35]; turnover 0.028
  [N30] VOLPEAK_DAY_RET60 = -(ts_mean(where((volume >= ts_max(volume, 20)), (returns - mkt_ret), 0), 60))  -> accepted; Rank IC [0.0379, 0.0264, 0.025]; long bp [4.01, 2.31, 1.44]; turnover 0.017
  [N30] MAXRET_DAY_VOLSHARE20 = -((ts_sum(where((returns >= ts_max(returns, 20)), volume, 0), 20) / (ts_sum(volume, 20) + 1)))  -> weak (mean |Rank IC| 0.0146 < 0.015); Rank IC [0.0241, 0.0125, 0.0072]
  [N30] CONC_X_MAXRET20 = -((rank((ts_max(volume, 20) / (ts_sum(volume, 20) + 1))) * rank(ts_max(returns, 20))))  -> unoriginal (structural similarity 0.90 with VOL_CONCENTRATION20)

== Your task (round 4) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N21: Returns made on high-volume days are attention-driven and reverse, while returns made on quiet days reflect gradual informed trading and per | factors: ['-(((ts_sum((returns * volume), 20) / (ts_sum(volume, 20) + 1)) - ts_mean(returns, 20)))', 'ts_mean(where((volume < ts_median(volume, 20)), (returns - mkt_ret), 0), 40)', '-(ts_mean(where((volume > ts_quantile(volume, 20, 0.8)), (returns - mkt_ret), 0), 40))']
   - 1 x mutate N1: Price-volume co-movement: stocks whose price rises on rising volume are driven by speculative retail chasing and subsequently underperform,  | factors: ['-(ts_corr(close, log((volume + 1)), 20))', '-(ts_corr(returns, delta(log((volume + 1)), 1), 10))', '-(ts_corr(rank(close), rank(dollar_volume), 40))']
   - 1 x mutate N15: The time structure of volume, not its co-movement with price, matters: concentrated, bursty volume reflects transient speculative episodes,  | factors: ['-((ts_max(volume, 20) / (ts_sum(volume, 20) + 1)))', 'ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 20)', '-(ts_skew(log((volume + 1)), 60))']
   - 1 x crossover N15 x N2: [The time structure of volume, not its co-movement with price, matters: concentrated, burst] x [Overnight vs intraday return decomposition: persistent overnight gains reflect retail/info]
   - 1 x crossover N15 x N5: [The time structure of volume, not its co-movement with price, matters: concentrated, burst] x [Market exposure and idiosyncratic risk: low-beta and low-idiosyncratic-volatility stocks o]
   - 1 x crossover N6 x N2: [Lottery preference: stocks with extreme recent maximum returns, positive skew, or recent l] x [Overnight vs intraday return decomposition: persistent overnight gains reflect retail/info]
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
