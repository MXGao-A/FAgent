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

== Library: 33 factors in 16 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] RANGE = (high - low) / open | seed
        also: VOLATILITY5, VOLATILITY10, RET_VOL5
  [3] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0021] | long bp [2.7, 14.37, -3.3] | turnover 0.005
        also: MOM_LOWATTN, VOLPEAK_AGE_SMOOTH_MOM
  [2] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] MKT_CORR60 = -(ts_corr(returns, (returns - demean(returns)), 60)) | Rank IC [-0.0228, -0.0085, -0.017] | long bp [2.32, -1.99, 1.14] | turnover 0.013
        also: VOLCHG_COMMONALITY60
  [2] DVOL_STABILITY60 = -(ts_std(log((dollar_volume + 1)), 60)) | Rank IC [0.0256, 0.033, 0.0044] | long bp [2.48, 10.48, 0.82] | turnover 0.006
        also: DVOL_CV120
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] HIGHVOL_MINUS_LOWVOL_RET20 = ts_sum(where((volume > ts_mean(volume, 20)), returns, -(returns)), 20) | Rank IC [-0.0187, -0.0131, -0.0148] | long bp [1.82, 0.72, 0.02] | turnover 0.051
  [1] VOL_MKTRET_SENS60 = -(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60)) | Rank IC [-0.0271, -0.0147, -0.021] | long bp [2.65, -0.39, 1.3] | turnover 0.022
  [1] DAYS_SINCE_VOLPEAK60 = ts_argmax(volume, 60) | Rank IC [-0.0167, -0.0193, -0.0155] | long bp [3.98, 3.12, 3.55] | turnover 0.064
  [1] QUIET_MOM120_20 = delay(ts_sum(where((volume < ts_mean(volume, 20)), returns, 0), 100), 20) | Rank IC [0.0133, 0.0268, 0.0105] | long bp [0.03, 6.17, -2.33] | turnover 0.01
  [1] EVENT_HOLD_RATIO = (ts_sum(where((volume > (2 * ts_mean(volume, 60))), returns, 0), 60) - ts_sum(where((volume > (2 * ts_mean(volume, 60))), 0, returns), 60)) | Rank IC [-0.0174, -0.0257, -0.0032] | long bp [3.66, 10.11, -3.91] | turnover 0.018
  [1] HIGHVOL_IDIO_RET_NEG60 = -(ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 60)) | Rank IC [0.0215, 0.0139, 0.0106] | long bp [1.64, 1.11, -0.45] | turnover 0.015

