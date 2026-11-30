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

== Library: 33 factors in 20 families (family size, representative, stats) ==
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
  [1] SEASONAL_UPBREADTH_REL = delay(ts_sum(where((mkt_breadth > 0.6), (returns - mkt_ret), 0), 20), 230) | Rank IC [0.0341, 0.0303, 0.0223] | long bp [25.54, 28.99, 21.18] | turnover 0.044 | residual IC [0.0075, 0.0119, 0.0085]
  [1] CLOSE_VWAP_TREND = (ts_mean(rank(((close - vwap) / vwap)), 20) - ts_mean(rank(((close - vwap) / vwap)), 120)) | Rank IC [-0.0207, -0.0268, -0.0033] | long bp [12.69, 14.58, -2.39] | turnover 0.077 | residual IC [-0.0076, -0.0063, -0.0055]
  [1] QUIET_YEAR_VWAP_RANK = (rank(ts_rank(vwap, 250)) - rank(ts_mean(where((volume > ts_mean(volume, 60)), ((close - vwap) / vwap), 0), 20))) | Rank IC [0.0141, 0.0391, 0.0001] | long bp [9.82, 28.01, -6.27] | turnover 0.054 | residual IC [0.0066, 0.0078, 0.0155]
  [1] VWAP_YEAR_POS_MINUS_PRESSURE = (rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20))) | Rank IC [0.0149, 0.0415, 0.0066] | long bp [5.18, 20.87, -0.83] | turnover 0.05 | residual IC [0.0034, 0.0017, 0.0132]
  [1] IDIO_MOM_CLOSE_DISCIPLINE = (rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60))) | Rank IC [0.0163, 0.057, 0.011] | long bp [-6.27, 17.93, -1.03] | turnover 0.014 | residual IC [0.0032, 0.0151, 0.0045]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Lagged-market correlation is weakly negative (best |IC| 0.019 in 2019 only, mean 0.008), and the delay-gap and catch-up variants flip. Price delay is not a usable premium among liquid CSI 300 names; close the branch.
  N32 (explore, parent R, round 4): The timing and order of the yearly high and low (whether the low came before the high, and how far the stock has rebound | tried 3, accepted 0, best |IC| 0.0189
      notes: High/low ordering and the volatility-scaled rebound are strong in 2020 (0.048-0.052) but reverse in 2021, like other long-horizon price-level ideas. The year-low age flips in 2020. Timing of extremes is another form of momentum with the same 2021 break.
  N33 (explore, parent R, round 4): How much a stock trades on market sell-off days relative to its own norm shows holder conviction: names that see little  | tried 3, accepted 0, best |IC| 0.0101
      notes: Volume on sell-off days, the sell-off/rally volume ratio and the weak-breadth dollar-volume share all flip, mostly in 2020. Holder conviction measured by stress-day volume has no stable sign.
  N34 (explore, parent R, round 4): Recurring monthly and quarterly flows (window dressing, fund subscription cycles, month-end liquidity) make a stock's re | tried 3, accepted 0, best |IC| 0.0148
      notes: Monthly and quarterly seasonal relative returns are unstable or weak. The quarterly lag (58 days) is positive in every year but its mean is 0.0148, just under the bar. Only the annual 20-day seasonality is strong enough.
  N35 (mutate, parent N29, round 4): Instead of long-horizon price strength, short-to-medium-horizon intraday resilience on market down days (closing well of | tried 3, accepted 0, best |IC| 0.0136
      notes: Close location, low recovery and up-frequency on down-market days all flip (positive in 2020, negative in 2021). Intraday resilience on weak days is a 2020 regime effect, not a stable long signal.
  N36 (mutate, parent N30, round 4): Instead of volume shocks over the long horizon, where volume trades within the daily range (the VWAP's location between  | tried 3, accepted 0, best |IC| 0.0129
      notes: VWAP location in the range flips (+0.047 in 2020, negative in 2019 and 2021). The VWAP location-volume correlation is negative in every year but weak (0.013). Where volume trades inside the range is mostly noise.
  N37 (mutate, parent N16, round 4): Instead of the time-series link between volume and market moves, the stability and asymmetry of a stock's daily cross-se | tried 3, accepted 0, best |IC| 0.0253
      notes: Cross-sectional rank dispersion, rank skew and top/bottom frequency are large in 2020 (up to 0.058) but flip in 2021 or 2019. Cross-sectional return-rank behaviour repeats the momentum/lottery regime split.
  N38 (crossover, parent N16, round 4): Long-horizon strength (52-week-high proximity, idiosyncratic momentum) persists when the stock's trading is synchronised | tried 3, accepted 0, best |IC| 0.0119
      notes: Adding volume-market synchronisation to the 52-week high or to idiosyncratic momentum does not fix the 2021 reversal: all three flip. The sync factor does not condition price strength usefully.
  N39 (crossover, parent N16, round 4): Whether a stock's daily range (volatility) is driven by market-wide moves or by stock-specific events, and how its range | tried 3, accepted 0, best |IC| 0.0082
      notes: Range-market sync, range-volume correlation and the sync change all flip in 2020. Whether volatility is market-driven or stock-driven carries no stable premium.
  N40 (crossover, parent N26, round 4): Annual seasonal relative strength is most reliable for stocks that are also near their 52-week high without a surge in t | tried 3, accepted 0, best |IC| 0.0000
      notes: All three seasonal combinations were rejected as structural copies (similarity 1.00) of SEASONAL_REL_RET20. Any rank-combination or rescaling built around delay(ts_sum(returns - mkt_ret, 20), 230) counts as the same factor, so seasonal ideas need a different core subtree.
  N41 (explore, parent R, round 5): How a stock's overnight gaps resolve during the session (whether gap-ups hold above the prior close and gap-downs get bo | tried 3, accepted 0, best |IC| 0.0053
      notes: Gap-up hold and gap-down fill ratios flip sign (2021 negative for both), and gap-conditioned session follow-through is a structural copy of ROC0. How gaps resolve carries no stable premium among CSI 300 names; close the branch.
  N42 (explore, parent R, round 5): Listing age matters in China A-shares: recently listed index members carry lockup-expiry supply overhangs (1-year and 3- | tried 3, accepted 0, best |IC| 0.0090
      notes: Listing age, lockup windows and young-stock turnover decay are all weak (|IC| < 0.017) and flip. Index members are mostly seasoned, so age effects are too sparse to use; close the branch.
  N43 (explore, parent R, round 5): Price synchronicity (the share of a stock's return variance explained by the market) measures how much firm-specific inf | tried 3, accepted 0, best |IC| 0.0064
      notes: Synchronicity R2 and idiosyncratic variance share flip. The 20-vs-120-day decoupling is negative in every year (0.02) but redundant against Alpha158 and the library. Return-market co-movement level adds nothing stable.
  N44 (explore, parent R, round 5): The one-year volume-weighted cost basis of holders (capital-gains overhang) drives disposition-effect selling. Stocks fa | tried 3, accepted 0, best |IC| 0.0249
      notes: Capital-gains overhang and cost-basis migration are very strong in 2020 (0.05-0.058) but negative in 2021, the same break as other long-horizon price-level signals. The volume-weighted cost basis is another momentum proxy.
  N45 (mutate, parent N29, round 5): Instead of long-horizon strength, short-horizon liquidity provision: one-week relative moves on below-normal volume are  | tried 3, accepted 0, best |IC| 0.0146
      notes: Short-horizon liquidity-provision reversals are weak (quiet reversal 0.0075, loud continuation 0.0146) and the turnover-scaled reversal is redundant with a 2021 flip in residual. One-week reversal is already spanned by Alpha158 ROC/RSV.
  N46 (mutate, parent N30, round 5): Instead of each stock's own volume shocks, market-wide style-divergence days (index return far from the equal-weighted p | tried 3, accepted 0, best |IC| 0.0213
      notes: Style-divergence days (index vs equal-weight gap) give large 2019 IC (0.05-0.06) but produce NaN in 2020 (too few events) and flip in 2021. The large-cap-style tilt is a regime bet, not a stable stock signal.
  N47 (mutate, parent N16, round 5): Instead of the time-series link between volume and the market, persistent end-of-day pricing pressure (closing above the | tried 3, accepted 1, best |IC| 0.0144
      notes: Raw and up-market close-vs-VWAP averages flip in 2021, but the 20-vs-120-day change in close-VWAP rank (CLOSE_VWAP_TREND) is negative in every year and was accepted. Recent end-of-day buying pressure relative to its own norm predicts reversal; the change, not the level, is informative.
  N48 (crossover, parent N24, round 5): Volatility dynamics recur on an annual calendar: last year's same-window range variability marks a recurring event seaso | tried 3, accepted 0, best |IC| 0.0194
      notes: Last year's same-window range variability flips; seasonal volatility ratio is redundant; seasonal range excess is short-only. Annual seasonality of volatility does not transfer the success of seasonal returns.
  N49 (crossover, parent N29, round 5): Year-scale price rank achieved without lottery spikes persists when the stock's volume responds to market-wide moves rat | tried 3, accepted 0, best |IC| 0.0184
      notes: Adding volume-market synchronisation to year-scale price rank does not fix the 2021 break (two flips), and the triple combination is redundant. Synchronisation does not condition long-horizon strength.
  N50 (crossover, parent N16, round 5): Annual flow calendars repeat through how a stock trades relative to the market: last year's same-window market-synchroni | tried 3, accepted 1, best |IC| 0.0135
      notes: Last year's same-window relative return on strong-breadth days (SEASONAL_UPBREADTH_REL) was accepted with positive IC, long bp and residual in all three years, the cleanest factor so far. Seasonal volume sync flips and big-day seasonal is weak. Seasonal returns conditioned on broad market participat
  N51 (explore, parent R, round 6): Returns earned overnight and returns earned during the session come from different clienteles (overnight: institutional  | tried 3, accepted 0, best |IC| 0.0165
  N52 (explore, parent R, round 6): Price impact per unit of traded value (Amihud illiquidity) and its change measure how fragile a stock's price is; a dete | tried 3, accepted 0, best |IC| 0.0153
  N53 (explore, parent R, round 6): Co-skewness: stocks whose relative return rises when the market makes large moves in either direction act as convexity ( | tried 3, accepted 0, best |IC| 0.0074
  N54 (explore, parent R, round 6): Whether a stock's market-relative gains were made on heavy or light trading reveals who drove them: gains concentrated o | tried 3, accepted 0, best |IC| 0.0251
  N55 (mutate, parent N29, round 6): Instead of long-horizon price strength, how strongly trading activity responds to the stock's own idiosyncratic price mo | tried 3, accepted 0, best |IC| 0.0169
  N56 (mutate, parent N30, round 6): Instead of long-horizon volume shocks, the participation of a stock in broad market rallies at a one-to-three-month scal | tried 3, accepted 0, best |IC| 0.0182
  N57 (mutate, parent N16, round 6): Instead of volume co-moving with market moves, a stock's return sensitivity to the benchmark index versus the equal-weig | tried 3, accepted 0, best |IC| 0.0260
  N58 (crossover, parent N30, round 6): End-of-day buying pressure that occurs on quiet, below-normal-volume days reflects patient accumulation (gradual underre | tried 3, accepted 1, best |IC| 0.0100
  N59 (crossover, parent N29, round 6): Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than | tried 3, accepted 2, best |IC| 0.0158
  N60 (crossover, parent N16, round 6): Annual flow calendars (dividend, earnings, index rebalancing) repeat through how a stock trades in market-wide risk-on e | tried 3, accepted 0, best |IC| 0.0134

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((high - low) + 1e-12)
  ((open / delay(close, 1)) - 1)
  (close / ts_max(high, 250))
  (open / delay(close, 1))
  log((high / low))
  log((volume + 1))

== Ledger: 180 candidates: unstable 111, weak 22, redundant 19, accepted 13, short_only 9, unoriginal 5, too_complex 1 ==

== Previous round (6) ==
  [N51] OVERNIGHT_SUM120 = ts_sum(((open - delay(close, 1)) / delay(close, 1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0101, 0.0157, -0.0128]
  [N51] TUG_OF_WAR60 = (rank(ts_sum(((open - delay(close, 1)) / delay(close, 1)), 60)) - rank(ts_sum(((close - open) / open), 60)))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N51] OVERNIGHT_RANK_PERSIST120 = ts_mean(rank(((open - delay(close, 1)) / delay(close, 1))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0232, 0.0285, -0.0022]
  [N52] AMIHUD_TREND20_240 = -((ts_mean((abs(returns) / (dollar_volume + 1)), 20) / (ts_mean((abs(returns) / (dollar_volume + 1)), 240) + 1e-15)))  -> short_only (top-quintile excess {'y2019': -3.53, 'y2020': -11.21, 'y2021': 11.07} bp/day: no long-side signal); Rank IC [-0.0167, -0.0061, -0.0231]; long bp [-3.53, -11.21, 11.07]; turnover 0.013
  [N52] AMIHUD_RANK120 = rank(ts_mean((abs(returns) / (dollar_volume + 1)), 120))  -> redundant (residual IC [-0.0018, -0.0009, -0.0053] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.035, -0.0314, -0.0014]; long bp [9.69, 11.66, -2.3]; turnover 0.0
  [N52] IMPACT_ASYM60 = (rank((ts_sum(where((returns < 0), -(returns), 0), 60) / (ts_sum(where((returns < 0), dollar_volume, 0), 60) + 1))) - rank((ts_sum(where((returns > 0), returns, 0), 60) / (ts_sum(where((returns > 0), dollar_volume, 0), 60) + 1))))  -> too_complex (size 42 / depth 8)
  [N53] COSKEW_REL120 = ts_corr((returns - mkt_ret), abs(mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0373, -0.0323, -0.0038]
  [N53] COSKEW_IDX120 = ts_corr((returns - index_ret), abs(index_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0282, -0.0406, -0.0036]
  [N53] BIGMOVE_REL_SHARE250 = (ts_sum(where((abs(mkt_ret) > 0.015), (returns - mkt_ret), 0), 250) - ts_sum(where((abs(mkt_ret) < 0.005), (returns - mkt_ret), 0), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0313, -0.0311, 0.0221]
  [N54] DV_WEIGHTED_REL_DRIFT120 = ((ts_sum(((returns - mkt_ret) * dollar_volume), 120) / (ts_sum(dollar_volume, 120) + 1)) - ts_mean((returns - mkt_ret), 120))  -> redundant (residual IC [-0.004, 0.0012, -0.0128] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0403, -0.0282, -0.0298]; long bp [0.91, -4.66, 12.19]; turnover 0.011
  [N54] DV_WEIGHTED_REL_DRIFT60 = ((ts_sum(((returns - mkt_ret) * volume), 60) / (ts_sum(volume, 60) + 1)) - ts_median((returns - mkt_ret), 60))  -> short_only (top-quintile excess {'y2019': 5.74, 'y2020': -11.12, 'y2021': 4.73} bp/day: no long-side signal); Rank IC [-0.0375, -0.0167, -0.0212]; long bp [5.74, -11.12, 4.73]; turnover 0.024
  [N54] HEAVY_DAY_UP_SHARE120 = (ts_sum(where((returns > mkt_ret), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0122, 0.0396, -0.0143]
  [N55] DV_IDIOMOVE_CORR60 = -(ts_corr(dollar_volume, abs((returns - mkt_ret)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0037, -0.0059, 0.0099]
  [N55] DV_UPDOWN_ELASTIC60 = (ts_corr(dollar_volume, where((returns < mkt_ret), (mkt_ret - returns), 0), 60) - ts_corr(dollar_volume, where((returns > mkt_ret), (returns - mkt_ret), 0), 60))  -> short_only (top-quintile excess {'y2019': 0.02, 'y2020': -11.8, 'y2021': -6.35} bp/day: no long-side signal); Rank IC [0.0319, 0.0083, 0.0106]; long bp [0.02, -11.8, -6.35]; turnover 0.026
  [N55] ATTENTION_ELASTIC_CHANGE = (ts_corr(dollar_volume, abs((returns - mkt_ret)), 120) - ts_corr(dollar_volume, abs((returns - mkt_ret)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0131, -0.0098, -0.0022]
  [N56] NARROW_DAY_REL60 = (ts_sum(where((mkt_breadth < 0.4), (returns - mkt_ret), 0), 60) / (ts_sum((mkt_breadth < 0.4), 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0389, 0.0009, -0.0166]
  [N56] BREADTH_REL_GAP120 = (rank(ts_sum(where((mkt_breadth < 0.4), (returns - mkt_ret), 0), 120)) - rank(ts_sum(where((mkt_breadth > 0.6), (returns - mkt_ret), 0), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0367, -0.0097, 0.0026]
  [N56] BREADTH_SENSITIVITY60 = -((ts_cov((returns - mkt_ret), mkt_breadth, 60) / ((ts_std(mkt_breadth, 60) * ts_std(mkt_breadth, 60)) + 1e-06)))  -> weak (mean |Rank IC| 0.0137 < 0.015); Rank IC [-0.0248, -0.0092, -0.0072]
  [N57] INDEX_VS_POOL_BETA_CHG = ((ts_cov(returns, index_ret, 60) / ((ts_std(index_ret, 60) * ts_std(index_ret, 60)) + 1e-08)) - (ts_cov(returns, index_ret, 250) / ((ts_std(index_ret, 250) * ts_std(index_ret, 250)) + 1e-08)))  -> weak (mean |Rank IC| 0.0097 < 0.015); Rank IC [0.0081, 0.0081, 0.0129]
  [N57] INDEX_POOL_CORR_GAP120 = (ts_corr(returns, index_ret, 120) - ts_corr(returns, mkt_ret, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0444, 0.0506, -0.0171]
  [N57] DOWN_BETA_GAP250 = (ts_corr(where((mkt_ret < 0), returns, 0), where((mkt_ret < 0), mkt_ret, 0), 250) - ts_corr(where((mkt_ret > 0), returns, 0), where((mkt_ret > 0), mkt_ret, 0), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0336, 0.0001, -0.0172]
  [N58] QUIET_CLOSE_PRESSURE60 = (ts_sum(where((volume < ts_mean(volume, 120)), ((close - vwap) / vwap), 0), 60) - ts_sum(where((volume > ts_mean(volume, 120)), ((close - vwap) / vwap), 0), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0019, -0.0035, 0.0192]
  [N58] HEAVY_DAY_CLOSE_FADE120 = -((ts_sum(where((volume > (1.5 * ts_mean(volume, 120))), rank(((close - vwap) / vwap)), 0), 120) / (ts_sum((volume > (1.5 * ts_mean(volume, 120))), 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.009, -0.0151, 0.018]
  [N58] QUIET_YEAR_VWAP_RANK = (rank(ts_rank(vwap, 250)) - rank(ts_mean(where((volume > ts_mean(volume, 60)), ((close - vwap) / vwap), 0), 20)))  -> accepted; Rank IC [0.0141, 0.0391, 0.0001]; long bp [9.82, 28.01, -6.27]; turnover 0.054; residual IC [0.0066, 0.0078, 0.0155]
  [N59] VWAP_MOM_NO_MARKUP = (rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0031, 0.0326, 0.018]
  [N59] IDIO_MOM_CLOSE_DISCIPLINE = (rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))  -> accepted; Rank IC [0.0163, 0.057, 0.011]; long bp [-6.27, 17.93, -1.03]; turnover 0.014; residual IC [0.0032, 0.0151, 0.0045]
  [N59] VWAP_YEAR_POS_MINUS_PRESSURE = (rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))  -> accepted; Rank IC [0.0149, 0.0415, 0.0066]; long bp [5.18, 20.87, -0.83]; turnover 0.05; residual IC [0.0034, 0.0017, 0.0132]
  [N60] SEASONAL_UPBREADTH_VOLSHARE = (delay(ts_sum(where((mkt_breadth > 0.6), dollar_volume, 0), 20), 230) / (delay(ts_sum(dollar_volume, 20), 230) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0269, -0.002, -0.0007]
  [N60] SEASONAL_UPBREADTH_RANKRET = delay(ts_mean(where((mkt_breadth > 0.6), rank(returns), 0.5), 20), 230)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0174, 0.0313, -0.0087]
  [N60] SEASONAL_BREADTH_CORR = delay(ts_corr((returns - mkt_ret), mkt_breadth, 20), 230)  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC [0.0272, 0.0119, 0.0011]

== Your task (round 7) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x mutate N30: Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, no recent attention peak) reflects gradual underrea | factors: ['(rank((close / ts_max(high, 250))) - rank(ts_sum((volume > (2 * ts_mean(volume, 120))), 120)))', 'ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 180)', '(rank((close / ts_max(high, 250))) * rank(ts_argmax(volume, 120)))']
   - 1 x crossover N29 x N16: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [Whether a stock's trading activity is synchronised with market-wide moves or driven by sto]
   - 1 x crossover N30 x N24: [Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, n] x [The dynamics of volatility (its own variability, persistence and trend over 60-120 days) r]
   - 1 x crossover N29 x N47: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [Instead of the time-series link between volume and the market, persistent end-of-day prici]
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
