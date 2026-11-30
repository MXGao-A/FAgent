You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 300, rebalance every 5 days, replacing up to 10 names,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
- Target: return from the OPEN of day t+1 to the close of day t+5 (5 trading days held), from factors known at the close of day t.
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

== Library: 28 factors in 15 families (family size, representative, stats) ==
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
  [1] VOL_ABSMKT_CORR60 = ts_corr(log((volume + 1)), abs(mkt_ret), 60) | Rank IC [0.0355, 0.0068, 0.0271] | long bp [9.76, -11.38, 2.26] | turnover 0.02 | residual IC [0.005, 0.0093, 0.0177]
  [1] QUIET_HIGH52 = (rank((close / ts_max(high, 250))) - rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1)))) | Rank IC [0.0165, 0.0302, 0.0132] | long bp [-0.53, 13.38, 2.65] | turnover 0.016 | residual IC [0.0121, 0.0059, 0.0092]
  [1] FAILED_LIMITUP60 = ts_sum(((((high / delay(close, 1)) - 1) > 0.095) * (1 - limit_up)), 60) | Rank IC [-0.0147, -0.0119, -0.0245] | long bp [nan, nan, nan] | turnover 0.014 | residual IC [-0.0042, -0.0087, -0.0054]
  [1] SPIKE_DAY_RET60 = ts_sum(where((volume > (2 * ts_mean(volume, 120))), (returns - mkt_ret), 0), 60) | Rank IC [-0.0317, -0.037, -0.0212] | long bp [10.73, 0.6, 9.01] | turnover 0.02 | residual IC [-0.0008, -0.0139, -0.0018]
  [1] RANGE_VOLVOL60 = (ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-12)) | Rank IC [-0.0548, -0.0632, -0.0006] | long bp [15.75, 54.34, -4.52] | turnover 0.013 | residual IC [-0.0256, -0.0133, -0.005]
  [1] HIGH52_NO_SPIKE = (rank((close / ts_max(high, 250))) - rank(ts_sum((volume > (2 * ts_mean(volume, 120))), 120))) | Rank IC [0.024, 0.0536, 0.0009] | long bp [9.71, 43.71, -14.39] | turnover 0.008 | residual IC [0.0041, 0.0181, 0.0069]
  [1] STEADY_YEAR_RANK = (rank(ts_rank(close, 250)) - rank(ts_max(returns, 60))) | Rank IC [0.007, 0.0416, 0.0078] | long bp [-13.77, 18.44, 0.0] | turnover 0.023 | residual IC [0.004, 0.0002, 0.0166]
  [1] SEASONAL_REL_RET20 = delay(ts_sum((returns - mkt_ret), 20), 230) | Rank IC [0.0169, 0.0287, 0.0167] | long bp [12.98, 30.46, 17.31] | turnover 0.062 | residual IC [0.0116, 0.0066, 0.0007]

