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
  N11 (explore, parent R, round 2): Large-cap stocks absorb market-wide news with a lag; stocks whose returns load on yesterday's market move (price delay)  | tried 3, accepted 0, best |IC| 0.0140
      notes: Lagged-market loading is consistently negative in all three years (price delay 120 reached 0.014, 2019 strongest), but too weak alone; the delay-minus-contemporaneous difference works better than the raw lag correlation.
  N12 (explore, parent R, round 2): Stock returns show annual seasonality (recurring reporting, dividend and fund-rebalancing calendars), so a stock's retur | tried 3, accepted 0, best |IC| 0.0088
      notes: Annual seasonality is weak (best 0.0088) and the cross-sectional version flips sign; on CSI 300 daily data the one-year calendar echo does not carry enough signal, so prune.
  N13 (explore, parent R, round 2): Large opening gaps are information events; whether the market follows through or fades a gap during the same day shows w | tried 3, accepted 0, best |IC| 0.0025
      notes: Gap follow-through and gap-fill rates are near zero and flip sign; large gaps are too rare and too noisy on large caps, so prune gap-conditioned intraday returns.
  N14 (explore, parent R, round 2): How price behaves on abnormal-volume days separates informed flow from noise: returns realised on volume-shock days pers | tried 3, accepted 0, best |IC| 0.0136
      notes: Returns on high-volume days are reliably negative (VSHOCK_RET60 -0.017 mean) but redundant with short reversal and volume ratios; the volume-shock direction is already in Alpha158.
  N15 (mutate, parent N9, round 2): Rather than how much total volatility changes over time, its direction matters: downside versus upside semivariance and  | tried 3, accepted 0, best |IC| 0.0096
      notes: Semivariance share flips sign and idiosyncratic-vol share is weak; dollar-volume log-std is stable (-0.019) but absorbed by Alpha158 volume features, so plain volatility-shape variants add little.
  N16 (mutate, parent N5, round 2): How past returns arrived matters beyond their size: information that arrives continuously in small pieces (frog-in-the-p | tried 3, accepted 0, best |IC| 0.0037
      notes: Frog-in-the-pan and drawdown-age measures flip sign; up-day excess frequency is stable (0.019) with positive long bp every year but is fully explained by existing features (residual ~0).
  N17 (mutate, parent N3, round 2): Instead of overall co-movement with the market, a stock's exposure to the large-versus-small style spread (index minus e | tried 3, accepted 0, best |IC| 0.0131
      notes: Style-spread (index minus equal-weight) exposure is strong in 2019-2020 but reverses in 2021, reflecting the 2021 large-to-small style rotation; extreme-breadth-day excess returns are unstable.
  N18 (crossover, parent N9, round 2): How a stock's volatility moves with market stress (volatility beta) matters more than its return beta: stocks whose rang | tried 3, accepted 0, best |IC| 0.0173
      notes: Range correlation with absolute market return is the best signal of the round (0.0149, positive all years, 2019 and 2021 strong); its relative vol-of-vol version is short-only, so the positive co-movement of range with market stress is the ingredient to reuse.
  N19 (crossover, parent N10, round 2): Cross-sectional outperformance is more durable when it happens with stable or rising liquidity, and rank persistence in  | tried 3, accepted 0, best |IC| 0.0119
      notes: Liquidity-conditioned rank persistence is weak; dollar-volume rank drift is sign-stable negative (-0.012) and the illiquidity-adjusted rank mean is a structural copy, so combine via multiplication or conditioning, not additive rank spreads.
  N20 (crossover, parent N5, round 2): Long-horizon momentum built in liquid, low-price-impact trading reflects broad informed demand and persists, while momen | tried 3, accepted 0, best |IC| 0.0090
      notes: Momentum divided by impact or volatility flips sign in 2021 and additive rank combos are structural copies of MOM_250_20; the long-momentum ingredient remains 2020-heavy.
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
  N42 (explore, parent R, round 5): The shape of a stock's volume distribution over half a year (occasional bursts versus steady trading, and how deep its q | tried 3, accepted 0, best |IC| 0.0041
  N43 (explore, parent R, round 5): How much a stock trades when the market falls, and whether that volume is buying or selling, reveals whether it is used  | tried 3, accepted 0, best |IC| 0.0120
  N44 (explore, parent R, round 5): How much volatility a stock produces per unit of trading (volume-volatility elasticity) separates informed trading, whic | tried 3, accepted 0, best |IC| 0.0116
  N45 (mutate, parent N33, round 5): Instead of the day-to-day persistence of volume, where current activity sits relative to its own half-year peak and trou | tried 3, accepted 0, best |IC| 0.0187
  N46 (mutate, parent N9, round 5): Instead of the level or regime of a stock's own volatility, its behaviour in the market's worst days over a year (tail d | tried 3, accepted 0, best |IC| 0.0049
  N47 (mutate, parent N5, round 5): Instead of the size and smoothness of price trends, the excess return accumulated quietly on low-volume days (where no l | tried 3, accepted 0, best |IC| 0.0094
  N48 (crossover, parent N3, round 5): Durable relative strength combined with how a stock co-moves with market breadth: persistent relative winners whose lead | tried 3, accepted 0, best |IC| 0.0036
  N49 (crossover, parent N33, round 5): Long-horizon momentum is more reliable when trading activity is not self-reinforcing (low volume autocorrelation, so the | tried 3, accepted 0, best |IC| 0.0087
  N50 (crossover, parent N5, round 5): The 52-week-high idea moved into cross-sectional rank space: where a stock's current monthly relative strength stands ag | tried 3, accepted 0, best |IC| 0.0182

== Over-used sub-formulas (rejected) ==
  ((high / low) - 1)
  (abs(returns) / (dollar_volume + 1))
  log((volume + 1))

== Ledger: 150 candidates: unstable 68, weak 56, redundant 9, unoriginal 7, accepted 5, short_only 3, invalid 2 ==

== Previous round (5) ==
  [N41] LOG_AGE = log((age + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0042, -0.0016, 0.0056]
  [N41] YOUNG_LIQ_GROWTH = (rank(-(log((age + 1)))) * rank(log(((ts_mean(dollar_volume, 60) + 1) / (ts_mean(dollar_volume, 250) + 1)))))  -> weak (mean |Rank IC| 0.0066 < 0.015); Rank IC [0.0062, 0.0091, 0.0044]
  [N41] YOUNG_REL_STRENGTH = ((age < 500) * ts_mean(rank(returns), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0019, -0.0013, -0.0016]
  [N42] VOL_SKEW120 = ts_skew(log((volume + 1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0005, -0.0149, 0.002]
  [N42] VOL_TAIL_RATIO120 = log(((ts_quantile(volume, 120, 0.9) + 1) / (ts_median(volume, 120) + 1)))  -> redundant (residual IC [0.0008, -0.0062, 0.0083] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0161, -0.0322, -0.0063]; long bp [4.76, 10.47, 2.37]; turnover 0.005
  [N42] VOL_QUIET_DEPTH120 = log(((ts_median(volume, 120) + 1) / (ts_quantile(volume, 120, 0.1) + 1)))  -> redundant (residual IC [0.0008, -0.008, 0.0062] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.022, -0.0199, -0.0089]; long bp [3.67, 2.64, -0.72]; turnover 0.007
  [N43] DOWNMKT_VOL_SHARE120 = (ts_sum(((index_ret < 0) * volume), 120) / (ts_sum(volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0153, -0.01, 0.0042]
  [N43] STRESS_DV_ABNORMAL120 = ((ts_sum(((mkt_breadth < 0.3) * dollar_volume), 120) / (ts_sum((mkt_breadth < 0.3), 120) + 1)) / (ts_mean(dollar_volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0023, -0.0133, 0.0065]
  [N43] AGAINST_TAPE_VOL120 = (ts_sum((((returns > 0) * (mkt_ret < 0)) * volume), 120) / (ts_sum(((mkt_ret < 0) * volume), 120) + 1))  -> weak (mean |Rank IC| 0.0120 < 0.015); Rank IC [-0.0253, -0.0033, -0.0074]
  [N44] VOL_RANGE_CORR120 = ts_corr(log((volume + 1)), log((high / low)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0012, -0.0139, 0.0038]
  [N44] VOL_RANGE_CHG_CORR60 = ts_corr(delta(log((volume + 1)), 1), delta(log((high / low)), 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0056, -0.0051, -0.0004]
  [N44] RANGE_OUTRUNS_VOL = (log((ts_mean(log((high / low)), 20) / (ts_mean(log((high / low)), 120) + 1e-06))) - log(((ts_mean(volume, 20) + 1) / (ts_mean(volume, 120) + 1))))  -> weak (mean |Rank IC| 0.0116 < 0.015); Rank IC [0.0042, 0.0116, 0.0191]
  [N45] VOL_PEAK_DIST120 = log(((ts_mean(volume, 5) + 1) / (ts_max(volume, 120) + 1)))  -> weak (mean |Rank IC| 0.0074 < 0.015); Rank IC [-0.0074, -0.0007, -0.0142]
  [N45] VOL_PEAK_AGE120 = ts_argmax(volume, 120)  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [-0.0137, -0.0163, -0.0141]
  [N45] DV_TROUGH_LIFT = log(((ts_mean(dollar_volume, 20) + 1) / (ts_min(ts_mean(dollar_volume, 20), 120) + 1)))  -> short_only (top-quintile excess {'y2019': 1.22, 'y2020': -1.85, 'y2021': -0.37} bp/day: no long-side signal); Rank IC [-0.0267, -0.0151, -0.0142]; long bp [1.22, -1.85, -0.37]; turnover 0.008
  [N46] CRASH_EXCESS250 = (ts_sum(((mkt_ret < -0.02) * (returns - mkt_ret)), 250) / (ts_sum((mkt_ret < -0.02), 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0011, -0.0034, 0.014]
  [N46] CRASH_RANK250 = (ts_sum(((mkt_breadth < 0.25) * rank(returns)), 250) / (ts_sum((mkt_breadth < 0.25), 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0051, 0.0087, 0.0082]
  [N46] CRASH_PANIC_VOL250 = ((ts_sum(((mkt_ret < -0.02) * log((volume + 1))), 250) / (ts_sum((mkt_ret < -0.02), 250) + 1)) - ts_mean(log((volume + 1)), 250))  -> weak (mean |Rank IC| 0.0049 < 0.015); Rank IC [0.0029, 0.0057, 0.0062]
  [N47] QUIET_DRIFT60 = ts_sum(where((volume < ts_median(volume, 60)), (returns - mkt_ret), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0104, 0.0169, -0.001]
  [N47] QUIET_MINUS_LOUD60 = ts_sum(where((volume < ts_median(volume, 60)), (returns - mkt_ret), -((returns - mkt_ret))), 60)  -> redundant (residual IC [0.0012, 0.0019, 0.0006] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0209, 0.0107, 0.0153]; long bp [0.75, -1.72, 3.06]; turnover 0.019
  [N47] QUIET_DRIFT_EFF120 = (ts_sum(where((volume < ts_median(volume, 60)), (returns - mkt_ret), 0), 120) / (ts_sum(abs((returns - mkt_ret)), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0096, 0.0225, -0.0038]
  [N48] BREADTH_CORR_X_RANKMEAN = (rank(ts_corr(returns, mkt_breadth, 60)) * rank(ts_mean(rank(returns), 120)))  -> unoriginal (structural similarity 1.00 with XS_RANK_MEAN120)
  [N48] WEEKLY_RANK_BREADTH_CORR120 = ts_corr(ts_mean(rank(returns), 5), ts_mean(mkt_breadth, 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0034, -0.0014, -0.0127]
  [N48] RANKMEAN_LOW_BREADTH_BETA = (ts_mean(rank(returns), 120) - ((ts_cov(rank(returns), mkt_breadth, 120) / ((ts_std(mkt_breadth, 120) * ts_std(mkt_breadth, 120)) + 1e-06)) * 0.1))  -> unoriginal (structural similarity 1.00 with XS_RANK_MEAN120)
  [N49] MOM_X_LOW_VOLPERSIST = (rank(((delay(close, 20) / delay(close, 250)) - 1)) * rank(-(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120))))  -> unoriginal (structural similarity 1.00 with MOM_250_20)
  [N49] WEEKLY_RET_AUTOCORR240 = ts_corr(ts_sum(returns, 5), delay(ts_sum(returns, 5), 5), 240)  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [-0.0207, -0.0001, -0.0054]
  [N49] MOM_IF_CALM_VOLUME = where((rank(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)) < 0.5), rank(((delay(close, 20) / delay(close, 250)) - 1)), 0.5)  -> unoriginal (structural similarity 1.00 with MOM_250_20)
  [N50] RANK_PEAK_GAP230 = (ts_mean(rank(returns), 20) - ts_max(ts_mean(rank(returns), 20), 230))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0108, -0.0174, 0.0008]
  [N50] RANK_PEAK_AGE230 = ts_argmax(ts_mean(rank(returns), 20), 230)  -> weak (mean |Rank IC| 0.0089 < 0.015); Rank IC [-0.0104, -0.0087, -0.0075]
  [N50] RANK_FLOOR230 = ts_min(ts_mean(rank(returns), 20), 230)  -> short_only (top-quintile excess {'y2019': 0.55, 'y2020': -2.22, 'y2021': 0.27} bp/day: no long-side signal); Rank IC [0.018, 0.0166, 0.0201]; long bp [0.55, -2.22, 0.27]; turnover 0.002

== Your task (round 6) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N33: Persistence of trading activity and of volatility (volume autocorrelation, volatility clustering, liquidity-rank stability) separates steady | factors: ['ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120)', 'ts_corr(abs(returns), delay(abs(returns), 1), 120)', 'ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)']
   - 1 x mutate N9: Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression breakouts that predict f | factors: ['(ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))', '(ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06))', '(ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06))']
   - 1 x mutate N5: Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high proximity) contain information beyond the 5-60 day  | factors: ['((delay(close, 20) / delay(close, 250)) - 1)', '(ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))', '((close / ts_max(high, 252)) - 1)']
   - 1 x crossover N9 x N10: [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain] x [Consistency of cross-sectional outperformance (how often and how stably a stock ranks high]
   - 1 x crossover N33 x N10: [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus] x [Consistency of cross-sectional outperformance (how often and how stably a stock ranks high]
   - 1 x crossover N5 x N45: [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p] x [Instead of the day-to-day persistence of volume, where current activity sits relative to i]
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
