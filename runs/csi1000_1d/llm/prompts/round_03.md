You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 1000, replace up to 5 names a day,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 1000 members on each day (point-in-time), daily bars.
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

== Library: 26 factors in 14 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [2] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] INTRA_MINUS_OVERNIGHT60 = (ts_mean(log((close / open)), 60) - ts_mean(log((open / delay(close, 1))), 60)) | Rank IC [-0.0334, -0.0214, -0.0248] | long bp [3.67, 2.48, 4.21] | turnover 0.016 | residual IC [-0.0158, -0.014, -0.005]
  [1] IDIO_SHARE60 = (ts_std((returns - mkt_ret), 60) / (ts_std(returns, 60) + 1e-12)) | Rank IC [-0.0431, -0.0251, -0.0232] | long bp [6.63, 2.5, 7.67] | turnover 0.014 | residual IC [-0.0099, -0.0064, -0.0097]
  [1] LIMITUP_FREQ60 = ts_sum(limit_up, 60) | Rank IC [-0.0407, -0.0355, -0.0243] | long bp [nan, 17.2, nan] | turnover 0.012 | residual IC [-0.0119, -0.0087, -0.0002]
  [1] UP_VOL_SHARE40 = (ts_sum(where((returns > 0), volume, 0), 40) / (ts_sum(volume, 40) + 1e-12)) | Rank IC [-0.0243, -0.0155, -0.0242] | long bp [2.61, -0.32, 0.71] | turnover 0.036 | residual IC [-0.0052, -0.0055, -0.0052]
  [1] SPIKE_REJECT60 = ts_mean(where(((high / delay(close, 1)) > 1.06), ((high - close) / ((high - low) + 1e-12)), 0), 60) | Rank IC [-0.0385, -0.0355, -0.0328] | long bp [2.69, 1.43, 2.79] | turnover 0.008 | residual IC [-0.0093, -0.0089, -0.0034]
  [1] YOUNG_VOL_INTERACT = (rank(ts_std(returns, 20)) * (1 - rank(log((age + 1))))) | Rank IC [-0.0398, -0.036, -0.0409] | long bp [-0.02, -0.02, 1.71] | turnover 0.02 | residual IC [-0.0045, -0.0049, -0.0079]

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Seed library holds only short-horizon (1-20d) price momentum/reversal, volume ratio, volatility and candle-shape factors; no event flags, gaps, liquidity, market-relative, long-horizon or regime factors yet, so round 1 explores those gaps.
  N1 (explore, parent R, round 1): Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aft | tried 3, accepted 1, best |IC| 0.0298
      notes: Limit-up frequency over 60d is a stable negative predictor (|IC| 0.024-0.041) and survived the residual test, but long side is undefined in 2 of 3 years because most stocks have zero count; net limit balance is short-only, so limit events mainly identify losers to avoid.
  N2 (explore, parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their pe | tried 3, accepted 1, best |IC| 0.0148
      notes: Raw overnight momentum is weak, but the 60d intraday-minus-overnight spread is a steady negative signal with positive long bp and residual IC in all years; gap-fail frequency is close to threshold but fades in 2021.
  N3 (explore, parent R, round 1): Price impact per unit of traded value (Amihud illiquidity) and its change carry an illiquidity premium and liquidity-sho | tried 3, accepted 0, best |IC| 0.0222
      notes: Amihud level is unstable; its 20/120 trend has decent raw IC but mixed-sign residual and flat long side, so illiquidity changes are mostly spanned by Alpha158 volume features.
  N4 (explore, parent R, round 1): Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative strength predict returns via low- | tried 3, accepted 1, best |IC| 0.0143
      notes: Beta is unstable, while idiosyncratic share of risk is a robust negative factor with strong long bp and residual IC; index-relative medium-term strength is too weak, suggesting risk-composition rather than relative return carries information.
  N5 (explore, parent R, round 1): Long-horizon trend information (12-1 month momentum, 52-week-high anchoring, trend smoothness) is priced beyond the 5-60 | tried 3, accepted 0, best |IC| 0.0077
      notes: All long-horizon trend proxies (12-1 momentum, 52-week high, trend R2) are weak or sign-unstable in CSI 1000 over 2019-2021; drop long-horizon price momentum as a direction.
  N6 (explore, parent R, round 1): Lottery-like return distributions (extreme daily maxima, positive skew, asymmetric tails) are overpriced by retail inves | tried 3, accepted 0, best |IC| 0.0410
      notes: Lottery features have the largest raw IC (MAX_RET20 -0.04) but are short-only or fully explained by Alpha158 volatility/skew; they need conditioning on another dimension (volume, overnight) to add information.
  N7 (explore, parent R, round 1): How volume is distributed between up and down days, and how it co-moves with daily amplitude, reveals accumulation or di | tried 3, accepted 1, best |IC| 0.0138
      notes: Up-volume share over 40d passed with small but consistent residual IC; return-volume correlations are unstable or weak, so asymmetric volume splits work better than correlations.
  N8 (explore, parent R, round 1): Persistent intraday structure (closing above VWAP, closing location within the range, upper-shadow selling) over weeks t | tried 3, accepted 0, best |IC| 0.0109
      notes: Close-vs-VWAP and closing location are spanned by Alpha158 candle features; upper shadows carry nothing; intraday structure needs a different construction (path asymmetry, VWAP position) to be useful.
  N9 (explore, parent R, round 1): Volatility regimes (short-versus-long volatility term structure and volatility-of-volatility) predict returns as risk is | tried 3, accepted 0, best |IC| 0.0310
      notes: Volatility term-structure factors have solid negative IC but no long side (top quintile flat or negative); they are short-side signals and not useful for a long-only top-50 portfolio.
  N10 (explore, parent R, round 1): Stocks' behaviour conditional on market state (down days, breadth, asymmetric up/down co-movement) reveals defensive qua | tried 3, accepted 0, best |IC| 0.0110
      notes: Breadth correlation has strong raw IC and long bp but is redundant with Alpha158 + IDIO_SHARE60; down-market excess return and asymmetric correlation are weak or unstable.
  N11 (explore, parent R, round 2): Small caps incorporate market-wide information with a lag; stocks whose returns follow yesterday's market move (slow dif | tried 3, accepted 0, best |IC| 0.0051
  N12 (explore, parent R, round 2): Trading interruptions and listing age mark information and supply events: recently resumed stocks and young listings car | tried 3, accepted 1, best |IC| 0.0102
  N13 (explore, parent R, round 2): Whether volume chases past returns (attention-driven trading) or leads returns (informed trading) reveals the clientele  | tried 3, accepted 0, best |IC| 0.0055
  N14 (explore, parent R, round 2): The intraday path shape (upside excursion from the open versus downside probing, and where volume-weighted trading sits  | tried 3, accepted 0, best |IC| 0.0098
  N15 (mutate, parent N1, round 2): Near-limit intraday extremes that fail to hold (broken limit-ups, deep intraday panics that recover) reveal supply/deman | tried 3, accepted 1, best |IC| 0.0072
  N16 (mutate, parent N2, round 2): The risk structure of overnight versus intraday returns (how much variance arrives overnight, how often large gaps occur | tried 3, accepted 0, best |IC| 0.0083
  N17 (mutate, parent N4, round 2): Co-movement of trading activity (not returns) with market-wide flows, and the consistency of benchmark-relative performa | tried 3, accepted 0, best |IC| 0.0135
  N18 (crossover, parent N1, round 2): Limit events are informative differently depending on market state: limit-ups on weak-breadth days reflect idiosyncratic | tried 3, accepted 0, best |IC| 0.0126
  N19 (crossover, parent N7, round 2): Lottery-like extreme up days are overpriced mainly when accompanied by abnormal volume (retail frenzy); volume concentra | tried 3, accepted 0, best |IC| 0.0056
  N20 (crossover, parent N2, round 2): Lottery demand in A-shares expresses itself in speculative opening gaps; extreme and skewed overnight returns are overpr | tried 3, accepted 0, best |IC| 0.0265

== Over-used sub-formulas (rejected) ==
  (open / delay(close, 1))
  log((open / delay(close, 1)))

== Ledger: 60 candidates: weak 17, redundant 16, unstable 13, short_only 7, accepted 6, unoriginal 1 ==

== Previous round (2) ==
  [N11] LAG_MKT_CORR60 = ts_corr(returns, delay(mkt_ret, 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0035, -0.0029, -0.0]
  [N11] LAG_MINUS_SYNC_CORR120 = (ts_corr(returns, delay(mkt_ret, 1), 120) - ts_corr(returns, mkt_ret, 120))  -> redundant (residual IC [-0.006, -0.0037, 0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0375, -0.0258, -0.0184]; long bp [3.49, 1.37, 3.98]; turnover 0.007
  [N11] LAG_INDEX_BETA60 = (ts_cov(returns, delay(index_ret, 1), 60) / ((ts_std(index_ret, 60) * ts_std(index_ret, 60)) + 1e-12))  -> weak (mean |Rank IC| 0.0051 < 0.015); Rank IC [-0.001, -0.0091, -0.0053]
  [N12] SUSP_FREQ120 = ts_sum(suspended, 120)  -> weak (mean |Rank IC| 0.0074 < 0.015); Rank IC [-0.0137, -0.0046, -0.0038]
  [N12] LOG_AGE = log((age + 1))  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [0.01, 0.0044, 0.0161]
  [N12] YOUNG_VOL_INTERACT = (rank(ts_std(returns, 20)) * (1 - rank(log((age + 1)))))  -> accepted; Rank IC [-0.0398, -0.036, -0.0409]; long bp [-0.02, -0.02, 1.71]; turnover 0.02; residual IC [-0.0045, -0.0049, -0.0079]
  [N13] VOL_CHASE_CORR60 = ts_corr(delay(returns, 1), log(((volume + 1) / (delay(volume, 1) + 1))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0027, -0.0203, 0.0065]
  [N13] VOL_LEAD_CORR60 = ts_corr(delay(log(((volume + 1) / (delay(volume, 1) + 1))), 1), returns, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0042, 0.0024, -0.0023]
  [N13] ABSRET_ATTENTION_CORR60 = ts_corr(delay(abs(returns), 1), (volume / (ts_mean(volume, 20) + 1e-12)), 60)  -> redundant (residual IC [-0.0007, 0.0001, 0.0021] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0314, -0.0249, -0.0192]; long bp [3.79, 1.73, 1.17]; turnover 0.024
  [N14] EXCURSION_ASYM40 = ts_mean((log((high / open)) - log((open / low))), 40)  -> redundant (residual IC [0.0054, -0.0067, -0.0002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0317, -0.0259, -0.0294]; long bp [2.17, 0.47, -0.24]; turnover 0.023
  [N14] VWAP_RANGE_POS60 = ts_mean(((vwap - low) / ((high - low) + 1e-12)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0076, 0.0057, -0.0057]
  [N14] VWAP_POS_SHIFT_10_120 = (ts_mean(((vwap - low) / ((high - low) + 1e-12)), 10) - ts_mean(((vwap - low) / ((high - low) + 1e-12)), 120))  -> weak (mean |Rank IC| 0.0098 < 0.015); Rank IC [-0.011, -0.0076, -0.0109]
  [N15] BROKEN_LIMIT40 = ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 40)  -> redundant (residual IC [-0.0056, -0.0056, 0.0025] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.033, -0.0292, -0.0286]; long bp [nan, nan, nan]; turnover 0.019
  [N15] SPIKE_REJECT60 = ts_mean(where(((high / delay(close, 1)) > 1.06), ((high - close) / ((high - low) + 1e-12)), 0), 60)  -> accepted; Rank IC [-0.0385, -0.0355, -0.0328]; long bp [2.69, 1.43, 2.79]; turnover 0.008; residual IC [-0.0093, -0.0089, -0.0034]
  [N15] PANIC_ABSORB60 = ts_sum((((low / delay(close, 1)) < 0.94) * (close > open)), 60)  -> redundant (residual IC [-0.0047, -0.0052, -0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.027, -0.0257, -0.0202]; long bp [nan, -0.32, nan]; turnover 0.015
  [N16] OVN_VAR_SHARE60 = (ts_std(log((open / delay(close, 1))), 60) / (ts_std(returns, 60) + 1e-12))  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC [-0.0157, -0.0049, -0.0044]
  [N16] BIG_GAP_FREQ60 = ts_mean((abs(log((open / delay(close, 1)))) > 0.03), 60)  -> redundant (residual IC [-0.0014, -0.0091, -0.0005] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0337, -0.0347, -0.0247]; long bp [3.33, 6.48, 3.12]; turnover 0.011
  [N16] GAP_REVERSAL_CORR60 = ts_corr(log((open / delay(close, 1))), log((close / open)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0106, 0.002, -0.0007]
  [N17] VOL_BREADTH_CORR60 = ts_corr(log((volume + 1)), mkt_breadth, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0174, 0.023, -0.0076]
  [N17] VOL_MKTMOVE_CORR60 = ts_corr((volume / (ts_mean(volume, 20) + 1e-12)), abs(mkt_ret), 60)  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC [0.0253, 0.0108, 0.0045]
  [N17] REL_IR120 = (ts_mean((returns - index_ret), 120) / (ts_std((returns - index_ret), 120) + 1e-12))  -> redundant (residual IC [0.0056, 0.0133, 0.0037] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0251, -0.0077, -0.0186]; long bp [2.72, -4.42, 3.96]; turnover 0.011
  [N18] LIMITUP_WEAKMKT60 = ts_sum((limit_up * (mkt_breadth < 0.5)), 60)  -> redundant (residual IC [-0.003, 0.0009, -0.0007] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0361, -0.0296, -0.0205]; long bp [nan, nan, nan]; turnover 0.015
  [N18] LIMITUP_IDIO_SHARE60 = (ts_sum((limit_up * (1 - mkt_breadth)), 60) / (ts_sum(limit_up, 60) + 1))  -> unoriginal (structural similarity 1.00 with LIMITUP_FREQ60)
  [N18] LIMITDOWN_STRONGMKT60 = ts_sum((limit_down * (mkt_breadth > 0.5)), 60)  -> weak (mean |Rank IC| 0.0126 < 0.015); Rank IC [-0.0104, -0.0157, -0.0117]
  [N19] MAXRET_VOLSHOCK20 = ts_max((returns * (volume / (ts_mean(volume, 60) + 1e-12))), 20)  -> redundant (residual IC [-0.0013, -0.0003, -0.0053] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0495, -0.033, -0.0378]; long bp [3.17, -2.48, 0.77]; turnover 0.044
  [N19] EXTREME_DAY_VOL_SHARE60 = (ts_sum(where((returns > ts_quantile(returns, 60, 0.9)), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))  -> redundant (residual IC [-0.0011, 0.0031, 0.0023] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0238, -0.0194, -0.0216]; long bp [1.21, -0.4, 2.09]; turnover 0.02
  [N19] SIGNED_VOL_SKEW60 = ts_skew((sign(returns) * (volume / (ts_mean(volume, 20) + 1e-12))), 60)  -> weak (mean |Rank IC| 0.0056 < 0.015); Rank IC [-0.0072, -0.0082, -0.0015]
  [N20] MAX_OVN20 = ts_max(log((open / delay(close, 1))), 20)  -> short_only (top-quintile excess {'y2019': -0.6, 'y2020': -1.16, 'y2021': 0.26} bp/day: no long-side signal); Rank IC [-0.0288, -0.0246, -0.0261]; long bp [-0.6, -1.16, 0.26]; turnover 0.047
  [N20] OVN_SKEW60 = ts_skew(log((open / delay(close, 1))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0093, -0.0135, 0.0013]
  [N20] INTRA_MINUS_OVN_MAX20 = (ts_max(log((close / open)), 20) - ts_max(log((open / delay(close, 1))), 20))  -> short_only (top-quintile excess {'y2019': -2.81, 'y2020': -1.97, 'y2021': 0.62} bp/day: no long-side signal); Rank IC [-0.0224, -0.0169, -0.0275]; long bp [-2.81, -1.97, 0.62]; turnover 0.059

== Your task (round 3) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N2: Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their persistent divergence  | factors: ['ts_sum(log((open / delay(close, 1))), 20)', '(ts_mean(log((close / open)), 60) - ts_mean(log((open / delay(close, 1))), 60))', 'ts_mean(where((open > delay(close, 1)), (close < open), 0), 40)']
   - 1 x mutate N4: Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative strength predict returns via low-beta and idiosyncrat | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', '(ts_std((returns - mkt_ret), 60) / (ts_std(returns, 60) + 1e-12))', '(ts_sum((returns - index_ret), 60) - ts_sum((returns - index_ret), 5))']
   - 1 x crossover N4 x N7: [Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative str] x [How volume is distributed between up and down days, and how it co-moves with daily amplitu]
   - 1 x crossover N2 x N12: [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv] x [Trading interruptions and listing age mark information and supply events: recently resumed]
   - 1 x crossover N2 x N7: [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv] x [How volume is distributed between up and down days, and how it co-moves with daily amplitu]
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
