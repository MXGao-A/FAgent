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

== Library: 36 factors in 17 families (family size, representative, stats) ==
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
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] HIGHVOL_MINUS_LOWVOL_RET20 = ts_sum(where((volume > ts_mean(volume, 20)), returns, -(returns)), 20) | Rank IC [-0.0187, -0.0131, -0.0148] | long bp [1.82, 0.72, 0.02] | turnover 0.051
  [1] VOL_MKTRET_SENS60 = -(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60)) | Rank IC [-0.0271, -0.0147, -0.021] | long bp [2.65, -0.39, 1.3] | turnover 0.022
  [1] DAYS_SINCE_VOLPEAK60 = ts_argmax(volume, 60) | Rank IC [-0.0167, -0.0193, -0.0155] | long bp [3.98, 3.12, 3.55] | turnover 0.064
  [1] QUIET_MOM120_20 = delay(ts_sum(where((volume < ts_mean(volume, 20)), returns, 0), 100), 20) | Rank IC [0.0133, 0.0268, 0.0105] | long bp [0.03, 6.17, -2.33] | turnover 0.01
  [1] EVENT_HOLD_RATIO = (ts_sum(where((volume > (2 * ts_mean(volume, 60))), returns, 0), 60) - ts_sum(where((volume > (2 * ts_mean(volume, 60))), 0, returns), 60)) | Rank IC [-0.0174, -0.0257, -0.0032] | long bp [3.66, 10.11, -3.91] | turnover 0.018
  [1] HIGHVOL_IDIO_RET_NEG60 = -(ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 60)) | Rank IC [0.0215, 0.0139, 0.0106] | long bp [1.64, 1.11, -0.45] | turnover 0.015
  [1] VOLRECORD_IDIO_RET120 = -(ts_sum(where((volume >= ts_max(volume, 60)), demean(returns), 0), 120)) | Rank IC [0.0217, 0.0156, 0.0084] | long bp [1.42, 1.33, 1.28] | turnover 0.007

