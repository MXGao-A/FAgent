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

== Library: 37 factors in 24 families (family size, representative, stats) ==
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
  [1] DOWN_INDEX_BEAT_FREQ_GAP = (ts_mean(where((index_ret < 0), (returns > index_ret), 0.5), 250) - ts_mean(where((index_ret < 0), (returns > index_ret), 0.5), 20)) | Rank IC [0.0311, 0.0097, 0.0195] | long bp [8.33, -4.25, 1.92] | turnover 0.053 | residual IC [0.0117, 0.0036, 0.008]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Idiosyncratic skewness is negative every year (-0.035, -0.033, -0.013) but redundant (residual about 0); tail balance is weak and tail frequency flips. Lottery-demand skew is spanned by Alpha158 and the library; close the branch.
  N72 (explore, parent R, round 8): Persistent lower shadows (intraday dips bought back) over one to six months show latent support from patient buyers, whi | tried 3, accepted 0, best |IC| 0.0095
      notes: Shadow balance level, trend and heavy-day upper shadow all flip in 2021. Candle shadow structure carries no stable premium at 1-6 month scale; close the branch.
  N73 (explore, parent R, round 8): Annual flow calendars (dividends, earnings, index reviews) repeat in how consistently a stock beat the market in the sam | tried 3, accepted 0, best |IC| 0.0100
      notes: Seasonal beat frequency and seasonal median relative return are positive every year but redundant against SEASONAL_REL_RET20 and SEASONAL_UPBREADTH_REL; seasonal rank returns flip. New seasonal forms must use other fields (volume, intraday) to add information.
  N74 (explore, parent R, round 8): The asymmetry between downside and upside idiosyncratic risk (how bad a stock's relative losing days and losing months a | tried 3, accepted 0, best |IC| 0.0187
      notes: Downside/upside semivariance ratio is short-only (2020 long bp -28), worst relative month and omega ratio flip. Risk asymmetry of relative returns is not a stable long-side signal.
  N75 (mutate, parent N65, round 8): Instead of how often a stock beats the market close-to-close, how consistently buyers win inside the session: frequent p | tried 3, accepted 0, best |IC| 0.0132
      notes: Intraday win frequency, upper-half close frequency and vwap-up frequency gap all flip (2021 negative). Session-level win frequency does not inherit the success of close-to-close beat frequency.
  N76 (mutate, parent N59, round 8): Instead of close-versus-VWAP pressure at the end of the day, the drift from the open to the volume-weighted price shows  | tried 3, accepted 0, best |IC| 0.0137
      notes: Open-to-VWAP drift level and trend flip; the down-market open-to-VWAP buying is strongly negative in 2019 (-0.047) with positive long bp but redundant, residual flips in 2021. Intraday drift is mostly spanned.
  N77 (mutate, parent N29, round 8): Instead of the level of long-horizon strength, the path's drawdown profile: stocks that stay close to their recent peaks | tried 3, accepted 0, best |IC| 0.0087
      notes: Max drawdown, average peak gap and drawdown variability are weak (|IC| < 0.026) and flip. Path drawdown profile adds nothing beyond price level; close the branch.
  N78 (crossover, parent N65, round 8): Continuous out-performance is most informative when it holds on days the market moves a lot or when trading is heavy, i. | tried 3, accepted 0, best |IC| 0.0315
      notes: Conditioning beat frequency on big market days or heavy volume, or adding dollar-volume sync, flips in 2021 in all three (CONT_BEAT_PLUS_DV_SYNC 0.053, 0.043, -0.001). Conditioning dilutes the clean unconditional frequency signal.
  N79 (crossover, parent N29, round 8): Long-horizon strength persists when traded value follows benchmark-index moves and when that synchronisation is rising,  | tried 3, accepted 0, best |IC| 0.0149
      notes: Year rank plus index sync is redundant (residual flips), sync rise is weak, and the product flips. Volume-index synchronisation does not rescue year-scale strength in 2021.
  N80 (crossover, parent N59, round 8): Intermediate idiosyncratic momentum persists when it was built on ordinary-volume days without traded-value spikes, i.e. | tried 3, accepted 0, best |IC| 0.0380
      notes: Spike-free idiosyncratic and VWAP momentum are very strong in 2020 (0.068-0.083) but flip slightly in 2021; quiet-day drift is redundant with negative 2019/2021 long bp. Volume-filtered momentum shares the 2021 momentum break.
  N81 (explore, parent R, round 9): The timing of a stock's yearly extremes (how recently its price high, price low and trading-value peak occurred) anchors | tried 3, accepted 0, best |IC| 0.0197
  N82 (explore, parent R, round 9): The shape of a stock's trading-value distribution (spiky versus even, the level of its quiet-day floor) shows whether li | tried 3, accepted 0, best |IC| 0.0356
  N83 (explore, parent R, round 9): How a stock behaves on benchmark stress days over a full year (relative return when the index falls sharply, win rate on | tried 3, accepted 0, best |IC| 0.0227
  N84 (explore, parent R, round 9): Annual corporate calendars (earnings, dividends, index reviews) repeat in trading activity and intraday price formation, | tried 3, accepted 0, best |IC| 0.0133
  N85 (mutate, parent N65, round 9): Instead of how continuously a stock beats the market in returns, how its share of market-wide trading attention migrates | tried 3, accepted 0, best |IC| 0.0199
  N86 (mutate, parent N59, round 9): Instead of the close relative to VWAP, where volume concentrated within the day's range: a VWAP below the typical or mid | tried 3, accepted 0, best |IC| 0.0058
  N87 (mutate, parent N29, round 9): Instead of long-horizon price strength, slow diffusion of market-wide information: stocks whose returns respond to the m | tried 3, accepted 0, best |IC| 0.0119
  N88 (crossover, parent N29, round 9): Long-horizon strength persists when volatility is contracting rather than expanding: a stock near its yearly high or wit | tried 3, accepted 0, best |IC| 0.0324
  N89 (crossover, parent N65, round 9): Continuous out-performance of the benchmark is most informative when it is not driven by market-synchronised attention:  | tried 3, accepted 1, best |IC| 0.0187
  N90 (crossover, parent N59, round 9): Momentum built in volume-weighted prices persists when it is a high-quality trend (large slope relative to price noise)  | tried 3, accepted 0, best |IC| 0.0276

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((high - low) + 1e-12)
  ((open / delay(close, 1)) - 1)
  (close / ts_max(high, 250))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))

