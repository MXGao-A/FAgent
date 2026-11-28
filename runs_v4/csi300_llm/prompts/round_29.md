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

== Library: 69 factors in 31 families (family size, representative, stats) ==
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
  [4 FULL] Q50_IDIO_MOM120_LAG60_MINUS_Q50_ = ((rank(delay(ts_quantile(demean(returns), 120, 0.5), 60)) - rank(ts_quantile(demean(returns), 10, 0.5))) + rank(ts_corr(log(dollar_volume), (log(dollar_volume) - demean(log(dollar_volume))), 60))) | Rank IC [0.0256, 0.0177, 0.0201] | long bp [0.87, -1.05, 1.79] | turnover 0.071
        also: Q50_IDIO_MOM120_LAG90_PULLBACK_D, TRIM15_IDIO100_LAG50_PULLBACK_LE, Q60_IDIO60_LAG60_MINUS_TRIM5_DVM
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
  [1] DV20CHG_COMMON_DVSTAB_SEASONAL = ((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(ts_std(log(dollar_volume), 20))) + rank(delay(ts_sum(demean(returns), 20), 228))) | Rank IC [0.0251, 0.0249, 0.013] | long bp [4.12, 3.68, -1.53] | turnover 0.04
  [1] RS_RANK_MEAN120_MINUS_STD = (rank(delay(ts_mean(rank(ts_sum(returns, 20)), 100), 20)) - rank(ts_std(rank(ts_sum(returns, 20)), 120))) | Rank IC [0.0152, 0.0253, 0.0214] | long bp [0.37, 4.14, -2.84] | turnover 0.001
  [1] SEASONAL_IDIO_PLUS_LAG_Q50_PULLB = ((rank(delay(ts_sum(demean(returns), 20), 228)) + rank(delay(ts_quantile(demean(returns), 120, 0.5), 80))) - rank(ts_quantile(demean(returns), 5, 0.5))) | Rank IC [0.0288, 0.0352, 0.0201] | long bp [3.34, 6.6, 3.66] | turnover 0.14
  [1] NEG_IDIOVOL10_ZSCORE200 = -(ts_zscore(ts_std(demean(returns), 10), 200)) | Rank IC [0.0286, 0.0112, 0.014] | long bp [1.31, -1.2, 0.73] | turnover 0.087

