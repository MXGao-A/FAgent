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

== Library: 29 factors in 16 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N151 (explore, parent R, round 16): Price-limit events (closing at limit up or limit down) are discrete attention and constraint shocks in A-shares. Their h | tried 3, accepted 0, best |IC| 0.0110
      notes: Limit-event counts and post-limit-up excess are negative every year but weak (0.003-0.011). The limit-down recency form is near zero. Limit flags are rare inside CSI 300, so they serve only as a conditioning ingredient, not as a carrier.
  N152 (explore, parent R, round 16): Systematic skewness (coskewness with the market, and downside versus upside beta asymmetry) is a priced risk that invest | tried 3, accepted 0, best |IC| 0.0061
      notes: Coskewness flips (2020 negative), the beta-gap form is too complex (47 nodes), and the crash-day form is invalid because its look-back is 500 days. Systematic skewness gives no valid stable form, so prune.
  N153 (explore, parent R, round 16): The shape of the past year's drawdown (how deep the largest fall was, and whether the trough came before or after the pe | tried 3, accepted 0, best |IC| 0.0168
      notes: Max drawdown over 120 days is positive every year (0.010-0.021) but short-only, with a negative long side in 2019. Extreme ordering and depth times recovery are weak. Drawdown shape works for avoiding losers, not for picking winners.
  N154 (explore, parent R, round 16): A stock's share of index-wide trading attention (its cross-sectional dollar-volume standing) shifts slowly as investors  | tried 3, accepted 0, best |IC| 0.0173
      notes: The DV-rank shift is negative every year (0.015-0.023) but short-only, and DV-rank stability is redundant. Attention-share changes mostly flag losers and are already in the volume features.
  N155 (mutate, parent N62, round 16): Instead of calendar recurrence, a stock's market-relative performance in high-volatility market regimes, compared with c | tried 3, accepted 0, best |IC| 0.0107
      notes: Stress-regime excess flips, the stress-calm gap is negative every year but weak (0.0107), and the 250-day form is invalid because of nested look-back. Regime-conditioned excess is a borderline ingredient.
  N156 (mutate, parent N145, round 16): Instead of the trajectory of return standing, the trajectory of a stock's cross-sectional standing in volatility and liq | tried 3, accepted 0, best |IC| 0.0060
      notes: Rank slopes of range, DV and absolute return are weak or flip (<0.008). The slope carrier only works on return standing, not on volatility or liquidity standing, so prune.
  N157 (mutate, parent N33, round 16): Instead of how persistent trading activity is, its directional split (the share of traded value done on days the stock b | tried 3, accepted 0, best |IC| 0.0076
      notes: The up-day DV share flips at 60 days. Its 20-120 shift is negative every year (0.015-0.022) but fully redundant. The directional volume split repeats the price-volume features.
  N158 (crossover, parent N145, round 16): A slow change in cross-sectional return standing is more informative when the stock's volatility regime is calm, because | tried 3, accepted 0, best |IC| 0.0104
      notes: Calm-regime versions of the rank slope are structural copies of RANK_SLOPE120. The low-vol acceleration gate is weak (0.0104). Multiplying or adding a vol term does not create a new factor, so a vol-related ingredient has to enter inside the rank.
  N159 (crossover, parent N62, round 16): Year-ago seasonal strength, measured with the robust median excess return, and long-horizon 12-1 momentum confirm each o | tried 3, accepted 0, best |IC| 0.0034
      notes: Combining the seasonal median with 12-1 momentum gives copies of MOM_250_20, and the trend-position product is near zero. Seasonality and long momentum do not confirm each other, so prune.
  N160 (crossover, parent N62, round 16): A stock's standing in the year-ago version of the coming window, compared with its current standing trend, combines recu | tried 3, accepted 0, best |IC| 0.0014
      notes: The year-ago 40-day standing minus current standing keeps its sign (0.008-0.020) but its residual flips. The rank-combination forms are copies. Seasonal standing against current standing is redundant with reversal features.
  N161 (explore, parent R, round 17): Overnight returns (close to next open) and intraday returns (open to close) come from different investor clienteles in A | tried 3, accepted 1, best |IC| 0.0066
      notes: The 120-day overnight rank mean was accepted (positive every year, residual 0.005-0.008). Intraday minus overnight is a structural copy of ROC0, and the overnight-market correlation flips in 2021. Overnight standing works as a slow cross-sectional rank, not as a market link.
  N162 (explore, parent R, round 17): The asymmetry of the tails of a stock's market-relative daily returns (big up days versus big down days) captures lotter | tried 3, accepted 0, best |IC| 0.0183
      notes: Tail asymmetry and downtail depth flip sign. Max excess relative to its own tail is negative every year (0.015-0.020) but short-only. Tail shape of excess returns flags losers only, so prune.
  N163 (explore, parent R, round 17): Failed breakouts, where the day's high pierces a recent resistance level but the close falls back below it, flag supply  | tried 3, accepted 0, best |IC| 0.0109
      notes: The failed-breakout frequency is positive every year but weak (0.011, mostly from 2020). Held-minus-failed and failed-breakdown flip. Breakout-failure events are too rare in CSI 300 to carry a signal, so prune.
  N164 (explore, parent R, round 17): Price delay: stocks whose returns respond to the benchmark with a lag, not on the same day, are slow to incorporate mark | tried 3, accepted 0, best |IC| 0.0140
      notes: Price delay and index-lag correlation are negative every year but weak (0.011-0.014), and the lag-excess loading is weaker. Slow incorporation of market news is a borderline ingredient, not a carrier.
  N165 (mutate, parent N62, round 17): Instead of the seasonality of close-to-close returns, recurring annual events (dividend gaps, shareholder meetings, earn | tried 3, accepted 0, best |IC| 0.0120
      notes: Seasonal intraday is a copy of ROC0. Seasonal overnight is positive every year but weak (0.012), and seasonal limit events are weak. Annual recurrence of event-type fields does not pass the bar on its own.
  N166 (mutate, parent N145, round 17): Instead of the trajectory of average cross-sectional standing, the shape of its distribution matters: how often a stock  | tried 3, accepted 0, best |IC| 0.0074
      notes: Extreme-decile frequency and the top-minus-bottom split flip (2020 opposite), and median-minus-mean rank is a copy of XS_RANK_MEAN120. The shape of the rank distribution adds nothing, so prune.
  N167 (mutate, parent N33, round 17): Instead of how persistent trading is, market depth (traded value absorbed per unit of price range) and its change measur | tried 3, accepted 0, best |IC| 0.0142
      notes: The depth rank (liquidity minus range rank) is positive every year but just under the bar (0.0142). The depth shift and suspension counts are weak. Level of market depth is a borderline ingredient; its change is not.
  N168 (crossover, parent N145, round 17): A change in cross-sectional standing means more when the standing is measured on volatility-scaled returns, so that the  | tried 3, accepted 0, best |IC| 0.0103
      notes: The vol-adjusted rank acceleration is negative every year with a good long side in 2021, but its residual is near zero. Range-netted rank slope flips and standing-vol correlation is weak. Vol scaling inside the rank does not add new information.
  N169 (crossover, parent N9, round 17): Long-horizon trend strength is more reliable when it is earned with low or falling volatility: a risk-adjusted trend and | tried 3, accepted 0, best |IC| 0.0144
      notes: Excess IR with a 20-day skip flips in 2021. Trend R2 times vol contraction is weak (0.012), and 52-week high minus vol regime is redundant. Risk-adjusted long trends are already in the momentum features.
  N170 (crossover, parent N62, round 17): The inflection of cross-sectional standing recurs annually: a stock whose standing accelerated in the year-ago version o | tried 3, accepted 0, best |IC| 0.0009
      notes: Year-ago rank slope and rank change flip in 2021, and the seasonal-minus-trend form is a copy. Annual recurrence of standing inflection has no signal, so prune.
  N171 (explore, parent R, round 18): Investors anchor on their purchase price: the gap between the current price and the volume-weighted average cost basis o | tried 3, accepted 0, best |IC| 0.0119
      notes: Capital-gains overhang at 120 and 250 days flips sign, and only 2020 is positive. The 20-250 cost-basis shift is positive every year but weak (0.012) and comes mostly from 2020. Anchoring on VWAP cost basis does not carry a stable signal, so prune.
  N172 (explore, parent R, round 18): How the continuous session treats the overnight gap (filling it or extending it) reveals whether the gap came from infor | tried 3, accepted 0, best |IC| 0.0000
      notes: Every gap-fill and gap-extension form is a structural copy of ROC0 because it uses the over-used gap and intraday sub-formulas. This node cannot be expressed without them, so prune.
  N173 (explore, parent R, round 18): A stock's slow cross-sectional standing in where it closes against the day's volume-weighted price shows persistent end- | tried 3, accepted 0, best |IC| 0.0087
      notes: 120-day rank means of close/vwap, vwap-open and upper wick all flip sign, with 2020 opposite to the other years. Slow standing in VWAP-relative closing pressure is not a carrier, so prune.
  N174 (explore, parent R, round 18): Closing exactly at the day's high or low is a discrete event flag of end-of-day order imbalance; how often it happens sh | tried 3, accepted 0, best |IC| 0.0043
      notes: Frequencies of closing at the high, at the low, and their difference flip sign and are near zero (<0.01). Close-at-extreme event flags carry no signal in CSI 300, so prune.
  N175 (mutate, parent N62, round 18): Instead of annual and weekly recurrence, recurring flows at monthly and quarterly cycles (salary-driven fund subscriptio | tried 3, accepted 0, best |IC| 0.0138
      notes: Quarterly seasonal rank is positive every year but weak (0.0138; 2020 only 0.004). The monthly form is weak, and the weekday gap form is too complex. Quarterly recurrence is a borderline ingredient.
  N176 (mutate, parent N145, round 18): Instead of the slope of average return standing, the position of current standing within its own history and the traject | tried 3, accepted 0, best |IC| 0.0053
      notes: Standing history rank is strongly negative every year (about 0.02) but redundant with the reversal features. Trough age is weak, and the overnight rank slope flips. Position within the standing history is already in the standard features.
  N177 (mutate, parent N33, round 18): Instead of the persistence of activity, the transmission of information between sessions (whether intraday or closing pr | tried 3, accepted 0, best |IC| 0.0069
      notes: Gap autocorrelation is negative every year but weak (0.007). The intraday-to-gap form is a ROC0 copy, and the close-pressure transmission flips. Cross-session transmission is not a carrier, so prune.
  N178 (crossover, parent N5, round 18): Long-horizon strength is more durable when it is idiosyncratic, earned in falling markets or with low market beta, inste | tried 3, accepted 0, best |IC| 0.0074
      notes: Down-market excess momentum and high-52 minus beta flip in 2019, and idiosyncratic momentum is a copy of MOM_250_20. Idiosyncratic long-horizon strength adds nothing, so prune.
  N179 (crossover, parent N145, round 18): The trajectory of cross-sectional standing is more informative when it is measured on the downside part of returns or te | tried 3, accepted 0, best |IC| 0.0121
      notes: Downside and vol-scaled rank slopes are negative every year but weak (0.008 and 0.012), and the R2-signed slope is a copy. The slope carrier works only on raw return rank.
  N180 (crossover, parent N33, round 18): Volatility clustering at the weekly scale, and whether abnormal volume leads volatility, separate information-driven vol | tried 3, accepted 0, best |IC| 0.0092
      notes: Weekly vol persistence and volume-leads-vol are weak (<0.01), and the range-minus-return clustering form is a RANGE copy. Weekly-scale clustering is not informative, so prune.
  N181 (explore, parent R, round 19): Market-relative returns earned on quiet, below-average-volume days reflect patient informed accumulation without attenti | tried 3, accepted 0, best |IC| 0.0046
  N182 (explore, parent R, round 19): The serial dependence of a stock's market-relative returns at daily and weekly scales shows whether its news is under-re | tried 3, accepted 0, best |IC| 0.0050
  N183 (explore, parent R, round 19): How a year's move was earned matters (frog-in-the-pan): gains made through many small steady days persist, while gains c | tried 3, accepted 0, best |IC| 0.0057
  N184 (explore, parent R, round 19): Persistent intraday support, meaning dips during the session that are repeatedly bought back to close in the upper part  | tried 3, accepted 0, best |IC| 0.0091
  N185 (mutate, parent N62, round 19): Instead of calendar recurrence, a stock's loading on the spread between the cap-weighted benchmark and the equal-weighte | tried 3, accepted 0, best |IC| 0.0147
  N186 (mutate, parent N145, round 19): Instead of the trajectory of cross-sectional standing, a stock's distance from its own year-long log-price trend line me | tried 3, accepted 0, best |IC| 0.0144
  N187 (mutate, parent N33, round 19): Instead of the persistence of trading activity, the year-long coupling between price level and volume (whether rising pr | tried 3, accepted 0, best |IC| 0.0095
  N188 (crossover, parent N62, round 19): Annual recurrence applies to risk too: a stock's volatility and risk-adjusted excess return in the year-ago version of t | tried 3, accepted 0, best |IC| 0.0143
  N189 (crossover, parent N145, round 19): Long-horizon relative strength is more informative through the shape of the relative-strength line: how close it is to i | tried 3, accepted 0, best |IC| 0.0061
  N190 (crossover, parent N145, round 19): Changes in cross-sectional standing are more telling when tied to market breadth: stocks whose standing improves on narr | tried 3, accepted 0, best |IC| 0.0036

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((high - low) / close)
  ((high - low) / vwap)
  ((high / low) - 1)
  ((open - delay(close, 1)) / delay(close, 1))
  (abs(returns) / (dollar_volume + 1))
  (open - delay(close, 1))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))
  ts_mean(rank(returns), 10)
  ts_mean(rank(returns), 20)
  ts_median((returns - mkt_ret), 20)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 570 candidates: unstable 233, weak 207, redundant 49, unoriginal 32, short_only 23, accepted 9, invalid 8, too_complex 4, empty 3, repeat 2 ==

== Previous round (19) ==
  [N181] QUIET_DAY_EXCESS120 = ts_mean(where((volume < ts_mean(volume, 20)), (returns - mkt_ret), 0), 120)  -> redundant (residual IC [0.0012, -0.0013, -0.0028] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0158, 0.0263, 0.0099]; long bp [-1.47, 7.32, -1.42]; turnover 0.008
  [N181] QUIET_DAY_RANK120 = ts_mean(where((volume < ts_mean(volume, 20)), rank(returns), 0.5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0019, 0.0193, -0.0074]
  [N181] QUIET_MINUS_LOUD_RANK120 = (ts_mean(where((volume < ts_mean(volume, 20)), rank(returns), 0.5), 120) - ts_mean(where((volume > ts_mean(volume, 20)), rank(returns), 0.5), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0031, 0.0113, -0.0113]
  [N182] EXCESS_AUTOCORR120 = ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0057, -0.008, 0.0015]
  [N182] WEEKLY_EXCESS_AUTOCORR240 = ts_corr(ts_sum((returns - mkt_ret), 5), delay(ts_sum((returns - mkt_ret), 5), 5), 240)  -> weak (mean |Rank IC| 0.0050 < 0.015); Rank IC [-0.005, -0.003, -0.0071]
  [N182] RANK_AUTOCORR120 = ts_corr(rank(returns), delay(rank(returns), 1), 120)  -> weak (mean |Rank IC| 0.0031 < 0.015); Rank IC [0.0019, 0.0026, 0.0047]
  [N183] INFO_DISCRETENESS240 = (sign(ts_sum(returns, 240)) * (ts_mean((returns < 0), 240) - ts_mean((returns > 0), 240)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0105, -0.009, -0.0082]
  [N183] EXCESS_DISCRETENESS240 = (sign(ts_sum((returns - mkt_ret), 240)) * (ts_mean((returns < mkt_ret), 240) - ts_mean((returns > mkt_ret), 240)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0076, 0.0144, -0.0049]
  [N183] RETURN_CONCENTRATION120 = (ts_max(returns, 120) / (ts_sum(abs(returns), 120) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0014, -0.0074, 0.0051]
  [N184] CLOSE_LOC_RANK_MEAN120 = ts_mean(rank(((close - low) / ((high - low) + (0.001 * close)))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.005, 0.0176, -0.0049]
  [N184] LOWER_WICK_RANK_MEAN120 = ts_mean(rank(((min(open, close) - low) / open)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0062, 0.0107, -0.0187]
  [N184] OPEN_LOC_RANK_MEAN120 = ts_mean(rank(((open - low) / ((high - low) + (0.001 * close)))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0001, -0.0139, -0.0136]
  [N185] STYLE_SPREAD_CORR120 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0174, 0.0225, -0.0078]
  [N185] INDEX_VS_POOL_CORR60 = (ts_corr(returns, index_ret, 60) - ts_corr(returns, mkt_ret, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.024, 0.0243, -0.0042]
  [N185] STYLE_UP_EXCESS120 = ts_mean(where((index_ret > mkt_ret), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0167, 0.0287, -0.0036]
  [N186] TREND_RESI250 = ts_resi(log(close), 250)  -> redundant (residual IC [0.0086, -0.0026, -0.002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0166, -0.0162, -0.0135]; long bp [0.26, 3.91, 4.92]; turnover 0.019
  [N186] TREND_RESI_Z250 = (ts_resi(log(close), 250) / ((ts_std(returns, 60) * 8) + 0.01))  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [-0.0172, -0.0129, -0.013]
  [N186] VWAP_TREND_RESI120 = ts_resi(log(vwap), 120)  -> redundant (residual IC [0.0014, -0.0014, -0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0206, -0.0208, -0.0191]; long bp [0.25, 2.85, 2.26]; turnover 0.028
  [N187] PV_CORR250 = ts_corr(close, volume, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0006, -0.0172, 0.0133]
  [N187] RET_DV_RANK_CORR250 = ts_corr(rank(returns), rank(dollar_volume), 250)  -> weak (mean |Rank IC| 0.0095 < 0.015); Rank IC [-0.0188, -0.0042, -0.0054]
  [N187] SMOOTH_PV_CORR230 = ts_corr(ts_mean(close, 20), ts_mean(volume, 20), 230)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0055, -0.01, 0.0121]
  [N188] SEASONAL_VOL_RATIO = (delay(ts_std(returns, 20), 228) / (ts_std(returns, 240) + 0.001))  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC [0.0107, 0.0084, 0.0053]
  [N188] SEASONAL_IR = (delay(ts_sum((returns - mkt_ret), 20), 228) / (delay(ts_std(returns, 20), 228) + 0.005))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.0134, 0.0173, 0.0122]
  [N188] SEASONAL_RANGE_RANK = delay(ts_mean(rank((high / low)), 20), 228)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.007, 0.0076, -0.0153]
  [N189] RS_HIGH_GAP250 = (ts_sum((returns - mkt_ret), 60) - ts_max(ts_sum((returns - mkt_ret), 60), 190))  -> weak (mean |Rank IC| 0.0061 < 0.015); Rank IC [-0.0135, -0.0039, -0.001]
  [N189] RS_PEAK_AGE230 = ts_argmax(ts_sum((returns - mkt_ret), 20), 230)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0141, -0.0051, 0.0011]
  [N189] STANDING_IR120 = ((ts_mean(rank(returns), 120) - 0.5) / (ts_std(ts_mean(rank(returns), 20), 100) + 0.01))  -> unoriginal (structural similarity 1.00 with XS_RANK_MEAN120)
  [N190] STANDING_BREADTH_CORR120 = ts_corr(ts_mean(rank(returns), 5), ts_mean(mkt_breadth, 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0034, -0.0014, -0.0127]
  [N190] NARROW_DAY_RANK_SLOPE120 = ts_slope(ts_mean(where((mkt_breadth < 0.5), rank(returns), 0.5), 20), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0049, -0.0033, -0.0044]
  [N190] SELLOFF_STANDING120 = ts_mean(where((mkt_breadth < 0.3), rank(returns), 0.5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0085, 0.0077, 0.0012]

== Your task (round 20) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N145: Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration between consecutive qua | factors: ['(ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))', 'ts_slope(ts_mean(rank(returns), 10), 120)', '((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) / (ts_std(rank(returns), 120) + 0.01))']
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x crossover N145 x N3: [Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (rela] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N62 x N3: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N9 x N3: [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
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
