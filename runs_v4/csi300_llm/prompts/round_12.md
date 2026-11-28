You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 300, replace up to
5 names a day, trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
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
  * rank correlation with every library factor < 0.7;
  * its family is not full: a family is a group of factors with |rank correlation| >= 0.5; at most 4 per family.
  Candidates that pass join strongest first.


== Factor expression language ==
FIELDS (daily, per stock; prices and volume are split- and dividend-adjusted)
  open, high, low, close, volume, returns (close-to-close), vwap (proxy: (high+low+close)/3),
  dollar_volume (close * volume)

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

== Library: 46 factors in 23 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] RANGE = (high - low) / open | seed
        also: VOLATILITY5, VOLATILITY10, RET_VOL5
  [4 FULL] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0021] | long bp [2.7, 14.37, -3.3] | turnover 0.005
        also: MOM_LOWATTN, VOLPEAK_AGE_SMOOTH_MOM, MOM_MINUS_SPIKE_FREQ
  [4 FULL] DVOL_STABILITY60 = -(ts_std(log((dollar_volume + 1)), 60)) | Rank IC [0.0256, 0.033, 0.0044] | long bp [2.48, 10.48, 0.82] | turnover 0.006
        also: DVOL_CV120, DVOL_RANK_STABILITY60, PEAKAGE_DVSTAB_VOLTERM
  [3] QUIET_MOM120_20 = delay(ts_sum(where((volume < ts_mean(volume, 20)), returns, 0), 100), 20) | Rank IC [0.0133, 0.0268, 0.0105] | long bp [0.03, 6.17, -2.33] | turnover 0.01
        also: STABLEDV_DAY_IDIO_MOM, CALM_MOM120_MINUS_SPIKEFREQ
  [2] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] MKT_CORR60 = -(ts_corr(returns, (returns - demean(returns)), 60)) | Rank IC [-0.0228, -0.0085, -0.017] | long bp [2.32, -1.99, 1.14] | turnover 0.013
        also: VOLCHG_COMMONALITY60
  [2] DAYS_SINCE_VOLPEAK60 = ts_argmax(volume, 60) | Rank IC [-0.0167, -0.0193, -0.0155] | long bp [3.98, 3.12, 3.55] | turnover 0.064
        also: PEAKAGE_MINUS_TROUGHAGE60
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] HIGHVOL_MINUS_LOWVOL_RET20 = ts_sum(where((volume > ts_mean(volume, 20)), returns, -(returns)), 20) | Rank IC [-0.0187, -0.0131, -0.0148] | long bp [1.82, 0.72, 0.02] | turnover 0.051
  [1] VOL_MKTRET_SENS60 = -(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60)) | Rank IC [-0.0271, -0.0147, -0.021] | long bp [2.65, -0.39, 1.3] | turnover 0.022
  [1] EVENT_HOLD_RATIO = (ts_sum(where((volume > (2 * ts_mean(volume, 60))), returns, 0), 60) - ts_sum(where((volume > (2 * ts_mean(volume, 60))), 0, returns), 60)) | Rank IC [-0.0174, -0.0257, -0.0032] | long bp [3.66, 10.11, -3.91] | turnover 0.018
  [1] HIGHVOL_IDIO_RET_NEG60 = -(ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 60)) | Rank IC [0.0215, 0.0139, 0.0106] | long bp [1.64, 1.11, -0.45] | turnover 0.015
  [1] VOLRECORD_IDIO_RET120 = -(ts_sum(where((volume >= ts_max(volume, 60)), demean(returns), 0), 120)) | Rank IC [0.0217, 0.0156, 0.0084] | long bp [1.42, 1.33, 1.28] | turnover 0.007
  [1] GAP_COMMONALITY60 = -(ts_corr((open / delay(close, 1)), ((open / delay(close, 1)) - demean((open / delay(close, 1)))), 60)) | Rank IC [-0.024, -0.0069, -0.0145] | long bp [2.74, -3.14, 1.58] | turnover 0.019
  [1] NEG_RANGERANK_STD60 = -(ts_std(rank(((high - low) / close)), 60)) | Rank IC [0.0194, 0.0186, 0.0232] | long bp [2.18, 0.17, 1.57] | turnover 0.008
  [1] IDIO_MEDIAN_MOM120 = delay(ts_median(demean(returns), 120), 20) | Rank IC [0.0241, 0.0376, 0.018] | long bp [4.0, 11.99, -0.21] | turnover 0.021
  [1] NEG_RET_RANGE_RANKCORR120 = -(ts_corr(rank(returns), rank(((high - low) / close)), 120)) | Rank IC [0.0239, 0.0117, 0.0128] | long bp [3.72, -2.73, 1.0] | turnover 0.015
  [1] MEDIAN_IDIO_MOM60_LOWATTN = (rank(delay(ts_median(demean(returns), 60), 10)) - rank((ts_mean(volume, 5) / (ts_mean(volume, 60) + 1)))) | Rank IC [0.0229, 0.021, 0.0148] | long bp [3.48, 2.78, -4.12] | turnover 0.049
  [1] MOM_ACCEL60 = (ts_sum(returns, 60) - delay(ts_sum(returns, 60), 60)) | Rank IC [-0.0127, -0.0133, -0.0195] | long bp [0.72, 5.7, 5.61] | turnover 0.03

