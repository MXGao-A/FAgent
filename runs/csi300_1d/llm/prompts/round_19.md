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
  N141 (explore, parent R, round 15): Where volume trades inside the day's range (the VWAP location between low and high) shows whether buyers absorb supply n | tried 3, accepted 0, best |IC| 0.0085
      notes: VWAP location in the day's range flips at 60 days (2020 positive), and its 5-60 shift is negative every year but weak (0.0085). VWAP-in-range location is not a carrier, so prune.
  N142 (explore, parent R, round 15): How concentrated traded value is in a single day (attention spikes) and how the stock moved on those spike days are disc | tried 3, accepted 0, best |IC| 0.0173
      notes: The peak dollar-volume share repeats an earlier test. The peak age is negative every year (0.017) but redundant (residual 0.005 with the wrong sign), and peak-day excess is weak (0.012). Attention-spike timing is already in the volume features.
  N143 (explore, parent R, round 15): Listing age is a firm-maturity and information-environment variable: younger index members have less analyst coverage an | tried 3, accepted 0, best |IC| 0.0031
      notes: Listing age, young-stock excess and age minus liquidity all flip and are near zero (<0.01). Age carries no signal inside CSI 300, so prune.
  N144 (explore, parent R, round 15): On herding days, when market breadth is one-sided (almost all up or all down), prices move on flows, not on firm news; s | tried 3, accepted 0, best |IC| 0.0073
      notes: Herding-day excess and herding correlation flip, and the 250-day herding rank is weak and 2020-only. One-sided breadth days do not separate stocks, so prune.
  N145 (mutate, parent N62, round 15): Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration bet | tried 3, accepted 1, best |IC| 0.0148
      notes: The rank slope over 120 days was accepted (negative every year, residual mostly from 2020). The 60-day rank acceleration is just under the bar (0.0148), and the IR form is redundant. Rank inflection works only in smooth slope form.
  N146 (mutate, parent N33, round 15): Instead of how persistent trading is, the price impact per unit of trading (the change in Amihud illiquidity and the imp | tried 3, accepted 0, best |IC| 0.0122
      notes: The illiquidity shift is weak (0.007), signed volume impact flips, and the volume drought is negative every year but weak (0.012). Changes in price impact do not carry a stable signal.
  N147 (mutate, parent N9, round 15): Instead of the volatility level or regime, the efficiency of the price path (net move relative to total distance travell | tried 3, accepted 0, best |IC| 0.0070
      notes: Path efficiency is negative but weak (0.007), and the signed efficiency and VWAP-close path ratio flip. Path efficiency is mostly a trend-R2 variant, so prune.
  N148 (crossover, parent N9, round 15): A volatility regime shift matters when it is idiosyncratic, net of the market's own regime, and when the stock's correla | tried 3, accepted 0, best |IC| 0.0151
      notes: The idiosyncratic vol regime is negative every year but weak (0.011), range-shock correlation is weak, and the correlation shift repeats an earlier test. Net-of-market vol regime is a borderline ingredient.
  N149 (crossover, parent N33, round 15): Whether a stock's trading activity and volatility respond to market-wide moves or to its own news separates systematic a | tried 3, accepted 0, best |IC| 0.0202
      notes: Volume-market-move correlation is strong raw (0.034 in 2019) but short-only. Absolute co-movement and volume-breadth correlation are positive every year but weak. Systematic activity is a short-side signal.
  N150 (crossover, parent N3, round 15): Consistent outperformance is most informative when it holds in falling markets, or after removing the part of the return | tried 3, accepted 0, best |IC| 0.0099
      notes: Down-market and up-market hit rates flip, and the beta-adjusted hit rate is weak and 2020-only. Conditioning consistency on market direction does not help, so prune.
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
  N172 (explore, parent R, round 18): How the continuous session treats the overnight gap (filling it or extending it) reveals whether the gap came from infor | tried 3, accepted 0, best |IC| 0.0000
  N173 (explore, parent R, round 18): A stock's slow cross-sectional standing in where it closes against the day's volume-weighted price shows persistent end- | tried 3, accepted 0, best |IC| 0.0087
  N174 (explore, parent R, round 18): Closing exactly at the day's high or low is a discrete event flag of end-of-day order imbalance; how often it happens sh | tried 3, accepted 0, best |IC| 0.0043
  N175 (mutate, parent N62, round 18): Instead of annual and weekly recurrence, recurring flows at monthly and quarterly cycles (salary-driven fund subscriptio | tried 3, accepted 0, best |IC| 0.0138
  N176 (mutate, parent N145, round 18): Instead of the slope of average return standing, the position of current standing within its own history and the traject | tried 3, accepted 0, best |IC| 0.0053
  N177 (mutate, parent N33, round 18): Instead of the persistence of activity, the transmission of information between sessions (whether intraday or closing pr | tried 3, accepted 0, best |IC| 0.0069
  N178 (crossover, parent N5, round 18): Long-horizon strength is more durable when it is idiosyncratic, earned in falling markets or with low market beta, inste | tried 3, accepted 0, best |IC| 0.0074
  N179 (crossover, parent N145, round 18): The trajectory of cross-sectional standing is more informative when it is measured on the downside part of returns or te | tried 3, accepted 0, best |IC| 0.0121
  N180 (crossover, parent N33, round 18): Volatility clustering at the weekly scale, and whether abnormal volume leads volatility, separate information-driven vol | tried 3, accepted 0, best |IC| 0.0092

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
  delay(ts_median((returns - mkt_ret), 20), 228)
  log((high / low))
  log((volume + 1))
  ts_corr(returns, mkt_ret, 120)
  ts_mean(rank(returns), 10)
  ts_median((returns - mkt_ret), 20)

== Ledger: 540 candidates: unstable 214, weak 200, redundant 46, unoriginal 31, short_only 23, accepted 9, invalid 8, too_complex 4, empty 3, repeat 2 ==

== Previous round (18) ==
  [N171] CGO120 = ((close / (ts_sum((vwap * volume), 120) / (ts_sum(volume, 120) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0091, 0.0094, -0.0096]
  [N171] CGO250 = ((close / (ts_sum((vwap * volume), 250) / (ts_sum(volume, 250) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0025, 0.021, -0.0011]
  [N171] COST_BASIS_SHIFT20_250 = (((ts_sum((vwap * volume), 20) / (ts_sum(volume, 20) + 1)) / (ts_sum((vwap * volume), 250) / (ts_sum(volume, 250) + 1))) - 1)  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [0.0051, 0.0281, 0.0025]
  [N172] GAP_INTRADAY_CORR60 = ts_corr(((open - delay(close, 1)) / delay(close, 1)), ((close - open) / open), 60)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N172] GAP_REVERSAL_FREQ120 = ts_mean(((((open - delay(close, 1)) / delay(close, 1)) * ((close - open) / open)) < 0), 120)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N172] UP_GAP_FOLLOW120 = (ts_sum(where((((open - delay(close, 1)) / delay(close, 1)) > 0.01), ((close - open) / open), 0), 120) / (ts_sum((((open - delay(close, 1)) / delay(close, 1)) > 0.01), 120) + 1))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N173] CLOSE_VWAP_RANK_MEAN120 = ts_mean(rank((close / vwap)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0015, 0.0123, -0.002]
  [N173] OPEN_VWAP_RANK_MEAN120 = ts_mean(rank(((vwap - open) / open)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0016, 0.0155, 0.0122]
  [N173] UPPER_WICK_RANK_MEAN120 = ts_mean(rank(((high - max(open, close)) / open)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.003, 0.0117, -0.0161]
  [N174] CLOSE_AT_HIGH_FREQ60 = ts_mean(((high - close) < (0.002 * close)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0078, -0.0091, 0.0039]
  [N174] CLOSE_AT_LOW_FREQ60 = ts_mean(((close - low) < (0.002 * close)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.003, -0.0082, 0.0112]
  [N174] CLOSE_EXTREME_NET120 = ts_mean((((high - close) < (0.002 * close)) - ((close - low) < (0.002 * close))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0097, 0.009, -0.0033]
  [N175] MONTH_SEASON_RANK = ((delay(rank(returns), 19) + delay(rank(returns), 40)) + delay(rank(returns), 61))  -> weak (mean |Rank IC| 0.0059 < 0.015); Rank IC [0.0015, 0.0145, 0.0017]
  [N175] QUARTER_SEASON_RANK = ((delay(ts_mean(rank(returns), 5), 59) + delay(ts_mean(rank(returns), 5), 122)) + delay(ts_mean(rank(returns), 5), 185))  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [0.0195, 0.004, 0.018]
  [N175] WEEKDAY_GAP_SEASON = (((delay(((open - delay(close, 1)) / delay(close, 1)), 3) + delay(((open - delay(close, 1)) / delay(close, 1)), 8)) + delay(((open - delay(close, 1)) / delay(close, 1)), 13)) + delay(((open - delay(close, 1)) / delay(close, 1)), 18))  -> too_complex (size 47 / depth 8)
  [N176] STANDING_HIST_RANK240 = ts_rank(ts_mean(rank(returns), 10), 240)  -> redundant (residual IC [-0.0107, 0.0018, 0.0047] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0229, -0.0204, -0.0188]; long bp [0.94, 0.43, 4.05]; turnover 0.14
  [N176] OVERNIGHT_RANK_SLOPE120 = ts_slope(ts_mean(rank(((open - delay(close, 1)) / delay(close, 1))), 10), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0102, 0.0024, 0.0052]
  [N176] STANDING_TROUGH_AGE120 = ts_argmin(ts_mean(rank(returns), 10), 120)  -> weak (mean |Rank IC| 0.0053 < 0.015); Rank IC [0.0009, 0.0094, 0.0055]
  [N177] INTRA_TO_GAP_CORR120 = ts_corr(((open - delay(close, 1)) / delay(close, 1)), delay(((close - open) / open), 1), 120)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N177] GAP_AUTOCORR120 = ts_corr(((open - delay(close, 1)) / delay(close, 1)), delay(((open - delay(close, 1)) / delay(close, 1)), 1), 120)  -> weak (mean |Rank IC| 0.0069 < 0.015); Rank IC [-0.0044, -0.0038, -0.0124]
  [N177] CLOSEPRESS_TO_GAP_CORR120 = ts_corr(((open - delay(close, 1)) / delay(close, 1)), delay((close / vwap), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0003, -0.0063, -0.0129]
  [N178] DOWNMKT_EXCESS_MOM12_1 = delay(ts_mean(where((mkt_ret < 0), (returns - mkt_ret), 0), 230), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0061, 0.0095, 0.0119]
  [N178] HIGH52_LOW_BETA = (rank((close / ts_max(close, 250))) - rank((ts_cov(returns, mkt_ret, 120) / ((ts_std(mkt_ret, 120) * ts_std(mkt_ret, 120)) + 1e-06))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0016, 0.0134, 0.0105]
  [N178] IDIO_MOM12_1 = (rank(((delay(close, 20) / delay(close, 250)) - 1)) * rank((1 - ts_corr(returns, mkt_ret, 120))))  -> unoriginal (structural similarity 1.00 with MOM_250_20)
  [N179] DOWNSIDE_RANK_SLOPE120 = ts_slope(ts_mean(rank(min(returns, 0)), 10), 120)  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC [-0.0034, -0.0072, -0.0142]
  [N179] VOLSCALED_RANK_SLOPE120 = ts_slope(ts_mean(rank((returns / (ts_std(returns, 20) + 0.001))), 10), 120)  -> weak (mean |Rank IC| 0.0121 < 0.015); Rank IC [-0.0065, -0.0143, -0.0154]
  [N179] STANDING_TREND_R2 = (ts_rsquare(ts_mean(rank(returns), 10), 120) * sign(ts_slope(ts_mean(rank(returns), 10), 120)))  -> unoriginal (structural similarity 1.00 with RANK_SLOPE120)
  [N180] WEEKLY_VOL_PERSIST120 = ts_corr(ts_std(returns, 5), delay(ts_std(returns, 5), 5), 120)  -> weak (mean |Rank IC| 0.0057 < 0.015); Rank IC [-0.0012, -0.0129, -0.003]
  [N180] VOLUME_LEADS_VOL120 = ts_corr(abs(returns), delay((volume / ts_mean(volume, 60)), 1), 120)  -> weak (mean |Rank IC| 0.0092 < 0.015); Rank IC [-0.0094, -0.0174, -0.0009]
  [N180] RANGE_MINUS_RET_CLUSTER120 = (ts_corr(((high - low) / open), delay(((high - low) / open), 1), 120) - ts_corr(abs(returns), delay(abs(returns), 1), 120))  -> unoriginal (structural similarity 1.00 with RANGE)

== Your task (round 19) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N145: Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration between consecutive qua | factors: ['(ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))', 'ts_slope(ts_mean(rank(returns), 10), 120)', '((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) / (ts_std(rank(returns), 120) + 0.01))']
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x crossover N62 x N9: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain]
   - 1 x crossover N145 x N5: [Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (rela] x [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p]
   - 1 x crossover N145 x N3: [Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (rela] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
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
