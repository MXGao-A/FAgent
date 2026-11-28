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

== Library: 62 factors in 27 families (family size, representative, stats) ==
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
  [4 FULL] DV20CHG_COMMON_MINUS_IDIO_DV20CH = ((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(abs(demean(pct_change(dollar_volume, 20))))) + rank(delay(ts_quantile(demean(returns), 90, 0.5), 30))) | Rank IC [0.0207, 0.0217, 0.0163] | long bp [0.77, 0.71, 0.89] | turnover 0.211
        also: DV20CHG_COMMON120_PLUS_Q50_IDIO6, VOL20CHG_COMMON120_PLUS_TRIM_IDI, Q60_IDIO_MOM150_LAG40_PLUS_VOLCO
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
      notes: Amihud price impact was positive in 2019-2020 but faded in 2021 (best 0.0143); impact level and improvement both under the bar, so illiquidity is weakly priced in CSI 300.
  N192 (explore, parent R, round 20): Flow persistence: when a stock's trading value is persistent day to day and week to week, its order flow comes from slow | tried 3, accepted 0, best |IC| 0.0159
      notes: Day-to-day and weekly DV autocorrelation were negative in 2019-2020 and flipped in 2021; rank persistence was weak (0.0114); flow persistence is unstable.
  N193 (explore, parent R, round 20): Opening location within the daily range: stocks that habitually open near the day's low and then trade up face persisten | tried 3, accepted 0, best |IC| 0.0119
      notes: Opening location in the daily range flipped sign or was weak (<= 0.0119); open-location structure is a dead end.
  N194 (explore, parent R, round 20): Down-market resilience: stocks that hold up on days when the index falls are owned by conviction holders and have hidden | tried 3, accepted 0, best |IC| 0.0076
      notes: Down-market idio resilience flipped in all three forms (|IC| <= 0.015); conditional down-market performance carries no stable signal.
  N195 (mutate, parent N138, round 20): Instead of long-horizon robust idio momentum, event-driven gap drift matters: overnight gaps on heavy trading days are i | tried 3, accepted 0, best |IC| 0.0107
      notes: Gaps on heavy-DV days were near zero or flipped (best 0.0107, faded in 2021); event-gap drift is not priced.
  N196 (mutate, parent N118, round 20): Instead of liquidity smoothness, the share of intraday churn that does not become close-to-close movement matters: high  | tried 3, accepted 0, best |IC| 0.0068
      notes: Range-minus-move churn and noise ratios flipped every year; intraday churn that does not become close-to-close movement is noise.
  N197 (mutate, parent N128, round 20): Instead of jump-robust return levels, the stability of a stock's volatility regime matters: stocks whose risk level is s | tried 3, accepted 0, best |IC| 0.0097
      notes: Vol-of-vol and idio abs-return CV were weak or flipped (best 0.0097); volatility-regime stability adds nothing.
  N198 (crossover, parent N118, round 20): Robust idiosyncratic winners persist most when their liquidity is both smooth over short windows and its level moves wit | tried 3, accepted 0, best |IC| 0.0219
      notes: Idio momentum plus DV level commonality was stable but weak (0.012); adding DV smoothness made it strong (0.024-0.028) but crowded into the full IDIO_MEDIAN_MOM120 family.
  N199 (crossover, parent N138, round 20): Long, lagged robust idiosyncratic winners that have pulled back over the last two weeks resume their drift when their li | tried 3, accepted 1, best |IC| 0.0236
      notes: One accepted: lagged Q50 idio momentum minus 10d Q50 plus DV commonality (0.026/0.018/0.020) though long bp is thin; trimmed lag-100 version flipped in 2021 and the DV10 commonality version was short-only.
  N200 (crossover, parent N22, round 20): Stable, predictable liquidity whose fluctuations are driven by market-wide rather than firm-specific flows marks institu | tried 3, accepted 0, best |IC| 0.0206
      notes: DV commonality combined with DV smoothness or idio DV change std gave consistent IC (0.013-0.020) but short-only; liquidity stability alone picks losers to avoid, not winners.
  N201 (explore, parent R, round 21): Information discreteness (frog-in-the-pan): past performance built from many small same-direction days is underreacted t | tried 3, accepted 0, best |IC| 0.0087
  N202 (explore, parent R, round 21): Lottery demand: stocks with recent extreme idiosyncratic up-days relative to their normal volatility are overbought by r | tried 3, accepted 0, best |IC| 0.0155
  N203 (explore, parent R, round 21): Long-horizon abnormal turnover: stocks whose trading value has risen strongly relative to their own yearly norm are atte | tried 3, accepted 0, best |IC| 0.0103
  N204 (explore, parent R, round 21): Coskewness: stocks whose returns rise with large market moves of either sign (positive coskewness) are hedges investors  | tried 3, accepted 0, best |IC| 0.0017
  N205 (mutate, parent N138, round 21): Instead of long lagged idio momentum, short-horizon liquidity-provision reversal matters: idiosyncratic price moves made | tried 3, accepted 0, best |IC| 0.0135
  N206 (mutate, parent N118, round 21): Instead of liquidity smoothness, the direction of trading value matters: when a stock's trading value concentrates on id | tried 3, accepted 0, best |IC| 0.0077
  N207 (mutate, parent N128, round 21): Instead of robust return levels, the timing of price discovery matters: stocks whose volatility comes mostly during trad | tried 3, accepted 0, best |IC| 0.0009
  N208 (crossover, parent N22, round 21): Institutional ownership shows up as trading value that both co-moves with market-wide liquidity over long windows and is | tried 3, accepted 0, best |IC| 0.0147
  N209 (crossover, parent N118, round 21): Robust idiosyncratic winners keep drifting when their volume co-moves with market volume, because the gains were earned  | tried 3, accepted 1, best |IC| 0.0166
  N210 (crossover, parent N27, round 21): When a stock's monthly changes in trading value track market-wide liquidity changes, its idiosyncratic winners are being | tried 3, accepted 3, best |IC| 0.0196

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((high - low) / vwap)
  ((open - delay(close, 1)) / delay(close, 1))
  (1.5 * ts_mean(volume, 20))
  (delay(close, 20) / delay(close, 250))
  (demean(returns) > 0)
  (open - delay(close, 1))
  (open / delay(close, 1))
  (returns - demean(returns))
  clip(demean(returns), -0.02, 0.02)
  delta(log(dollar_volume), 1)
  log((close / open))
  log((high / low))
  log((volume + 1))
  ts_sum(demean(returns), 120)