== Hypothesis tree (most recent 40 nodes) ==
  N71 (explore, parent R, round 8): Asymmetry between downside and upside risk (semi-volatility and tail shape) is priced separately from total volatility:  | tried 3, accepted 0, best |IC| 0.0073
      notes: Semi-volatility ratios and tail asymmetry were weak (|IC| <= 0.0081) or flipped sign; downside-vs-upside risk asymmetry carries no stable signal in CSI 300.
  N72 (explore, parent R, round 8): Lottery demand: retail investors chase stocks that recently produced extreme single-day gains relative to their normal v | tried 3, accepted 0, best |IC| 0.0089
      notes: Lottery measures (max-to-vol, idiosyncratic max+min) were weak (<= 0.0089) and the rank-extreme frequency was empty; the lottery premium is absent among large caps.
  N73 (explore, parent R, round 8): The shape of the trading-volume distribution, not its level or dispersion, reveals how often a stock is hit by bursts of | tried 3, accepted 0, best |IC| 0.0191
      notes: Volume-distribution shape had real IC (median/mean 0.0139-0.032, peak/median 0.021-0.035) but was a 0.72-0.88 copy of the full DVOL_STABILITY60 family; skewness flipped in 2021.
  N74 (explore, parent R, round 8): Volume-confirmed direction (on-balance volume): when volume concentrates on up days rather than down days, informed buye | tried 3, accepted 0, best |IC| 0.0111
      notes: On-balance-volume variants had a consistent negative sign but stayed weak (0.010-0.011) or flipped; volume-confirmed direction is a faint reversal proxy.
  N75 (mutate, parent N22, round 8): Instead of trading-activity stability, the stability of a stock's relative price behaviour (its daily cross-sectional pe | tried 3, accepted 1, best |IC| 0.0204
      notes: Range-rank stability (NEG_RANGERANK_STD60) was accepted with positive long bp every year; return-rank stability and scaled close-vwap dispersion flipped sign.
  N76 (mutate, parent N27, round 8): Instead of co-movement with market volume, feedback trading matters: when a stock's volume reacts strongly to its own pr | tried 3, accepted 0, best |IC| 0.0121
      notes: Volume feedback to past returns was strong in 2019-20 but vanished in 2021; absolute and idiosyncratic feedback versions were stable but weak (0.009-0.012).
  N77 (mutate, parent N59, round 8): Instead of conditioning momentum on liquidity, information discreteness matters (frog in the pan): idiosyncratic gains t | tried 3, accepted 0, best |IC| 0.0210
      notes: Idiosyncratic up-day frequency had good IC (0.027/0.032/0.004) but was crowded into the full MOM_250_20 family (0.63); idiosyncratic information ratio was just weak (0.0143).
  N78 (crossover, parent N22, round 8): Stocks whose attention peak is long past, whose current activity has decayed well below that peak, and whose remaining l | tried 3, accepted 1, best |IC| 0.0195
      notes: PEAKAGE_DVSTAB_VOLTERM was accepted with weak long side; peak-decay plus stability was short-only and the min-volume variant was a 0.94 copy.
  N79 (crossover, parent N59, round 8): Idiosyncratic momentum accumulated on calm-liquidity days persists most when the last attention peak is old and activity | tried 3, accepted 0, best |IC| 0.0216
      notes: Calm-day momentum minus peak age/decay had stable IC (0.014-0.024) but was short-only every year; adding peak ingredients to momentum moves the signal to the short side.
  N80 (crossover, parent N27, round 8): Momentum built on days when the stock's abnormal volume was low relative to the cross-section (stock-specific quietness, | tried 3, accepted 0, best |IC| 0.0000
      notes: All three cross-sectional quietness momentum factors exceeded depth 8 (rank inside where inside ts_sum inside delay); the idea is untested and needs a shallower form.
  N81 (explore, parent R, round 9): Persistent upper shadows (prices pushed up intraday but sold back by the close) reveal supply overhang from trapped hold | tried 3, accepted 0, best |IC| 0.0054
      notes: Upper-shadow and shadow-balance measures were weak (|IC| <= 0.0054) or flipped sign; trapped-holder supply overhang from upper shadows carries no stable signal.
  N82 (explore, parent R, round 9): Market depth shows in how much the price range expands when trading activity rises: in deep markets abnormal volume is a | tried 3, accepted 0, best |IC| 0.0073
      notes: Range-volume depth measures (correlation, rank difference, abs-return/volume rank correlation) all flipped sign with |IC| < 0.01; market depth via range expansion is not priced.
  N83 (explore, parent R, round 9): A stock's current volatility relative to its own history (its volatility regime) predicts returns: stocks in a calm regi | tried 3, accepted 0, best |IC| 0.0151
      notes: Volatility-regime factors had stable positive IC (0.014-0.024) but range regimes were short-only and return-vol ts_rank was just weak (0.0139); calm regimes identify losers to avoid, not winners.
  N84 (explore, parent R, round 9): Where the open sits inside the daily range measures opening-auction pricing quality: opens near the day's low mean the a | tried 3, accepted 0, best |IC| 0.0089
      notes: Open position within the range flipped sign and the open-high/low asymmetry was weak (0.0089); opening-auction pricing quality adds nothing.
  N85 (mutate, parent N22, round 9): Instead of the stability of liquidity, its drift in cross-sectional share matters: stocks gaining share of market tradin | tried 3, accepted 0, best |IC| 0.0179
      notes: Dollar-volume share drift had a stable sign but was weak (0.0140) and the ts_rank level was short-only; rising liquidity share marks losers rather than winners.
  N86 (mutate, parent N27, round 9): Instead of volume commonality, price synchronicity matters: stocks whose returns are mostly idiosyncratic carry more fir | tried 3, accepted 0, best |IC| 0.0100
      notes: Idiosyncratic-share (synchronicity) measures had a consistent negative sign but were weak (0.004-0.010) and 2019-driven; price synchronicity is not priced in CSI 300.
  N87 (mutate, parent N59, round 9): Instead of liquidity-filtered long-horizon momentum, the consistency of medium-horizon cross-sectional relative strength | tried 3, accepted 0, best |IC| 0.0145
      notes: Relative-strength rank mean and slope were weak (0.0112, 0.0145) and the rank-comparison frequency came out empty; avoid comparisons on rank outputs.
  N88 (crossover, parent N59, round 9): Momentum quality is the part of idiosyncratic return earned on calm-liquidity days relative to heavy-volume days: trends | tried 3, accepted 1, best |IC| 0.0209
      notes: Calm-minus-spike-frequency momentum was accepted (IC 0.028/0.026/0.009) with negative 2021 long bp; the calm-minus-loud sum was just weak (0.0149) and the efficiency ratio flipped in 2021.
  N89 (crossover, parent N22, round 9): A liquidity drought followed by no new attention peak marks neglected stocks: the gap between the age of the last activi | tried 3, accepted 1, best |IC| 0.0166
      notes: Peak-age minus trough-age was accepted with positive long bp in all years; the gated version was empty and the product with min-share flipped, so additive rank forms work best.
  N90 (crossover, parent N27, round 9): Idiosyncratic momentum is most persistent in low-synchronicity stocks, where prices are driven by firm-specific informat | tried 3, accepted 0, best |IC| 0.0078
      notes: Combining idiosyncratic momentum with synchronicity diluted it to |IC| <= 0.008 or flipped; synchronicity is a harmful ingredient.
  N91 (explore, parent R, round 10): Persistent dispersion of the close around the day's typical price measures how much closing-auction pressure moves the p | tried 3, accepted 0, best |IC| 0.0126
      notes: Close-vwap dispersion kept a positive sign in 2019 and 2021 but was near zero in 2020 (best 0.0126); closing-auction pressure is too faint and 2020-blind to clear the threshold.
  N92 (explore, parent R, round 10): Uncertainty about risk itself (volatility of volatility) is priced: stocks whose volatility jumps around attract specula | tried 3, accepted 0, best |IC| 0.0182
      notes: Vol-of-vol and range CV were strong in 2019-20 (up to 0.029) but flipped slightly in 2021; volatility-of-volatility is regime dependent, not a stable premium.
  N93 (explore, parent R, round 10): Where returns are earned in volume terms reveals who moves the price: when the volume-weighted return is below the equal | tried 3, accepted 0, best |IC| 0.0140
      notes: Volume-weighted minus equal-weighted return had a consistent negative sign (-0.019/-0.013/-0.010) but mean 0.014 just below threshold; the efficiency ratio flipped.
  N94 (explore, parent R, round 10): The noise ratio between close-to-close moves and intraday range measures mean-reverting liquidity provision: stocks that | tried 3, accepted 0, best |IC| 0.0089
      notes: Close-to-close vs range noise ratios were weak (<= 0.0089) or flipped; the noise ratio carries no stable signal.
  N95 (mutate, parent N22, round 10): Instead of the stability of liquidity, its persistence (how slowly shocks to activity and volatility decay) matters: sto | tried 3, accepted 0, best |IC| 0.0097
      notes: Autocorrelation of range, dollar volume and relative volume was positive in 2019-20 but faded or flipped in 2021; persistence of activity shocks is not stably priced.
  N96 (mutate, parent N27, round 10): Instead of volume commonality, the leverage effect matters: stocks whose intraday volatility rises sharply when their pr | tried 3, accepted 1, best |IC| 0.0161
      notes: Only the rank-based return-range correlation over 120 days was accepted (0.024/0.012/0.013); raw and lagged correlations were weak or flipped, so rank transforms are needed for leverage effects.
  N97 (mutate, parent N59, round 10): Instead of conditioning momentum on liquidity, the timing and robustness of idiosyncratic momentum matter: intermediate- | tried 3, accepted 1, best |IC| 0.0266
      notes: Delayed 120d median of idiosyncratic returns was accepted (0.024/0.038/0.018) as a robust momentum; intermediate (lag 120) momentum flipped in 2021 and range scaling diluted it.
  N98 (crossover, parent N59, round 10): Steady idiosyncratic gains (robust to jumps and earned on calm days) are most persistent when current attention is low r | tried 3, accepted 0, best |IC| 0.0313
      notes: Median idiosyncratic momentum minus attention had the best IC (0.034/0.035/0.024) but was crowded into the full MOM_250_20 family (0.57-0.60 with MOM_LOWATTN); needs a shorter horizon or different attention measure.
  N99 (crossover, parent N27, round 10): Stocks whose last attention peak is old and whose trading volume moves independently of the market (low commonality, mea | tried 3, accepted 0, best |IC| 0.0148
      notes: Peak age plus volume idiosyncrasy was a structural copy of DAYS_SINCE_VOLPEAK60, and return-idiosyncrasy variants were just weak (0.0148); peak age dominates any additive combination.
  N100 (crossover, parent N22, round 10): Long-horizon winners are most reliable when their liquidity is stable and has no droughts: stable liquidity marks instit | tried 3, accepted 0, best |IC| 0.0243
      notes: Liquidity stability plus momentum had strong IC (0.023/0.039/0.011) but was crowded into the full DVOL_STABILITY60 or MOM_250_20 families; both ingredients are closed unless transformed.
  N101 (explore, parent R, round 11): Return seasonality: stocks tend to repeat their relative performance in the same calendar month of the previous year bec | tried 3, accepted 0, best |IC| 0.0108
  N102 (explore, parent R, round 11): Price-volume co-movement: when rising prices come with rising volume the move is crowded speculation, while prices risin | tried 3, accepted 0, best |IC| 0.0135
  N103 (explore, parent R, round 11): Trend acceleration: stocks whose recent medium-term gains exceed their earlier gains are in an improving fundamental pha | tried 3, accepted 1, best |IC| 0.0152
  N104 (explore, parent R, round 11): Drawdown resilience: stocks that avoid deep and long drawdowns are supported by patient institutional buyers who step in | tried 3, accepted 0, best |IC| 0.0204
  N105 (mutate, parent N22, round 11): Instead of the stability of liquidity, the price impact of trading (Amihud illiquidity) and its asymmetry between up and | tried 3, accepted 0, best |IC| 0.0143
  N106 (mutate, parent N27, round 11): Instead of volume commonality with the market, the intraday direction of heavy trading matters: when high relative volum | tried 3, accepted 0, best |IC| 0.0000
  N107 (mutate, parent N97, round 11): Instead of the timing of return sums, anchoring on the 52-week high matters: investors under-react to news for stocks ne | tried 3, accepted 0, best |IC| 0.0224
  N108 (crossover, parent N22, round 11): Robust idiosyncratic momentum is most reliable when it is earned with stable, non-spiky liquidity: steady institutional  | tried 3, accepted 0, best |IC| 0.0254
  N109 (crossover, parent N27, round 11): Long-horizon winners are most persistent when attention is falling and their trading volume is idiosyncratic (moves with | tried 3, accepted 0, best |IC| 0.0099
  N110 (crossover, parent N97, round 11): Robust idiosyncratic momentum at shorter, quarterly horizons combined with fading attention identifies under-reacted win | tried 3, accepted 1, best |IC| 0.0278

== Over-used sub-formulas (rejected) ==
  ((high - low) + (0.001 * close))
  ((high - low) / close)
  (1.5 * ts_mean(volume, 20))
  (delay(close, 20) / delay(close, 250))
  (open / delay(close, 1))
  (pct_change(dollar_volume, 1) - demean(pct_change(dollar_volume, 1)))
  (returns - demean(returns))
  (ts_mean(volume, 120) + 1)
  (ts_mean(volume, 20) + 1)
  (ts_mean(volume, 60) + 1)
  (volume < ts_mean(volume, 20))
  (volume > (1.5 * ts_mean(volume, 20)))
  delay(ts_sum(demean(returns), 200), 20)
  log((volume + 1))
  ts_sum(demean(returns), 200)

== Ledger: 330 candidates: unstable 117, weak 110, accepted 26, correlated 23, short_only 16, unoriginal 16, too_complex 9, crowded 8, empty 3, invalid 2 ==

== Previous round (11) ==
  [N101] ANNUAL_SEASON_RET = delay(ts_sum(returns, 20), 231)  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC [0.0042, 0.0152, 0.0056]
  [N101] ANNUAL_SEASON_IDIO = delay(ts_sum(demean(returns), 20), 231)  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC [0.0057, 0.0163, 0.0054]
  [N101] ANNUAL_SEASON_RANK = delay(ts_mean(rank(returns), 20), 231)  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC [0.0061, 0.0178, 0.0086]
  [N102] NEG_PV_CORR60 = -(ts_corr(close, volume, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0171, 0.0251, -0.0096]
  [N102] NEG_PV_TSRANK_CORR120 = -(ts_corr(ts_rank(close, 20), ts_rank(volume, 20), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0212, 0.0268, -0.011]
  [N102] NEG_AVG_SHORT_PV_CORR = -(ts_mean(ts_corr(close, volume, 10), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0201, 0.0285, -0.0082]
  [N103] MOM_ACCEL60 = (ts_sum(returns, 60) - delay(ts_sum(returns, 60), 60))  -> accepted; Rank IC [-0.0127, -0.0133, -0.0195]; long bp [0.72, 5.7, 5.61]; turnover 0.03
  [N103] IDIO_ACCEL_LAG20 = (delay(ts_sum(demean(returns), 60), 20) - delay(ts_sum(demean(returns), 60), 100))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0054, 0.0, -0.0021]
  [N103] TREND_CURVATURE = ((ts_slope(close, 60) - delay(ts_slope(close, 60), 60)) / ts_mean(close, 120))  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [-0.0021, -0.0088, -0.0221]
  [N104] MAXDD_RESILIENCE120 = ts_min((close / ts_max(close, 120)), 120)  -> short_only (top-quintile excess {'v2019': -3.87, 'v2020': 0.85, 'v2021': 1.33} bp/day: no long-side signal); Rank IC [0.01, 0.0211, 0.0188]; long bp [-3.87, 0.85, 1.33]; turnover 0.001
  [N104] AVG_DRAWDOWN120 = ts_mean((close / ts_max(close, 60)), 120)  -> short_only (top-quintile excess {'v2019': -2.87, 'v2020': 2.52, 'v2021': -1.1} bp/day: no long-side signal); Rank IC [0.0121, 0.027, 0.022]; long bp [-2.87, 2.52, -1.1]; turnover 0.0
  [N104] NEG_UNDERWATER_DAYS120 = -(ts_sum((close < (0.9 * ts_max(close, 60))), 120))  -> short_only (top-quintile excess {'v2019': -3.64, 'v2020': 1.41, 'v2021': 0.63} bp/day: no long-side signal); Rank IC [0.0108, 0.0259, 0.0222]; long bp [-3.64, 1.41, 0.63]; turnover 0.0
  [N105] AMIHUD60 = ts_mean((abs(returns) / (dollar_volume + 1)), 60)  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [-0.0212, -0.0169, -0.0047]
  [N105] AMIHUD_UPDOWN_ASYM60 = (ts_mean((where((returns > 0), returns, 0) / (dollar_volume + 1)), 60) - ts_mean((where((returns < 0), -(returns), 0) / (dollar_volume + 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0063, 0.0192, -0.0092]
  [N105] AMIHUD_RANKGAP120 = ts_mean((rank(abs(returns)) - rank(dollar_volume)), 120)  -> weak (mean |Rank IC| 0.0133 < 0.015); Rank IC [-0.0179, -0.0168, -0.0053]
  [N106] INTRADAY_RET_RELVOL_CORR60 = ts_corr(((close - open) / open), (volume / (ts_mean(volume, 20) + 1)), 60)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N106] INTRADAY_RELVOL_RANKCORR120 = ts_corr(rank(((close - open) / open)), rank((volume / (ts_mean(volume, 60) + 1))), 120)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N106] HEAVYVOL_INTRADAY_RET120 = ts_mean(where((volume > (2 * ts_mean(volume, 60))), ((close - open) / open), 0), 120)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N107] NEAR_HIGH252 = (close / ts_max(high, 252))  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [0.0058, 0.0233, 0.0053]
  [N107] NEAR_HIGH_LAG20 = (delay(close, 20) / ts_max(high, 230))  -> crowded (family MOM_250_20 already has 4 members (corr 0.56 with MOM_250_20)); Rank IC [0.0204, 0.0306, 0.0162]; long bp [-0.25, 4.8, -2.32]; turnover 0.015
  [N107] HIGH_ANCHOR_MINUS_LOW = (rank((close / ts_max(high, 252))) - rank((close / ts_min(low, 252))))  -> weak (mean |Rank IC| 0.0121 < 0.015); Rank IC [0.0076, 0.0065, 0.0222]
  [N108] CLIPPED_IDIO_MOM_CALMDV = delay(ts_mean((clip(demean(returns), -0.03, 0.03) * (dollar_volume < (2 * ts_mean(dollar_volume, 60)))), 120), 20)  -> correlated (rank correlation 0.75 with IDIO_MEDIAN_MOM120); Rank IC [0.0248, 0.0368, 0.0145]; long bp [0.92, 11.88, -0.86]; turnover 0.013
  [N108] MEDIAN_IDIO_MOM_X_VOLFLOOR = (delay(ts_median(demean(returns), 120), 20) * (ts_min(volume, 60) / (ts_mean(volume, 60) + 1)))  -> unoriginal (structural similarity 1.00 with IDIO_MEDIAN_MOM120)
  [N108] MEDIAN_IDIO_MOM_PER_DVSTD = (delay(ts_median(demean(returns), 120), 20) / (ts_std(log((dollar_volume + 1)), 60) + 0.1))  -> unoriginal (structural similarity 1.00 with IDIO_MEDIAN_MOM120)
  [N109] IDIO_MOM_PLUS_VOLIDIO = (rank(delay(ts_sum(demean(returns), 120), 20)) + rank(ts_corr(volume, rank(volume), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0075, 0.0139, -0.0019]
  [N109] MOM_LOWATTN_DVIDIO = ((rank(delay(pct_change(close, 120), 20)) - rank((ts_mean(dollar_volume, 10) / (ts_mean(dollar_volume, 120) + 1)))) + rank(ts_corr(dollar_volume, rank(dollar_volume), 120)))  -> weak (mean |Rank IC| 0.0099 < 0.015); Rank IC [0.0053, 0.0102, 0.0141]
  [N109] MEDIAN_MOM_VOLIDIO_LOWATTN = ((rank(delay(ts_median(demean(returns), 120), 20)) + rank(ts_corr(volume, rank(volume), 60))) - rank((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1))))  -> unoriginal (structural similarity 1.00 with IDIO_MEDIAN_MOM120)
  [N110] MEDIAN_IDIO_MOM60_LOWATTN = (rank(delay(ts_median(demean(returns), 60), 10)) - rank((ts_mean(volume, 5) / (ts_mean(volume, 60) + 1))))  -> accepted; Rank IC [0.0229, 0.021, 0.0148]; long bp [3.48, 2.78, -4.12]; turnover 0.049
  [N110] GATED_MEDIAN_IDIO_MOM = (delay(ts_median(demean(returns), 120), 20) * (ts_mean(dollar_volume, 20) < ts_mean(dollar_volume, 120)))  -> unoriginal (structural similarity 1.00 with IDIO_MEDIAN_MOM120)
  [N110] LOWQ_IDIO_MOM_MINUS_VOLRANK = (rank(delay(ts_quantile(demean(returns), 120, 0.25), 20)) - rank(ts_rank(volume, 120)))  -> short_only (top-quintile excess {'v2019': 0.21, 'v2020': -2.38, 'v2021': -0.91} bp/day: no long-side signal); Rank IC [0.0303, 0.0239, 0.0292]; long bp [0.21, -2.38, -0.91]; turnover 0.205

== Your task (round 12) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N22: Stable, predictable liquidity attracts institutional holders, while erratic trading activity marks retail-driven speculation; the stability  | factors: ['-(ts_std(log((dollar_volume + 1)), 60))', '-((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1)))', '(ts_min(volume, 60) / (ts_mean(volume, 60) + 1))']
   - 1 x mutate N27: Commonality in liquidity: stocks whose trading volume moves with market-wide volume are held by herding retail flows and carry systematic li | factors: ['-(ts_corr(log((volume + 1)), (log((volume + 1)) - demean(log((volume + 1)))), 60))', '-(ts_corr(delta(log((volume + 1)), 1), (delta(log((volume + 1)), 1) - demean(delta(log((volume + 1)), 1))), 60))', '-(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60))']
   - 1 x mutate N110: Robust idiosyncratic momentum at shorter, quarterly horizons combined with fading attention identifies under-reacted winners without overlap | factors: ['(rank(delay(ts_median(demean(returns), 60), 10)) - rank((ts_mean(volume, 5) / (ts_mean(volume, 60) + 1))))', '(delay(ts_median(demean(returns), 120), 20) * (ts_mean(dollar_volume, 20) < ts_mean(dollar_volume, 120)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.25), 20)) - rank(ts_rank(volume, 120)))']
   - 1 x crossover N22 x N97: [Stable, predictable liquidity attracts institutional holders, while erratic trading activi] x [Instead of conditioning momentum on liquidity, the timing and robustness of idiosyncratic ]
   - 1 x crossover N97 x N59: [Instead of conditioning momentum on liquidity, the timing and robustness of idiosyncratic ] x [Idiosyncratic momentum built while liquidity stayed stable and without volume spikes refle]
   - 1 x crossover N27 x N97: [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he] x [Instead of conditioning momentum on liquidity, the timing and robustness of idiosyncratic ]
   - explore: a new mechanism that no family in the library covers (parent "R").
   - mutate (orthogonal): read the given node's hypothesis and factors, then propose a DIFFERENT market mechanism
     that uses different fields or a different time scale, so that its factors are unlikely to correlate with the
     parent's. Do not re-parameterise the parent.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Look at the family table: full families are closed; under-represented themes (for example volume-price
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
