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

== Library: 53 factors in 28 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] IVOL60 = -(ts_std((returns - mkt_ret), 60)) | Rank IC [0.0567, 0.0572, 0.0645] | long bp [6.3, 8.11, 16.12] | turnover 0.004
        also: GAP_STD20, MKT_CORR60, LOG_DVOL60
  [4 FULL] TREND_SHARPE60 = (ts_slope(log(close), 60) / (ts_std(returns, 60) + 1e-12)) | Rank IC [-0.02, -0.0034, -0.0548] | long bp [6.15, -11.05, 17.18] | turnover 0.002
        also: ITAIL_ASYM60, FIP_ID60, EXCURSION_ASYM60
  [3] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, VMAX_RET_SIGN20
  [3] SKEW60 = -(ts_skew(returns, 60)) | Rank IC [0.0295, 0.0106, 0.0169] | long bp [9.65, -10.72, 5.19] | turnover 0.025
        also: UP_DOWN_IVOL60, RET_RANGE_CORR60
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5
  [2] DVOL_INSTAB20 = -(ts_std(log((dollar_volume + 1)), 20)) | Rank IC [0.0666, 0.0369, 0.0215] | long bp [23.03, 12.59, -6.27] | turnover 0.037
        also: PV_CORR20
  [2] VOL_AUTOCORR60 = -(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60)) | Rank IC [0.0232, 0.032, 0.0064] | long bp [11.76, 26.01, -11.24] | turnover 0.008
        also: VOL_TAIL_RATIO60
  [2] VOL_RESPONSE60 = -(ts_corr(delay(returns, 1), log((volume + 1)), 60)) | Rank IC [0.0348, 0.03, 0.026] | long bp [10.88, 10.84, -0.14] | turnover 0.03
        also: LEVERAGE_EFFECT60
  [2] RANGE_ABSRET60 = -((ts_mean(log((high / low)), 60) / (ts_mean(abs(returns), 60) + 1e-12))) | Rank IC [-0.0231, -0.0365, -0.0195] | long bp [4.63, 19.2, 4.36] | turnover 0.018
        also: RANGE_OVERLAP60
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] VMAX_AGE60 = ts_argmax(volume, 60) | Rank IC [-0.0454, -0.0179, -0.0245] | long bp [15.74, -4.47, 1.63] | turnover 0.061
  [1] LIMITDOWN_CNT60 = -(ts_sum(limit_down, 60)) | Rank IC [0.0193, 0.022, 0.0233] | long bp [nan, -65.11, nan] | turnover 0.014
  [1] DELAY_SHARE60 = (abs(ts_corr(returns, delay(mkt_ret, 1), 60)) / ((abs(ts_corr(returns, delay(mkt_ret, 1), 60)) + abs(ts_corr(returns, mkt_ret, 60))) + 1e-06)) | Rank IC [-0.0226, -0.0111, -0.0234] | long bp [10.62, -1.52, 9.7] | turnover 0.069
  [1] BROKEN_LIMIT60 = -(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60)) | Rank IC [0.0429, 0.0465, 0.0465] | long bp [40.63, -4.76, nan] | turnover 0.012
  [1] RANGE_VOLVOL60 = -((ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-12))) | Rank IC [0.0515, 0.0423, 0.0016] | long bp [30.76, 18.62, 8.16] | turnover 0.013
  [1] RANGE_VOL_CORR60 = -(ts_corr(log((high / low)), log((volume + 1)), 60)) | Rank IC [0.0416, 0.0264, 0.0125] | long bp [17.33, 7.19, 10.61] | turnover 0.017
  [1] HIGH_AGE120 = ts_argmax(high, 120) | Rank IC [-0.0289, -0.0062, -0.0286] | long bp [13.01, -9.09, 14.88] | turnover 0.032
  [1] VOL_CLUSTER60 = -(ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 60)) | Rank IC [0.0336, 0.0295, 0.0001] | long bp [18.97, 13.32, -8.75] | turnover 0.021
  [1] PRICE_RANGE_CORR60 = -(ts_corr(close, log((high / low)), 60)) | Rank IC [0.0496, 0.035, 0.017] | long bp [25.07, 14.94, -1.92] | turnover 0.011
  [1] ATTN_RANK_STD60 = -(ts_std(rank(dollar_volume), 60)) | Rank IC [0.0379, 0.0402, 0.0089] | long bp [11.24, 10.13, -4.38] | turnover 0.004
  [1] SPIKE_FADE120 = (ts_sum(where(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), (returns - mkt_ret), 0), 120) / (ts_sum(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), 120) + 1)) | Rank IC [-0.0304, -0.0106, -0.0294] | long bp [9.26, -9.86, 11.48] | turnover 0.013
  [1] VOL_GAP_CORR60 = -(ts_corr(delay(log((volume + 1)), 1), ((open / delay(close, 1)) - 1), 60)) | Rank IC [-0.0211, -0.0283, -0.0056] | long bp [-2.77, 13.77, 10.82] | turnover 0.024
  [1] IDIO_GAP_CONT60 = -(ts_corr(delay((returns - mkt_ret), 1), ((open / delay(close, 1)) - 1), 60)) | Rank IC [0.0196, 0.0226, 0.0121] | long bp [1.4, 1.21, -0.73] | turnover 0.021

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Only the delay share (DELAY_SHARE60) passed with modest IC ~-0.02 and mixed long side; raw lagged market correlation and the 5d/1d variance ratio were essentially zero, so price delay is a weak, secondary signal.
  N12 (explore, parent R, round 2): Listing maturity and neglect: newly listed A-shares are overpriced by retail speculation and decay, while seasoned, ligh | tried 3, accepted 0, best |IC| 0.0291
      notes: Age and suspension counts are weak alone (IC <0.015); the age-neglect composite had good IC but is 0.58 correlated with IVOL60, i.e. it mostly re-expresses size/liquidity.
  N13 (explore, parent R, round 2): Size-style exposure: the CSI 1000 cap-weighted index minus the equal-weighted pool captures a larger-vs-smaller style fa | tried 3, accepted 0, best |IC| 0.0069
      notes: All index_ret-minus-mkt_ret style-tilt measures flipped sign across years; size-style exposure is not a stable stock-picking signal and should be abandoned.
  N14 (explore, parent R, round 2): Attention shock timing: the recency and persistence of volume spikes reveals retail attention cycles; stocks long past t | tried 3, accepted 3, best |IC| 0.0328
      notes: Best round-2 node: all three volume-attention timing factors were accepted (IC 0.02-0.056), but long bp turns negative in 2020 or 2021, so attention timing helps ranking more than winner picking.
  N15 (mutate, parent N4, round 2): Liquidity and volatility commonality: stocks whose trading activity and idiosyncratic moves surge when the market is str | tried 3, accepted 0, best |IC| 0.0164
      notes: Liquidity/volatility commonality with market stress was short-only, unstable or weak; co-movement with market state adds nothing beyond IVOL.
  N16 (mutate, parent N2, round 2): Non-size illiquidity: price stickiness (zero-return days), effective bid-ask bounce (Roll) and asymmetric down-side pric | tried 3, accepted 0, best |IC| 0.0225
      notes: Non-size illiquidity proxies failed: zero-return share is short-only, Roll covariance weak, down-side impact share unstable; stickiness identifies losers not winners.
  N17 (mutate, parent N5, round 2): Anchoring and capital-gains overhang: investors anchor on their volume-weighted cost basis and recent highs; stocks trad | tried 3, accepted 1, best |IC| 0.0317
      notes: Capital-gains overhang (CGO120) has strong IC but is -0.74 correlated with TREND_SHARPE60; limit-down count was accepted with stable IC ~0.02; proximity to 120d high is unstable.
  N18 (crossover, parent N4, round 2): Idiosyncratic lottery: the lottery effect is strongest in market-adjusted extremes scaled by each stock's own idiosyncra | tried 3, accepted 0, best |IC| 0.0291
      notes: Idiosyncratic max scaled by vol is short-only (2020-21 long bp negative), idiosyncratic skew weak, coskewness unstable; lottery-by-extremes is again a short-side effect.
  N19 (crossover, parent N3, round 2): Quality of the overnight and intraday paths: consistent overnight gaps reflect persistent retail auction demand that rev | tried 3, accepted 0, best |IC| 0.0315
      notes: Gap sign consistency is just below the IC bar, intraday efficiency is strongly short-only, gap-intraday correlation unstable; path-quality of gaps did not yield long-side signals.
  N20 (crossover, parent N2, round 2): Quiet trends in illiquid stocks: smooth price paths in thinly traded stocks reflect slow informed accumulation and persi | tried 3, accepted 0, best |IC| 0.0079
      notes: All quiet-trend-in-illiquid composites flipped sign; mixing trend smoothness with liquidity ranks produces no stable signal.
  N21 (explore, parent R, round 3): Volatility regime stability: stocks whose own volatility is stable over time (low vol-of-vol, no recent vol expansion) a | tried 3, accepted 1, best |IC| 0.0318
      notes: Range-based vol-of-vol (RANGE_VOLVOL60) worked with positive long bp every year, while return-based vol-of-vol was weak and the 10/120 vol term ratio was short-only; range dispersion carries more signal than return dispersion.
  N22 (explore, parent R, round 3): Information discreteness (frog-in-the-pan): gains built from many small consistent excess-return days persist, while gai | tried 3, accepted 1, best |IC| 0.0272
      notes: Only the signed frog-in-the-pan composite (FIP_ID60) passed, with long bp negative in 2020; raw excess win rates and their changes are short-only, so discreteness is mainly a loser filter.
  N23 (explore, parent R, round 3): Volatility feedback and clustering: stocks where range expands on up days rather than down days, and whose idiosyncratic | tried 3, accepted 3, best |IC| 0.0308
      notes: All three accepted: return-range correlation, idiosyncratic shock clustering and the leverage effect (lagged return vs range), the last with positive long bp in all years; range-return dynamics are a productive family.
  N24 (explore, parent R, round 3): Cross-sectional rank dynamics: the average daily cross-sectional rank of returns and its stability capture robust relati | tried 3, accepted 0, best |IC| 0.0486
      notes: Cross-sectional return-rank mean and persistence flip sign; rank dispersion is just IVOL60 (0.89), so daily rank dynamics add nothing new.
  N25 (mutate, parent N14, round 3): Price-extreme recency: the time since a stock set its half-year or yearly high and low (not volume spikes) measures anch | tried 3, accepted 1, best |IC| 0.0212
      notes: Days since the 120d high passed with mixed long side; days since the low and the high-low age gap are unstable, so only high-anchoring recency is priced.
  N26 (mutate, parent N4, round 3): Intraday noise versus net movement: stocks whose intraday range is large relative to their close-to-close volatility are | tried 3, accepted 2, best |IC| 0.0268
      notes: Range-to-absolute-return ratio at 60d and range-volume correlation were accepted with positive long bp; the 20d range noise ratio was weak, so the 60d window is needed.
  N27 (mutate, parent N2, round 3): Volume-return dynamics (Llorente et al.): whether high-volume returns continue or reverse reveals informed versus liquid | tried 3, accepted 1, best |IC| 0.0303
      notes: Lagged-return/volume correlation (VOL_RESPONSE60) passed; Llorente-style volume-scaled autocorrelation and high-volume autocovariance were weak, so the simple correlation captures the effect.
  N28 (crossover, parent N2, round 3): Attention-fuelled lottery: lottery-like up-moves accompanied by surging traded value are the most overpriced; quiet stoc | tried 3, accepted 0, best |IC| 0.0550
      notes: Attention-lottery composites have high IC (0.055) but are short-only or 0.75 correlated with IVOL60; combining with illiquidity was weak.
  N29 (crossover, parent N4, round 3): Overnight versus intraday risk split: stocks whose risk is concentrated overnight (auction-driven retail demand) relativ | tried 3, accepted 0, best |IC| 0.0419
      notes: Overnight/intraday risk splits were weak or duplicated MKT_CORR60 (0.92); splitting market correlation by session adds no information.
  N30 (crossover, parent N4, round 3): Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than | tried 3, accepted 3, best |IC| 0.0453
      notes: Best round-3 node: downside/upside idio vol ratio, broken limit-up count and idio tail asymmetry all accepted with IC 0.02-0.05, though long bp turns negative in 2020 for two of them.
  N31 (explore, parent R, round 4): Amplitude location: stocks whose daily amplitude is large when the price is high (relative to its own recent range) attr | tried 3, accepted 1, best |IC| 0.0399
  N32 (explore, parent R, round 4): Shape of the volume distribution: stocks whose trading is dominated by rare, extreme volume bursts (right-skewed, fat-ta | tried 3, accepted 1, best |IC| 0.0272
  N33 (explore, parent R, round 4): Resilience on extreme-breadth days: stocks that hold up when almost the whole market falls have genuine buyer support, w | tried 3, accepted 0, best |IC| 0.0128
  N34 (explore, parent R, round 4): Post-shock response: how a stock trades on the day after a large idiosyncratic move reveals whether shocks are liquidity | tried 3, accepted 1, best |IC| 0.0235
  N35 (mutate, parent N30, round 4): Intraday and overnight excursion asymmetry: instead of the close-to-close return distribution, the intraday path (open-t | tried 3, accepted 1, best |IC| 0.0456
  N36 (mutate, parent N14, round 4): Cross-sectional attention dynamics: instead of the timing of a stock's own volume spikes, its position in the daily cros | tried 3, accepted 1, best |IC| 0.0416
  N37 (mutate, parent N23, round 4): Overnight continuation of daytime moves: retail investors who react overnight to the previous session's move or volume p | tried 3, accepted 2, best |IC| 0.0183
  N38 (crossover, parent N23, round 4): Directional noise asymmetry: combining volatility feedback (range expanding with direction) with intraday noise (range r | tried 3, accepted 0, best |IC| 0.0289
  N39 (crossover, parent N23, round 4): Idiosyncratic risk spillover and downside clustering: low-risk winners are stocks whose idiosyncratic shocks are not set | tried 3, accepted 0, best |IC| 0.0036
  N40 (crossover, parent N2, round 4): Liquidity-driven intraday noise: combining the illiquidity premium with intraday noise, range-based spread estimates and | tried 3, accepted 1, best |IC| 0.0342

== Over-used sub-formulas (rejected) ==
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  log((high / low))
  log((volume + 1))

== Ledger: 120 candidates: unstable 34, accepted 33, short_only 21, weak 19, correlated 8, crowded 3, too_complex 2 ==

== Previous round (4) ==
  [N31] IDEAL_AMP20 = -((ts_mean(where((close > ts_median(close, 20)), log((high / low)), 0), 20) - ts_mean(where((close < ts_median(close, 20)), log((high / low)), 0), 20)))  -> correlated (rank correlation -0.71 with ROC20); Rank IC [0.0673, 0.0229, 0.0295]; long bp [29.53, -5.59, -5.53]; turnover 0.009
  [N31] HIGHPRICE_VOLSHARE60 = -((ts_mean(where((close > ts_median(close, 60)), volume, 0), 60) / (ts_mean(volume, 60) + 1)))  -> short_only (top-quintile excess {'v2019': -7.02, 'v2020': -13.34, 'v2021': 17.33} bp/day: no long-side signal); Rank IC [0.0081, 0.0067, 0.0466]; long bp [-7.02, -13.34, 17.33]; turnover 0.001
  [N31] PRICE_RANGE_CORR60 = -(ts_corr(close, log((high / low)), 60))  -> accepted; Rank IC [0.0496, 0.035, 0.017]; long bp [25.07, 14.94, -1.92]; turnover 0.011
  [N32] VOL_SKEW60 = -(ts_skew(log((volume + 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0021, 0.0027, -0.0162]
  [N32] VOL_TAIL_RATIO60 = -((ts_quantile(volume, 60, 0.9) / (ts_median(volume, 60) + 1)))  -> accepted; Rank IC [0.0318, 0.0422, 0.0076]; long bp [8.91, 27.69, -4.64]; turnover 0.015
  [N32] DVOL_FLOOR20_120 = (ts_min(dollar_volume, 20) / (ts_mean(dollar_volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0164, 0.0004, -0.038]
  [N33] CRASH_RESIL120 = (ts_sum(((returns - mkt_ret) * (mkt_breadth < 0.2)), 120) / (ts_sum((mkt_breadth < 0.2), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0012, 0.024, 0.0156]
  [N33] EUPHORIA_EXCESS120 = -((ts_sum(((returns - mkt_ret) * (mkt_breadth > 0.8)), 120) / (ts_sum((mkt_breadth > 0.8), 120) + 1)))  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC [0.0002, 0.0164, 0.0154]
  [N33] BREADTH_IDIO_CORR60 = -(ts_corr((returns - mkt_ret), mkt_breadth, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0045, 0.0247, 0.0005]
  [N34] DROP_REBOUND120 = (ts_sum(where(((delay(returns, 1) - delay(mkt_ret, 1)) < -0.04), (returns - mkt_ret), 0), 120) / (ts_sum(((delay(returns, 1) - delay(mkt_ret, 1)) < -0.04), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0106, 0.0062, -0.0065]
  [N34] SPIKE_FADE120 = (ts_sum(where(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), (returns - mkt_ret), 0), 120) / (ts_sum(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), 120) + 1))  -> accepted; Rank IC [-0.0304, -0.0106, -0.0294]; long bp [9.26, -9.86, 11.48]; turnover 0.013
  [N34] VOLSHOCK_DRIFT60 = ts_sum(where((delay(volume, 1) > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC [-0.0188, -0.0043, -0.0122]
  [N35] EXCURSION_ASYM60 = (ts_mean(log((open / low)), 60) / (ts_mean(log((high / open)), 60) + 1e-06))  -> accepted; Rank IC [0.0395, 0.0191, 0.0477]; long bp [3.67, -7.49, 10.71]; turnover 0.016
  [N35] INTRA_SPIKE_FREQ120 = -(ts_mean(((high / open) > 1.05), 120))  -> correlated (rank correlation 0.70 with IVOL60); Rank IC [0.0462, 0.039, 0.0515]; long bp [-2.63, 2.9, 3.33]; turnover 0.001
  [N35] GAP_ASYM120 = (ts_std(min(((open / delay(close, 1)) - 1), 0), 120) / (ts_std(max(((open / delay(close, 1)) - 1), 0), 120) + 1e-06))  -> weak (mean |Rank IC| 0.0089 < 0.015); Rank IC [0.0069, 0.0184, 0.0014]
  [N36] ATTN_RANK_STD60 = -(ts_std(rank(dollar_volume), 60))  -> accepted; Rank IC [0.0379, 0.0402, 0.0089]; long bp [11.24, 10.13, -4.38]; turnover 0.004
  [N36] ATTN_RANK_SHIFT10_120 = -((ts_mean(rank(dollar_volume), 10) - ts_mean(rank(dollar_volume), 120)))  -> short_only (top-quintile excess {'v2019': 2.81, 'v2020': -18.15, 'v2021': -1.24} bp/day: no long-side signal); Rank IC [0.0519, 0.027, 0.0458]; long bp [2.81, -18.15, -1.24]; turnover 0.009
  [N36] ATTN_RET_RANK_CORR60 = -(ts_corr(rank(dollar_volume), rank(returns), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0205, -0.0024, 0.0209]
  [N37] INTRA_GAP_CONT60 = -(ts_corr(delay(((close / open) - 1), 1), ((open / delay(close, 1)) - 1), 60))  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [0.0132, 0.0086, 0.0112]
  [N37] IDIO_GAP_CONT60 = -(ts_corr(delay((returns - mkt_ret), 1), ((open / delay(close, 1)) - 1), 60))  -> accepted; Rank IC [0.0196, 0.0226, 0.0121]; long bp [1.4, 1.21, -0.73]; turnover 0.021
  [N37] VOL_GAP_CORR60 = -(ts_corr(delay(log((volume + 1)), 1), ((open / delay(close, 1)) - 1), 60))  -> accepted; Rank IC [-0.0211, -0.0283, -0.0056]; long bp [-2.77, 13.77, 10.82]; turnover 0.024
  [N38] UPDOWN_RANGE_RATIO60 = -(((ts_sum((log((high / low)) * (returns > 0)), 60) / (ts_sum((returns > 0), 60) + 1)) / ((ts_sum((log((high / low)) * (returns < 0)), 60) / (ts_sum((returns < 0), 60) + 1)) + 1e-06)))  -> too_complex (size 40 / depth 9)
  [N38] RANGE_IDIO_CORR60 = ts_corr(log((high / low)), abs((returns - mkt_ret)), 60)  -> short_only (top-quintile excess {'v2019': -8.61, 'v2020': -11.97, 'v2021': 11.12} bp/day: no long-side signal); Rank IC [-0.0163, -0.0105, -0.0227]; long bp [-8.61, -11.97, 11.12]; turnover 0.021
  [N38] RANGE_TREND60 = -((ts_slope(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-06)))  -> short_only (top-quintile excess {'v2019': -3.05, 'v2020': -21.95, 'v2021': 0.88} bp/day: no long-side signal); Rank IC [0.0419, 0.008, 0.0367]; long bp [-3.05, -21.95, 0.88]; turnover 0.012
  [N39] MKT_SHOCK_SPILL60 = -(ts_corr(abs((returns - mkt_ret)), abs(delay(mkt_ret, 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0013, -0.0031, 0.0077]
  [N39] DOWN_CLUSTER60 = -(ts_corr(min((returns - mkt_ret), 0), delay(min((returns - mkt_ret), 0), 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0149, -0.0057, 0.0016]
  [N39] RANGE_SHOCK_IVOL60 = -(ts_mean((abs((returns - mkt_ret)) * (log((high / low)) > (1.5 * ts_mean(log((high / low)), 60)))), 60))  -> too_complex (size 21 / depth 9)
  [N40] RANGE_OVERLAP60 = (ts_mean(((log((high / low)) + delay(log((high / low)), 1)) - log((ts_max(high, 2) / ts_min(low, 2)))), 60) / (ts_mean(log((high / low)), 60) + 1e-06))  -> accepted; Rank IC [0.0317, 0.0215, 0.0142]; long bp [9.14, 10.31, -5.71]; turnover 0.023
  [N40] THIN_DAY_NOISE60 = -((ts_mean((log((high / low)) * (dollar_volume < ts_mean(dollar_volume, 60))), 60) / (ts_mean(log((high / low)), 60) + 1e-06)))  -> crowded (family TREND_SHARPE60 already has 4 members (corr 0.54 with TREND_SHARPE60)); Rank IC [-0.0252, -0.0232, -0.0543]; long bp [7.88, -2.9, 9.07]; turnover 0.003
  [N40] CLOSE_VWAP_DISLOC60 = -(ts_mean((abs((close - vwap)) / ((high - low) + (0.0001 * close))), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0026, 0.0182, -0.0114]

== Your task (round 5) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N14: Attention shock timing: the recency and persistence of volume spikes reveals retail attention cycles; stocks long past their last attention  | factors: ['ts_argmax(volume, 60)', '-(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60))', '-(ts_mean(where((volume >= ts_max(volume, 20)), returns, 0), 20))']
   - 1 x mutate N23: Volatility feedback and clustering: stocks where range expands on up days rather than down days, and whose idiosyncratic shocks do not clust | factors: ['ts_corr(returns, ((high - low) / delay(close, 1)), 60)', '-(ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 60))', 'ts_corr(delay(returns, 1), ((high - low) / delay(close, 1)), 60)']
   - 1 x crossover N4 x N2: [Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market b] x [Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn ]
   - 1 x crossover N30 x N23: [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ] x [Volatility feedback and clustering: stocks where range expands on up days rather than down]
   - 1 x crossover N23 x N2: [Volatility feedback and clustering: stocks where range expands on up days rather than down] x [Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn ]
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