== Hypothesis tree (most recent 40 nodes) ==
  N1 (explore, parent R, round 1): Price-limit events (limit-up / limit-down hits) are discrete attention and order-imbalance shocks whose aftermath is not | tried 3, accepted 0, best |IC| 0.0130
      notes: Limit-up counts and recency were the most sign-stable signals (negative in all three years) but too weak (|IC| 0.011-0.013); limit-down counts are noise. Limit events may work better as interactions such as a failed limit attempt or a limit with a volume spike than as raw counts.
  N2 (explore, parent R, round 1): Stocks' systematic exposure to the market (beta, downside beta) and their risk-adjusted relative strength versus the ben | tried 3, accepted 0, best |IC| 0.0132
      notes: Beta, downside beta and information ratio all flip sign in 2021 (Y3). Plain market exposure is a regime bet, not a stable cross-sectional premium, so later market-relative ideas should be conditional, for example on down-market days, rather than full-sample exposures.
  N3 (explore, parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their ac | tried 3, accepted 0, best |IC| 0.0147
      notes: Intraday momentum is negative in all three years but weak (0.0147). Overnight momentum and the gap tug-of-war flip sign. The intraday-reversal side is the only usable part, and it probably needs market conditioning or event conditioning.
  N4 (explore, parent R, round 1): Liquidity level and liquidity trend (Amihud price impact, traded value relative to its own yearly norm) carry an illiqui | tried 3, accepted 0, best |IC| 0.0163
      notes: Amihud, liquidity trend and size-like liquidity level all flip in one year (size flips in 2021). Liquidity level is a regime-dependent size proxy. The time-series structure of volume (persistence, burstiness) has not been tested yet.
  N5 (explore, parent R, round 1): Long-horizon price information (12-1 momentum, 52-week-high proximity, yearly price rank) operates on time scales beyond | tried 3, accepted 0, best |IC| 0.0318
      notes: Best raw magnitude (12-1 momentum 0.03-0.07 in 2019-2020) but every factor reverses in 2021, the year the crowded large-cap trend unwound. Long-horizon price level alone is regime-bound, so the next step is an event-driven drift mechanism, or crowding conditioning via liquidity.
  N6 (explore, parent R, round 1): Lottery-like return distributions (extreme maximum daily return, positive skewness, co-skewness with the market) are ove | tried 3, accepted 0, best |IC| 0.0083
      notes: Lottery measures are weak or unstable. Skewness is consistently negative but only about 0.008, and max return flips. Among CSI 300 large caps, lottery demand is too small an effect.
  N7 (explore, parent R, round 1): Returns realised on high-volume days versus low-volume days, and the gain relative to the volume-weighted cost basis, se | tried 3, accepted 0, best |IC| 0.0173
      notes: High-volume-day return sum is negative in all years (mean 0.021) with positive 2019 long bp, but its residual IC is about 0, so Alpha158 volume/return features already span it at 20 days. Low-volume returns and CGO are unstable. Use longer windows or market-adjusted returns to escape the span.
  N8 (explore, parent R, round 1): Persistent intraday microstructure (close relative to VWAP, upper and lower shadows averaged over weeks) reveals late-se | tried 3, accepted 0, best |IC| 0.0130
      notes: Close-vs-VWAP over 20 days is negative in every year but weak (0.013). Shadows are unstable. A persistent close above VWAP signals mild reversal, so it may help as an ingredient but not on its own.
  N9 (explore, parent R, round 1): Volatility regimes (short versus long realised volatility, idiosyncratic volatility, downside share of volatility) predi | tried 3, accepted 0, best |IC| 0.0110
      notes: The short/long volatility ratio is negative in every year but weak (0.011). Idiosyncratic volatility and downside share flip. Volatility level is regime-dependent, and volatility structure (autocorrelation, range vs close-to-close) is untested.
  N10 (explore, parent R, round 1): Trend quality (how smooth and consistent a price path is) predicts continuation better than raw return magnitude. | tried 3, accepted 0, best |IC| 0.0126
      notes: Trend R2, efficiency and beat-market fraction swing strongly with the 2020 momentum regime and flip in 2021. Trend smoothness behaves like momentum and has the same year-3 instability.
  N11 (explore, parent R, round 2): The serial-correlation structure of a stock's returns (short-lag autocorrelation, variance ratio, gap-vs-session reversa | tried 3, accepted 0, best |IC| 0.0058
      notes: All three serial-correlation measures (return autocorrelation, variance ratio, gap-session correlation) flip sign and stay below |IC| 0.025. Return-path autocorrelation carries no stable cross-sectional premium in CSI 300, so drop this branch.
  N12 (explore, parent R, round 2): Discrete trading-activity shocks (days with volume far above the stock's half-year norm, and how recently the peak-volum | tried 3, accepted 1, best |IC| 0.0064
      notes: Volume-spike counts and peak recency are strongly negative on their own (|IC| 0.02-0.05) but sit inside the Alpha158 volume span (residual about 0). Only the market-adjusted spike-day return was accepted. Spikes add information only when tied to what happened on the spike day.
  N13 (explore, parent R, round 2): Failed price-limit attempts and large gaps are order-imbalance events: a stock that touches the limit-up band intraday b | tried 3, accepted 1, best |IC| 0.0064
      notes: The failed limit-up count is negative in every year and was accepted with a small but stable residual. Plain large-gap counts and crash-recovery counts flip in 2021. The useful part is the failed or locked limit event itself, not gap size.
  N14 (explore, parent R, round 2): The ratio of intraday range-based volatility to close-to-close volatility, plus the share of the daily range captured by | tried 3, accepted 0, best |IC| 0.0151
      notes: Range versus close-to-close volatility and body share flip. VWAP-deviation volatility is consistently negative but short-only (it penalises losers and does not pick winners). Intraday-shape dispersion is a risk/short signal, not a long one.
  N15 (mutate, parent N5, round 2): Instead of the long-horizon price level, drift after discrete news-like events (large overnight gaps, ideally with heavy | tried 3, accepted 0, best |IC| 0.0139
      notes: Gap-event drift and gap-session returns flip. Event idiosyncratic return over 20-120 days is negative but weak (0.014). Overnight gaps among large caps are not reliable news events, so continuation after news is not visible here.
  N16 (mutate, parent N7, round 2): Whether a stock's trading activity is synchronised with market-wide moves or driven by stock-specific events shows the t | tried 3, accepted 1, best |IC| 0.0162
      notes: The correlation of volume with |mkt_ret| was accepted, with a residual that grows into 2021. Volume-breadth correlation is strong but redundant, and the idiosyncratic shock sign is short-only. Market-synchronised activity is a real dimension, and attention measured relative to the market is worth mo
  N17 (mutate, parent N4, round 2): The time-series structure of trading volume (persistence, burstiness, trend steepness relative to its noise) separates s | tried 3, accepted 0, best |IC| 0.0204
      notes: Volume autocorrelation is strongly negative in 2019-2020 but redundant and near zero in 2021. Volume skew flips, and the volume trend t-stat is weak. The time-series shape of volume is largely spanned by Alpha158 volume ratios.
  N18 (crossover, parent N5, round 2): Long-horizon winners underreact to information only while they are not crowded: long-term strength combined with flat or | tried 3, accepted 1, best |IC| 0.0101
      notes: QUIET_HIGH52 (52-week-high proximity minus the dollar-volume trend) was accepted with positive residual in all years. The quiet 12-1 momentum product and the momentum-per-impact variant flip. Price-level anchoring with a crowding penalty is more stable than return momentum.
  N19 (crossover, parent N3, round 2): How a stock's overnight and intraday returns relate to the market separates investor clienteles: overnight demand that h | tried 3, accepted 0, best |IC| 0.0227
      notes: The correlation of intraday return with the index is positive in every year but short-only. Overnight return on down-market days is negative but weak, and intraday relative return on weak-breadth days flips in 2020. Clientele splits by market state give weak long-side signals.
  N20 (crossover, parent N7, round 2): Volume-conditioned returns become more informative once they are market-adjusted and measured over longer windows: heavy | tried 3, accepted 0, best |IC| 0.0219
      notes: Accumulation on weak-market days over 120 days has good long bp in all years but is redundant, and its residual flips in 2021. The plain high-volume idiosyncratic sum flips. Longer market-adjusted volume conditioning works on its own but needs a component outside the Alpha158 span.
  N21 (explore, parent R, round 3): How a stock behaves relative to the pool on large market-down days versus large market-up days, normalised by the number | tried 3, accepted 0, best |IC| 0.0179
      notes: Crash-day and rally-day relative returns over 120 days, and their asymmetry, were all sizeable in 2019-2020 (|IC| 0.02-0.04) but flipped in 2021. Unconditional stress-day relative performance is a regime/beta bet like N2; drop it unless it is tied to volume or intraday shape.
  N22 (explore, parent R, round 3): Where the opening auction prices the stock relative to the day's volume-weighted price, and whether the session runs up  | tried 3, accepted 0, best |IC| 0.0112
      notes: Open-vs-VWAP on down-market days had good long bp in every year but its residual flipped in 2021. Plain open-VWAP deviation and the open excursion balance flipped. Auction pricing helps only when conditioned on market state, and even then it is mostly spanned.
  N23 (explore, parent R, round 3): Asymmetry between the upper and lower tails of a stock's 120-day idiosyncratic return distribution, measured with robust | tried 3, accepted 0, best |IC| 0.0098
      notes: Quantile-based tail asymmetry flips in both raw and idiosyncratic form. The median-mean gap is sign-stable but redundant (residual about 0). Return-distribution shape keeps failing in CSI 300; close the branch.
  N24 (explore, parent R, round 3): The dynamics of volatility (its own variability, persistence and trend over 60-120 days) rather than its level separate  | tried 3, accepted 1, best |IC| 0.0146
      notes: RANGE_VOLVOL60 (variability of the daily range) was accepted with a strong 2019-2020 residual that fades in 2021. Range persistence is strong but redundant, and the range trend is weak. Volatility-of-volatility is the usable part.
  N25 (mutate, parent N16, round 3): Instead of the time-series synchronisation of volume with the market, a stock's cross-sectional share of the pool's trad | tried 3, accepted 0, best |IC| 0.0203
      notes: The cross-sectional dollar-volume share is negative but either short-only (share change) or redundant (rank std). The share-return correlation flips. Cross-sectional attention adds little beyond the Alpha158 volume ratios.
  N26 (mutate, parent N18, round 3): Instead of long-horizon trend strength, recurring annual flows (earnings season, dividend and index-rebalance calendars) | tried 3, accepted 1, best |IC| 0.0104
      notes: Last year's same-window relative return over 20 days (SEASONAL_REL_RET20) was accepted with positive long bp in all years, but its residual is near 0 in 2021. The 10-day version and seasonal volume are weak or unstable. Annual seasonality works only at a 20-day width.
  N27 (mutate, parent N13, round 3): Instead of limit and gap events, where the stock closes inside its daily range on heavy-volume days, and how often it cl | tried 3, accepted 0, best |IC| 0.0146
      notes: Close location on heavy-volume days is weak (0.0146) and close-at-extreme counts flip. Close-in-range measures are mostly noise unless conditioned more sharply.
  N28 (crossover, parent N13, round 3): Price-limit and breakout events are informative mainly through the volume that accompanies them: breakouts that fail on  | tried 3, accepted 0, best |IC| 0.0085
      notes: Volume-confirmed failed breakouts are negative in every year but fully redundant with FAILED_LIMITUP60 and the spike factors. Quiet limit-ups and limit-up share of spikes are weak or unstable. The event-volume interaction adds no new information.
  N29 (crossover, parent N18, round 3): Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists wh | tried 3, accepted 1, best |IC| 0.0315
      notes: STEADY_YEAR_RANK was accepted, with its residual concentrated in 2021. The calm 52-week high was redundant, and quiet idiosyncratic momentum has strong IC but is short-only. Long-horizon strength with a lottery penalty works, but the long side is fragile.
  N30 (crossover, parent N18, round 3): Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, no recent attention peak) refle | tried 3, accepted 1, best |IC| 0.0215
      notes: HIGH52_NO_SPIKE was accepted (residual positive in every year, strongest in 2020). Quiet-day drift flips in 2021, and the spike-recency product flips. Spike-count penalties on price level work; drift sums do not.
  N31 (explore, parent R, round 4): Stocks whose returns respond to market moves with a one-day lag (price delay) absorb market-wide information slowly; aft | tried 3, accepted 0, best |IC| 0.0119
  N32 (explore, parent R, round 4): The timing and order of the yearly high and low (whether the low came before the high, and how far the stock has rebound | tried 3, accepted 0, best |IC| 0.0189
  N33 (explore, parent R, round 4): How much a stock trades on market sell-off days relative to its own norm shows holder conviction: names that see little  | tried 3, accepted 0, best |IC| 0.0101
  N34 (explore, parent R, round 4): Recurring monthly and quarterly flows (window dressing, fund subscription cycles, month-end liquidity) make a stock's re | tried 3, accepted 0, best |IC| 0.0148
  N35 (mutate, parent N29, round 4): Instead of long-horizon price strength, short-to-medium-horizon intraday resilience on market down days (closing well of | tried 3, accepted 0, best |IC| 0.0136
  N36 (mutate, parent N30, round 4): Instead of volume shocks over the long horizon, where volume trades within the daily range (the VWAP's location between  | tried 3, accepted 0, best |IC| 0.0129
  N37 (mutate, parent N16, round 4): Instead of the time-series link between volume and market moves, the stability and asymmetry of a stock's daily cross-se | tried 3, accepted 0, best |IC| 0.0253
  N38 (crossover, parent N16, round 4): Long-horizon strength (52-week-high proximity, idiosyncratic momentum) persists when the stock's trading is synchronised | tried 3, accepted 0, best |IC| 0.0119
  N39 (crossover, parent N16, round 4): Whether a stock's daily range (volatility) is driven by market-wide moves or by stock-specific events, and how its range | tried 3, accepted 0, best |IC| 0.0082
  N40 (crossover, parent N26, round 4): Annual seasonal relative strength is most reliable for stocks that are also near their 52-week high without a surge in t | tried 3, accepted 0, best |IC| 0.0000

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  (close / ts_max(high, 250))
  log((high / low))
  log((volume + 1))

== Ledger: 120 candidates: unstable 75, weak 16, redundant 13, accepted 8, short_only 5, unoriginal 3 ==

== Previous round (4) ==
  [N31] MKT_LAG_CORR60 = ts_corr(returns, delay(mkt_ret, 1), 60)  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [-0.0194, -0.0045, -0.0013]
  [N31] DELAY_GAP120 = (ts_corr(returns, delay(mkt_ret, 1), 120) - ts_corr(returns, mkt_ret, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0325, 0.0072, -0.0104]
  [N31] MKT_CATCHUP3 = (ts_sum(mkt_ret, 3) * ts_corr(returns, delay(mkt_ret, 1), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0039, 0.0092, -0.0048]
  [N32] HIGH_LOW_ORDER250 = (ts_argmax(close, 250) - ts_argmin(close, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.016, 0.0476, -0.0069]
  [N32] YEAR_LOW_AGE250 = ts_argmin(low, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0094, -0.0291, 0.0027]
  [N32] REBOUND_VOLUNITS250 = (log((close / ts_min(low, 250))) / (ts_std(returns, 250) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0046, 0.0517, -0.0197]
  [N33] SELLOFF_VOL_EXCESS120 = (ts_sum(where((mkt_ret < -0.01), (log((volume + 1)) - ts_mean(log((volume + 1)), 60)), 0), 120) / (ts_sum((mkt_ret < -0.01), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0035, -0.028, -0.0059]
  [N33] SELLOFF_RALLY_VOL_RATIO120 = log(((ts_sum(where((mkt_ret < -0.01), volume, 0), 120) + 1) / (ts_sum(where((mkt_ret > 0.01), volume, 0), 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0057, -0.0267, 0.0089]
  [N33] WEAK_BREADTH_DV_SHARE60 = (ts_sum(where((mkt_breadth < 0.3), dollar_volume, 0), 60) / (ts_sum(dollar_volume, 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0156, -0.017, 0.0088]
  [N34] MONTH_SEASON_REL5 = delay(ts_sum((returns - mkt_ret), 5), 16)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.024, 0.0115, -0.0083]
  [N34] QUARTER_SEASON_REL5 = delay(ts_sum((returns - mkt_ret), 5), 58)  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC [0.0156, 0.0008, 0.0279]
  [N34] SEASON_AVG3_REL5 = ((delay(ts_sum((returns - mkt_ret), 5), 16) + delay(ts_sum((returns - mkt_ret), 5), 37)) + delay(ts_sum((returns - mkt_ret), 5), 58))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0115, 0.0257, -0.0083]
  [N35] DOWNMKT_CLOSE_LOC60 = (ts_sum(where((mkt_ret < 0), ((close - low) / ((high - low) + 1e-12)), 0), 60) / (ts_sum((mkt_ret < 0), 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.0254, -0.0237]
  [N35] DOWNMKT_LOW_RECOVERY60 = (ts_mean(where((mkt_ret < -0.005), log((close / low)), 0), 60) / (ts_mean(log((high / low)), 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0207, 0.0092, -0.0293]
  [N35] WEAK_BREADTH_UP_FREQ120 = (ts_sum(where((mkt_breadth < 0.3), (returns > 0), 0), 120) / (ts_sum((mkt_breadth < 0.3), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0018, 0.0395, -0.024]
  [N36] VWAP_LOC120 = ts_mean(((vwap - low) / ((high - low) + 1e-12)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0176, 0.0466, -0.0087]
  [N36] VWAP_LOC_VOL_CORR60 = ts_corr(((vwap - low) / ((high - low) + 1e-12)), log((volume + 1)), 60)  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [-0.0112, -0.02, -0.0074]
  [N36] VWAP_LOC_UPDOWN_ASYM120 = (ts_mean(where((returns > 0), ((vwap - low) / ((high - low) + 1e-12)), 0), 120) - ts_mean(where((returns < 0), ((high - vwap) / ((high - low) + 1e-12)), 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0127, 0.0527, -0.0061]
  [N37] TOP_BOTTOM_FREQ60 = (ts_mean((rank(returns) > 0.8), 60) - ts_mean((rank(returns) < 0.2), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0003, 0.0391, -0.0352]
  [N37] RANK_DISPERSION120 = ts_std(rank(returns), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0157, 0.0339, -0.0266]
  [N37] RANK_SKEW120 = ts_skew(rank(returns), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0212, -0.0576, 0.0029]
  [N38] SYNC_HIGH52 = (rank((close / ts_max(high, 250))) + rank(ts_corr(log((volume + 1)), abs(mkt_ret), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0209, 0.0242, -0.0095]
  [N38] IDIO_ATTN_HIGH52 = (rank((close / ts_max(high, 250))) - rank(ts_corr(log((volume + 1)), abs((returns - mkt_ret)), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0019, 0.0322, -0.0004]
  [N38] SYNC_IDIO_MOM120 = (rank(ts_sum((returns - mkt_ret), 120)) * rank(ts_corr(log((volume + 1)), abs(mkt_ret), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0124, 0.0097, -0.0075]
  [N39] RANGE_MKT_SYNC120 = ts_corr(log((high / low)), abs(index_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0157, -0.0111, 0.0064]
  [N39] RANGE_VOL_CORR120 = ts_corr(log((high / low)), log((volume + 1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0022, -0.0323, 0.0056]
  [N39] RANGE_SYNC_CHG = (ts_corr(log((high / low)), abs(mkt_ret), 20) - ts_corr(log((high / low)), abs(mkt_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0155, -0.0195, 0.0179]
  [N40] SEASONAL_QUIET = (rank(delay(ts_sum((returns - mkt_ret), 20), 230)) - rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1))))  -> unoriginal (structural similarity 1.00 with SEASONAL_REL_RET20)
  [N40] SEASONAL_HIGH52 = (rank(delay(ts_sum((returns - mkt_ret), 20), 230)) + rank((close / ts_max(high, 250))))  -> unoriginal (structural similarity 1.00 with SEASONAL_REL_RET20)
  [N40] SEASONAL_REL_TSTAT = (delay(ts_sum((returns - mkt_ret), 20), 230) / (ts_std((returns - mkt_ret), 240) + 1e-06))  -> unoriginal (structural similarity 1.00 with SEASONAL_REL_RET20)

== Your task (round 5) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x mutate N30: Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, no recent attention peak) reflects gradual underrea | factors: ['(rank((close / ts_max(high, 250))) - rank(ts_sum((volume > (2 * ts_mean(volume, 120))), 120)))', 'ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 180)', '(rank((close / ts_max(high, 250))) * rank(ts_argmax(volume, 120)))']
   - 1 x mutate N16: Whether a stock's trading activity is synchronised with market-wide moves or driven by stock-specific events shows the type of flow: idiosyn | factors: ['ts_corr(log((volume + 1)), abs(mkt_ret), 60)', 'ts_corr(log((volume + 1)), mkt_breadth, 60)', 'ts_sum(where((abs((returns - mkt_ret)) > (2 * ts_std((returns - mkt_ret), 60))), sign((returns - mkt_ret)), 0), 20)']
   - 1 x crossover N24 x N26: [The dynamics of volatility (its own variability, persistence and trend over 60-120 days) r] x [Instead of long-horizon trend strength, recurring annual flows (earnings season, dividend ]
   - 1 x crossover N29 x N16: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [Whether a stock's trading activity is synchronised with market-wide moves or driven by sto]
   - 1 x crossover N16 x N26: [Whether a stock's trading activity is synchronised with market-wide moves or driven by sto] x [Instead of long-horizon trend strength, recurring annual flows (earnings season, dividend ]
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
