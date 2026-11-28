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

== Library: 38 factors in 18 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] RANGE = (high - low) / open | seed
        also: VOLATILITY5, VOLATILITY10, RET_VOL5
  [4 FULL] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0021] | long bp [2.7, 14.37, -3.3] | turnover 0.005
        also: MOM_LOWATTN, VOLPEAK_AGE_SMOOTH_MOM, MOM_MINUS_SPIKE_FREQ
  [3] DVOL_STABILITY60 = -(ts_std(log((dollar_volume + 1)), 60)) | Rank IC [0.0256, 0.033, 0.0044] | long bp [2.48, 10.48, 0.82] | turnover 0.006
        also: DVOL_CV120, DVOL_RANK_STABILITY60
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

== Hypothesis tree (most recent 40 nodes) ==
  N31 (explore, parent R, round 4): Uncertainty about a stock's own risk level (volatility of volatility) is a priced, lottery-like feature: stocks whose vo | tried 3, accepted 0, best |IC| 0.0100
      notes: Vol-of-vol was positive in 2019-20 but flipped in 2021 (VOLVOL60 -0.0014) and the range version was a structural copy of RANGE; volatility uncertainty adds no stable signal beyond the RANGE family.
  N32 (explore, parent R, round 4): Relative resilience on market down days reveals strong holder bases: stocks that lose less than peers when the market fa | tried 3, accepted 0, best |IC| 0.0056
      notes: Down-market resilience measures were weak or flipped (best |IC| 0.0119 in 2019 only) and relied on the over-used market-return sub-formula; conditional relative strength on down days carries no stable information.
  N33 (explore, parent R, round 4): Changes in price impact (Amihud illiquidity per unit of dollar volume) signal shifts in liquidity supply: stocks whose p | tried 3, accepted 0, best |IC| 0.0112
      notes: Amihud trend had a stable negative sign (-0.009 to -0.0125) but stayed below 0.015, while Amihud stability flipped in 2021; price-impact changes are a weak short-side signal, close to the turnover trend.
  N34 (explore, parent R, round 4): How far buyers and sellers push the price intraday relative to the previous close (upward versus downward reach) reveals | tried 3, accepted 0, best |IC| 0.0135
      notes: Upward-minus-downward reach had a consistent negative sign but mean 0.0135, just below threshold; removing the return component killed it (0.0015), so reach asymmetry is mostly a disguised short-term reversal.
  N35 (mutate, parent N22, round 4): Instead of volume stability, measure effective trading frictions from the price path itself: bid-ask bounce (negative re | tried 3, accepted 0, best |IC| 0.0073
      notes: Roll spread, small-move frequency and bounce ratio all flipped sign with |IC| < 0.01 in most years; friction measures from daily bars are too noisy in liquid CSI 300 names.
  N36 (mutate, parent N27, round 4): Rather than contemporaneous commonality, the speed of price adjustment to market news matters: stocks that react to mark | tried 3, accepted 0, best |IC| 0.0067
      notes: Lagged market correlation was weak (0.0067) and the delay-ratio was too complex; price-adjustment speed to market news is not detectable at daily frequency in large caps.
  N37 (mutate, parent N18, round 4): Return seasonality: stocks tend to repeat their relative performance in the same calendar month a year earlier, because  | tried 3, accepted 0, best |IC| 0.0092
      notes: Same-month-last-year return, intraday and volume seasonality were all weak (<0.01) and only 2020 showed anything; calendar seasonality is absent in CSI 300.
  N38 (crossover, parent N18, round 4): Slow information diffusion is strongest for idiosyncratic momentum that accumulated gradually (many small moves) and wit | tried 3, accepted 0, best |IC| 0.0214
      notes: Idiosyncratic and smooth momentum combined with low attention reached IC 0.025-0.034 but were 0.82/0.73 copies of MOM_LOWATTN and DVOL_STABILITY60, and 2021 long bp stayed negative; the momentum-attention space is saturated.
  N39 (crossover, parent N18, round 4): Long-horizon momentum is most reliable when it is idiosyncratic and not driven by heavy, market-sentiment trading: winne | tried 3, accepted 0, best |IC| 0.0168
      notes: Non-spike idiosyncratic momentum was strong in 2019-20 (0.02, 0.034) but flipped in 2021, and rank combinations with existing factors were unstable or structural copies; 2021 momentum crash dominates all long-horizon momentum variants.
  N40 (crossover, parent N25, round 4): Attention peaks mark where mispricing starts unwinding; long-horizon winners whose last volume peak is far in the past a | tried 3, accepted 1, best |IC| 0.0239
      notes: The three-term VOLPEAK_AGE_SMOOTH_MOM was accepted with stable IC (0.018-0.032), the best 2021 IC among momentum hybrids; two-term rank combinations count as copies, so new crossovers must add a genuinely new third ingredient.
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
  N62 (explore, parent R, round 7): Serial dependence of returns measures price efficiency: stocks with negative autocorrelation and variance ratios below o | tried 3, accepted 0, best |IC| 0.0064
  N63 (explore, parent R, round 7): Tug of war between overnight and intraday traders: in A-shares overnight gains are driven by retail opening demand that  | tried 3, accepted 0, best |IC| 0.0080
  N64 (explore, parent R, round 7): Disposition effect and capital-gains overhang: when the price is far above the volume-weighted average purchase price of | tried 3, accepted 0, best |IC| 0.0139
  N65 (mutate, parent N22, round 7): Instead of volume stability, the shape of the daily price path measures liquidity depth: in deep markets intraday swings | tried 3, accepted 0, best |IC| 0.0143
  N66 (mutate, parent N27, round 7): Rather than volume co-movement, the sensitivity of a stock's returns to market-wide liquidity and turbulence shocks matt | tried 3, accepted 0, best |IC| 0.0110
  N67 (mutate, parent N59, round 7): Instead of conditioning momentum on liquidity, split long-horizon idiosyncratic returns by trading session: gains made i | tried 3, accepted 0, best |IC| 0.0091
  N68 (crossover, parent N27, round 7): Medium-horizon winners whose trading activity is both falling (low attention) and independent of market-wide liquidity s | tried 3, accepted 0, best |IC| 0.0078
  N69 (crossover, parent N59, round 7): Idiosyncratic gains accumulated on calm-liquidity days are most reliable when no recent attention peak occurred and the  | tried 3, accepted 0, best |IC| 0.0192
  N70 (crossover, parent N27, round 7): Idiosyncratic winners are most persistent when their heavy-volume spikes are rare and their liquidity is not synchronise | tried 3, accepted 0, best |IC| 0.0118

== Over-used sub-formulas (rejected) ==
  (1.5 * ts_mean(volume, 20))
  (delay(close, 20) / delay(close, 250))
  (open / delay(close, 1))
  (pct_change(dollar_volume, 1) - demean(pct_change(dollar_volume, 1)))
  (returns - demean(returns))
  (volume < ts_mean(volume, 20))
  (volume > (1.5 * ts_mean(volume, 20)))
  demean(pct_change(dollar_volume, 1))
  log((volume + 1))

== Ledger: 210 candidates: unstable 83, weak 70, accepted 18, correlated 16, unoriginal 8, short_only 6, too_complex 6, invalid 2, crowded 1 ==

== Previous round (7) ==
  [N61] EFFICIENCY_RATIO60 = ((close - delay(close, 60)) / (ts_sum(abs(delta(close, 1)), 60) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0103, 0.0068, -0.015]
  [N61] SIGNED_TREND_R2_120 = (sign(ts_slope(close, 120)) * ts_rsquare(close, 120))  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [0.0062, 0.0227, 0.0016]
  [N61] EFFICIENCY_RATIO120_LAG20 = delay(((close - delay(close, 100)) / (ts_sum(abs(delta(close, 1)), 100) + 1e-06)), 20)  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [0.0079, 0.0285, 0.0023]
  [N62] NEG_AUTOCORR60 = -(ts_corr(returns, delay(returns, 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0011, 0.0039, -0.0003]
  [N62] NEG_VARRATIO5_120 = -((ts_std(ts_sum(returns, 5), 120) / ((ts_std(returns, 120) * 2.236) + 1e-06)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0061, 0.0126, -0.0022]
  [N62] NEG_VARRATIO10_120 = -((ts_std(ts_sum(returns, 10), 120) / ((ts_std(returns, 120) * 3.162) + 1e-06)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0145, 0.0086, -0.0039]
  [N63] NEG_OVERNIGHT_SUM60 = ts_sum((((close / open) - 1) - returns), 60)  -> weak (mean |Rank IC| 0.0080 < 0.015); Rank IC [-0.0114, -0.0096, -0.0029]
  [N63] INTRADAY_UP_FREQ60 = ts_mean((close > open), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.01, 0.0135, -0.0161]
  [N63] NEG_GAPUP_FREQ60 = -(ts_mean((open > delay(close, 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.013, -0.0049, 0.0011]
  [N64] CGO120 = ((close / ((ts_sum((vwap * volume), 120) / (ts_sum(volume, 120) + 1)) + 1e-06)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0092, 0.0094, -0.0095]
  [N64] CGO200_LAG20 = delay(((close / ((ts_sum((vwap * volume), 200) / (ts_sum(volume, 200) + 1)) + 1e-06)) - 1), 20)  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [0.0109, 0.028, 0.0029]
  [N64] REF_PRICE_TREND60_120 = ((ts_sum((vwap * volume), 60) / (ts_sum(volume, 60) + 1)) / ((ts_sum((vwap * volume), 120) / (ts_sum(volume, 120) + 1)) + 1e-06))  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [0.0048, 0.018, 0.0071]
  [N65] RANGE_TO_CCVOL60 = (ts_mean(((high - low) / close), 60) / (ts_std(returns, 60) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0019, 0.0086, 0.0064]
  [N65] NEG_BODY_SHARE60 = -(ts_mean((abs((close - open)) / ((high - low) + (0.001 * close))), 60))  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [0.0014, 0.0078, 0.017]
  [N65] NEG_CLOSE_VWAP_DISP60 = -(ts_std(((close - vwap) / close), 60))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.0157, 0.0065, 0.0206]
  [N66] NEG_DVOL_LIQ_BETA120 = -(ts_corr(returns, (pct_change(dollar_volume, 1) - demean(pct_change(dollar_volume, 1))), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.023, 0.0075, -0.0174]
  [N66] NEG_DVOL_LIQ_BETA60 = -(ts_corr(returns, (pct_change(dollar_volume, 1) - demean(pct_change(dollar_volume, 1))), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0182, 0.0042, -0.0008]
  [N66] TURBULENCE_BETA60 = ts_corr(returns, (abs(returns) - demean(abs(returns))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0037, -0.0096, 0.0037]
  [N67] INTRADAY_IDIO_MOM200_20 = delay(ts_sum(demean(((close / open) - 1)), 200), 20)  -> weak (mean |Rank IC| 0.0046 < 0.015); Rank IC [0.0024, 0.011, 0.0005]
  [N67] NEG_OVERNIGHT_IDIO120_5 = -(delay(ts_sum(demean((returns - ((close / open) - 1))), 120), 5))  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC [-0.0138, -0.0116, -0.0018]
  [N67] INTRA_MINUS_OVERNIGHT_IDIO120 = (rank(delay(ts_sum(demean(((close / open) - 1)), 120), 20)) - rank(delay(ts_sum(demean((returns - ((close / open) - 1))), 120), 20)))  -> too_complex (size 25 / depth 9)
  [N68] MOM120_LOWATTN_LOWCOMMON = ((rank(delay(ts_sum(returns, 100), 20)) - rank((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1)))) - rank(ts_corr(pct_change(dollar_volume, 1), (pct_change(dollar_volume, 1) - demean(pct_change(dollar_volume, 1))), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0015, 0.0229, 0.0019]
  [N68] LOWATTN_LOWCOMMON = -((rank((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1))) + rank(ts_corr(pct_change(dollar_volume, 1), (pct_change(dollar_volume, 1) - demean(pct_change(dollar_volume, 1))), 60))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0052, 0.0116, -0.0035]
  [N68] QUIETDV_MOM120_LOWCOMMON = (rank(delay(ts_sum(where((dollar_volume < ts_median(dollar_volume, 60)), returns, 0), 100), 20)) - rank(ts_corr(pct_change(dollar_volume, 1), (pct_change(dollar_volume, 1) - demean(pct_change(dollar_volume, 1))), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0085, 0.0166, -0.0033]
  [N69] STABLEDV_MOM100_PEAKAGE_RANKSTAB = ((rank(delay(ts_sum(where((dollar_volume < (1.3 * ts_mean(dollar_volume, 20))), demean(returns), 0), 100), 20)) - rank(ts_argmax(volume, 60))) - rank(ts_std(rank(dollar_volume), 60)))  -> too_complex (size 27 / depth 10)
  [N69] PEAKAGE120_RANKSTAB = -((rank(ts_argmax(dollar_volume, 120)) + rank(ts_std(rank(dollar_volume), 60))))  -> correlated (rank correlation 0.76 with DVOL_RANK_STABILITY60); Rank IC [0.0218, 0.0211, 0.0147]; long bp [0.81, 0.55, 0.55]; turnover 0.017
  [N69] STABLEDV_IDIO60_PEAKAGE = (rank(ts_sum(where((dollar_volume < (1.3 * ts_mean(dollar_volume, 20))), demean(returns), 0), 60)) - rank(ts_argmax(volume, 60)))  -> unoriginal (structural similarity 1.00 with DAYS_SINCE_VOLPEAK60)
  [N70] IDIO_MOM120_NOSPIKE_LOWCOMMON = ((rank(delay(ts_sum(demean(returns), 120), 20)) - rank(ts_mean((volume > (1.5 * ts_mean(volume, 20))), 60))) - rank(ts_corr(pct_change(dollar_volume, 1), (pct_change(dollar_volume, 1) - demean(pct_change(dollar_volume, 1))), 60)))  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC [0.0055, 0.0261, 0.0037]
  [N70] NOSPIKE_LOWCOMMON = -((rank(ts_mean((volume > (1.5 * ts_mean(volume, 20))), 120)) + rank(ts_corr(pct_change(dollar_volume, 1), (pct_change(dollar_volume, 1) - demean(pct_change(dollar_volume, 1))), 60))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0025, 0.0175, -0.005]
  [N70] SPIKE_IDIO_REV_LOWCOMMON = -((rank(ts_sum(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 120)) + rank(ts_corr(pct_change(dollar_volume, 1), (pct_change(dollar_volume, 1) - demean(pct_change(dollar_volume, 1))), 60))))  -> too_complex (size 30 / depth 9)

== Your task (round 8) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N22: Stable, predictable liquidity attracts institutional holders, while erratic trading activity marks retail-driven speculation; the stability  | factors: ['-(ts_std(log((dollar_volume + 1)), 60))', '-((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1)))', '(ts_min(volume, 60) / (ts_mean(volume, 60) + 1))']
   - 1 x mutate N27: Commonality in liquidity: stocks whose trading volume moves with market-wide volume are held by herding retail flows and carry systematic li | factors: ['-(ts_corr(log((volume + 1)), (log((volume + 1)) - demean(log((volume + 1)))), 60))', '-(ts_corr(delta(log((volume + 1)), 1), (delta(log((volume + 1)), 1) - demean(delta(log((volume + 1)), 1))), 60))', '-(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60))']
   - 1 x mutate N59: Idiosyncratic momentum built while liquidity stayed stable and without volume spikes reflects patient institutional accumulation, which cont | factors: ['((rank(delay(ts_sum(demean(returns), 200), 20)) - rank(ts_std(rank(dollar_volume), 120))) - rank(ts_mean((volume > (1.5 * ts_mean(volume, 20))), 120)))', 'delay(ts_sum(where((dollar_volume < (1.3 * ts_mean(dollar_volume, 20))), demean(returns), 0), 200), 20)', '(delay(ts_sum(demean(returns), 200), 20) / (ts_std(rank(dollar_volume), 60) + 0.02))']
   - 1 x crossover N22 x N40: [Stable, predictable liquidity attracts institutional holders, while erratic trading activi] x [Attention peaks mark where mispricing starts unwinding; long-horizon winners whose last vo]
   - 1 x crossover N59 x N40: [Idiosyncratic momentum built while liquidity stayed stable and without volume spikes refle] x [Attention peaks mark where mispricing starts unwinding; long-horizon winners whose last vo]
   - 1 x crossover N27 x N18: [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he] x [Long-horizon momentum is strongest when it is accompanied by low or falling attention: win]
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
