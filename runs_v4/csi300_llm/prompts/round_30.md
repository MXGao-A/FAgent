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
      notes: VWAP cost-basis overhang flipped (lag-10, 120d) or was weak (long-minus-short reference 0.0141); the rank form minus ROC20 kept sign but crowded the ROC20 family and was short in 2021; capital gains overhang is mostly momentum.
  N272 (explore, parent R, round 28): Price-extreme recency: stocks whose yearly low lies far in the past and whose high is recent are in an established recov | tried 3, accepted 0, best |IC| 0.0111
      notes: Low-age minus high-age and smoothed high-age all flipped sign with |IC| <= 0.0235 in only one year; price-extreme recency carries no stable signal.
  N273 (explore, parent R, round 28): Attention-driven volume: when trading value reacts strongly to a stock's idiosyncratic price moves, its price is set by  | tried 3, accepted 0, best |IC| 0.0138
      notes: Idio-move/DV correlations kept a consistent sign but were weak (0.008-0.014); attention-driven volume is under the bar.
  N274 (explore, parent R, round 28): Tug of war (Lou-Polk-Skouras): when overnight and intraday returns are strongly negatively correlated, retail overnight  | tried 3, accepted 0, best |IC| 0.0000
      notes: All overnight-vs-intraday correlation forms were rejected as structural copies of ROC0 because they contain the intraday return; tug of war cannot be expressed without that sub-formula.
  N275 (mutate, parent N210, round 28): Instead of liquidity commonality, the volatility term structure matters: stocks whose recent volatility is low relative  | tried 3, accepted 1, best |IC| 0.0179
      notes: One accepted: 200d z-score of 10d idio vol (0.029/0.011/0.014, long bp mostly positive); raw vol20/vol250 ratio was weak and the idio ratio was short-only in 2020.
  N276 (mutate, parent N118, round 28): Instead of liquidity smoothness, the serial dependence of returns matters: stocks whose idiosyncratic returns mean-rever | tried 3, accepted 0, best |IC| 0.0057
      notes: Idio autocorrelation and variance-ratio forms flipped or were near zero (<= 0.0127); serial dependence of returns is a dead end.
  N277 (mutate, parent N138, round 28): Instead of lagged idiosyncratic momentum, intraday excursion asymmetry matters: stocks whose daily highs reach further a | tried 3, accepted 0, best |IC| 0.0224
      notes: Excursion asymmetry flipped; the lagged median idio excursion was strong (0.024/0.029/0.014) but crowded IDIO_MEDIAN_MOM120 since it is mostly the idio return; excursion asymmetry adds nothing new.
  N278 (crossover, parent N210, round 28): Stocks whose quarterly or weekly trading-value changes co-move with market liquidity are held by broad institutional mon | tried 3, accepted 0, best |IC| 0.0240
      notes: DV-change commonality plus trimmed idio momentum was strong (up to 0.036 in 2020) but too deep, crowded the DV20CHG or MOM_250_20 families; the combination is saturated.
  N279 (crossover, parent N138, round 28): Robust, lagged idiosyncratic winners keep drifting when their weekly volume changes co-move with market-wide volume, bec | tried 3, accepted 0, best |IC| 0.0269
      notes: Lagged robust idio momentum plus weekly volume-change commonality reached 0.028-0.031 IC but every version crowded the Q50, DV20CHG or ROC20 families; weekly-volume commonality does not escape them.
  N280 (crossover, parent N128, round 28): Jump-robust idiosyncratic gains built without attention spikes persist most for stocks whose liquidity is stable and pre | tried 3, accepted 0, best |IC| 0.0241
      notes: Non-spike trimmed momentum was too deep; midhinge plus DV median/max was strong in 2019-2020 but crowded IDIO_MEDIAN_MOM120; the 200d trimmed version minus DV std250 had zero 2021 IC.
  N281 (explore, parent R, round 29): Short-term idiosyncratic losses that happen on quiet, below-normal volume are liquidity-driven price pressure rather tha | tried 3, accepted 0, best |IC| 0.0208
  N282 (explore, parent R, round 29): Stocks whose idiosyncratic return distribution is negatively skewed (downside tails heavier than upside) are shunned by  | tried 3, accepted 0, best |IC| 0.0124
  N283 (explore, parent R, round 29): Stocks whose daily cross-sectional return rank is erratic (jumping between top and bottom) are dominated by speculative  | tried 3, accepted 0, best |IC| 0.0170
  N284 (explore, parent R, round 29): Long lower shadows that recur over months show buyers repeatedly defending intraday lows, a sign of hidden demand that l | tried 3, accepted 0, best |IC| 0.0056
  N285 (mutate, parent N210, round 29): Instead of liquidity commonality, where the close lands within the daily range, weighted by volume (money flow), matters | tried 3, accepted 0, best |IC| 0.0140
  N286 (mutate, parent N138, round 29): Instead of lagged idiosyncratic momentum, anchoring to the 52-week high matters: investors under-react to news when the  | tried 3, accepted 0, best |IC| 0.0122
  N287 (mutate, parent N118, round 29): Instead of liquidity smoothness, the reaction on record-range days matters: idiosyncratic moves made on a stock's widest | tried 3, accepted 0, best |IC| 0.0147
  N288 (crossover, parent N128, round 29): Jump-robust idiosyncratic gains built on quiet days persist most for stocks whose volume level moves with market-wide vo | tried 3, accepted 0, best |IC| 0.0224
  N289 (crossover, parent N128, round 29): Jump-robust idiosyncratic gains persist when the stock's trading value is stable and free of recent spikes, since stable | tried 3, accepted 0, best |IC| 0.0247
  N290 (crossover, parent N118, round 29): Robust idiosyncratic momentum persists for stocks whose recent liquidity is smooth and whose gains were not built on vol | tried 3, accepted 0, best |IC| 0.0289