== Ledger: 630 candidates: unstable 224, weak 205, correlated 44, accepted 42, short_only 32, unoriginal 31, crowded 29, too_complex 13, invalid 5, empty 3, overused 2 ==

== Previous round (21) ==
  [N201] NEG_INFO_DISCRETENESS200 = -((sign(delay(ts_sum(returns, 200), 20)) * (ts_mean((delay(returns, 20) < 0), 200) - ts_mean((delay(returns, 20) > 0), 200))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0086, 0.0075, 0.0055]
  [N201] IDIO_INFO_CONTINUITY120 = delay((sign(ts_sum(demean(returns), 120)) * (ts_mean((demean(returns) > 0), 120) - 0.5)), 20)  -> overused (contains over-used sub-formula ts_sum(demean(returns), 120))
  [N201] MOM_RANK_MINUS_DISCRETENESS = (rank(delay(ts_sum(returns, 200), 20)) - rank((sign(delay(ts_sum(returns, 200), 20)) * (ts_mean((delay(returns, 20) < 0), 200) - ts_mean((delay(returns, 20) > 0), 200)))))  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [0.0039, 0.0202, 0.0019]
  [N202] NEG_IDIO_MAX20_TO_STD120 = -((ts_max(demean(returns), 20) / (ts_std(demean(returns), 120) + 0.001)))  -> short_only (top-quintile excess {'v2019': 0.8, 'v2020': -2.99, 'v2021': -1.56} bp/day: no long-side signal); Rank IC [0.0202, 0.0117, 0.0145]; long bp [0.8, -2.99, -1.56]; turnover 0.056
  [N202] NEG_MAXRANK_MINUS_STDRANK20 = -((rank(ts_max(demean(returns), 20)) - rank(ts_std(returns, 20))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0113, 0.0099, -0.0055]
  [N202] NEG_TAIL_ASYM60 = -((ts_quantile(demean(returns), 60, 0.95) + ts_quantile(demean(returns), 60, 0.05)))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [0.0141, 0.0047, 0.0148]
  [N203] NEG_DV20_TO_DV250 = -(log((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1))))  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC [0.0134, 0.0019, 0.0157]
  [N203] NEG_DV_TREND120 = -((ts_slope(log(dollar_volume), 120) / (ts_std(log(dollar_volume), 120) + 0.01)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0079, -0.0002, 0.0083]
  [N203] NEG_DV_TSRANK250 = -(ts_rank(ts_mean(dollar_volume, 20), 250))  -> invalid (look-back 270 > 252 days)
  [N204] NEG_COSKEW120 = -(ts_corr(demean(returns), signed_power((demean(returns) - returns), 2), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0047, 0.0027, -0.0099]
  [N204] NEG_COSKEW_COV60 = -(ts_cov(rank(returns), abs((demean(returns) - returns)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0102, 0.0086, 0.0067]
  [N204] NEG_BIGMKT_RANK_MEAN120 = -(ts_mean(where((abs((demean(returns) - returns)) > ts_quantile(abs((demean(returns) - returns)), 120, 0.8)), rank(returns), 0.5), 120))  -> too_complex (size 21 / depth 9)
  [N205] NEG_THINVOL_IDIO_RET10 = -(ts_sum(where((volume < ts_median(volume, 60)), demean(returns), 0), 10))  -> weak (mean |Rank IC| 0.0074 < 0.015); Rank IC [0.0071, 0.0048, 0.0103]
  [N205] NEG_VOLSCALED_IDIO_RET15 = -(ts_mean((demean(returns) / (volume / ts_median(volume, 60))), 15))  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC [0.0129, 0.017, 0.0105]
  [N205] THIN_MINUS_THICK_REVERSAL20 = (rank(ts_sum(where((volume > ts_median(volume, 60)), demean(returns), 0), 20)) - rank(ts_sum(where((volume < ts_median(volume, 60)), demean(returns), 0), 20)))  -> weak (mean |Rank IC| 0.0088 < 0.015); Rank IC [-0.0114, -0.0096, -0.0055]
  [N206] IDIO_UP_DV_SHARE120 = (ts_sum(where((demean(returns) > 0), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0016, 0.0114, 0.0044]
  [N206] NET_SIGNED_DV_FLOW60 = delay((ts_sum((sign(demean(returns)) * dollar_volume), 60) / (ts_sum(dollar_volume, 60) + 1)), 5)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0066, 0.0069, -0.0047]
  [N206] UP_DV_RANK_MINUS_DOWN120 = ts_mean(where((demean(returns) > 0), rank(dollar_volume), (0 - rank(dollar_volume))), 120)  -> weak (mean |Rank IC| 0.0077 < 0.015); Rank IC [-0.0112, -0.0107, -0.0011]
  [N207] INTRADAY_TO_OVERNIGHT_VOL60 = log(((ts_std(((close - open) / open), 60) + 0.0001) / (ts_std(((open - delay(close, 1)) / delay(close, 1)), 60) + 0.0001)))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N207] NEG_OVERNIGHT_VOL_SHARE120 = -((ts_sum(abs(((open - delay(close, 1)) / delay(close, 1))), 120) / (ts_sum(abs(returns), 120) + 0.001)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0021, -0.0019, -0.0029]
  [N207] NEG_OVERNIGHT_VOLRANK_MEAN60 = -(ts_mean((rank(abs(((open - delay(close, 1)) / delay(close, 1)))) - rank(abs(((close - open) / open)))), 60))  -> too_complex (size 22 / depth 9)
  [N208] DVCOMMON250_MINUS_SPIKEFREQ120 = (rank(ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 250)) - rank(ts_sum((dollar_volume > (2 * ts_median(dollar_volume, 60))), 120)))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [0.0225, 0.0089, 0.0127]
  [N208] VOLCOMMON120_PLUS_LOW_DVRANK_RANGE = (rank(ts_corr(log(volume), (log(volume) - demean(log(volume))), 120)) - rank((ts_max(rank(dollar_volume), 60) - ts_min(rank(dollar_volume), 60))))  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC [0.019, 0.0082, 0.0037]
  [N208] DVCOMMON120_TIMES_CALM = (ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 120) * (1 - ts_mean((dollar_volume > (2 * ts_median(dollar_volume, 60))), 60)))  -> weak (mean |Rank IC| 0.0067 < 0.015); Rank IC [0.018, 0.0016, 0.0004]
  [N209] TRIM_IDIO_MOM90_LAG30_PLUS_2VOLCOMMON = ((rank(delay(ts_mean(clip(demean(returns), -0.015, 0.015), 90), 30)) + (2 * rank(ts_corr(log(volume), (log(volume) - demean(log(volume))), 120)))) - rank(ts_mean(clip(demean(returns), -0.015, 0.015), 10)))  -> too_complex (size 33 / depth 9)
  [N209] Q60_IDIO_MOM150_LAG40_PLUS_VOLCOMMON60 = (rank(delay(ts_quantile(demean(returns), 150, 0.6), 40)) + rank(ts_corr(log(volume), (log(volume) - demean(log(volume))), 60)))  -> accepted; Rank IC [0.0224, 0.0217, 0.0057]; long bp [1.28, 2.24, -0.74]; turnover 0.012
  [N209] Q50_IDIO_MOM100_LAG80_TIMES_COMMON_RANK = (rank(delay(ts_quantile(demean(returns), 100, 0.5), 80)) * rank(ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0075, 0.0024, 0.0001]
  [N210] DV20CHG_COMMON120_PLUS_Q50_IDIO60_LAG20 = (rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(delay(ts_quantile(demean(returns), 60, 0.5), 20)))  -> accepted; Rank IC [0.0213, 0.0169, 0.0163]; long bp [3.22, -2.84, 0.7]; turnover 0.02
  [N210] VOL20CHG_COMMON120_PLUS_TRIM_IDIO120_LAG40 = (rank(ts_corr(pct_change(volume, 20), (pct_change(volume, 20) - demean(pct_change(volume, 20))), 120)) + rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 120), 40)))  -> accepted; Rank IC [0.0187, 0.0222, 0.0118]; long bp [1.29, 1.22, 2.33]; turnover 0.009
  [N210] DV20CHG_COMMON_MINUS_IDIO_DV20CHG = ((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(abs(demean(pct_change(dollar_volume, 20))))) + rank(delay(ts_quantile(demean(returns), 90, 0.5), 30)))  -> accepted; Rank IC [0.0207, 0.0217, 0.0163]; long bp [0.77, 0.71, 0.89]; turnover 0.211

== Your task (round 22) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N210: When a stock's monthly changes in trading value track market-wide liquidity changes, its idiosyncratic winners are being bought through broa | factors: ['(rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(delay(ts_quantile(demean(returns), 60, 0.5), 20)))', '(rank(ts_corr(pct_change(volume, 20), (pct_change(volume, 20) - demean(pct_change(volume, 20))), 120)) + rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 120), 40)))', '((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(abs(demean(pct_change(dollar_volume, 20))))) + rank(delay(ts_quantile(demean(returns), 90, 0.5), 30)))']
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x crossover N210 x N27: [When a stock's monthly changes in trading value track market-wide liquidity changes, its i] x [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he]
   - 1 x crossover N138 x N128: [Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is m] x [Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built wi]
   - 1 x crossover N118 x N128: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built wi]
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
