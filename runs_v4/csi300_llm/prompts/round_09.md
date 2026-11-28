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

== Library: 40 factors in 19 families (family size, representative, stats) ==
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
  [2] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] MKT_CORR60 = -(ts_corr(returns, (returns - demean(returns)), 60)) | Rank IC [-0.0228, -0.0085, -0.017] | long bp [2.32, -1.99, 1.14] | turnover 0.013
        also: VOLCHG_COMMONALITY60
  [2] QUIET_MOM120_20 = delay(ts_sum(where((volume < ts_mean(volume, 20)), returns, 0), 100), 20) | Rank IC [0.0133, 0.0268, 0.0105] | long bp [0.03, 6.17, -2.33] | turnover 0.01
        also: STABLEDV_DAY_IDIO_MOM
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] HIGHVOL_MINUS_LOWVOL_RET20 = ts_sum(where((volume > ts_mean(volume, 20)), returns, -(returns)), 20) | Rank IC [-0.0187, -0.0131, -0.0148] | long bp [1.82, 0.72, 0.02] | turnover 0.051
  [1] VOL_MKTRET_SENS60 = -(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60)) | Rank IC [-0.0271, -0.0147, -0.021] | long bp [2.65, -0.39, 1.3] | turnover 0.022
  [1] DAYS_SINCE_VOLPEAK60 = ts_argmax(volume, 60) | Rank IC [-0.0167, -0.0193, -0.0155] | long bp [3.98, 3.12, 3.55] | turnover 0.064
  [1] EVENT_HOLD_RATIO = (ts_sum(where((volume > (2 * ts_mean(volume, 60))), returns, 0), 60) - ts_sum(where((volume > (2 * ts_mean(volume, 60))), 0, returns), 60)) | Rank IC [-0.0174, -0.0257, -0.0032] | long bp [3.66, 10.11, -3.91] | turnover 0.018
  [1] HIGHVOL_IDIO_RET_NEG60 = -(ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 60)) | Rank IC [0.0215, 0.0139, 0.0106] | long bp [1.64, 1.11, -0.45] | turnover 0.015
  [1] VOLRECORD_IDIO_RET120 = -(ts_sum(where((volume >= ts_max(volume, 60)), demean(returns), 0), 120)) | Rank IC [0.0217, 0.0156, 0.0084] | long bp [1.42, 1.33, 1.28] | turnover 0.007
  [1] GAP_COMMONALITY60 = -(ts_corr((open / delay(close, 1)), ((open / delay(close, 1)) - demean((open / delay(close, 1)))), 60)) | Rank IC [-0.024, -0.0069, -0.0145] | long bp [2.74, -3.14, 1.58] | turnover 0.019
  [1] NEG_RANGERANK_STD60 = -(ts_std(rank(((high - low) / close)), 60)) | Rank IC [0.0194, 0.0186, 0.0232] | long bp [2.18, 0.17, 1.57] | turnover 0.008