== Over-used sub-formulas (rejected) ==
  ((close - open) / open)
  ((high - low) / close)
  (demean(returns) > 0)
  (open / delay(close, 1))
  (returns - demean(returns))
  (ts_mean(volume, 60) + 1)
  clip(demean(returns), -0.01, 0.01)
  clip(demean(returns), -0.015, 0.015)
  clip(demean(returns), -0.02, 0.02)
  delta(log(dollar_volume), 1)
  log((close / open))
  log((high / low))
  log((volume + 1))
  ts_std(demean(returns), 120)
  ts_sum(demean(returns), 20)

== Ledger: 870 candidates: unstable 301, weak 277, crowded 64, correlated 63, accepted 49, short_only 49, unoriginal 38, too_complex 17, invalid 6, empty 3, overused 3 ==

== Previous round (29) ==
  [N281] LOWVOL_IDIO_REV5 = -(ts_sum(where((volume < ts_mean(volume, 20)), demean(returns), 0), 5))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [0.0107, 0.012, 0.011]
  [N281] IDIO_RET5_PER_ATTENTION = -((ts_mean(demean(returns), 5) / (ts_mean(volume, 5) / ts_mean(volume, 60))))  -> correlated (rank correlation -0.97 with ROC5); Rank IC [0.0193, 0.0192, 0.024]; long bp [0.71, 0.85, 0.91]; turnover 0.252
  [N281] LOWVOL_MEDIAN_IDIO_REV10 = -(ts_sum(where((volume < ts_median(volume, 60)), demean(returns), 0), 10))  -> weak (mean |Rank IC| 0.0074 < 0.015); Rank IC [0.0071, 0.0048, 0.0103]
  [N282] NEG_IDIO_SKEW120 = -(ts_skew(demean(returns), 120))  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [0.0135, 0.0143, 0.0034]
  [N282] DOWN_MINUS_UP_IDIO_SEMIDEV60 = (ts_std(min(demean(returns), 0), 60) - ts_std(max(demean(returns), 0), 60))  -> weak (mean |Rank IC| 0.0124 < 0.015); Rank IC [0.0175, 0.0055, 0.0143]
  [N282] NEG_IDIO_TAIL_ASYM120 = -((ts_quantile(demean(returns), 120, 0.9) + ts_quantile(demean(returns), 120, 0.1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0136, -0.0047, 0.0103]
  [N283] NEG_RETRANK_STD60 = -(ts_std(rank(returns), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0125, -0.0, 0.0234]
  [N283] NEG_RETRANK_EXTREMITY120 = -(ts_mean(abs((rank(returns) - 0.5)), 120))  -> correlated (rank correlation 0.72 with IDIO_MEDIAN_MOM120); Rank IC [0.0064, 0.0302, 0.0103]; long bp [2.66, 10.6, -4.25]; turnover 0.014
  [N283] RETRANK_MEAN_MINUS_STD60 = (rank(delay(ts_mean(rank(returns), 60), 5)) - rank(ts_std(rank(returns), 60)))  -> short_only (top-quintile excess {'v2019': -3.69, 'v2020': -3.58, 'v2021': -0.32} bp/day: no long-side signal); Rank IC [0.0115, 0.0187, 0.0208]; long bp [-3.69, -3.58, -0.32]; turnover 0.017
  [N284] LOWSHADOW_SUPPORT60 = ts_mean(((min(open, close) - low) / ((high - low) + 0.001)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0082, 0.0108, -0.0023]
  [N284] LOW_MINUS_UP_SHADOW120 = ts_mean((((min(open, close) - low) - (high - max(open, close))) / ((high - low) + 0.001)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0007, 0.0001, -0.0078]
  [N284] LOWSHADOW_RANK_MEAN60_LAG5 = delay(ts_mean(rank(((min(open, close) - low) / close)), 60), 5)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.005, 0.0072, -0.0191]
  [N285] CMF60 = (ts_sum(((((close - low) - (high - close)) / ((high - low) + 0.001)) * volume), 60) / ts_sum(volume, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0163, 0.0051, -0.0138]
  [N285] CLV_MEDIAN120 = ts_median(((close - low) / ((high - low) + 0.001)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0024, 0.0161, -0.0082]
  [N285] CLV_SHORT_MINUS_LONG = (rank(ts_mean(((close - low) / ((high - low) + 0.001)), 120)) - rank(ts_mean(((close - low) / ((high - low) + 0.001)), 10)))  -> weak (mean |Rank IC| 0.0140 < 0.015); Rank IC [0.0078, 0.024, 0.0102]
  [N286] HIGH250_PROX_NET_MOM120 = (rank((close / ts_max(high, 250))) - rank(pct_change(close, 120)))  -> weak (mean |Rank IC| 0.0082 < 0.015); Rank IC [0.0121, 0.0037, 0.0087]
  [N286] NEG_LOG_HIGH250_OVER_HIGH20 = -(log((ts_max(close, 250) / ts_max(close, 20))))  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [0.0083, 0.0236, 0.0046]
  [N286] HIGH250_PROX_MINUS_VOL60 = (rank(ts_mean((close / ts_max(high, 250)), 20)) - rank(ts_std(returns, 60)))  -> invalid (look-back 270 > 252 days)
  [N287] NEG_RANGERECORD_IDIO_RET120 = -(ts_sum(where(((high - low) >= ts_max((high - low), 20)), demean(returns), 0), 120))  -> weak (mean |Rank IC| 0.0116 < 0.015); Rank IC [0.018, 0.0092, 0.0075]
  [N287] RANGERECORD_CLV60 = ts_mean(where(((high - low) >= ts_max((high - low), 20)), ((close - low) / ((high - low) + 0.001)), 0.5), 60)  -> weak (mean |Rank IC| 0.0049 < 0.015); Rank IC [-0.0016, -0.002, -0.0112]
  [N287] NEG_RANGESPIKE_IDIO_RET120 = -(ts_mean(where(((high - low) > (2 * ts_mean((high - low), 60))), demean(returns), 0), 120))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [0.0168, 0.015, 0.0123]
  [N288] Q50_IDIO100_LAG30_LOGVOL_COMMON60 = (rank(delay(ts_quantile(demean(returns), 100, 0.5), 30)) + rank(ts_corr(log(volume), (log(volume) - demean(log(volume))), 60)))  -> correlated (rank correlation 0.74 with Q60_IDIO_MOM150_LAG40_PLUS_VOLCO); Rank IC [0.0234, 0.0238, 0.02]; long bp [1.82, 1.63, -0.73]; turnover 0.017
  [N288] QUIET_IDIO120_LAG20_VOL10CHG_COMMON = (rank(delay(ts_mean(where((volume < ts_median(volume, 60)), demean(returns), 0), 120), 20)) + rank(ts_corr(pct_change(volume, 10), (pct_change(volume, 10) - demean(pct_change(volume, 10))), 120)))  -> weak (mean |Rank IC| 0.0137 < 0.015); Rank IC [0.017, 0.0123, 0.0119]
  [N288] MIDHINGE70_IDIO120_LAG40_VOL60CHG_COMMON = (rank(delay((ts_quantile(demean(returns), 120, 0.7) + ts_quantile(demean(returns), 120, 0.3)), 40)) + rank(ts_corr(pct_change(volume, 60), (pct_change(volume, 60) - demean(pct_change(volume, 60))), 120)))  -> correlated (rank correlation 0.74 with VOL20CHG_COMMON120_PLUS_TRIM_IDI); Rank IC [0.0199, 0.0228, 0.0071]; long bp [2.56, 1.31, -2.58]; turnover 0.012
  [N289] Q50_IDIO120_LAG40_MINUS_DV5CHG_STD60 = (rank(delay(ts_quantile(demean(returns), 120, 0.5), 40)) - rank(ts_std(pct_change(dollar_volume, 5), 60)))  -> crowded (family IDIO_MEDIAN_MOM120 already has 4 members (corr 0.61 with IDIO_MEDIAN_MOM120)); Rank IC [0.0261, 0.0328, 0.0153]; long bp [2.29, 7.72, -1.09]; turnover 0.014
  [N289] TRIM12_IDIO100_LAG30_PLUS_DVMIN_MED60 = (rank(delay(ts_mean(clip(demean(returns), -0.012, 0.012), 100), 30)) + rank((ts_min(dollar_volume, 60) / ts_median(dollar_volume, 60))))  -> crowded (family IDIO_MEDIAN_MOM120 already has 4 members (corr 0.56 with IDIO_MEDIAN_MOM120)); Rank IC [0.0265, 0.0276, 0.0169]; long bp [2.17, 6.43, 2.54]; turnover 0.021
  [N289] Q55_IDIO150_LAG30_MINUS_DVPEAK60_250 = (rank(delay(ts_quantile(demean(returns), 150, 0.55), 30)) - rank((ts_max(dollar_volume, 60) / ts_mean(dollar_volume, 250))))  -> crowded (family DVOL_STABILITY60 already has 4 members (corr 0.56 with DVOL_STABILITY60)); Rank IC [0.0293, 0.0345, 0.0081]; long bp [5.35, 6.06, 0.4]; turnover 0.018
  [N290] CLIP2_IDIO120_LAG20_MINUS_VOLPEAK20_120 = (rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 120), 20)) - rank((ts_max(volume, 20) / ts_median(volume, 120))))  -> correlated (rank correlation 0.78 with VOLPEAK_AGE_SMOOTH_MOM); Rank IC [0.0288, 0.0388, 0.019]; long bp [2.45, 12.04, -2.18]; turnover 0.024
  [N290] MIDHINGE65_IDIO120_LAG15_PLUS_DVMED_MAX20 = (rank(delay((ts_quantile(demean(returns), 120, 0.65) + ts_quantile(demean(returns), 120, 0.35)), 15)) + rank((ts_median(dollar_volume, 20) / ts_max(dollar_volume, 20))))  -> correlated (rank correlation 0.78 with Q50_IDIO_MOM90_PLUS_DVRANGE20); Rank IC [0.0255, 0.0372, 0.0095]; long bp [4.45, 13.08, -4.11]; turnover 0.04
  [N290] Q50_IDIO80_LAG10_MINUS_ABS_DVCHG20 = (rank(delay(ts_quantile(demean(returns), 80, 0.5), 10)) - rank(ts_mean(abs(pct_change(dollar_volume, 1)), 20)))  -> correlated (rank correlation 0.77 with Q50_IDIO_MOM90_PLUS_DVRANGE20); Rank IC [0.0216, 0.0202, 0.0148]; long bp [1.03, 4.61, -3.05]; turnover 0.038

== Your task (round 30) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N210: When a stock's monthly changes in trading value track market-wide liquidity changes, its idiosyncratic winners are being bought through broa | factors: ['(rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) + rank(delay(ts_quantile(demean(returns), 60, 0.5), 20)))', '(rank(ts_corr(pct_change(volume, 20), (pct_change(volume, 20) - demean(pct_change(volume, 20))), 120)) + rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 120), 40)))', '((rank(ts_corr(pct_change(dollar_volume, 20), (pct_change(dollar_volume, 20) - demean(pct_change(dollar_volume, 20))), 120)) - rank(abs(demean(pct_change(dollar_volume, 20))))) + rank(delay(ts_quantile(demean(returns), 90, 0.5), 30)))']
   - 1 x mutate N138: Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is most reliable when the stock has recently pulled ba | factors: ['(rank(delay(ts_mean(clip(demean(returns), -0.01, 0.01), 150), 30)) - rank(ts_mean(clip(demean(returns), -0.01, 0.01), 20)))', '(rank(delay(ts_quantile(demean(returns), 200, 0.5), 40)) - rank(ts_quantile(demean(returns), 40, 0.5)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.75), 20)) - rank(ts_std(demean(returns), 120)))']
   - 1 x mutate N118: Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose liquidity is currently smooth over short windows, b | factors: ['(rank(delay(ts_quantile(demean(returns), 90, 0.5), 10)) + rank((ts_min(dollar_volume, 20) / ts_max(dollar_volume, 20))))', '(rank(delay(ts_mean(clip(demean(returns), -0.02, 0.02), 90), 10)) - rank(ts_std(pct_change(dollar_volume, 1), 60)))', '(rank(delay(ts_quantile(demean(returns), 120, 0.6), 20)) - rank((ts_max(dollar_volume, 20) / ts_median(dollar_volume, 120))))']
   - 1 x crossover N210 x N138: [When a stock's monthly changes in trading value track market-wide liquidity changes, its i] x [Robust (trimmed or quantile) idiosyncratic momentum earned over a long, lagged window is m]
   - 1 x crossover N118 x N27: [Robust idiosyncratic momentum (median or clipped returns) persists most for stocks whose l] x [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he]
   - 1 x crossover N210 x N22: [When a stock's monthly changes in trading value track market-wide liquidity changes, its i] x [Stable, predictable liquidity attracts institutional holders, while erratic trading activi]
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