== Hypothesis tree (most recent 40 nodes) ==
  N11 (explore, parent R, round 2): Low market beta / low co-movement with the index is underpriced (betting-against-beta), because leverage-constrained and | tried 3, accepted 1, best |IC| 0.0161
      notes: 60d correlation with the market (MKT_CORR60) was accepted with stable negative IC but tiny long side; regression beta over 120d flipped sign and downside correlation was just below 0.015, so co-movement works as correlation, not as beta magnitude.
  N12 (explore, parent R, round 2): Price-path efficiency (variance ratio and return autocorrelation) separates stocks whose prices move in persistent infor | tried 3, accepted 0, best |IC| 0.0085
      notes: Variance ratio, path efficiency and return autocorrelation all flipped sign (best |IC| 0.0085); price-path persistence measures carry no stable information in CSI 300.
  N13 (explore, parent R, round 2): The ratio of intraday range to close-to-close volatility measures intraday noise and disagreement that does not translat | tried 3, accepted 0, best |IC| 0.0078
      notes: Range-to-volatility and range share measures were unstable or weak (<0.01); intraday noise beyond the RANGE family adds nothing.
  N14 (explore, parent R, round 2): Consistency of cross-sectional outperformance (how often and how steadily a stock beats its peers) captures persistent f | tried 3, accepted 0, best |IC| 0.0204
      notes: Cross-sectional rank trend had stable IC 0.015-0.023 but was a ROC20 copy (corr -0.74); win-rate and rank stability flipped sign, so relative-strength consistency is not separate from momentum/reversal.
  N15 (mutate, parent N2, round 2): Slow information diffusion is carried by the overnight component of returns: institutional and informed orders cluster a | tried 3, accepted 0, best |IC| 0.0127
      notes: Overnight momentum had the right sign every year but was weak (0.009-0.013) and faded in 2021; intraday momentum flipped; overnight returns alone are too weak.
  N16 (mutate, parent N9, round 2): The direction of volume, not its level, matters: stocks where trading volume concentrates on up days are being accumulat | tried 3, accepted 0, best |IC| 0.0099
      notes: Up-day volume share, down-day volume intensity and volume skew all flipped sign; the direction of volume concentration is not a stable signal.
  N17 (mutate, parent N5, round 2): Capital-gains overhang: investors anchor to their volume-weighted purchase price, and the disposition effect makes stock | tried 3, accepted 0, best |IC| 0.0114
      notes: VWAP cost-basis gain (CGO) was negative in 2019 and 2021 but positive in 2020; the cost-dispersion level was weak; capital-gains overhang depends on the regime.
  N18 (crossover, parent N2, round 2): Long-horizon momentum is strongest when it is accompanied by low or falling attention: winners that are not crowded (no  | tried 3, accepted 1, best |IC| 0.0240
      notes: Best node: 12-1 momentum minus the turnover trend (MOM_LOWATTN) reached IC 0.013-0.034 and was accepted, but long bp was negative in 2021; momentum scaled by liquidity level was weak or a structural copy.
  N19 (crossover, parent N8, round 2): Lottery overpricing is concentrated where extreme up-moves are accompanied by speculative volume; extreme returns on hig | tried 3, accepted 0, best |IC| 0.0183
      notes: Max volume-weighted return had stable IC ~0.018 but no long side (short_only); correlation and skew variants were weak; lottery plus volume marks losers, not winners.
  N20 (crossover, parent N9, round 2): The interaction of volume surprises with subsequent price direction separates informed from liquidity trading: returns o | tried 3, accepted 1, best |IC| 0.0155
      notes: Volume-signed 20d return (HIGHVOL_MINUS_LOWVOL_RET20) was accepted with stable negative IC and a slightly positive long side; correlation-based volume-return interactions flipped sign.
  N21 (explore, parent R, round 3): The share of a stock's risk that is idiosyncratic (not explained by the market) measures how much firm-specific informat | tried 3, accepted 0, best |IC| 0.0152
      notes: Idiosyncratic risk share had the right sign in 2019 only (IC 0.018) and ~0.006 afterwards; the idio-vol trend had stable sign but no long side (2020 long bp -6.1), so idiosyncratic risk share is not a long-side driver.
  N22 (explore, parent R, round 3): Stable, predictable liquidity attracts institutional holders, while erratic trading activity marks retail-driven specula | tried 3, accepted 2, best |IC| 0.0210
      notes: Liquidity stability worked: DVOL_STABILITY60 and DVOL_CV120 accepted with IC 0.02-0.034 and positive long bp every year, but both faded to ~0.004 IC in 2021; the volume-floor variant was a 0.78 copy, so this family should not be re-parameterised further.
  N23 (explore, parent R, round 3): How the intraday session responds to the overnight gap reveals who sets prices: when gaps are continued intraday, overni | tried 3, accepted 0, best |IC| 0.0036
      notes: All gap-response measures (gap-intraday correlation, up-gap fade, down-gap recovery) flipped sign with |IC| < 0.011; how the session responds to the gap carries no stable information.
  N24 (explore, parent R, round 3): Stocks with frequent extreme daily moves (near limit-up or limit-down) are crash-prone, retail-crowded lottery names; a  | tried 3, accepted 0, best |IC| 0.0120
      notes: Tail/crash frequency had the right sign each year but was driven by 2021 (0.024) and near zero in 2020; extreme-move frequency is a weak low-volatility proxy, and tail asymmetry flipped.
  N25 (mutate, parent N18, round 3): Attention shocks decay: after a volume peak, prices drift as the attention-driven mispricing unwinds, so the time since  | tried 3, accepted 1, best |IC| 0.0172
      notes: Days since the 60d volume peak was accepted with very stable IC (-0.016 to -0.019) and the best long side in the library (3-4 bp every year); spike-decay ratios were just below threshold, so the timing of attention, not its size, is what works.
  N26 (mutate, parent N2, round 3): Instead of continuous momentum, information arrives in discrete events (large overnight gaps on heavy volume, such as ea | tried 3, accepted 1, best |IC| 0.0154
      notes: Only the high-volume minus normal-day return spread (EVENT_HOLD_RATIO) was accepted, with weak 2021 IC and negative 2021 long bp; event gap drift and large-move momentum were null or unstable.
  N27 (mutate, parent N11, round 3): Commonality in liquidity: stocks whose trading volume moves with market-wide volume are held by herding retail flows and | tried 3, accepted 2, best |IC| 0.0209
      notes: Volume-change commonality and volume-to-market-shock sensitivity were accepted (IC ~-0.02) but long sides were small or negative in some years; volume-level commonality flipped, so changes not levels carry the signal.
  N28 (crossover, parent N11, round 3): Market co-movement measured only on high-volume days shows whether a stock's heavy trading is driven by market sentiment | tried 3, accepted 1, best |IC| 0.0183
      notes: High-volume-day market correlation was a 0.90 copy of MKT_CORR60; the negative mean idiosyncratic return on high-volume days was accepted (IC 0.011-0.022) while quiet-day idiosyncratic returns were weak.
  N29 (crossover, parent N2, round 3): Long-horizon momentum is driven by slow information diffusion, which happens on quiet days; momentum built from low-volu | tried 3, accepted 1, best |IC| 0.0169
      notes: Quiet-day 120-20 momentum was accepted (IC 0.010-0.027) but long bp negative in 2021; the two longer variants were invalid because nested windows exceeded 252 days, so total look-back must be counted additively.
  N30 (crossover, parent N2, round 3): The interaction between volume surprise and the next day's price direction, accumulated over a long horizon, separates i | tried 3, accepted 0, best |IC| 0.0095
      notes: Volume-shock follow-through and long-horizon volume-signed returns were weak (|IC| <= 0.008) and the combined reversal flipped; volume-direction interactions beyond 60 days lose information.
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
  N42 (explore, parent R, round 5): The depth and recency of a stock's recent drawdown measure crash risk and forced-seller overhang: stocks deep in a drawd | tried 3, accepted 0, best |IC| 0.0144
  N43 (explore, parent R, round 5): Persistence of trading activity (how autocorrelated a stock's volume is, and how stable its cross-sectional liquidity ra | tried 3, accepted 1, best |IC| 0.0186
  N44 (explore, parent R, round 5): The term structure of volatility (short-window versus long-window risk) captures transitory risk shocks: stocks whose re | tried 3, accepted 0, best |IC| 0.0143
  N45 (mutate, parent N22, round 5): Instead of the dispersion of liquidity, the resilience of liquidity matters: in stocks with deep institutional liquidity | tried 3, accepted 0, best |IC| 0.0136
  N46 (mutate, parent N27, round 5): Rather than co-movement with the market level, exposure to cross-sectional dispersion matters: stocks that outperform or | tried 3, accepted 0, best |IC| 0.0146
  N47 (mutate, parent N18, round 5): At the weekly time scale, idiosyncratic moves on low-volume days are liquidity-driven price pressure that reverts, while | tried 3, accepted 0, best |IC| 0.0112
  N48 (crossover, parent N40, round 5): Attention events matter through their timing and through the idiosyncratic price move they produced: a large firm-specif | tried 3, accepted 1, best |IC| 0.0152
  N49 (crossover, parent N22, round 5): Long-horizon winners are most likely to keep winning when their liquidity is stable, because the trend was built by pati | tried 3, accepted 0, best |IC| 0.0037
  N50 (crossover, parent N18, round 5): Long-horizon momentum persists when the stock's idiosyncratic returns are not driven by heavy-volume sentiment days: win | tried 3, accepted 1, best |IC| 0.0234

== Over-used sub-formulas (rejected) ==
  (returns - demean(returns))
  log((volume + 1))

== Ledger: 150 candidates: unstable 59, weak 49, accepted 16, correlated 8, short_only 6, unoriginal 6, too_complex 3, invalid 2, crowded 1 ==

== Previous round (5) ==
  [N41] NEWHIGH_FREQ60 = ts_mean((close >= ts_max(close, 20)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0037, 0.0081, -0.0057]
  [N41] NEWHIGH_MINUS_NEWLOW60 = (ts_mean((close >= ts_max(close, 20)), 60) - ts_mean((close <= ts_min(close, 20)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.001, 0.0131, -0.012]
  [N41] NEWHIGH_FREQ120_LAG20 = delay(ts_mean((high >= ts_max(high, 60)), 120), 20)  -> crowded (family MOM_250_20 already has 4 members (corr 0.59 with MOM_250_20)); Rank IC [0.0132, 0.0287, 0.0033]; long bp [5.0, 14.98, 0.71]; turnover 0.002
  [N42] MAX_DRAWDOWN120 = ts_min((close / ts_max(close, 60)), 120)  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [0.0092, 0.0129, 0.021]
  [N42] DAYS_SINCE_LOW120 = ts_argmin(close, 120)  -> weak (mean |Rank IC| 0.0075 < 0.015); Rank IC [-0.0023, -0.0193, -0.001]
  [N42] DRAWDOWN_DURATION_RATIO = (ts_argmin(close, 120) - ts_argmax(close, 120))  -> weak (mean |Rank IC| 0.0077 < 0.015); Rank IC [-0.0028, -0.0179, -0.0024]
  [N43] VOL_AUTOCORR60 = ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60)  -> correlated (rank correlation -0.74 with DVOL_STABILITY60); Rank IC [-0.0199, -0.0276, -0.0006]; long bp [3.0, 9.5, 0.6]; turnover 0.01
  [N43] DVOL_RANK_STABILITY60 = -(ts_std(rank(dollar_volume), 60))  -> accepted; Rank IC [0.022, 0.0224, 0.0115]; long bp [3.03, 4.59, 0.26]; turnover 0.004
  [N43] VOL_TREND_LINEARITY120 = -(ts_rsquare(log((volume + 1)), 120))  -> weak (mean |Rank IC| 0.0078 < 0.015); Rank IC [0.0025, 0.0117, 0.0093]
  [N44] VOL_TERM20_120 = -((ts_std(returns, 20) / (ts_std(returns, 120) + 1e-12)))  -> weak (mean |Rank IC| 0.0113 < 0.015); Rank IC [0.0117, 0.01, 0.0123]
  [N44] LOGRANGE_TERM10_120 = -((ts_mean(log((high / low)), 10) / (ts_mean(log((high / low)), 120) + 1e-12)))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.0202, 0.0153, 0.0074]
  [N44] DOWNVOL_TERM20_120 = -((ts_std(min(returns, 0), 20) / (ts_std(min(returns, 0), 120) + 1e-12)))  -> weak (mean |Rank IC| 0.0050 < 0.015); Rank IC [0.0031, 0.004, 0.0079]
  [N45] VOLSHOCK_REVERSION60 = -(ts_corr(delta(log((volume + 1)), 1), delay(delta(log((volume + 1)), 1), 1), 60))  -> weak (mean |Rank IC| 0.0136 < 0.015); Rank IC [0.0129, 0.0181, 0.0097]
  [N45] VOL_AFTERSHOCK_RATIO = -((ts_mean(volume, 10) / (ts_max(volume, 60) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0055, -0.0056, 0.0078]
  [N45] VOL_TO_VOLATILITY_TRANSMISSION60 = -(ts_corr(delay(log((volume + 1)), 1), abs(returns), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0079, 0.0231, -0.0039]
  [N46] DISPERSION_RET_CORR60 = ts_corr(demean(returns), (abs(demean(returns)) - demean(abs(demean(returns)))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0001, -0.0024, 0.001]
  [N46] DISPERSION_VOL_CORR60 = -(ts_corr(log((volume + 1)), (abs(demean(returns)) - demean(abs(demean(returns)))), 60))  -> weak (mean |Rank IC| 0.0088 < 0.015); Rank IC [-0.0091, -0.007, -0.0104]
  [N46] REL_DVOL_SLOPE60 = -(ts_slope(rank(dollar_volume), 60))  -> weak (mean |Rank IC| 0.0146 < 0.015); Rank IC [0.0168, 0.0052, 0.0217]
  [N47] LOWVOL_IDIO_REVERSAL5 = -(ts_sum(where((volume < ts_mean(volume, 20)), demean(returns), 0), 5))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [0.0107, 0.012, 0.011]
  [N47] LOWVOL_INTRADAY_REVERSAL10 = -(ts_sum(where((volume < ts_mean(volume, 20)), log((close / open)), 0), 10))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0062, -0.0013, 0.0042]
  [N47] QUIET_MINUS_LOUD_REV10 = (rank(ts_sum(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 10)) - rank(ts_sum(where((volume < ts_mean(volume, 20)), demean(returns), 0), 10)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.011, -0.0119, 0.0]
  [N48] INFO_EVENT_AGE120 = ts_argmax(where((volume > (2 * ts_mean(volume, 60))), abs(demean(returns)), 0), 120)  -> weak (mean |Rank IC| 0.0101 < 0.015); Rank IC [-0.0126, -0.0099, -0.0078]
  [N48] VOLRECORD_IDIO_RET120 = -(ts_sum(where((volume >= ts_max(volume, 60)), demean(returns), 0), 120))  -> accepted; Rank IC [0.0217, 0.0156, 0.0084]; long bp [1.42, 1.33, 1.28]; turnover 0.007
  [N48] EVENT_AGE_X_EVENT_RET = (rank(ts_argmax(where((volume > (2 * ts_mean(volume, 60))), abs(demean(returns)), 0), 120)) - rank(ts_mean(where((volume > (2 * ts_mean(volume, 60))), demean(returns), 0), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0059, 0.0029, -0.0003]
  [N49] MOM_PER_DVOL_INSTABILITY = (((delay(close, 20) / delay(close, 250)) - 1) / (ts_std(log((dollar_volume + 1)), 120) + 0.1))  -> unoriginal (structural similarity 1.00 with MOM_250_20)
  [N49] STABLE_LIQ_DAY_MOM = delay(ts_sum(where((abs(log(((volume + 1) / (ts_mean(volume, 20) + 1)))) < 0.3), demean(returns), 0), 200), 20)  -> too_complex (size 21 / depth 10)
  [N49] MOM_RANK_X_STABILITY_RANK = (rank(delay(ts_sum(returns, 200), 20)) * rank(-(ts_std(log((dollar_volume + 1)), 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0008, 0.0115, 0.0005]
  [N50] MOM_MINUS_SPIKE_FREQ = (rank(delay(ts_sum(demean(returns), 200), 20)) - rank(ts_mean((volume > (1.5 * ts_mean(volume, 20))), 120)))  -> accepted; Rank IC [0.0307, 0.0317, 0.0078]; long bp [4.01, 11.36, -2.17]; turnover 0.006
  [N50] MOM_MINUS_IDIO_VOL_CORR = (rank((delay(close, 20) / delay(close, 250))) - rank(ts_corr(demean(returns), log((volume + 1)), 60)))  -> correlated (rank correlation 0.72 with MOM_250_20); Rank IC [0.0266, 0.028, 0.0051]; long bp [2.85, 4.52, -1.36]; turnover 0.015
  [N50] SPIKE_MINUS_QUIET_IDIO120 = (ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 120) - ts_mean(where((volume < ts_mean(volume, 20)), demean(returns), 0), 120))  -> short_only (top-quintile excess {'v2019': -0.69, 'v2020': 1.74, 'v2021': -2.73} bp/day: no long-side signal); Rank IC [-0.0186, -0.022, -0.0073]; long bp [-0.69, 1.74, -2.73]; turnover 0.005

== Your task (round 6) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N22: Stable, predictable liquidity attracts institutional holders, while erratic trading activity marks retail-driven speculation; the stability  | factors: ['-(ts_std(log((dollar_volume + 1)), 60))', '-((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1)))', '(ts_min(volume, 60) / (ts_mean(volume, 60) + 1))']
   - 1 x mutate N27: Commonality in liquidity: stocks whose trading volume moves with market-wide volume are held by herding retail flows and carry systematic li | factors: ['-(ts_corr(log((volume + 1)), (log((volume + 1)) - demean(log((volume + 1)))), 60))', '-(ts_corr(delta(log((volume + 1)), 1), (delta(log((volume + 1)), 1) - demean(delta(log((volume + 1)), 1))), 60))', '-(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60))']
   - 1 x mutate N18: Long-horizon momentum is strongest when it is accompanied by low or falling attention: winners that are not crowded (no turnover surge) cont | factors: ['(rank((delay(close, 20) / delay(close, 250))) - rank(log((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1)))))', '(((delay(close, 20) / delay(close, 120)) - 1) / (log((ts_mean(dollar_volume, 120) + 1)) + 1e-12))', '(((delay(close, 20) / delay(close, 250)) - 1) * rank(ts_mean((abs(returns) / (dollar_volume + 1)), 60)))']
   - 1 x crossover N27 x N50: [Commonality in liquidity: stocks whose trading volume moves with market-wide volume are he] x [Long-horizon momentum persists when the stock's idiosyncratic returns are not driven by he]
   - 1 x crossover N22 x N50: [Stable, predictable liquidity attracts institutional holders, while erratic trading activi] x [Long-horizon momentum persists when the stock's idiosyncratic returns are not driven by he]
   - 1 x crossover N18 x N43: [Long-horizon momentum is strongest when it is accompanied by low or falling attention: win] x [Persistence of trading activity (how autocorrelated a stock's volume is, and how stable it]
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