== Hypothesis tree (most recent 40 nodes) ==
  N241 (explore, parent R, round 25): Price impact (Amihud illiquidity) dynamics: stocks whose price impact per unit of trading value is falling relative to t | tried 3, accepted 0, best |IC| 0.0130
      notes: Amihud level and improvement were consistently negative but weak (0.0115-0.0130) and the idio ts_rank form flipped; price-impact dynamics are under the bar alone.
  N242 (explore, parent R, round 25): Intraday noise versus information: when a stock's daily ranges are wide relative to its close-to-close volatility, intra | tried 3, accepted 0, best |IC| 0.0064
      notes: Range-to-close-vol ratios and range/abs-return correlation all flipped sign; intraday noise versus information carries no stable signal.
  N243 (explore, parent R, round 25): Liquidity persistence: stocks whose trading value is highly autocorrelated have a stable, habitual investor base (instit | tried 3, accepted 0, best |IC| 0.0159
      notes: DV autocorrelation was strong in 2019-2020 (-0.021/-0.029) but flipped in 2021; rank and change forms were near zero; liquidity persistence is unstable.
  N244 (explore, parent R, round 25): Risk stability (vol-of-vol): stocks whose volatility itself is stable are easier to hold for risk-budgeted institutions, | tried 3, accepted 0, best |IC| 0.0143
      notes: Vol-of-vol and vol-spike ratios flipped in 2021; idio-vol rank std kept sign but was weak (0.0143); risk stability is just under the bar.
  N245 (mutate, parent N210, round 25): Instead of liquidity commonality, the trend in a stock's relative risk matters: stocks whose cross-sectional intraday-ra | tried 3, accepted 0, best |IC| 0.0151
      notes: Range-rank slope/drop kept sign but were weak (0.013-0.014) with a near-zero 2020, and the 10/120 drop was short-only; relative-risk trend only flags losers.
  N246 (mutate, parent N138, round 25): Instead of lagged idiosyncratic momentum, the distribution shape of trading activity matters: stocks whose trading value | tried 3, accepted 0, best |IC| 0.0119
      notes: DV skew, relative-volume skew and DV tail asymmetry were strong in 2020 but flipped in 2021; trading-activity distribution shape is unstable.
  N247 (mutate, parent N118, round 25): Instead of liquidity smoothness, low price impact accumulation matters: when heavy trading value coincides with narrow d | tried 3, accepted 0, best |IC| 0.0142
      notes: DV-minus-range rank mean was consistent but weak (0.0142); rank correlation and heavy-narrow day frequency flipped; low-impact accumulation is under the bar.
  N248 (crossover, parent N210, round 25): Stocks whose weekly trading-value changes co-move with market liquidity are held by broad institutional money, and their | tried 3, accepted 0, best |IC| 0.0221
      notes: DV5-change commonality plus lagged Q40 idio momentum was strong (0.022/0.018/0.027) but crowded in the Q50_IDIO_MOM120_LAG60 family; the trimmed lag-80 and Q10-tail versions were weak.
  N249 (crossover, parent N210, round 25): Stocks whose monthly trading-value changes track market liquidity and whose short-window liquidity is evenly distributed | tried 3, accepted 0, best |IC| 0.0140
      notes: DV20-change commonality with DV evenness (median/max, IQR, min/median) legs was weak or flipped; without an idio momentum leg commonality does not work.
  N250 (crossover, parent N138, round 25): Jump-robust idiosyncratic gains from a lagged window are most reliable when they were earned on low-attention days and t | tried 3, accepted 0, best |IC| 0.0279
      notes: Low-attention lagged idio momentum reached 0.021-0.032 with positive long bp, but crowded into the Q50_IDIO_MOM120_LAG60 and ROC20 families; the IQR-narrowness leg made it short-only.
  N251 (explore, parent R, round 26): Lottery demand (MAX effect): stocks with extreme recent idiosyncratic up-days attract retail lottery buyers and become o | tried 3, accepted 0, best |IC| 0.0164
      notes: MAX-effect idio max/std and Q95-Q50 spread kept sign (0.015-0.020) but were short-only; big-up frequency was weak (0.0116); lottery demand only flags losers.
  N252 (explore, parent R, round 26): Slow attention drift: a stock whose cross-sectional share of trading value has been rising for months is becoming crowde | tried 3, accepted 0, best |IC| 0.0038
      notes: Long-window DV-rank drift, slope and long-minus-mid all flipped sign with |IC| < 0.01; slow attention drift is a dead end.
  N253 (explore, parent R, round 26): Post-jump drift: after a large idiosyncratic price jump (news shock), prices under-react, so the sum of recent jump retu | tried 3, accepted 0, best |IC| 0.0107
      notes: Idio jump-return sums and net jump signs were consistently negative but weak (<= 0.0118) and the delayed form flipped; post-jump drift is not priced.
  N254 (explore, parent R, round 26): Drawdown resilience: stocks that never suffered deep drawdowns from their recent highs are held by patient investors and | tried 3, accepted 0, best |IC| 0.0202
      notes: Worst 60d drawdown was just under the bar (0.0144); drawdown-depth combos reached 0.016-0.028 IC but were short-only; drawdown resilience only flags losers.
  N255 (mutate, parent N210, round 26): Instead of liquidity commonality, accumulation versus distribution matters: when most of a stock's trading value over mo | tried 3, accepted 0, best |IC| 0.0059
      notes: Up-day DV share and up-minus-down relative volume flipped sign; the lagged share was weak (0.0056); accumulation/distribution split is a dead end.
  N256 (mutate, parent N138, round 26): Instead of lagged idiosyncratic momentum, asymmetric price impact matters: stocks whose down moves need much more tradin | tried 3, accepted 0, best |IC| 0.0091
      notes: Up/down Amihud asymmetry, down-day DV per move and impact rank asymmetry all flipped; asymmetric price impact carries no stable signal.
  N257 (mutate, parent N118, round 26): Instead of liquidity smoothness, information discreteness matters (frog in the pan): idiosyncratic gains earned through  | tried 3, accepted 0, best |IC| 0.0224
      notes: Lagged idio up-day fraction was strong (0.022/0.034/0.011) but 0.86 correlated with IDIO_MEDIAN_MOM120; continuity-minus-max-share crowded that family; frog-in-the-pan is absorbed by median idio momentum.
  N258 (crossover, parent N118, round 26): Far-lagged robust idiosyncratic winners keep drifting when their very recent trading value is evenly spread and their cu | tried 3, accepted 0, best |IC| 0.0226
      notes: Far-lagged (90-120) idio momentum with DV evenness legs was short-only, weak or flipped; very long lags plus DV evenness do not pick winners.
  N259 (crossover, parent N138, round 26): Robust idiosyncratic winners from a far-lagged window that recently paused resume their drift when the pause happened on | tried 3, accepted 1, best |IC| 0.0280
      notes: One accepted: seasonal idio leg plus lag-80 Q50 idio momentum minus 5d Q50 pullback (0.029/0.035/0.020, long bp positive all years); the lag-110 Q05 version was short-only and trimmed lag-120 DV min/max5 correlated 0.72.
  N260 (crossover, parent N210, round 26): Stocks whose 10-day trading-value changes track market liquidity and whose recent trading value is evenly spread are ins | tried 3, accepted 0, best |IC| 0.0203
      notes: DV10-change commonality forms correlated 0.84 with DV20CHG_COMMON_DVSTAB_SEASONAL or crowded the DV20CHG family; the volume-change version was weak (0.0057); DV-change commonality is saturated.
  N261 (explore, parent R, round 27): Trend quality: stocks whose log-price path over several months is a smooth, nearly linear uptrend are gaining through st | tried 3, accepted 0, best |IC| 0.0155
      notes: Signed trend R2 was weak (0.010) at 120d and the lag-20/200d version correlated 0.78 with MOM_250_20; trend quality adds nothing beyond long momentum.
  N262 (explore, parent R, round 27): Intraday clientele persistence: in A-shares, intraday (open-to-close) returns reflect institutional trading while overni | tried 3, accepted 0, best |IC| 0.0155
      notes: Intraday-return means flipped sign in raw and rank forms; the 200d median form kept sign (0.014/0.019/0.014) but crowded the IDIO_MEDIAN_MOM120 family; intraday clientele is absorbed by idio momentum.
  N263 (explore, parent R, round 27): Breakout confirmation: new highs reached on strong volume reflect genuine demand and continue, while stocks that set new | tried 3, accepted 0, best |IC| 0.0122
      notes: Breakout relative volume flipped, new-high minus new-low frequency was weak (0.012, only 2020 strong), breakout body was a ROC0 copy; breakout confirmation is a dead end.
  N264 (explore, parent R, round 27): Overnight risk share: stocks whose risk is concentrated in overnight gaps are driven by discrete news and retail order i | tried 3, accepted 0, best |IC| 0.0055
      notes: Overnight risk share and intraday-minus-overnight vol were near zero or flipped (|IC| <= 0.0055); overnight risk concentration carries no signal.
  N265 (mutate, parent N210, round 27): Instead of liquidity commonality, volatility commonality matters: stocks whose own volatility moves with market-wide vol | tried 3, accepted 0, best |IC| 0.0056
      notes: Range commonality was a RANGE copy, abs-return and vol5 commonality flipped sign; volatility commonality does not work, unlike liquidity commonality.
  N266 (mutate, parent N138, round 27): Instead of lagged idiosyncratic momentum, down-market resilience matters: stocks that hold up relative to peers on days  | tried 3, accepted 0, best |IC| 0.0094
      notes: Down-market idio returns and down-minus-up asymmetry flipped; the lagged rank form kept sign but was weak (0.0094); down-market resilience is not priced.
  N267 (mutate, parent N118, round 27): Instead of liquidity smoothness, opening strength matters: stocks that habitually open high relative to the previous day | tried 3, accepted 0, best |IC| 0.0149
      notes: Opening strength vs prior VWAP kept sign but was weak (0.013-0.0149, near zero in 2021) and the prior-range form flipped; opening strength is just under the bar.
  N268 (crossover, parent N128, round 27): Jump-robust idiosyncratic gains built without attention spikes persist most for stocks whose relative trading activity m | tried 3, accepted 0, best |IC| 0.0260
      notes: Q50 lag-30 pullback plus relvol commonality was strong (0.030/0.024/0.024) but correlated 0.86 with the Q50_IDIO_MOM120_LAG60 family; the Q40 form was short-only and the 3-leg form too complex.
  N269 (crossover, parent N118, round 27): Robust idiosyncratic winners keep drifting when their recent liquidity is stable and predictable, because stable liquidi | tried 3, accepted 0, best |IC| 0.0297
      notes: Robust idio momentum with DV smoothness legs was strong (0.023-0.040) with positive long bp but every version crowded the full Q50_IDIO_MOM120_LAG60 or IDIO_MEDIAN_MOM120 families.
  N270 (crossover, parent N138, round 27): Far-lagged robust idiosyncratic winners that recently pulled back resume their drift when their intraday price behaviour | tried 3, accepted 0, best |IC| 0.0298
      notes: Lagged idio momentum minus pullback plus intraday/high-gap commonality reached 0.031-0.041 IC with positive long bp but crowded ROC5 or Q50 families or correlated 0.73; the momentum-pullback core is saturated.
  N271 (explore, parent R, round 28): Capital gains overhang: when the current price is well above the volume-weighted average cost basis of recent holders, t | tried 3, accepted 0, best |IC| 0.0167
  N272 (explore, parent R, round 28): Price-extreme recency: stocks whose yearly low lies far in the past and whose high is recent are in an established recov | tried 3, accepted 0, best |IC| 0.0111
  N273 (explore, parent R, round 28): Attention-driven volume: when trading value reacts strongly to a stock's idiosyncratic price moves, its price is set by  | tried 3, accepted 0, best |IC| 0.0138
  N274 (explore, parent R, round 28): Tug of war (Lou-Polk-Skouras): when overnight and intraday returns are strongly negatively correlated, retail overnight  | tried 3, accepted 0, best |IC| 0.0000
  N275 (mutate, parent N210, round 28): Instead of liquidity commonality, the volatility term structure matters: stocks whose recent volatility is low relative  | tried 3, accepted 1, best |IC| 0.0179
  N276 (mutate, parent N118, round 28): Instead of liquidity smoothness, the serial dependence of returns matters: stocks whose idiosyncratic returns mean-rever | tried 3, accepted 0, best |IC| 0.0057
  N277 (mutate, parent N138, round 28): Instead of lagged idiosyncratic momentum, intraday excursion asymmetry matters: stocks whose daily highs reach further a | tried 3, accepted 0, best |IC| 0.0224
  N278 (crossover, parent N210, round 28): Stocks whose quarterly or weekly trading-value changes co-move with market liquidity are held by broad institutional mon | tried 3, accepted 0, best |IC| 0.0240
  N279 (crossover, parent N138, round 28): Robust, lagged idiosyncratic winners keep drifting when their weekly volume changes co-move with market-wide volume, bec | tried 3, accepted 0, best |IC| 0.0269
  N280 (crossover, parent N128, round 28): Jump-robust idiosyncratic gains built without attention spikes persist most for stocks whose liquidity is stable and pre | tried 3, accepted 0, best |IC| 0.0241

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((high - low) / close)
  ((high - low) / vwap)
  (demean(returns) > 0)
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(volume, 60) + 1)
  clip(demean(returns), -0.01, 0.01)
  clip(demean(returns), -0.015, 0.015)
  delta(log(dollar_volume), 1)
  log((close / open))
  log((high / low))
  log((volume + 1))
  ts_std(demean(returns), 120)
  ts_sum(demean(returns), 20)

