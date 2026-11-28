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

== Library: 58 factors in 26 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, TRIM_IDIO_MOM150_MINUS_TRIM20, Q50_IDIO_MOM200_MINUS_Q50_40
  [4 FULL] RANGE = (high - low) / open | seed
        also: VOLATILITY5, VOLATILITY10, RET_VOL5
  [4 FULL] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0021] | long bp [2.7, 14.37, -3.3] | turnover 0.005
        also: MOM_LOWATTN, VOLPEAK_AGE_SMOOTH_MOM, MOM_MINUS_SPIKE_FREQ
  [4 FULL] DVOL_STABILITY60 = -(ts_std(log((dollar_volume + 1)), 60)) | Rank IC [0.0256, 0.033, 0.0044] | long bp [2.48, 10.48, 0.82] | turnover 0.006
        also: DVOL_CV120, DVOL_RANK_STABILITY60, PEAKAGE_DVSTAB_VOLTERM
  [4 FULL] QUIET_MOM120_20 = delay(ts_sum(where((volume < ts_mean(volume, 20)), returns, 0), 100), 20) | Rank IC [0.0133, 0.0268, 0.0105] | long bp [0.03, 6.17, -2.33] | turnover 0.01
        also: STABLEDV_DAY_IDIO_MOM, CALM_MOM120_MINUS_SPIKEFREQ, IQR_MID_IDIO_MOM120_MINUS_DVSPIK
  [4 FULL] IDIO_MEDIAN_MOM120 = delay(ts_median(demean(returns), 120), 20) | Rank IC [0.0241, 0.0376, 0.018] | long bp [4.0, 11.99, -0.21] | turnover 0.021
        also: Q50_IDIO_MOM90_PLUS_DVRANGE20, CLIPPED_IDIO_MOM90_MINUS_DVCHG_S, NONSPIKE_CLIPPED_IDIO_MOM90
  [3] MKT_CORR60 = -(ts_corr(returns, (returns - demean(returns)), 60)) | Rank IC [-0.0228, -0.0085, -0.017] | long bp [2.32, -1.99, 1.14] | turnover 0.013
        also: VOLCHG_COMMONALITY60, TRIM_IDIO_MOM120_MINUS_DVIDIO_SH
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] DAYS_SINCE_VOLPEAK60 = ts_argmax(volume, 60) | Rank IC [-0.0167, -0.0193, -0.0155] | long bp [3.98, 3.12, 3.55] | turnover 0.064
        also: PEAKAGE_MINUS_TROUGHAGE60
  [2] EVENT_HOLD_RATIO = (ts_sum(where((volume > (2 * ts_mean(volume, 60))), returns, 0), 60) - ts_sum(where((volume > (2 * ts_mean(volume, 60))), 0, returns), 60)) | Rank IC [-0.0174, -0.0257, -0.0032] | long bp [3.66, 10.11, -3.91] | turnover 0.018
        also: Q50_IDIO_MOM60_MINUS_SPIKES
  [2] HIGHVOL_IDIO_RET_NEG60 = -(ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 60)) | Rank IC [0.0215, 0.0139, 0.0106] | long bp [1.64, 1.11, -0.45] | turnover 0.015
        also: UP_MINUS_DOWN_DVCHG60
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] HIGHVOL_MINUS_LOWVOL_RET20 = ts_sum(where((volume > ts_mean(volume, 20)), returns, -(returns)), 20) | Rank IC [-0.0187, -0.0131, -0.0148] | long bp [1.82, 0.72, 0.02] | turnover 0.051
  [1] VOL_MKTRET_SENS60 = -(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60)) | Rank IC [-0.0271, -0.0147, -0.021] | long bp [2.65, -0.39, 1.3] | turnover 0.022
  [1] VOLRECORD_IDIO_RET120 = -(ts_sum(where((volume >= ts_max(volume, 60)), demean(returns), 0), 120)) | Rank IC [0.0217, 0.0156, 0.0084] | long bp [1.42, 1.33, 1.28] | turnover 0.007
  [1] GAP_COMMONALITY60 = -(ts_corr((open / delay(close, 1)), ((open / delay(close, 1)) - demean((open / delay(close, 1)))), 60)) | Rank IC [-0.024, -0.0069, -0.0145] | long bp [2.74, -3.14, 1.58] | turnover 0.019
  [1] NEG_RANGERANK_STD60 = -(ts_std(rank(((high - low) / close)), 60)) | Rank IC [0.0194, 0.0186, 0.0232] | long bp [2.18, 0.17, 1.57] | turnover 0.008
  [1] NEG_RET_RANGE_RANKCORR120 = -(ts_corr(rank(returns), rank(((high - low) / close)), 120)) | Rank IC [0.0239, 0.0117, 0.0128] | long bp [3.72, -2.73, 1.0] | turnover 0.015
  [1] MEDIAN_IDIO_MOM60_LOWATTN = (rank(delay(ts_median(demean(returns), 60), 10)) - rank((ts_mean(volume, 5) / (ts_mean(volume, 60) + 1)))) | Rank IC [0.0229, 0.021, 0.0148] | long bp [3.48, 2.78, -4.12] | turnover 0.049
  [1] MOM_ACCEL60 = (ts_sum(returns, 60) - delay(ts_sum(returns, 60), 60)) | Rank IC [-0.0127, -0.0133, -0.0195] | long bp [0.72, 5.7, 5.61] | turnover 0.03
  [1] NEG_TSRANK_PV_CORR20 = -(ts_corr(ts_rank(close, 10), ts_rank(volume, 10), 20)) | Rank IC [0.0239, 0.0288, 0.0081] | long bp [4.28, 7.33, -2.46] | turnover 0.033
  [1] NEG_MEDIAN_IDIO_OVERNIGHT120 = -(delay(ts_median(demean((log(open) - log(delay(close, 1)))), 120), 10)) | Rank IC [-0.0213, -0.0201, -0.0057] | long bp [2.21, 7.73, -2.25] | turnover 0.011
  [1] Q50_IDIO_MOM120_LAG60_MINUS_Q50_ = ((rank(delay(ts_quantile(demean(returns), 120, 0.5), 60)) - rank(ts_quantile(demean(returns), 10, 0.5))) + rank(ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 60))) | Rank IC [0.0256, 0.0177, 0.0201] | long bp [0.87, -1.05, 1.79] | turnover 0.071

