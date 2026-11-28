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

== Library: 63 factors in 31 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, UPDOWN_VOL20, VWRET_GAP20
  [4 FULL] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5, IVOL20, GAP_ABS_STD20
  [4 FULL] SKEW60 = -(ts_skew(returns, 60)) | Rank IC [0.0239, 0.013, 0.0131] | long bp [2.41, -1.91, 0.82] | turnover 0.025
        also: RET_RANGE_CORR60, RET_DVRANK_SLOPE60, WEEKLY_RET_VOL_CORR120
  [4 FULL] TREND_QUALITY60 = (ts_slope(log(close), 60) * ts_rsquare(log(close), 60)) | Rank IC [-0.017, -0.0071, -0.0237] | long bp [2.33, -2.14, 2.88] | turnover 0.002
        also: LOUD_DAY_RET40, VOLPEAK_DAY_RET60, TAIL_QUANTILE_ASYM60
  [3] DV_LOGSTD60 = -(ts_std(log((dollar_volume + 1)), 60)) | Rank IC [0.0324, 0.0353, 0.0138] | long bp [5.38, 7.46, 0.77] | turnover 0.005
        also: RANGE_PER_DV_SLOPE60, DV_RANK_STD60
  [3] LAGRET_RANGE_CORR60 = -(ts_corr(delay(returns, 1), ((high - low) / vwap), 60)) | Rank IC [0.0224, 0.0247, 0.0156] | long bp [4.85, 5.07, 3.29] | turnover 0.024
        also: VOL_CHASE60, LAGRET_DVSTD_CORR60
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] DV_LEVEL60 = -(log((ts_mean(dollar_volume, 60) + 1))) | Rank IC [0.0259, 0.02, 0.0265] | long bp [2.71, 1.56, 3.62] | turnover 0.0
        also: PRICE_VWAP_LEVEL60
  [2] PV_CORR20 = -(ts_corr(close, log((volume + 1)), 20)) | Rank IC [0.0291, 0.0247, 0.0102] | long bp [6.07, 6.36, -3.8] | turnover 0.037
        also: VOL_AUTOCORR20
  [2] PV_RANKCORR40 = -(ts_corr(rank(close), rank(dollar_volume), 40)) | Rank IC [0.0209, 0.0181, 0.014] | long bp [3.63, 3.83, -0.41] | turnover 0.013
        also: IDIO_TREND_DVRANK_CORR60
  [2] VOL_PEAK_AGE60 = ts_argmax(volume, 60) | Rank IC [-0.0314, -0.0178, -0.0194] | long bp [4.34, 0.53, 0.44] | turnover 0.061
        also: LOUD_IDIO_SHARE40
  [2] RANGE_DV_CORR40 = -(ts_corr(((high - low) / vwap), log((dollar_volume + 1)), 40)) | Rank IC [0.029, 0.019, 0.0087] | long bp [6.22, 1.25, 1.89] | turnover 0.031
        also: PRICE_RANGE_CORR40
  [2] RANGE_VOV60 = -((ts_std(((high - low) / vwap), 60) / (ts_mean(((high - low) / vwap), 60) + 1e-06))) | Rank IC [0.0288, 0.0276, 0.0032] | long bp [7.16, 4.61, 1.8] | turnover 0.012
        also: RANGE_TAIL60
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] CLOSE_VWAP10 = -(ts_mean(((close / vwap) - 1), 10)) | Rank IC [0.0264, 0.0115, 0.0171] | long bp [1.41, -1.0, 3.18] | turnover 0.13
  [1] VOL_CONCENTRATION20 = -((ts_max(volume, 20) / (ts_sum(volume, 20) + 1))) | Rank IC [0.0317, 0.0242, 0.007] | long bp [4.65, 5.86, -0.76] | turnover 0.081
  [1] DOWN_BETA_GAP60 = (ts_corr(where((index_ret < 0), returns, 0), index_ret, 60) - ts_corr(where((index_ret > 0), returns, 0), index_ret, 60)) | Rank IC [0.0155, 0.0156, 0.0293] | long bp [1.85, -1.84, 5.04] | turnover 0.023
  [1] INTRADAY_WINRATE20 = (ts_mean((close > open), 20) - ts_mean((open > delay(close, 1)), 20)) | Rank IC [-0.0235, -0.0141, -0.0158] | long bp [3.83, 1.24, 1.82] | turnover 0.043
  [1] IDIO_WINRATE60 = (ts_mean((returns > mkt_ret), 60) - ((0.5 * ts_std((returns - mkt_ret), 60)) * 10)) | Rank IC [0.0173, 0.0227, 0.0132] | long bp [0.49, 3.62, 1.84] | turnover 0.018
  [1] GAP_VOLCHG_CORR40 = -(ts_corr(((open / delay(close, 1)) - 1), delta(log((volume + 1)), 1), 40)) | Rank IC [0.0153, 0.0202, 0.0113] | long bp [0.77, 3.97, 1.35] | turnover 0.028
  [1] JUMP_SHARE60 = -((ts_sum(where((abs(returns) > (2 * ts_std(returns, 60))), abs(returns), 0), 60) / (ts_sum(abs(returns), 60) + 1e-06))) | Rank IC [0.0236, 0.0245, 0.0165] | long bp [1.34, 1.33, 1.33] | turnover 0.016
  [1] ZERO_RET_FREQ60 = ts_mean((abs(returns) < 0.003), 60) | Rank IC [0.0171, 0.0202, 0.0259] | long bp [0.07, -0.14, 1.1] | turnover 0.009
  [1] DV_RANK_SLOPE120 = -(ts_slope(rank(dollar_volume), 120)) | Rank IC [0.0168, 0.0195, 0.023] | long bp [0.8, -0.85, 2.08] | turnover 0.007
  [1] LIMITUP_FREQ120 = -(ts_mean(limit_up, 120)) | Rank IC [0.0396, 0.0328, 0.0228] | long bp [5.01, 3.53, 8.89] | turnover 0.005
  [1] WEEKLY_MKT_CORR120 = -(ts_corr(ts_sum(returns, 5), ts_sum(mkt_ret, 5), 120)) | Rank IC [-0.0307, -0.0196, -0.0234] | long bp [4.31, 0.97, 5.47] | turnover 0.003
  [1] RANGE_PERSIST60 = -(ts_corr(((high - low) / close), delay(((high - low) / close), 1), 60)) | Rank IC [0.0257, 0.021, 0.0071] | long bp [5.09, 3.02, 1.97] | turnover 0.016
  [1] ABSRET_AUTOCORR60 = -(ts_corr(abs(returns), delay(abs(returns), 1), 60)) | Rank IC [0.0229, 0.0188, 0.0053] | long bp [4.68, 3.22, -0.65] | turnover 0.021

