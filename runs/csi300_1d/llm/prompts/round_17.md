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

== Library: 28 factors in 15 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N121 (explore, parent R, round 13): Capital-gains overhang: the distance between price and the turnover-weighted average cost basis of holders drives dispos | tried 3, accepted 0, best |IC| 0.0058
      notes: Capital-gains overhang flips in 2020 at 120 and 250 days. The cost-basis shift is positive every year (0.009-0.028) but redundant with the momentum features. VWAP cost basis repeats trend, so prune.
  N122 (explore, parent R, round 13): Variance ratios (multi-day return variance relative to scaled daily variance) separate stocks whose daily moves are nois | tried 3, accepted 0, best |IC| 0.0057
      notes: Variance ratios on raw and excess returns flip or are near zero (<0.005). Multi-day autocorrelation measured through variance ratios has no stable signal, so prune.
  N123 (explore, parent R, round 13): Information discreteness (frog in the pan): relative strength built from many small daily gains is underreacted to, whil | tried 3, accepted 0, best |IC| 0.0055
      notes: The excess hit rate and the clipped excess momentum are strong raw (0.026-0.040) but redundant, and their residual flips in 2020-2021. Information discreteness is already in the momentum features. The sign-interaction form flips.
  N124 (explore, parent R, round 13): Returns earned on quiet, below-median-volume days reflect slow informed accumulation without attention, while returns on | tried 3, accepted 0, best |IC| 0.0106
      notes: The quiet-day excess return is redundant, the quiet-minus-loud form keeps its sign but is weak (0.0106), and the quiet-day rank flips. Splitting returns by volume regime does not add a stable long signal.
  N125 (mutate, parent N62, round 13): Instead of return seasonality, predictable attention events (earnings announcements, AGMs, dividend dates) recur at annu | tried 3, accepted 0, best |IC| 0.0142
      notes: Annual dollar-volume seasonality flips. The quarterly 52-day volume recurrence keeps its sign but is weak (0.0142, with 2020 near zero). Attention-event recurrence is a borderline ingredient only.
  N126 (mutate, parent N33, round 13): Instead of how persistent a stock's trading is, its long-run growth in investor recognition (a trend in traded value or  | tried 3, accepted 0, best |IC| 0.0106
      notes: Long-run growth in traded value flips. Turnover growth is negative every year but weak (0.0106). Investor-recognition trends are not a carrier, so prune.
  N127 (mutate, parent N9, round 13): Instead of the volatility regime, the gap between intraday range volatility and close-to-close volatility measures intra | tried 3, accepted 0, best |IC| 0.0146
      notes: The ratio of range to close-to-close volatility flips. The range-to-excess-volatility form is positive in 2019-2020 but near zero in 2021 (0.0146). There is a borderline intraday-noise ingredient, but it is concentrated in two years.
  N128 (crossover, parent N62, round 13): Annual seasonality is better measured by how consistently the stock beat the market during the year-ago version of the c | tried 3, accepted 0, best |IC| 0.0148
      notes: The seasonal hit rate (0.0127) and the seasonal median excess return (0.0148) keep their sign every year but stay just under the bar, and the top-half share is empty. The median carrier is the most robust seasonal carrier other than the ts_sum one and is worth crossing.
  N129 (crossover, parent N33, round 13): Long-horizon momentum lasts when it was built without heavy trading activity: momentum earned on quiet days, or in winne | tried 3, accepted 0, best |IC| 0.0019
      notes: Quiet-day momentum and the low-volume winner are strong raw (0.017-0.035) but redundant with momentum. One form was invalid because its look-back was over 252 days. Volume-conditioned momentum adds nothing beyond MOM_250_20.
  N130 (crossover, parent N62, round 13): Annual seasonality in volatility predicts upcoming uncertainty-resolution events. A stock entering a seasonally volatile | tried 3, accepted 0, best |IC| 0.0137
      notes: Seasonal volatility and range expectations are positive every year but weak (0.006-0.009). Seasonal excess scaled by volatility is stable (0.0137) but under the bar, which shows that volatility scaling helps seasonal carriers only slightly.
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
  N152 (explore, parent R, round 16): Systematic skewness (coskewness with the market, and downside versus upside beta asymmetry) is a priced risk that invest | tried 3, accepted 0, best |IC| 0.0061
  N153 (explore, parent R, round 16): The shape of the past year's drawdown (how deep the largest fall was, and whether the trough came before or after the pe | tried 3, accepted 0, best |IC| 0.0168
  N154 (explore, parent R, round 16): A stock's share of index-wide trading attention (its cross-sectional dollar-volume standing) shifts slowly as investors  | tried 3, accepted 0, best |IC| 0.0173
  N155 (mutate, parent N62, round 16): Instead of calendar recurrence, a stock's market-relative performance in high-volatility market regimes, compared with c | tried 3, accepted 0, best |IC| 0.0107
  N156 (mutate, parent N145, round 16): Instead of the trajectory of return standing, the trajectory of a stock's cross-sectional standing in volatility and liq | tried 3, accepted 0, best |IC| 0.0060
  N157 (mutate, parent N33, round 16): Instead of how persistent trading activity is, its directional split (the share of traded value done on days the stock b | tried 3, accepted 0, best |IC| 0.0076
  N158 (crossover, parent N145, round 16): A slow change in cross-sectional return standing is more informative when the stock's volatility regime is calm, because | tried 3, accepted 0, best |IC| 0.0104
  N159 (crossover, parent N62, round 16): Year-ago seasonal strength, measured with the robust median excess return, and long-horizon 12-1 momentum confirm each o | tried 3, accepted 0, best |IC| 0.0034
  N160 (crossover, parent N62, round 16): A stock's standing in the year-ago version of the coming window, compared with its current standing trend, combines recu | tried 3, accepted 0, best |IC| 0.0014

== Over-used sub-formulas (rejected) ==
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

== Ledger: 480 candidates: unstable 191, weak 180, redundant 43, short_only 22, unoriginal 20, accepted 8, invalid 8, too_complex 3, empty 3, repeat 2 ==

== Previous round (16) ==
  [N151] LIMIT_NET250 = ts_sum((limit_up - limit_down), 250)  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC [-0.0042, -0.0096, -0.0104]
  [N151] POST_LIMITUP_EXCESS250 = ts_sum((delay(limit_up, 1) * (returns - mkt_ret)), 250)  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [-0.011, -0.0141, -0.0078]
  [N151] LIMITDOWN_RECENCY120 = (ts_sum((limit_down * (ts_mean(close, 5) / close)), 120) - ts_sum(limit_down, 120))  -> weak (mean |Rank IC| 0.0035 < 0.015); Rank IC [-0.0044, -0.0057, -0.0003]
  [N152] COSKEW120 = ts_corr(returns, (mkt_ret * mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0199, -0.0093, 0.0076]
  [N152] DOWN_UP_BETA_GAP120 = ((ts_sum(where((mkt_ret < 0), (returns * mkt_ret), 0), 120) / (ts_sum(where((mkt_ret < 0), (mkt_ret * mkt_ret), 0), 120) + 1e-06)) - (ts_sum(where((mkt_ret > 0), (returns * mkt_ret), 0), 120) / (ts_sum(where((mkt_ret > 0), (mkt_ret * mkt_ret), 0), 120) + 1e-06)))  -> too_complex (size 47 / depth 7)
  [N152] CRASH_DAY_EXCESS250 = ts_sum(where((mkt_ret < ts_quantile(mkt_ret, 250, 0.1)), (returns - mkt_ret), 0), 250)  -> invalid (look-back 500 > 252 days)
  [N153] MAX_DD120 = ts_min(((close / ts_max(close, 120)) - 1), 120)  -> short_only (top-quintile excess {'y2019': -3.87, 'y2020': 0.85, 'y2021': 1.35} bp/day: no long-side signal); Rank IC [0.01, 0.0211, 0.0194]; long bp [-3.87, 0.85, 1.35]; turnover 0.001
  [N153] EXTREME_ORDER250 = (ts_argmax(close, 250) - ts_argmin(close, 250))  -> weak (mean |Rank IC| 0.0120 < 0.015); Rank IC [0.0106, 0.0235, 0.0018]
  [N153] DD_DEPTH_X_RECOVERY = (ts_min(((close / ts_max(close, 120)) - 1), 120) * ((close - ts_min(close, 120)) / ((ts_max(close, 120) - ts_min(close, 120)) + 1e-06)))  -> weak (mean |Rank IC| 0.0111 < 0.015); Rank IC [0.011, 0.0016, 0.0208]
  [N154] DV_RANK_SHIFT10_120 = (ts_mean(rank(dollar_volume), 10) - ts_mean(rank(dollar_volume), 120))  -> short_only (top-quintile excess {'y2019': -1.22, 'y2020': -2.64, 'y2021': 0.16} bp/day: no long-side signal); Rank IC [-0.0228, -0.0148, -0.0144]; long bp [-1.22, -2.64, 0.16]; turnover 0.013
  [N154] DV_RANK_MINUS_RET_RANK60 = (ts_mean(rank(dollar_volume), 60) - ts_mean(rank(returns), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0154, 0.013, -0.0059]
  [N154] DV_RANK_STABILITY120 = ts_std(rank(dollar_volume), 120)  -> redundant (residual IC [-0.0029, -0.0071, -0.0021] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0187, -0.0215, -0.0058]; long bp [2.16, 3.51, -0.05]; turnover 0.002
  [N155] STRESS_REGIME_EXCESS120 = ts_mean(where((ts_std(mkt_ret, 20) > ts_std(mkt_ret, 120)), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0137, 0.0081, -0.0148]
  [N155] STRESS_CALM_GAP120 = (ts_mean(where((ts_std(mkt_ret, 20) > ts_std(mkt_ret, 120)), (returns - mkt_ret), 0), 120) - ts_mean(where((ts_std(mkt_ret, 20) <= ts_std(mkt_ret, 120)), (returns - mkt_ret), 0), 120))  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC [-0.008, -0.0123, -0.0119]
  [N155] STRESS_RANK250 = ts_mean(where((ts_std(index_ret, 20) > ts_std(index_ret, 250)), rank(returns), 0.5), 250)  -> invalid (look-back 500 > 252 days)
  [N156] RANGE_RANK_SLOPE120 = ts_slope(ts_mean(rank(((high - low) / close)), 10), 120)  -> weak (mean |Rank IC| 0.0048 < 0.015); Rank IC [-0.0078, -0.005, -0.0015]
  [N156] DV_RANK_SLOPE120 = ts_slope(ts_mean(rank(dollar_volume), 10), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0046, 0.0012, -0.0064]
  [N156] ABSRET_RANK_SLOPE120 = ts_slope(ts_mean(rank(abs(returns)), 10), 120)  -> weak (mean |Rank IC| 0.0060 < 0.015); Rank IC [-0.0104, -0.0057, -0.0019]
  [N157] UP_DV_SHARE60 = (ts_sum(where((returns > mkt_ret), dollar_volume, 0), 60) / (ts_sum(dollar_volume, 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0145, 0.0044, -0.0126]
  [N157] UP_DV_SHARE_SHIFT20_120 = ((ts_sum(where((returns > mkt_ret), dollar_volume, 0), 20) / (ts_sum(dollar_volume, 20) + 1)) - (ts_sum(where((returns > mkt_ret), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1)))  -> redundant (residual IC [-0.0015, 0.0019, 0.0006] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0218, -0.0151, -0.016]; long bp [1.61, -0.64, 0.85]; turnover 0.06
  [N157] UP_DOWN_VOL_RATIO120 = (ts_mean(where((returns > mkt_ret), volume, 0), 120) / (ts_mean(where((returns <= mkt_ret), volume, 0), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0071, 0.0144, 0.001]
  [N158] RANK_SLOPE_CALM120 = (ts_slope(ts_mean(rank(returns), 10), 120) * (ts_std(returns, 120) / (ts_std(returns, 20) + 1e-06)))  -> unoriginal (structural similarity 1.00 with RANK_SLOPE120)
  [N158] RANK_ACCEL_LOWVOL = ((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) * (ts_std(returns, 20) < ts_std(returns, 120)))  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [-0.0102, -0.0073, -0.0138]
  [N158] RANK_SLOPE_MINUS_VOLRANK = (rank(ts_slope(ts_mean(rank(returns), 10), 120)) + rank((ts_std(returns, 120) / (ts_std(returns, 20) + 1e-06))))  -> unoriginal (structural similarity 1.00 with RANK_SLOPE120)
  [N159] SEASON_MED_PLUS_MOM = (rank(delay(ts_median((returns - mkt_ret), 20), 228)) + rank(((delay(close, 20) / delay(close, 250)) - 1)))  -> unoriginal (structural similarity 1.00 with MOM_250_20)
  [N159] SEASON_MED_X_TREND_POS = (delay(ts_median((returns - mkt_ret), 20), 228) * rank((close / ts_max(close, 250))))  -> weak (mean |Rank IC| 0.0034 < 0.015); Rank IC [-0.0026, -0.0047, -0.003]
  [N159] SEASON_MOM_MIN = min(rank(delay(ts_median((returns - mkt_ret), 20), 228)), rank(((delay(close, 20) / delay(close, 250)) - 1)))  -> unoriginal (structural similarity 1.00 with MOM_250_20)
  [N160] SEASON_RANK40_MINUS_NOW = (delay(ts_mean(rank(returns), 40), 208) - ts_mean(rank(returns), 40))  -> redundant (residual IC [0.0053, 0.0012, -0.0046] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0171, 0.0202, 0.0077]; long bp [0.35, 2.73, 1.78]; turnover 0.035
  [N160] SEASON_MED_PLUS_RANKSLOPE = (rank(delay(ts_median((returns - mkt_ret), 20), 228)) - rank(ts_slope(ts_mean(rank(returns), 10), 120)))  -> unoriginal (structural similarity 1.00 with RANK_SLOPE120)
  [N160] SEASON_HIT_X_ACCEL = (delay(ts_mean((returns > mkt_ret), 20), 228) - rank((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))))  -> redundant (residual IC [0.001, -0.0055, 0.0002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0156, 0.016, 0.0217]; long bp [2.99, 3.84, 7.31]; turnover 0.045

== Your task (round 17) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N145: Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration between consecutive qua | factors: ['(ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))', 'ts_slope(ts_mean(rank(returns), 10), 120)', '((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) / (ts_std(rank(returns), 120) + 0.01))']
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x crossover N145 x N9: [Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (rela] x [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain]
   - 1 x crossover N9 x N5: [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain] x [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p]
   - 1 x crossover N62 x N145: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (rela]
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
