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
      notes: Relative-return autocorrelation at lag 1 and lag 5 and the variance ratio are weak (max |IC| 0.018) or flip. Serial dependence is not priced among liquid CSI 300 names; close the branch.
  N62 (explore, parent R, round 7): Persistence (clustering) of trading activity and idiosyncratic volatility reveals whether information arrives in long-li | tried 3, accepted 0, best |IC| 0.0304
      notes: Volume persistence flips in 2021. Idiosyncratic volatility clustering is negative every year (-0.029, -0.050, -0.002) but redundant and its long bp is negative in 2021. Clustering is spanned by Alpha158 volatility features.
  N63 (explore, parent R, round 7): The share of a stock's volatility that arrives overnight (news, institutional repricing) rather than during the session  | tried 3, accepted 0, best |IC| 0.0075
      notes: Overnight volatility share and its trend flip, and the overnight/intraday volatility ratio is a structural copy of ROC0. Second-moment overnight forms fail like the first-moment ones; close the gap and overnight branch.
  N64 (explore, parent R, round 7): Lead-lag between abnormal volume and next-day idiosyncratic returns identifies informed trading: where yesterday's abnor | tried 3, accepted 0, best |IC| 0.0234
      notes: Volume leading returns flips. Returns leading volume is negative in every year but redundant (residual mean 0.007 but 2020 only 0.004). Lead-lag volume-return links are mostly reversal already in the model.
  N65 (mutate, parent N59, round 7): Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spre | tried 3, accepted 3, best |IC| 0.0117
      notes: All three were accepted (FROG_PAN120, CONTINUOUS_IDIO_MOM, INDEX_BEAT_FREQ250). Frequency of beating the market, rather than the size of gains, gives same-sign residuals; long bp is weak in 2019/2021 for two of them.
  N66 (mutate, parent N29, round 7): Instead of long-horizon price strength, volatility compression: stocks whose daily range and trading value have shrunk t | tried 3, accepted 0, best |IC| 0.0145
      notes: Two range-compression factors were invalid (nested windows 260 > 252). The 20/250 range ratio is negative every year but weak (0.0145). Compression has a stable sign; windows must be trimmed to fit 252.
  N67 (mutate, parent N30, round 7): Instead of long-horizon volume shocks, short-horizon large idiosyncratic moves split by volume confirmation: big relativ | tried 3, accepted 0, best |IC| 0.0267
      notes: Quiet big moves are weak, loud big moves are short-only, and the volume-signed big move flips in 2020. Short-horizon event splitting by volume adds no long-side signal.
  N68 (crossover, parent N29, round 7): Long-horizon relative strength persists when trading attention is driven by market-wide moves (index-level synchronisati | tried 3, accepted 0, best |IC| 0.0282
      notes: Adding index- or idiosyncratic-attention sync to long-horizon strength flips in 2021 in all three. Sync does not rescue the 2021 momentum break.
  N69 (crossover, parent N30, round 7): Long-horizon strength persists when it is achieved with stable trading conditions: few volume spikes and low variability | tried 3, accepted 0, best |IC| 0.0307
      notes: Year rank and VWAP-high with calm range or steady value flip in 2021. The pure calm combination (no spikes, low abs-return vol-of-vol) is positive every year with good long bp but redundant against RANGE_VOLVOL60 and HIGH52_NO_SPIKE.
  N70 (crossover, parent N29, round 7): Long-horizon strength persists when recent end-of-day buying pressure has not risen above its own norm, i.e. the trend i | tried 3, accepted 0, best |IC| 0.0240
      notes: Year-scale strength minus close-pressure trend (log close/vwap, close/high, rank trend) flips in 2021 for all three. The close-pressure penalty only works in the already accepted forms; the theme is saturated.
  N71 (explore, parent R, round 8): Retail lottery demand overprices stocks with right-skewed idiosyncratic returns over 6-12 months; stocks with negatively | tried 3, accepted 0, best |IC| 0.0145
  N72 (explore, parent R, round 8): Persistent lower shadows (intraday dips bought back) over one to six months show latent support from patient buyers, whi | tried 3, accepted 0, best |IC| 0.0095
  N73 (explore, parent R, round 8): Annual flow calendars (dividends, earnings, index reviews) repeat in how consistently a stock beat the market in the sam | tried 3, accepted 0, best |IC| 0.0100
  N74 (explore, parent R, round 8): The asymmetry between downside and upside idiosyncratic risk (how bad a stock's relative losing days and losing months a | tried 3, accepted 0, best |IC| 0.0187
  N75 (mutate, parent N65, round 8): Instead of how often a stock beats the market close-to-close, how consistently buyers win inside the session: frequent p | tried 3, accepted 0, best |IC| 0.0132
  N76 (mutate, parent N59, round 8): Instead of close-versus-VWAP pressure at the end of the day, the drift from the open to the volume-weighted price shows  | tried 3, accepted 0, best |IC| 0.0137
  N77 (mutate, parent N29, round 8): Instead of the level of long-horizon strength, the path's drawdown profile: stocks that stay close to their recent peaks | tried 3, accepted 0, best |IC| 0.0087
  N78 (crossover, parent N65, round 8): Continuous out-performance is most informative when it holds on days the market moves a lot or when trading is heavy, i. | tried 3, accepted 0, best |IC| 0.0315
  N79 (crossover, parent N29, round 8): Long-horizon strength persists when traded value follows benchmark-index moves and when that synchronisation is rising,  | tried 3, accepted 0, best |IC| 0.0149
  N80 (crossover, parent N59, round 8): Intermediate idiosyncratic momentum persists when it was built on ordinary-volume days without traded-value spikes, i.e. | tried 3, accepted 0, best |IC| 0.0380

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((high - low) + 1e-12)
  ((open / delay(close, 1)) - 1)
  (close / ts_max(high, 250))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))

