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
  N221 (explore, parent R, round 23): Tail asymmetry of idiosyncratic returns (lottery-like right tails versus crash-like left tails) over half a year is pric | tried 3, accepted 0, best |IC| 0.0268
      notes: Idio skew is weak (0.007), tail asymmetry was a repeat with negative 2020 long bp and max-to-250d-vol share is redundant (residual ~0); idio tail shape is spanned by volatility features.
  N222 (explore, parent R, round 23): Days with extreme volume shocks are news days; the market under-reacts to the idiosyncratic return of such news days, so | tried 3, accepted 0, best |IC| 0.0022
      notes: Volume-shock news-day idio sums and shock frequency have raw IC ~-0.02 and positive long bp but residuals ~0; the 240-day sign balance broke the look-back limit. Volume-shock days are spanned.
  N223 (explore, parent R, round 23): How a stock resolves opening gaps within the session reveals the balance of informed demand: gap-downs that are bought b | tried 3, accepted 0, best |IC| 0.0138
      notes: Gap-down fill, gap-up fade and their net are all weak (0.009-0.014) with a consistent negative sign; intraday gap resolution is below threshold.
  N224 (explore, parent R, round 23): Price efficiency at the daily-to-weekly scale (serial correlation of idiosyncratic returns and the variance ratio of wee | tried 3, accepted 0, best |IC| 0.0187
      notes: Idio autocorrelation was a repeat, the variance ratio and weekly autocorrelation are weak (<= 0.010); price efficiency at daily-weekly scale adds nothing.
  N225 (mutate, parent N44, round 23): Instead of the size of short-term idio moves, the term structure of idiosyncratic risk: a jump of recent idio volatility | tried 3, accepted 0, best |IC| 0.0029
      notes: Idio vol term structure and 250-day idio vol level have strong raw IC (~-0.03 to -0.04) but residuals ~0 and the rank version broke the look-back limit; idio risk term structure is spanned.
  N226 (mutate, parent N1, round 23): Instead of extreme limit closes, the trend built from ordinary days: winsorizing daily idiosyncratic returns removes jum | tried 3, accepted 0, best |IC| 0.0108
      notes: Clipped and median long-horizon idio momentum keep the positive sign (0.011-0.021) but are weak or redundant against NONLIMIT_MOM240; the clean-trend direction is now saturated in sum/clip/median forms.
  N227 (mutate, parent N70, round 23): Instead of volume on limit days, the persistence and shape of trading activity: stocks whose volume is steady and autoco | tried 3, accepted 0, best |IC| 0.0133
      notes: Log-volume autocorrelation is weak (0.013), its skew flips sign and weekly autocorrelation is ~0; volume persistence shape has no signal.
  N228 (crossover, parent N44, round 23): Idiosyncratic moves made on days the stock ranks high in cross-sectional abnormal volume are attention-driven and revert | tried 3, accepted 0, best |IC| 0.0100
      notes: Any rank of volume/ts_mean(volume,10) makes the factor a structural copy of VRATIO10; idio-dollar-volume-rank correlation is weak (0.010). Avoid volume ratios inside formulas.
  N229 (crossover, parent N1, round 23): The coupling of cross-sectional return rank with cross-sectional abnormal volume rank, measured only on non-limit days w | tried 3, accepted 0, best |IC| 0.0112
      notes: Rank coupling with volume ratios is unoriginal again; the dollar-volume-rank version is weak (0.011). Use dollar_volume ranks or changes, not volume ratios.
  N230 (crossover, parent N1, round 23): Volume around limit events measures how anticipated they were: heavy trading on the day before a limit-up suggests infor | tried 3, accepted 0, best |IC| 0.0011
      notes: Pre-limit-up volume and quiet-base limit-ups have good raw IC and long bp but residuals ~0, limit-down volume share flips sign; volume around limit events is spanned by LIMITUP_FREQ60 and POST_LIMITUP_VOLJUMP120.
  N231 (explore, parent R, round 24): The level and long-horizon trend of traded value (a liquidity/size proxy) are priced: stocks whose traded value has drie | tried 3, accepted 0, best |IC| 0.0195
      notes: Traded-value trend and dispersion have raw IC -0.02 to -0.03 but residuals ~0 and 2020 long bp is negative for the trend; the level was a repeat. Traded-value level and trend are spanned.
  N232 (explore, parent R, round 24): A stock's coupling with market breadth (how many stocks rise) rather than with the average return captures participation | tried 3, accepted 0, best |IC| 0.0074
      notes: Breadth correlation has strong raw IC (0.023-0.041) with positive long bp but residual ~0.002; breadth-minus-return coupling and stress coupling are weak (<0.008). Breadth coupling is spanned by IDIO_SHARE60 and the volatility features.
  N233 (explore, parent R, round 24): The quality of a long-horizon trend (how linear the year-scale log-price path is) predicts continuation: smooth trends r | tried 3, accepted 0, best |IC| 0.0051
      notes: Signed year-scale R-squared flips sign and the trend t-stat is weak (0.005); trend linearity carries no stable signal.
  N234 (explore, parent R, round 24): How often a stock opens at its daily high (sellers from the open) or at its daily low (buyers from the open) reveals per | tried 3, accepted 0, best |IC| 0.0035
      notes: Open-at-high and open-at-low frequencies are near zero (<=0.004) or flip sign; where the open sits in the day's range has no signal.
  N235 (mutate, parent N44, round 24): Instead of idio overshoot, the nominal price level: low-priced stocks attract lottery-seeking retail investors and are o | tried 3, accepted 0, best |IC| 0.0051
      notes: Log price and VWAP level flip sign in 2021 and the low-price x volatility interaction is weak; the nominal price level is not priced in CSI 1000.
  N236 (mutate, parent N1, round 24): Instead of limit closes, the frequency of large overnight gaps: repeated gap-ups reflect overnight retail attention that | tried 3, accepted 0, best |IC| 0.0145
      notes: Gap-up and big-gap frequencies have good raw IC (~-0.03) but residuals ~0 against GAPDOWN_FREQ120; the net gap frequency is just below threshold (0.0145). The gap-frequency theme is saturated.
  N237 (mutate, parent N70, round 24): Instead of volume on limit days, how concentrated traded value is in a few days: liquidity concentrated in bursts signal | tried 3, accepted 0, best |IC| 0.0192
      notes: Max-day share was a repeat, the 90th-percentile tail ratio is redundant with a weak 2021 long side and the dry-up ratio is weak; concentration of traded value is spanned.
  N238 (crossover, parent N44, round 24): Idiosyncratic moves made on days when the stock's cross-sectional traded-value rank jumps are attention-driven overshoot | tried 3, accepted 0, best |IC| 0.0064
      notes: Idio moves conditioned on traded-value rank jumps or their correlation are weak (<0.009) and the rank-weighted idio sum is redundant with a flipping residual; attention-rank conditioning adds nothing.
  N239 (crossover, parent N1, round 24): Acceleration and skip-month structure of clean (non-limit) idiosyncratic momentum: a long trend built on ordinary days t | tried 3, accepted 0, best |IC| 0.0098
      notes: Clean-momentum acceleration is a structural copy of NONLIMIT_MOM240, the skip-month version is redundant and the sign-count version flips in 2021; the clean-trend family is closed.
  N240 (crossover, parent N1, round 24): Trading-value behaviour around limit events over a full year: heavy traded value on limit-up days and volume explosions  | tried 3, accepted 1, best |IC| 0.0054
      notes: POST_LIMITDOWN_VOLJUMP240 was accepted (residual -0.001 to -0.010, long bp positive); limit-up traded-value share is redundant and the high-DV non-limit idio sum was empty because the boolean product made it mostly missing.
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
  N252 (explore, parent R, round 26): The spread between the cap-weighted benchmark and the equal-weighted pool return is a size/style factor; a stock's loadi | tried 3, accepted 0, best |IC| 0.0067
  N253 (explore, parent R, round 26): Trend efficiency (net move divided by the total path length) separates information-driven drifts from noisy back-and-for | tried 3, accepted 0, best |IC| 0.0137
  N254 (explore, parent R, round 26): How a stock's trading activity responds to market-wide moves (liquidity commonality) separates attention-driven names, w | tried 3, accepted 0, best |IC| 0.0069
  N255 (mutate, parent N44, round 26): Instead of idiosyncratic return overshoot, the instability of a stock's intraday range (volatility of volatility) measur | tried 3, accepted 1, best |IC| 0.0071
  N256 (mutate, parent N1, round 26): Instead of closes at the price limit, closes at the intraday high or low on ordinary days reveal persistent end-of-day d | tried 3, accepted 0, best |IC| 0.0216
  N257 (mutate, parent N70, round 26): Instead of volume on limit days, the elasticity of traded value to price movement: stocks whose activity reacts strongly | tried 3, accepted 0, best |IC| 0.0121
  N258 (crossover, parent N70, round 26): Cross-sectionally ranked traded-value changes coupled with returns on non-limit days, and the relative attention a stock | tried 3, accepted 0, best |IC| 0.0139
  N259 (crossover, parent N1, round 26): The quality of limit-up events, whether the board stayed sealed all day or was broken with heavy trading, distinguishes  | tried 3, accepted 0, best |IC| 0.0144
  N260 (crossover, parent N44, round 26): Idiosyncratic moves made on high-range or high-attention days are noise-driven overshoots that revert, while moves made  | tried 3, accepted 0, best |IC| 0.0128

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((close / vwap) - 1)
  ((high - low) + 1e-12)
  (abs(returns) / (dollar_volume + 1))
  (delay(limit_up, 1) > 0)
  (log(open) - delay(log(close), 1))
  (open / delay(close, 1))
  (ts_std(returns, 60) + 1e-12)
  (volume / ts_mean(volume, 20))
  (volume < ts_mean(volume, 20))
  delay(log(close), 1)
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  ts_std((returns - mkt_ret), 60)

== Ledger: 780 candidates: weak 248, redundant 218, unstable 164, short_only 64, unoriginal 31, repeat 24, accepted 17, empty 6, invalid 5, too_complex 3 ==

== Previous round (26) ==
  [N251] CRASHDAY_IDIO120 = ts_mean(where((mkt_ret < -0.015), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0012, 0.0071, -0.0012]
  [N251] RALLYDAY_IDIO120 = ts_mean(where((mkt_ret > 0.015), (returns - mkt_ret), 0), 120)  -> weak (mean |Rank IC| 0.0089 < 0.015); Rank IC [-0.0066, -0.0113, -0.0087]
  [N251] BREADTH_RESILIENCE_NET120 = (ts_mean(where((mkt_breadth < 0.3), (returns - mkt_ret), 0), 120) - ts_mean(where((mkt_breadth > 0.7), (returns - mkt_ret), 0), 120))  -> weak (mean |Rank IC| 0.0045 < 0.015); Rank IC [0.003, 0.0093, 0.0011]
  [N252] SIZE_SPREAD_CORR120 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0109, 0.0061, -0.0065]
  [N252] SIZE_SPREAD_BETA240 = (ts_cov((returns - mkt_ret), (index_ret - mkt_ret), 240) / ((ts_std((index_ret - mkt_ret), 240) * ts_std((index_ret - mkt_ret), 240)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0136, 0.0116, -0.0071]
  [N252] SIZE_SPREAD_CORR_SHIFT = (ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 40) - ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 240))  -> weak (mean |Rank IC| 0.0067 < 0.015); Rank IC [-0.0131, -0.0069, -0.0001]
  [N253] SIGNED_EFFICIENCY120 = (log((close / delay(close, 120))) / (ts_sum(abs(returns), 120) + 1e-12))  -> weak (mean |Rank IC| 0.0117 < 0.015); Rank IC [-0.0187, -0.0005, -0.0159]
  [N253] EFFICIENCY60 = (abs(log((close / delay(close, 60)))) / (ts_sum(abs(returns), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC [-0.0134, -0.0155, -0.0032]
  [N253] RANGE_NOISE_RATIO60 = (ts_mean(log((high / low)), 60) / (ts_std(returns, 60) + 1e-12))  -> weak (mean |Rank IC| 0.0137 < 0.015); Rank IC [0.0143, 0.0145, 0.0124]
  [N254] DVCHG_MKTABS_CORR120 = ts_corr(log(((dollar_volume + 1) / (delay(dollar_volume, 1) + 1))), abs(mkt_ret), 120)  -> redundant (residual IC [0.0026, -0.0009, 0.0003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0303, 0.0137, 0.0102]; long bp [2.49, 0.4, 0.11]; turnover 0.009
  [N254] DVCHG_MKTRET_CORR120 = ts_corr(log(((dollar_volume + 1) / (delay(dollar_volume, 1) + 1))), mkt_ret, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0068, 0.006, -0.0057]
  [N254] DV_BREADTH_CORR120 = ts_corr(log((dollar_volume + 1)), mkt_breadth, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.021, 0.0166, -0.0169]
  [N255] RANGE_VOLOFVOL60 = (ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-12))  -> accepted; Rank IC [-0.0291, -0.0278, -0.0061]; long bp [7.4, 4.44, 3.51]; turnover 0.013; residual IC [-0.0093, -0.0059, -0.001]
  [N255] RANGE_SKEW120 = ts_skew(log((high / low)), 120)  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC [0.0106, 0.0012, 0.0095]
  [N255] RANGE_TREND120 = (ts_slope(log((high / low)), 120) / (ts_mean(log((high / low)), 120) + 1e-12))  -> redundant (residual IC [0.0078, -0.0032, -0.0038] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0212, -0.0247, -0.0266]; long bp [-1.13, -0.18, 3.53]; turnover 0.004
  [N256] CLOSE_AT_HIGH_NL60 = ts_mean(((close > (0.995 * high)) * (1 - limit_up)), 60)  -> short_only (top-quintile excess {'y2019': -3.09, 'y2020': -1.56, 'y2021': -0.38} bp/day: no long-side signal); Rank IC [0.0184, 0.019, 0.0273]; long bp [-3.09, -1.56, -0.38]; turnover 0.005
  [N256] CLOSE_AT_LOW_NL60 = ts_mean(((close < (1.005 * low)) * (1 - limit_down)), 60)  -> short_only (top-quintile excess {'y2019': -2.45, 'y2020': -2.91, 'y2021': 1.29} bp/day: no long-side signal); Rank IC [0.0162, 0.009, 0.0218]; long bp [-2.45, -2.91, 1.29]; turnover 0.005
  [N256] CLOSE_EXTREME_NET120 = (ts_mean((close > (0.995 * high)), 120) - ts_mean((close < (1.005 * low)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0056, 0.0061, 0.0045]
  [N257] DV_ABSRET_CORR120 = ts_corr(log((dollar_volume + 1)), abs(returns), 120)  -> weak (mean |Rank IC| 0.0022 < 0.015); Rank IC [-0.001, -0.0032, -0.0023]
  [N257] DV_ABSRET_ELAST120 = (ts_cov(log((dollar_volume + 1)), abs(returns), 120) / ((ts_std(abs(returns), 120) * ts_std(abs(returns), 120)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0062, -0.0031, 0.0184]
  [N257] DV_RANGE_CORR_SHIFT20_120 = (ts_corr(log((dollar_volume + 1)), log((high / low)), 20) - ts_corr(log((dollar_volume + 1)), log((high / low)), 120))  -> weak (mean |Rank IC| 0.0121 < 0.015); Rank IC [-0.021, -0.0109, -0.0044]
  [N258] NL_DVCHG_RET_RANKCORR120 = ts_corr(rank(where(((limit_up + limit_down) > 0), 0, returns)), rank(log(((dollar_volume + 1) / (delay(dollar_volume, 1) + 1)))), 120)  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [-0.0186, -0.0159, -0.0071]
  [N258] LIMITUP_REL_ATTENTION240 = ((ts_sum(where((limit_up > 0), rank(dollar_volume), 0), 240) / (ts_sum(limit_up, 240) + 1)) - ts_mean(rank(dollar_volume), 240))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0006, -0.0002, 0.0127]
  [N258] UPDAY_DVRANK_JUMP120 = (ts_mean(where((returns > 0), delta(rank(dollar_volume), 1), 0), 120) - ts_mean(where((returns < 0), delta(rank(dollar_volume), 1), 0), 120))  -> weak (mean |Rank IC| 0.0131 < 0.015); Rank IC [-0.0145, -0.0189, -0.0058]
  [N259] SEALED_LIMITUP240 = ts_sum((limit_up * (high < (1.002 * low))), 240)  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [-0.0162, -0.0182, -0.0087]
  [N259] BROKEN_LIMITUP_SHARE240 = (ts_sum((limit_up * (low < (0.97 * high))), 240) / (ts_sum(limit_up, 240) + 1))  -> redundant (residual IC [0.0002, 0.007, -0.0038] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0292, -0.026, -0.0166]; long bp [2.27, 2.59, 1.55]; turnover 0.003
  [N259] LIMITUP_DVSHOCK240 = ts_mean(where((limit_up > 0), log(((dollar_volume + 1) / (ts_median(dollar_volume, 10) + 1))), 0), 240)  -> redundant (residual IC [0.0007, 0.0057, 0.001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.032, -0.0299, -0.0171]; long bp [2.07, 3.75, 1.81]; turnover 0.004
  [N260] IDIO_X_RANGERANK20 = ts_sum(((returns - mkt_ret) * rank(log((high / low)))), 20)  -> redundant (residual IC [-0.0017, -0.0014, 0.0005] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0434, -0.0245, -0.0236]; long bp [6.26, 0.69, -0.39]; turnover 0.063
  [N260] IDIO_QUIET_MINUS_LOUD60 = (ts_mean(((returns - mkt_ret) * (rank(dollar_volume) < delay(rank(dollar_volume), 1))), 60) - ts_mean(((returns - mkt_ret) * (rank(dollar_volume) > delay(rank(dollar_volume), 1))), 60))  -> redundant (residual IC [-0.0016, 0.0061, -0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.04, 0.0388, 0.0315]; long bp [4.22, 3.85, 1.79]; turnover 0.012
  [N260] IDIO_RANGE_RANKCORR120 = ts_corr(rank((returns - mkt_ret)), rank(log((high / low))), 120)  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC [-0.0187, -0.007, -0.0127]

== Your task (round 27) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N144 x N2: [Trend acceleration (the curvature of the price path: recent momentum against earlier momen] x [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv]
   - 1 x crossover N70 x N122: [How much of a stock's volume is concentrated on limit days, and whether volume explodes th] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
   - 1 x crossover N1 x N2: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv]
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
