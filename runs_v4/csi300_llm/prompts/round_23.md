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
      notes: Information discreteness flipped sign or was weak (best 0.0087), and the idio version hit the over-used ts_sum(demean(returns),120); frog-in-the-pan is not priced in CSI 300.
  N202 (explore, parent R, round 21): Lottery demand: stocks with recent extreme idiosyncratic up-days relative to their normal volatility are overbought by r | tried 3, accepted 0, best |IC| 0.0155
      notes: Idio max-to-vol lottery measure had consistent IC (0.020/0.012/0.015) but was short-only; the rank and tail-asymmetry versions flipped or were weak, so lottery demand only identifies losers.
  N203 (explore, parent R, round 21): Long-horizon abnormal turnover: stocks whose trading value has risen strongly relative to their own yearly norm are atte | tried 3, accepted 0, best |IC| 0.0103
      notes: Long-horizon abnormal DV (20/250, trend, ts_rank) was weak or flipped, and one exceeded the 252-day look-back; abnormal turnover levels carry little stable signal.
  N204 (explore, parent R, round 21): Coskewness: stocks whose returns rise with large market moves of either sign (positive coskewness) are hedges investors  | tried 3, accepted 0, best |IC| 0.0017
      notes: Coskewness via correlation or covariance with squared or absolute market moves flipped sign (|IC| <= 0.01); one form too deep; coskewness is a dead end.
  N205 (mutate, parent N138, round 21): Instead of long lagged idio momentum, short-horizon liquidity-provision reversal matters: idiosyncratic price moves made | tried 3, accepted 0, best |IC| 0.0135
      notes: Thin-volume idio reversal and volume-scaled idio returns were consistent but weak (0.007-0.0135); short-horizon liquidity-provision reversal is just under the bar.
  N206 (mutate, parent N118, round 21): Instead of liquidity smoothness, the direction of trading value matters: when a stock's trading value concentrates on id | tried 3, accepted 0, best |IC| 0.0077
      notes: Direction of trading value on idio up/down days flipped or was weak (<= 0.0077); signed DV flow adds nothing.
  N207 (mutate, parent N128, round 21): Instead of robust return levels, the timing of price discovery matters: stocks whose volatility comes mostly during trad | tried 3, accepted 0, best |IC| 0.0009
      notes: Intraday-versus-overnight vol split was structurally identical to ROC0 or flipped; timing of price discovery carries no signal.
  N208 (crossover, parent N22, round 21): Institutional ownership shows up as trading value that both co-moves with market-wide liquidity over long windows and is | tried 3, accepted 0, best |IC| 0.0147
      notes: DV commonality combined with spike frequency or DV rank range kept the right sign but was weak (0.007-0.0147); commonality needs a momentum leg to clear the bar.
  N209 (crossover, parent N118, round 21): Robust idiosyncratic winners keep drifting when their volume co-moves with market volume, because the gains were earned  | tried 3, accepted 1, best |IC| 0.0166
      notes: One accepted: Q60 idio momentum lag 40 plus 60d volume commonality (0.022/0.022/0.006), thin long bp; the product form flipped and the triple combo was too deep.
  N210 (crossover, parent N27, round 21): When a stock's monthly changes in trading value track market-wide liquidity changes, its idiosyncratic winners are being | tried 3, accepted 3, best |IC| 0.0196
      notes: All three accepted (0.019-0.022 mean IC) and now fill their family; the DV20-change commonality plus robust lagged idio momentum combination is saturated.
  N211 (explore, parent R, round 22): Trend quality: prices that rise along a smooth, efficient path (high R-square, little back-and-forth) reflect steady inf | tried 3, accepted 0, best |IC| 0.0101
  N212 (explore, parent R, round 22): Volume-return dynamics (Llorente et al.): when high-volume returns are followed by same-direction returns, the stock's t | tried 3, accepted 0, best |IC| 0.0087
  N213 (explore, parent R, round 22): Anchoring and capital-gains overhang: stocks trading near their yearly high or well above holders' volume-weighted cost  | tried 3, accepted 0, best |IC| 0.0131
  N214 (explore, parent R, round 22): Betting against beta: low-market-beta stocks earn higher risk-adjusted returns because constrained and retail investors  | tried 3, accepted 0, best |IC| 0.0066
  N215 (mutate, parent N210, round 22): Instead of liquidity commonality, the divergence between price trend and trading-value trend matters: prices rising whil | tried 3, accepted 0, best |IC| 0.0115
  N216 (mutate, parent N138, round 22): Instead of lagged idiosyncratic momentum, return seasonality matters: stocks that did well in the same calendar window a | tried 3, accepted 0, best |IC| 0.0143
  N217 (mutate, parent N118, round 22): Instead of liquidity smoothness, liquidity depth relative to risk matters: stocks with deep trading value but low price  | tried 3, accepted 0, best |IC| 0.0188
  N218 (crossover, parent N210, round 22): Stocks whose trading activity co-moves with market-wide liquidity at both monthly-change and level horizons are held by  | tried 3, accepted 0, best |IC| 0.0060
  N219 (crossover, parent N138, round 22): Jump-robust, inter-quantile idiosyncratic gains earned over a long window lagged further back than existing factors (40- | tried 3, accepted 0, best |IC| 0.0254
  N220 (crossover, parent N118, round 22): Jump-robust idiosyncratic winners from a long-lagged window persist most when their recent liquidity is smooth and floor | tried 3, accepted 0, best |IC| 0.0271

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

== Ledger: 660 candidates: unstable 237, weak 216, correlated 46, accepted 42, short_only 35, unoriginal 31, crowded 30, too_complex 13, invalid 5, empty 3, overused 2 ==

== Previous round (22) ==
  [N211] TREND_R2_SIGNED120 = (ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))  -> weak (mean |Rank IC| 0.0101 < 0.015); Rank IC [0.0061, 0.0226, 0.0015]
  [N211] EFFICIENCY_RATIO60_LAG10 = delay((delta(close, 60) / (ts_sum(abs(delta(close, 1)), 60) + 0.0001)), 10)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0037, 0.0141, -0.0051]
  [N211] TREND_R2_LAG20 = delay(ts_rsquare(log(close), 100), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0198, 0.0022, -0.0081]
  [N212] INFORMED_CONT120 = ts_corr(returns, delay((returns * (volume / ts_mean(volume, 20))), 1), 120)  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [-0.0081, -0.0108, -0.0072]
  [N212] IDIO_INFORMED_CONT120 = ts_corr(demean(returns), delay((demean(returns) * log((volume / ts_mean(volume, 60)))), 1), 120)  -> weak (mean |Rank IC| 0.0045 < 0.015); Rank IC [-0.0022, -0.0099, -0.0015]
  [N212] DV_WEIGHTED_IDIO_AUTOCOV120 = ts_cov(demean(returns), delay((demean(returns) * (dollar_volume / ts_median(dollar_volume, 60))), 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0029, -0.0096, 0.0061]
  [N213] NEAR_HIGH240 = (close / ts_max(close, 240))  -> weak (mean |Rank IC| 0.0101 < 0.015); Rank IC [0.0041, 0.0211, 0.0052]
  [N213] NEAR_HIGH240_MINUS_NEAR_HIGH20 = (rank((close / ts_max(close, 240))) - rank((close / ts_max(close, 20))))  -> weak (mean |Rank IC| 0.0131 < 0.015); Rank IC [0.0111, 0.0205, 0.0078]
  [N213] CGO_VWAP120 = log((close / (ts_sum((vwap * volume), 120) / (ts_sum(volume, 120) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0091, 0.0094, -0.0095]
  [N214] NEG_BETA_COV120 = ts_cov(returns, (demean(returns) - returns), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0084, -0.0025, 0.0072]
  [N214] NEG_DOWNBETA_COV120 = ts_cov(returns, max((demean(returns) - returns), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0037, -0.0092, 0.0096]
  [N214] LOW_BETA250_PLUS_LOW_IDIOVOL120 = (rank(ts_cov(returns, (demean(returns) - returns), 250)) + rank(-(ts_std(demean(returns), 120))))  -> weak (mean |Rank IC| 0.0066 < 0.015); Rank IC [0.0006, 0.0007, 0.0186]
  [N215] PRICE_TREND_MINUS_DV_TREND60 = (rank(ts_slope(log(close), 60)) - rank(ts_slope(log(dollar_volume), 60)))  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [0.011, 0.0162, 0.0072]
  [N215] NEG_PRICE_DV_LEVEL_CORR120 = -(ts_corr(log(close), log(dollar_volume), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0106, 0.017, -0.0094]
  [N215] NEG_RET_DV5CHG_CORR60 = -(ts_corr(returns, delta(log(dollar_volume), 5), 60))  -> weak (mean |Rank IC| 0.0048 < 0.015); Rank IC [0.0051, 0.0087, 0.0005]
  [N216] SEASONAL_RET_1Y20 = delay(ts_sum(returns, 20), 228)  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC [0.0117, 0.0173, 0.0113]
  [N216] SEASONAL_IDIO_1Y20 = delay(ts_sum(demean(returns), 20), 228)  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.0137, 0.0189, 0.0103]
  [N216] QTR_CYCLE_RET10 = (((delay(ts_sum(returns, 10), 55) + delay(ts_sum(returns, 10), 115)) + delay(ts_sum(returns, 10), 175)) + delay(ts_sum(returns, 10), 235))  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [0.0035, 0.0168, 0.0127]
  [N217] DEPTH_MINUS_RISK120 = (rank(ts_mean(dollar_volume, 120)) - rank(ts_std(returns, 120)))  -> short_only (top-quintile excess {'v2019': -0.17, 'v2020': -2.98, 'v2021': -1.8} bp/day: no long-side signal); Rank IC [0.0168, 0.0122, 0.0182]; long bp [-0.17, -2.98, -1.8]; turnover 0.001
  [N217] NEG_VOL_ABSRET_CORR20 = -(ts_corr(volume, abs(returns), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0051, 0.0067, 0.0023]
  [N217] DVMED_MINUS_MAX_IDIO_MOVE60 = (rank(ts_median(dollar_volume, 60)) - rank(ts_max(abs(demean(returns)), 60)))  -> short_only (top-quintile excess {'v2019': -0.54, 'v2020': -2.28, 'v2021': -3.58} bp/day: no long-side signal); Rank IC [0.0245, 0.0219, 0.0101]; long bp [-0.54, -2.28, -3.58]; turnover 0.011
  [N218] DV20CHG_COMMON120_PLUS_VOLCOMMON250 = (rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(ts_corr(log(volume), (log(volume) - demean(log(volume))), 250)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0008, -0.0121, 0.0116]
  [N218] VOL5CHG_COMMON120_PLUS_LOW_BETA = (rank(ts_corr(pct_change(volume, 5), (pct_change(volume, 5) - demean(pct_change(volume, 5))), 120)) + rank(ts_cov(returns, (demean(returns) - returns), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0025, -0.0038, 0.0127]
  [N218] DV20CHG_COMMON120_PLUS_TREND_R2 = (rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(delay(ts_rsquare(log(close), 100), 20)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0165, -0.0014, 0.0029]
  [N219] Q40_IDIO_MOM150_LAG40_MINUS_Q60_20 = (rank(delay(ts_quantile(demean(returns), 150, 0.4), 40)) - rank(ts_quantile(demean(returns), 20, 0.6)))  -> short_only (top-quintile excess {'v2019': -0.03, 'v2020': -1.87, 'v2021': 1.56} bp/day: no long-side signal); Rank IC [0.0249, 0.02, 0.0312]; long bp [-0.03, -1.87, 1.56]; turnover 0.053
  [N219] TRIM12_IDIO_MOM200_LAG50_MINUS_TRIM30 = (rank(delay(ts_mean(clip(demean(returns), -0.012, 0.012), 200), 50)) - rank(ts_mean(clip(demean(returns), -0.012, 0.012), 30)))  -> correlated (rank correlation 0.75 with TRIM_IDIO_MOM150_MINUS_TRIM20); Rank IC [0.0332, 0.0256, 0.0127]; long bp [3.28, 3.75, 1.78]; turnover 0.034
  [N219] Q50_IDIO_ACCEL_LAG60_VS_LAG150 = (rank(delay(ts_quantile(demean(returns), 90, 0.5), 60)) - rank(delay(ts_quantile(demean(returns), 60, 0.5), 150)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0022, 0.0104, 0.0088]
  [N220] Q50_IDIO_MOM120_LAG40_MINUS_DVSTD20 = (rank(delay(ts_quantile(demean(returns), 120, 0.5), 40)) - rank(ts_std(log(dollar_volume), 20)))  -> correlated (rank correlation 0.77 with Q50_IDIO_MOM90_PLUS_DVRANGE20); Rank IC [0.0293, 0.0362, 0.014]; long bp [4.86, 9.09, -1.95]; turnover 0.027
  [N220] TRIM8_IDIO_MOM180_LAG60_PLUS_DVFLOOR = (rank(delay(ts_mean(clip(demean(returns), -0.008, 0.008), 180), 60)) + rank((ts_min(dollar_volume, 10) / ts_mean(dollar_volume, 60))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0105, 0.0218, -0.0043]
  [N220] Q40_IDIO_MOM100_LAG40_MINUS_DV5CHG_STD = (rank(delay(ts_quantile(demean(returns), 100, 0.4), 40)) - rank(ts_std(pct_change(dollar_volume, 5), 60)))  -> crowded (family IDIO_MEDIAN_MOM120 already has 4 members (corr 0.53 with CLIPPED_IDIO_MOM90_MINUS_DVCHG_S)); Rank IC [0.0233, 0.0342, 0.0237]; long bp [-0.07, 5.04, 0.1]; turnover 0.016

== Your task (round 23) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N210: When a stock's monthly changes in trading value track market-wide liquidity changes, its idiosyncratic winners are being bought through broa | factors: ['(rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(delay(ts_quantile(demean(returns), 60, 0.5), 20)))', '(rank(ts_corr(pct_change(volume, 20), (pct_change(volume, 20) - demean(pct_change(volume, 20))), 120)) + rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 120), 40)))', '((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(abs(demean(pct_change(dollar_volume, 20))))) + rank(delay(ts_quantile(demean(returns), 90, 0.5), 30)))']
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x crossover N210 x N22: [When a stock's monthly changes in trading value track market-wide liquidity changes, its i] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
   - 1 x crossover N138 x N22: [Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is m] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
   - 1 x crossover N138 x N118: [Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is m] x [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l]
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
