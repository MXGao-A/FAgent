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
  N201 (explore, parent R, round 21): Asymmetric capture of market moves: stocks that hold up on sharply falling market days but do not chase sharply rising d | tried 3, accepted 0, best |IC| 0.0089
      notes: Down-market idio resilience and up-market capture are near zero or flip sign (|IC| <= 0.009); asymmetric capture of market moves carries no stable signal.
  N202 (explore, parent R, round 21): Within CSI 1000 the cap-weighted index minus the equal-weighted pool is a large-versus-small style return; a stock's exp | tried 3, accepted 0, best |IC| 0.0117
      notes: Exposure to the large-minus-small style return flips sign in 2021 and its 20/120 shift is weak (0.0117); size-style beta is unstable.
  N203 (explore, parent R, round 21): The structure of volatility regimes (how unstable volatility is, how strongly shocks cluster, and how much intraday nois | tried 3, accepted 0, best |IC| 0.0159
      notes: Vol-of-vol (0.011) and range-to-close-vol (0.011) are weak and abs-return autocorrelation was a repeat with negative 2021 long bp; volatility-regime structure adds nothing.
  N204 (explore, parent R, round 21): Liquidity resilience: how strongly a stock's price range reacts to its trading volume (its price impact elasticity) show | tried 3, accepted 0, best |IC| 0.0025
      notes: Range-volume elasticity has decent raw IC (0.02-0.034) and long bp but all residuals are ~0; price impact elasticity is spanned by Alpha158 range and volume features.
  N205 (mutate, parent N44, round 21): Instead of the size of idiosyncratic moves, going against the crowd: how often a stock rises when market breadth is very | tried 3, accepted 0, best |IC| 0.0049
      notes: Rising on low-breadth days has raw IC ~-0.02 but a mixed residual and negative 2020 long bp; contrarian-to-crowd behaviour is spanned.
  N206 (mutate, parent N1, round 21): Instead of regulatory limit closes, the stock's habitual next-day response to its own large moves (over 5%): whether big | tried 3, accepted 0, best |IC| 0.0148
      notes: Next-day idio response after big up moves is just below threshold (0.0148), after big down moves flips sign; habitual follow-through is weak.
  N207 (mutate, parent N70, round 21): Instead of volume on limit days, the share of a stock's volume traded on market down days and on days with collapsing br | tried 3, accepted 0, best |IC| 0.0052
      notes: Volume share on market-down or low-breadth days flips sign or is weak (<= 0.012); market-conditioned volume allocation has no signal.
  N208 (crossover, parent N144, round 21): Acceleration of volume-confirmed relative strength: when the cross-sectional coupling of strong returns with heavy relat | tried 3, accepted 0, best |IC| 0.0131
      notes: Shifts and slopes of rank return x rank volume coupling are redundant or weak with negative long bp in 2020-2021; volume-confirmed strength acceleration is spanned.
  N209 (crossover, parent N1, round 21): Limit events read through cross-sectional volume ranks: limit-downs on high relative volume (capitulation), follow-throu | tried 3, accepted 0, best |IC| 0.0201
      notes: Limit-down volume rank is weak, post-limit-up return-minus-volume is short_only and net limit dollar-volume rank is redundant; volume ranks on limit days do not add a long side.
  N210 (crossover, parent N122, round 21): Whether abnormal volume comes with the overnight gap or with the drift from the open to VWAP during the session shows wh | tried 3, accepted 0, best |IC| 0.0138
      notes: Gap-volume correlation is weak (0.004), open-to-VWAP volume correlation is redundant and their gap is just below threshold (0.0138); session-split volume coupling fails.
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
  N232 (explore, parent R, round 24): A stock's coupling with market breadth (how many stocks rise) rather than with the average return captures participation | tried 3, accepted 0, best |IC| 0.0074
  N233 (explore, parent R, round 24): The quality of a long-horizon trend (how linear the year-scale log-price path is) predicts continuation: smooth trends r | tried 3, accepted 0, best |IC| 0.0051
  N234 (explore, parent R, round 24): How often a stock opens at its daily high (sellers from the open) or at its daily low (buyers from the open) reveals per | tried 3, accepted 0, best |IC| 0.0035
  N235 (mutate, parent N44, round 24): Instead of idio overshoot, the nominal price level: low-priced stocks attract lottery-seeking retail investors and are o | tried 3, accepted 0, best |IC| 0.0051
  N236 (mutate, parent N1, round 24): Instead of limit closes, the frequency of large overnight gaps: repeated gap-ups reflect overnight retail attention that | tried 3, accepted 0, best |IC| 0.0145
  N237 (mutate, parent N70, round 24): Instead of volume on limit days, how concentrated traded value is in a few days: liquidity concentrated in bursts signal | tried 3, accepted 0, best |IC| 0.0192
  N238 (crossover, parent N44, round 24): Idiosyncratic moves made on days when the stock's cross-sectional traded-value rank jumps are attention-driven overshoot | tried 3, accepted 0, best |IC| 0.0064
  N239 (crossover, parent N1, round 24): Acceleration and skip-month structure of clean (non-limit) idiosyncratic momentum: a long trend built on ordinary days t | tried 3, accepted 0, best |IC| 0.0098
  N240 (crossover, parent N1, round 24): Trading-value behaviour around limit events over a full year: heavy traded value on limit-up days and volume explosions  | tried 3, accepted 1, best |IC| 0.0054

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((close / vwap) - 1)
  ((high - low) + 1e-12)
  (abs(returns) / (dollar_volume + 1))
  (log(open) - delay(log(close), 1))
  (open - delay(close, 1))
  (open / delay(close, 1))
  (volume / ts_mean(volume, 20))
  (volume / ts_mean(volume, 60))
  (volume < ts_mean(volume, 20))
  abs((returns - mkt_ret))
  delay(log(close), 1)
  log((volume + 1))
  ts_std((returns - mkt_ret), 120)
  ts_std((returns - mkt_ret), 60)

== Ledger: 720 candidates: weak 220, redundant 205, unstable 152, short_only 58, unoriginal 31, repeat 24, accepted 16, empty 6, invalid 5, too_complex 3 ==

== Previous round (24) ==
  [N231] DV_TREND20_240 = log(((ts_mean(dollar_volume, 20) + 1) / (ts_mean(dollar_volume, 240) + 1)))  -> redundant (residual IC [-0.0049, -0.0003, -0.0001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0312, -0.0181, -0.03]; long bp [2.21, -3.38, 1.76]; turnover 0.003
  [N231] DV_LEVEL120 = log((ts_mean(dollar_volume, 120) + 1))  -> repeat (already tested in an earlier round); Rank IC [-0.0237, -0.0155, -0.0192]; long bp [2.86, 1.59, 0.02]; turnover 0.0
  [N231] DV_CV240 = (ts_std(dollar_volume, 240) / (ts_mean(dollar_volume, 240) + 1))  -> redundant (residual IC [-0.0033, -0.0024, 0.0063] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0231, -0.028, -0.0044]; long bp [6.5, 8.21, 0.19]; turnover 0.001
  [N232] BREADTH_CORR120 = ts_corr(returns, mkt_breadth, 120)  -> redundant (residual IC [0.0039, 0.0018, 0.0016] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0406, 0.0225, 0.026]; long bp [5.11, 1.07, 5.04]; turnover 0.005
  [N232] BREADTH_MINUS_RET_CORR120 = (ts_corr(returns, mkt_breadth, 120) - ts_corr(returns, mkt_ret, 120))  -> weak (mean |Rank IC| 0.0070 < 0.015); Rank IC [-0.0083, -0.009, -0.0036]
  [N232] STRESS_IDIO_COUPLING120 = ts_corr(abs((returns - mkt_ret)), abs(mkt_ret), 120)  -> weak (mean |Rank IC| 0.0074 < 0.015); Rank IC [0.0123, 0.0037, 0.0061]
  [N233] TREND_R2_SIGNED240 = (ts_rsquare(log(close), 240) * sign(ts_slope(log(close), 240)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0003, 0.0135, 0.0012]
  [N233] TREND_TSTAT240 = (ts_slope(log(close), 240) / (ts_std(returns, 240) + 1e-06))  -> weak (mean |Rank IC| 0.0051 < 0.015); Rank IC [0.0005, 0.013, 0.0017]
  [N233] TREND_R2_SIGNED120 = (ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0031, 0.0058, -0.0123]
  [N234] OPEN_AT_HIGH_FREQ120 = ts_mean((high <= (open * 1.002)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0009, -0.0032, 0.0093]
  [N234] OPEN_AT_LOW_FREQ120 = ts_mean((low >= (open * 0.998)), 120)  -> weak (mean |Rank IC| 0.0035 < 0.015); Rank IC [0.0046, 0.0027, 0.0033]
  [N234] OPEN_EXTREME_NET120 = (ts_mean((low >= (open * 0.998)), 120) - ts_mean((high <= (open * 1.002)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.002, 0.0039, -0.0066]
  [N235] LOG_PRICE_LEVEL = log(close)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0038, 0.0028, -0.0144]
  [N235] LOG_VWAP_PRICE60 = log(ts_mean(vwap, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0014, 0.0064, -0.0106]
  [N235] LOWPRICE_LONGVOL_INTERACT = (rank((0 - log(close))) * rank(ts_std(returns, 240)))  -> weak (mean |Rank IC| 0.0035 < 0.015); Rank IC [-0.0036, -0.006, -0.001]
  [N236] GAPUP_FREQ120 = ts_mean((open > (1.03 * delay(close, 1))), 120)  -> redundant (residual IC [0.0007, -0.0039, 0.0039] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.027, -0.0261, -0.0171]; long bp [1.73, 2.99, 0.92]; turnover 0.006
  [N236] GAP_NET_FREQ240 = (ts_mean((open > (1.02 * delay(close, 1))), 240) - ts_mean((open < (0.98 * delay(close, 1))), 240))  -> weak (mean |Rank IC| 0.0145 < 0.015); Rank IC [0.0209, 0.0163, 0.0063]
  [N236] BIG_GAP_FREQ240 = ts_mean(((open > (1.03 * delay(close, 1))) + (open < (0.97 * delay(close, 1)))), 240)  -> redundant (residual IC [-0.0009, -0.0038, 0.0004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0321, -0.0335, -0.0241]; long bp [1.35, 5.23, 0.9]; turnover 0.002
  [N237] DV_MAX_SHARE60 = (ts_max(dollar_volume, 60) / (ts_sum(dollar_volume, 60) + 1))  -> repeat (already tested in an earlier round); Rank IC [-0.0237, -0.027, -0.0069]; long bp [5.08, 7.95, 1.81]; turnover 0.025
  [N237] DV_TAIL_RATIO120 = (ts_quantile(dollar_volume, 120, 0.9) / (ts_median(dollar_volume, 120) + 1))  -> redundant (residual IC [-0.0041, -0.0061, 0.0028] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0203, -0.0281, -0.0092]; long bp [5.69, 8.38, 0.26]; turnover 0.005
  [N237] DV_DRYUP20_240 = (ts_min(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1))  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC [-0.0035, -0.0057, -0.0179]
  [N238] DVRANK_JUMP_IDIO120 = (ts_sum(where(((rank(dollar_volume) - delay(rank(dollar_volume), 1)) > 0.2), (returns - mkt_ret), 0), 120) / (ts_std((returns - mkt_ret), 240) + 1e-06))  -> weak (mean |Rank IC| 0.0064 < 0.015); Rank IC [-0.0083, -0.008, -0.003]
  [N238] IDIO_DVRANK_CHANGE_CORR120 = ts_corr((returns - mkt_ret), delta(rank(dollar_volume), 1), 120)  -> weak (mean |Rank IC| 0.0042 < 0.015); Rank IC [-0.0067, -0.0037, -0.0023]
  [N238] DVRANK_WEIGHTED_IDIO20 = (ts_sum(((returns - mkt_ret) * rank(dollar_volume)), 20) / (ts_std((returns - mkt_ret), 240) + 1e-06))  -> redundant (residual IC [0.0074, -0.0026, 0.0068] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.026, -0.0121, -0.0096]; long bp [3.38, -0.16, -0.59]; turnover 0.068
  [N239] NONLIMIT_ACCEL60_240 = (ts_sum(where(((limit_up + limit_down) > 0), 0, (returns - mkt_ret)), 60) - (ts_sum(where(((limit_up + limit_down) > 0), 0, (returns - mkt_ret)), 240) / 4))  -> unoriginal (structural similarity 1.00 with NONLIMIT_MOM240)
  [N239] NONLIMIT_MOM_SKIP20 = delay(ts_sum(where(((limit_up + limit_down) > 0), 0, (returns - mkt_ret)), 220), 20)  -> redundant (residual IC [-0.0057, 0.0022, 0.0041] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0235, 0.0301, 0.0101]; long bp [3.85, 9.35, 3.24]; turnover 0.005
  [N239] NONLIMIT_SIGN_MOM240 = ts_mean(where(((limit_up + limit_down) > 0), 0, sign((returns - mkt_ret))), 240)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0114, 0.0193, -0.0013]
  [N240] LIMITUP_DV_SHARE240 = (ts_sum(where((limit_up > 0), dollar_volume, 0), 240) / (ts_sum(dollar_volume, 240) + 1))  -> redundant (residual IC [0.0005, 0.0054, -0.0001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0356, -0.0343, -0.0179]; long bp [2.48, 2.91, 2.1]; turnover 0.004
  [N240] POST_LIMITDOWN_VOLJUMP240 = ts_mean(where((delay(limit_down, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 240)  -> accepted; Rank IC [-0.026, -0.0184, -0.0147]; long bp [0.58, 1.62, 12.68]; turnover 0.006; residual IC [-0.0054, -0.0099, -0.0009]
  [N240] NONLIMIT_HIGHDV_IDIO240 = ts_sum(where(((limit_up + limit_down) > 0), 0, ((returns - mkt_ret) * (rank(dollar_volume) > 0.7))), 240)  -> empty (constant or mostly missing on the training period)

== Your task (round 25) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N44 x N1: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra]
   - 1 x crossover N44 x N70: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [How much of a stock's volume is concentrated on limit days, and whether volume explodes th]
   - 1 x crossover N1 x N144: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Trend acceleration (the curvature of the price path: recent momentum against earlier momen]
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
