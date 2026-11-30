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

== Library: 38 factors in 26 families (family size, representative, stats) ==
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
  [1] RANK_MOM240 = ts_mean(rank(returns), 240) | Rank IC [0.0178, 0.0249, 0.0086] | long bp [1.85, 6.45, 0.19] | turnover 0.011 | residual IC [0.0022, 0.0086, 0.0043]

== Hypothesis tree (most recent 40 nodes) ==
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
      notes: Frog-in-the-pan idio discreteness is consistent but just below threshold (0.0144), the 240d idio win rate flips sign and the win-rate shift is redundant; information discreteness is spanned by momentum features.
  N272 (explore, parent R, round 28): The serial-dependence structure of a stock's daily returns (variance ratio, lag-1 autocorrelation, intraday range relati | tried 3, accepted 0, best |IC| 0.0155
      notes: Variance ratio is weak (0.0098), lag-1 autocorrelation was a repeat and range-to-close-vol is stable positive but just under threshold (0.0143); serial-dependence structure is too weak alone.
  N273 (explore, parent R, round 28): Higher-moment risk, meaning co-skewness with the market and long-horizon idiosyncratic skewness, is priced: lottery-like | tried 3, accepted 0, best |IC| 0.0320
      notes: Co-skewness and long idio skewness are weak (<=0.009) and the scaled idio max was a repeat; higher-moment risk adds nothing new beyond existing lottery/volatility factors.
  N274 (explore, parent R, round 28): The persistence and shape of a stock's trading activity over time, whether attention is sustained (autocorrelated volume | tried 3, accepted 0, best |IC| 0.0150
      notes: Volume autocorrelation sits exactly at threshold (0.0150), DV skew flips in 2021 and the volume-std regime has strong raw IC (-0.03) but residual ~0; activity persistence is spanned by volume features.
  N275 (mutate, parent N44, round 28): Instead of short-term idio overshoot, systematic risk exposure: high-beta stocks are bid up by leverage-constrained and  | tried 3, accepted 0, best |IC| 0.0309
      notes: Pool and index betas are weak (<=0.0064) and the idio vol regime was a repeat; systematic beta is not priced in CSI 1000.
  N276 (mutate, parent N1, round 28): Instead of price-limit closes, the frequency of new half-year highs and lows: repeated breakouts reflect an anchoring un | tried 3, accepted 0, best |IC| 0.0078
      notes: New half-year highs/lows frequencies are weak or flip sign; breakout frequency carries no stable signal.
  N277 (mutate, parent N70, round 28): Instead of volume on limit days, volume on large ordinary down days (capitulation): heavy selling volume on big drops tr | tried 3, accepted 0, best |IC| 0.0016
      notes: Capitulation volume share and post-drop volume jumps have raw IC -0.024 to -0.03 but residuals ~0 or flip; volume on big ordinary drops is spanned by Alpha158 and the limit-volume factors.
  N278 (crossover, parent N44, round 28): Curvature of the idiosyncratic (market-removed) price path at long horizons: a recent idio trend that is accelerating re | tried 3, accepted 0, best |IC| 0.0029
      notes: Idio trend curvature, slope and ts_rank have good raw IC (-0.03) and long bp but residuals flip sign; long-horizon idio curvature is spanned by TREND_ACCEL240 and IDIO_CUM_ZSCORE20_120.
  N279 (crossover, parent N1, round 28): On ordinary (non-limit) days, how prices move from the previous day's VWAP to today's open (overnight) and from the open | tried 3, accepted 0, best |IC| 0.0081
      notes: Non-limit overnight drift from previous VWAP is redundant, the VWAP-to-open intraday drift is weak and the limit x drift interaction is ~0; VWAP-anchored overnight/intraday split is exhausted.
  N280 (crossover, parent N144, round 28): The acceleration of volume-price coupling: when abnormal volume recently starts coinciding with up moves more (or less)  | tried 3, accepted 0, best |IC| 0.0150
      notes: Vol-price coupling shift is at threshold (0.0150), the high-volume idio acceleration was too complex and attention-trend coupling flips in 2021; coupling acceleration is weak.
  N281 (explore, parent R, round 29): Price impact per unit of traded value (Amihud illiquidity) and especially its shift relative to the stock's yearly norm  | tried 3, accepted 0, best |IC| 0.0023
      notes: Amihud level flips sign in 2021, the 20/240 shift has decent raw IC (0.011-0.021) but residual ~0.002 and the ts_rank version exceeded look-back; price impact is spanned by volume/volatility features.
  N282 (explore, parent R, round 29): Breakaway gaps that open beyond the previous day's full range (not just the close), and whether those gaps are filled in | tried 3, accepted 0, best |IC| 0.0108
      notes: Gaps beyond the prior full range are rare and weak (<=0.011); the fill share and net extreme gap are consistent in sign but below threshold. Breakaway gaps carry little signal.
  N283 (explore, parent R, round 29): Relative strength measured by the average daily cross-sectional rank of returns is a robust, outlier-free momentum that  | tried 3, accepted 1, best |IC| 0.0050
      notes: RANK_MOM240 accepted (residual 0.002/0.009/0.004); shorter rank-momentum shifts and rank-vs-cumulative gaps have strong raw IC but are spanned. Cross-sectional rank momentum is now covered at 240d.
  N284 (explore, parent R, round 29): Asymmetry of the return distribution measured robustly by quantiles and tail counts at a yearly horizon captures lottery | tried 3, accepted 0, best |IC| 0.0183
      notes: Quantile asymmetry flips sign, tail-count net is weak (0.012) and median-minus-mean only finds losers; robust return asymmetry adds nothing.
  N285 (mutate, parent N44, round 29): Instead of idiosyncratic close-to-close overshoot, the asymmetry of intraday excursions measured from the open (how far  | tried 3, accepted 0, best |IC| 0.0032
      notes: Open-anchored excursion asymmetry has good raw IC (-0.02 to -0.03) but all residuals ~0; spanned by shadow/KLEN-type Alpha158 features.
  N286 (mutate, parent N1, round 29): Instead of limit closes, the concentration of attention in time: how much of recent traded value came on a single peak d | tried 3, accepted 0, best |IC| 0.0272
      notes: Peak-day concentration of traded value was a repeat, peak age is redundant and peak decay short_only; attention concentration in time is exhausted.
  N287 (mutate, parent N70, round 29): Instead of volume on limit days, volatility clustering: how persistent a stock's daily volatility is (absolute-return an | tried 3, accepted 0, best |IC| 0.0193
      notes: Absolute-return autocorrelation was a repeat, range autocorrelation is redundant against RANGE_VOLOFVOL60, and volatility feedback is weak; volatility clustering is covered.
  N288 (crossover, parent N144, round 29): The interplay between overnight and intraday returns, whether intraday moves reverse or extend the overnight gap the sam | tried 3, accepted 0, best |IC| 0.0112
      notes: Overnight/intraday same-day and lagged correlations are weak or unstable (<=0.012); the gap-intraday interplay carries no stable signal.
  N289 (crossover, parent N144, round 29): Trends supported by rising long-horizon participation differ from trends on fading attention: the coupling of price tren | tried 3, accepted 0, best |IC| 0.0128
      notes: Long price-volume correlation flips sign, momentum-attention coupling and acceleration x attention are weak (<0.013); trend-participation coupling is too weak.
  N290 (crossover, parent N70, round 29): The change in the share of volume traded on limit-up days relative to its yearly norm, and trend acceleration measured o | tried 3, accepted 0, best |IC| 0.0078
      notes: Non-limit idio acceleration is fully spanned (residual ~0), limit-up volume share shift is weak and its drawdown interaction flips; limit-volume dynamics are exhausted.
  N291 (explore, parent R, round 30): Annual return seasonality: stocks tend to repeat their relative performance in the same calendar window one year earlier | tried 3, accepted 0, best |IC| 0.0101
  N292 (explore, parent R, round 30): The frequency with which a stock lands in the extreme tails of the daily cross-section (top or bottom decile) measures h | tried 3, accepted 0, best |IC| 0.0156
  N293 (explore, parent R, round 30): A stock's position in the cross-sectional attention ranking (traded value rank) and its long-run drift reveal migration  | tried 3, accepted 0, best |IC| 0.0267
  N294 (explore, parent R, round 30): Trend quality at long horizons: a smooth yearly price trend (high R-squared) reflects persistent fundamental information | tried 3, accepted 0, best |IC| 0.0049
  N295 (mutate, parent N44, round 30): Instead of idiosyncratic return overshoot, the capital-gains overhang: the price relative to the volume-weighted cost ba | tried 3, accepted 0, best |IC| 0.0122
  N296 (mutate, parent N1, round 30): Instead of attention shocks at price limits, attention droughts: volume dry-ups and how long ago trading activity hit it | tried 3, accepted 0, best |IC| 0.0150
  N297 (mutate, parent N70, round 30): Instead of volume on limit days, end-of-day positioning: how persistently a stock closes above its VWAP, and whether tha | tried 3, accepted 0, best |IC| 0.0033
  N298 (crossover, parent N44, round 30): Idiosyncratic momentum built only from non-limit days, measured with a skip month or as a risk-adjusted ratio, is genuin | tried 3, accepted 0, best |IC| 0.0139
  N299 (crossover, parent N70, round 30): Volume concentration on overnight gap days and the intraday follow-through on volume explosions show whether heavy tradi | tried 3, accepted 0, best |IC| 0.0024
  N300 (crossover, parent N44, round 30): Idiosyncratic moves made on low-attention days (low cross-sectional volume-ratio rank) are informed and persistent, whil | tried 3, accepted 0, best |IC| 0.0077

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((limit_up + limit_down) > 0)
  (abs(returns) / (dollar_volume + 1))
  (log(open) - delay(log(close), 1))
  (open - delay(close, 1))
  (open / delay(close, 1))
  (ts_std(returns, 60) + 1e-12)
  (volume < ts_mean(volume, 20))
  abs((returns - mkt_ret))
  delay(log(close), 1)
  log((close / open))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  ts_std((returns - mkt_ret), 120)

== Ledger: 900 candidates: weak 286, redundant 251, unstable 193, short_only 69, repeat 32, unoriginal 31, accepted 18, empty 7, invalid 7, too_complex 6 ==

== Previous round (30) ==
  [N291] ANNUAL_SEASON_IDIO20 = delay(ts_sum((returns - mkt_ret), 20), 230)  -> weak (mean |Rank IC| 0.0063 < 0.015); Rank IC [0.0048, 0.0139, 0.0003]
  [N291] ANNUAL_SEASON_RANK10 = delay(ts_mean(rank(returns), 10), 240)  -> weak (mean |Rank IC| 0.0059 < 0.015); Rank IC [0.0075, 0.0029, 0.0073]
  [N291] ANNUAL_SEASON_VS_TREND = (rank(delay(ts_sum(returns, 20), 230)) - rank(ts_sum(returns, 230)))  -> weak (mean |Rank IC| 0.0101 < 0.015); Rank IC [0.0135, 0.0109, 0.006]
  [N292] RANK_TAIL_NET120 = (ts_mean((rank(returns) > 0.9), 120) - ts_mean((rank(returns) < 0.1), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0082, 0.0021, -0.0143]
  [N292] RANK_DISPERSION120 = ts_std(rank(returns), 120)  -> redundant (residual IC [-0.0066, 0.003, -0.0043] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0352, -0.0244, -0.0319]; long bp [1.17, 1.46, 0.47]; turnover 0.003
  [N292] RANK_EXTREME_FREQ60 = ts_mean((abs((rank(returns) - 0.5)) > 0.4), 60)  -> short_only (top-quintile excess {'y2019': 1.15, 'y2020': -3.34, 'y2021': 0.76} bp/day: no long-side signal); Rank IC [0.0157, 0.0083, 0.0229]; long bp [1.15, -3.34, 0.76]; turnover 0.017
  [N293] DVRANK_STD120 = ts_std(rank(dollar_volume), 120)  -> repeat (already tested in an earlier round); Rank IC [-0.0226, -0.0293, -0.0071]; long bp [2.02, 3.73, -0.27]; turnover 0.001
  [N293] DVRANK_SLOPE240 = ts_slope(rank(dollar_volume), 240)  -> weak (mean |Rank IC| 0.0131 < 0.015); Rank IC [-0.0198, -0.0093, -0.0102]
  [N293] DVRANK_SHIFT20_240 = (ts_mean(rank(dollar_volume), 20) - ts_mean(rank(dollar_volume), 240))  -> repeat (already tested in an earlier round); Rank IC [-0.031, -0.0205, -0.0287]; long bp [2.48, -3.14, 1.93]; turnover 0.003
  [N294] SIGNED_TREND_R2_240 = (ts_rsquare(close, 240) * sign(ts_slope(close, 240)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0005, 0.0137, 0.0015]
  [N294] TREND_RESI240 = (ts_resi(close, 240) / close)  -> redundant (residual IC [0.0022, -0.0009, 0.0005] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0308, -0.0276, -0.0294]; long bp [1.37, -0.78, 3.36]; turnover 0.022
  [N294] TREND_FIT_SHIFT120_20 = (ts_rsquare(close, 120) - ts_rsquare(close, 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0052, 0.0004, -0.0024]
  [N295] VWAP_OVERHANG60 = ((close / (ts_sum(dollar_volume, 60) / (ts_sum(volume, 60) + 1e-12))) - 1)  -> redundant (residual IC [-0.0037, -0.0076, 0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0396, -0.0186, -0.0268]; long bp [4.34, -3.49, -0.44]; turnover 0.035
  [N295] VWAP_OVERHANG240 = ((close / (ts_sum(dollar_volume, 240) / (ts_sum(volume, 240) + 1e-12))) - 1)  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [-0.0219, -0.0016, -0.013]
  [N295] COSTBASIS_SHIFT20_240 = (log((ts_sum(dollar_volume, 20) / (ts_sum(volume, 20) + 1e-12))) - log((ts_sum(dollar_volume, 240) / (ts_sum(volume, 240) + 1e-12))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0102, 0.0077, -0.0077]
  [N296] VOL_LOW_AGE120 = ts_argmin(volume, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0, 0.0022, 0.0129]
  [N296] VOL_DRYUP_FREQ20 = ts_mean((volume < ts_quantile(volume, 120, 0.1)), 20)  -> weak (mean |Rank IC| 0.0130 < 0.015); Rank IC [0.0053, 0.0118, 0.022]
  [N296] VOL_FLOOR_RATIO20_240 = (ts_min(volume, 20) / (ts_median(volume, 240) + 1))  -> short_only (top-quintile excess {'y2019': -3.03, 'y2020': -2.66, 'y2021': 0.19} bp/day: no long-side signal); Rank IC [-0.0076, -0.0172, -0.0203]; long bp [-3.03, -2.66, 0.19]; turnover 0.017
  [N297] CLOSE_ABOVE_VWAP_FREQ120 = ts_mean((close > vwap), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0057, 0.0085, 0.007]
  [N297] CLOSE_VWAP_MKT_CORR120 = ts_corr(((close / vwap) - 1), mkt_ret, 120)  -> redundant (residual IC [0.0028, 0.0001, 0.0005] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0325, 0.0207, 0.0218]; long bp [3.88, 2.02, 3.31]; turnover 0.005
  [N297] VWAP_GAP_SHIFT20_240 = (ts_mean((close / vwap), 20) - ts_mean((close / vwap), 240))  -> redundant (residual IC [0.0048, -0.0049, 0.0016] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.018, -0.0173, -0.0131]; long bp [0.0, 0.78, 0.88]; turnover 0.07
  [N298] NONLIMIT_IDIO_MOM_SKIP20 = delay(ts_sum(where((limit_up > 0), 0, where((limit_down > 0), 0, (returns - mkt_ret))), 200), 20)  -> redundant (residual IC [-0.0012, -0.0004, 0.0013] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0219, 0.0282, 0.011]; long bp [2.94, 8.56, 4.11]; turnover 0.006
  [N298] NONLIMIT_RANK_MOM240 = ts_mean(where((limit_up > 0), 0.5, rank(returns)), 240)  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC [0.0132, 0.021, 0.0041]
  [N298] NONLU_IDIO_SHARPE240 = (ts_mean(where((limit_up > 0), 0, (returns - mkt_ret)), 240) / (ts_std(where((limit_up > 0), 0, (returns - mkt_ret)), 240) + 1e-12))  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [0.0173, 0.0231, 0.0012]
  [N299] GAPUP_VOL_SHARE60 = (ts_sum(where((open > (1.02 * delay(close, 1))), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))  -> redundant (residual IC [0.0001, -0.0051, -0.0021] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0253, -0.0264, -0.0234]; long bp [0.15, 2.6, 2.46]; turnover 0.016
  [N299] HIGHVOL_INTRADAY120 = ts_mean(where((volume > (2 * ts_mean(volume, 60))), ((close / open) - 1), 0), 120)  -> redundant (residual IC [-0.004, -0.0032, 0.0031] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0312, -0.0222, -0.0221]; long bp [4.9, 3.06, 3.91]; turnover 0.008
  [N299] VOL_GAP_CORR120 = ts_corr((volume / (ts_mean(volume, 60) + 1)), (delay(close, 1) / open), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0007, 0.0011, 0.0008]
  [N300] QUIET_IDIO_DRIFT120 = ts_sum(where((rank((volume / (ts_mean(volume, 60) + 1))) < 0.3), (returns - mkt_ret), 0), 120)  -> weak (mean |Rank IC| 0.0077 < 0.015); Rank IC [0.0032, 0.0153, 0.0047]
  [N300] QUIET_IDIO_SHARE120 = (ts_sum(where((rank((volume / (ts_mean(volume, 60) + 1))) < 0.3), (returns - mkt_ret), 0), 120) / (ts_sum(abs((returns - mkt_ret)), 120) + 1e-12))  -> too_complex (size 26 / depth 9)
  [N300] RANKVOL_ABSIDIO_CORR240 = ts_corr(rank((volume / (ts_mean(volume, 60) + 1))), abs((returns - mkt_ret)), 240)  -> invalid (look-back 300 > 252 days)

== Your task (round 31) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N144 x N122: [Trend acceleration (the curvature of the price path: recent momentum against earlier momen] x [Cross-sectionally ranked volume-price interaction (whether abnormal volume coincides with ]
   - 1 x crossover N1 x N144: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Trend acceleration (the curvature of the price path: recent momentum against earlier momen]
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
