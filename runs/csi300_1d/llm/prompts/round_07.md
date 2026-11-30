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

== Library: 25 factors in 12 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N21 (explore, parent R, round 3): Investors anchor on their purchase price; the gap between the current price and the volume-weighted average cost of the  | tried 3, accepted 0, best |IC| 0.0064
      notes: Capital-gains overhang against 120/250-day VWAP cost flips sign (2020 positive, 2019/2021 negative); the 60-vs-250 cost-shift is stable (0.016) but has near-zero residual, so the anchoring signal is long momentum in disguise. Prune.
  N22 (explore, parent R, round 3): Serial dependence of daily returns (autocorrelation and variance ratio) measures how efficiently a stock absorbs informa | tried 3, accepted 0, best |IC| 0.0090
      notes: Raw return autocorrelation is same-signed negative but weak (0.009); variance-ratio and excess-return autocorrelation flip in 2021. Serial dependence of raw returns is too weak on large caps; only rank- or event-based persistence is worth trying.
  N23 (explore, parent R, round 3): Price impact (Amihud illiquidity) is only priced when it interacts with uncertainty: illiquid stocks during high-range r | tried 3, accepted 0, best |IC| 0.0130
      notes: Illiquidity interactions stay weak: down/up illiquidity asymmetry is sign-stable negative (0.013, 2020-driven), the 20/250 illiquidity shock is stable positive but 0.008. The liquidity direction stays reliable, but products with range do not lift it.
  N24 (explore, parent R, round 3): How the trading day unfolds over months (whether gains come at the open or are built through the session, and whether th | tried 3, accepted 0, best |IC| 0.0067
      notes: Long-horizon intraday structure (CLV stability, drawup vs drawdown, intraday-overnight correlation) all flip sign with 2020 as the outlier year; the shape of the trading day averaged over 120 days carries no stable signal.
  N25 (mutate, parent N9, round 3): The composition of volatility (overnight jumps versus intraday diffusion, range-based versus close-to-close) rather than | tried 3, accepted 0, best |IC| 0.0032
      notes: Volatility composition (gap variance share, Parkinson vs close-to-close, CLV dispersion) is near zero and unstable; how volatility is split adds nothing beyond its level. Prune.
  N26 (mutate, parent N5, round 3): Instead of price trends, the long-horizon trend in attention and participation (smooth, steady growth of traded value re | tried 3, accepted 0, best |IC| 0.0057
      notes: Trends in traded value (R-squared of dollar-volume trend, mean-vs-median dollar volume) flip sign, and the 250-day rank slope broke the look-back limit; long-horizon attention trends are not a usable mechanism.
  N27 (mutate, parent N3, round 3): Co-movement of a stock's trading activity (not its returns) with market-wide stress reveals how much it is used as a liq | tried 3, accepted 0, best |IC| 0.0127
      notes: Volume co-moving with market stress or breadth is positive in all years for the contemporaneous versions (0.0125-0.0127, 2019-heavy) but under the bar; the lagged version flips. Activity beta is a real but weak ingredient, worth combining with price impact.
  N28 (crossover, parent N3, round 3): Cross-sectional rank persistence is more informative when measured conditional on market breadth: stocks that rank high  | tried 3, accepted 0, best |IC| 0.0037
      notes: Breadth-conditioned rank persistence flips sign in every variant; conditioning cross-sectional ranks on breadth regimes destroys the signal of both parents. Prune.
  N29 (crossover, parent N5, round 3): Long-horizon momentum is more reliable for stocks whose volatility moves with market stress (systematic risk) than for s | tried 3, accepted 0, best |IC| 0.0077
      notes: Momentum times stress-range is a structural copy of MOM_250_20, 52-week-high times stress-range is weak, and sign-conditioning flips; the stress-range ingredient does not transfer to momentum.
  N30 (crossover, parent N5, round 3): Long-horizon strength measured through cross-sectional ranks (how consistently a stock's monthly relative performance st | tried 3, accepted 0, best |IC| 0.0048
      notes: Skip-month rank momentum normalised by rank volatility is strong on its own (0.027, sign-stable) but its residual is absorbed by XS_RANK_MEAN120 and MOM_250_20; rank-trend R-squared flips. Long-horizon relative strength is saturated.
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
  N52 (explore, parent R, round 6): Lottery demand: retail investors overpay for stocks that recently produced extreme single-day excess gains, so stocks wi | tried 3, accepted 0, best |IC| 0.0199
  N53 (explore, parent R, round 6): Betting against beta: leverage-constrained and retail investors push up high-beta stocks, so a stock's systematic exposu | tried 3, accepted 0, best |IC| 0.0171
  N54 (explore, parent R, round 6): Closing pressure: the close relative to the day's VWAP shows whether late-session (often institutional) demand pushed th | tried 3, accepted 0, best |IC| 0.0134
  N55 (mutate, parent N33, round 6): Instead of how persistent volume is, price stickiness (how often a stock's price barely moves, in absolute or market-rel | tried 3, accepted 0, best |IC| 0.0077
  N56 (mutate, parent N9, round 6): Instead of the level or regime of volatility, the asymmetry of a stock's idiosyncratic return distribution (excess-retur | tried 3, accepted 0, best |IC| 0.0119
  N57 (mutate, parent N5, round 6): Instead of the size or smoothness of a single long trend, the term structure of relative strength (whether excess return | tried 3, accepted 0, best |IC| 0.0166
  N58 (crossover, parent N9, round 6): Cross-sectional outperformance is more meaningful when it is measured per unit of risk and when it happens on relatively | tried 3, accepted 0, best |IC| 0.0141
  N59 (crossover, parent N33, round 6): Persistence and stability of trading activity combined with cross-sectional rank: whether a stock's relative abnormal vo | tried 3, accepted 0, best |IC| 0.0091
  N60 (crossover, parent N5, round 6): Long-horizon price strength is healthier when the volume peak came before the price peak and when current activity sits  | tried 3, accepted 0, best |IC| 0.0136

== Over-used sub-formulas (rejected) ==
  ((high / low) - 1)
  (abs(returns) / (dollar_volume + 1))
  log((high / low))
  log((volume + 1))

== Ledger: 180 candidates: unstable 80, weak 70, redundant 10, unoriginal 7, short_only 6, accepted 5, invalid 2 ==

== Previous round (6) ==
  [N51] LIMIT_NET250 = (ts_sum(limit_up, 250) - ts_sum(limit_down, 250))  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC [-0.0042, -0.0096, -0.0104]
  [N51] POST_LIMITUP_EXCESS250 = (ts_sum((delay(limit_up, 1) * (returns - mkt_ret)), 250) / (ts_sum(delay(limit_up, 1), 250) + 1))  -> weak (mean |Rank IC| 0.0111 < 0.015); Rank IC [-0.0106, -0.0146, -0.008]
  [N51] NEAR_LIMIT_NET60 = (ts_mean((returns > 0.07), 60) - ts_mean((returns < -0.07), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0008, -0.0049, -0.0158]
  [N52] MAX_EXCESS20 = -(ts_max((returns - mkt_ret), 20))  -> short_only (top-quintile excess {'y2019': -1.65, 'y2020': -4.54, 'y2021': 0.81} bp/day: no long-side signal); Rank IC [0.0247, 0.0111, 0.0239]; long bp [-1.65, -4.54, 0.81]; turnover 0.037
  [N52] MAX_TAIL_TO_VOL60 = -((ts_quantile((returns - mkt_ret), 60, 0.95) / (ts_std((returns - mkt_ret), 60) + 1e-06)))  -> weak (mean |Rank IC| 0.0085 < 0.015); Rank IC [0.0109, 0.0034, 0.0111]
  [N52] MAX_MIN_ASYM60 = -((ts_max((returns - mkt_ret), 60) + ts_min((returns - mkt_ret), 60)))  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC [0.0164, 0.0043, 0.0064]
  [N53] INDEX_BETA250 = -((ts_cov(returns, index_ret, 250) / ((ts_std(index_ret, 250) * ts_std(index_ret, 250)) + 1e-08)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0185, -0.0058, 0.0104]
  [N53] BETA_SHIFT60_250 = ((ts_cov(returns, index_ret, 250) / ((ts_std(index_ret, 250) * ts_std(index_ret, 250)) + 1e-08)) - (ts_cov(returns, index_ret, 60) / ((ts_std(index_ret, 60) * ts_std(index_ret, 60)) + 1e-08)))  -> weak (mean |Rank IC| 0.0043 < 0.015); Rank IC [-0.0034, -0.0017, -0.0078]
  [N53] INDEX_SYNC250 = -((ts_corr(returns, index_ret, 250) * ts_corr(returns, index_ret, 250)))  -> short_only (top-quintile excess {'y2019': 2.85, 'y2020': -4.23, 'y2021': -0.92} bp/day: no long-side signal); Rank IC [-0.0314, -0.01, -0.0098]; long bp [2.85, -4.23, -0.92]; turnover 0.001
  [N54] CLOSE_VWAP_MEAN20 = ts_mean(((close / vwap) - 1), 20)  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC [-0.0134, -0.0093, -0.0176]
  [N54] CLOSE_ABOVE_VWAP_FRAC60 = ts_mean((close > vwap), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.007, 0.0095, -0.0078]
  [N54] CLOSE_VWAP_XS_RANK60 = ts_mean(rank((close / vwap)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0034, 0.0078, -0.0109]
  [N55] ZERO_RET_FRAC120 = ts_mean((abs(returns) < 0.003), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0025, -0.001, 0.0185]
  [N55] IDIO_QUIET_FRAC120 = ts_mean((abs((returns - mkt_ret)) < 0.005), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0094, -0.0055, 0.0191]
  [N55] DOJI_FRAC60 = ts_mean(((abs((close - open)) / ((high - low) + (close * 0.0001))) < 0.15), 60)  -> weak (mean |Rank IC| 0.0044 < 0.015); Rank IC [0.0011, 0.0052, 0.0068]
  [N56] IDIO_SKEW120 = -(ts_skew((returns - mkt_ret), 120))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [0.014, 0.0166, 0.0051]
  [N56] TAIL_BALANCE120 = -(((ts_quantile((returns - mkt_ret), 120, 0.9) + ts_quantile((returns - mkt_ret), 120, 0.1)) / ((ts_quantile((returns - mkt_ret), 120, 0.9) - ts_quantile((returns - mkt_ret), 120, 0.1)) + 1e-06)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0149, -0.0057, 0.0069]
  [N56] INTRADAY_SKEW120 = -(ts_skew(((close / open) - 1), 120))  -> weak (mean |Rank IC| 0.0079 < 0.015); Rank IC [0.0021, 0.0178, 0.0038]
  [N57] HORIZON_AGREE = (((sign(ts_sum((returns - mkt_ret), 5)) + sign(ts_sum((returns - mkt_ret), 20))) + sign(ts_sum((returns - mkt_ret), 60))) + sign(ts_sum((returns - mkt_ret), 120)))  -> short_only (top-quintile excess {'y2019': -0.18, 'y2020': -3.09, 'y2021': -1.13} bp/day: no long-side signal); Rank IC [-0.0224, -0.0055, -0.022]; long bp [-0.18, -3.09, -1.13]; turnover 0.136
  [N57] MOM_ACCEL60_120 = (rank(ts_sum((returns - mkt_ret), 60)) - rank(delay(ts_sum((returns - mkt_ret), 120), 60)))  -> weak (mean |Rank IC| 0.0116 < 0.015); Rank IC [-0.0104, -0.0137, -0.0107]
  [N57] WEEKLY_HIT_RATE240 = ts_mean((ts_sum((returns - mkt_ret), 5) > 0), 240)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0173, 0.0313, -0.0033]
  [N58] VOLSCALED_RANK60 = ts_mean(rank((returns / (ts_std(returns, 20) + 1e-06))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0026, 0.0166, -0.0107]
  [N58] RANK_RANGE_REGIME = -((ts_mean(rank(log((high / low))), 20) - ts_mean(rank(log((high / low))), 120)))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0187, 0.0116, 0.0119]
  [N58] CALM_DAY_RANK60 = ts_mean((rank(returns) * (rank(log((high / low))) < 0.5)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0009, 0.0181, -0.0041]
  [N59] ABVOL_LEADS_RANK120 = ts_corr(rank(returns), delay(rank((volume / ts_mean(volume, 20))), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0095, 0.0148, -0.0012]
  [N59] STABLE_LIQ_RANK_STRENGTH = (ts_mean(rank(returns), 60) / (ts_std(rank(dollar_volume), 60) + 0.05))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0005, 0.0188, -0.0017]
  [N59] LIQ_RET_RANK_CORR120 = ts_corr(rank(dollar_volume), rank(returns), 120)  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC [-0.0176, -0.0035, -0.0063]
  [N60] PV_PEAK_LAG120 = (ts_argmax(volume, 120) - ts_argmax(close, 120))  -> weak (mean |Rank IC| 0.0136 < 0.015); Rank IC [-0.01, -0.0222, -0.0086]
  [N60] HIGH52_QUIET_VOLUME = (rank((close / ts_max(high, 252))) - rank((ts_mean(volume, 20) / ts_max(ts_mean(volume, 20), 120))))  -> redundant (residual IC [0.0043, -0.004, 0.0061] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0115, 0.0231, 0.0163]; long bp [0.05, 6.68, 1.92]; turnover 0.012
  [N60] HIGH52_X_VOLPEAK_AGE = (rank((close / ts_max(close, 250))) * rank(-(ts_argmax(volume, 120))))  -> weak (mean |Rank IC| 0.0052 < 0.015); Rank IC [0.0028, 0.0102, 0.0025]

== Your task (round 7) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x mutate N9: Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression breakouts that predict f | factors: ['(ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))', '(ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06))', '(ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06))']
   - 1 x mutate N5: Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high proximity) contain information beyond the 5-60 day  | factors: ['((delay(close, 20) / delay(close, 250)) - 1)', '(ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))', '((close / ts_max(high, 252)) - 1)']
   - 1 x crossover N9 x N3: [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain] x [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete]
   - 1 x crossover N5 x N10: [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p] x [Consistency of cross-sectional outperformance (how often and how stably a stock ranks high]
   - 1 x crossover N9 x N52: [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain] x [Lottery demand: retail investors overpay for stocks that recently produced extreme single-]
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
