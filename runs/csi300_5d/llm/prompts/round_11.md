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

== Library: 38 factors in 25 families (family size, representative, stats) ==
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
  [1] BREAKOUT_FREQ_GAP230 = (ts_mean((close > delay(ts_max(close, 20), 1)), 230) - ts_mean((close > delay(ts_max(close, 20), 1)), 20)) | Rank IC [0.0547, 0.0434, 0.0039] | long bp [21.89, 37.0, -7.19] | turnover 0.019 | residual IC [0.013, 0.0203, 0.0057]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Recency of yearly extremes: high-low recency is strong in 2020 (0.048) but flips in 2021; value-peak recency is negative every year but short-only; price-after-value-peak is redundant (residual flips). Extreme timing is a momentum proxy; close the branch.
  N82 (explore, parent R, round 9): The shape of a stock's trading-value distribution (spiky versus even, the level of its quiet-day floor) shows whether li | tried 3, accepted 0, best |IC| 0.0356
      notes: Trading-value shape: median/mean and skew are strong in 2019-2020 (|IC| 0.03-0.08) but flip in 2021; the quiet-day floor keeps its sign but is redundant with negative 2021 long bp. Distribution shape shares the 2021 style break.
  N83 (explore, parent R, round 9): How a stock behaves on benchmark stress days over a full year (relative return when the index falls sharply, win rate on | tried 3, accepted 0, best |IC| 0.0227
      notes: Year-long behaviour on index stress days (crash-day relative return, narrow-breadth win rate, up/down capture gap) flips in 2021 in all three. Stress-day conditioning of returns is a regime bet; close the branch.
  N84 (explore, parent R, round 9): Annual corporate calendars (earnings, dividends, index reviews) repeat in trading activity and intraday price formation, | tried 3, accepted 0, best |IC| 0.0133
      notes: Seasonal value surge and seasonal index-down relative return flip; seasonal intraday return is positive every year but weak (0.0133). Seasonality works only for plain or up-breadth relative return sums.
  N85 (mutate, parent N65, round 9): Instead of how continuously a stock beats the market in returns, how its share of market-wide trading attention migrates | tried 3, accepted 0, best |IC| 0.0199
      notes: Attention-share slope, gap and stability of rank(dollar_volume) flip or are near zero. Migration of market-wide attention carries no stable premium; close the branch.
  N86 (mutate, parent N59, round 9): Instead of the close relative to VWAP, where volume concentrated within the day's range: a VWAP below the typical or mid | tried 3, accepted 0, best |IC| 0.0058
      notes: VWAP location relative to typical price, midpoint or within the down-day range is near zero or flips. Where volume sits inside the range adds nothing; close the branch.
  N87 (mutate, parent N29, round 9): Instead of long-horizon price strength, slow diffusion of market-wide information: stocks whose returns respond to the m | tried 3, accepted 0, best |IC| 0.0119
      notes: Lagged market response (lag correlation, delay gap, lagged index beta) is negative in 2019 but near zero or positive later. Slow information diffusion is not priced in liquid CSI 300 names; close the branch.
  N88 (crossover, parent N29, round 9): Long-horizon strength persists when volatility is contracting rather than expanding: a stock near its yearly high or wit | tried 3, accepted 0, best |IC| 0.0324
      notes: Strength plus volatility contraction flips in 2021 (VWAP trend calm range 0.039, 0.066, -0.008); idio-mom with range compression keeps its raw sign but its residual flips in 2021. Volatility contraction does not rescue 2021 momentum.
  N89 (crossover, parent N65, round 9): Continuous out-performance of the benchmark is most informative when it is not driven by market-synchronised attention:  | tried 3, accepted 1, best |IC| 0.0187
      notes: DOWN_INDEX_BEAT_FREQ_GAP was accepted (residual 0.012, 0.004, 0.008); the sync-penalised beat frequency was a structural copy and beat-day volume correlation is short-only. Long-minus-short beat frequency stays the working form.
  N90 (crossover, parent N59, round 9): Momentum built in volume-weighted prices persists when it is a high-quality trend (large slope relative to price noise)  | tried 3, accepted 0, best |IC| 0.0276
      notes: VWAP trend t-stat, VWAP deviation and VWAP momentum combined with volatility ratios are strong in 2020 but flip in 2021. Trend-quality filters share the 2021 momentum break; the theme is saturated.
  N91 (explore, parent R, round 10): How a stock resolves its opening gaps over months reveals the balance of patient buyers and sellers: gap-downs that are  | tried 3, accepted 0, best |IC| 0.0097
  N92 (explore, parent R, round 10): The share of a stock's traded value that occurs on benchmark down days shows whether its holders trade in sell-offs; a f | tried 3, accepted 0, best |IC| 0.0093
  N93 (explore, parent R, round 10): A stock's typical next-day reaction to its own large moves over a year measures whether its investors under-react (conti | tried 3, accepted 0, best |IC| 0.0108
  N94 (explore, parent R, round 10): Capital-gains overhang: the gap between price and the volume-weighted average cost of the past year's traders drives dis | tried 3, accepted 0, best |IC| 0.0240
  N95 (mutate, parent N65, round 10): Instead of how often a stock beats the market day by day, how often it breaks out above its prior monthly high (or below | tried 3, accepted 1, best |IC| 0.0297
  N96 (mutate, parent N59, round 10): Instead of where in the session momentum was earned, whether the stock's price floor keeps rising: a sequence of higher  | tried 3, accepted 0, best |IC| 0.0216
  N97 (mutate, parent N29, round 10): Instead of long-horizon strength, short-horizon behaviour in market-wide breadth events: stocks that lagged during the p | tried 3, accepted 0, best |IC| 0.0111
  N98 (crossover, parent N29, round 10): Long-horizon strength persists when it is built without discrete traded-value shocks: strength measured by cost-basis ov | tried 3, accepted 0, best |IC| 0.0329
  N99 (crossover, parent N59, round 10): Out-performance of the benchmark is most informative when it is earned in volume-weighted trading during index weakness: | tried 3, accepted 0, best |IC| 0.0159
  N100 (crossover, parent N65, round 10): Continuous out-performance is most reliable when it is achieved on ordinary-volume days: a high frequency of beating the | tried 3, accepted 0, best |IC| 0.0224

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((high - low) + 1e-12)
  ((open / delay(close, 1)) - 1)
  (close / ts_max(high, 250))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))

