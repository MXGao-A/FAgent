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
  N131 (explore, parent R, round 14): Stocks differ in their loading on the spread between the cap-weighted benchmark and the equal-weighted pool (the large-c | tried 3, accepted 0, best |IC| 0.0141
      notes: Index-tilt correlation and beta are positive in 2019-2020 (0.017-0.025) but flip in 2021, and index-lag-day excess also flips. Loading on the large-cap versus equal-weight spread depends on the regime, so prune.
  N132 (explore, parent R, round 14): The serial correlation of a stock's own market-relative daily returns measures whether its price impact is transient (ne | tried 3, accepted 0, best |IC| 0.0060
      notes: Excess-return autocorrelation flips at lag 1 and is weak at the 5-day scale (0.006). The conditional reversal is near zero. Serial correlation of excess returns has no stable signal, so prune.
  N133 (explore, parent R, round 14): Days when the benchmark and market breadth diverge (the index rises on narrow breadth, or falls while most stocks rise)  | tried 3, accepted 0, best |IC| 0.0132
      notes: Excess returns on index-breadth divergence days are strong in 2019-2020 but flip in 2021 in all three forms. Divergence-day conditioning is a regime effect, so prune.
  N134 (explore, parent R, round 14): The lead-lag link between abnormal volume and the next day's market-relative return measures whether a stock's volume ca | tried 3, accepted 0, best |IC| 0.0123
      notes: Volume-return lead-lag correlations flip in 2021 or are near zero. Lead-lag between abnormal volume and excess return is not usable, so prune.
  N135 (mutate, parent N62, round 14): Instead of return recurrence, recurring weekly attention and activity cycles (volume, range and liquidity standing on th | tried 3, accepted 0, best |IC| 0.0020
      notes: Weekday volume recurrence is near zero (0.002), the range version is too complex, and weekday DV-rank recurrence is redundant, with a residual that flips. Weekly activity cycles carry no new information, so prune.
  N136 (mutate, parent N33, round 14): Instead of how persistent volume is, where the volume trades within the day's range matters: volume-weighted close locat | tried 3, accepted 0, best |IC| 0.0147
      notes: CMF minus CLV is negative every year and just under the bar (0.0147), while plain CMF flips. The gap between volume-weighted and plain close location is a borderline ingredient.
  N137 (mutate, parent N9, round 14): Instead of the volatility regime, the noise in where the close prints relative to the day's VWAP measures closing-auctio | tried 3, accepted 0, best |IC| 0.0135
      notes: Close-to-VWAP noise (std) is negative every year but weak (0.0135), and the close-VWAP mean and noise share flip. Closing-print noise is a borderline ingredient only.
  N138 (crossover, parent N33, round 14): Consistent cross-sectional outperformance is most informative when it does not come with persistent, crowded trading. St | tried 3, accepted 0, best |IC| 0.0028
      notes: Hit rate minus volume-rank persistence is redundant, the quiet top-rank frequency is empty, and the persistence times hit-rate form flips. Prune crowding-conditioned consistency.
  N139 (crossover, parent N62, round 14): Year-ago seasonal strength, measured robustly with the median excess return, is more reliable for stocks that are now in | tried 3, accepted 0, best |IC| 0.0173
      notes: Volatility-scaled seasonal median is stable but weak (0.013), the compression form is redundant, and the seasonal hit rate with low idiosyncratic volatility is short-only. Volatility scaling does not lift the seasonal carrier past the bar.
  N140 (crossover, parent N62, round 14): Seasonal strength measured by the robust year-ago median excess return is confirmed when the stock is also near its 52-w | tried 3, accepted 0, best |IC| 0.0110
      notes: Adding 52-week-high proximity or price rank to the seasonal median gives strong raw IC (up to 0.027 in 2020) that is fully redundant or weak. The 52-week anchor adds nothing as a confirmation leg, so prune.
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
  N162 (explore, parent R, round 17): The asymmetry of the tails of a stock's market-relative daily returns (big up days versus big down days) captures lotter | tried 3, accepted 0, best |IC| 0.0183
  N163 (explore, parent R, round 17): Failed breakouts, where the day's high pierces a recent resistance level but the close falls back below it, flag supply  | tried 3, accepted 0, best |IC| 0.0109
  N164 (explore, parent R, round 17): Price delay: stocks whose returns respond to the benchmark with a lag, not on the same day, are slow to incorporate mark | tried 3, accepted 0, best |IC| 0.0140
  N165 (mutate, parent N62, round 17): Instead of the seasonality of close-to-close returns, recurring annual events (dividend gaps, shareholder meetings, earn | tried 3, accepted 0, best |IC| 0.0120
  N166 (mutate, parent N145, round 17): Instead of the trajectory of average cross-sectional standing, the shape of its distribution matters: how often a stock  | tried 3, accepted 0, best |IC| 0.0074
  N167 (mutate, parent N33, round 17): Instead of how persistent trading is, market depth (traded value absorbed per unit of price range) and its change measur | tried 3, accepted 0, best |IC| 0.0142
  N168 (crossover, parent N145, round 17): A change in cross-sectional standing means more when the standing is measured on volatility-scaled returns, so that the  | tried 3, accepted 0, best |IC| 0.0103
  N169 (crossover, parent N9, round 17): Long-horizon trend strength is more reliable when it is earned with low or falling volatility: a risk-adjusted trend and | tried 3, accepted 0, best |IC| 0.0144
  N170 (crossover, parent N62, round 17): The inflection of cross-sectional standing recurs annually: a stock whose standing accelerated in the year-ago version o | tried 3, accepted 0, best |IC| 0.0009

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((high - low) / vwap)
  ((high / low) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  (ts_mean(volume, 20) + 1)
  abs((returns - mkt_ret))
  delay(ts_median((returns - mkt_ret), 20), 228)
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  ts_mean(rank(returns), 20)
  ts_median((returns - mkt_ret), 20)
  ts_std((returns - mkt_ret), 120)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 510 candidates: unstable 202, weak 191, redundant 45, unoriginal 24, short_only 23, accepted 9, invalid 8, too_complex 3, empty 3, repeat 2 ==

== Previous round (17) ==
  [N161] INTRA_MINUS_OVERNIGHT60 = (ts_sum(((close - open) / open), 60) - ts_sum(((open - delay(close, 1)) / delay(close, 1)), 60))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N161] OVERNIGHT_RANK_MEAN120 = ts_mean(rank(((open - delay(close, 1)) / delay(close, 1))), 120)  -> accepted; Rank IC [0.021, 0.0172, 0.0083]; long bp [2.32, 5.0, -1.41]; turnover 0.006; residual IC [0.0051, 0.007, 0.0078]
  [N161] OVERNIGHT_MKT_CORR60 = ts_corr(((open - delay(close, 1)) / delay(close, 1)), mkt_ret, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0167, 0.0066, -0.006]
  [N162] TAIL_ASYM60 = (ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0153, 0.0024, -0.0145]
  [N162] MAX_EXCESS20 = (ts_max((returns - mkt_ret), 20) / (ts_quantile((returns - mkt_ret), 120, 0.9) + 0.01))  -> short_only (top-quintile excess {'y2019': -0.59, 'y2020': -3.04, 'y2021': 0.07} bp/day: no long-side signal); Rank IC [-0.0202, -0.0154, -0.0192]; long bp [-0.59, -3.04, 0.07]; turnover 0.055
  [N162] DOWNTAIL_DEPTH120 = (ts_quantile((returns - mkt_ret), 120, 0.05) - ts_median((returns - mkt_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0064, -0.0071, 0.0195]
  [N163] FAILED_BREAKOUT120 = ts_mean(((high > delay(ts_max(high, 20), 1)) * (close < delay(ts_max(high, 20), 1))), 120)  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC [0.0062, 0.0257, 0.0007]
  [N163] HELD_MINUS_FAILED120 = (ts_sum((close > delay(ts_max(high, 20), 1)), 120) - ts_sum(((high > delay(ts_max(high, 20), 1)) * (close < delay(ts_max(high, 20), 1))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0033, -0.0096, 0.0018]
  [N163] FAILED_BREAKDOWN120 = ts_mean(((low < delay(ts_min(low, 20), 1)) * (close > delay(ts_min(low, 20), 1))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0049, -0.0172, 0.0001]
  [N164] INDEX_LAG_CORR120 = ts_corr(returns, delay(index_ret, 1), 120)  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC [-0.0217, -0.0046, -0.0061]
  [N164] PRICE_DELAY120 = (ts_corr(returns, delay(mkt_ret, 1), 120) - ts_corr(returns, mkt_ret, 120))  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [-0.0268, -0.0056, -0.0097]
  [N164] LAG_EXCESS_LOAD60 = (ts_cov((returns - mkt_ret), delay(index_ret, 1), 60) / ((ts_std(index_ret, 60) * ts_std(index_ret, 60)) + 1e-06))  -> weak (mean |Rank IC| 0.0067 < 0.015); Rank IC [-0.0121, -0.0026, -0.0055]
  [N165] SEASON_INTRADAY228 = delay(ts_mean(((close - open) / open), 20), 228)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N165] SEASON_OVERNIGHT228 = delay(ts_mean(((open - delay(close, 1)) / delay(close, 1)), 20), 228)  -> weak (mean |Rank IC| 0.0120 < 0.015); Rank IC [0.0048, 0.0163, 0.015]
  [N165] SEASON_LIMITUP228 = delay(ts_sum((limit_up - limit_down), 20), 228)  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [0.0049, 0.0022, 0.0146]
  [N166] EXTREME_DECILE_FREQ120 = ts_mean(((rank(returns) > 0.9) + (rank(returns) < 0.1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0052, -0.0254, 0.0085]
  [N166] TOP_MINUS_BOTTOM_DECILE120 = ts_mean(((rank(returns) > 0.9) - (rank(returns) < 0.1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0052, 0.0254, -0.0085]
  [N166] RANK_MEDIAN_MINUS_MEAN120 = (ts_median(rank(returns), 120) - ts_mean(rank(returns), 120))  -> unoriginal (structural similarity 1.00 with XS_RANK_MEAN120)
  [N167] DEPTH_SHIFT20_120 = (log((ts_mean(dollar_volume, 20) / ((ts_mean((high - low), 20) / ts_mean(close, 20)) + 0.0001))) - log((ts_mean(dollar_volume, 120) / ((ts_mean((high - low), 120) / ts_mean(close, 120)) + 0.0001))))  -> weak (mean |Rank IC| 0.0077 < 0.015); Rank IC [-0.0038, -0.001, -0.0182]
  [N167] DEPTH_RANK60 = (rank(ts_median(dollar_volume, 60)) - rank(ts_median(((high - low) / close), 60)))  -> weak (mean |Rank IC| 0.0142 < 0.015); Rank IC [0.0181, 0.0092, 0.0153]
  [N167] SUSPEND_COUNT250 = (ts_sum(suspended, 250) + ts_sum(limit_down, 250))  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC [-0.0097, -0.0036, -0.0109]
  [N168] VOLADJ_RANK_ACCEL60 = (ts_mean(rank(((returns - mkt_ret) / (ts_std(returns, 60) + 0.0001))), 60) - delay(ts_mean(rank(((returns - mkt_ret) / (ts_std(returns, 60) + 0.0001))), 60), 60))  -> redundant (residual IC [0.0026, 0.0013, -0.001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0155, -0.012, -0.0233]; long bp [0.14, 2.76, 8.67]; turnover 0.039
  [N168] RANK_MINUS_RANGE_SLOPE120 = ts_slope(ts_mean((rank(returns) - rank(((high - low) / close))), 10), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0052, -0.0024, -0.0042]
  [N168] STANDING_VOL_CORR120 = ts_corr(ts_mean(rank(returns), 10), ts_std(returns, 20), 120)  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC [-0.0047, -0.0061, -0.0201]
  [N169] EXCESS_IR230_SKIP20 = (delay(ts_mean((returns - mkt_ret), 230), 20) / (delay(ts_std((returns - mkt_ret), 230), 20) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0163, 0.0296, -0.0027]
  [N169] TREND_R2_VOLCONTRACT = ((ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120))) * (ts_std(returns, 120) / (ts_std(returns, 20) + 0.0001)))  -> weak (mean |Rank IC| 0.0116 < 0.015); Rank IC [0.0092, 0.0242, 0.0013]
  [N169] HIGH52_MINUS_VOLREGIME = (rank((close / ts_max(close, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 250) + 0.0001))))  -> redundant (residual IC [-0.0012, 0.001, -0.0033] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0147, 0.0268, 0.0156]; long bp [-0.73, 3.33, -1.02]; turnover 0.027
  [N170] SEASON_RANK_SLOPE = delay(ts_slope(ts_mean(rank(returns), 5), 15), 230)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0102, 0.0024, -0.01]
  [N170] SEASON_RANK_CHANGE = (delay(ts_mean(rank(returns), 10), 230) - delay(ts_mean(rank(returns), 10), 240))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0086, 0.0039, -0.01]
  [N170] SEASON25_MINUS_TREND120 = (delay(ts_mean(rank(returns), 25), 226) - ts_mean(rank(returns), 120))  -> unoriginal (structural similarity 1.00 with XS_RANK_MEAN120)

== Your task (round 18) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N145: Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration between consecutive qua | factors: ['(ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))', 'ts_slope(ts_mean(rank(returns), 10), 120)', '((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) / (ts_std(rank(returns), 120) + 0.01))']
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x crossover N5 x N3: [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N145 x N9: [Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (rela] x [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain]
   - 1 x crossover N33 x N9: [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus] x [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain]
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
