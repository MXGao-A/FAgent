You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 300, replace up to 5 names a day,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
- Target: return from the close of day t+1 to the close of day t+2, from factors known at the close of day t.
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

== Library: 31 factors in 18 families (family size, representative, stats) ==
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
  [1] XS_RANK_MEAN120 = ts_mean(rank(returns), 120) | Rank IC [0.0064, 0.0302, 0.0115] | long bp [2.66, 10.6, -3.71] | turnover 0.014 | residual IC [0.0043, 0.0251, 0.0035]
  [1] BREADTH_CORR60 = ts_corr(returns, mkt_breadth, 60) | Rank IC [0.0264, 0.0061, 0.0169] | long bp [2.47, -1.87, -0.13] | turnover 0.01 | residual IC [0.0176, 0.0048, 0.0068]
  [1] RANGE_VOV60 = (ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06)) | Rank IC [-0.0258, -0.0293, -0.0036] | long bp [3.44, 10.67, -0.27] | turnover 0.013 | residual IC [-0.0091, -0.0126, -0.0032]
  [1] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0053] | long bp [2.7, 14.37, -1.64] | turnover 0.005 | residual IC [0.0022, 0.0103, 0.0053]
  [1] VOL_AUTOCORR120 = ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120) | Rank IC [-0.0196, -0.0265, -0.0075] | long bp [4.57, 9.48, 2.42] | turnover 0.003 | residual IC [-0.0203, -0.0056, -0.0008]
  [1] ANNUAL_SEASON_RANK = delay(ts_mean(rank(returns), 20), 228) | Rank IC [0.0141, 0.0221, 0.0148] | long bp [3.81, 7.0, 3.94] | turnover 0.068 | residual IC [0.0025, 0.0126, 0.0059]
  [1] WEEKDAY_SEASON = (((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18)) | Rank IC [-0.0178, -0.0114, -0.0231] | long bp [3.39, 5.64, 4.61] | turnover 1.015 | residual IC [-0.0105, -0.0052, -0.0014]
  [1] RANK_SLOPE120 = ts_slope(ts_mean(rank(returns), 10), 120) | Rank IC [-0.0112, -0.0176, -0.0175] | long bp [1.17, 5.88, 6.9] | turnover 0.006 | residual IC [-0.0058, -0.0119, -0.0009]
  [1] OVERNIGHT_RANK_MEAN120 = ts_mean(rank(((open - delay(close, 1)) / delay(close, 1))), 120) | Rank IC [0.021, 0.0172, 0.0083] | long bp [2.32, 5.0, -1.41] | turnover 0.006 | residual IC [0.0051, 0.007, 0.0078]
  [1] ATTN_SOURCE_GAP120 = (ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120) - ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120)) | Rank IC [-0.0282, -0.0151, -0.0057] | long bp [1.18, -2.74, 2.27] | turnover 0.008 | residual IC [-0.0025, -0.0046, -0.0086]
  [1] TREND_RESI120_VOLADJ = (ts_resi(log(close), 120) / (ts_std(returns, 120) + 0.005)) | Rank IC [-0.0231, -0.0233, -0.0205] | long bp [0.75, 3.17, 1.35] | turnover 0.034 | residual IC [-0.0036, -0.0085, -0.003]

