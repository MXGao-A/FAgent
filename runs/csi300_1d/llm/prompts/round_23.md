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

== Hypothesis tree (most recent 40 nodes) ==
  N181 (explore, parent R, round 19): Market-relative returns earned on quiet, below-average-volume days reflect patient informed accumulation without attenti | tried 3, accepted 0, best |IC| 0.0046
      notes: Quiet-day excess is positive every year (0.010-0.026) but redundant (residual IC flips, near zero) and its long side is negative in 2019 and 2021. The rank versions flip in 2021. Conditioning on low-volume days does not add information, so prune.
  N182 (explore, parent R, round 19): The serial dependence of a stock's market-relative returns at daily and weekly scales shows whether its news is under-re | tried 3, accepted 0, best |IC| 0.0050
      notes: Daily, weekly and rank autocorrelations of excess returns are weak (<0.008) or flip. Serial dependence of relative returns is not a carrier, so prune.
  N183 (explore, parent R, round 19): How a year's move was earned matters (frog-in-the-pan): gains made through many small steady days persist, while gains c | tried 3, accepted 0, best |IC| 0.0057
      notes: Information-discreteness forms and return concentration all flip sign across years. Frog-in-the-pan does not hold stably in CSI 300, so prune.
  N184 (explore, parent R, round 19): Persistent intraday support, meaning dips during the session that are repeatedly bought back to close in the upper part  | tried 3, accepted 0, best |IC| 0.0091
      notes: 120-day rank means of close location, lower wick and open location flip, with 2020 opposite to the other years. Intraday support location is not a carrier, so prune.
  N185 (mutate, parent N62, round 19): Instead of calendar recurrence, a stock's loading on the spread between the cap-weighted benchmark and the equal-weighte | tried 3, accepted 0, best |IC| 0.0147
      notes: Style-spread loadings are positive in 2019-2020 (0.017-0.029) but flip in 2021. The cap-weighted versus equal-weighted spread is regime-dependent, so prune.
  N186 (mutate, parent N145, round 19): Instead of the trajectory of cross-sectional standing, a stock's distance from its own year-long log-price trend line me | tried 3, accepted 0, best |IC| 0.0144
      notes: Year-long trend residuals are negative every year (0.013-0.021) but redundant with the price-position features, and vol scaling makes them weak. Distance from trend line is already represented.
  N187 (mutate, parent N33, round 19): Instead of the persistence of trading activity, the year-long coupling between price level and volume (whether rising pr | tried 3, accepted 0, best |IC| 0.0095
      notes: Price-volume coupling over 250 days flips, and the rank form is weak (0.0095). Long-horizon price-volume coupling has no stable signal, so prune.
  N188 (crossover, parent N62, round 19): Annual recurrence applies to risk too: a stock's volatility and risk-adjusted excess return in the year-ago version of t | tried 3, accepted 0, best |IC| 0.0143
      notes: Seasonal IR is positive every year but just under the bar (0.0143). Seasonal vol ratio is weak and seasonal range rank flips. Year-ago risk adjustment is a borderline ingredient only.
  N189 (crossover, parent N145, round 19): Long-horizon relative strength is more informative through the shape of the relative-strength line: how close it is to i | tried 3, accepted 0, best |IC| 0.0061
      notes: RS-line gap to its high and peak age are weak or flip, and the standing IR is a copy of XS_RANK_MEAN120. Relative-strength line shape adds nothing, so prune.
  N190 (crossover, parent N145, round 19): Changes in cross-sectional standing are more telling when tied to market breadth: stocks whose standing improves on narr | tried 3, accepted 0, best |IC| 0.0036
      notes: Breadth-conditioned standing (correlation, narrow-day slope, selloff standing) all flip and are near zero. Tying standing to breadth does not work, so prune.
  N191 (explore, parent R, round 20): Price stickiness (the frequency of near-zero return days) measures neglect and trading frictions; neglected large caps e | tried 3, accepted 0, best |IC| 0.0067
      notes: Sticky-day frequencies (absolute and cross-sectional) flip sign, with 2020 opposite and only 2021 strong. Price stickiness is not a stable carrier in CSI 300, so prune.
  N192 (explore, parent R, round 20): Opening outside the previous day's full range (above its high or below its low) is a discrete information event; stocks  | tried 3, accepted 0, best |IC| 0.0095
      notes: Gap-up frequency flips. Net gap frequency is positive every year but weak (0.0095), and gap-up hold is weak. Opening outside the prior range is too rare to carry a signal, so prune.
  N193 (explore, parent R, round 20): Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves while others react to their own  | tried 3, accepted 1, best |IC| 0.0202
      notes: The attention-source gap was accepted (negative every year, residual negative every year). Market-attention correlation alone is strong (0.034 in 2019) but short-only, and idiosyncratic attention flips in 2021. The difference is the working form; the volume-ratio input is now over-used.
  N194 (explore, parent R, round 20): The memory of the largest attention spike in the past half-year matters: how concentrated volume was in one burst and ho | tried 3, accepted 0, best |IC| 0.0147
      notes: Volume peak share is negative every year with a good long side but redundant; peak age is negative every year just under the bar (0.0147). DV skew flips in 2021. Attention-burst memory is a borderline ingredient.
  N195 (mutate, parent N62, round 20): Instead of return seasonality, the annual recurrence of trading-activity shocks: a volume burst in the same window a yea | tried 3, accepted 0, best |IC| 0.0091
      notes: Year-ago volume shocks and peaks are positive every year but weak (<0.011), and the dollar-volume rank shift flips. Annual recurrence of activity is too weak, so prune.
  N196 (mutate, parent N145, round 20): Instead of the trajectory of return standing, the turnover dimension of momentum (Lee-Swaminathan): relative strength ea | tried 3, accepted 0, best |IC| 0.0049
      notes: Turnover-adjusted momentum forms are redundant with momentum features (residual flips) or unstable. Lee-Swaminathan turnover dimension adds nothing, so prune.
  N197 (mutate, parent N33, round 20): Instead of how persistent activity is, whether volume confirms price extremes: breakouts to new 20-day highs on heavy vo | tried 3, accepted 0, best |IC| 0.0056
      notes: Volume-confirmed breakouts and breakdowns all flip sign. Breakout confirmation by volume is not a carrier, so prune.
  N198 (crossover, parent N145, round 20): The inflection of cross-sectional standing is more telling when it is measured on market-direction-specific days: a stoc | tried 3, accepted 0, best |IC| 0.0065
      notes: Direction-specific standing shifts and the index-correlation trend are weak (<0.01). Market-direction conditioning of standing does not work, so prune.
  N199 (crossover, parent N62, round 20): Annual recurrence applies to market co-movement: how a stock behaved relative to the market in down and up markets durin | tried 3, accepted 0, best |IC| 0.0093
      notes: Year-ago down-market and breadth excess returns are positive every year but weak (<0.01), and the seasonal correlation gap flips. Seasonal co-movement is too weak, so prune.
  N200 (crossover, parent N9, round 20): Volatility regimes are more informative when they are split into systematic and idiosyncratic parts: a rise in idiosyncr | tried 3, accepted 0, best |IC| 0.0160
      notes: Idiosyncratic vol regime is negative every year (0.009-0.021) but short-only; idiosyncratic share is weak and the systematic shift was a repeat. Idiosyncratic vol splits flag losers, not winners.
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
  N212 (explore, parent R, round 22): Listing maturity: young index members still carry IPO and inclusion premiums and an uncertain investor base, while seaso | tried 3, accepted 0, best |IC| 0.0084
  N213 (explore, parent R, round 22): Noise ratio: when a stock's intraday range or intraday variance is large compared with its close-to-close volatility, li | tried 3, accepted 0, best |IC| 0.0071
  N214 (explore, parent R, round 22): Crash sensitivity: stocks that fall together with the market on its bad days carry downside risk that investors dislike. | tried 3, accepted 0, best |IC| 0.0095
  N215 (mutate, parent N62, round 22): Instead of calendar recurrence, delayed price response to market news (the Hou-Moskowitz price delay): stocks whose retu | tried 3, accepted 0, best |IC| 0.0171
  N216 (mutate, parent N193, round 22): Instead of what drives volume, market depth: whether traded value comes with an expanding price range (thin book, impact | tried 3, accepted 0, best |IC| 0.0100
  N217 (mutate, parent N145, round 22): Instead of the trajectory of return standing, the trajectory of attention standing: a stock whose cross-sectional traded | tried 3, accepted 0, best |IC| 0.0119
  N218 (crossover, parent N62, round 22): Annual seasonal strength is more reliable when it is abnormal relative to the stock's year-long standing and when the st | tried 3, accepted 0, best |IC| 0.0130
  N219 (crossover, parent N193, round 22): Volume that keeps reacting to idiosyncratic news on the following days (lingering, persistent attention), as opposed to  | tried 3, accepted 0, best |IC| 0.0145
  N220 (crossover, parent N145, round 22): The persistence of cross-sectional standing matters as well as its trajectory: stocks whose weekly relative strength is  | tried 3, accepted 0, best |IC| 0.0133

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((delay(close, 20) / delay(close, 250)) - 1)
  ((high - low) / close)
  ((high / low) - 1)
  ((open - delay(close, 1)) / delay(close, 1))
  (abs(returns) / (dollar_volume + 1))
  (delay(close, 20) / delay(close, 250))
  (open - delay(close, 1))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((age + 1))
  ts_corr(returns, mkt_ret, 120)
  ts_mean(rank(returns), 10)
  ts_mean(rank(returns), 20)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 660 candidates: unstable 272, weak 240, redundant 54, unoriginal 35, short_only 28, accepted 10, invalid 9, too_complex 4, empty 4, repeat 4 ==

== Previous round (22) ==
  [N211] MAX_EXCESS20 = ts_max((returns - mkt_ret), 20)  -> short_only (top-quintile excess {'y2019': -1.65, 'y2020': -4.54, 'y2021': 0.81} bp/day: no long-side signal); Rank IC [-0.0247, -0.0111, -0.0239]; long bp [-1.65, -4.54, 0.81]; turnover 0.037
  [N211] UPTAIL_VOL_RATIO60 = (ts_quantile(returns, 60, 0.9) / (ts_std(returns, 60) + 0.001))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0064, 0.0116, -0.0123]
  [N211] TAIL_ASYM120 = (ts_quantile(returns, 120, 0.95) + ts_quantile(returns, 120, 0.05))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0063, 0.0003, -0.0147]
  [N212] LOG_AGE = log((age + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0042, -0.0016, 0.0056]
  [N212] AGE_MINUS_RISK = (rank(log((age + 1))) - rank(ts_std(returns, 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0088, -0.0014, 0.0178]
  [N212] AGE_X_STANDING = (rank(log((age + 1))) * ts_mean(rank(returns), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0066, -0.0063, 0.0024]
  [N213] RANGE_TO_CLOSEVOL60 = (ts_mean(((high - low) / close), 60) / (ts_std(returns, 60) + 0.001))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.003, 0.0091, 0.0017]
  [N213] VARIANCE_RATIO5_120 = (ts_std(((close / delay(close, 5)) - 1), 120) / ((ts_std(returns, 120) * 2.236) + 0.0001))  -> weak (mean |Rank IC| 0.0060 < 0.015); Rank IC [-0.0064, -0.0112, -0.0005]
  [N213] INTRADAY_VAR_SHARE60 = (ts_std((close / open), 60) / (ts_std(returns, 60) + 0.001))  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC [-0.0072, -0.0067, -0.0075]
  [N214] CRASH_COEXCEED120 = (ts_mean(((returns < -0.03) * (mkt_ret < -0.015)), 120) / (ts_mean((mkt_ret < -0.015), 120) + 0.01))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0017, 0.0089, -0.0168]
  [N214] DOWN_UP_CORR_GAP120 = (ts_corr(returns, min(index_ret, 0), 120) - ts_corr(returns, max(index_ret, 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0135, 0.0111, -0.0109]
  [N214] EXCESS_LEFT_TAIL120 = ts_quantile((returns - mkt_ret), 120, 0.05)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0085, -0.0011, 0.0211]
  [N215] LAG_MKT_CORR120 = ts_corr(returns, delay(mkt_ret, 1), 120)  -> weak (mean |Rank IC| 0.0093 < 0.015); Rank IC [-0.0196, -0.0068, -0.0016]
  [N215] DELAY_GAP_INDEX120 = (ts_corr(returns, (delay(index_ret, 1) + delay(index_ret, 2)), 120) - ts_corr(returns, index_ret, 120))  -> short_only (top-quintile excess {'y2019': 3.6, 'y2020': -4.55, 'y2021': -4.39} bp/day: no long-side signal); Rank IC [-0.0333, -0.0128, -0.0052]; long bp [3.6, -4.55, -4.39]; turnover 0.004
  [N215] LAG_BREADTH_RANK_CORR120 = ts_corr(rank(returns), delay(mkt_breadth, 1), 120)  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC [-0.0206, -0.0054, -0.0068]
  [N216] DEPTH_CORR60 = ts_corr(log(dollar_volume), ((high - low) / close), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0002, -0.0205, -0.001]
  [N216] DEPTH_RANK_CORR120 = ts_corr(rank(dollar_volume), rank(((high - low) / close)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0078, -0.0206, 0.0076]
  [N216] DEPTH_SHIFT = ((ts_mean(((high - low) / close), 20) / ts_mean(((high - low) / close), 120)) - (ts_mean(dollar_volume, 20) / ts_mean(dollar_volume, 120)))  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [0.0071, 0.0041, 0.0188]
  [N217] DV_STANDING_SLOPE120 = ts_slope(ts_mean(rank(dollar_volume), 20), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0026, 0.0046, -0.005]
  [N217] DV_STANDING_SHIFT20_250 = (ts_mean(rank(dollar_volume), 20) - ts_mean(rank(dollar_volume), 250))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [-0.0173, -0.0047, -0.0137]
  [N217] DV_STANDING_ACCEL = (ts_mean(rank(dollar_volume), 60) - delay(ts_mean(rank(dollar_volume), 60), 60))  -> weak (mean |Rank IC| 0.0036 < 0.015); Rank IC [-0.0031, -0.0023, -0.0055]
  [N218] SEASON_ABNORMAL_RANK = (delay(ts_mean(rank(returns), 20), 228) - ts_mean(rank(returns), 250))  -> unoriginal (structural similarity 1.00 with ANNUAL_SEASON_RANK)
  [N218] SEASON_X_HIGH52 = (rank(delay(ts_mean(rank(returns), 20), 228)) * rank((close / ts_max(close, 250))))  -> unoriginal (structural similarity 1.00 with ANNUAL_SEASON_RANK)
  [N218] SEASON_EXCESS_X_TRENDFIT = (delay(ts_mean((returns - mkt_ret), 20), 228) * ts_rsquare(close, 120))  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [0.0108, 0.0169, 0.0112]
  [N219] LAGGED_IDIO_ATTN120 = ts_corr((dollar_volume / ts_mean(dollar_volume, 60)), delay(signed_power((returns - mkt_ret), 2), 1), 120)  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [-0.0182, -0.0204, -0.0048]
  [N219] DV_PERSIST_MINUS_MKT120 = (ts_corr((dollar_volume / ts_mean(dollar_volume, 20)), delay((dollar_volume / ts_mean(dollar_volume, 20)), 1), 120) - ts_corr((dollar_volume / ts_mean(dollar_volume, 20)), abs(index_ret), 120))  -> redundant (residual IC [-0.0118, 0.0064, -0.0098] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0386, -0.0217, -0.0111]; long bp [2.75, 4.32, -0.35]; turnover 0.007
  [N219] IDIO_VOL_CLUSTER120 = ts_corr(signed_power((returns - mkt_ret), 2), delay(signed_power((returns - mkt_ret), 2), 1), 120)  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [-0.0101, -0.0139, -0.0017]
  [N220] STANDING_AUTOCORR120 = ts_corr(ts_mean(rank(returns), 5), delay(ts_mean(rank(returns), 5), 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0067, 0.0071, 0.0013]
  [N220] STANDING_SLOPE_X_DVSTABLE = (ts_slope(ts_mean(rank(returns), 20), 120) * (1 - ts_std(rank(dollar_volume), 60)))  -> weak (mean |Rank IC| 0.0133 < 0.015); Rank IC [-0.0094, -0.0121, -0.0184]
  [N220] STANDING_SIGN_PERSIST60 = ts_mean(((rank(returns) > 0.5) * (delay(rank(returns), 1) > 0.5)), 60)  -> empty (constant or mostly missing on the training period)

== Your task (round 23) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N193: Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves while others react to their own news; stocks whose v | factors: ['ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120)', 'ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120)', '(ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120) - ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120))']
   - 1 x mutate N145: Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration between consecutive qua | factors: ['(ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))', 'ts_slope(ts_mean(rank(returns), 10), 120)', '((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) / (ts_std(rank(returns), 120) + 0.01))']
   - 1 x crossover N62 x N9: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain]
   - 1 x crossover N193 x N9: [Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves wh] x [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain]
   - 1 x crossover N193 x N145: [Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves wh] x [Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (rela]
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