== Ledger: 300 candidates: unstable 190, redundant 37, weak 32, accepted 18, short_only 13, unoriginal 7, invalid 2, too_complex 1 ==

== Previous round (10) ==
  [N91] GAP_RECOVER_MINUS_FADE120 = (ts_mean(((open < delay(close, 1)) * (close > open)), 120) - ts_mean(((open > delay(close, 1)) * (close < open)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0203, 0.0035, 0.0039]
  [N91] GAPUP_FILL_RATE250 = (ts_sum(((open > delay(close, 1)) * (low < delay(close, 1))), 250) / (ts_sum((open > delay(close, 1)), 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0225, -0.0116, 0.005]
  [N91] GAPDOWN_CLOSE_LOCATION60 = ts_mean(where((open < delay(close, 1)), ((close - low) / ((high - low) + (0.001 * close))), 0.5), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0003, 0.0193, -0.0187]
  [N92] DOWN_INDEX_VALUE_SHARE_GAP = ((ts_sum(where((index_ret < 0), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1)) - (ts_sum(where((index_ret < 0), dollar_volume, 0), 250) / (ts_sum(dollar_volume, 250) + 1)))  -> weak (mean |Rank IC| 0.0093 < 0.015); Rank IC [-0.0074, -0.0034, -0.017]
  [N92] DOWN_INDEX_VALUE_SHARE250 = (ts_sum(where((index_ret < 0), dollar_volume, 0), 250) / (ts_sum(dollar_volume, 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0272, -0.0054, 0.0262]
  [N92] STRESS_DAY_ABNORMAL_VOLUME120 = ts_mean(where((index_ret < -0.01), (volume / ts_mean(volume, 20)), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0005, -0.0157, 0.0128]
  [N93] BIG_UP_FOLLOWTHROUGH245 = ts_mean(where((delay(returns, 1) > 0.05), (returns - mkt_ret), 0), 245)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0351, -0.0041, 0.0069]
  [N93] BIG_DOWN_REBOUND245 = ts_mean(where((delay(returns, 1) < -0.05), (returns - mkt_ret), 0), 245)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0124, 0.0258, -0.0096]
  [N93] MOVE_CONTINUATION_FREQ245 = ts_mean(where((delay(abs(returns), 1) > 0.04), (((returns - mkt_ret) * delay((returns - mkt_ret), 1)) > 0), 0.5), 245)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0216, -0.0082, 0.0052]
  [N94] CAPITAL_GAIN_OVERHANG250 = ((close / (ts_sum(dollar_volume, 250) / (ts_sum(volume, 250) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0025, 0.0497, -0.0208]
  [N94] VOLUME_COST_PREMIUM120 = (((ts_sum(dollar_volume, 120) / (ts_sum(volume, 120) + 1)) / ts_mean(vwap, 120)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.037, -0.0422, 0.0072]
  [N94] OVERHANG_GAP60_250 = (rank((close / (ts_sum(dollar_volume, 60) / (ts_sum(volume, 60) + 1)))) - rank((close / (ts_sum(dollar_volume, 250) / (ts_sum(volume, 250) + 1)))))  -> redundant (residual IC [0.0009, -0.0032, 0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0247, -0.0389, -0.014]; long bp [3.08, 10.35, 0.24]; turnover 0.022
  [N95] BREAKOUT_FREQ_GAP230 = (ts_mean((close > delay(ts_max(close, 20), 1)), 230) - ts_mean((close > delay(ts_max(close, 20), 1)), 20))  -> accepted; Rank IC [0.0547, 0.0434, 0.0039]; long bp [21.89, 37.0, -7.19]; turnover 0.019; residual IC [0.013, 0.0203, 0.0057]
  [N95] BREAKDOWN_FREQ230 = ts_mean((close < delay(ts_min(close, 20), 1)), 230)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0252, -0.0574, 0.0083]
  [N95] BREAKOUT_BALANCE230 = ts_mean(((close > delay(ts_max(close, 20), 1)) - (close < delay(ts_min(close, 20), 1))), 230)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0291, 0.0681, -0.0081]
  [N96] HIGHER_MONTHLY_LOWS200 = ts_mean((ts_min(low, 20) > delay(ts_min(low, 20), 20)), 200)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0132, 0.0568, -0.0053]
  [N96] WEEKLY_HIGHER_LOW_FREQ245 = (ts_mean((low > delay(low, 5)), 245) - ts_mean((low > delay(low, 5)), 20))  -> redundant (residual IC [-0.0006, 0.0009, 0.0026] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.046, 0.0026, 0.0084]; long bp [17.64, -2.79, -10.78]; turnover 0.017
  [N96] FLOOR_RISE_VS_PEAK = (rank((ts_min(low, 60) / delay(ts_min(low, 60), 120))) - rank((ts_max(high, 60) / delay(ts_max(high, 60), 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0062, 0.0094, -0.0306]
  [N97] RALLY_LAGGARD20 = ts_sum(where((mkt_breadth > 0.7), (returns - mkt_ret), 0), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0129, -0.0034, -0.0005]
  [N97] SELLOFF_RESILIENCE20 = ts_sum(where((mkt_breadth < 0.3), (returns - mkt_ret), 0), 20)  -> weak (mean |Rank IC| 0.0111 < 0.015); Rank IC [-0.0102, -0.0085, -0.0146]
  [N97] BREADTH_RESPONSE_ASYM20 = (ts_sum(where((mkt_breadth < 0.3), (returns - mkt_ret), 0), 20) - ts_sum(where((mkt_breadth > 0.7), (returns - mkt_ret), 0), 20))  -> weak (mean |Rank IC| 0.0097 < 0.015); Rank IC [-0.0128, -0.003, -0.0134]
  [N98] OVERHANG_NO_VALUE_PEAK = (rank((close / (ts_sum(dollar_volume, 250) / (ts_sum(volume, 250) + 1)))) - rank((ts_max(dollar_volume, 60) / (ts_mean(dollar_volume, 250) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0196, 0.064, -0.0138]
  [N98] IDIO_DRIFT_SPIKE_FREE = (rank(delay(ts_sum((returns - mkt_ret), 200), 20)) - rank(ts_sum((volume > (2 * ts_mean(volume, 120))), 120)))  -> redundant (residual IC [0.0073, 0.007, -0.0047] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0453, 0.0607, 0.0041]; long bp [20.48, 49.49, -6.77]; turnover 0.004
  [N98] VWAP_RANK_STEADY_VALUE = (rank(ts_rank(vwap, 250)) - rank((ts_std(dollar_volume, 60) / (ts_mean(dollar_volume, 60) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0391, 0.0728, -0.0131]
  [N99] VWAP_BEAT_FREQ_GAP245 = (ts_mean((((vwap / delay(vwap, 1)) - 1) > index_ret), 245) - ts_mean((((vwap / delay(vwap, 1)) - 1) > index_ret), 20))  -> redundant (residual IC [0.0077, 0.0008, 0.0019] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0388, 0.007, 0.0125]; long bp [7.38, -3.37, 6.83]; turnover 0.052
  [N99] DOWN_DAY_VWAP_HOLD245 = (ts_sum(((vwap > delay(close, 1)) * (index_ret < 0)), 245) / (ts_sum((index_ret < 0), 245) + 1))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [0.0015, 0.0351, 0.0068]
  [N99] DOWN_BEAT_PLUS_VWAP_MOM = (rank(ts_mean(where((index_ret < 0), (returns > index_ret), 0.5), 245)) + rank((delay(vwap, 20) / delay(vwap, 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0097, 0.0482, 0.0091]
  [N100] QUIET_BEAT_FREQ_GAP = (ts_mean(where((volume < (1.5 * ts_mean(volume, 60))), (returns > index_ret), 0.5), 190) - ts_mean(where((volume < (1.5 * ts_mean(volume, 60))), (returns > index_ret), 0.5), 20))  -> redundant (residual IC [-0.0004, -0.0035, 0.0067] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.033, 0.0119, 0.0105]; long bp [4.0, -0.14, 2.01]; turnover 0.067
  [N100] QUIET_MINUS_LOUD_BEAT190 = (ts_mean(where((volume < ts_mean(volume, 60)), (returns > index_ret), 0.5), 190) - ts_mean(where((volume > (2 * ts_mean(volume, 60))), (returns > index_ret), 0.5), 190))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0218, 0.053, -0.0076]
  [N100] BEAT_FREQ_FEW_SPIKES = (rank(ts_mean((returns > mkt_ret), 120)) - rank(ts_sum((dollar_volume > (2 * ts_mean(dollar_volume, 120))), 120)))  -> redundant (residual IC [-0.0111, 0.0096, -0.0042] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0263, 0.0587, 0.0005]; long bp [2.82, 34.13, -12.3]; turnover 0.007

== Your task (round 11) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N65 x N29: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios]
   - 1 x crossover N59 x N30: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, n]
   - 1 x crossover N29 x N30: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, n]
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
