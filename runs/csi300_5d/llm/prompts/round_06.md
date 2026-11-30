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

== Library: 30 factors in 17 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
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
  N42 (explore, parent R, round 5): Listing age matters in China A-shares: recently listed index members carry lockup-expiry supply overhangs (1-year and 3- | tried 3, accepted 0, best |IC| 0.0090
  N43 (explore, parent R, round 5): Price synchronicity (the share of a stock's return variance explained by the market) measures how much firm-specific inf | tried 3, accepted 0, best |IC| 0.0064
  N44 (explore, parent R, round 5): The one-year volume-weighted cost basis of holders (capital-gains overhang) drives disposition-effect selling. Stocks fa | tried 3, accepted 0, best |IC| 0.0249
  N45 (mutate, parent N29, round 5): Instead of long-horizon strength, short-horizon liquidity provision: one-week relative moves on below-normal volume are  | tried 3, accepted 0, best |IC| 0.0146
  N46 (mutate, parent N30, round 5): Instead of each stock's own volume shocks, market-wide style-divergence days (index return far from the equal-weighted p | tried 3, accepted 0, best |IC| 0.0213
  N47 (mutate, parent N16, round 5): Instead of the time-series link between volume and the market, persistent end-of-day pricing pressure (closing above the | tried 3, accepted 1, best |IC| 0.0144
  N48 (crossover, parent N24, round 5): Volatility dynamics recur on an annual calendar: last year's same-window range variability marks a recurring event seaso | tried 3, accepted 0, best |IC| 0.0194
  N49 (crossover, parent N29, round 5): Year-scale price rank achieved without lottery spikes persists when the stock's volume responds to market-wide moves rat | tried 3, accepted 0, best |IC| 0.0184
  N50 (crossover, parent N16, round 5): Annual flow calendars repeat through how a stock trades relative to the market: last year's same-window market-synchroni | tried 3, accepted 1, best |IC| 0.0135

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  ((open / delay(close, 1)) - 1)
  (close / ts_max(high, 250))
  (open / delay(close, 1))
  log((high / low))
  log((volume + 1))

== Ledger: 150 candidates: unstable 94, weak 19, redundant 17, accepted 10, short_only 6, unoriginal 4 ==

== Previous round (5) ==
  [N41] GAP_UP_HOLD120 = (ts_sum(where((open > (1.01 * delay(close, 1))), (low > delay(close, 1)), 0), 120) / (ts_sum((open > (1.01 * delay(close, 1))), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0107, 0.0038, -0.0166]
  [N41] GAP_DOWN_FILL120 = (ts_sum(where((open < (0.99 * delay(close, 1))), (high > delay(close, 1)), 0), 120) / (ts_sum((open < (0.99 * delay(close, 1))), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0092, 0.0187, -0.0253]
  [N41] GAP_SESSION_FOLLOW60 = ts_mean(where((abs(((open / delay(close, 1)) - 1)) > 0.01), (sign((open - delay(close, 1))) * ((close - open) / open)), 0), 60)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N42] AGE_SEASONING = log(min(age, 1250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0027, 0.0164, 0.0134]
  [N42] LOCKUP_WINDOW = -((((age > 220) * (age < 260)) + ((age > 700) * (age < 760))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0063, 0.009, -0.0004]
  [N42] YOUNG_TURNOVER_DECAY = -((((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)) - 1) * (age < 750)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0001, -0.0011, 0.008]
  [N43] SYNCH_R2_120 = -(signed_power(ts_corr(returns, mkt_ret, 120), 2))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0084, 0.0096, -0.0203]
  [N43] DECOUPLE20_120 = (ts_corr(returns, mkt_ret, 120) - ts_corr(returns, mkt_ret, 20))  -> redundant (residual IC [-0.0037, -0.0085, -0.0023] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0246, -0.0112, -0.0272]; long bp [4.44, -3.8, 13.99]; turnover 0.053
  [N43] IDIO_VAR_SHARE120 = (ts_std((returns - mkt_ret), 120) / (ts_std(returns, 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0126, 0.0026, -0.0083]
  [N44] CGO250 = ((close / (ts_sum((vwap * volume), 250) / (ts_sum(volume, 250) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0025, 0.0497, -0.0208]
  [N44] COST_MIGRATION60_250 = (((ts_sum((vwap * volume), 60) / (ts_sum(volume, 60) + 1)) / (ts_sum((vwap * volume), 250) / (ts_sum(volume, 250) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0182, 0.058, -0.0015]
  [N44] CGO250_VOLADJ = (((close / (ts_sum((vwap * volume), 250) / (ts_sum(volume, 250) + 1))) - 1) / (ts_std(returns, 250) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0066, 0.0542, -0.0232]
  [N45] QUIET_REVERSAL5 = (-(ts_sum((returns - mkt_ret), 5)) * (ts_mean(volume, 5) < ts_mean(volume, 60)))  -> weak (mean |Rank IC| 0.0075 < 0.015); Rank IC [0.0104, 0.0036, 0.0085]
  [N45] LOUD_CONTINUATION5 = (ts_sum((returns - mkt_ret), 5) * (ts_mean(volume, 5) > (1.5 * ts_mean(volume, 60))))  -> weak (mean |Rank IC| 0.0146 < 0.015); Rank IC [-0.0192, -0.0171, -0.0074]
  [N45] REVERSAL_PER_TURNOVER5 = (-(ts_sum((returns - mkt_ret), 5)) / ((ts_mean(dollar_volume, 5) / (ts_mean(dollar_volume, 120) + 1)) + 0.1))  -> redundant (residual IC [0.0162, -0.0, -0.0115] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0238, 0.0109, 0.0166]; long bp [3.72, 8.87, -2.84]; turnover 0.251
  [N46] STYLE_DIV_TRACK120 = ts_sum(where((abs((index_ret - mkt_ret)) > 0.01), ((returns - mkt_ret) * sign((index_ret - mkt_ret))), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0597, nan, 0.0097]
  [N46] STYLE_DIV_VOLUME60 = ((ts_sum(where((abs((index_ret - mkt_ret)) > 0.01), volume, 0), 60) / (ts_sum((abs((index_ret - mkt_ret)) > 0.01), 60) + 1)) / (ts_mean(volume, 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0507, nan, -0.0166]
  [N46] INDEX_SPREAD_CORR60 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0378, 0.0381, -0.012]
  [N47] CLOSE_VWAP_RANK120 = ts_mean(rank(((close - vwap) / vwap)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0068, 0.0382, -0.0042]
  [N47] UPMKT_CLOSE_VWAP120 = (ts_sum(where((mkt_ret > 0), rank(((close - vwap) / vwap)), 0), 120) / (ts_sum((mkt_ret > 0), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0169, 0.0374, -0.011]
  [N47] CLOSE_VWAP_TREND = (ts_mean(rank(((close - vwap) / vwap)), 20) - ts_mean(rank(((close - vwap) / vwap)), 120))  -> accepted; Rank IC [-0.0207, -0.0268, -0.0033]; long bp [12.69, 14.58, -2.39]; turnover 0.077; residual IC [-0.0076, -0.0063, -0.0055]
  [N48] SEASONAL_RANGE_VOLVOL = -((delay(ts_std(((high / low) - 1), 20), 230) / (delay(ts_mean(((high / low) - 1), 20), 230) + 1e-06)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0307, 0.0022, -0.0122]
  [N48] SEASONAL_VOL_RATIO = -((delay(ts_std(returns, 20), 230) / (ts_std(returns, 240) + 1e-06)))  -> redundant (residual IC [-0.0154, -0.0013, 0.0146] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0303, -0.0143, -0.0079]; long bp [-2.62, -1.95, 10.4]; turnover 0.033
  [N48] SEASONAL_RANGE_EXCESS = -((delay(ts_mean(((high / low) - 1), 20), 230) - ts_mean(((high / low) - 1), 20)))  -> short_only (top-quintile excess {'y2019': 11.37, 'y2020': 1.92, 'y2021': -13.3} bp/day: no long-side signal); Rank IC [-0.0375, -0.0155, -0.0052]; long bp [11.37, 1.92, -13.3]; turnover 0.009
  [N49] SYNC_YEAR_RANK = (rank(ts_rank(close, 250)) + rank(ts_corr(volume, abs(mkt_ret), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0303, 0.0374, -0.0124]
  [N49] CALM_SYNC_STRENGTH = ((rank(ts_rank(close, 250)) - rank(ts_max((returns - mkt_ret), 60))) + rank(ts_corr(volume, abs(mkt_ret), 60)))  -> redundant (residual IC [0.0046, -0.0008, -0.0086] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0292, 0.0337, 0.0201]; long bp [2.8, 8.8, -9.19]; turnover 0.022
  [N49] IDIO_QUIET_YEAR_RANK = (rank(ts_rank(close, 250)) - rank(ts_corr(volume, abs((returns - mkt_ret)), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0035, 0.0412, -0.0025]
  [N50] SEASONAL_VOL_SYNC = delay(ts_corr(volume, abs(mkt_ret), 20), 230)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0075, -0.0128, 0.0179]
  [N50] SEASONAL_BIGDAY_REL = delay(ts_sum(where((abs(mkt_ret) > 0.01), ((returns - mkt_ret) * sign(mkt_ret)), 0), 20), 230)  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC [0.0319, 0.0026, 0.0061]
  [N50] SEASONAL_UPBREADTH_REL = delay(ts_sum(where((mkt_breadth > 0.6), (returns - mkt_ret), 0), 20), 230)  -> accepted; Rank IC [0.0341, 0.0303, 0.0223]; long bp [25.54, 28.99, 21.18]; turnover 0.044; residual IC [0.0075, 0.0119, 0.0085]

== Your task (round 6) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x mutate N30: Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, no recent attention peak) reflects gradual underrea | factors: ['(rank((close / ts_max(high, 250))) - rank(ts_sum((volume > (2 * ts_mean(volume, 120))), 120)))', 'ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 180)', '(rank((close / ts_max(high, 250))) * rank(ts_argmax(volume, 120)))']
   - 1 x mutate N16: Whether a stock's trading activity is synchronised with market-wide moves or driven by stock-specific events shows the type of flow: idiosyn | factors: ['ts_corr(log((volume + 1)), abs(mkt_ret), 60)', 'ts_corr(log((volume + 1)), mkt_breadth, 60)', 'ts_sum(where((abs((returns - mkt_ret)) > (2 * ts_std((returns - mkt_ret), 60))), sign((returns - mkt_ret)), 0), 20)']
   - 1 x crossover N30 x N47: [Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, n] x [Instead of the time-series link between volume and the market, persistent end-of-day prici]
   - 1 x crossover N29 x N47: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [Instead of the time-series link between volume and the market, persistent end-of-day prici]
   - 1 x crossover N16 x N50: [Whether a stock's trading activity is synchronised with market-wide moves or driven by sto] x [Annual flow calendars repeat through how a stock trades relative to the market: last year']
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