== Hypothesis tree (most recent 40 nodes) ==
  N201 (explore, parent R, round 21): A stock's convexity to the market (co-skewness: whether it gains when the market makes large moves of either sign) is a  | tried 3, accepted 0, best |IC| 0.0125
      notes: Co-skewness with the equal-weighted market and excess return on big-index-move days flip sign in 2020. Index co-skew over 250 days is positive every year but weak (0.0125) and mostly from 2019. Market convexity is not a stable carrier, so prune.
  N202 (explore, parent R, round 21): Price-limit events are an A-share-specific information flag: frequent limit-up closes mark stocks with persistent specul | tried 3, accepted 0, best |IC| 0.0120
      notes: Limit-up frequency and net limit frequency are negative every year but weak (0.010-0.012) because limit events are rare in CSI 300. The big-move net frequency flips. Limit flags are a consistent but weak ingredient, best used only inside interactions.
  N203 (explore, parent R, round 21): How stable a stock's cross-sectional liquidity standing is (rank of traded value) measures the stability of its investor | tried 3, accepted 0, best |IC| 0.0153
      notes: DV rank std was a repeat. The DV-return rank correlation is negative every year but weak (0.009), and DV rank skew flips in 2021. Stability of liquidity standing is already explored, so prune.
  N204 (explore, parent R, round 21): Path efficiency (net price move divided by the total distance travelled) separates orderly trends from noisy churn; effi | tried 3, accepted 0, best |IC| 0.0060
      notes: Path efficiency, absolute efficiency and excess-return efficiency all flip sign across years. Path efficiency does not carry a stable signal, so prune.
  N205 (mutate, parent N62, round 21): Instead of calendar recurrence, the recency of year-long price extremes (how many days since the 250-day high or low) is | tried 3, accepted 0, best |IC| 0.0120
      notes: Age of the 250-day high flips in 2021. Low age and the extreme-age gap have a consistent sign but are weak (0.010-0.012). Recency of year-long extremes is a borderline ingredient only.
  N206 (mutate, parent N193, round 21): Instead of a stock's own volume reacting to market moves, the commonality of its cross-sectional liquidity standing with | tried 3, accepted 0, best |IC| 0.0120
      notes: DV rank breadth correlation and the DV-rank shock attention form are positive every year but weak (0.008-0.012). The index-correlation form flips. Commonality of liquidity standing is too weak, so prune.
  N207 (mutate, parent N145, round 21): Instead of the trajectory of close-to-close standing, a stock's slow standing in intraday reach (how far it trades above | tried 3, accepted 0, best |IC| 0.0110
      notes: One-sided reach rank means flip. The reach balance is strong every year (0.018-0.028) but its residual flips in 2020, so it is redundant with the Alpha158 price-position features. Slow intraday reach standing is already represented.
  N208 (crossover, parent N33, round 21): Persistence of volatility and of liquidity standing over a half-year, rather than the vol level, separates stocks in sta | tried 3, accepted 0, best |IC| 0.0120
      notes: Absolute-return autocorrelation is negative every year but weak (0.012, and 2021 is near zero). DV rank autocorrelation and the vol-cluster shift flip. Half-year persistence of vol and liquidity standing is too weak, so prune.
  N209 (crossover, parent N193, round 21): Volatility commonality: whether a stock's volatility moves with market volatility or with its own news tells apart syste | tried 3, accepted 0, best |IC| 0.0087
      notes: Volatility commonality and weekly vol commonality are positive every year but weak (<0.009), and the vol-minus-volume form flips. Volatility commonality is not a carrier, so prune.
  N210 (crossover, parent N9, round 21): Long-horizon strength is more durable when the stock's price has not risen together with volatility: trends earned while | tried 3, accepted 0, best |IC| 0.0161
      notes: Momentum minus vol regime is a copy of MOM_250_20, the price-vol coupling broke the look-back limit, and the 52-week-high minus vol form has signal but is short-only. Combining long-horizon strength with vol does not pick winners, so prune.
  N211 (explore, parent R, round 22): Lottery demand: retail investors overpay for stocks with recent extreme positive daily returns relative to the market, a | tried 3, accepted 0, best |IC| 0.0199
      notes: Max daily excess return is negative every year (0.011-0.025) but short-only (long bp negative in 2019-2020), and the tail quantile forms flip. Lottery demand flags losers, not winners, so prune.
  N212 (explore, parent R, round 22): Listing maturity: young index members still carry IPO and inclusion premiums and an uncertain investor base, while seaso | tried 3, accepted 0, best |IC| 0.0084
      notes: Log age and its combinations with risk or standing flip in 2020 and are weak (<0.009). Listing maturity is not a carrier in CSI 300, so prune.
  N213 (explore, parent R, round 22): Noise ratio: when a stock's intraday range or intraday variance is large compared with its close-to-close volatility, li | tried 3, accepted 0, best |IC| 0.0071
      notes: Range-to-close-vol flips; variance ratio and intraday variance share are negative every year but weak (0.006-0.007). Noise ratio is too weak, so prune.
  N214 (explore, parent R, round 22): Crash sensitivity: stocks that fall together with the market on its bad days carry downside risk that investors dislike. | tried 3, accepted 0, best |IC| 0.0095
      notes: Crash co-exceedance, down-up correlation gap and excess left tail all flip sign across years. Crash sensitivity is not stable, so prune.
  N215 (mutate, parent N62, round 22): Instead of calendar recurrence, delayed price response to market news (the Hou-Moskowitz price delay): stocks whose retu | tried 3, accepted 0, best |IC| 0.0171
      notes: Price-delay measures are negative every year (lag correlations 0.009-0.011) and the index delay gap is strong (0.017) but short-only. Delayed response flags losers; only usable inside interactions.
  N216 (mutate, parent N193, round 22): Instead of what drives volume, market depth: whether traded value comes with an expanding price range (thin book, impact | tried 3, accepted 0, best |IC| 0.0100
      notes: Depth correlations flip; the depth shift is positive every year but weak (0.010). Market depth is not a carrier, so prune.
  N217 (mutate, parent N145, round 22): Instead of the trajectory of return standing, the trajectory of attention standing: a stock whose cross-sectional traded | tried 3, accepted 0, best |IC| 0.0119
      notes: DV standing slope and acceleration flip or are near zero; the 20-vs-250 standing shift is negative every year but weak (0.012). Attention-standing trajectory is borderline at best.
  N218 (crossover, parent N62, round 22): Annual seasonal strength is more reliable when it is abnormal relative to the stock's year-long standing and when the st | tried 3, accepted 0, best |IC| 0.0130
      notes: Two forms were structural copies of ANNUAL_SEASON_RANK; the seasonal excess times trend fit is positive every year but weak (0.013). Seasonal re-weighting does not add enough.
  N219 (crossover, parent N193, round 22): Volume that keeps reacting to idiosyncratic news on the following days (lingering, persistent attention), as opposed to  | tried 3, accepted 0, best |IC| 0.0145
      notes: Lagged idiosyncratic attention is negative every year just under the bar (0.0145); the DV persistence gap is strong but its residual flips in 2020. Lingering attention is close but redundant.
  N220 (crossover, parent N145, round 22): The persistence of cross-sectional standing matters as well as its trajectory: stocks whose weekly relative strength is  | tried 3, accepted 0, best |IC| 0.0133
      notes: Standing autocorrelation flips, the slope times DV-stability form is negative every year but weak (0.013), and the sign-persistence form was empty. Standing persistence does not work, so prune.
  N221 (explore, parent R, round 23): Tug of war between overnight and intraday traders: stocks whose overnight moves are repeatedly reversed during the sessi | tried 3, accepted 0, best |IC| 0.0104
      notes: Overnight-vs-intraday tug-of-war correlation and the frequency gap flip sign; the intraday-minus-overnight rank mean is positive every year but weak (0.010). The tug-of-war is not a stable carrier, so prune.
  N222 (explore, parent R, round 23): Closing pressure: a close persistently above the day's VWAP shows that buyers keep pushing late in the session, which is | tried 3, accepted 0, best |IC| 0.0134
      notes: Close above VWAP is negative every year in the mean and DV-weighted forms (0.011-0.013), but weak; the rank form flips. Closing pressure is a consistent but weak ingredient, usable only inside interactions.
  N223 (explore, parent R, round 23): Long-horizon liquidity shocks: a stock whose price impact per unit of traded value falls sharply relative to its own yea | tried 3, accepted 0, best |IC| 0.0015
      notes: Long-horizon illiquidity shock and the DV trend fit flip; the DV z-score broke the look-back limit. Long-horizon liquidity shocks carry no stable signal, so prune.
  N224 (explore, parent R, round 23): Volume-signed order imbalance: the share of traded value done on days the stock beats the market is a proxy for net buyi | tried 3, accepted 0, best |IC| 0.0076
      notes: Up-day DV share flips; the DV-weighted excess and index up-volume share are negative every year (0.018-0.023) but fully redundant with Alpha158 and the library. Signed order-imbalance proxies are already represented, so prune.
  N225 (mutate, parent N62, round 23): Instead of calendar recurrence, post-event drift: market-relative returns earned on abnormal-volume days (information ev | tried 3, accepted 0, best |IC| 0.0119
      notes: Excess returns on volume-shock days are negative every year (0.011-0.017) but redundant or weak, and long bp is mixed. Post-event drift on volume shocks does not add information, so prune.
  N226 (mutate, parent N193, round 23): Instead of what drives volume, the capital-gains overhang (Grinblatt-Han): the gap between price and the volume-weighted | tried 3, accepted 0, best |IC| 0.0058
      notes: Capital-gains overhang at 120 and 250 days and its difference from the MA ratio flip sign across years. The Grinblatt-Han overhang does not work in CSI 300, so prune.
  N227 (mutate, parent N145, round 23): Instead of the trajectory of standing, the consistency of beating the benchmark: stocks that beat the cap-weighted index | tried 3, accepted 0, best |IC| 0.0116
      notes: Win-rate versus the index is positive every year; the stability-scaled form is strong (0.016-0.031) but residual just under 0.005 and long bp negative in 2019. Benchmark-beating consistency is close but redundant with momentum features.
  N228 (crossover, parent N62, round 23): Year-ago seasonal strength is more reliable when it is risk-adjusted by year-ago volatility and the stock is currently i | tried 3, accepted 0, best |IC| 0.0131
      notes: Risk-adjusted year-ago seasonality is positive every year but weak (0.010-0.013); one form broke the look-back limit. Volatility re-weighting of seasonality does not lift it, so prune.
  N229 (crossover, parent N193, round 23): Stocks whose trading activity is driven by market-wide moves rather than their own news, and whose idiosyncratic volatil | tried 3, accepted 0, best |IC| 0.0171
      notes: Market-attention minus idiosyncratic vol regime is strong in 2019 but short-only; the calm-conditioned attention form has a good long side but its residual flips in 2021. Market-driven attention remains a strong raw ingredient that needs a non-volatility partner.
  N230 (crossover, parent N193, round 23): An improvement in cross-sectional standing is more durable when it is not accompanied by a rise in attention: quiet rela | tried 3, accepted 0, best |IC| 0.0090
      notes: Quiet standing improvement, standing-minus-attention and the rank-attention correlation are all weak (<0.01). Pairing standing with attention cancels the signal, so prune.
  N231 (explore, parent R, round 24): A stock's loading on the large-cap style spread (cap-weighted index return minus equal-weighted pool return) measures it | tried 3, accepted 0, best |IC| 0.0141
  N232 (explore, parent R, round 24): Feedback trading: how strongly a stock's trading activity responds to its own previous-day return shows whether its inve | tried 3, accepted 0, best |IC| 0.0081
  N233 (explore, parent R, round 24): Serial dependence of market-relative returns (daily autocorrelation, weekly autocorrelation, variance ratio) measures ho | tried 3, accepted 0, best |IC| 0.0065
  N234 (explore, parent R, round 24): Trend quality on half-year and yearly scales (how well log price fits a straight line, signed by its direction, and the  | tried 3, accepted 1, best |IC| 0.0104
  N235 (mutate, parent N62, round 24): Instead of calendar recurrence, drawdown resilience: the depth of a stock's worst peak-to-trough loss over the past half | tried 3, accepted 0, best |IC| 0.0168
  N236 (mutate, parent N193, round 24): Instead of what drives volume, the information content of volume (Llorente-Michaely-Saar-Wang): whether high-volume retu | tried 3, accepted 0, best |IC| 0.0070
  N237 (mutate, parent N145, round 24): Instead of the trajectory of standing, the frog-in-the-pan effect (Da-Gurun-Warachka): momentum built from many small mo | tried 3, accepted 0, best |IC| 0.0094
  N238 (crossover, parent N62, round 24): Seasonal volatility: the volatility a stock showed in the coming window one year ago forecasts a recurring event such as | tried 3, accepted 0, best |IC| 0.0076
  N239 (crossover, parent N193, round 24): Stocks whose trading is driven by market-wide moves and whose activity or volatility does not persist on its own are tra | tried 3, accepted 0, best |IC| 0.0122
  N240 (crossover, parent N193, round 24): Liquidity commonality and the trajectory of cross-sectional standing combine as time variation: a rising share of market | tried 3, accepted 0, best |IC| 0.0207

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((high - low) / close)
  ((high / low) - 1)
  ((open - delay(close, 1)) / delay(close, 1))
  (abs(returns) / (dollar_volume + 1))
  (open - delay(close, 1))
  (ts_sum(volume, 120) + 1)
  abs((returns - mkt_ret))
  delay((returns - mkt_ret), 1)
  log((dollar_volume + 1))
  log((volume + 1))
  ts_mean(rank(returns), 10)
  ts_mean(rank(returns), 20)
  ts_std((returns - mkt_ret), 120)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 720 candidates: unstable 291, weak 264, redundant 62, unoriginal 36, short_only 32, invalid 12, accepted 11, too_complex 4, empty 4, repeat 4 ==

== Previous round (24) ==
  [N231] STYLE_CORR120 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0174, 0.0225, -0.0078]
  [N231] STYLE_BETA250 = (ts_cov((returns - mkt_ret), (index_ret - mkt_ret), 250) / ((ts_std((index_ret - mkt_ret), 250) * ts_std((index_ret - mkt_ret), 250)) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0201, 0.0243, -0.0022]
  [N231] STYLE_SHIFT60_250 = (ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 60) - ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 250))  -> weak (mean |Rank IC| 0.0080 < 0.015); Rank IC [0.0074, 0.0058, 0.0109]
  [N232] VOL_FEEDBACK120 = ts_corr(delay(returns, 1), log(((volume + 1) / (delay(volume, 1) + 1))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0092, -0.0166, 0.0017]
  [N232] VOL_FEEDBACK_EXCESS120 = ts_corr(delay((returns - mkt_ret), 1), log(((dollar_volume + 1) / (delay(dollar_volume, 1) + 1))), 120)  -> weak (mean |Rank IC| 0.0039 < 0.015); Rank IC [-0.0019, -0.008, -0.0017]
  [N232] VOL_FEEDBACK_ASYM120 = (ts_corr(delay(max(returns, 0), 1), log(((volume + 1) / (delay(volume, 1) + 1))), 120) - ts_corr(delay(-(min(returns, 0)), 1), log(((volume + 1) / (delay(volume, 1) + 1))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0096, -0.0156, 0.0009]
  [N233] EXCESS_AUTOCORR120 = ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0057, -0.008, 0.0015]
  [N233] WEEKLY_AUTOCORR240 = ts_corr(ts_sum((returns - mkt_ret), 5), delay(ts_sum((returns - mkt_ret), 5), 5), 240)  -> weak (mean |Rank IC| 0.0050 < 0.015); Rank IC [-0.005, -0.003, -0.0071]
  [N233] VARIANCE_RATIO10_240 = (ts_std(ts_sum((returns - mkt_ret), 10), 240) / ((ts_std((returns - mkt_ret), 240) * 3.1623) + 1e-06))  -> weak (mean |Rank IC| 0.0065 < 0.015); Rank IC [-0.0033, -0.009, -0.0073]
  [N234] TREND_R2_SIGNED120 = (ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [0.0061, 0.0226, 0.0024]
  [N234] TREND_R2_SIGNED250 = (ts_rsquare(log(close), 250) * sign(ts_slope(log(close), 250)))  -> redundant (residual IC [0.0028, 0.0054, 0.002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0134, 0.0299, 0.0039]; long bp [1.81, 14.0, -0.9]; turnover 0.0
  [N234] TREND_RESI120_VOLADJ = (ts_resi(log(close), 120) / (ts_std(returns, 120) + 0.005))  -> accepted; Rank IC [-0.0231, -0.0233, -0.0205]; long bp [0.75, 3.17, 1.35]; turnover 0.034; residual IC [-0.0036, -0.0085, -0.003]
  [N235] MAXDD120_240 = ts_min(((close / ts_max(close, 120)) - 1), 120)  -> short_only (top-quintile excess {'y2019': -3.87, 'y2020': 0.85, 'y2021': 1.35} bp/day: no long-side signal); Rank IC [0.01, 0.0211, 0.0194]; long bp [-3.87, 0.85, 1.35]; turnover 0.001
  [N235] MAXDD_VOLADJ = (ts_min(((close / ts_max(close, 60)) - 1), 120) / (ts_std(returns, 180) + 0.005))  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [0.0088, 0.0134, 0.0078]
  [N235] WORST_EXCESS10_240 = ts_min(ts_sum((returns - mkt_ret), 10), 240)  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC [0.0079, 0.0129, 0.0147]
  [N236] LMSW_CORR120 = ts_corr(delay((returns * log(((volume + 1) / (ts_mean(volume, 60) + 1)))), 1), returns, 120)  -> weak (mean |Rank IC| 0.0070 < 0.015); Rank IC [-0.0026, -0.0111, -0.0073]
  [N236] LMSW_EXCESS120 = ts_corr(delay(((returns - mkt_ret) * log(((dollar_volume + 1) / (ts_mean(dollar_volume, 60) + 1)))), 1), (returns - mkt_ret), 120)  -> weak (mean |Rank IC| 0.0054 < 0.015); Rank IC [-0.0026, -0.0109, -0.0026]
  [N236] LMSW_GAP120 = (ts_corr(delay((returns * (volume > ts_mean(volume, 60))), 1), returns, 120) - ts_corr(delay((returns * (volume < ts_mean(volume, 60))), 1), returns, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0052, -0.0131, -0.0039]
  [N237] FIP_ID250 = (sign((delay(close, 20) - delay(close, 230))) * (delay(ts_mean((returns < 0), 210), 20) - delay(ts_mean((returns > 0), 210), 20)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0069, -0.0055, -0.004]
  [N237] FIP_EXCESS_ID250 = (sign(delay(ts_sum((returns - mkt_ret), 210), 20)) * (delay(ts_mean((returns < mkt_ret), 210), 20) - delay(ts_mean((returns > mkt_ret), 210), 20)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0115, 0.0175, -0.0008]
  [N237] FIP_ID120 = (sign((delay(close, 5) - delay(close, 125))) * (delay(ts_mean((returns < 0), 120), 5) - delay(ts_mean((returns > 0), 120), 5)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0032, -0.0084, 0.0044]
  [N238] SEASON_VOL_AHEAD = (delay(ts_std(returns, 20), 228) / (ts_std(returns, 250) + 0.001))  -> weak (mean |Rank IC| 0.0076 < 0.015); Rank IC [0.0103, 0.0077, 0.0048]
  [N238] SEASON_RANGE_AHEAD = (delay(ts_mean(((high / low) - 1), 20), 228) / (ts_mean(((high / low) - 1), 120) + 0.0001))  -> weak (mean |Rank IC| 0.0066 < 0.015); Rank IC [0.013, 0.0026, 0.0042]
  [N238] SEASON_IDIOVOL_AHEAD = (delay(ts_std((returns - mkt_ret), 20), 228) / (ts_std((returns - mkt_ret), 250) + 0.001))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0118, 0.0095, -0.0]
  [N239] MKTATTN_MINUS_VOLPERSIST = (rank(ts_corr(log((volume + 1)), abs(index_ret), 120)) - rank(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)))  -> unoriginal (structural similarity 1.00 with VOL_AUTOCORR120)
  [N239] MKTATTN60_MINUS_VOLCLUSTER = (rank(ts_corr(log((volume + 1)), abs(mkt_ret), 60)) - rank(ts_corr(abs(returns), delay(abs(returns), 1), 120)))  -> redundant (residual IC [-0.0024, 0.0039, 0.0005] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0294, 0.0228, 0.0137]; long bp [3.17, 7.81, -0.06]; turnover 0.017
  [N239] MKTATTN_LINGER120 = ts_corr(delay(abs(index_ret), 1), log(((volume + 1) / (delay(volume, 1) + 1))), 120)  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [-0.0201, -0.0079, -0.0085]
  [N240] MKTATTN_INFLECT60 = (ts_corr(log((volume + 1)), abs(index_ret), 60) - delay(ts_corr(log((volume + 1)), abs(index_ret), 60), 60))  -> redundant (residual IC [-0.0021, 0.0012, 0.0099] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0158, 0.0153, 0.0151]; long bp [1.45, 5.91, 3.72]; turnover 0.031
  [N240] STANDING_ON_BIGDAYS120 = ts_corr(ts_mean(rank(returns), 5), abs(mkt_ret), 120)  -> weak (mean |Rank IC| 0.0029 < 0.015); Rank IC [-0.0022, -0.0051, -0.0014]
  [N240] MKTATTN_MINUS_RANKSLOPE = (rank(ts_corr(log((volume + 1)), abs(index_ret), 120)) - rank(ts_slope(ts_mean(rank(returns), 5), 120)))  -> short_only (top-quintile excess {'y2019': -0.24, 'y2020': -1.91, 'y2021': 1.65} bp/day: no long-side signal); Rank IC [0.0262, 0.0162, 0.0198]; long bp [-0.24, -1.91, 1.65]; turnover 0.01

== Your task (round 25) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N193: Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves while others react to their own news; stocks whose v | factors: ['ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120)', 'ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120)', '(ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120) - ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120))']
   - 1 x mutate N145: Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration between consecutive qua | factors: ['(ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))', 'ts_slope(ts_mean(rank(returns), 10), 120)', '((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) / (ts_std(rank(returns), 120) + 0.01))']
   - 1 x crossover N62 x N193: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves wh]
   - 1 x crossover N62 x N145: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (rela]
   - 1 x crossover N193 x N33: [Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves wh] x [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus]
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