== Hypothesis tree (most recent 40 nodes) ==
  N1 (explore, parent R, round 1): The co-movement of price and volume reveals whether moves are driven by informed accumulation or by speculative crowding | tried 3, accepted 0, best |IC| 0.0142
      notes: Raw price-volume correlations were negative in Y1-Y2 but vanished in 2021 (CORR_CLOSE_LOGVOL20 0.0 in Y3); signal is real but weak and regime-dependent, so it is better used conditioned on return extremes or volume surprises than as a plain 20d correlation.
  N2 (explore, parent R, round 1): Intermediate and long-horizon momentum, skipping the most recent month, captures slow information diffusion distinct fro | tried 3, accepted 1, best |IC| 0.0170
      notes: Only the 12-1 month window worked (MOM_250_20 accepted, IC weak in 2021, long bp negative in Y3); 6-1 momentum and Sharpe momentum were weak/unstable, so price-only momentum is near exhausted and other sources of slow drift (overnight returns, holder cost basis) should be tried.
  N3 (explore, parent R, round 1): Long-window volatility regimes (low-volatility anomaly, downside risk, volatility instability) predict returns at a hori | tried 3, accepted 0, best |IC| 0.0129
      notes: Low long-window volatility had the right sign every year (RET_VOL60, DOWNSIDE_VOL60) but magnitude ~0.01; volatility level is largely covered by the RANGE family, so a different risk notion (market beta/co-movement) is the more promising next step.
  N4 (explore, parent R, round 1): Overnight gaps and the split between overnight and intraday returns capture different investor clienteles (retail at the | tried 3, accepted 0, best |IC| 0.0122
      notes: Gap means and gap volatility flipped sign; only overnight-minus-intraday kept a consistent sign but with weak 2020-21 IC, suggesting overnight returns need a longer horizon to carry clientele information.
  N5 (explore, parent R, round 1): Liquidity level and liquidity trend carry a premium: illiquid stocks earn compensation and rising turnover signals atten | tried 3, accepted 0, best |IC| 0.0165
      notes: Turnover trend had very stable negative IC (-0.015 to -0.018) but no long side; Amihud and dollar-volume level were weak/unstable; liquidity information sits on the short side, so pair it with a long-side driver such as momentum.
  N6 (explore, parent R, round 1): Persistent intraday bar structure (where the close sits in the range, shadows, close vs vwap) over a month reveals buyin | tried 3, accepted 0, best |IC| 0.0130
      notes: Month-averaged bar-structure measures (CLV, shadows, close-vwap) were consistently negative but weak (~0.01), likely subsumed by the full ROC0 family; little room left here.
  N7 (explore, parent R, round 1): Trend quality (smoothness and linearity of the price path) separates durable trends from noisy ones. | tried 3, accepted 0, best |IC| 0.0119
      notes: R-squared and slope-times-R2 trend quality were unstable; residual z-score weak; linear-fit trend quality does not add to momentum in CSI 300, path efficiency/variance ratio may be a cleaner test.
  N8 (explore, parent R, round 1): Lottery-like return distributions (extreme daily maxima, positive skew) are overpriced by retail investors. | tried 3, accepted 0, best |IC| 0.0150
      notes: MAXRET20 had right sign all three years and hit exactly 0.015 mean, but Y2 was near zero; skew and tail asymmetry were useless; lottery effect is present but needs a volume/attention conditioner to strengthen.
  N9 (explore, parent R, round 1): Returns earned on high-volume days carry different information than returns on quiet days; volume-weighted return condit | tried 3, accepted 0, best |IC| 0.0227
      notes: Best node by IC: volume-weighted return and volume z-score had stable negative IC (up to -0.032) but were short_only or correlated with ROC20; volume shocks mark losers, so the next step must isolate the long side or orthogonalise from plain returns.
  N10 (explore, parent R, round 1): Anchoring to the 52-week high/low range causes under-reaction near highs and over-pessimism near lows. | tried 3, accepted 0, best |IC| 0.0115
      notes: 52-week anchoring measures had positive IC driven by 2020 and decayed or flipped in 2021; anchoring to price extremes is unstable, volume-weighted cost-basis anchors may be more robust.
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
  N32 (explore, parent R, round 4): Relative resilience on market down days reveals strong holder bases: stocks that lose less than peers when the market fa | tried 3, accepted 0, best |IC| 0.0056
  N33 (explore, parent R, round 4): Changes in price impact (Amihud illiquidity per unit of dollar volume) signal shifts in liquidity supply: stocks whose p | tried 3, accepted 0, best |IC| 0.0112
  N34 (explore, parent R, round 4): How far buyers and sellers push the price intraday relative to the previous close (upward versus downward reach) reveals | tried 3, accepted 0, best |IC| 0.0135
  N35 (mutate, parent N22, round 4): Instead of volume stability, measure effective trading frictions from the price path itself: bid-ask bounce (negative re | tried 3, accepted 0, best |IC| 0.0073
  N36 (mutate, parent N27, round 4): Rather than contemporaneous commonality, the speed of price adjustment to market news matters: stocks that react to mark | tried 3, accepted 0, best |IC| 0.0067
  N37 (mutate, parent N18, round 4): Return seasonality: stocks tend to repeat their relative performance in the same calendar month a year earlier, because  | tried 3, accepted 0, best |IC| 0.0092
  N38 (crossover, parent N18, round 4): Slow information diffusion is strongest for idiosyncratic momentum that accumulated gradually (many small moves) and wit | tried 3, accepted 0, best |IC| 0.0214
  N39 (crossover, parent N18, round 4): Long-horizon momentum is most reliable when it is idiosyncratic and not driven by heavy, market-sentiment trading: winne | tried 3, accepted 0, best |IC| 0.0168
  N40 (crossover, parent N25, round 4): Attention peaks mark where mispricing starts unwinding; long-horizon winners whose last volume peak is far in the past a | tried 3, accepted 1, best |IC| 0.0239

== Over-used sub-formulas (rejected) ==
  (returns - demean(returns))

== Ledger: 120 candidates: unstable 50, weak 37, accepted 13, correlated 6, short_only 5, unoriginal 5, invalid 2, too_complex 2 ==

== Previous round (4) ==
  [N31] VOLVOL60 = -((ts_std(ts_std(returns, 5), 60) / (ts_mean(ts_std(returns, 5), 60) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0129, 0.0186, -0.0014]
  [N31] RANGE_VOLVOL60 = -((ts_std(((high - low) / open), 60) / (ts_mean(((high - low) / open), 60) + 1e-12)))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N31] VOL_TREND_SLOPE60 = -((ts_slope(ts_std(returns, 20), 60) / (ts_mean(ts_std(returns, 20), 60) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0079, -0.0007, 0.0158]
  [N32] DOWNMKT_RESILIENCE60 = ts_sum(where(((returns - demean(returns)) < 0), demean(returns), 0), 60)  -> weak (mean |Rank IC| 0.0048 < 0.015); Rank IC [-0.0119, -0.0003, -0.0022]
  [N32] DOWN_UP_REL_ASYM60 = (ts_mean(where(((returns - demean(returns)) < 0), demean(returns), 0), 60) - ts_mean(where(((returns - demean(returns)) > 0), demean(returns), 0), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0081, -0.0044, 0.0043]
  [N32] DOWNMKT_CLOSE_STRENGTH60 = ts_mean(where(((returns - demean(returns)) < 0), ((close - low) / ((high - low) + 1e-12)), 0.5), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0101, 0.0067, -0.0134]
  [N33] AMIHUD_TREND20_120 = -((ts_mean((abs(returns) / (dollar_volume + 1)), 20) / (ts_mean((abs(returns) / (dollar_volume + 1)), 120) + 1e-15)))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [-0.0092, -0.0118, -0.0125]
  [N33] AMIHUD_STABILITY60 = -(ts_std(log(((abs(returns) / (dollar_volume + 1)) + 1e-12)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0135, 0.0148, -0.0165]
  [N33] RANGE_IMPACT_TREND = -((ts_mean(((high - low) / (open * log((dollar_volume + 1)))), 10) / (ts_mean(((high - low) / (open * log((dollar_volume + 1)))), 120) + 1e-12)))  -> too_complex (size 28 / depth 9)
  [N34] REACH_ASYM20 = ts_mean((((high - delay(close, 1)) - (delay(close, 1) - low)) / delay(close, 1)), 20)  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC [-0.0188, -0.0102, -0.0114]
  [N34] REACH_ASYM_RESID60 = (ts_mean((((high - delay(close, 1)) - (delay(close, 1) - low)) / delay(close, 1)), 60) - ts_mean(returns, 60))  -> weak (mean |Rank IC| 0.0015 < 0.015); Rank IC [0.0004, 0.0009, 0.0032]
  [N34] LOW_SUPPORT_FREQ60 = (ts_mean((low > delay(low, 1)), 60) - ts_mean((high < delay(high, 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0072, 0.0141, -0.0104]
  [N35] ROLL_SPREAD60 = -(sqrt(max(-(ts_cov(returns, delay(returns, 1), 60)), 0)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0029, -0.0031, 0.0066]
  [N35] SMALL_MOVE_FREQ120 = -(ts_mean((abs(returns) < 0.002), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0036, 0.0013, -0.0197]
  [N35] BOUNCE_RANGE_RATIO60 = -((ts_mean(abs((close - delay(close, 1))), 60) / (ts_mean((high - low), 60) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.005, 0.0078, 0.0079]
  [N36] MKT_LAG_CORR60 = ts_corr(returns, delay((returns - demean(returns)), 1), 60)  -> weak (mean |Rank IC| 0.0067 < 0.015); Rank IC [-0.0114, -0.0027, -0.0059]
  [N36] PRICE_DELAY_RATIO60 = (abs(ts_corr(returns, delay((returns - demean(returns)), 1), 60)) / ((abs(ts_corr(returns, (returns - demean(returns)), 60)) + abs(ts_corr(returns, delay((returns - demean(returns)), 1), 60))) + 1e-12))  -> too_complex (size 32 / depth 9)
  [N36] MKT_LAG_RANGE_CORR60 = ts_corr(((high - low) / open), delay(abs((returns - demean(returns))), 1), 60)  -> unoriginal (structural similarity 1.00 with RANGE)
  [N37] SEASONAL_RET_252 = delay(ts_sum(demean(returns), 21), 231)  -> weak (mean |Rank IC| 0.0083 < 0.015); Rank IC [0.0033, 0.0173, 0.0042]
  [N37] SEASONAL_INTRADAY_252 = delay(ts_sum(log((close / open)), 21), 231)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0, 0.0089, -0.0008]
  [N37] SEASONAL_VOL_RATIO_252 = -((delay(ts_mean(volume, 21), 231) / (ts_mean(volume, 252) + 1)))  -> weak (mean |Rank IC| 0.0092 < 0.015); Rank IC [-0.009, -0.0076, -0.011]
  [N38] IDIO_MOM_LOWATTN = (rank(delay(ts_sum(demean(returns), 200), 20)) - rank((ts_mean(volume, 20) / (ts_mean(volume, 220) + 1))))  -> correlated (rank correlation 0.82 with MOM_LOWATTN); Rank IC [0.0253, 0.0271, 0.0117]; long bp [4.29, 4.44, -1.17]; turnover 0.007
  [N38] FROG_PAN_MOM = (rank(delay(ts_sum(returns, 220), 20)) + rank((sign(delay(ts_sum(returns, 220), 20)) * delay((ts_mean((returns > 0), 220) - ts_mean((returns < 0), 220)), 20))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0075, 0.0239, -0.0011]
  [N38] SMOOTH_MOM_LOWATTN = (rank((delay(ts_sum(returns, 200), 20) / (delay(ts_std(returns, 200), 20) + 1e-12))) - rank(ts_std(log((volume + 1)), 60)))  -> correlated (rank correlation 0.73 with DVOL_STABILITY60); Rank IC [0.0277, 0.034, 0.0021]; long bp [5.63, 14.42, -2.88]; turnover 0.006
  [N39] NONSPIKE_IDIO_MOM = delay(ts_sum(where((volume < (1.5 * ts_mean(volume, 20))), demean(returns), 0), 200), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.02, 0.0339, -0.0035]
  [N39] MOM_LOW_MKTCORR = (rank((delay(close, 20) / delay(close, 250))) - rank(ts_corr(returns, (returns - demean(returns)), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.0147, -0.0078]
  [N39] MOM_MINUS_SPIKE_IDIO = (rank(delay(ts_sum(demean(returns), 200), 20)) - rank(ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 60)))  -> unoriginal (structural similarity 0.93 with HIGHVOL_IDIO_RET_NEG60)
  [N40] MOM_VOLPEAK_AGE = (rank((delay(close, 20) / delay(close, 250))) - rank(ts_argmax(volume, 60)))  -> unoriginal (structural similarity 1.00 with DAYS_SINCE_VOLPEAK60)
  [N40] PRICEPEAK_MINUS_VOLPEAK120 = (ts_argmax(volume, 120) - ts_argmax(close, 120))  -> weak (mean |Rank IC| 0.0131 < 0.015); Rank IC [-0.01, -0.0222, -0.0072]
  [N40] VOLPEAK_AGE_SMOOTH_MOM = ((rank(delay(ts_sum(demean(returns), 120), 20)) - rank(ts_argmax(volume, 120))) - rank((ts_max(volume, 20) / (ts_mean(volume, 120) + 1))))  -> accepted; Rank IC [0.0217, 0.0324, 0.0176]; long bp [4.26, 9.89, -0.6]; turnover 0.025

== Your task (round 5) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N22: Stable, predictable liquidity attracts institutional holders, while erratic trading activity marks retail-driven speculation; the stability  | factors: ['-(ts_std(log((dollar_volume + 1)), 60))', '-((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1)))', '(ts_min(volume, 60) / (ts_mean(volume, 60) + 1))']
   - 1 x mutate N27: Commonality in liquidity: stocks whose trading volume moves with market-wide volume are held by herding retail flows and carry systematic li | factors: ['-(ts_corr(log((volume + 1)), (log((volume + 1)) - demean(log((volume + 1)))), 60))', '-(ts_corr(delta(log((volume + 1)), 1), (delta(log((volume + 1)), 1) - demean(delta(log((volume + 1)), 1))), 60))', '-(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60))']
   - 1 x mutate N18: Long-horizon momentum is strongest when it is accompanied by low or falling attention: winners that are not crowded (no turnover surge) cont | factors: ['(rank((delay(close, 20) / delay(close, 250))) - rank(log((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1)))))', '(((delay(close, 20) / delay(close, 120)) - 1) / (log((ts_mean(dollar_volume, 120) + 1)) + 1e-12))', '(((delay(close, 20) / delay(close, 250)) - 1) * rank(ts_mean((abs(returns) / (dollar_volume + 1)), 60)))']
   - 1 x crossover N40 x N28: [Attention peaks mark where mispricing starts unwinding; long-horizon winners whose last vo] x [Market co-movement measured only on high-volume days shows whether a stock's heavy trading]
   - 1 x crossover N22 x N18: [Stable, predictable liquidity attracts institutional holders, while erratic trading activi] x [Long-horizon momentum is strongest when it is accompanied by low or falling attention: win]
   - 1 x crossover N18 x N28: [Long-horizon momentum is strongest when it is accompanied by low or falling attention: win] x [Market co-movement measured only on high-volume days shows whether a stock's heavy trading]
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
