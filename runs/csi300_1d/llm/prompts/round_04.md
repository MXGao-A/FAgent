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

== Library: 24 factors in 11 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Round 0 only seeded 20 short-horizon (1-20 day) Alpha158 price/volume features; no expansions were tested yet, so there is no evidence beyond the fact that short momentum, reversal, volatility and volume-ratio themes are already covered and will be absorbed by the residual regression.
  N1 (explore, parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns carry different investor clienteles in A-shares; persiste | tried 3, accepted 0, best |IC| 0.0125
      notes: Overnight vs intraday split gave nothing usable: overnight momentum and gap-intraday correlation flip sign, and intraday-minus-overnight is consistently negative but weak (0.0125); the raw 20-day split is probably absorbed by short reversal, so try event-conditioned gaps rather than sums.
  N2 (explore, parent R, round 1): Price impact per unit of traded value (Amihud illiquidity) and long-horizon changes in trading value capture a liquidity | tried 3, accepted 0, best |IC| 0.0147
      notes: Liquidity signals are sign-stable in all three years (Amihud negative, dollar-volume trend negative, Amihud change positive) but just under the 0.015 bar; the direction is reliable, so combining liquidity with another dimension is the most promising route.
  N3 (explore, parent R, round 1): How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) determines its risk premium and de | tried 3, accepted 1, best |IC| 0.0113
      notes: Breadth correlation was accepted with a strong 2019 residual IC; market-return correlation was same-signed but weak and down-capture was near zero, so how a stock co-moves with market breadth carries more information than the level of its excess return.
  N4 (explore, parent R, round 1): Price-limit hits are discrete attention and constraint events in A-shares; their frequency and recency predict continuat | tried 3, accepted 0, best |IC| 0.0115
      notes: Limit-hit counts and recency are sign-stable (frequent recent limit-ups predict underperformance) but weak at about 0.010-0.012; on CSI 300 the events are too rare to stand alone and need to be combined with other conditions.
  N5 (explore, parent R, round 1): Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high proximity) contain information  | tried 3, accepted 1, best |IC| 0.0118
      notes: 12-1 momentum was accepted but its signal sits almost entirely in 2020 (long bp 14 versus -1.6 in 2021); trend R-squared and 52-week-high proximity follow the same 2020-heavy pattern, so further price-trend variants would duplicate it.
  N6 (explore, parent R, round 1): The shape of the return distribution (skewness, extreme daily gains, tail asymmetry) captures lottery preference, which  | tried 3, accepted 0, best |IC| 0.0084
      notes: Return-distribution shape (skew, max return, tail asymmetry) is weak or unstable on large caps; lottery effects look small in CSI 300 and this branch should be pruned.
  N7 (explore, parent R, round 1): Where volume concentrates (up versus down days, high versus low price) reveals the direction of informed accumulation or | tried 3, accepted 0, best |IC| 0.0120
      notes: Volume-weighted return gap is sign-stable but weak; up-volume share and volume/abs-return correlation flip sign, so plain volume-direction concentration is noise and needs conditioning on specific events.
  N8 (explore, parent R, round 1): Persistent intraday positioning of the close relative to VWAP and to the day's range reflects end-of-day institutional b | tried 3, accepted 0, best |IC| 0.0143
      notes: Close-vs-VWAP, upper shadow and CLV are all consistently negative (closing strong predicts mild reversal) but weak, and their 2020 values are close to zero; they overlap with the full ROC0/shadow family.
  N9 (explore, parent R, round 1): Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression brea | tried 3, accepted 1, best |IC| 0.0119
      notes: Range vol-of-vol over 60 days was accepted (negative sign, strongest in 2019-2020); short-versus-long vol and range-expansion ratios are sign-stable but weak, so the second moment of uncertainty adds information but its level does not.
  N10 (explore, parent R, round 1): Consistency of cross-sectional outperformance (how often and how stably a stock ranks high) distinguishes durable relati | tried 3, accepted 1, best |IC| 0.0111
      notes: Mean cross-sectional rank over 120 days was accepted but is long-side negative in 2021; beat-index frequency and rank dispersion flip sign, so persistence is useful only as a slow-moving mean and not as a frequency count.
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
  N22 (explore, parent R, round 3): Serial dependence of daily returns (autocorrelation and variance ratio) measures how efficiently a stock absorbs informa | tried 3, accepted 0, best |IC| 0.0090
  N23 (explore, parent R, round 3): Price impact (Amihud illiquidity) is only priced when it interacts with uncertainty: illiquid stocks during high-range r | tried 3, accepted 0, best |IC| 0.0130
  N24 (explore, parent R, round 3): How the trading day unfolds over months (whether gains come at the open or are built through the session, and whether th | tried 3, accepted 0, best |IC| 0.0067
  N25 (mutate, parent N9, round 3): The composition of volatility (overnight jumps versus intraday diffusion, range-based versus close-to-close) rather than | tried 3, accepted 0, best |IC| 0.0032
  N26 (mutate, parent N5, round 3): Instead of price trends, the long-horizon trend in attention and participation (smooth, steady growth of traded value re | tried 3, accepted 0, best |IC| 0.0057
  N27 (mutate, parent N3, round 3): Co-movement of a stock's trading activity (not its returns) with market-wide stress reveals how much it is used as a liq | tried 3, accepted 0, best |IC| 0.0127
  N28 (crossover, parent N3, round 3): Cross-sectional rank persistence is more informative when measured conditional on market breadth: stocks that rank high  | tried 3, accepted 0, best |IC| 0.0037
  N29 (crossover, parent N5, round 3): Long-horizon momentum is more reliable for stocks whose volatility moves with market stress (systematic risk) than for s | tried 3, accepted 0, best |IC| 0.0077
  N30 (crossover, parent N5, round 3): Long-horizon strength measured through cross-sectional ranks (how consistently a stock's monthly relative performance st | tried 3, accepted 0, best |IC| 0.0048

== Over-used sub-formulas (rejected) ==
  ((high / low) - 1)

== Ledger: 90 candidates: weak 38, unstable 37, redundant 5, accepted 4, unoriginal 3, invalid 2, short_only 1 ==

== Previous round (3) ==
  [N21] CGO_VWAP120 = ((close / (ts_sum((vwap * volume), 120) / (ts_sum(volume, 120) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0091, 0.0094, -0.0096]
  [N21] CGO_VWAP250 = ((close / (ts_sum((vwap * dollar_volume), 250) / (ts_sum(dollar_volume, 250) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.001, 0.0212, -0.001]
  [N21] CGO_SHIFT = (((ts_sum((vwap * volume), 60) / (ts_sum(volume, 60) + 1)) / (ts_sum((vwap * volume), 250) / (ts_sum(volume, 250) + 1))) - 1)  -> redundant (residual IC [0.0001, 0.0044, 0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0094, 0.0281, 0.0094]; long bp [5.03, 15.97, -0.74]; turnover 0.0
  [N22] AUTOCORR120 = ts_corr(returns, delay(returns, 1), 120)  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC [-0.0091, -0.0125, -0.0055]
  [N22] VARIANCE_RATIO120 = (ts_std(ts_sum(returns, 5), 120) / ((ts_std(returns, 120) * 2.236) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0061, -0.0126, 0.0015]
  [N22] EXCESS_AUTOCORR120 = ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0057, -0.008, 0.0015]
  [N23] ILLIQ_X_RANGE60 = (rank(ts_mean((abs(returns) / (dollar_volume + 1)), 60)) * rank(ts_mean(((high / low) - 1), 60)))  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC [-0.0036, -0.007, -0.0143]
  [N23] ILLIQ_SHOCK20_250 = log(((ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-12) / (ts_mean((abs(returns) / (dollar_volume + 1)), 250) + 1e-12)))  -> weak (mean |Rank IC| 0.0082 < 0.015); Rank IC [0.0101, 0.0058, 0.0087]
  [N23] ILLIQ_DOWN_UP120 = (ts_sum(where((returns < 0), (abs(returns) / (dollar_volume + 1)), 0), 120) / (ts_sum(where((returns > 0), (abs(returns) / (dollar_volume + 1)), 0), 120) + 1e-12))  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [-0.0064, -0.0305, -0.0021]
  [N24] CLV_STABILITY120 = (ts_mean(((close - low) / ((high - low) + 1e-06)), 120) / (ts_std(((close - low) / ((high - low) + 1e-06)), 120) + 0.01))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0008, 0.0196, -0.0002]
  [N24] DRAWUP_DRAWDOWN_INTRA120 = (ts_mean(log((high / open)), 120) - ts_mean(log((open / low)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0118, 0.0066, 0.0028]
  [N24] INTRA_OVN_CORR120 = ts_corr(((close / open) - 1), ((open / delay(close, 1)) - 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0076, -0.0002, -0.0014]
  [N25] GAP_VAR_SHARE60 = (ts_sum((((open / delay(close, 1)) - 1) * ((open / delay(close, 1)) - 1)), 60) / (ts_sum((returns * returns), 60) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0022, 0.0064, 0.0049]
  [N25] PARK_CC_RATIO60 = (ts_mean((log((high / low)) * log((high / low))), 60) / (ts_mean((returns * returns), 60) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0073, 0.0003, 0.0073]
  [N25] CLV_DISPERSION60 = ts_std(((close - low) / ((high - low) + 1e-06)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0028, -0.0074, 0.0005]
  [N26] DV_TREND_QUALITY120 = (ts_rsquare(log((ts_mean(dollar_volume, 20) + 1)), 120) * sign(ts_slope(log((ts_mean(dollar_volume, 20) + 1)), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0037, 0.0124, -0.0069]
  [N26] DV_RANK_SLOPE250 = ts_slope(ts_mean(rank(dollar_volume), 20), 250)  -> invalid (look-back 270 > 252 days)
  [N26] DV_STABILITY250 = (ts_mean(log((dollar_volume + 1)), 250) - log((ts_median(dollar_volume, 250) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0062, -0.0145, 0.0036]
  [N27] VOL_MKTABS_CORR120 = ts_corr(log((volume + 1)), abs(mkt_ret), 120)  -> weak (mean |Rank IC| 0.0125 < 0.015); Rank IC [0.0269, 0.0017, 0.0089]
  [N27] VRATIO_BREADTH_CORR60 = ts_corr((volume / (ts_mean(volume, 20) + 1)), mkt_breadth, 60)  -> weak (mean |Rank IC| 0.0127 < 0.015); Rank IC [0.0243, 0.0047, 0.0091]
  [N27] DV_LAG_STRESS_CORR60 = ts_corr(log((dollar_volume + 1)), delay(abs(mkt_ret), 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0012, -0.0021, 0.0067]
  [N28] LOW_BREADTH_RANK120 = (ts_sum(where((mkt_breadth < 0.4), rank(returns), 0), 120) / (ts_sum((mkt_breadth < 0.4), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0075, 0.0084, 0.0102]
  [N28] BREADTH_RANK_ASYM120 = ((ts_sum(where((mkt_breadth > 0.6), rank(returns), 0), 120) / (ts_sum((mkt_breadth > 0.6), 120) + 1)) - (ts_sum(where((mkt_breadth < 0.4), rank(returns), 0), 120) / (ts_sum((mkt_breadth < 0.4), 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0129, 0.0009, -0.0047]
  [N28] RANK_BREADTH_CORR120 = ts_corr(rank(returns), mkt_breadth, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0107, 0.0034, -0.0067]
  [N29] MOM_X_STRESS_RANGE = (rank(((delay(close, 20) / delay(close, 250)) - 1)) * rank(ts_corr(((high / low) - 1), abs(mkt_ret), 60)))  -> unoriginal (structural similarity 1.00 with MOM_250_20)
  [N29] HIGH52_X_STRESS_RANGE = (rank(((close / ts_max(high, 252)) - 1)) * rank(ts_corr(((high / low) - 1), abs(mkt_ret), 120)))  -> weak (mean |Rank IC| 0.0077 < 0.015); Rank IC [-0.0049, -0.0079, -0.0103]
  [N29] STRESS_RANGE_TREND = (ts_corr(((high / low) - 1), abs(mkt_ret), 60) * sign(ts_sum((returns - mkt_ret), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0084, 0.0107, -0.0032]
  [N30] MONTHLY_RANK_HIT250 = ts_mean((rank(ts_sum(returns, 20)) > 0.5), 250)  -> invalid (look-back 270 > 252 days)
  [N30] RANK_TREND_RSQ120 = (ts_rsquare(ts_sum((rank(returns) - 0.5), 120), 120) * sign(ts_mean((rank(returns) - 0.5), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0047, -0.0054, 0.0102]
  [N30] RANK_MOM_SKIP = (delay(ts_mean(rank(returns), 230), 20) / (ts_std(rank(returns), 250) + 0.01))  -> redundant (residual IC [0.009, 0.0042, 0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0276, 0.0413, 0.0162]; long bp [1.76, 10.74, -0.87]; turnover 0.01

== Your task (round 4) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N9: Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertainty shocks and compression breakouts that predict f | factors: ['(ts_std(returns, 10) / (ts_std(returns, 120) + 1e-06))', '(ts_mean(((high / low) - 1), 5) / (ts_mean(((high / low) - 1), 60) + 1e-06))', '(ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06))']
   - 1 x mutate N5: Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high proximity) contain information beyond the 5-60 day  | factors: ['((delay(close, 20) / delay(close, 250)) - 1)', '(ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))', '((close / ts_max(high, 252)) - 1)']
   - 1 x mutate N3: How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) determines its risk premium and defensive quality, whi | factors: ['ts_corr(returns, mkt_ret, 120)', '(ts_sum(where((mkt_ret < 0), (returns - mkt_ret), 0), 60) / (ts_sum((mkt_ret < 0), 60) + 1))', 'ts_corr(returns, mkt_breadth, 60)']
   - 1 x crossover N3 x N2: [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete] x [Price impact per unit of traded value (Amihud illiquidity) and long-horizon changes in tra]
   - 1 x crossover N3 x N10: [How a stock co-moves with the market (beta, down-market capture, breadth sensitivity) dete] x [Consistency of cross-sectional outperformance (how often and how stably a stock ranks high]
   - 1 x crossover N18 x N2: [How a stock's volatility moves with market stress (volatility beta) matters more than its ] x [Price impact per unit of traded value (Amihud illiquidity) and long-horizon changes in tra]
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