== Hypothesis tree (most recent 40 nodes) ==
  N21 (explore, parent R, round 3): Returns made on high-volume days are attention-driven and reverse, while returns made on quiet days reflect gradual info | tried 3, accepted 2, best |IC| 0.0367
      notes: Most productive node of round 3: loud-day relative returns (LOUD_DAY_RET40) is strong and stable on both sides (IC 0.03-0.045, long bp positive every year) and VWRET_GAP20 also joined; quiet-day returns carry little signal, so the edge sits in reversal of high-volume moves.
  N22 (explore, parent R, round 3): How gaps resolve during the session reveals who wins the open-auction fight: gap-ups that get sold off show distribution | tried 3, accepted 0, best |IC| 0.0128
      notes: Gap resolution (fade rate, gap-intraday correlation, gap-down recovery) is weak or sign-unstable; how gaps resolve within the session adds nothing in CSI 1000.
  N23 (explore, parent R, round 3): A stock's daily cross-sectional return rank, unlike its raw return, shows relative-strength persistence and consistency  | tried 3, accepted 0, best |IC| 0.0364
      notes: Cross-sectional return-rank dispersion is strong (IC ~0.035) but just restates IVOL20 and is blocked by the full volatility family; rank autocorrelation and rank-minus-volume-surge are weak.
  N24 (explore, parent R, round 3): Where volume trades within the day's range (VWAP location) and how the open is priced against VWAP reveal hidden accumul | tried 3, accepted 0, best |IC| 0.0309
      notes: Open-vs-VWAP premium has strong IC but is 0.73 correlated with ROC20; VWAP range location and VWAP-close trend gap are weak, so VWAP location mostly re-expresses momentum.
  N25 (mutate, parent N1, round 3): Instead of the stock's own price-volume co-movement, the sensitivity of its trading activity to market-wide sentiment (b | tried 3, accepted 0, best |IC| 0.0140
      notes: Sensitivity of trading activity to market sentiment (breadth, |mkt_ret|, market momentum) is weak or unstable; this branch looks unproductive.
  N26 (mutate, parent N15, round 3): The timing of volume and price peaks, rather than their concentration, matters: a long-past volume peak means attention  | tried 3, accepted 1, best |IC| 0.0229
      notes: Age of the 60-day volume peak was accepted (IC -0.02 to -0.03) with thin long bp in 2020-2021; volume-vs-price peak lag is unstable and dollar-volume trough age is weak.
  N27 (mutate, parent N5, round 3): Exposure to the small-cap style spread (equal-weighted pool return minus benchmark return), not market beta, prices crow | tried 3, accepted 0, best |IC| 0.0041
      notes: Exposure to the small-cap style spread carries no signal (all |IC| < 0.01, unstable); prune this branch.
  N28 (crossover, parent N5, round 3): Lottery features measured relative to a stock's own idiosyncratic volatility (tail shape rather than tail size) are over | tried 3, accepted 1, best |IC| 0.0221
      notes: Tail asymmetry scaled by own volatility works only at 60 days (TAIL_QUANTILE_ASYM60 accepted); 20-day max/extreme versions are crowded into the ROC20 family and have negative long bp in 2020-2021.
  N29 (crossover, parent N15, round 3): Overnight gaps that coincide with volume surges are attention-driven and reverse, while gaps on normal volume reflect in | tried 3, accepted 1, best |IC| 0.0156
      notes: Gap-volume interaction is marginal: only the gap vs volume-change correlation joined with modest IC (~0.015); gap size and volume-weighted gap variants are weak or unstable.
  N30 (crossover, parent N15, round 3): Lottery-type spikes are most mispriced when they coincide with the stock's volume peak, because concentrated speculative | tried 3, accepted 1, best |IC| 0.0298
      notes: Relative returns on volume-peak days (VOLPEAK_DAY_RET60) were accepted with stable IC and positive long bp, confirming the loud-day reversal of N21; volume share on max-return days is just below threshold and the concentration x max-return product is a structural copy.
  N31 (explore, parent R, round 4): Price efficiency: stocks whose returns show serial dependence (positive autocorrelation or variance ratios away from one | tried 3, accepted 0, best |IC| 0.0089
      notes: Serial dependence measures (variance ratio, daily and weekly return autocorrelation) are all weak (|IC| < 0.015); price efficiency in this form carries no signal in CSI 1000, so prune this branch.
  N32 (explore, parent R, round 4): Price stickiness: the frequency of near-zero price changes measures trading frictions and neglect (Lesmond zero-return m | tried 3, accepted 1, best |IC| 0.0211
      notes: Zero-return frequency was accepted with a stable IC (0.017-0.026) but a near-zero long side; flat-body frequency is weak and stickiness net of range is sign-unstable, so price stickiness has little room left.
  N33 (explore, parent R, round 4): Capital gains overhang: the gap between price and the volume-weighted average cost basis of holders drives disposition-e | tried 3, accepted 0, best |IC| 0.0220
      notes: Price relative to a 120-day volume-weighted cost basis has decent IC but is 0.75 correlated with TREND_QUALITY60; the 250-day version is unstable and the loud-day cost basis was too deep, so capital gains overhang mostly restates trend.
  N34 (explore, parent R, round 4): Closing-pressure persistence: stocks that repeatedly close at the day's high (without hitting the limit) attract end-of- | tried 3, accepted 0, best |IC| 0.0146
      notes: Closing at the high or low and loud-day close location all sit just below the IC threshold (0.009-0.015); closing-pressure persistence is too weak to stand alone.
  N35 (mutate, parent N21, round 4): Instead of conditioning on the stock's own volume, condition on the market state: relative returns earned on calm market | tried 3, accepted 0, best |IC| 0.0118
      notes: Conditioning relative returns on market state (calm, euphoric or panic days) is weak or unstable; conditioning on the stock's own volume (N21) works much better than conditioning on the market.
  N36 (mutate, parent N1, round 4): Instead of price-level and volume co-movement, measure market depth: how much the trading range expands per unit of trad | tried 3, accepted 2, best |IC| 0.0418
      notes: Market depth is productive: range per unit of dollar-volume rank (RANGE_PER_DV_SLOPE60, IC 0.034-0.047, long bp positive every year) and range-dollar-volume correlation both joined; the abs-idio-return vs dollar-volume-shock correlation is noise.
  N37 (mutate, parent N15, round 4): The time structure of returns rather than volume matters: information arriving in many small, same-signed moves (continu | tried 3, accepted 1, best |IC| 0.0215
      notes: Only JUMP_SHARE60 joined, with a very stable IC and long bp (~1.3 bp every year); sign persistence and information discreteness are weak, so the edge is in the jump share of movement rather than sign patterns.
  N38 (crossover, parent N15, round 4): Overnight moves that are concentrated in a few bursts reflect transient news- or rumour-driven speculation at the open,  | tried 3, accepted 0, best |IC| 0.0011
      notes: Overnight-burst concentration formulas were too deep (depth 9) and the loud-day gap is pure noise (IC ~0.001); gap concentration is untested but gaps on loud days carry nothing.
  N39 (crossover, parent N15, round 4): Idiosyncratic risk that arrives in concentrated bursts (jumpy idiosyncratic moves) is a lottery-like, attention-driven r | tried 3, accepted 0, best |IC| 0.0343
      notes: The short/long idio-vol ratio is strong (IC 0.03-0.044) but crowded into the full volatility family; idio-move concentration and volume-burst correlation are weak, so jumpy idio risk restates volatility.
  N40 (crossover, parent N6, round 4): Lottery demand expresses itself at the open: retail investors bid up lottery-like stocks overnight, so extreme overnight | tried 3, accepted 0, best |IC| 0.0137
      notes: Overnight lottery signals (max gap z-score, big-day overnight share) are noise; intraday-return skew is just below the threshold, so lottery demand does not show at the open.
  N41 (explore, parent R, round 5): Path efficiency: stocks whose price wanders a lot for little net progress (high intraday range and day-to-day churn rela | tried 3, accepted 0, best |IC| 0.0137
      notes: Path efficiency at 20 and 60 days and range-to-noise ratio are all weak (|IC| 0.007-0.014); price wandering versus net progress carries no stand-alone signal, so prune this branch.
  N42 (explore, parent R, round 5): Cross-sectional liquidity rank dynamics: a stock climbing the pool's liquidity ranking attracts attention and overpricin | tried 3, accepted 2, best |IC| 0.0334
      notes: Liquidity-rank dynamics are productive: rank std and 120-day rank slope joined; the 10-vs-120 rank shift has the strongest IC (0.03-0.04) but no long side, so the signal sits mostly in the short leg.
  N43 (explore, parent R, round 5): Return-volatility co-movement (leverage effect): in normal stocks volatility rises when prices fall, but in speculative  | tried 3, accepted 3, best |IC| 0.0231
      notes: Best node of round 5: all three return-volatility co-movement factors joined; the lagged-return vs range correlation has positive long bp every year (3-5 bp), the weekly version is uneven in 2020.
  N44 (explore, parent R, round 5): Volatility of volatility: uncertainty about a stock's risk level, separate from the risk level itself, is disliked by in | tried 3, accepted 2, best |IC| 0.0199
      notes: Range vol-of-vol and range tail ratio joined with strong 2019-2020 long bp but IC fades in 2021; vol-of-vol built on return std is weak, so the edge is in range-based uncertainty.
  N45 (mutate, parent N36, round 5): Instead of how far the range expands per unit of traded value, measure the asymmetry of price impact: stocks where selli | tried 3, accepted 0, best |IC| 0.0165
      notes: Asymmetric price impact is sign-unstable (impact share, Amihud rank std) and the down-volume excess is crowded into the SKEW60 family; this mechanism adds little.
  N46 (mutate, parent N21, round 5): Instead of conditioning on volume, condition on the day's price range: relative returns earned on wide-range (high-uncer | tried 3, accepted 0, best |IC| 0.0354
      notes: Wide-range-day relative returns are strong (IC 0.03-0.04) but 0.73 correlated with LOUD_DAY_RET40; narrow-day and post-wide-day returns are weak, so range conditioning restates volume conditioning.
  N47 (mutate, parent N1, round 5): Instead of same-day price-volume co-movement, measure how trading activity responds to past returns: stocks where volume | tried 3, accepted 1, best |IC| 0.0202
      notes: Volume response to the previous day's return (VOL_CHASE60) joined with good long bp; weekly and panic-only versions are unstable or noise, so the effect is a daily-horizon one.
  N48 (crossover, parent N15, round 5): Idiosyncratic risk concentrated on high-volume days is attention-driven noise, while idiosyncratic moves on quiet days a | tried 3, accepted 1, best |IC| 0.0245
      notes: Loud-day share of idiosyncratic movement joined (IC 0.02-0.03, long bp negative in 2020); the quiet-day ratio is its mirror (-0.81 corr) and lead volume vs idio move is weak.
  N49 (crossover, parent N36, round 5): Combine market depth with price-volume co-movement: stocks whose price level rises together with their range or price im | tried 3, accepted 2, best |IC| 0.0249
      notes: Price-level vs range correlation and return vs liquidity-rank slope joined; price vs depth-ratio correlation is weak, so plain range works better than range-per-liquidity in this combination.
  N50 (crossover, parent N1, round 5): Combine price-volume co-movement with market exposure: stocks whose market co-movement and idiosyncratic gains are conce | tried 3, accepted 1, best |IC| 0.0233
      notes: Idio trend vs liquidity-rank correlation joined with modest IC; idio trend vs dv shock is strong but crowded into TREND_QUALITY60, and loud/quiet market-correlation gap is unstable.
  N51 (explore, parent R, round 6): Price-limit events are the purest retail-attention markers in A-shares: stocks that often hit the up limit attract specu | tried 3, accepted 1, best |IC| 0.0340
  N52 (explore, parent R, round 6): Anchoring on the 52-week high: investors under-react to news for stocks near their yearly high and over-sell stocks far  | tried 3, accepted 0, best |IC| 0.0109
  N53 (explore, parent R, round 6): Betting against beta: constrained and lottery-seeking investors overpay for high-beta, market-synchronous stocks, so low | tried 3, accepted 1, best |IC| 0.0341
  N54 (explore, parent R, round 6): Intermediate-horizon price history (months 2-12) and deviation from the long-term log-price trend capture slow over- or  | tried 3, accepted 0, best |IC| 0.0297
  N55 (mutate, parent N43, round 6): Instead of how volatility co-moves with returns, measure how persistent volatility shocks are: stocks whose turbulence c | tried 3, accepted 2, best |IC| 0.0179
  N56 (mutate, parent N36, round 6): Instead of range per unit of traded value, measure transient execution cost from price-path shape: how far the close str | tried 3, accepted 0, best |IC| 0.0278
  N57 (mutate, parent N21, round 6): Instead of conditioning returns on the stock's own volume distribution, condition on cross-sectional attention and its a | tried 3, accepted 0, best |IC| 0.0333
  N58 (crossover, parent N36, round 6): Combine market depth with price-volume co-movement in changes rather than levels: stocks whose returns and range expansi | tried 3, accepted 0, best |IC| 0.0199
  N59 (crossover, parent N43, round 6): Combine return-volatility co-movement with volume: stocks whose returns co-move with the instability of their own tradin | tried 3, accepted 1, best |IC| 0.0164
  N60 (crossover, parent N21, round 6): Combine loud-day reversal with market depth: price movement that occurs on high-volume or low-depth days is transient at | tried 3, accepted 0, best |IC| 0.0298

== Over-used sub-formulas (rejected) ==
  ((high - low) / vwap)
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  log((volume + 1))

== Ledger: 180 candidates: weak 60, accepted 43, unstable 31, crowded 16, short_only 12, correlated 12, too_complex 3, unoriginal 2, empty 1 ==

== Previous round (6) ==
  [N51] LIMITUP_FREQ120 = -(ts_mean(limit_up, 120))  -> accepted; Rank IC [0.0396, 0.0328, 0.0228]; long bp [5.01, 3.53, 8.89]; turnover 0.005
  [N51] LIMIT_TOUCH_COUNT120 = -(ts_sum((limit_up + limit_down), 120))  -> correlated (rank correlation 0.87 with LIMITUP_FREQ120); Rank IC [0.0378, 0.0343, 0.0225]; long bp [3.24, -0.6, 3.49]; turnover 0.005
  [N51] LIMITUP_RECENCY240 = -((ts_sum(limit_up, 20) / (ts_sum(limit_up, 240) + 1)))  -> crowded (family VOLATILITY10 already has 4 members (corr 0.53 with IVOL20)); Rank IC [0.0472, 0.0294, 0.0253]; long bp [nan, nan, nan]; turnover 0.044
  [N52] HIGH252_PROX = (close / ts_max(high, 252))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.013, 0.0012]
  [N52] RANGE252_POS = ((close - ts_min(low, 252)) / ((ts_max(high, 252) - ts_min(low, 252)) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0156, 0.0003, -0.0175]
  [N52] HIGH252_AGE = ts_argmax(high, 252)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0085, 0.0033, -0.0038]
  [N53] MKT_CORR60 = -(ts_corr(returns, mkt_ret, 60))  -> crowded (family VOLATILITY10 already has 4 members (corr -0.53 with IVOL20)); Rank IC [-0.0448, -0.028, -0.0296]; long bp [6.1, 1.28, 8.7]; turnover 0.013
  [N53] INDEX_BETA120 = -((ts_cov(returns, index_ret, 120) / ((ts_std(index_ret, 120) * ts_std(index_ret, 120)) + 1e-08)))  -> weak (mean |Rank IC| 0.0055 < 0.015); Rank IC [0.0029, 0.0061, 0.0074]
  [N53] WEEKLY_MKT_CORR120 = -(ts_corr(ts_sum(returns, 5), ts_sum(mkt_ret, 5), 120))  -> accepted; Rank IC [-0.0307, -0.0196, -0.0234]; long bp [4.31, 0.97, 5.47]; turnover 0.003
  [N54] MOM_12_1 = ((delay(close, 21) / delay(close, 231)) - 1)  -> weak (mean |Rank IC| 0.0064 < 0.015); Rank IC [0.006, 0.013, 0.0002]
  [N54] TREND_DEV240 = -(ts_resi(log(close), 240))  -> crowded (family TREND_QUALITY60 already has 4 members (corr -0.63 with TREND_QUALITY60)); Rank IC [0.0338, 0.0284, 0.027]; long bp [1.26, -0.23, 2.26]; turnover 0.023
  [N54] XS_RANKRET_MEAN120 = -(ts_mean(rank(returns), 120))  -> weak (mean |Rank IC| 0.0096 < 0.015); Rank IC [-0.009, -0.0171, -0.0026]
  [N55] ABSRET_AUTOCORR60 = -(ts_corr(abs(returns), delay(abs(returns), 1), 60))  -> accepted; Rank IC [0.0229, 0.0188, 0.0053]; long bp [4.68, 3.22, -0.65]; turnover 0.021
  [N55] RANGE_PERSIST60 = -(ts_corr(((high - low) / close), delay(((high - low) / close), 1), 60))  -> accepted; Rank IC [0.0257, 0.021, 0.0071]; long bp [5.09, 3.02, 1.97]; turnover 0.016
  [N55] WEEKLY_VOL_PERSIST120 = -(ts_corr(ts_std(returns, 5), delay(ts_std(returns, 5), 5), 120))  -> weak (mean |Rank IC| 0.0095 < 0.015); Rank IC [0.0109, 0.011, 0.0067]
  [N56] CLOSE_VWAP_LOC20 = -(ts_mean((abs((close - vwap)) / ((high - low) + (0.001 * close))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0034, 0.0062, -0.0032]
  [N56] TWO_DAY_RANGE_RATIO20 = -((ts_mean(log((ts_max(high, 2) / ts_min(low, 2))), 20) / (ts_mean(log((high / low)), 20) + 1e-06)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0023, -0.0011, 0.0015]
  [N56] CLOSE_VWAP_ABS60 = -(ts_median(abs(((close / vwap) - 1)), 60))  -> short_only (top-quintile excess {'v2019': -1.55, 'v2020': -1.11, 'v2021': 0.29} bp/day: no long-side signal); Rank IC [0.0266, 0.0253, 0.0316]; long bp [-1.55, -1.11, 0.29]; turnover 0.005
  [N57] XS_ATTENTION_DAY_RET40 = -(ts_mean(where((rank((dollar_volume / ts_mean(dollar_volume, 60))) > 0.9), (returns - mkt_ret), 0), 40))  -> empty (constant or mostly missing on the training period)
  [N57] RET_PER_ABDV20 = ((ts_sum((returns - mkt_ret), 20) * ts_mean(dollar_volume, 120)) / (ts_mean(dollar_volume, 20) + 1))  -> correlated (rank correlation 0.95 with ROC20); Rank IC [-0.0494, -0.0245, -0.0261]; long bp [4.66, -3.71, -0.9]; turnover 0.065
  [N57] POST_SPIKE_RET60 = ts_mean(where((delay(dollar_volume, 5) > ts_quantile(dollar_volume, 60, 0.9)), (returns - mkt_ret), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.007, 0.0004, -0.0077]
  [N58] RET_DVCHG_CORR60 = -(ts_corr(returns, delta(log((dollar_volume + 1)), 1), 60))  -> crowded (family TREND_QUALITY60 already has 4 members (corr 0.59 with VOLPEAK_DAY_RET60)); Rank IC [0.0235, 0.0147, 0.0214]; long bp [1.53, 0.35, 1.96]; turnover 0.013
  [N58] RANGECHG_DVCHG_CORR60 = -(ts_corr(delta(((high - low) / close), 1), delta(log((dollar_volume + 1)), 1), 60))  -> weak (mean |Rank IC| 0.0073 < 0.015); Rank IC [-0.0042, -0.0099, -0.0079]
  [N58] TSRANK_PV_CORR60 = -(ts_corr(ts_rank(close, 20), ts_rank(dollar_volume, 20), 60))  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [0.0178, 0.0183, 0.007]
  [N59] RET_DVINSTAB_CORR120 = -(ts_corr(ts_sum(returns, 5), (ts_std(dollar_volume, 5) / (ts_mean(dollar_volume, 5) + 1)), 120))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [0.0167, 0.0083, 0.0085]
  [N59] RET_DVRANKCHG_CORR60 = -(ts_corr(returns, delta(rank(dollar_volume), 1), 60))  -> crowded (family SKEW60 already has 4 members (corr 0.52 with RET_DVRANK_SLOPE60)); Rank IC [0.0188, 0.0127, 0.014]; long bp [2.45, 1.1, 1.41]; turnover 0.018
  [N59] LAGRET_DVSTD_CORR60 = -(ts_corr(delay(returns, 1), ts_std(log((dollar_volume + 1)), 5), 60))  -> accepted; Rank IC [0.0217, 0.0112, 0.0163]; long bp [0.95, -1.12, 1.05]; turnover 0.025
  [N60] LOUD_RANGE_SHARE40 = -((ts_sum(where((volume > ts_quantile(volume, 40, 0.8)), ((high - low) / close), 0), 40) / (ts_sum(((high - low) / close), 40) + 1e-06)))  -> correlated (rank correlation 0.93 with LOUD_IDIO_SHARE40); Rank IC [0.0322, 0.0214, 0.0255]; long bp [4.6, -0.02, 3.14]; turnover 0.009
  [N60] THIN_DAY_RELRET40 = -(ts_mean(where(((abs(returns) / (dollar_volume + 1)) > ts_quantile((abs(returns) / (dollar_volume + 1)), 40, 0.8)), (returns - mkt_ret), 0), 40))  -> weak (mean |Rank IC| 0.0096 < 0.015); Rank IC [0.011, 0.0053, 0.0124]
  [N60] LOUD_DAY_EFFICIENCY40 = -(ts_mean(where((volume > ts_quantile(volume, 40, 0.8)), ((returns - mkt_ret) / (((high - low) / close) + 0.01)), 0), 40))  -> correlated (rank correlation 0.76 with LOUD_DAY_RET40); Rank IC [0.0383, 0.0235, 0.0276]; long bp [2.8, 0.93, 0.9]; turnover 0.031

== Your task (round 7) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N43: Return-volatility co-movement (leverage effect): in normal stocks volatility rises when prices fall, but in speculative stocks volatility ri | factors: ['-(ts_corr(returns, ((high - low) / vwap), 60))', '-(ts_corr(delay(returns, 1), ((high - low) / vwap), 60))', '-(ts_corr(ts_sum(returns, 5), ts_std(returns, 5), 120))']
   - 1 x mutate N36: Instead of price-level and volume co-movement, measure market depth: how much the trading range expands per unit of traded value (range-volu | factors: ['-(ts_corr(((high - low) / vwap), log((dollar_volume + 1)), 40))', '-((ts_cov(((high - low) / vwap), rank(dollar_volume), 60) / (ts_std(rank(dollar_volume), 60) + 1e-06)))', '-(ts_corr(abs((returns - mkt_ret)), (dollar_volume / (ts_mean(dollar_volume, 60) + 1)), 60))']
   - 1 x mutate N21: Returns made on high-volume days are attention-driven and reverse, while returns made on quiet days reflect gradual informed trading and per | factors: ['-(((ts_sum((returns * volume), 20) / (ts_sum(volume, 20) + 1)) - ts_mean(returns, 20)))', 'ts_mean(where((volume < ts_median(volume, 20)), (returns - mkt_ret), 0), 40)', '-(ts_mean(where((volume > ts_quantile(volume, 20, 0.8)), (returns - mkt_ret), 0), 40))']
   - 1 x crossover N36 x N42: [Instead of price-level and volume co-movement, measure market depth: how much the trading ] x [Cross-sectional liquidity rank dynamics: a stock climbing the pool's liquidity ranking att]
   - 1 x crossover N21 x N1: [Returns made on high-volume days are attention-driven and reverse, while returns made on q] x [Price-volume co-movement: stocks whose price rises on rising volume are driven by speculat]
   - 1 x crossover N36 x N49: [Instead of price-level and volume co-movement, measure market depth: how much the trading ] x [Combine market depth with price-volume co-movement: stocks whose price level rises togethe]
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
