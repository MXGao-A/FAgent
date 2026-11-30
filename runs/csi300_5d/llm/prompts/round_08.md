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

== Library: 36 factors in 23 families (family size, representative, stats) ==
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
  [1] CONTINUOUS_IDIO_MOM = (rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20))) | Rank IC [0.0362, 0.053, 0.0225] | long bp [-0.25, 15.41, -0.79] | turnover 0.009 | residual IC [0.012, 0.0145, 0.0086]
  [1] FROG_PAN120 = (sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5)) | Rank IC [-0.0151, -0.0377, -0.0096] | long bp [-1.21, 13.32, 11.89] | turnover 0.06 | residual IC [-0.0033, -0.0001, -0.0117]
  [1] INDEX_BEAT_FREQ250 = (ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20)) | Rank IC [0.0427, 0.0152, 0.0116] | long bp [11.67, -3.38, 0.62] | turnover 0.062 | residual IC [0.0056, 0.0053, 0.0061]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Overnight return sums and overnight-rank persistence are positive in 2019-2020 but flip in 2021, and the overnight-minus-intraday tug of war is a structural copy of ROC0. Overnight return levels carry no stable premium; only second-moment (variance share) forms remain untested.
  N52 (explore, parent R, round 6): Price impact per unit of traded value (Amihud illiquidity) and its change measure how fragile a stock's price is; a dete | tried 3, accepted 0, best |IC| 0.0153
      notes: Amihud illiquidity level is negative in 2019-2020 but redundant (residual about 0), the illiquidity trend is short-only, and the up/down impact asymmetry was too complex. Price impact is largely spanned by Alpha158 volume and volatility features.
  N53 (explore, parent R, round 6): Co-skewness: stocks whose relative return rises when the market makes large moves in either direction act as convexity ( | tried 3, accepted 0, best |IC| 0.0074
      notes: Co-skewness with the pool or index flips sign between 2019 and 2020 (+0.03 to -0.03-0.04). Convexity exposure is a regime bet; close the branch.
  N54 (explore, parent R, round 6): Whether a stock's market-relative gains were made on heavy or light trading reveals who drove them: gains concentrated o | tried 3, accepted 0, best |IC| 0.0251
      notes: Dollar-volume-weighted relative drift is negative in every year (|IC| 0.03-0.04) but redundant or short-only; heavy-day up share flips. Volume-weighting of gains is mostly a reversal proxy already in the model.
  N55 (mutate, parent N29, round 6): Instead of long-horizon price strength, how strongly trading activity responds to the stock's own idiosyncratic price mo | tried 3, accepted 0, best |IC| 0.0169
      notes: Contemporaneous elasticity of dollar volume to idiosyncratic moves flips or is short-only; its change also flips. Same-day attention response adds nothing; a lagged (lead-lag) volume-return link is untested.
  N56 (mutate, parent N30, round 6): Instead of long-horizon volume shocks, the participation of a stock in broad market rallies at a one-to-three-month scal | tried 3, accepted 0, best |IC| 0.0182
      notes: Relative returns on narrow- or broad-breadth days over 60-120 days and breadth sensitivity are negative in 2019 but flip or fade later (best mean 0.0137). Non-seasonal breadth conditioning does not work; only the annual-lag form (SEASONAL_UPBREADTH_REL) does.
  N57 (mutate, parent N16, round 6): Instead of volume co-moving with market moves, a stock's return sensitivity to the benchmark index versus the equal-weig | tried 3, accepted 0, best |IC| 0.0260
      notes: Index-vs-pool correlation gap is strong in 2019-2020 (0.044-0.051) but flips in 2021, the large-cap style break again; beta change is weak and down-beta gap flips. Benchmark-sensitivity ideas are style bets.
  N58 (crossover, parent N30, round 6): End-of-day buying pressure that occurs on quiet, below-normal-volume days reflects patient accumulation (gradual underre | tried 3, accepted 1, best |IC| 0.0100
      notes: Quiet-minus-heavy close pressure and heavy-day close fade flip; QUIET_YEAR_VWAP_RANK was accepted with residual strongest in 2021. Volume-conditioned close pressure helps only as a penalty on year-scale VWAP rank.
  N59 (crossover, parent N29, round 6): Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than | tried 3, accepted 2, best |IC| 0.0158
      notes: Two accepted (IDIO_MOM_CLOSE_DISCIPLINE, VWAP_YEAR_POS_MINUS_PRESSURE) but long bp is negative in 2019 or 2021 for both, and VWAP momentum minus markup flips in 2019. Long-horizon strength minus close-VWAP pressure works mainly through 2020-2021 residuals; the theme is now saturated around close-vwa
  N60 (crossover, parent N16, round 6): Annual flow calendars (dividend, earnings, index rebalancing) repeat through how a stock trades in market-wide risk-on e | tried 3, accepted 0, best |IC| 0.0134
      notes: Seasonal breadth-conditioned volume share and rank returns flip in 2020 or 2021, and seasonal breadth correlation is weak (0.0134). Only the seasonal return sum on strong-breadth days works; other seasonal transforms do not.
  N61 (explore, parent R, round 7): Serial dependence of a stock's market-relative daily returns (autocorrelation, variance ratio) measures price efficiency | tried 3, accepted 0, best |IC| 0.0061
  N62 (explore, parent R, round 7): Persistence (clustering) of trading activity and idiosyncratic volatility reveals whether information arrives in long-li | tried 3, accepted 0, best |IC| 0.0304
  N63 (explore, parent R, round 7): The share of a stock's volatility that arrives overnight (news, institutional repricing) rather than during the session  | tried 3, accepted 0, best |IC| 0.0075
  N64 (explore, parent R, round 7): Lead-lag between abnormal volume and next-day idiosyncratic returns identifies informed trading: where yesterday's abnor | tried 3, accepted 0, best |IC| 0.0234
  N65 (mutate, parent N59, round 7): Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spre | tried 3, accepted 3, best |IC| 0.0117
  N66 (mutate, parent N29, round 7): Instead of long-horizon price strength, volatility compression: stocks whose daily range and trading value have shrunk t | tried 3, accepted 0, best |IC| 0.0145
  N67 (mutate, parent N30, round 7): Instead of long-horizon volume shocks, short-horizon large idiosyncratic moves split by volume confirmation: big relativ | tried 3, accepted 0, best |IC| 0.0267
  N68 (crossover, parent N29, round 7): Long-horizon relative strength persists when trading attention is driven by market-wide moves (index-level synchronisati | tried 3, accepted 0, best |IC| 0.0282
  N69 (crossover, parent N30, round 7): Long-horizon strength persists when it is achieved with stable trading conditions: few volume spikes and low variability | tried 3, accepted 0, best |IC| 0.0307
  N70 (crossover, parent N29, round 7): Long-horizon strength persists when recent end-of-day buying pressure has not risen above its own norm, i.e. the trend i | tried 3, accepted 0, best |IC| 0.0240

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((high - low) + 1e-12)
  ((open / delay(close, 1)) - 1)
  (close / ts_max(high, 250))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))

== Ledger: 210 candidates: unstable 128, weak 25, redundant 22, accepted 16, short_only 10, unoriginal 6, invalid 2, too_complex 1 ==

== Previous round (7) ==
  [N61] REL_AUTOCORR60 = ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 60)  -> weak (mean |Rank IC| 0.0061 < 0.015); Rank IC [0.0001, 0.0099, 0.0082]
  [N61] VARIANCE_RATIO120 = (ts_std(pct_change(close, 5), 120) / ((ts_std(returns, 120) * 2.236) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0104, -0.0159, 0.0181]
  [N61] REL_WEEKLAG_AUTOCORR120 = ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0086, 0.0028, -0.0099]
  [N62] VOL_PERSIST60 = ts_corr(volume, delay(volume, 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.042, -0.0531, 0.004]
  [N62] IDIO_VOL_CLUSTER120 = ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 120)  -> redundant (residual IC [-0.0015, -0.0066, 0.0028] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0294, -0.05, -0.002]; long bp [3.44, 27.95, -9.56]; turnover 0.008
  [N62] DV_WEEKLY_PERSIST120 = ts_corr(ts_mean(dollar_volume, 5), delay(ts_mean(dollar_volume, 5), 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0068, -0.0087, 0.0097]
  [N63] OVN_VOL_SHARE60 = (ts_std(((open - delay(close, 1)) / delay(close, 1)), 60) / (ts_std(returns, 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0067, 0.0037, 0.0028]
  [N63] OVN_INTRA_VOL_RATIO120 = (ts_std(((open - delay(close, 1)) / delay(close, 1)), 120) / (ts_std(((close - open) / open), 120) + 1e-12))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N63] OVN_ABS_SHARE_TREND = ((ts_mean(abs(((open - delay(close, 1)) / delay(close, 1))), 20) / (ts_mean(abs(returns), 20) + 1e-12)) - (ts_mean(abs(((open - delay(close, 1)) / delay(close, 1))), 120) / (ts_mean(abs(returns), 120) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.008, 0.0053, -0.0199]
  [N64] VOL_LEADS_REL120 = ts_corr(delay((volume / (ts_mean(volume, 20) + 1)), 1), (returns - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0265, 0.007, 0.001]
  [N64] REL_LEADS_VOL120 = ts_corr(delay((returns - mkt_ret), 1), (volume / (ts_mean(volume, 20) + 1)), 120)  -> redundant (residual IC [0.0095, 0.0042, 0.0076] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0356, -0.0303, -0.0019]; long bp [-2.0, 9.28, 4.17]; turnover 0.006
  [N64] DV_LEADS_ABSMOVE60 = ts_corr(delay(dollar_volume, 1), abs((returns - mkt_ret)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0301, -0.0512, 0.011]
  [N65] FROG_PAN120 = (sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))  -> accepted; Rank IC [-0.0151, -0.0377, -0.0096]; long bp [-1.21, 13.32, 11.89]; turnover 0.06; residual IC [-0.0033, -0.0001, -0.0117]
  [N65] CONTINUOUS_IDIO_MOM = (rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))  -> accepted; Rank IC [0.0362, 0.053, 0.0225]; long bp [-0.25, 15.41, -0.79]; turnover 0.009; residual IC [0.012, 0.0145, 0.0086]
  [N65] INDEX_BEAT_FREQ250 = (ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))  -> accepted; Rank IC [0.0427, 0.0152, 0.0116]; long bp [11.67, -3.38, 0.62]; turnover 0.062; residual IC [0.0056, 0.0053, 0.0061]
  [N66] RANGE_SQUEEZE_RANK250 = ts_rank(ts_mean(((high - low) / close), 10), 250)  -> invalid (look-back 260 > 252 days)
  [N66] RANGE_VALUE_COIL250 = (rank(ts_rank(ts_mean(((high - low) / close), 10), 250)) + rank(ts_rank(ts_mean(dollar_volume, 10), 250)))  -> invalid (look-back 260 > 252 days)
  [N66] RANGE_RATIO20_250 = (ts_mean(((high - low) / close), 20) / (ts_mean(((high - low) / close), 250) + 1e-12))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [-0.0215, -0.0129, -0.009]
  [N67] QUIET_BIGMOVE_REL20 = ts_sum(where(((abs((returns - mkt_ret)) > 0.03) * (volume < (1.5 * ts_mean(volume, 60)))), (returns - mkt_ret), 0), 20)  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [0.0048, 0.013, 0.0038]
  [N67] LOUD_BIGMOVE_REL20 = ts_sum(where(((abs((returns - mkt_ret)) > 0.03) * (volume > (2 * ts_mean(volume, 60)))), (returns - mkt_ret), 0), 20)  -> short_only (top-quintile excess {'y2019': 15.57, 'y2020': -7.51, 'y2021': -19.41} bp/day: no long-side signal); Rank IC [-0.0425, -0.0274, -0.0101]; long bp [15.57, -7.51, -19.41]; turnover 0.059
  [N67] BIGMOVE_VOLSIGNED60 = ts_sum(where((abs((returns - mkt_ret)) > 0.03), ((returns - mkt_ret) * sign((ts_mean(volume, 60) - volume))), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0281, -0.0029, 0.0381]
  [N68] IDX_MOM_PLUS_IDX_SYNC = (rank(delay(ts_sum((returns - index_ret), 120), 20)) + rank(ts_corr(dollar_volume, abs(index_ret), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0454, 0.0404, -0.0012]
  [N68] YEAR_REL_LOW_IDIO_ATTN = (rank(ts_mean((returns - mkt_ret), 250)) - rank(ts_corr(dollar_volume, abs((returns - mkt_ret)), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0168, 0.0377, -0.0027]
  [N68] SYNC_GATED_VWAP_RANK = (rank(ts_rank(vwap, 250)) * (ts_corr(volume, abs(mkt_ret), 120) > 0))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0066, 0.0431, -0.0188]
  [N69] YEAR_RANK_CALM_RANGE = (rank(ts_rank(close, 250)) - rank((ts_std(((high - low) / close), 60) / (ts_mean(((high - low) / close), 60) + 1e-12))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0391, 0.0635, -0.0114]
  [N69] VWAP_HIGH_STEADY_VALUE = (rank((vwap / ts_max(vwap, 250))) - rank((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0329, 0.067, -0.0077]
  [N69] NO_SPIKE_NO_VOLVOL = -((rank(ts_sum((volume > (2 * ts_mean(volume, 120))), 120)) + rank((ts_std(abs(returns), 120) / (ts_mean(abs(returns), 120) + 1e-12)))))  -> redundant (residual IC [-0.0007, 0.0024, 0.0009] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0409, 0.0464, 0.0119]; long bp [13.97, 29.39, 17.71]; turnover 0.005
  [N70] YEAR_RANK_MINUS_LOGCLOSE_TREND = (rank(ts_rank(close, 250)) - rank((ts_mean(log((close / vwap)), 20) - ts_mean(log((close / vwap)), 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0203, 0.0558, -0.004]
  [N70] IDIO_MOM_MINUS_HIGHCLOSE_TREND = (rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank((ts_mean((close / high), 20) - ts_mean((close / high), 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0062, 0.0313, -0.0122]
  [N70] VWAP_TREND_MINUS_CLOSE_RANK_TREND = (rank((ts_mean(vwap, 20) / ts_mean(vwap, 250))) - rank((ts_mean(rank(log((close / vwap))), 10) - ts_mean(rank(log((close / vwap))), 60))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0132, 0.0478, -0.009]

== Your task (round 8) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N65 x N16: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Whether a stock's trading activity is synchronised with market-wide moves or driven by sto]
   - 1 x crossover N29 x N16: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [Whether a stock's trading activity is synchronised with market-wide moves or driven by sto]
   - 1 x crossover N59 x N30: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, n]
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
