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

== Library: 37 factors in 25 families (family size, representative, stats) ==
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
  [1] VWAP_CLOSE_GAP_STD60 = ts_std(((close / vwap) - 1), 60) | Rank IC [-0.0363, -0.0383, -0.0332] | long bp [0.86, 2.1, 1.54] | turnover 0.003 | residual IC [-0.0057, -0.0124, -0.0018]
  [1] WEEKLY_SEASON5 = (((((delay(returns, 3) + delay(returns, 8)) + delay(returns, 13)) + delay(returns, 18)) + delay(returns, 23)) / 5) | Rank IC [-0.0214, -0.012, -0.0218] | long bp [3.52, -1.22, 2.78] | turnover 1.021 | residual IC [-0.0119, -0.0039, -0.0052]
  [1] IDIO_CUM_ZSCORE20_120 = ts_zscore(ts_sum((returns - mkt_ret), 20), 120) | Rank IC [-0.0483, -0.028, -0.0226] | long bp [4.45, -0.46, -1.92] | turnover 0.064 | residual IC [-0.0075, -0.0136, -0.0029]
  [1] LOUD_MINUS_QUIET_RET60 = (ts_mean(where((volume > ts_mean(volume, 20)), returns, 0), 60) - ts_mean(where((volume < ts_mean(volume, 20)), returns, 0), 60)) | Rank IC [-0.0305, -0.0247, -0.0273] | long bp [2.33, 0.88, 1.72] | turnover 0.015 | residual IC [-0.0065, -0.0066, -0.0022]
  [1] POST_LIMITUP_VOLJUMP120 = ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120) | Rank IC [-0.036, -0.0316, -0.0208] | long bp [5.12, 3.73, 9.36] | turnover 0.006 | residual IC [-0.0085, -0.0068, -0.0031]
  [1] GAPDOWN_FREQ120 = ts_mean((open < (0.97 * delay(close, 1))), 120) | Rank IC [-0.0296, -0.033, -0.0214] | long bp [1.17, 2.73, 0.51] | turnover 0.006 | residual IC [-0.0057, -0.0126, -0.0008]
  [1] RANKVOL_RANKRET_CORR60 = ts_corr(rank(returns), rank((volume / ts_mean(volume, 20))), 60) | Rank IC [-0.0265, -0.0139, -0.0179] | long bp [2.55, 0.0, 1.18] | turnover 0.026 | residual IC [-0.0134, -0.004, -0.0027]
  [1] TREND_ACCEL240 = (log((close / delay(close, 60))) - (log((delay(close, 60) / delay(close, 240))) / 3)) | Rank IC [-0.0302, -0.0213, -0.0253] | long bp [3.17, 0.79, 2.17] | turnover 0.026 | residual IC [-0.0052, -0.0082, -0.0066]
  [1] NONLIMIT_MOM240 = ts_sum(where(((limit_up + limit_down) > 0), 0, (returns - mkt_ret)), 240) | Rank IC [0.0156, 0.0247, 0.0051] | long bp [3.58, 9.17, 3.71] | turnover 0.004 | residual IC [0.0113, 0.0154, 0.0094]
  [1] POST_LIMITDOWN_VOLJUMP240 = ts_mean(where((delay(limit_down, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 240) | Rank IC [-0.026, -0.0184, -0.0147] | long bp [0.58, 1.62, 12.68] | turnover 0.006 | residual IC [-0.0054, -0.0099, -0.0009]
  [1] RANGE_VOLOFVOL60 = (ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-12)) | Rank IC [-0.0291, -0.0278, -0.0061] | long bp [7.4, 4.44, 3.51] | turnover 0.013 | residual IC [-0.0093, -0.0059, -0.001]

== Hypothesis tree (most recent 40 nodes) ==
  N241 (explore, parent R, round 25): The long-horizon balance of upper and lower candle shadows measures persistent intraday selling into strength versus buy | tried 3, accepted 0, best |IC| 0.0175
      notes: Shadow imbalance has a consistent negative sign but is just below threshold (0.0146), the upper-shadow median is short_only and the lower-shadow shift is redundant; candle-shadow balance is spanned by Alpha158 KUP/KLOW features.
  N242 (explore, parent R, round 25): Where VWAP sits inside the daily range shows where volume actually transacts: trading concentrated near the day's highs  | tried 3, accepted 0, best |IC| 0.0136
      notes: VWAP position in the range flips sign in 2021 and VWAP-vs-mid levels and shifts are weak (<= 0.014); where volume transacts inside the day carries no usable signal.
  N243 (explore, parent R, round 25): Return seasonality at monthly and annual cycles (recurring flows such as reporting seasons, dividend timing and month-en | tried 3, accepted 0, best |IC| 0.0083
      notes: Annual and monthly return seasonality is weak (<= 0.008) or flips sign; only the 5-day weekly cycle (WEEKLY_SEASON5) works, longer cycles are dead.
  N244 (explore, parent R, round 25): How often a stock has flat days (near-zero returns, doji candles) measures trading friction and indecision: illiquidity  | tried 3, accepted 0, best |IC| 0.0167
      notes: Zero-return frequency has a stable positive sign (0.015-0.020) but no long side, doji frequency and its shift are weak; illiquidity via flat days only identifies losers to avoid, not winners.
  N245 (mutate, parent N44, round 25): Instead of idio price overshoot, the instability of a stock's cross-sectional attention: how much its traded-value rank  | tried 3, accepted 0, best |IC| 0.0139
      notes: Traded-value rank instability has raw IC -0.02 to -0.03 but residuals flip sign and the 2021 long side is negative; attention instability is spanned by volume and volatility features.
  N246 (mutate, parent N1, round 25): Instead of limit closes, the listing life cycle: young stocks move from IPO hype to seasoning, and their drawdown from t | tried 3, accepted 0, best |IC| 0.0041
      notes: Young-stock drawdown flips sign, young idio runs are weak and the young x attention interaction is redundant against YOUNG_VOL_INTERACT; the listing life cycle is exhausted.
  N247 (mutate, parent N70, round 25): Instead of volume on limit days, the volume-weighted cost basis of holders: the gap between price and the volume-weighte | tried 3, accepted 0, best |IC| 0.0136
      notes: Capital-gains overhang and VW cost premium are weak or redundant with negative 2021 long bp; holder cost basis behaves like a long-horizon price position and is spanned.
  N248 (crossover, parent N44, round 25): The idiosyncratic response right after limit events (continuation or reversal on the day after a limit-up or limit-down, | tried 3, accepted 0, best |IC| 0.0145
      notes: Post-limit idio responses are weak (post-limit-down 0.0145, just below threshold, positive sign) or redundant against POST_LIMITUP_VOLJUMP120; next-day limit aftermath is spanned.
  N249 (crossover, parent N44, round 25): Idiosyncratic moves made together with volume jumps around limit events, and on traded-value doubling days, separate inf | tried 3, accepted 0, best |IC| 0.0209
      notes: Idio x volume-jump interactions around limits are redundant or weak and idio on traded-value doubling days is short_only; conditioning idio moves on volume events adds no long-side information.
  N250 (crossover, parent N1, round 25): The acceleration of limit events (recent limit frequency compared with the yearly norm), and price-path curvature among  | tried 3, accepted 0, best |IC| 0.0219
      notes: Limit acceleration is weak or flips sign and the limit-conditioned curvature is short_only; the limit-event family is near saturation, new directions should avoid limit flags.
  N251 (explore, parent R, round 26): A stock's idiosyncratic behaviour on market stress days (big market drops, low breadth) versus euphoric days reveals def | tried 3, accepted 0, best |IC| 0.0089
      notes: Idio returns on market crash or rally days and the breadth-conditioned net are weak (<=0.009) or flip sign; behaviour on market stress days carries no stable signal.
  N252 (explore, parent R, round 26): The spread between the cap-weighted benchmark and the equal-weighted pool return is a size/style factor; a stock's loadi | tried 3, accepted 0, best |IC| 0.0067
      notes: Loading on the cap-weighted minus equal-weighted spread flips sign in 2021 at 120 and 240 days, and its shift is weak; size-style exposure is not a stable predictor.
  N253 (explore, parent R, round 26): Trend efficiency (net move divided by the total path length) separates information-driven drifts from noisy back-and-for | tried 3, accepted 0, best |IC| 0.0137
      notes: Trend efficiency (signed or absolute) and the range-to-return-noise ratio are consistent in sign but below threshold (0.011-0.014); path efficiency is too weak on its own.
  N254 (explore, parent R, round 26): How a stock's trading activity responds to market-wide moves (liquidity commonality) separates attention-driven names, w | tried 3, accepted 0, best |IC| 0.0069
      notes: Traded-value change vs |mkt_ret| has a good raw IC (0.03 in 2019) but residual ~0; couplings with mkt_ret and breadth flip sign in 2021. Liquidity commonality is spanned or unstable.
  N255 (mutate, parent N44, round 26): Instead of idiosyncratic return overshoot, the instability of a stock's intraday range (volatility of volatility) measur | tried 3, accepted 1, best |IC| 0.0071
      notes: RANGE_VOLOFVOL60 accepted (residual -0.009/-0.006/-0.001, strong long bp); range skew is weak and range trend is redundant. Range-instability is now covered.
  N256 (mutate, parent N1, round 26): Instead of closes at the price limit, closes at the intraday high or low on ordinary days reveal persistent end-of-day d | tried 3, accepted 0, best |IC| 0.0216
      notes: Non-limit closes at the high or low have stable positive IC (~0.02) but negative long bp (short_only), the net flips sign; closing-extreme frequency only finds losers.
  N257 (mutate, parent N70, round 26): Instead of volume on limit days, the elasticity of traded value to price movement: stocks whose activity reacts strongly | tried 3, accepted 0, best |IC| 0.0121
      notes: Traded-value elasticity to |returns| is ~0 or flips sign and the DV-range correlation shift is weak (0.012); activity-to-price elasticity has no signal.
  N258 (crossover, parent N70, round 26): Cross-sectionally ranked traded-value changes coupled with returns on non-limit days, and the relative attention a stock | tried 3, accepted 0, best |IC| 0.0139
      notes: Ranked DV-change vs return coupling and up-day DV-rank jumps are consistent but just under threshold (0.013-0.014); limit-up relative attention flips sign.
  N259 (crossover, parent N1, round 26): The quality of limit-up events, whether the board stayed sealed all day or was broken with heavy trading, distinguishes  | tried 3, accepted 0, best |IC| 0.0144
      notes: Sealed limit-ups are weak (0.014); broken-board share and limit-up DV shock have good raw IC and long bp but residuals ~0 against LIMITUP_FREQ60/POST_LIMITUP_VOLJUMP120.
  N260 (crossover, parent N44, round 26): Idiosyncratic moves made on high-range or high-attention days are noise-driven overshoots that revert, while moves made  | tried 3, accepted 0, best |IC| 0.0128
      notes: Idio moves weighted by range rank or split by DV-rank change have strong raw IC (0.03-0.04) but residuals ~0; range/attention-conditioned idio moves are spanned by Alpha158 reversal and volatility.
  N261 (explore, parent R, round 27): Small caps incorporate market-wide news with a delay; stocks whose returns load on yesterday's market return are slow-di | tried 3, accepted 0, best |IC| 0.0144
      notes: Lagged market-return loadings flip sign in 2021 (120d) or stay below threshold (240d index lag, 0.0144); slow diffusion of market news is not a stable predictor.
  N262 (explore, parent R, round 27): Asymmetric market exposure, a higher beta in down markets than in up markets, is a crash-risk characteristic that is pri | tried 3, accepted 0, best |IC| 0.0026
      notes: Down-minus-up beta and correlation asymmetries flip sign and the full beta version was too complex; asymmetric market exposure carries no stable signal.
  N263 (explore, parent R, round 27): How long ago a stock set its yearly high or low (drawdown age) captures anchoring and disposition effects at a time scal | tried 3, accepted 0, best |IC| 0.0091
      notes: Days since the yearly high/low and their difference are weak (<=0.009) or flip sign; drawdown age is not priced.
  N264 (explore, parent R, round 27): The opening auction price relative to the day's VWAP measures the premium retail order flow pays at the open; persistent | tried 3, accepted 0, best |IC| 0.0267
      notes: Open-vs-VWAP premium was a repeat; its volatility and shift have strong raw IC (0.02-0.037) but residuals ~0 against VWAP_CLOSE_GAP_STD60 and Alpha158; open-auction premium is spanned.
  N265 (mutate, parent N44, round 27): Instead of idio return overshoot, trading continuity: stocks with recent suspensions (restructurings, major events) carr | tried 3, accepted 0, best |IC| 0.0273
      notes: Suspension counts are weak, post-resume idio is empty and the suspension x volatility interaction is short_only; trading continuity only flags losers.
  N266 (mutate, parent N1, round 27): Instead of limit closes, failed intraday excursions on ordinary days: rallies of +3% that end the day down reveal supply | tried 3, accepted 0, best |IC| 0.0056
      notes: Failed-rally and dip-recovery frequencies have raw IC ~-0.02 to -0.028 but residuals ~0 and the net is weak; intraday excursions are spanned by SPIKE_REJECT60 and shadow features.
  N267 (mutate, parent N70, round 27): Instead of volume on limit days, volume on market stress days: stocks that keep trading heavily when the whole market se | tried 3, accepted 0, best |IC| 0.0028
      notes: Volume share on market stress or rally days flips sign in 2021 for every variant; market-conditioned volume carries no stable signal.
  N268 (crossover, parent N144, round 27): The acceleration of the overnight and intraday return components separately: a recent surge of overnight gains over thei | tried 3, accepted 0, best |IC| 0.0028
      notes: Overnight acceleration and slope flip sign; intraday acceleration has raw IC -0.02 to -0.037 but residual ~0 against INTRA_MINUS_OVERNIGHT60; component acceleration is spanned.
  N269 (crossover, parent N70, round 27): The cross-sectional attention rank around limit events: how a stock's traded-value rank changes right after limit-downs  | tried 3, accepted 0, best |IC| 0.0091
      notes: Traded-value rank jumps after limit events are weak or redundant (post limit-up residual flips) and idio-size vs DV-rank coupling flips; attention rank around limits is exhausted.
  N270 (crossover, parent N1, round 27): The split of the day after a limit event into overnight and intraday parts: gaps that continue after a limit-up but fade | tried 3, accepted 0, best |IC| 0.0087
      notes: Post-limit-up gaps are redundant (residual flips) and post-limit intraday moves are weak or unstable; the limit-day overnight/intraday split adds nothing.
  N271 (explore, parent R, round 28): Information discreteness (frog-in-the-pan): a relative trend built from many small consistent outperforming days is unde | tried 3, accepted 0, best |IC| 0.0144
  N272 (explore, parent R, round 28): The serial-dependence structure of a stock's daily returns (variance ratio, lag-1 autocorrelation, intraday range relati | tried 3, accepted 0, best |IC| 0.0155
  N273 (explore, parent R, round 28): Higher-moment risk, meaning co-skewness with the market and long-horizon idiosyncratic skewness, is priced: lottery-like | tried 3, accepted 0, best |IC| 0.0320
  N274 (explore, parent R, round 28): The persistence and shape of a stock's trading activity over time, whether attention is sustained (autocorrelated volume | tried 3, accepted 0, best |IC| 0.0150
  N275 (mutate, parent N44, round 28): Instead of short-term idio overshoot, systematic risk exposure: high-beta stocks are bid up by leverage-constrained and  | tried 3, accepted 0, best |IC| 0.0309
  N276 (mutate, parent N1, round 28): Instead of price-limit closes, the frequency of new half-year highs and lows: repeated breakouts reflect an anchoring un | tried 3, accepted 0, best |IC| 0.0078
  N277 (mutate, parent N70, round 28): Instead of volume on limit days, volume on large ordinary down days (capitulation): heavy selling volume on big drops tr | tried 3, accepted 0, best |IC| 0.0016
  N278 (crossover, parent N44, round 28): Curvature of the idiosyncratic (market-removed) price path at long horizons: a recent idio trend that is accelerating re | tried 3, accepted 0, best |IC| 0.0029
  N279 (crossover, parent N1, round 28): On ordinary (non-limit) days, how prices move from the previous day's VWAP to today's open (overnight) and from the open | tried 3, accepted 0, best |IC| 0.0081
  N280 (crossover, parent N144, round 28): The acceleration of volume-price coupling: when abnormal volume recently starts coinciding with up moves more (or less)  | tried 3, accepted 0, best |IC| 0.0150

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((high - low) + 1e-12)
  ((limit_up + limit_down) > 0)
  (log(open) - delay(log(close), 1))
  (open - delay(close, 1))
  (ts_std(returns, 60) + 1e-12)
  (volume / ts_mean(volume, 20))
  (volume < ts_mean(volume, 20))
  abs((returns - mkt_ret))
  delay(log(close), 1)
  log((close / open))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  ts_std((returns - mkt_ret), 120)

== Ledger: 840 candidates: weak 267, redundant 234, unstable 181, short_only 65, unoriginal 31, repeat 28, accepted 17, empty 7, too_complex 5, invalid 5 ==

== Previous round (28) ==
  [N271] FIP_IDIO120 = (sign(ts_sum((returns - mkt_ret), 120)) * (ts_mean(((returns - mkt_ret) < 0), 120) - ts_mean(((returns - mkt_ret) > 0), 120)))  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [-0.0176, -0.0121, -0.0135]
  [N271] IDIO_WINRATE240 = ts_mean(((returns - mkt_ret) > 0), 240)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0064, 0.0142, -0.0053]
  [N271] IDIO_WINRATE_SHIFT20_240 = (ts_mean(((returns - mkt_ret) > 0), 20) - ts_mean(((returns - mkt_ret) > 0), 240))  -> redundant (residual IC [-0.0003, -0.0029, -0.0025] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0312, -0.021, -0.0176]; long bp [1.66, -0.93, 0.58]; turnover 0.06
  [N272] VARRATIO5_120 = (ts_std(ts_sum(returns, 5), 120) / ((ts_std(returns, 120) * 2.236) + 1e-12))  -> weak (mean |Rank IC| 0.0098 < 0.015); Rank IC [-0.0146, -0.0058, -0.0089]
  [N272] AUTOCORR1_120 = ts_corr(returns, delay(returns, 1), 120)  -> repeat (already tested in an earlier round); Rank IC [-0.0187, -0.0152, -0.0125]; long bp [1.21, 0.05, -0.42]; turnover 0.014
  [N272] RANGE_TO_CCVOL60 = (ts_mean(((high - low) / close), 60) / (ts_std(returns, 60) + 1e-12))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.015, 0.015, 0.013]
  [N273] COSKEW_CORR120 = ts_corr(returns, (mkt_ret * mkt_ret), 120)  -> weak (mean |Rank IC| 0.0092 < 0.015); Rank IC [-0.0129, -0.0094, -0.0052]
  [N273] IDIO_SKEW240 = ts_skew((returns - mkt_ret), 240)  -> weak (mean |Rank IC| 0.0024 < 0.015); Rank IC [-0.002, -0.005, -0.0002]
  [N273] IDIO_MAX_SCALED20 = (ts_max((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))  -> repeat (already tested in an earlier round); Rank IC [-0.0426, -0.0264, -0.0269]; long bp [5.65, -1.74, 0.88]; turnover 0.054
  [N274] VOL_AUTOCORR60 = ts_corr(volume, delay(volume, 1), 60)  -> weak (mean |Rank IC| 0.0150 < 0.015); Rank IC [-0.0135, -0.0208, -0.0106]
  [N274] DV_SKEW120 = ts_skew(dollar_volume, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0116, -0.0153, 0.0034]
  [N274] VOL_STD_RATIO20_120 = (ts_std(volume, 20) / (ts_std(volume, 120) + 1e-12))  -> redundant (residual IC [-0.0057, 0.0, -0.0054] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.038, -0.0228, -0.0277]; long bp [4.2, -0.28, 1.21]; turnover 0.023
  [N275] POOL_BETA120 = (ts_cov(returns, mkt_ret, 120) / ((ts_std(mkt_ret, 120) * ts_std(mkt_ret, 120)) + 1e-12))  -> weak (mean |Rank IC| 0.0059 < 0.015); Rank IC [-0.0035, -0.0085, -0.0057]
  [N275] INDEX_BETA240 = (ts_cov(returns, index_ret, 240) / ((ts_std(index_ret, 240) * ts_std(index_ret, 240)) + 1e-12))  -> weak (mean |Rank IC| 0.0064 < 0.015); Rank IC [-0.002, -0.0099, -0.0073]
  [N275] IDIO_VOL_REGIME20_120 = (ts_std((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))  -> repeat (already tested in an earlier round); Rank IC [-0.0375, -0.0264, -0.0288]; long bp [3.92, -1.51, 1.83]; turnover 0.031
  [N276] NEW_HIGH_FREQ60 = ts_mean((close > delay(ts_max(close, 120), 1)), 60)  -> weak (mean |Rank IC| 0.0078 < 0.015); Rank IC [-0.0091, -0.0043, -0.01]
  [N276] NEW_LOW_FREQ60 = ts_mean((close < delay(ts_min(close, 120), 1)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0106, -0.0127, 0.0036]
  [N276] NEW_HIGH_LOW_NET60 = (ts_mean((close > delay(ts_max(close, 120), 1)), 60) - ts_mean((close < delay(ts_min(close, 120), 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0003, 0.003, -0.0088]
  [N277] CRASH_VOL_SHARE120 = (ts_sum(where((returns < -0.04), volume, 0), 120) / (ts_sum(volume, 120) + 1e-12))  -> redundant (residual IC [-0.006, 0.0005, 0.0012] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0264, -0.0285, -0.0236]; long bp [0.5, 2.03, 0.72]; turnover 0.005
  [N277] POST_DROP_VOLJUMP120 = ts_mean(where((delay(returns, 1) < -0.04), (volume / (delay(volume, 1) + 1)), 0), 120)  -> redundant (residual IC [-0.0069, 0.0041, -0.002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0296, -0.0239, -0.027]; long bp [0.39, 1.21, 0.31]; turnover 0.002
  [N277] CRASH_MINUS_SURGE_VOL120 = ((ts_sum(where((returns < -0.04), volume, 0), 120) - ts_sum(where((returns > 0.04), volume, 0), 120)) / (ts_sum(volume, 120) + 1e-12))  -> redundant (residual IC [0.0014, -0.0007, 0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0243, 0.0125, 0.0199]; long bp [2.96, -2.54, 4.74]; turnover 0.015
  [N278] IDIO_ACCEL60_240 = ((ts_sum((returns - mkt_ret), 60) - (delay(ts_sum((returns - mkt_ret), 180), 60) / 3)) / (ts_std((returns - mkt_ret), 240) + 1e-12))  -> redundant (residual IC [0.0053, 0.0042, -0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0316, -0.0229, -0.0258]; long bp [2.93, 1.62, 2.81]; turnover 0.024
  [N278] IDIO_TREND_SLOPE60 = ts_slope(ts_sum((returns - mkt_ret), 60), 60)  -> redundant (residual IC [0.0022, -0.0053, -0.0055] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0108, -0.0185, -0.019]; long bp [-0.23, 2.69, 0.76]; turnover 0.002
  [N278] IDIO_MOM_TSRANK40_200 = ts_rank(ts_sum((returns - mkt_ret), 40), 200)  -> redundant (residual IC [0.0003, -0.0056, 0.0036] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0389, -0.0298, -0.0286]; long bp [3.17, 2.25, -0.26]; turnover 0.042
  [N279] NONLIMIT_OVN_VWAP120 = ts_mean(where(((limit_up + limit_down) > 0), 0, ((open / delay(vwap, 1)) - 1)), 120)  -> redundant (residual IC [-0.0006, 0.0026, 0.0019] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0138, 0.0245, 0.0078]; long bp [-0.31, 5.57, -1.43]; turnover 0.006
  [N279] NONLIMIT_INTRA_VWAP120 = ts_mean(where(((limit_up + limit_down) > 0), 0, ((vwap / open) - 1)), 120)  -> weak (mean |Rank IC| 0.0081 < 0.015); Rank IC [-0.01, -0.0028, -0.0116]
  [N279] LIMIT_X_VWAP_DRIFT120 = (rank(ts_sum((limit_up + limit_down), 120)) * rank(ts_mean(((open / delay(vwap, 1)) - 1), 120)))  -> weak (mean |Rank IC| 0.0025 < 0.015); Rank IC [0.0038, 0.0032, 0.0005]
  [N280] RVOL_RRET_CORR_SHIFT20_120 = (ts_corr(rank(returns), rank((volume / ts_mean(volume, 20))), 20) - ts_corr(rank(returns), rank((volume / ts_mean(volume, 20))), 120))  -> weak (mean |Rank IC| 0.0150 < 0.015); Rank IC [-0.0241, -0.0082, -0.0126]
  [N280] HIGHVOL_IDIO_ACCEL20_120 = (ts_sum(where((rank((volume / ts_mean(volume, 60))) > 0.8), (returns - mkt_ret), 0), 20) - (ts_sum(where((rank((volume / ts_mean(volume, 60))) > 0.8), (returns - mkt_ret), 0), 120) / 6))  -> too_complex (size 33 / depth 9)
  [N280] ATTENTION_TREND_COUPLING120 = ts_corr(delta(rank(dollar_volume), 20), ts_sum((returns - mkt_ret), 20), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0114, -0.0104, 0.0025]

== Your task (round 29) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N144 x N2: [Trend acceleration (the curvature of the price path: recent momentum against earlier momen] x [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv]
   - 1 x crossover N144 x N122: [Trend acceleration (the curvature of the price path: recent momentum against earlier momen] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
   - 1 x crossover N70 x N144: [How much of a stock's volume is concentrated on limit days, and whether volume explodes th] x [Trend acceleration (the curvature of the price path: recent momentum against earlier momen]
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