== Ledger: 270 candidates: unstable 171, redundant 31, weak 28, accepted 17, short_only 13, unoriginal 7, invalid 2, too_complex 1 ==

== Previous round (9) ==
  [N81] HIGH_LOW_RECENCY250 = ((ts_argmax(close, 250) - ts_argmin(close, 250)) / 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.016, 0.0476, -0.0069]
  [N81] VALUE_PEAK_RECENCY120 = ts_argmax(dollar_volume, 120)  -> short_only (top-quintile excess {'y2019': 0.5, 'y2020': -13.16, 'y2021': 11.11} bp/day: no long-side signal); Rank IC [-0.0187, -0.0139, -0.0264]; long bp [0.5, -13.16, 11.11]; turnover 0.032
  [N81] PRICE_AFTER_VALUE_PEAK120 = (ts_argmax(close, 120) - ts_argmax(dollar_volume, 120))  -> redundant (residual IC [0.0037, -0.0023, 0.0071] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.016, 0.0394, 0.0017]; long bp [14.94, 35.38, -3.33]; turnover 0.032
  [N82] VALUE_MEDIAN_MEAN60 = (ts_median(dollar_volume, 60) / (ts_mean(dollar_volume, 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0334, 0.0805, -0.0072]
  [N82] VALUE_FLOOR120 = (ts_quantile(dollar_volume, 120, 0.1) / (ts_mean(dollar_volume, 120) + 1))  -> redundant (residual IC [-0.0055, 0.0023, -0.0118] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.042, 0.0468, 0.0055]; long bp [12.76, 28.79, -5.77]; turnover 0.003
  [N82] VALUE_SKEW120 = ts_skew(dollar_volume, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0426, -0.0542, 0.0031]
  [N83] CRASH_DAY_REL250 = (ts_sum(where((index_ret < -0.02), (returns - index_ret), 0), 250) / (ts_sum((index_ret < -0.02), 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0188, -0.0139, 0.0191]
  [N83] NARROW_BREADTH_WIN250 = (ts_sum(where((mkt_breadth < 0.3), (returns > 0), 0), 250) / (ts_sum((mkt_breadth < 0.3), 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0136, 0.0514, -0.0148]
  [N83] UP_DOWN_CAPTURE_GAP250 = (ts_mean(where((index_ret > 0), (returns - index_ret), 0), 250) - ts_mean(where((index_ret < 0), (returns - index_ret), 0), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0473, 0.0363, -0.0156]
  [N84] SEASONAL_VALUE_SURGE15 = (delay(ts_mean(dollar_volume, 15), 235) / (ts_mean(dollar_volume, 240) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0046, -0.0156, 0.0171]
  [N84] SEASONAL_INDEX_DOWN_REL20 = delay(ts_sum(where((index_ret < 0), (returns - index_ret), 0), 20), 230)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0097, -0.0042, 0.0062]
  [N84] SEASONAL_INTRADAY20 = delay(ts_sum(((close / open) - 1), 20), 230)  -> weak (mean |Rank IC| 0.0133 < 0.015); Rank IC [0.0177, 0.0197, 0.0025]
  [N85] VALUE_SHARE_SLOPE120 = ts_slope(rank(dollar_volume), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.003, 0.003, -0.0192]
  [N85] VALUE_SHARE_GAP20_240 = (ts_mean(rank(dollar_volume), 20) - ts_mean(rank(dollar_volume), 240))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.021, 0.0034, -0.0222]
  [N85] VALUE_SHARE_STABILITY120 = ts_std(rank(dollar_volume), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0239, -0.0383, 0.0025]
  [N86] VWAP_TYPICAL_GAP60 = ts_mean(((vwap / (((high + low) + close) / 3)) - 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0111, 0.0038, -0.0005]
  [N86] VWAP_MID_GAP_TREND = (ts_mean(((vwap / ((high + low) / 2)) - 1), 20) - ts_mean(((vwap / ((high + low) / 2)) - 1), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0026, -0.0023, 0.0017]
  [N86] DOWNDAY_VWAP_LOCATION120 = ts_mean(where((returns < 0), ((vwap - low) / ((high - low) + (0.001 * close))), 0.5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0363, 0.0169, 0.0019]
  [N87] MKT_LAG_CORR120 = ts_corr(returns, delay(mkt_ret, 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0363, -0.0022, 0.0097]
  [N87] PRICE_DELAY_GAP120 = (ts_corr(returns, delay(mkt_ret, 1), 120) - ts_corr(returns, mkt_ret, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0325, 0.0072, -0.0104]
  [N87] INDEX_LAG_BETA120 = (ts_cov(returns, delay(index_ret, 1), 120) / ((ts_std(index_ret, 120) * ts_std(index_ret, 120)) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0393, 0.0055, -0.0006]
  [N88] YEAR_POS_VOL_SLOPE = (rank((close / ts_max(close, 250))) - rank(ts_slope(ts_std(returns, 20), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.005, 0.0295, -0.0098]
  [N88] IDIO_MOM_RANGE_COMPRESS = (rank(delay(ts_sum((returns - mkt_ret), 120), 20)) - rank((ts_mean(((high - low) / close), 20) / ts_mean(((high - low) / close), 230))))  -> redundant (residual IC [0.0103, 0.0113, -0.0125] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.032, 0.0547, 0.0088]; long bp [-2.46, 26.91, -11.86]; turnover 0.018
  [N88] VWAP_TREND_CALM_RANGE = (rank((ts_slope(vwap, 120) / vwap)) - rank((ts_std(((high - low) / close), 60) / ts_mean(((high - low) / close), 60))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0389, 0.0663, -0.008]
  [N89] DOWN_INDEX_BEAT_FREQ_GAP = (ts_mean(where((index_ret < 0), (returns > index_ret), 0.5), 250) - ts_mean(where((index_ret < 0), (returns > index_ret), 0.5), 20))  -> accepted; Rank IC [0.0311, 0.0097, 0.0195]; long bp [8.33, -4.25, 1.92]; turnover 0.053; residual IC [0.0117, 0.0036, 0.008]
  [N89] BEAT_FREQ_MINUS_IDX_SYNC = (rank((ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))) - rank(ts_corr(dollar_volume, abs(index_ret), 120)))  -> unoriginal (structural similarity 1.00 with INDEX_BEAT_FREQ250)
  [N89] BEAT_DAY_VOLUME_CORR120 = ts_corr((returns > mkt_ret), (dollar_volume / ts_mean(dollar_volume, 20)), 120)  -> short_only (top-quintile excess {'y2019': 0.38, 'y2020': 1.56, 'y2021': -11.63} bp/day: no long-side signal); Rank IC [-0.0251, -0.0203, -0.0107]; long bp [0.38, 1.56, -11.63]; turnover 0.007
  [N90] VWAP_TREND_TSTAT_VOLRATIO = (rank((ts_slope(vwap, 120) / (ts_std(vwap, 120) + 1e-06))) - rank((ts_std(returns, 20) / (ts_std(returns, 120) + 1e-06))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0187, 0.0497, -0.0053]
  [N90] VWAP_DEV_VOL_RATIO = (rank((vwap / ts_mean(vwap, 120))) - rank((ts_std(returns, 20) / (ts_std(returns, 120) + 1e-06))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0051, 0.0337, -0.0161]
  [N90] VWAP_MOM_LOW_ABSVOLVOL = (rank((delay(vwap, 20) / delay(vwap, 120))) - rank((ts_std(abs(returns), 60) / (ts_mean(abs(returns), 60) + 1e-06))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0213, 0.0618, -0.0004]

== Your task (round 10) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N29 x N30: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, n]
   - 1 x crossover N59 x N89: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Continuous out-performance of the benchmark is most informative when it is not driven by m]
   - 1 x crossover N65 x N30: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, n]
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
