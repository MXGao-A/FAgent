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

== Library: 45 factors in 23 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] IVOL60 = -(ts_std((returns - mkt_ret), 60)) | Rank IC [0.0567, 0.0572, 0.0645] | long bp [6.3, 8.11, 16.12] | turnover 0.004
        also: GAP_STD20, MKT_CORR60, LOG_DVOL60
  [3] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, VMAX_RET_SIGN20
  [3] TREND_SHARPE60 = (ts_slope(log(close), 60) / (ts_std(returns, 60) + 1e-12)) | Rank IC [-0.02, -0.0034, -0.0548] | long bp [6.15, -11.05, 17.18] | turnover 0.002
        also: ITAIL_ASYM60, FIP_ID60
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
  [2] VOL_RESPONSE60 = -(ts_corr(delay(returns, 1), log((volume + 1)), 60)) | Rank IC [0.0348, 0.03, 0.026] | long bp [10.88, 10.84, -0.14] | turnover 0.03
        also: LEVERAGE_EFFECT60
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] VMAX_AGE60 = ts_argmax(volume, 60) | Rank IC [-0.0454, -0.0179, -0.0245] | long bp [15.74, -4.47, 1.63] | turnover 0.061
  [1] LIMITDOWN_CNT60 = -(ts_sum(limit_down, 60)) | Rank IC [0.0193, 0.022, 0.0233] | long bp [nan, -65.11, nan] | turnover 0.014
  [1] VOL_AUTOCORR60 = -(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60)) | Rank IC [0.0232, 0.032, 0.0064] | long bp [11.76, 26.01, -11.24] | turnover 0.008
  [1] DELAY_SHARE60 = (abs(ts_corr(returns, delay(mkt_ret, 1), 60)) / ((abs(ts_corr(returns, delay(mkt_ret, 1), 60)) + abs(ts_corr(returns, mkt_ret, 60))) + 1e-06)) | Rank IC [-0.0226, -0.0111, -0.0234] | long bp [10.62, -1.52, 9.7] | turnover 0.069
  [1] BROKEN_LIMIT60 = -(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60)) | Rank IC [0.0429, 0.0465, 0.0465] | long bp [40.63, -4.76, nan] | turnover 0.012
  [1] RANGE_VOLVOL60 = -((ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-12))) | Rank IC [0.0515, 0.0423, 0.0016] | long bp [30.76, 18.62, 8.16] | turnover 0.013
  [1] RANGE_VOL_CORR60 = -(ts_corr(log((high / low)), log((volume + 1)), 60)) | Rank IC [0.0416, 0.0264, 0.0125] | long bp [17.33, 7.19, 10.61] | turnover 0.017
  [1] RANGE_ABSRET60 = -((ts_mean(log((high / low)), 60) / (ts_mean(abs(returns), 60) + 1e-12))) | Rank IC [-0.0231, -0.0365, -0.0195] | long bp [4.63, 19.2, 4.36] | turnover 0.018
  [1] HIGH_AGE120 = ts_argmax(high, 120) | Rank IC [-0.0289, -0.0062, -0.0286] | long bp [13.01, -9.09, 14.88] | turnover 0.032
  [1] VOL_CLUSTER60 = -(ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 60)) | Rank IC [0.0336, 0.0295, 0.0001] | long bp [18.97, 13.32, -8.75] | turnover 0.021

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
  N22 (explore, parent R, round 3): Information discreteness (frog-in-the-pan): gains built from many small consistent excess-return days persist, while gai | tried 3, accepted 1, best |IC| 0.0272
  N23 (explore, parent R, round 3): Volatility feedback and clustering: stocks where range expands on up days rather than down days, and whose idiosyncratic | tried 3, accepted 3, best |IC| 0.0308
  N24 (explore, parent R, round 3): Cross-sectional rank dynamics: the average daily cross-sectional rank of returns and its stability capture robust relati | tried 3, accepted 0, best |IC| 0.0486
  N25 (mutate, parent N14, round 3): Price-extreme recency: the time since a stock set its half-year or yearly high and low (not volume spikes) measures anch | tried 3, accepted 1, best |IC| 0.0212
  N26 (mutate, parent N4, round 3): Intraday noise versus net movement: stocks whose intraday range is large relative to their close-to-close volatility are | tried 3, accepted 2, best |IC| 0.0268
  N27 (mutate, parent N2, round 3): Volume-return dynamics (Llorente et al.): whether high-volume returns continue or reverse reveals informed versus liquid | tried 3, accepted 1, best |IC| 0.0303
  N28 (crossover, parent N2, round 3): Attention-fuelled lottery: lottery-like up-moves accompanied by surging traded value are the most overpriced; quiet stoc | tried 3, accepted 0, best |IC| 0.0550
  N29 (crossover, parent N4, round 3): Overnight versus intraday risk split: stocks whose risk is concentrated overnight (auction-driven retail demand) relativ | tried 3, accepted 0, best |IC| 0.0419
  N30 (crossover, parent N4, round 3): Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than | tried 3, accepted 3, best |IC| 0.0453

