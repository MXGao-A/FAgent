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

== Library: 39 factors in 26 families (family size, representative, stats) ==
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
  [1] BEAT_BREAKOUT_FREQ_GAP = (ts_mean(((returns > index_ret) * (close > delay(ts_max(close, 20), 1))), 230) - ts_mean(((returns > index_ret) * (close > delay(ts_max(close, 20), 1))), 20)) | Rank IC [0.0573, 0.0456, 0.0047] | long bp [27.47, 33.49, -2.06] | turnover 0.021 | residual IC [0.0066, 0.0114, 0.0038]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Gap-resolution forms (recover-minus-fade, gap-up fill rate, gap-down close location) all flip sign across years with |IC| <= 0.023. Opening-gap resolution carries no stable premium; close the branch.
  N92 (explore, parent R, round 10): The share of a stock's traded value that occurs on benchmark down days shows whether its holders trade in sell-offs; a f | tried 3, accepted 0, best |IC| 0.0093
      notes: Share of traded value on index-down days flips at year scale, its 20/250 gap is weak (0.009) and stress-day abnormal volume flips. Sell-off trading share is not priced; close the branch.
  N93 (explore, parent R, round 10): A stock's typical next-day reaction to its own large moves over a year measures whether its investors under-react (conti | tried 3, accepted 0, best |IC| 0.0108
      notes: Next-day reaction to own large moves (follow-through, rebound, continuation frequency) flips in 2021 in all three. Under/over-reaction at daily scale is not stable among CSI 300 names; close the branch.
  N94 (explore, parent R, round 10): Capital-gains overhang: the gap between price and the volume-weighted average cost of the past year's traders drives dis | tried 3, accepted 0, best |IC| 0.0240
      notes: Capital-gains overhang flips (strong 2020 at 0.050, negative 2021); cost premium flips; the 60/250 overhang gap keeps a negative sign but is fully redundant (residual near 0). Overhang is a momentum/reversal proxy already spanned.
  N95 (mutate, parent N65, round 10): Instead of how often a stock beats the market day by day, how often it breaks out above its prior monthly high (or below | tried 3, accepted 1, best |IC| 0.0297
      notes: BREAKOUT_FREQ_GAP230 was accepted (residual 0.013, 0.020, 0.006), while breakdown frequency and the breakout balance flip in 2021. Only the long-minus-short gap of upside breakouts works; the long-minus-short frequency template keeps succeeding.
  N96 (mutate, parent N59, round 10): Instead of where in the session momentum was earned, whether the stock's price floor keeps rising: a sequence of higher  | tried 3, accepted 0, best |IC| 0.0216
      notes: Higher-low sequences flip in 2021; the weekly higher-low frequency gap keeps its sign but is redundant with negative 2020-2021 long bp. Rising-floor structure is a momentum proxy; close the branch.
  N97 (mutate, parent N29, round 10): Instead of long-horizon strength, short-horizon behaviour in market-wide breadth events: stocks that lagged during the p | tried 3, accepted 0, best |IC| 0.0111
      notes: Short-horizon behaviour in breadth extremes is weak (|IC| about 0.01) or flips. 20-day breadth-event relative returns add nothing beyond reversal; close the branch.
  N98 (crossover, parent N29, round 10): Long-horizon strength persists when it is built without discrete traded-value shocks: strength measured by cost-basis ov | tried 3, accepted 0, best |IC| 0.0329
      notes: Overhang and VWAP year rank with value-stability penalties flip in 2021; spike-free 200-day idio drift is strong in 2019-2020 but its residual flips in 2021. Spike-free strength shares the 2021 momentum break.
  N99 (crossover, parent N59, round 10): Out-performance of the benchmark is most informative when it is earned in volume-weighted trading during index weakness: | tried 3, accepted 0, best |IC| 0.0159
      notes: VWAP beat-frequency gap keeps its sign but is redundant against INDEX_BEAT_FREQ250; down-day VWAP hold is just below the strength bar (0.0145); adding VWAP momentum flips. VWAP-based beat frequency is a copy of the close-based one.
  N100 (crossover, parent N65, round 10): Continuous out-performance is most reliable when it is achieved on ordinary-volume days: a high frequency of beating the | tried 3, accepted 0, best |IC| 0.0224
      notes: Quiet-day beat frequency gap is redundant, quiet-minus-loud flips in 2021 and beat frequency minus spikes is redundant with negative 2021 long bp. Volume filtering does not add to beat frequency; the template is saturated.
  N101 (explore, parent R, round 11): Year-scale co-movement with the benchmark (beta, synchronicity, downside versus upside correlation) is priced: low-beta, | tried 3, accepted 0, best |IC| 0.0174
      notes: Index beta and downside-correlation gap flip sign (beta 0.044, 0.021, -0.014); idiosyncratic share is short-only (2020 long bp -19). Year-scale co-movement with the benchmark is a regime bet; close the branch.
  N102 (explore, parent R, round 11): Price impact per unit of traded value (Amihud illiquidity) at the one-year scale, and its recent change, carry a liquidi | tried 3, accepted 0, best |IC| 0.0289
      notes: Amihud level is negative in 2019-2020 but fully redundant (residual flips); its 20/250 gap is short-only and down/up impact asymmetry flips. Price impact is already spanned by volume and volatility features; close the branch.
  N103 (explore, parent R, round 11): The year-scale elasticity of price moves to abnormal trading activity shows market depth: in stocks where heavy volume d | tried 3, accepted 0, best |IC| 0.0200
      notes: Volume elasticity of absolute and signed returns flips across years and the 190/20 gap is weak (0.010). Return-volume elasticity at daily scale adds nothing; close the branch.
  N104 (explore, parent R, round 11): Listing seasoning and a history of price-limit events reveal how speculative a stock's holder base is: young stocks with | tried 3, accepted 0, best |IC| 0.0136
      notes: Age, net limit events and seasoned-no-limit keep stable signs (seasoned-no-limit positive every year) but all sit below the 0.015 strength bar (0.007-0.014). Holder-base speculation is consistent but too weak alone.
  N105 (mutate, parent N65, round 11): Instead of how often a stock's returns beat the market, how often volume confirms its direction: a year of up days on ri | tried 3, accepted 0, best |IC| 0.0174
      notes: Accumulation/distribution frequency is short-only (2020 long bp -18), the gap version was too complex and up-value share flips. Volume-confirmed direction is not a long-side signal; close the branch.
  N106 (mutate, parent N59, round 11): Instead of where in the session gains were earned, how a stock's relative return responds to the size of market moves (c | tried 3, accepted 0, best |IC| 0.0152
      notes: All three coskewness forms are positive in 2019 and 2021 but negative in 2020 (0.037, -0.021, 0.030). Response to market-move size is a 2020 regime effect; close the branch.
  N107 (mutate, parent N29, round 11): Instead of long-horizon price strength, opening dominance in the session: stocks that frequently open at the day's low ( | tried 3, accepted 0, best |IC| 0.0184
      notes: Open-at-low/high frequencies flip (2021 sign change) with |IC| <= 0.04. Opening dominance in the session carries no stable premium; close the branch.
  N108 (crossover, parent N65, round 11): Continuous out-performance combined with long-horizon strength, measured robustly: the median and lower-quartile market- | tried 3, accepted 0, best |IC| 0.0045
      notes: Relative median gap 250/20 is strong and same-signed (0.053, 0.048, 0.013) with good long bp but redundant against INDEX_BEAT_FREQ250; lower quartile flips; adding year position is a structural copy. Robust beat measures are already in the library.
  N109 (crossover, parent N59, round 11): Out-performance earned in volume-weighted prices on ordinary-volume days, measured as a long-minus-short frequency, show | tried 3, accepted 0, best |IC| 0.0406
      notes: Quiet VWAP-up frequency is weak (0.014), quiet VWAP relative drift gap is redundant, and VWAP momentum minus value peak flips in 2021. Quiet-day VWAP filters do not add to beat frequency.
  N110 (crossover, parent N29, round 11): Long-horizon strength expressed as a frequency of new highs (breakouts) is most persistent when breakouts happen on ordi | tried 3, accepted 0, best |IC| 0.0197
      notes: 60-day new-high frequency gap is same-signed (0.037, 0.044, 0.024) with positive long bp but redundant against BREAKOUT_FREQ_GAP230; quiet-breakout filtering flips in 2021. Breakout frequency is captured; new ingredients must be non-volume.
  N111 (explore, parent R, round 12): The split of a stock's returns into overnight and intraday parts over a year (tug of war between overnight retail/news f | tried 3, accepted 0, best |IC| 0.0139
  N112 (explore, parent R, round 12): How often a stock lands in the cross-sectional tails of the daily return distribution (top or bottom decile of the pool, | tried 3, accepted 0, best |IC| 0.0187
  N113 (explore, parent R, round 12): Serial dependence of returns at daily and weekly scales over a year (variance ratio, autocorrelation of market-relative  | tried 3, accepted 0, best |IC| 0.0098
  N114 (explore, parent R, round 12): Price stickiness (frequency of near-zero daily moves, or days that track the index closely) over a year marks neglected, | tried 3, accepted 0, best |IC| 0.0063
  N115 (mutate, parent N65, round 12): Instead of how continuously relative gains were earned, how often the price consolidates: frequent inside days and narro | tried 3, accepted 0, best |IC| 0.0139
  N116 (mutate, parent N59, round 12): Instead of where in the session momentum was earned, how weekly volume changes interact with weekly returns over a year: | tried 3, accepted 0, best |IC| 0.0185
  N117 (mutate, parent N29, round 12): Instead of the level of long-horizon strength, its path efficiency: the net relative move divided by the total distance  | tried 3, accepted 0, best |IC| 0.0244
  N118 (crossover, parent N65, round 12): Breakouts are most informative when they are also market-relative wins, and the relative-strength line itself breaking t | tried 3, accepted 1, best |IC| 0.0154
  N119 (crossover, parent N95, round 12): Habitual upside breakouts are most persistent when the stock's recent history has no traded-value shock and when breakou | tried 3, accepted 0, best |IC| 0.0184
  N120 (crossover, parent N59, round 12): Breakouts that hold through the session (close above VWAP, low above the prior high, or VWAP above the prior high) refle | tried 3, accepted 0, best |IC| 0.0324

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((close / open) - 1)
  ((high - low) + 1e-12)
  ((open / delay(close, 1)) - 1)
  (close / ts_max(high, 250))
  (close > delay(ts_max(close, 20), 1))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  delay(ts_max(close, 20), 1)
  log((high / low))
  log((volume + 1))

== Ledger: 360 candidates: unstable 223, redundant 45, weak 40, accepted 19, short_only 17, unoriginal 11, too_complex 2, invalid 2, empty 1 ==

== Previous round (12) ==
  [N111] OVERNIGHT_RET_GAP230 = (ts_mean((returns - ((close / open) - 1)), 230) - ts_mean((returns - ((close / open) - 1)), 20))  -> redundant (residual IC [-0.0068, -0.0001, 0.0131] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0141, 0.0102, 0.022]; long bp [10.78, 16.34, 2.43]; turnover 0.053
  [N111] INTRA_MINUS_OVERNIGHT250 = ts_sum((((close - open) / open) - (returns - ((close - open) / open))), 250)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N111] OVERNIGHT_UP_FREQ_GAP = (ts_mean(((((returns + 1) * open) / close) > 1), 230) - ts_mean(((((returns + 1) * open) / close) > 1), 20))  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [0.0037, 0.0192, 0.0188]
  [N112] TOP_DECILE_FREQ_GAP = (ts_mean((rank(returns) > 0.9), 230) - ts_mean((rank(returns) > 0.9), 20))  -> empty (constant or mostly missing on the training period)
  [N112] BOTTOM_DECILE_FREQ_GAP = (ts_mean((rank(returns) < 0.1), 230) - ts_mean((rank(returns) < 0.1), 20))  -> redundant (residual IC [-0.0094, 0.0035, -0.0085] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0439, -0.0187, -0.0213]; long bp [6.97, -7.5, 4.33]; turnover 0.06
  [N112] MIDDLE_PACK_FREQ250 = ts_mean((abs((rank(returns) - 0.5)) < 0.2), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0322, 0.0525, -0.0285]
  [N113] VARIANCE_RATIO5_245 = (ts_std(pct_change(close, 5), 245) / ((ts_std(returns, 245) * 2.236) + 1e-12))  -> weak (mean |Rank IC| 0.0095 < 0.015); Rank IC [-0.0119, -0.0157, -0.0008]
  [N113] AUTOCORR1_245 = ts_corr(returns, delay(returns, 1), 245)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0173, -0.0155, 0.0033]
  [N113] REL_WEEKLY_AUTOCORR240 = ts_corr((pct_change(close, 5) - ts_sum(mkt_ret, 5)), delay((pct_change(close, 5) - ts_sum(mkt_ret, 5)), 5), 240)  -> weak (mean |Rank IC| 0.0048 < 0.015); Rank IC [-0.0053, -0.0032, -0.0058]
  [N114] STICKY_DAY_FREQ250 = ts_mean((abs(returns) < 0.003), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0287, -0.014, 0.0238]
  [N114] STICKY_FREQ_GAP = (ts_mean((abs(returns) < 0.003), 230) - ts_mean((abs(returns) < 0.003), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0053, 0.0132, 0.003]
  [N114] INDEX_TRACK_FREQ250 = ts_mean((abs((returns - index_ret)) < 0.003), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0118, -0.0334, 0.0283]
  [N115] INSIDE_DAY_FREQ_GAP = (ts_mean(((high < delay(high, 1)) * (low > delay(low, 1))), 230) - ts_mean(((high < delay(high, 1)) * (low > delay(low, 1))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0033, 0.0068, -0.0101]
  [N115] NARROW_RANGE7_FREQ240 = ts_mean(((high - low) < ts_min(delay((high - low), 1), 6)), 240)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0224, -0.0265, 0.0071]
  [N115] BULL_OUTSIDE_FREQ240 = ts_mean((((high > delay(high, 1)) * (low < delay(low, 1))) * (close > open)), 240)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.017, -0.0029, 0.0103]
  [N116] WEEKLY_PV_CORR240 = ts_corr(pct_change(close, 5), pct_change(ts_sum(volume, 5), 5), 240)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0176, -0.0478, 0.0098]
  [N116] WEEKLY_REL_VALUE_RESP230 = ts_corr((pct_change(close, 5) - ts_sum(index_ret, 5)), (ts_sum(dollar_volume, 5) / (ts_sum(dollar_volume, 20) + 1)), 230)  -> short_only (top-quintile excess {'y2019': 5.39, 'y2020': -3.17, 'y2021': -14.3} bp/day: no long-side signal); Rank IC [-0.022, -0.0249, -0.0008]; long bp [5.39, -3.17, -14.3]; turnover 0.001
  [N116] WEEKLY_VOL_LEAD235 = ts_corr(delay(pct_change(ts_sum(volume, 5), 5), 5), pct_change(close, 5), 235)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0181, 0.0125, -0.0045]
  [N117] REL_EFFICIENCY120 = (ts_sum((returns - index_ret), 120) / (ts_sum(abs((returns - index_ret)), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0127, 0.0495, -0.0147]
  [N117] PRICE_EFFICIENCY240 = ((close - delay(close, 240)) / (ts_sum(abs(delta(close, 1)), 240) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0256, 0.0639, -0.0162]
  [N117] SKIP_REL_EFFICIENCY200 = delay((ts_sum((returns - index_ret), 200) / (ts_sum(abs((returns - index_ret)), 200) + 1e-06)), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0269, 0.0585, -0.0144]
  [N118] BEAT_BREAKOUT_FREQ_GAP = (ts_mean(((returns > index_ret) * (close > delay(ts_max(close, 20), 1))), 230) - ts_mean(((returns > index_ret) * (close > delay(ts_max(close, 20), 1))), 20))  -> accepted; Rank IC [0.0573, 0.0456, 0.0047]; long bp [27.47, 33.49, -2.06]; turnover 0.021; residual IC [0.0066, 0.0114, 0.0038]
  [N118] REL_LINE_HIGH_FREQ_GAP = (ts_mean((ts_sum((returns - index_ret), 20) >= ts_max(ts_sum((returns - index_ret), 20), 60)), 170) - ts_mean((ts_sum((returns - index_ret), 20) >= ts_max(ts_sum((returns - index_ret), 20), 60)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0256, 0.0277, -0.0072]
  [N118] BREAKOUT_BEAT_SHARE230 = (ts_sum(((close > delay(ts_max(close, 20), 1)) * (returns > index_ret)), 230) / (ts_sum((close > delay(ts_max(close, 20), 1)), 230) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0129, 0.0176, -0.0201]
  [N119] BREAKOUT_GAP_MINUS_VALUE_PEAK = (rank((ts_mean((close > delay(ts_max(close, 20), 1)), 230) - ts_mean((close > delay(ts_max(close, 20), 1)), 20))) - rank((ts_max(dollar_volume, 60) / (ts_median(dollar_volume, 240) + 1))))  -> unoriginal (structural similarity 1.00 with BREAKOUT_FREQ_GAP230)
  [N119] CALM_BREAKOUT_FREQ_GAP = (ts_mean(((close > delay(ts_max(close, 20), 1)) * ((high - low) < ts_mean((high - low), 20))), 210) - ts_mean(((close > delay(ts_max(close, 20), 1)) * ((high - low) < ts_mean((high - low), 20))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0375, 0.0243, -0.0066]
  [N119] BREAKOUT_GAP_MINUS_SPIKES = (rank((ts_mean((close > delay(ts_max(close, 20), 1)), 230) - ts_mean((close > delay(ts_max(close, 20), 1)), 20))) - rank(ts_sum((volume > (2 * ts_mean(volume, 120))), 120)))  -> unoriginal (structural similarity 1.00 with BREAKOUT_FREQ_GAP230)
  [N120] HOLDING_BREAKOUT_FREQ_GAP = (ts_mean(((close > delay(ts_max(close, 20), 1)) * (close > vwap)), 230) - ts_mean(((close > delay(ts_max(close, 20), 1)) * (close > vwap)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0547, 0.0433, -0.0007]
  [N120] GAP_HOLD_BREAKOUT_FREQ_GAP = (ts_mean((low > delay(ts_max(high, 20), 1)), 230) - ts_mean((low > delay(ts_max(high, 20), 1)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0204, 0.0253, -0.0009]
  [N120] VWAP_ABOVE_HIGH_FREQ_GAP = (ts_mean((vwap > delay(ts_max(high, 20), 1)), 230) - ts_mean((vwap > delay(ts_max(high, 20), 1)), 20))  -> redundant (residual IC [0.0063, -0.0054, 0.0052] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0523, 0.041, 0.0016]; long bp [24.51, 34.88, -6.93]; turnover 0.033

== Your task (round 13) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N65 x N89: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Continuous out-performance of the benchmark is most informative when it is not driven by m]
   - 1 x crossover N59 x N95: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Instead of how often a stock beats the market day by day, how often it breaks out above it]
   - 1 x crossover N65 x N29: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios]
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