== Hypothesis tree (most recent 40 nodes) ==
  N41 (explore, parent R, round 5): Stocks that repeatedly set new short-term highs are in a persistent, broad-based buying regime, while frequent new lows  | tried 3, accepted 0, best |IC| 0.0151
      notes: New-high frequency flipped sign at 20/60d; the lagged 120d new-high frequency had stable IC and strong long bp but was crowded into the full MOM_250_20 family (corr 0.59), so new-high counting is just slow momentum.
  N42 (explore, parent R, round 5): The depth and recency of a stock's recent drawdown measure crash risk and forced-seller overhang: stocks deep in a drawd | tried 3, accepted 0, best |IC| 0.0144
      notes: Drawdown depth was stable in sign but weak (0.0144), and drawdown timing (days since low, duration) was weak and driven by 2020; drawdown measures add little beyond momentum.
  N43 (explore, parent R, round 5): Persistence of trading activity (how autocorrelated a stock's volume is, and how stable its cross-sectional liquidity ra | tried 3, accepted 1, best |IC| 0.0186
      notes: Cross-sectional dollar-volume rank stability (DVOL_RANK_STABILITY60) was accepted with positive long bp every year; volume autocorrelation was a -0.74 copy of DVOL_STABILITY60 and volume trend linearity was weak.
  N44 (explore, parent R, round 5): The term structure of volatility (short-window versus long-window risk) captures transitory risk shocks: stocks whose re | tried 3, accepted 0, best |IC| 0.0143
      notes: Volatility term-structure ratios had consistent signs but all stayed below 0.015 (best 0.0143 for log-range 10/120), so short-vs-long risk is a weak, stable signal that needs a stronger ingredient.
  N45 (mutate, parent N22, round 5): Instead of the dispersion of liquidity, the resilience of liquidity matters: in stocks with deep institutional liquidity | tried 3, accepted 0, best |IC| 0.0136
      notes: Liquidity resilience (volume-shock reversion) was stable but just weak (0.0136); aftershock ratio and volume-to-volatility transmission flipped sign in some year.
  N46 (mutate, parent N27, round 5): Rather than co-movement with the market level, exposure to cross-sectional dispersion matters: stocks that outperform or | tried 3, accepted 0, best |IC| 0.0146
      notes: Exposure to cross-sectional dispersion carried no signal (|IC| < 0.01); relative dollar-volume slope was near threshold (0.0146) but uneven in 2020.
  N47 (mutate, parent N18, round 5): At the weekly time scale, idiosyncratic moves on low-volume days are liquidity-driven price pressure that reverts, while | tried 3, accepted 0, best |IC| 0.0112
      notes: Weekly low-volume idiosyncratic reversal was very stable (0.011-0.012) but weak; intraday and spread versions flipped, so short-scale quiet-day reversal is real but too small alone.
  N48 (crossover, parent N40, round 5): Attention events matter through their timing and through the idiosyncratic price move they produced: a large firm-specif | tried 3, accepted 1, best |IC| 0.0152
      notes: Only the cumulative idiosyncratic return on record-volume days (VOLRECORD_IDIO_RET120) was accepted with positive long bp every year; event age and its rank spread were weak or unstable.
  N49 (crossover, parent N22, round 5): Long-horizon winners are most likely to keep winning when their liquidity is stable, because the trend was built by pati | tried 3, accepted 0, best |IC| 0.0037
      notes: Combining momentum with liquidity stability failed: ratio form was a structural copy, the stable-day momentum was too deep, and the rank product flipped; the interaction needs a different form.
  N50 (crossover, parent N18, round 5): Long-horizon momentum persists when the stock's idiosyncratic returns are not driven by heavy-volume sentiment days: win | tried 3, accepted 1, best |IC| 0.0234
      notes: Idiosyncratic 200d momentum minus spike frequency (MOM_MINUS_SPIKE_FREQ) was accepted with the strongest 2019-20 IC, but 2021 long bp stayed negative; spike-minus-quiet idiosyncratic return was short-only.
  N51 (explore, parent R, round 6): Return-distribution skewness is priced: investors overpay for positively skewed, lottery-like return distributions and u | tried 3, accepted 0, best |IC| 0.0067
      notes: Return and intraday skewness were weak (|IC| <= 0.0087) and the 120d version flipped; distribution skewness carries no stable lottery premium in CSI 300.
  N52 (explore, parent R, round 6): The co-movement of price level and trading volume reveals who drives the price: when volume rises as prices rise, demand | tried 3, accepted 0, best |IC| 0.0147
      notes: Price-volume correlation was strong in 2019-20 (~0.022) but vanished in 2021; rank and return-volume-change versions had stable sign but stayed below 0.015 (best 0.0122).
  N53 (explore, parent R, round 6): The level of liquidity and price impact (not its stability) carries an illiquidity premium even inside large caps: less  | tried 3, accepted 0, best |IC| 0.0143
      notes: Liquidity level flipped in 2021; Amihud and range-impact levels were stable negative but just below threshold (0.0143, 0.0137), so the illiquidity premium is weak and 2021-dependent.
  N54 (explore, parent R, round 6): Where the close settles within the daily range, accumulated over weeks, measures persistent buying or selling pressure i | tried 3, accepted 0, best |IC| 0.0110
      notes: Close location value and Chaikin money flow had a consistent negative sign but |IC| ~0.01 and the 60d version flipped; accumulated close location is a weak reversal proxy.
  N55 (mutate, parent N22, round 6): Instead of trading-activity stability, overnight jump risk matters: stocks whose prices jump between sessions carry news | tried 3, accepted 0, best |IC| 0.0104
      notes: Gap volatility and gap share flipped sign; down-gap frequency was stable but weak (0.0104), so overnight jump risk adds nothing reliable.
  N56 (mutate, parent N27, round 6): Rather than volume commonality, commonality in the components of the price path (overnight gaps, intraday session, range | tried 3, accepted 1, best |IC| 0.0151
      notes: Gap commonality was accepted (IC -0.024/-0.007/-0.015) with a negative 2020 long side; intraday commonality was just below threshold and range commonality was a structural copy of RANGE.
  N57 (mutate, parent N18, round 6): Instead of long-horizon momentum filtered by attention, short-horizon idiosyncratic price pressure reverts once scaled b | tried 3, accepted 0, best |IC| 0.0176
      notes: Vol-scaled idiosyncratic reversal had good IC (0.012-0.022) but was a -0.97 copy of ROC10/ROC20; 52-week-high proximity was weak outside 2020.
  N58 (crossover, parent N27, round 6): Idiosyncratic long-horizon momentum persists most when the stock's trading activity is not synchronised with market-wide | tried 3, accepted 0, best |IC| 0.0152
      notes: Idiosyncratic momentum minus relative-volume commonality flipped in 2021 and the product form was a 0.80 copy of MOM_250_20; commonality does not rescue long-horizon momentum.
  N59 (crossover, parent N22, round 6): Idiosyncratic momentum built while liquidity stayed stable and without volume spikes reflects patient institutional accu | tried 3, accepted 1, best |IC| 0.0244
      notes: Stable-dollar-volume-day idiosyncratic momentum was accepted but with zero 2021 IC and negative 2019/2021 long bp; the three-term rank version was a 0.85 copy of MOM_MINUS_SPIKE_FREQ.
  N60 (crossover, parent N18, round 6): Long-horizon winners whose liquidity rank is persistent and whose attention is not rising are held by stable investors a | tried 3, accepted 0, best |IC| 0.0262
      notes: Momentum combined with liquidity persistence and low attention reached the highest IC (0.03+) but all were 0.72-0.84 copies of MOM_LOWATTN/MOM_250_20; the momentum-attention space is saturated.
  N61 (explore, parent R, round 7): Trend quality (path efficiency): price moves achieved along a straight, low-noise path reflect steady informed demand, w | tried 3, accepted 0, best |IC| 0.0129
      notes: Path efficiency and signed trend R2 were weak or flipped (best 0.0129 for lagged 100d efficiency, driven by 2020); trend quality is just a noisier version of slow momentum.
  N62 (explore, parent R, round 7): Serial dependence of returns measures price efficiency: stocks with negative autocorrelation and variance ratios below o | tried 3, accepted 0, best |IC| 0.0064
      notes: Return autocorrelation and variance ratios were near zero and flipped in 2021 (|IC| <= 0.0145 in one year only); serial dependence carries no stable signal in CSI 300.
  N63 (explore, parent R, round 7): Tug of war between overnight and intraday traders: in A-shares overnight gains are driven by retail opening demand that  | tried 3, accepted 0, best |IC| 0.0080
      notes: Overnight-minus-intraday sums had a consistent negative sign but only 0.008, and up-day/gap-up frequencies flipped; the overnight/intraday tug of war is too weak at daily frequency.
  N64 (explore, parent R, round 7): Disposition effect and capital-gains overhang: when the price is far above the volume-weighted average purchase price of | tried 3, accepted 0, best |IC| 0.0139
      notes: Capital-gains overhang flipped at 120d and the lagged 200d version (0.0139) and reference-price trend (0.010) were weak and 2020-driven; CGO behaves like slow momentum.
  N65 (mutate, parent N22, round 7): Instead of volume stability, the shape of the daily price path measures liquidity depth: in deep markets intraday swings | tried 3, accepted 0, best |IC| 0.0143
      notes: Range-to-close vol flipped and body share was weak; close-vwap dispersion was stable positive (0.0157/0.0065/0.0206) but just below threshold, worth a scaled or longer variant.
  N66 (mutate, parent N27, round 7): Rather than volume co-movement, the sensitivity of a stock's returns to market-wide liquidity and turbulence shocks matt | tried 3, accepted 0, best |IC| 0.0110
      notes: Liquidity and turbulence betas flipped sign in 2020 and used the over-used dollar-volume demean sub-formula; market liquidity sensitivity adds no stable signal.
  N67 (mutate, parent N59, round 7): Instead of conditioning momentum on liquidity, split long-horizon idiosyncratic returns by trading session: gains made i | tried 3, accepted 0, best |IC| 0.0091
      notes: Session-split idiosyncratic momentum was weak (<= 0.0091) and the rank difference was too deep; splitting by session destroys rather than sharpens momentum.
  N68 (crossover, parent N27, round 7): Medium-horizon winners whose trading activity is both falling (low attention) and independent of market-wide liquidity s | tried 3, accepted 0, best |IC| 0.0078
      notes: Adding dollar-volume commonality to low-attention momentum made it flip in 2019 and 2021; commonality of turnover changes is a harmful third ingredient.
  N69 (crossover, parent N59, round 7): Idiosyncratic gains accumulated on calm-liquidity days are most reliable when no recent attention peak occurred and the  | tried 3, accepted 0, best |IC| 0.0192
      notes: Peak age plus dollar-volume rank stability had stable IC (0.015-0.022) but was a 0.76 copy of DVOL_RANK_STABILITY60, and the three-term version was too deep; depth must be managed with a - (b + c) form.
  N70 (crossover, parent N27, round 7): Idiosyncratic winners are most persistent when their heavy-volume spikes are rare and their liquidity is not synchronise | tried 3, accepted 0, best |IC| 0.0118
      notes: No-spike idiosyncratic momentum with low commonality was weak (0.0118) and 2020-only; the dollar-volume commonality ingredient again weakened rather than stabilised the signal.
  N71 (explore, parent R, round 8): Asymmetry between downside and upside risk (semi-volatility and tail shape) is priced separately from total volatility:  | tried 3, accepted 0, best |IC| 0.0073
  N72 (explore, parent R, round 8): Lottery demand: retail investors chase stocks that recently produced extreme single-day gains relative to their normal v | tried 3, accepted 0, best |IC| 0.0089
  N73 (explore, parent R, round 8): The shape of the trading-volume distribution, not its level or dispersion, reveals how often a stock is hit by bursts of | tried 3, accepted 0, best |IC| 0.0191
  N74 (explore, parent R, round 8): Volume-confirmed direction (on-balance volume): when volume concentrates on up days rather than down days, informed buye | tried 3, accepted 0, best |IC| 0.0111
  N75 (mutate, parent N22, round 8): Instead of trading-activity stability, the stability of a stock's relative price behaviour (its daily cross-sectional pe | tried 3, accepted 1, best |IC| 0.0204
  N76 (mutate, parent N27, round 8): Instead of co-movement with market volume, feedback trading matters: when a stock's volume reacts strongly to its own pr | tried 3, accepted 0, best |IC| 0.0121
  N77 (mutate, parent N59, round 8): Instead of conditioning momentum on liquidity, information discreteness matters (frog in the pan): idiosyncratic gains t | tried 3, accepted 0, best |IC| 0.0210
  N78 (crossover, parent N22, round 8): Stocks whose attention peak is long past, whose current activity has decayed well below that peak, and whose remaining l | tried 3, accepted 1, best |IC| 0.0195
  N79 (crossover, parent N59, round 8): Idiosyncratic momentum accumulated on calm-liquidity days persists most when the last attention peak is old and activity | tried 3, accepted 0, best |IC| 0.0216
  N80 (crossover, parent N27, round 8): Momentum built on days when the stock's abnormal volume was low relative to the cross-section (stock-specific quietness, | tried 3, accepted 0, best |IC| 0.0000

== Over-used sub-formulas (rejected) ==
  (1.5 * ts_mean(volume, 20))
  (delay(close, 20) / delay(close, 250))
  (open / delay(close, 1))
  (pct_change(dollar_volume, 1) - demean(pct_change(dollar_volume, 1)))
  (returns - demean(returns))
  (volume < ts_mean(volume, 20))
  (volume > (1.5 * ts_mean(volume, 20)))
  delay(ts_sum(demean(returns), 200), 20)
  demean(pct_change(dollar_volume, 1))
  log((volume + 1))
  ts_sum(demean(returns), 200)

== Ledger: 240 candidates: unstable 90, weak 78, correlated 21, accepted 20, short_only 9, too_complex 9, unoriginal 8, invalid 2, crowded 2, empty 1 ==

== Previous round (8) ==
  [N71] NEG_DOWN_UP_SEMIVOL60 = -((ts_std(min(returns, 0), 60) / (ts_std(max(returns, 0), 60) + 0.0001)))  -> weak (mean |Rank IC| 0.0057 < 0.015); Rank IC [-0.0074, -0.0017, -0.0081]
  [N71] DOWN_SQ_SHARE120 = (ts_sum((min(returns, 0) * min(returns, 0)), 120) / (ts_sum((returns * returns), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0016, -0.0076, 0.0061]
  [N71] TAIL_ASYM120 = (ts_quantile(returns, 120, 0.05) + ts_quantile(returns, 120, 0.95))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0063, 0.0003, -0.016]
  [N72] NEG_MAX_TO_VOL20 = -((ts_max(returns, 20) / (ts_std(returns, 20) + 0.0001)))  -> weak (mean |Rank IC| 0.0014 < 0.015); Rank IC [0.0013, 0.0012, 0.0017]
  [N72] NEG_LOTTERY_FREQ60 = -(ts_mean((rank(returns) > 0.95), 60))  -> empty (constant or mostly missing on the training period)
  [N72] NEG_IDIO_MAX_MINUS_MIN60 = -((ts_max(demean(returns), 60) + ts_min(demean(returns), 60)))  -> weak (mean |Rank IC| 0.0089 < 0.015); Rank IC [0.0155, 0.0042, 0.0069]
  [N73] NEG_VOL_SKEW60 = -(ts_skew(volume, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0072, 0.0208, -0.0031]
  [N73] DVOL_MEDIAN_MEAN120 = (ts_median(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1))  -> correlated (rank correlation 0.88 with DVOL_CV120); Rank IC [0.0139, 0.0321, 0.0048]; long bp [2.91, 11.09, 0.13]; turnover 0.005
  [N73] NEG_DVOL_PEAK_MEDIAN60 = -((ts_max(dollar_volume, 60) / (ts_median(dollar_volume, 60) + 1)))  -> correlated (rank correlation 0.72 with DVOL_STABILITY60); Rank IC [0.0207, 0.0349, 0.0017]; long bp [3.13, 11.06, -0.18]; turnover 0.018
  [N74] OBV_NORM60 = (ts_sum((sign(returns) * volume), 60) / (ts_sum(volume, 60) + 1))  -> weak (mean |Rank IC| 0.0103 < 0.015); Rank IC [-0.0149, -0.0012, -0.0148]
  [N74] VOL_CONFIRM60 = ts_mean((sign(returns) * (dollar_volume > ts_median(dollar_volume, 60))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0146, 0.0026, -0.0106]
  [N74] IDIO_OBV100_LAG20 = delay((ts_sum((sign(demean(returns)) * dollar_volume), 100) / (ts_sum(dollar_volume, 100) + 1)), 20)  -> weak (mean |Rank IC| 0.0111 < 0.015); Rank IC [0.0068, 0.0203, 0.0061]
  [N75] NEG_RETRANK_STD60 = -(ts_std(rank(returns), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0125, -0.0, 0.0234]
  [N75] NEG_RANGERANK_STD60 = -(ts_std(rank(((high - low) / close)), 60))  -> accepted; Rank IC [0.0194, 0.0186, 0.0232]; long bp [2.18, 0.17, 1.57]; turnover 0.008
  [N75] NEG_CLOSE_VWAP_DISP120_SCALED = -(ts_std(((close - vwap) / ((high - low) + (0.001 * close))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0084, 0.0123, -0.0079]
  [N76] NEG_VOL_FEEDBACK60 = -(ts_corr(delay(returns, 1), (volume / (ts_mean(volume, 20) + 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.019, 0.0188, -0.0015]
  [N76] NEG_ABSVOL_FEEDBACK120 = -(ts_corr(delay(abs(returns), 1), (volume / (ts_mean(volume, 20) + 1)), 120))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [0.0089, 0.0173, 0.0095]
  [N76] NEG_IDIO_DV_FEEDBACK60 = -(ts_corr(delay(demean(returns), 1), rank((dollar_volume / (ts_mean(dollar_volume, 20) + 1))), 60))  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC [0.0169, 0.0082, 0.0022]
  [N77] FIP_IDIO_UPFREQ200_LAG20 = delay(ts_mean((demean(returns) > 0), 200), 20)  -> crowded (family MOM_250_20 already has 4 members (corr 0.63 with MOM_250_20)); Rank IC [0.027, 0.0317, 0.0044]; long bp [3.28, 10.36, 1.01]; turnover 0.009
  [N77] FIP_MOM_PLUS_UPFREQ = (rank(delay(ts_sum(demean(returns), 200), 20)) + rank(delay(ts_mean((demean(returns) > 0), 200), 20)))  -> correlated (rank correlation 0.78 with MOM_250_20); Rank IC [0.0244, 0.0292, 0.0028]; long bp [4.28, 10.85, -1.53]; turnover 0.006
  [N77] IDIO_IR120_LAG20 = delay((ts_mean(demean(returns), 120) / (ts_std(demean(returns), 120) + 0.0001)), 20)  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.0107, 0.0251, 0.0072]
  [N78] PEAK_DECAY_STABLE = -((rank((ts_mean(dollar_volume, 10) / (ts_max(dollar_volume, 120) + 1))) + rank((ts_std(dollar_volume, 20) / (ts_mean(dollar_volume, 20) + 1)))))  -> short_only (top-quintile excess {'v2019': -0.27, 'v2020': -1.55, 'v2021': -2.84} bp/day: no long-side signal); Rank IC [0.0201, 0.0175, 0.0115]; long bp [-0.27, -1.55, -2.84]; turnover 0.037
  [N78] PEAKAGE_MINVOL_VOLTERM = (rank((ts_min(volume, 60) / (ts_mean(volume, 60) + 1))) - (rank(ts_argmax(dollar_volume, 120)) + rank((ts_std(returns, 10) / (ts_std(returns, 120) + 0.0001)))))  -> correlated (rank correlation 0.94 with PEAKAGE_DVSTAB_VOLTERM); Rank IC [0.0214, 0.0175, 0.012]; long bp [0.29, -0.49, 1.01]; turnover 0.042
  [N78] PEAKAGE_DVSTAB_VOLTERM = -(((rank(ts_argmax(dollar_volume, 120)) + rank(ts_std(log((dollar_volume + 1)), 60))) + rank((ts_std(returns, 10) / (ts_std(returns, 120) + 0.0001)))))  -> accepted; Rank IC [0.0243, 0.0245, 0.0097]; long bp [0.65, 1.44, -0.67]; turnover 0.039
  [N79] CALMDV_MOM_PEAKAGE_DECAY = (rank(delay(ts_sum(where((dollar_volume < ts_median(dollar_volume, 20)), demean(returns), 0), 200), 20)) - (rank(ts_argmax(dollar_volume, 120)) + rank((ts_mean(dollar_volume, 10) / (ts_max(dollar_volume, 120) + 1)))))  -> short_only (top-quintile excess {'v2019': -1.85, 'v2020': -3.74, 'v2021': -1.82} bp/day: no long-side signal); Rank IC [0.0184, 0.0165, 0.0142]; long bp [-1.85, -3.74, -1.82]; turnover 0.018
  [N79] CALMDV_MOM_PEAKAGE_VOLTERM = (rank(delay(ts_sum(where((dollar_volume < ts_median(dollar_volume, 20)), demean(returns), 0), 200), 20)) - (rank(ts_argmax(dollar_volume, 120)) + rank((ts_std(returns, 10) / (ts_std(returns, 120) + 0.0001)))))  -> short_only (top-quintile excess {'v2019': -0.29, 'v2020': -2.52, 'v2021': -3.47} bp/day: no long-side signal); Rank IC [0.0241, 0.0235, 0.0118]; long bp [-0.29, -2.52, -3.47]; turnover 0.045
  [N79] UPFREQ_PEAKAGE_DECAY = (rank(delay(ts_mean((demean(returns) > 0), 200), 20)) - (rank(ts_argmax(volume, 120)) + rank((ts_mean(volume, 10) / (ts_max(volume, 120) + 1)))))  -> correlated (rank correlation 0.75 with VOLPEAK_AGE_SMOOTH_MOM); Rank IC [0.0239, 0.0264, 0.0146]; long bp [1.69, 5.37, -1.4]; turnover 0.022
  [N80] XS_QUIET_IDIO_MOM100 = delay(ts_sum(where((rank((volume / (ts_mean(volume, 60) + 1))) < 0.5), demean(returns), 0), 100), 20)  -> too_complex (size 18 / depth 9)
  [N80] MOM_MINUS_ABNDV_COMMON = (rank(delay(ts_sum(demean(returns), 100), 20)) - rank(ts_corr((dollar_volume / (ts_mean(dollar_volume, 60) + 1)), ((dollar_volume / (ts_mean(dollar_volume, 60) + 1)) - demean((dollar_volume / (ts_mean(dollar_volume, 60) + 1)))), 60)))  -> too_complex (size 34 / depth 9)
  [N80] XS_QUIET_RANK_STRENGTH100 = delay(ts_mean(where((rank((dollar_volume / (ts_mean(dollar_volume, 60) + 1))) < 0.5), rank(returns), 0.5), 100), 20)  -> too_complex (size 18 / depth 9)

== Your task (round 9) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N22: Stable, predictable liquidity attracts institutional holders, while erratic trading activity marks retail-driven speculation; the stability  | factors: ['-(ts_std(log((dollar_volume + 1)), 60))', '-((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1)))', '(ts_min(volume, 60) / (ts_mean(volume, 60) + 1))']
   - 1 x mutate N27: Commonality in liquidity: stocks whose trading volume moves with market-wide volume are held by herding retail flows and carry systematic li | factors: ['-(ts_corr(log((volume + 1)), (log((volume + 1)) - demean(log((volume + 1)))), 60))', '-(ts_corr(delta(log((volume + 1)), 1), (delta(log((volume + 1)), 1) - demean(delta(log((volume + 1)), 1))), 60))', '-(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60))']
   - 1 x mutate N59: Idiosyncratic momentum built while liquidity stayed stable and without volume spikes reflects patient institutional accumulation, which cont | factors: ['((rank(delay(ts_sum(demean(returns), 200), 20)) - rank(ts_std(rank(dollar_volume), 120))) - rank(ts_mean((volume > (1.5 * ts_mean(volume, 20))), 120)))', 'delay(ts_sum(where((dollar_volume < (1.3 * ts_mean(dollar_volume, 20))), demean(returns), 0), 200), 20)', '(delay(ts_sum(demean(returns), 200), 20) / (ts_std(rank(dollar_volume), 60) + 0.02))']
   - 1 x crossover N59 x N50: [Idiosyncratic momentum built while liquidity stayed stable and without volume spikes refle] x [Long-horizon momentum persists when the stock's idiosyncratic returns are not driven by he]
   - 1 x crossover N22 x N40: [Stable, predictable liquidity attracts institutional holders, while erratic trading activi] x [Attention peaks mark where mispricing starts unwinding; long-horizon winners whose last vo]
   - 1 x crossover N27 x N50: [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he] x [Long-horizon momentum persists when the stock's idiosyncratic returns are not driven by he]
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
