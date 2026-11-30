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

== Library: 27 factors in 14 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N31 (explore, parent R, round 4): Systematic skewness (coskewness): stocks whose returns rise when the market makes large moves of either sign hedge marke | tried 3, accepted 0, best |IC| 0.0079
      notes: All three coskewness and stress-asymmetry variants are positive or negative in 2019 and reverse in 2020 (e.g. COSKEW120 0.020 / -0.009 / 0.008). Systematic skewness is regime-dependent on CSI 300, so prune this branch.
  N32 (explore, parent R, round 4): Price-volume dynamics at time scales beyond 60 days, and whether volume reacts to past returns (feedback trading), show  | tried 3, accepted 0, best |IC| 0.0115
      notes: Long-horizon price-volume level correlation and the feedback-trading correlations are negative in 2019-2020 but turn positive or zero in 2021. Volume reacting to past returns carries no stable signal beyond 60 days, so prune.
  N33 (explore, parent R, round 4): Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stabili | tried 3, accepted 1, best |IC| 0.0120
      notes: Log-volume autocorrelation was accepted: it is negative in every year and its long side is positive every year, though its 2021 residual is near zero. Absolute-return autocorrelation has the same sign but is weak (0.012), and dollar-volume rank persistence flips sign. Persistence of the activity lev
  N34 (explore, parent R, round 4): Directional efficiency of the price path relative to the market, and of value-weighted flow (net movement divided by tot | tried 3, accepted 0, best |IC| 0.0064
      notes: Excess-return, dollar-volume and price path-efficiency ratios all flip sign, with 2020 as the outlier year. Directional efficiency over 120 days is not usable, so prune.
  N35 (mutate, parent N9, round 4): Instead of how volatile prices are, where inside the day's range the volume trades (VWAP relative to the range midpoint  | tried 3, accepted 0, best |IC| 0.0079
      notes: VWAP position in the range and VWAP-open drift flip sign or are weak (best 0.0079). Where volume trades inside the day adds nothing, so prune together with the other intraday-shape nodes.
  N36 (mutate, parent N5, round 4): Instead of smooth price trends, information events (abnormal-volume days and large excess moves) produce post-event drif | tried 3, accepted 0, best |IC| 0.0151
      notes: The excess return summed over volume-spike days is strongly negative in 2019-2020 (-0.023) but zero in 2021. That is reversal rather than drift, and it is unstable; the share of spike days that were down days is weak. Post-event drift does not survive on large caps.
  N37 (mutate, parent N3, round 4): Instead of co-movement with the market, the frequency and direction of idiosyncratic jumps (firm-specific moves far beyo | tried 3, accepted 0, best |IC| 0.0092
      notes: Idiosyncratic jump frequency and net jumps are negative in all three years but weak (0.008-0.009). The max-to-vol ratio flips. Jump frequency is a weak but sign-stable ingredient that needs another dimension.
  N38 (crossover, parent N3, round 4): Liquidity beta: how a stock's price impact and trading value co-move with market breadth and market stress decides wheth | tried 3, accepted 0, best |IC| 0.0091
      notes: The correlation of illiquidity with market stress is positive in all three years but weak (0.009). The breadth-based and dollar-volume-change versions flip. Liquidity beta adds little beyond the level of illiquidity.
  N39 (crossover, parent N3, round 4): Lead-lag in relative strength: stocks whose cross-sectional rank anticipates or trails market breadth, and whose relativ | tried 3, accepted 0, best |IC| 0.0109
      notes: The contemporaneous rank versus lagged breadth correlation is negative in all three years but driven by 2019 (0.011 mean). Rank autocorrelation is near zero and the lead version flips. Daily-scale rank-breadth lead-lag is too noisy.
  N40 (crossover, parent N18, round 4): Volatility that moves with market stress (N18) is informative mainly in liquid stocks, and range per unit of trading val | tried 3, accepted 0, best |IC| 0.0103
      notes: Stress-range times liquidity is weak. The additive stress-range minus illiquidity spread is strong raw (0.018) but its residual is absorbed by RANGE/Alpha158. Liquidity conditioning does not add new information to stress-range.
  N41 (explore, parent R, round 5): Listing seasoning matters: recently listed index members still face lock-up expiries, thin analyst coverage and supply o | tried 3, accepted 0, best |IC| 0.0066
      notes: Listing age is near zero and flips sign (LOG_AGE [0.004, -0.002, 0.006]). Young-stock liquidity growth is same-signed but weak (0.0066). CSI 300 members are mostly seasoned, so prune.
  N42 (explore, parent R, round 5): The shape of a stock's volume distribution over half a year (occasional bursts versus steady trading, and how deep its q | tried 3, accepted 0, best |IC| 0.0041
      notes: The volume tail ratios are negative in all years (VOL_TAIL_RATIO120 -0.016 mean, long side positive every year), but their residual flips sign. The shape of the volume distribution is already in Alpha158 volume-ratio features. log-volume skew flips.
  N43 (explore, parent R, round 5): How much a stock trades when the market falls, and whether that volume is buying or selling, reveals whether it is used  | tried 3, accepted 0, best |IC| 0.0120
      notes: Volume share on down-market days and on stress days flips sign. Trading against the tape is negative in all years but weak (0.012, 2019-driven). Down-market activity is not a usable mechanism.
  N44 (explore, parent R, round 5): How much volatility a stock produces per unit of trading (volume-volatility elasticity) separates informed trading, whic | tried 3, accepted 0, best |IC| 0.0116
      notes: Volume-range elasticity correlations flip sign. Range outrunning volume is positive in all years and rising (0.004 to 0.019) but weak at 0.0116. That one is the only ingredient worth keeping.
  N45 (mutate, parent N33, round 5): Instead of the day-to-day persistence of volume, where current activity sits relative to its own half-year peak and trou | tried 3, accepted 0, best |IC| 0.0187
      notes: Volume-peak age is negative and very steady every year (-0.0137 to -0.0163) but just under the bar at 0.0147. The trough-lift is strong but short-only, and peak distance is weak. Peak timing is a good ingredient to combine with price peaks.
  N46 (mutate, parent N9, round 5): Instead of the level or regime of a stock's own volatility, its behaviour in the market's worst days over a year (tail d | tried 3, accepted 0, best |IC| 0.0049
      notes: All three tail-day behaviours (excess return, rank and panic volume on crash days) flip sign or are weak. Crash days are too few in a 250-day window, so prune.
  N47 (mutate, parent N5, round 5): Instead of the size and smoothness of price trends, the excess return accumulated quietly on low-volume days (where no l | tried 3, accepted 0, best |IC| 0.0094
      notes: Quiet-day drift flips sign in 2021. The quiet-minus-loud spread is stable (0.016) but has near-zero residual. This is the volume-shock reversal again, already covered by Alpha158.
  N48 (crossover, parent N3, round 5): Durable relative strength combined with how a stock co-moves with market breadth: persistent relative winners whose lead | tried 3, accepted 0, best |IC| 0.0036
      notes: Multiplying or subtracting breadth co-movement from XS_RANK_MEAN120 gives structural copies, and weekly rank-breadth correlation flips. Prune additive or multiplicative forms that wrap XS_RANK_MEAN120.
  N49 (crossover, parent N33, round 5): Long-horizon momentum is more reliable when trading activity is not self-reinforcing (low volume autocorrelation, so the | tried 3, accepted 0, best |IC| 0.0087
      notes: Momentum conditioned on volume autocorrelation is a structural copy of MOM_250_20. Weekly return autocorrelation is same-signed but 2019-only (0.0087). Avoid reusing library subtrees inside new factors.
  N50 (crossover, parent N5, round 5): The 52-week-high idea moved into cross-sectional rank space: where a stock's current monthly relative strength stands ag | tried 3, accepted 0, best |IC| 0.0182
      notes: The rank floor is stable (0.018) but short-only, the rank-peak gap flips, and rank-peak age is weak but steady negative (-0.009). Extremes of the rank path describe losers, not winners.
  N51 (explore, parent R, round 6): Price-limit and near-limit events are a distinct A-share microstructure. Hitting the limit leaves orders unfilled, and t | tried 3, accepted 0, best |IC| 0.0111
      notes: Limit events are negative in all three years (POST_LIMITUP_EXCESS250 -0.011, LIMIT_NET250 -0.008) but weak, because limit hits are rare among CSI 300 members. The near-limit frequency flips in 2021. Only usable as an ingredient, so prune it as a standalone branch.
  N52 (explore, parent R, round 6): Lottery demand: retail investors overpay for stocks that recently produced extreme single-day excess gains, so stocks wi | tried 3, accepted 0, best |IC| 0.0199
      notes: MAX_EXCESS20 is sign-stable and strong (0.020) but short-only: its top quintile loses in 2019-2020. Tail-to-vol and max-min asymmetry are weak. Lottery demand identifies losers, not winners. Try it only conditioned on a volatility regime.
  N53 (explore, parent R, round 6): Betting against beta: leverage-constrained and retail investors push up high-beta stocks, so a stock's systematic exposu | tried 3, accepted 0, best |IC| 0.0171
      notes: Index beta flips sign (2021 positive). Beta shift is near zero. INDEX_SYNC250 is strong in 2019 (-0.031) but short-only. Betting against beta does not work on CSI 300 in this period, so prune.
  N54 (explore, parent R, round 6): Closing pressure: the close relative to the day's VWAP shows whether late-session (often institutional) demand pushed th | tried 3, accepted 0, best |IC| 0.0134
      notes: CLOSE_VWAP_MEAN20 is negative in every year (-0.0134 mean) and just under the bar. The frequency and rank versions flip. The close-vs-VWAP level is a weak, stable ingredient; the frequency and rank framings are not usable.
  N55 (mutate, parent N33, round 6): Instead of how persistent volume is, price stickiness (how often a stock's price barely moves, in absolute or market-rel | tried 3, accepted 0, best |IC| 0.0077
      notes: Zero-return and idiosyncratic-quiet frequencies flip sign, with 2021 as the outlier year (0.018-0.019). Doji frequency is near zero. Price stickiness is regime-dependent, so prune.
  N56 (mutate, parent N9, round 6): Instead of the level or regime of volatility, the asymmetry of a stock's idiosyncratic return distribution (excess-retur | tried 3, accepted 0, best |IC| 0.0119
      notes: Idiosyncratic skew is the same sign in all years but weak (0.012, with 2021 at 0.005). Quantile tail balance flips, and intraday skew is weak. Distribution asymmetry does not reach the bar.
  N57 (mutate, parent N5, round 6): Instead of the size or smoothness of a single long trend, the term structure of relative strength (whether excess return | tried 3, accepted 0, best |IC| 0.0166
      notes: Horizon agreement is sign-stable (-0.017) but short-only. Momentum acceleration is the same sign in all years but weak (0.012). The weekly hit rate flips in 2021. The term structure of relative strength mainly flags losers.
  N58 (crossover, parent N9, round 6): Cross-sectional outperformance is more meaningful when it is measured per unit of risk and when it happens on relatively | tried 3, accepted 0, best |IC| 0.0141
      notes: RANK_RANGE_REGIME is positive in all years (0.014), just under the bar, but its sub-formula log(high/low) is now over-used. Vol-scaled rank and calm-day rank flip. Risk-scaled outperformance is not usable.
  N59 (crossover, parent N33, round 6): Persistence and stability of trading activity combined with cross-sectional rank: whether a stock's relative abnormal vo | tried 3, accepted 0, best |IC| 0.0091
      notes: Volume-lead and liquidity-stability rank constructs flip, with 2020 as the outlier. The liquidity-return rank correlation is the same sign in all years but weak (0.009). Combining activity rank with return rank adds no stable signal, so prune.
  N60 (crossover, parent N5, round 6): Long-horizon price strength is healthier when the volume peak came before the price peak and when current activity sits  | tried 3, accepted 0, best |IC| 0.0136
      notes: PV_PEAK_LAG120 is negative in every year but weak (0.0136). HIGH52_QUIET_VOLUME is strong raw (0.017) but redundant (its residual flips in 2020). The product form is weak. The 52-week-high ingredient is absorbed by the library.
  N61 (explore, parent R, round 7): Overnight (auction) returns and intraday returns are driven by different clienteles. In A-shares, persistent overnight d | tried 3, accepted 0, best |IC| 0.0109
  N62 (explore, parent R, round 7): Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurrin | tried 3, accepted 2, best |IC| 0.0140
  N63 (explore, parent R, round 7): Signed traded value (dollar volume on market-beating days minus that on lagging days) measures net accumulation by large | tried 3, accepted 0, best |IC| 0.0077
  N64 (explore, parent R, round 7): Price delay: stocks that respond to market news with a lag (Hou-Moskowitz) are neglected and carry a premium. Stocks tha | tried 3, accepted 0, best |IC| 0.0102
  N65 (mutate, parent N33, round 7): Instead of how persistent volume is, absorption events (heavy volume with almost no excess price move) show large holder | tried 3, accepted 0, best |IC| 0.0127
  N66 (mutate, parent N9, round 7): Instead of the level or regime of volatility, the timing of a stock's last idiosyncratic shock and the order of its big  | tried 3, accepted 0, best |IC| 0.0067
  N67 (mutate, parent N5, round 7): Instead of the size or smoothness of a trend, information discreteness (frog-in-the-pan) matters: past relative strength | tried 3, accepted 0, best |IC| 0.0194
  N68 (crossover, parent N9, round 7): Volatility that expands on broad up-days and contracts on weak-breadth days marks stocks that participate in rallies but | tried 3, accepted 0, best |IC| 0.0112
  N69 (crossover, parent N5, round 7): Long-horizon strength is most reliable when the stock has stayed near its 52-week high, or in the top of the cross-secti | tried 3, accepted 0, best |IC| 0.0053
  N70 (crossover, parent N9, round 7): Lottery-like spikes are mispriced mainly when they are surprises relative to the stock's normal volatility regime. Stock | tried 3, accepted 0, best |IC| 0.0157

== Over-used sub-formulas (rejected) ==
  ((high / low) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))

== Ledger: 210 candidates: unstable 89, weak 83, redundant 11, short_only 8, accepted 7, unoriginal 7, invalid 5 ==

== Previous round (7) ==
  [N61] OVERNIGHT_MEAN60 = -(ts_mean(((open / delay(close, 1)) - 1), 60))  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC [-0.0115, -0.0096, -0.0031]
  [N61] OVN_INTRA_RANK_GAP60 = ts_mean((rank((close / open)) - rank((open / delay(close, 1)))), 60)  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC [-0.0182, -0.005, -0.0094]
  [N61] GAP_UP_FOLLOWTHROUGH120 = (ts_sum(where((open > (delay(close, 1) * 1.02)), ((close / open) - 1), 0), 120) / (ts_sum((open > (delay(close, 1) * 1.02)), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0014, 0.0047, -0.0034]
  [N62] ANNUAL_SEASON_EXCESS = delay(ts_sum((returns - mkt_ret), 20), 228)  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [0.0121, 0.0171, 0.0129]
  [N62] ANNUAL_SEASON_RANK = delay(ts_mean(rank(returns), 20), 228)  -> accepted; Rank IC [0.0141, 0.0221, 0.0148]; long bp [3.81, 7.0, 3.94]; turnover 0.068; residual IC [0.0025, 0.0126, 0.0059]
  [N62] WEEKDAY_SEASON = (((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))  -> accepted; Rank IC [-0.0178, -0.0114, -0.0231]; long bp [3.39, 5.64, 4.61]; turnover 1.015; residual IC [-0.0105, -0.0052, -0.0014]
  [N63] SIGNED_DV_FLOW60 = (ts_sum((dollar_volume * sign((returns - mkt_ret))), 60) / (ts_sum(dollar_volume, 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0148, 0.0043, -0.0127]
  [N63] INTRADAY_SIGNED_VOL120 = (ts_sum((volume * sign((close - open))), 120) / (ts_sum(volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0231, 0.0037, -0.0007]
  [N63] FLOW_PRICE_DIVERGENCE60 = (rank((ts_sum((dollar_volume * sign((returns - mkt_ret))), 60) / (ts_sum(dollar_volume, 60) + 1))) - rank(ts_sum((returns - mkt_ret), 60)))  -> weak (mean |Rank IC| 0.0027 < 0.015); Rank IC [-0.0024, -0.0043, -0.0013]
  [N64] LAG_INDEX_CORR250 = ts_corr(returns, delay(index_ret, 1), 250)  -> redundant (residual IC [-0.0073, 0.0079, 0.0076] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0269, -0.0108, -0.0089]; long bp [4.98, -1.26, 0.02]; turnover 0.004
  [N64] PRICE_DELAY_SHARE120 = (abs(ts_corr(returns, delay(mkt_ret, 1), 120)) / ((abs(ts_corr(returns, mkt_ret, 120)) + abs(ts_corr(returns, delay(mkt_ret, 1), 120))) + 0.01))  -> weak (mean |Rank IC| 0.0069 < 0.015); Rank IC [-0.0091, -0.0042, -0.0075]
  [N64] LAG_EXCESS_RESPONSE120 = ts_corr((returns - mkt_ret), delay(mkt_ret, 1), 120)  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [-0.0201, -0.0054, -0.0051]
  [N65] ABSORB_FRAC120 = ts_mean(((volume > (1.5 * ts_mean(volume, 20))) * (abs((returns - mkt_ret)) < 0.01)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0085, -0.0137, 0.0099]
  [N65] ABSORB_DIRECTION120 = ts_mean((((volume > (1.5 * ts_mean(volume, 20))) * (abs((returns - mkt_ret)) < 0.01)) * sign((close - vwap))), 120)  -> weak (mean |Rank IC| 0.0028 < 0.015); Rank IC [-0.0064, -0.001, -0.0009]
  [N65] ABSORB_MINUS_BREAKOUT120 = (ts_mean(((volume > (1.5 * ts_mean(volume, 20))) * (abs((returns - mkt_ret)) < 0.01)), 120) - ts_mean(((volume > (1.5 * ts_mean(volume, 20))) * (abs((returns - mkt_ret)) > 0.03)), 120))  -> weak (mean |Rank IC| 0.0127 < 0.015); Rank IC [0.0085, 0.004, 0.0255]
  [N66] SHOCK_AGE120 = ts_argmax(abs((returns - mkt_ret)), 120)  -> weak (mean |Rank IC| 0.0067 < 0.015); Rank IC [-0.0137, -0.0049, -0.0014]
  [N66] UP_DOWN_SHOCK_ORDER120 = (ts_argmin((returns - mkt_ret), 120) - ts_argmax((returns - mkt_ret), 120))  -> weak (mean |Rank IC| 0.0039 < 0.015); Rank IC [0.0037, 0.0004, 0.0075]
  [N66] DRAWDOWN_TROUGH_AGE250 = ts_argmin((close / ts_max(close, 60)), 250)  -> invalid (look-back 310 > 252 days)
  [N67] INFO_DISCRETE120 = -((sign(ts_sum((returns - mkt_ret), 120)) * (ts_mean(((returns - mkt_ret) < 0), 120) - ts_mean(((returns - mkt_ret) > 0), 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0045, -0.0099, -0.0018]
  [N67] INFO_DISCRETE_SKIP240 = -((sign(delay(ts_sum((returns - mkt_ret), 220), 20)) * (delay(ts_mean(((returns - mkt_ret) < 0), 220), 20) - delay(ts_mean(((returns - mkt_ret) > 0), 220), 20))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0129, -0.0209, 0.0026]
  [N67] MODEST_MINUS_BIG_GAINS120 = (ts_mean((((returns - mkt_ret) > 0) * ((returns - mkt_ret) < 0.02)), 120) - ts_mean(((returns - mkt_ret) > 0.04), 120))  -> short_only (top-quintile excess {'y2019': -3.07, 'y2020': -2.88, 'y2021': 0.39} bp/day: no long-side signal); Rank IC [0.0175, 0.0175, 0.0233]; long bp [-3.07, -2.88, 0.39]; turnover 0.002
  [N68] RANGE_BREADTH_CORR60 = ts_corr(((high - low) / vwap), mkt_breadth, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.022, 0.0033, -0.0042]
  [N68] IDIO_VOL_MKT_CORR120 = -(ts_corr(abs((returns - mkt_ret)), abs(mkt_ret), 120))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [-0.0112, -0.0044, -0.018]
  [N68] WEAK_BREADTH_RANGE_SHARE120 = -((ts_mean(where((mkt_breadth < 0.3), ((high - low) / vwap), 0), 120) / (ts_mean(((high - low) / vwap), 120) + 1e-06)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0121, 0.0106, -0.0105]
  [N69] HIGH52_PROX_PERSIST60 = ts_mean(rank((close / ts_max(close, 250))), 60)  -> invalid (look-back 310 > 252 days)
  [N69] RANK_TAIL_BALANCE250 = (ts_mean((rank(returns) > 0.8), 250) - ts_mean((rank(returns) < 0.2), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0086, 0.0231, -0.0158]
  [N69] MONTHLY_WINNER_FREQ240 = ts_mean((rank(ts_sum((returns - mkt_ret), 20)) > 0.6), 240)  -> invalid (look-back 260 > 252 days)
  [N70] MAX_SURPRISE20_120 = -((ts_max((returns - mkt_ret), 20) / (ts_std(returns, 120) + 1e-06)))  -> short_only (top-quintile excess {'y2019': 1.95, 'y2020': -2.15, 'y2021': -1.0} bp/day: no long-side signal); Rank IC [0.0232, 0.0127, 0.0113]; long bp [1.95, -2.15, -1.0]; turnover 0.054
  [N70] TAIL_EVENT_FREQ120 = -(ts_mean(((returns - mkt_ret) > (2 * ts_std((returns - mkt_ret), 60))), 120))  -> weak (mean |Rank IC| 0.0106 < 0.015); Rank IC [0.0146, 0.0046, 0.0127]
  [N70] MAX_IN_VOL_EXPANSION = -((rank(ts_max((returns - mkt_ret), 20)) * rank((ts_std(returns, 10) / (ts_std(returns, 60) + 1e-06)))))  -> weak (mean |Rank IC| 0.0053 < 0.015); Rank IC [0.0104, 0.0054, 0.0002]

== Your task (round 8) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x mutate N9: Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression breakouts that predict f | factors: ['(ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))', '(ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06))', '(ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06))']
   - 1 x crossover N62 x N3: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N9 x N3: [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N33 x N5: [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus] x [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p]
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