== Ledger: 90 candidates: accepted 25, unstable 25, short_only 17, weak 15, correlated 6, crowded 2 ==

== Previous round (3) ==
  [N21] VOLVOL60 = -((ts_std(ts_std(returns, 5), 60) / (ts_mean(ts_std(returns, 5), 60) + 1e-12)))  -> weak (mean |Rank IC| 0.0137 < 0.015); Rank IC [0.0236, 0.0143, 0.0032]
  [N21] RANGE_VOLVOL60 = -((ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-12)))  -> accepted; Rank IC [0.0515, 0.0423, 0.0016]; long bp [30.76, 18.62, 8.16]; turnover 0.013
  [N21] VOL_TERM10_120 = -((ts_std(returns, 10) / (ts_std(returns, 120) + 1e-12)))  -> short_only (top-quintile excess {'v2019': -8.49, 'v2020': -6.82, 'v2021': -9.23} bp/day: no long-side signal); Rank IC [0.0344, 0.0301, 0.031]; long bp [-8.49, -6.82, -9.23]; turnover 0.077
  [N22] EXCESS_WINRATE60 = ts_mean((returns > mkt_ret), 60)  -> short_only (top-quintile excess {'v2019': 5.11, 'v2020': -15.69, 'v2021': 8.71} bp/day: no long-side signal); Rank IC [-0.0197, -0.0015, -0.0395]; long bp [5.11, -15.69, 8.71]; turnover 0.017
  [N22] FIP_ID60 = -((sign(ts_sum((returns - mkt_ret), 60)) * (ts_mean((returns < mkt_ret), 60) - ts_mean((returns > mkt_ret), 60))))  -> accepted; Rank IC [0.0299, 0.0178, 0.0338]; long bp [6.11, -11.83, 6.37]; turnover 0.097
  [N22] WINRATE_DIFF20_120 = (ts_mean((returns > mkt_ret), 20) - ts_mean((returns > mkt_ret), 120))  -> short_only (top-quintile excess {'v2019': 6.09, 'v2020': -7.91, 'v2021': -6.83} bp/day: no long-side signal); Rank IC [-0.0463, -0.02, -0.01]; long bp [6.09, -7.91, -6.83]; turnover 0.062
  [N23] RET_RANGE_CORR60 = ts_corr(returns, ((high - low) / delay(close, 1)), 60)  -> accepted; Rank IC [-0.0375, -0.0173, -0.0375]; long bp [7.32, -1.98, 11.09]; turnover 0.022
  [N23] VOL_CLUSTER60 = -(ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 60))  -> accepted; Rank IC [0.0336, 0.0295, 0.0001]; long bp [18.97, 13.32, -8.75]; turnover 0.021
  [N23] LEVERAGE_EFFECT60 = ts_corr(delay(returns, 1), ((high - low) / delay(close, 1)), 60)  -> accepted; Rank IC [-0.0336, -0.0313, -0.0255]; long bp [11.95, 16.97, 11.08]; turnover 0.024
  [N24] RANK_MEAN60 = ts_mean(rank(returns), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0125, 0.0124, -0.0254]
  [N24] RANK_STD60 = -(ts_std(rank(returns), 60))  -> correlated (rank correlation 0.89 with IVOL60); Rank IC [0.0409, 0.0431, 0.0617]; long bp [1.29, 1.49, 11.51]; turnover 0.004
  [N24] RANK_PERSIST60 = ts_corr(rank(returns), delay(rank(returns), 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0232, 0.0013, -0.0041]
  [N25] HIGH_AGE120 = ts_argmax(high, 120)  -> accepted; Rank IC [-0.0289, -0.0062, -0.0286]; long bp [13.01, -9.09, 14.88]; turnover 0.032
  [N25] LOW_AGE120 = ts_argmin(low, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0148, -0.0269, 0.0277]
  [N25] HL_AGE_GAP250 = (ts_argmax(close, 250) - ts_argmin(close, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0029, 0.0219, -0.0079]
  [N26] RANGE_NOISE20 = -((ts_mean(log((high / low)), 20) / (ts_std(returns, 20) + 1e-12)))  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC [-0.0077, -0.0092, -0.0101]
  [N26] RANGE_ABSRET60 = -((ts_mean(log((high / low)), 60) / (ts_mean(abs(returns), 60) + 1e-12)))  -> accepted; Rank IC [-0.0231, -0.0365, -0.0195]; long bp [4.63, 19.2, 4.36]; turnover 0.018
  [N26] RANGE_VOL_CORR60 = -(ts_corr(log((high / low)), log((volume + 1)), 60))  -> accepted; Rank IC [0.0416, 0.0264, 0.0125]; long bp [17.33, 7.19, 10.61]; turnover 0.017
  [N27] LLORENTE60 = -(ts_corr(returns, delay((returns * (volume / ts_mean(volume, 20))), 1), 60))  -> weak (mean |Rank IC| 0.0057 < 0.015); Rank IC [0.0141, 0.0003, 0.0027]
  [N27] VOL_RESPONSE60 = -(ts_corr(delay(returns, 1), log((volume + 1)), 60))  -> accepted; Rank IC [0.0348, 0.03, 0.026]; long bp [10.88, 10.84, -0.14]; turnover 0.03
  [N27] HVOL_AUTOCOV60 = -(ts_mean(((returns * delay(returns, 1)) * (delay(volume, 1) > ts_mean(volume, 60))), 60))  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [0.0186, 0.0093, 0.0052]
  [N28] ATTN_LOTTERY20 = -((rank(ts_max(returns, 20)) + rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 120) + 1)))))  -> short_only (top-quintile excess {'v2019': -1.45, 'v2020': -12.98, 'v2021': 6.04} bp/day: no long-side signal); Rank IC [0.0545, 0.0329, 0.0616]; long bp [-1.45, -12.98, 6.04]; turnover 0.018
  [N28] LOTTERY_VOLDAYS60 = -(ts_mean(where((returns > 0.05), (volume / ts_mean(volume, 60)), 0), 60))  -> correlated (rank correlation 0.75 with IVOL60); Rank IC [0.0497, 0.0524, 0.0629]; long bp [10.63, 6.63, 19.24]; turnover 0.011
  [N28] ILLIQ_LOTTERY60 = -((rank(ts_max(returns, 60)) * rank(ts_mean((abs(returns) / (dollar_volume + 1)), 60))))  -> weak (mean |Rank IC| 0.0111 < 0.015); Rank IC [0.01, 0.0117, 0.0117]
  [N29] GAP_INTRA_VOLRATIO60 = -((ts_std(((open / delay(close, 1)) - 1), 60) / (ts_std(((close / open) - 1), 60) + 1e-12)))  -> weak (mean |Rank IC| 0.0123 < 0.015); Rank IC [0.0235, 0.0084, 0.0049]
  [N29] INTRA_MKT_CORR60 = -(ts_corr(((close / open) - 1), mkt_ret, 60))  -> correlated (rank correlation 0.92 with MKT_CORR60); Rank IC [-0.0528, -0.021, -0.0518]; long bp [20.48, -2.3, 32.97]; turnover 0.013
  [N29] GAP_MKT_CORR60 = -(ts_corr(((open / delay(close, 1)) - 1), mkt_ret, 60))  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC [-0.0222, -0.0199, -0.0024]
  [N30] UP_DOWN_IVOL60 = (ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))  -> accepted; Rank IC [0.0462, 0.019, 0.0391]; long bp [12.86, -11.5, 16.43]; turnover 0.025
  [N30] BROKEN_LIMIT60 = -(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))  -> accepted; Rank IC [0.0429, 0.0465, 0.0465]; long bp [40.63, -4.76, nan]; turnover 0.012
  [N30] ITAIL_ASYM60 = -((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))  -> accepted; Rank IC [0.0477, 0.0211, 0.052]; long bp [15.45, -15.23, 13.93]; turnover 0.03

== Your task (round 4) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N14: Attention shock timing: the recency and persistence of volume spikes reveals retail attention cycles; stocks long past their last attention  | factors: ['ts_argmax(volume, 60)', '-(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60))', '-(ts_mean(where((volume >= ts_max(volume, 20)), returns, 0), 20))']
   - 1 x mutate N23: Volatility feedback and clustering: stocks where range expands on up days rather than down days, and whose idiosyncratic shocks do not clust | factors: ['ts_corr(returns, ((high - low) / delay(close, 1)), 60)', '-(ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 60))', 'ts_corr(delay(returns, 1), ((high - low) / delay(close, 1)), 60)']
   - 1 x crossover N23 x N26: [Volatility feedback and clustering: stocks where range expands on up days rather than down] x [Intraday noise versus net movement: stocks whose intraday range is large relative to their]
   - 1 x crossover N23 x N4: [Volatility feedback and clustering: stocks where range expands on up days rather than down] x [Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market b]
   - 1 x crossover N2 x N26: [Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn ] x [Intraday noise versus net movement: stocks whose intraday range is large relative to their]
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