== Ledger: 240 candidates: unstable 149, redundant 28, weak 27, accepted 16, short_only 11, unoriginal 6, invalid 2, too_complex 1 ==

== Previous round (8) ==
  [N71] IDIO_SKEW120 = ts_skew((returns - mkt_ret), 120)  -> redundant (residual IC [-0.0011, 0.0019, 0.0007] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0352, -0.033, -0.0131]; long bp [6.52, 1.61, 18.6]; turnover 0.01
  [N71] REL_TAIL_BALANCE120 = (ts_max((returns - mkt_ret), 120) + ts_min((returns - mkt_ret), 120))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [-0.0272, -0.0037, -0.0126]
  [N71] REL_TAIL_FREQ250 = (ts_mean(((returns - mkt_ret) > 0.05), 250) - ts_mean(((returns - mkt_ret) < -0.05), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0119, 0.0079, -0.0285]
  [N72] SHADOW_BALANCE60 = ts_mean((((min(open, close) - low) - (high - max(open, close))) / close), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0158, 0.0185, -0.0057]
  [N72] SHADOW_BALANCE_TREND = (ts_mean((((min(open, close) - low) - (high - max(open, close))) / close), 20) - ts_mean((((min(open, close) - low) - (high - max(open, close))) / close), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0121, 0.0016, -0.0121]
  [N72] HEAVY_DAY_UPPER_SHADOW120 = ts_mean(where((volume > ts_mean(volume, 60)), ((high - max(open, close)) / close), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0046, 0.0225, -0.0268]
  [N73] SEASONAL_BEAT_FREQ20 = delay(ts_mean((returns > mkt_ret), 20), 230)  -> redundant (residual IC [-0.0004, 0.0099, -0.0063] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0213, 0.0272, 0.0025]; long bp [0.79, 17.9, 0.31]; turnover 0.051
  [N73] SEASONAL_MEDIAN_REL20 = delay(ts_median((returns - mkt_ret), 20), 230)  -> redundant (residual IC [-0.0057, 0.0093, 0.0137] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0186, 0.0235, 0.0184]; long bp [9.1, 26.2, 4.38]; turnover 0.087
  [N73] SEASONAL_RANK_RET15 = delay(ts_mean(rank(returns), 15), 235)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.0186, 0.0133]
  [N74] IDIO_SEMIVAR_RATIO120 = (ts_std(min((returns - mkt_ret), 0), 120) / (ts_std(max((returns - mkt_ret), 0), 120) + 1e-12))  -> short_only (top-quintile excess {'y2019': 6.64, 'y2020': -28.38, 'y2021': 12.77} bp/day: no long-side signal); Rank IC [0.0293, 0.0016, 0.0253]; long bp [6.64, -28.38, 12.77]; turnover 0.011
  [N74] WORST_REL_MONTH120 = ts_min(ts_sum((returns - mkt_ret), 20), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0042, 0.0044, -0.0011]
  [N74] REL_OMEGA120 = (ts_sum(max((returns - mkt_ret), 0), 120) / (ts_sum(max((mkt_ret - returns), 0), 120) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0126, 0.0486, -0.0166]
  [N75] INTRADAY_WIN_FREQ_GAP = (ts_mean((close > open), 120) - ts_mean((close > open), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0244, 0.0028, -0.0028]
  [N75] UPPER_HALF_CLOSE_FREQ120 = ts_mean(((close - low) > (high - close)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.011, 0.0431, -0.0144]
  [N75] VWAP_UP_FREQ_GAP60 = (ts_mean((vwap > delay(vwap, 1)), 60) - ts_mean((returns > 0), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0134, -0.0054, 0.0033]
  [N76] OPEN_VWAP_DRIFT60 = ts_mean(((vwap - open) / open), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0229, 0.0089, -0.0272]
  [N76] OPEN_VWAP_DRIFT_TREND = (ts_mean(((vwap - open) / open), 10) - ts_mean(((vwap - open) / open), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0085, 0.0042, 0.0012]
  [N76] DOWNMKT_OPEN_VWAP_BUY60 = ts_mean(where((mkt_ret < 0), ((vwap - open) / open), 0), 60)  -> redundant (residual IC [-0.0148, -0.0173, 0.0084] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0473, -0.0061, -0.0179]; long bp [26.1, 1.31, 18.82]; turnover 0.015
  [N77] MAX_DRAWDOWN180 = ts_min((close / ts_max(close, 60)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0063, 0.0013, 0.0083]
  [N77] AVG_PEAK_GAP120 = ts_mean((close / ts_max(close, 20)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0044, 0.0256, 0.0048]
  [N77] DRAWDOWN_VARIABILITY120 = ts_std((close / ts_max(close, 60)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0004, 0.0033, -0.0128]
  [N78] BIG_MKT_BEAT_FREQ120 = (ts_sum(where((abs(mkt_ret) > 0.01), (returns > mkt_ret), 0), 120) / (ts_sum((abs(mkt_ret) > 0.01), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0149, 0.0314, -0.0042]
  [N78] CONT_BEAT_PLUS_DV_SYNC = (rank(delay(ts_mean((returns > mkt_ret), 120), 20)) + rank(ts_corr(dollar_volume, abs(mkt_ret), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0525, 0.0426, -0.0007]
  [N78] HEAVY_DAY_INDEX_BEAT120 = ts_mean(where((volume > ts_mean(volume, 60)), (returns > index_ret), 0.5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0046, 0.0284, -0.001]
  [N79] VWAP_YEAR_RANK_IDX_SYNC60 = (rank(ts_rank(vwap, 250)) + rank(ts_corr(dollar_volume, abs(index_ret), 60)))  -> redundant (residual IC [0.014, -0.0022, -0.001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0375, 0.0418, 0.004]; long bp [18.59, 34.81, -1.05]; turnover 0.019
  [N79] IDIO_MOM_SYNC_RISE = (rank(delay(ts_sum((returns - mkt_ret), 100), 20)) + rank((ts_corr(volume, abs(mkt_ret), 20) - ts_corr(volume, abs(mkt_ret), 120))))  -> weak (mean |Rank IC| 0.0149 < 0.015); Rank IC [0.0073, 0.0338, 0.0037]
  [N79] YEAR_RANK_X_DV_SYNC = (rank(ts_rank(close, 250)) * rank(ts_corr(dollar_volume, abs(mkt_ret), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0122, 0.0024, -0.015]
  [N80] IDIO_MOM_NO_DV_SPIKE = (rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_sum((dollar_volume > (2 * ts_mean(dollar_volume, 120))), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0294, 0.0684, -0.0025]
  [N80] VWAP_MOM_STEADY_VALUE60 = (rank((delay(vwap, 20) / delay(vwap, 120))) - rank((ts_std(dollar_volume, 60) / (ts_mean(dollar_volume, 60) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0373, 0.0831, -0.0065]
  [N80] QUIET_DAY_IDIO_DRIFT100 = delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 100), 20)  -> redundant (residual IC [-0.0116, 0.0047, -0.0059] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0149, 0.0592, 0.001]; long bp [-3.49, 52.28, -19.18]; turnover 0.01

== Your task (round 9) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N29 x N24: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [The dynamics of volatility (its own variability, persistence and trend over 60-120 days) r]
   - 1 x crossover N65 x N16: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Whether a stock's trading activity is synchronised with market-wide moves or driven by sto]
   - 1 x crossover N59 x N24: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [The dynamics of volatility (its own variability, persistence and trend over 60-120 days) r]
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