== Ledger: 840 candidates: unstable 294, weak 266, crowded 61, correlated 56, accepted 49, short_only 48, unoriginal 38, too_complex 17, invalid 5, empty 3, overused 3 ==

== Previous round (28) ==
  [N271] CGO_VWAP120_LAG10 = delay(((close - (ts_sum((vwap * volume), 120) / ts_sum(volume, 120))) / close), 10)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0012, 0.02, -0.0019]
  [N271] REFPRICE_LONG_MINUS_SHORT = (((ts_sum((vwap * volume), 250) / ts_sum(volume, 250)) - (ts_sum((vwap * volume), 60) / ts_sum(volume, 60))) / close)  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [-0.0089, -0.0273, -0.0062]
  [N271] CGO250_NET_ROC20 = (rank(((close - (ts_sum((vwap * volume), 250) / ts_sum(volume, 250))) / close)) - rank(pct_change(close, 20)))  -> crowded (family ROC20 already has 4 members (corr 0.68 with TRIM_IDIO_MOM150_MINUS_TRIM20)); Rank IC [0.0193, 0.0244, 0.0063]; long bp [1.31, 5.87, -4.76]; turnover 0.045
  [N272] LOW_AGE_MINUS_HIGH_AGE250 = (ts_argmin(close, 250) - ts_argmax(close, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0106, -0.0235, 0.0009]
  [N272] RANK_LOWAGE250_MINUS_HIGHAGE60 = (rank(ts_argmin(low, 250)) - rank(ts_argmax(high, 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0064, -0.0085, 0.0094]
  [N272] NEG_SMOOTH_HIGH_AGE60 = -(ts_mean(ts_argmax(close, 60), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0014, -0.0078, 0.0081]
  [N273] NEG_IDIOMOVE_DV_CORR120 = -(ts_corr(abs(demean(returns)), log(dollar_volume), 120))  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC [0.0026, 0.0108, 0.0115]
  [N273] NEG_IDIOMOVE_DV_RANKCORR60 = -(ts_corr(rank(abs(demean(returns))), rank(dollar_volume), 60))  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [0.0156, 0.0194, 0.0037]
  [N273] NEG_IDIOMOVE_DV_FOLLOW120 = -(ts_corr(delay(abs(demean(returns)), 1), log(dollar_volume), 120))  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [0.0094, 0.0202, 0.0118]
  [N274] OVERNIGHT_INTRADAY_CORR120 = ts_corr((log(open) - log(delay(close, 1))), ((close - open) / open), 120)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N274] OVERNIGHT_INTRADAY_RANKCORR60 = ts_corr(rank((log(open) - log(delay(close, 1)))), rank(((close - open) / open)), 60)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N274] IDIO_OVERNIGHT_INTRADAY_COV120 = ts_cov(demean((log(open) - log(delay(close, 1)))), demean(((close - open) / open)), 120)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N275] NEG_VOL20_OVER_VOL250 = -((ts_std(returns, 20) / (ts_std(returns, 250) + 0.001)))  -> weak (mean |Rank IC| 0.0133 < 0.015); Rank IC [0.0153, 0.0092, 0.0154]
  [N275] NEG_IDIOVOL20_OVER_IDIOVOL250 = -((ts_std(demean(returns), 20) / (ts_std(demean(returns), 250) + 0.001)))  -> short_only (top-quintile excess {'v2019': 1.12, 'v2020': -5.66, 'v2021': 1.23} bp/day: no long-side signal); Rank IC [0.024, 0.008, 0.0175]; long bp [1.12, -5.66, 1.23]; turnover 0.032
  [N275] NEG_IDIOVOL10_ZSCORE200 = -(ts_zscore(ts_std(demean(returns), 10), 200))  -> accepted; Rank IC [0.0286, 0.0112, 0.014]; long bp [1.31, -1.2, 0.73]; turnover 0.087
  [N276] NEG_IDIO_AUTOCORR120 = -(ts_corr(demean(returns), delay(demean(returns), 1), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0044, 0.0087, -0.0035]
  [N276] NEG_VARIANCE_RATIO5_120 = -((ts_std(ts_sum(returns, 5), 120) / ((ts_std(returns, 120) * 2.236) + 0.0001)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0062, 0.0127, -0.0019]
  [N276] NEG_IDIO_WEEKLY_AUTOCORR120 = -(ts_corr(ts_sum(demean(returns), 5), delay(ts_sum(demean(returns), 5), 5), 120))  -> weak (mean |Rank IC| 0.0033 < 0.015); Rank IC [0.009, 0.0006, 0.0002]
  [N277] EXCURSION_ASYM60 = ts_mean((((high + low) - (2 * delay(close, 1))) / delay(close, 1)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0052, 0.0074, -0.0073]
  [N277] IDIO_EXCURSION_MEDIAN120_LAG10 = delay(ts_median(demean(((high + low) / delay(close, 1))), 120), 10)  -> crowded (family IDIO_MEDIAN_MOM120 already has 4 members (corr 0.63 with IDIO_MEDIAN_MOM120)); Rank IC [0.0242, 0.0287, 0.0143]; long bp [3.98, 7.64, -0.92]; turnover 0.018
  [N277] OPEN_UP_MINUS_DOWN_EXCURSION60 = ts_mean((rank(((high - open) / open)) - rank(((open - low) / open))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0054, 0.0102, 0.003]
  [N278] DV60CHG_COMMON_PLUS_NONSPIKE_TRIM_IDIO120 = (rank(ts_corr(pct_change(dollar_volume, 60), (pct_change(dollar_volume, 60) - demean(pct_change(dollar_volume, 60))), 120)) + rank(delay(ts_mean(where((volume < (2 * ts_mean(volume, 20))), clip(demean(returns), -0.01, 0.01), 0), 120), 20)))  -> too_complex (size 34 / depth 9)
  [N278] DV5CHG_COMMON240_PLUS_MIDHINGE_IDIO120 = (rank(ts_corr(pct_change(dollar_volume, 5), (pct_change(dollar_volume, 5) - demean(pct_change(dollar_volume, 5))), 240)) + rank(delay((ts_quantile(demean(returns), 120, 0.75) + ts_quantile(demean(returns), 120, 0.25)), 40)))  -> crowded (family DV20CHG_COMMON_MINUS_IDIO_DV20CH already has 4 members (corr 0.70 with VOL20CHG_COMMON120_PLUS_TRIM_IDI)); Rank IC [0.0217, 0.0213, 0.018]; long bp [0.44, -0.19, 0.86]; turnover 0.011
  [N278] DV60CHG_COMMON_TRIM_IDIO150_LOWPEAK = ((rank(ts_corr(pct_change(dollar_volume, 60), (pct_change(dollar_volume, 60) - demean(pct_change(dollar_volume, 60))), 120)) + rank(delay(ts_mean(clip(demean(returns), -0.008, 0.008), 150), 40))) - rank((ts_max(volume, 20) / ts_mean(volume, 120))))  -> crowded (family MOM_250_20 already has 4 members (corr 0.60 with VOLPEAK_AGE_SMOOTH_MOM)); Rank IC [0.0274, 0.0362, 0.0084]; long bp [0.73, 6.12, -3.13]; turnover 0.017
  [N279] Q50_IDIO150_LAG50_PULLBACK10_VOL5CHG_COMMON = ((rank(delay(ts_quantile(demean(returns), 150, 0.5), 50)) - rank(ts_mean(demean(returns), 10))) + rank(ts_corr(pct_change(volume, 5), (pct_change(volume, 5) - demean(pct_change(volume, 5))), 120)))  -> crowded (family Q50_IDIO_MOM120_LAG60_MINUS_Q50_ already has 4 members (corr 0.69 with Q50_IDIO_MOM120_LAG60_MINUS_Q50_)); Rank IC [0.0305, 0.0258, 0.0245]; long bp [1.07, -0.03, 1.44]; turnover 0.054
  [N279] Q60_IDIO120_LAG30_VOL5CHG_COMMON240 = (rank(delay(ts_quantile(demean(returns), 120, 0.6), 30)) + rank(ts_corr(pct_change(volume, 5), (pct_change(volume, 5) - demean(pct_change(volume, 5))), 240)))  -> crowded (family DV20CHG_COMMON_MINUS_IDIO_DV20CH already has 4 members (corr 0.67 with VOL20CHG_COMMON120_PLUS_TRIM_IDI)); Rank IC [0.0282, 0.0258, 0.0116]; long bp [2.4, 0.48, -0.79]; turnover 0.011
  [N279] TRIM_IDIO120_LAG60_PULLBACK20_LOGVOL5_COMMON = ((rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 120), 60)) - rank(ts_quantile(demean(returns), 20, 0.5))) + rank(ts_corr(delta(log(volume), 5), (delta(log(volume), 5) - demean(delta(log(volume), 5))), 120)))  -> crowded (family ROC20 already has 4 members (corr 0.66 with TRIM_IDIO_MOM150_MINUS_TRIM20)); Rank IC [0.0276, 0.0181, 0.0142]; long bp [1.09, -0.16, 1.96]; turnover 0.046
  [N280] NONSPIKE_TRIM_IDIO120_MINUS_DV5CHG_STD120 = (rank(delay(ts_mean(where((volume < (2 * ts_mean(volume, 20))), clip(demean(returns), -0.01, 0.01), 0), 120), 20)) - rank(ts_std(pct_change(dollar_volume, 5), 120)))  -> too_complex (size 26 / depth 9)
  [N280] MIDHINGE_IDIO120_LAG20_PLUS_DVMED_MAX60 = (rank(delay((ts_quantile(demean(returns), 120, 0.75) + ts_quantile(demean(returns), 120, 0.25)), 20)) + rank((ts_median(dollar_volume, 60) / ts_max(dollar_volume, 60))))  -> crowded (family IDIO_MEDIAN_MOM120 already has 4 members (corr 0.62 with CLIPPED_IDIO_MOM90_MINUS_DVCHG_S)); Rank IC [0.0267, 0.038, 0.0075]; long bp [5.82, 14.01, 0.55]; turnover 0.016
  [N280] TRIM_IDIO200_LAG40_MINUS_DVSTD250 = (rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 200), 40)) - rank(ts_std(log(dollar_volume), 250)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0307, 0.0404, 0.0]

== Your task (round 29) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N210: When a stock's monthly changes in trading value track market-wide liquidity changes, its idiosyncratic winners are being bought through broa | factors: ['(rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(delay(ts_quantile(demean(returns), 60, 0.5), 20)))', '(rank(ts_corr(pct_change(volume, 20), (pct_change(volume, 20) - demean(pct_change(volume, 20))), 120)) + rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 120), 40)))', '((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(abs(demean(pct_change(dollar_volume, 20))))) + rank(delay(ts_quantile(demean(returns), 90, 0.5), 30)))']
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x crossover N128 x N27: [Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built wi] x [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he]
   - 1 x crossover N128 x N22: [Firm-specific gains that are robust to jumps (trimmed or inter-quartile) and were built wi] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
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
