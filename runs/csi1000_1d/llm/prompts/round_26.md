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

== Library: 36 factors in 24 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N211 (explore, parent R, round 22): Small caps incorporate market-wide news with a lag: stocks whose returns load on yesterday's market return are slow to p | tried 3, accepted 0, best |IC| 0.0072
      notes: Lagged-market loadings are weak or flip sign in 2021 (|IC| <= 0.012); slow incorporation of market news has no stable signal in CSI 1000.
  N212 (explore, parent R, round 22): Anchoring on the 52-week high: investors under-react to news when price is near its yearly high and over-sell stocks far | tried 3, accepted 0, best |IC| 0.0048
      notes: 52-week-high proximity, days since the high and the 60/250 high gap all flip sign or are weak (<= 0.005); yearly-high anchoring carries no signal.
  N213 (explore, parent R, round 22): Trading suspensions are information events (restructurings, announcements); stocks with recent or frequent suspensions c | tried 3, accepted 0, best |IC| 0.0113
      notes: Suspension frequency has a consistent negative sign but is weak (0.009-0.011) and post-resume returns are empty; suspensions are too rare to be useful.
  N214 (explore, parent R, round 22): How often the day's range straddles the previous close (two-sided trading around yesterday's anchor) measures disagreeme | tried 3, accepted 0, best |IC| 0.0113
      notes: Prior-close straddle frequency has a consistent positive sign but is weak (0.011) and its shift and one-sided versions are weaker or flip; two-sided trading is below threshold.
  N215 (mutate, parent N44, round 22): Instead of short-term idio overshoot, the consistency of a stock's daily cross-sectional standing over half a year (mean | tried 3, accepted 0, best |IC| 0.0102
      notes: Mean daily cross-sectional rank and rank win-rate are weak (0.010) and the skip-month idio Sharpe flips sign; consistency of standing adds nothing.
  N216 (mutate, parent N1, round 22): Instead of extreme limit closes, the composition of variance: how much of a stock's total squared return comes from down | tried 3, accepted 0, best |IC| 0.0047
      notes: Downside semivariance share is near zero (<= 0.005) in raw, shift and idio forms; variance composition has no signal.
  N217 (mutate, parent N70, round 22): Instead of volume on limit days, the stock-level predictive link between yesterday's abnormal volume and today's return  | tried 3, accepted 0, best |IC| 0.0000
      notes: All lagged volume-return correlations were structural copies of VRATIO10 (similarity 1.00); volume ratios inside ts_corr are not seen as new.
  N218 (crossover, parent N44, round 22): Idiosyncratic overshoot measured on VWAP-to-VWAP returns (the average traded price rather than the noisy close) and the  | tried 3, accepted 0, best |IC| 0.0294
      notes: VWAP-based idio overshoot has strong raw IC (-0.023 to -0.037) but is short_only; gap share of idio move is weak and close-minus-VWAP idio flips sign.
  N219 (crossover, parent N1, round 22): Long-horizon momentum built only from non-limit days is the clean trend, while momentum delivered through limit-up days  | tried 3, accepted 1, best |IC| 0.0125
      notes: Non-limit 240-day idio momentum was accepted (positive sign, residual 0.009-0.015, long bp 3.6-9.2): long-horizon clean trend is a working positive-sign direction; the limit share is redundant.
  N220 (crossover, parent N70, round 22): Acceleration of cross-sectional attention (traded-value rank now versus the past year) interacts with price acceleration | tried 3, accepted 0, best |IC| 0.0201
      notes: Dollar-volume rank acceleration has strong raw IC but a mixed residual and negative 2020 long bp; the attention interactions are weak or short_only.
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
  N242 (explore, parent R, round 25): Where VWAP sits inside the daily range shows where volume actually transacts: trading concentrated near the day's highs  | tried 3, accepted 0, best |IC| 0.0136
  N243 (explore, parent R, round 25): Return seasonality at monthly and annual cycles (recurring flows such as reporting seasons, dividend timing and month-en | tried 3, accepted 0, best |IC| 0.0083
  N244 (explore, parent R, round 25): How often a stock has flat days (near-zero returns, doji candles) measures trading friction and indecision: illiquidity  | tried 3, accepted 0, best |IC| 0.0167
  N245 (mutate, parent N44, round 25): Instead of idio price overshoot, the instability of a stock's cross-sectional attention: how much its traded-value rank  | tried 3, accepted 0, best |IC| 0.0139
  N246 (mutate, parent N1, round 25): Instead of limit closes, the listing life cycle: young stocks move from IPO hype to seasoning, and their drawdown from t | tried 3, accepted 0, best |IC| 0.0041
  N247 (mutate, parent N70, round 25): Instead of volume on limit days, the volume-weighted cost basis of holders: the gap between price and the volume-weighte | tried 3, accepted 0, best |IC| 0.0136
  N248 (crossover, parent N44, round 25): The idiosyncratic response right after limit events (continuation or reversal on the day after a limit-up or limit-down, | tried 3, accepted 0, best |IC| 0.0145
  N249 (crossover, parent N44, round 25): Idiosyncratic moves made together with volume jumps around limit events, and on traded-value doubling days, separate inf | tried 3, accepted 0, best |IC| 0.0209
  N250 (crossover, parent N1, round 25): The acceleration of limit events (recent limit frequency compared with the yearly norm), and price-path curvature among  | tried 3, accepted 0, best |IC| 0.0219

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((close / vwap) - 1)
  ((high - low) + 1e-12)
  (abs(returns) / (dollar_volume + 1))
  (delay(limit_up, 1) > 0)
  (log(open) - delay(log(close), 1))
  (open - delay(close, 1))
  (open / delay(close, 1))
  (volume / ts_mean(volume, 20))
  (volume < ts_mean(volume, 20))
  abs((returns - mkt_ret))
  delay(log(close), 1)
  log((volume + 1))
  ts_std((returns - mkt_ret), 120)
  ts_std((returns - mkt_ret), 60)

== Ledger: 750 candidates: weak 235, redundant 212, unstable 156, short_only 62, unoriginal 31, repeat 24, accepted 16, empty 6, invalid 5, too_complex 3 ==

== Previous round (25) ==
  [N241] SHADOW_IMBAL60 = (ts_mean(log((high / max(open, close))), 60) - ts_mean(log((min(open, close) / low)), 60))  -> weak (mean |Rank IC| 0.0146 < 0.015); Rank IC [-0.0127, -0.0157, -0.0154]
  [N241] UPPER_SHADOW_MED120 = ts_median(log((high / max(open, close))), 120)  -> short_only (top-quintile excess {'y2019': -3.9, 'y2020': -2.8, 'y2021': -2.1} bp/day: no long-side signal); Rank IC [-0.0175, -0.0113, -0.0238]; long bp [-3.9, -2.8, -2.1]; turnover 0.001
  [N241] LOWER_SHADOW_SHIFT20_120 = (ts_mean(log((min(open, close) / low)), 20) - ts_mean(log((min(open, close) / low)), 120))  -> redundant (residual IC [0.0023, -0.0086, -0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0174, -0.0218, -0.022]; long bp [0.37, 0.25, 1.89]; turnover 0.027
  [N242] VWAP_RANGE_POS60 = ts_mean(((vwap - low) / ((high - low) + (0.0001 * close))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0068, 0.0046, -0.0067]
  [N242] VWAP_VS_MID60 = ts_mean(log((vwap / ((high + low) / 2))), 60)  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC [-0.009, -0.0062, -0.0097]
  [N242] VWAP_MID_SHIFT10_120 = (ts_mean(log((vwap / ((high + low) / 2))), 10) - ts_mean(log((vwap / ((high + low) / 2))), 120))  -> weak (mean |Rank IC| 0.0136 < 0.015); Rank IC [-0.0173, -0.0078, -0.0158]
  [N243] ANNUAL_SEASON20 = delay(ts_sum(returns, 20), 229)  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC [0.0081, 0.0157, 0.0011]
  [N243] ANNUAL_IDIO_SEASON10 = delay(ts_sum((returns - mkt_ret), 10), 238)  -> weak (mean |Rank IC| 0.0028 < 0.015); Rank IC [0.0005, 0.0027, 0.0051]
  [N243] MONTHLY_SEASON5 = (((((delay(returns, 19) + delay(returns, 40)) + delay(returns, 61)) + delay(returns, 82)) + delay(returns, 103)) / 5)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0061, 0.0041, -0.005]
  [N244] ZERO_RET_FREQ120 = ts_mean((abs(returns) < 0.002), 120)  -> short_only (top-quintile excess {'y2019': -1.17, 'y2020': -0.05, 'y2021': -0.91} bp/day: no long-side signal); Rank IC [0.0147, 0.0153, 0.02]; long bp [-1.17, -0.05, -0.91]; turnover 0.004
  [N244] DOJI_FREQ120 = ts_mean((abs((close - open)) < (0.1 * (high - low))), 120)  -> weak (mean |Rank IC| 0.0047 < 0.015); Rank IC [0.0018, 0.0082, 0.0042]
  [N244] ZERO_RET_SHIFT20_240 = (ts_mean((abs(returns) < 0.002), 20) - ts_mean((abs(returns) < 0.002), 240))  -> weak (mean |Rank IC| 0.0105 < 0.015); Rank IC [0.0143, 0.0064, 0.0108]
  [N245] DVRANK_STD120 = ts_std(rank(dollar_volume), 120)  -> redundant (residual IC [0.0009, -0.0092, 0.0015] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0226, -0.0293, -0.0071]; long bp [2.02, 3.73, -0.27]; turnover 0.001
  [N245] DVRANK_RANGE60 = (ts_max(rank(dollar_volume), 60) - ts_min(rank(dollar_volume), 60))  -> redundant (residual IC [0.0031, -0.0072, -0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0211, -0.0257, -0.0089]; long bp [1.52, 2.51, -0.74]; turnover 0.011
  [N245] DVRANK_SKEW120 = ts_skew(rank(dollar_volume), 120)  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [0.0183, 0.0084, 0.0151]
  [N246] YOUNG_DRAWDOWN250 = where((age < 750), log((close / ts_max(close, 250))), 0)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0035, -0.0054, 0.0101]
  [N246] YOUNG_IDIO_RUN60 = ((age < 500) * ts_sum((returns - mkt_ret), 60))  -> weak (mean |Rank IC| 0.0041 < 0.015); Rank IC [-0.0073, -0.0043, -0.0008]
  [N246] YOUNG_ATTENTION_INTERACT = ((1 - rank(log((age + 1)))) * rank(ts_mean(dollar_volume, 20)))  -> redundant (residual IC [-0.0038, -0.0006, -0.0044] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0347, -0.022, -0.0306]; long bp [3.68, 0.64, 1.89]; turnover 0.001
  [N247] CGO240 = log((close / (ts_sum((vwap * volume), 240) / (ts_sum(volume, 240) + 1))))  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [-0.0219, -0.0016, -0.013]
  [N247] VWCOST_PREMIUM120 = log(((ts_sum((vwap * volume), 120) / (ts_sum(volume, 120) + 1)) / ts_mean(vwap, 120)))  -> redundant (residual IC [-0.0044, -0.0079, 0.0055] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0241, -0.0315, -0.0067]; long bp [5.13, 5.32, -1.39]; turnover 0.002
  [N247] VWCOST_PREMIUM240 = log(((ts_sum((vwap * volume), 240) / (ts_sum(volume, 240) + 1)) / ts_mean(vwap, 240)))  -> weak (mean |Rank IC| 0.0136 < 0.015); Rank IC [-0.0119, -0.0226, -0.0063]
  [N248] POST_LIMITUP_IDIO240 = ts_mean(where((delay(limit_up, 1) > 0), (returns - mkt_ret), 0), 240)  -> redundant (residual IC [-0.0028, 0.0026, -0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0219, -0.0185, -0.0186]; long bp [0.16, 0.34, 0.07]; turnover 0.007
  [N248] POST_LIMITDOWN_IDIO240 = ts_mean(where((delay(limit_down, 1) > 0), (returns - mkt_ret), 0), 240)  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [0.018, 0.0159, 0.0097]
  [N248] POST_LIMITUP_WEEK_IDIO240 = ts_mean(where((delay(limit_up, 5) > 0), ts_sum((returns - mkt_ret), 5), 0), 240)  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC [-0.0049, -0.0045, -0.0156]
  [N249] POSTLU_IDIO_X_VOLJUMP240 = ts_mean(where((delay(limit_up, 1) > 0), ((returns - mkt_ret) * log(((volume + 1) / (delay(volume, 1) + 1)))), 0), 240)  -> redundant (residual IC [-0.0021, -0.0015, 0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0196, -0.0174, -0.012]; long bp [0.17, 1.46, -0.72]; turnover 0.008
  [N249] POSTLD_IDIO_X_VOLUP240 = ts_mean(where((delay(limit_down, 1) > 0), ((returns - mkt_ret) * (volume > delay(volume, 1))), 0), 240)  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [0.0148, 0.0095, 0.0092]
  [N249] IDIO_ON_DV_DOUBLE240 = ts_mean(where((dollar_volume > (2 * delay(dollar_volume, 1))), (returns - mkt_ret), 0), 240)  -> short_only (top-quintile excess {'y2019': 1.7, 'y2020': -0.47, 'y2021': -2.24} bp/day: no long-side signal); Rank IC [-0.0272, -0.0211, -0.0143]; long bp [1.7, -0.47, -2.24]; turnover 0.004
  [N250] LIMITUP_ACCEL20_240 = (ts_sum(limit_up, 20) - (ts_sum(limit_up, 240) / 12))  -> weak (mean |Rank IC| 0.0098 < 0.015); Rank IC [-0.0171, -0.0068, -0.0056]
  [N250] LIMITDOWN_ACCEL60_240 = (ts_sum(limit_down, 60) - (ts_sum(limit_down, 240) / 4))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0053, -0.0005, -0.0022]
  [N250] LIMITUP_CURVATURE20_120 = where((ts_sum(limit_up, 120) > 0), (ts_slope(log(close), 20) - ts_slope(log(close), 120)), 0)  -> short_only (top-quintile excess {'y2019': -0.89, 'y2020': -1.02, 'y2021': -2.11} bp/day: no long-side signal); Rank IC [-0.0325, -0.0211, -0.0122]; long bp [-0.89, -1.02, -2.11]; turnover 0.051

== Your task (round 26) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N70 x N122: [How much of a stock's volume is concentrated on limit days, and whether volume explodes th] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
   - 1 x crossover N1 x N70: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [How much of a stock's volume is concentrated on limit days, and whether volume explodes th]
   - 1 x crossover N44 x N122: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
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