== Hypothesis tree (most recent 40 nodes) ==
  N161 (explore, parent R, round 17): Information-shock age: the recency of a stock's largest recent idiosyncratic or range shock tells how far post-event dri | tried 3, accepted 0, best |IC| 0.0094
      notes: Age of the largest idio or range shock was weak in all forms (|IC| <= 0.0094); shock recency carries no post-event drift signal.
  N162 (explore, parent R, round 17): Trend quality: a price path that rises smoothly along a straight line (high R-squared of log price on time) reflects ste | tried 3, accepted 0, best |IC| 0.0174
      notes: Signed trend R2 flipped sign at 60d; vol-adjusted slope weak (0.0112); the lagged 120d version was stable but crowded into MOM_250_20 (corr 0.60); trend quality is long-horizon momentum already covered.
  N163 (explore, parent R, round 17): Capital-gains overhang: the gap between the current price and the volume-weighted average cost basis of recent holders d | tried 3, accepted 0, best |IC| 0.0109
      notes: Capital-gains overhang versus VWAP cost basis flipped or was weak (best 0.0109, positive only in 2020); overhang is not priced in CSI 300.
  N164 (explore, parent R, round 17): Tug of war between overnight and intraday traders: retail demand shows up in overnight gaps while institutions trade int | tried 3, accepted 0, best |IC| 0.0075
      notes: Overnight-vs-intraday tug of war was either a structural copy of ROC0 or weak (0.0075); the gap/intraday split is exhausted.
  N165 (mutate, parent N138, round 17): Instead of long-horizon robust return levels, the daily lead-lag between trading activity and idiosyncratic returns matt | tried 3, accepted 0, best |IC| 0.0043
      notes: Lead-lag between activity and idio returns flipped sign in all three forms (|IC| <= 0.013); volume does not lead returns.
  N166 (mutate, parent N118, round 17): Instead of return levels and dollar-volume smoothness, the riskiness of overnight gaps matters: stocks with small, stabl | tried 3, accepted 0, best |IC| 0.0085
      notes: Overnight gap riskiness flipped sign (std and abs-gap rank) or copied ROC0; gap risk is a dead end.
  N167 (mutate, parent N128, round 17): Instead of jump-robust return levels, intraday price efficiency matters: stocks whose daily body (open-to-close move) fi | tried 3, accepted 0, best |IC| 0.0103
      notes: Intraday body efficiency was weak (<= 0.0103), only 2021 showed signal; intraday efficiency is not usable.
  N168 (crossover, parent N118, round 17): Intermediate-horizon robust idiosyncratic momentum (lagged a full quarter, skipping the most recent months) persists mos | tried 3, accepted 0, best |IC| 0.0240
      notes: Quarter-lagged median idio momentum minus DV std had strong IC (0.026/0.034/0.012) but was 0.72 correlated with DVOL_CV120; clip x DV stability and DV floor versions flipped.
  N169 (crossover, parent N22, round 17): Stocks whose weekly volume changes are both small and synchronised with market-wide volume are held by stable, diversifi | tried 3, accepted 0, best |IC| 0.0199
      notes: Weekly volume-change commonality had decent IC but was short-only; the weekly DV stability version was crowded into DVOL_STABILITY60; weekly volume commonality picks losers, not winners.
  N170 (crossover, parent N138, round 17): Long lagged robust idiosyncratic winners are best bought when they have pulled back in price toward a recent high-relati | tried 3, accepted 0, best |IC| 0.0282
      notes: Pullback-to-high plus robust idio momentum had strong IC (up to 0.038, positive long bp for the DV-floor version) but all three were crowded into the full ROC20 family (corr 0.55-0.69).
  N171 (explore, parent R, round 18): Price delay: stocks whose returns respond to yesterday's market move (slow incorporation of common information) are negl | tried 3, accepted 0, best |IC| 0.0107
      notes: Price-delay via correlation with lagged market return was weak (0.0098-0.0106) and the weekly version flipped in 2021; slow incorporation of common news is not priced in CSI 300.
  N172 (explore, parent R, round 18): Attention concentration: stocks whose trading activity is concentrated in a few extreme bursts (right-skewed volume dist | tried 3, accepted 0, best |IC| 0.0178
      notes: Volume/DV skewness flipped in 2021; DV tail ratio had decent IC (0.015/0.033/0.006) but was 0.85 correlated with DVOL_CV120; attention concentration is the existing DV-stability ingredient.
  N173 (explore, parent R, round 18): Idiosyncratic downside tail: stocks whose own bad days are mild (thin left tail of idiosyncratic returns) carry less cra | tried 3, accepted 0, best |IC| 0.0096
      notes: Idio left-tail measures (Q10, worst week, semideviation ratio) were weak or flipped; downside tail thinness carries no stable signal.
  N174 (explore, parent R, round 18): Price efficiency via return autocorrelation: stocks with strongly negative daily or weekly autocorrelation are dominated | tried 3, accepted 0, best |IC| 0.0088
      notes: Daily and weekly return autocorrelation and variance ratios were weak or flipped (|IC| <= 0.0125); price-efficiency via autocorrelation is a dead end.
  N175 (mutate, parent N138, round 18): Instead of long-horizon return levels, the daily cross-sectional rank extremity matters: stocks that rarely land in the  | tried 3, accepted 0, best |IC| 0.0182
      notes: Cross-sectional rank extremity and tail frequency flipped in 2021; rank skew was 0.76 correlated with IDIO_MEDIAN_MOM120 and short-only in 2019/2021.
  N176 (mutate, parent N118, round 18): Instead of liquidity smoothness, the sign-split of trading activity matters: when most trading value occurs on down days | tried 3, accepted 0, best |IC| 0.0145
      notes: Sign-split of trading value (down-day DV share, up/down volume ratio) was consistently negative but weak (0.0103-0.0145); idio-day split flipped.
  N177 (mutate, parent N128, round 18): Instead of jump-robust return levels, the timing of price extremes matters: the age of a stock's half-year and yearly lo | tried 3, accepted 0, best |IC| 0.0113
      notes: Age of half-year/yearly lows and highs was weak or flipped (|IC| <= 0.0113); timing of price extremes adds nothing.
  N178 (crossover, parent N27, round 18): Jump-robust idiosyncratic winners keep drifting when their trading activity (multi-day volume changes or liquidity level | tried 3, accepted 0, best |IC| 0.0243
      notes: Idio momentum plus weekly volume commonality had stable IC but was short-only in 2020-2021; the long-lag DV idio-share version was strong (0.030/0.036/0.007) but crowded into MOM_250_20.
  N179 (crossover, parent N118, round 18): Robust idiosyncratic momentum persists most when liquidity is currently stable relative to its own yearly norm or has no | tried 3, accepted 0, best |IC| 0.0184
      notes: Idio momentum with relative DV std was crowded into IDIO_MEDIAN_MOM120; multiplicative DV floor and calm-DV gating flipped; gating/products destroy the momentum signal.
  N180 (crossover, parent N128, round 18): Firm-specific gains earned on days with ordinary, non-spiky trading activity reflect slow institutional accumulation; co | tried 3, accepted 0, best |IC| 0.0233
      notes: Calm-day and low-relative-DV clipped idio momentum were strong (0.023-0.035) but 0.71-0.80 correlated with IDIO_MEDIAN_MOM120; mid-quantile minus DV std250 crowded into QUIET_MOM; the theme is saturated.
  N181 (explore, parent R, round 19): Persistent closing strength: stocks that habitually close near the top of their daily range over months are being accumu | tried 3, accepted 0, best |IC| 0.0063
      notes: Close-location value and close/vwap averages flipped sign in every form (positive only in 2020); persistent closing strength is not priced in CSI 300.
  N182 (explore, parent R, round 19): Shadow asymmetry over long windows: persistent lower shadows show dip-buying support, while persistent upper shadows sho | tried 3, accepted 0, best |IC| 0.0056
      notes: Upper/lower shadow levels and their difference flipped sign over 60-120d (|IC| <= 0.02 but unstable); long-window shadow asymmetry is a dead end.
  N183 (explore, parent R, round 19): Volatility regime compression: stocks whose current risk is low relative to their own long-run norm are in a calm, infor | tried 3, accepted 0, best |IC| 0.0129
      notes: Range compression copies RANGE structurally; return vol term structure 20/250 was consistent but weak (0.0129); volatility regime needs a non-range, non-level construction.
  N184 (explore, parent R, round 19): Accumulation versus distribution: when heavy-volume days are the ones that close near the high, informed buyers are accu | tried 3, accepted 0, best |IC| 0.0069
      notes: CLV x relative volume correlations were consistently negative but very weak (<= 0.007), one syntax error; accumulation/distribution via close location adds nothing.
  N185 (mutate, parent N138, round 19): Instead of long-horizon return levels, information events identified by price range rather than volume matter: idiosyncr | tried 3, accepted 0, best |IC| 0.0000
      notes: Range-defined event gating is structurally identical to RANGE (similarity 1.00); any (high-low)/open ingredient is blocked.
  N186 (mutate, parent N118, round 19): Instead of liquidity smoothness, the consistency of intraday price direction matters: stocks that steadily gain during t | tried 3, accepted 0, best |IC| 0.0145
      notes: Intraday sign consistency and body rank std flipped; close/vwap std was stable-signed but weak (0.0145); intraday direction consistency is near the bar but not over it.
  N187 (mutate, parent N128, round 19): Instead of jump-robust total idiosyncratic returns, the split of robust idiosyncratic performance into intraday and over | tried 3, accepted 1, best |IC| 0.0157
      notes: One accepted: lagged median idio overnight gap (-0.021/-0.020/-0.006); the intraday counterpart and the intraday-minus-overnight rank were weak.
  N188 (crossover, parent N138, round 19): Robust lagged idiosyncratic winners keep drifting when their liquidity distribution is tight (stable institutional owner | tried 3, accepted 0, best |IC| 0.0274
      notes: Robust lagged idio momentum minus DV dispersion stays strong (0.029-0.036) but is crowded into IDIO_MEDIAN_MOM120 or 0.73 correlated with DVOL_CV120; the DV quantile-spread product was weak.
  N189 (crossover, parent N118, round 19): Robust idiosyncratic winners persist most when their trading activity changes over monthly horizons move with market-wid | tried 3, accepted 0, best |IC| 0.0133
      notes: Adding monthly volume-change commonality to idio momentum weakened it (0.013) or flipped; relative-volume commonality copied VRATIO5; commonality is not a good additive partner.
  N190 (crossover, parent N118, round 19): Robust idiosyncratic winners are most persistent when the idiosyncratic share of their liquidity changes is small at mon | tried 3, accepted 0, best |IC| 0.0206
      notes: Idio momentum minus DV-change idio share kept IC 0.024-0.032 but all crowded into IDIO_MEDIAN_MOM120 (corr 0.60-0.75); the momentum leg dominates any additive combo.
  N191 (explore, parent R, round 20): Price impact (Amihud illiquidity): stocks whose prices move little per unit of trading value are deep, institutionally h | tried 3, accepted 0, best |IC| 0.0143
  N192 (explore, parent R, round 20): Flow persistence: when a stock's trading value is persistent day to day and week to week, its order flow comes from slow | tried 3, accepted 0, best |IC| 0.0159
  N193 (explore, parent R, round 20): Opening location within the daily range: stocks that habitually open near the day's low and then trade up face persisten | tried 3, accepted 0, best |IC| 0.0119
  N194 (explore, parent R, round 20): Down-market resilience: stocks that hold up on days when the index falls are owned by conviction holders and have hidden | tried 3, accepted 0, best |IC| 0.0076
  N195 (mutate, parent N138, round 20): Instead of long-horizon robust idio momentum, event-driven gap drift matters: overnight gaps on heavy trading days are i | tried 3, accepted 0, best |IC| 0.0107
  N196 (mutate, parent N118, round 20): Instead of liquidity smoothness, the share of intraday churn that does not become close-to-close movement matters: high  | tried 3, accepted 0, best |IC| 0.0068
  N197 (mutate, parent N128, round 20): Instead of jump-robust return levels, the stability of a stock's volatility regime matters: stocks whose risk level is s | tried 3, accepted 0, best |IC| 0.0097
  N198 (crossover, parent N118, round 20): Robust idiosyncratic winners persist most when their liquidity is both smooth over short windows and its level moves wit | tried 3, accepted 0, best |IC| 0.0219
  N199 (crossover, parent N138, round 20): Long, lagged robust idiosyncratic winners that have pulled back over the last two weeks resume their drift when their li | tried 3, accepted 1, best |IC| 0.0236
  N200 (crossover, parent N22, round 20): Stable, predictable liquidity whose fluctuations are driven by market-wide rather than firm-specific flows marks institu | tried 3, accepted 0, best |IC| 0.0206

== Over-used sub-formulas (rejected) ==
  ((high - low) + (0.001 * close))
  ((high - low) / close)
  ((high - low) / vwap)
  (1.5 * ts_mean(volume, 20))
  (delay(close, 20) / delay(close, 250))
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(volume, 60) + 1)
  (volume > (1.5 * ts_mean(volume, 20)))
  clip(demean(returns), -0.02, 0.02)
  delta(log(dollar_volume), 1)
  log((close / open))
  log((high / low))
  log((volume + 1))
  ts_sum(demean(returns), 120)

== Ledger: 600 candidates: unstable 215, weak 195, correlated 44, accepted 38, short_only 31, unoriginal 30, crowded 29, too_complex 10, invalid 4, empty 3, overused 1 ==

== Previous round (20) ==
  [N191] NEG_AMIHUD60 = -(ts_mean((abs(returns) / (dollar_volume + 1)), 60))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.0212, 0.0169, 0.0047]
  [N191] AMIHUD_IMPROVE20_120 = -(log(((ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-10) / (ts_mean((abs(returns) / (dollar_volume + 1)), 120) + 1e-10))))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [-0.0092, -0.0118, -0.0125]
  [N191] NEG_IDIO_IMPACT_MEDIAN120 = -(ts_median((abs(demean(returns)) / (dollar_volume + 1)), 120))  -> weak (mean |Rank IC| 0.0126 < 0.015); Rank IC [0.0191, 0.0161, 0.0025]
  [N192] DV_AUTOCORR60 = ts_corr(log(dollar_volume), delay(log(dollar_volume), 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0209, -0.0285, 0.0016]
  [N192] DVCHG5_AUTOCORR120 = ts_corr(pct_change(dollar_volume, 5), delay(pct_change(dollar_volume, 5), 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0232, -0.0212, 0.0036]
  [N192] DVRANK_PERSIST60 = ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 1), 60)  -> weak (mean |Rank IC| 0.0114 < 0.015); Rank IC [-0.0117, -0.0192, -0.0033]
  [N193] NEG_OPEN_LOC_MEAN60 = -(ts_mean(((open - low) / ((high - low) + 0.0001)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0126, 0.0108, -0.0032]
  [N193] NEG_OPEN_VWAP_RANK120_LAG5 = -(delay(ts_mean(rank(((open - vwap) / vwap)), 120), 5))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [0.0023, 0.0189, 0.0146]
  [N193] OPEN_BELOW_MID_RANK120 = ts_mean(rank((((high + low) - (2 * open)) / open)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0027, 0.0113, 0.0082]
  [N194] DOWNMKT_IDIO_RET120 = ts_mean(where((demean(returns) > returns), demean(returns), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0074, 0.0025, 0.0013]
  [N194] DOWN_MINUS_UP_MKT_IDIO120 = ts_mean(where((demean(returns) > returns), demean(returns), -(demean(returns))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0097, -0.0052, 0.006]
  [N194] DOWNMKT_RANK_MEAN120_LAG5 = delay(ts_mean(where((demean(returns) > returns), rank(returns), 0.5), 120), 5)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0012, 0.0093, 0.0146]
  [N195] EVENT_GAP_SUM60 = ts_sum(where((dollar_volume > (2 * ts_median(dollar_volume, 60))), ((open - delay(close, 1)) / delay(close, 1)), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0051, -0.0007, 0.0014]
  [N195] EVENT_GAP_RANK_SUM120 = ts_sum(where((dollar_volume > (2.5 * ts_median(dollar_volume, 120))), (rank(((open - delay(close, 1)) / delay(close, 1))) - 0.5), 0), 120)  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC [0.0176, 0.014, 0.0006]
  [N195] EVENT_GAP_DECAY40 = decay_linear(where((dollar_volume > (2 * ts_median(dollar_volume, 60))), ((open - delay(close, 1)) / delay(close, 1)), 0), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0015, 0.0026, -0.0054]
  [N196] NOISE_RATIO60 = (ts_mean(((high - low) / (high + low)), 60) / (ts_std(returns, 60) + 0.0001))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0021, 0.0087, 0.0054]
  [N196] RANGE_MINUS_ABSRET_RANK60 = ts_mean((rank(((high - low) / (high + low))) - rank(abs(returns))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0095, 0.0095, -0.0205]
  [N196] ABSRET_RANGE_CORR60 = ts_corr(abs(returns), ((high - low) / (high + low)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.004, -0.0089, -0.001]
  [N197] NEG_VOLCV120 = -((ts_std(ts_std(returns, 10), 120) / (ts_mean(ts_std(returns, 10), 120) + 0.0001)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0115, 0.0187, -0.0012]
  [N197] NEG_IDIO_ABS_CV60 = -((ts_std(abs(demean(returns)), 60) / (ts_mean(abs(demean(returns)), 60) + 0.0001)))  -> weak (mean |Rank IC| 0.0090 < 0.015); Rank IC [0.01, 0.0126, 0.0045]
  [N197] NEG_ABSRET_RANK_STD120 = -(ts_std(rank(abs(returns)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.01, -0.0062, 0.0221]
  [N198] Q50_IDIO_MOM60_PLUS_DVLEVEL_COMMON60 = (rank(delay(ts_quantile(demean(returns), 60, 0.5), 5)) + rank(ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 60)))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [0.0113, 0.0121, 0.0123]
  [N198] CLIP_IDIO_MOM60_PLUS_DV5_COMMON_MINUS_DVSTD20 = ((rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 60), 5)) + rank(ts_corr(pct_change(dollar_volume, 5), (pct_change(dollar_volume, 5) - demean(pct_change(dollar_volume, 5))), 120))) - rank(ts_std(log(dollar_volume), 20)))  -> crowded (family IDIO_MEDIAN_MOM120 already has 4 members (corr 0.66 with Q50_IDIO_MOM90_PLUS_DVRANGE20)); Rank IC [0.0235, 0.0281, 0.0111]; long bp [1.43, 4.45, -4.81]; turnover 0.025
  [N198] Q50_IDIO_MOM120_LAG120_PLUS_DVMINMAX20 = (rank(delay(ts_quantile(demean(returns), 120, 0.5), 120)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))  -> crowded (family IDIO_MEDIAN_MOM120 already has 4 members (corr 0.60 with Q50_IDIO_MOM90_PLUS_DVRANGE20)); Rank IC [0.0323, 0.0282, 0.0052]; long bp [3.87, 5.52, -1.99]; turnover 0.041
  [N199] Q50_IDIO_MOM120_LAG60_MINUS_Q50_10_PLUS_DVCOMMON = ((rank(delay(ts_quantile(demean(returns), 120, 0.5), 60)) - rank(ts_quantile(demean(returns), 10, 0.5))) + rank(ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 60)))  -> accepted; Rank IC [0.0256, 0.0177, 0.0201]; long bp [0.87, -1.05, 1.79]; turnover 0.071
  [N199] TRIM_IDIO_MOM100_LAG100_PLUS_DVCOMMON120 = (rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 100), 100)) + rank(ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0209, 0.0137, -0.0031]
  [N199] Q40_IDIO_MOM150_LAG60_MINUS_IDIO5_PLUS_DV10COMMON = ((rank(delay(ts_quantile(demean(returns), 150, 0.4), 60)) - rank(ts_sum(demean(returns), 5))) + rank(ts_corr(pct_change(dollar_volume, 10), (pct_change(dollar_volume, 10) - demean(pct_change(dollar_volume, 10))), 120)))  -> short_only (top-quintile excess {'v2019': -1.73, 'v2020': -3.13, 'v2021': 2.81} bp/day: no long-side signal); Rank IC [0.0219, 0.0173, 0.0316]; long bp [-1.73, -3.13, 2.81]; turnover 0.086
  [N200] DVCOMMON120_MINUS_DV5_MAD60 = (rank(ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 120)) - rank(ts_mean(abs(delta(log(dollar_volume), 5)), 60)))  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [0.0196, 0.0118, 0.0074]
  [N200] DV10_COMMON_PLUS_DVMINMAX60 = (rank(ts_corr(pct_change(dollar_volume, 10), (pct_change(dollar_volume, 10) - demean(pct_change(dollar_volume, 10))), 120)) + rank((ts_min(dollar_volume, 60) / ts_max(dollar_volume, 60))))  -> short_only (top-quintile excess {'v2019': -1.78, 'v2020': -2.67, 'v2021': -0.37} bp/day: no long-side signal); Rank IC [0.0201, 0.0158, 0.0096]; long bp [-1.78, -2.67, -0.37]; turnover 0.013
  [N200] NEG_IDIO_DV5CHG_STD120 = -(ts_std(demean(delta(log(dollar_volume), 5)), 120))  -> short_only (top-quintile excess {'v2019': -2.32, 'v2020': -2.66, 'v2021': -0.77} bp/day: no long-side signal); Rank IC [0.0246, 0.0232, 0.014]; long bp [-2.32, -2.66, -0.77]; turnover 0.004

== Your task (round 21) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x mutate N128: Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built without dollar-volume spikes reflect slow institutio | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 40), 5)) + rank((ts_min(dollar_volume, 10) / ts_max(dollar_volume, 60))))', '(rank(delay((ts_quantile(demean(returns), 120, 0.25) + ts_quantile(demean(returns), 120, 0.75)), 20)) - rank(ts_sum((dollar_volume > (2 * ts_median(dollar_volume, 120))), 120)))', 'delay(ts_mean(where((dollar_volume < (1.5 * ts_median(dollar_volume, 60))), clip(demean(returns), -0.02, 0.02), 0), 90), 10)']
   - 1 x crossover N22 x N27: [Stable, predictable liquidity attracts institutional holders, while erratic trading activi] x [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he]
   - 1 x crossover N118 x N27: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he]
   - 1 x crossover N27 x N148: [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he] x [Jump-robust idiosyncratic winners are most persistent when their liquidity changes move wi]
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
