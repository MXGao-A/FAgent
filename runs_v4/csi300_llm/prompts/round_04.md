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

== Library: 32 factors in 16 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] RANGE = (high - low) / open | seed
        also: VOLATILITY5, VOLATILITY10, RET_VOL5
  [2] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0021] | long bp [2.7, 14.37, -3.3] | turnover 0.005
        also: MOM_LOWATTN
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
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Seed library holds 20 single-member Alpha158 families, all short-horizon (<=20d) price/volume ratios; nothing yet covers volume-price correlation, overnight gaps, liquidity, long-horizon momentum, lottery/skew, trend quality or 52-week anchoring, so round 1 explores those.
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
  N22 (explore, parent R, round 3): Stable, predictable liquidity attracts institutional holders, while erratic trading activity marks retail-driven specula | tried 3, accepted 2, best |IC| 0.0210
  N23 (explore, parent R, round 3): How the intraday session responds to the overnight gap reveals who sets prices: when gaps are continued intraday, overni | tried 3, accepted 0, best |IC| 0.0036
  N24 (explore, parent R, round 3): Stocks with frequent extreme daily moves (near limit-up or limit-down) are crash-prone, retail-crowded lottery names; a  | tried 3, accepted 0, best |IC| 0.0120
  N25 (mutate, parent N18, round 3): Attention shocks decay: after a volume peak, prices drift as the attention-driven mispricing unwinds, so the time since  | tried 3, accepted 1, best |IC| 0.0172
  N26 (mutate, parent N2, round 3): Instead of continuous momentum, information arrives in discrete events (large overnight gaps on heavy volume, such as ea | tried 3, accepted 1, best |IC| 0.0154
  N27 (mutate, parent N11, round 3): Commonality in liquidity: stocks whose trading volume moves with market-wide volume are held by herding retail flows and | tried 3, accepted 2, best |IC| 0.0209
  N28 (crossover, parent N11, round 3): Market co-movement measured only on high-volume days shows whether a stock's heavy trading is driven by market sentiment | tried 3, accepted 1, best |IC| 0.0183
  N29 (crossover, parent N2, round 3): Long-horizon momentum is driven by slow information diffusion, which happens on quiet days; momentum built from low-volu | tried 3, accepted 1, best |IC| 0.0169
  N30 (crossover, parent N2, round 3): The interaction between volume surprise and the next day's price direction, accumulated over a long horizon, separates i | tried 3, accepted 0, best |IC| 0.0095

== Ledger: 90 candidates: unstable 37, weak 29, accepted 12, short_only 5, correlated 4, invalid 2, unoriginal 1 ==

== Previous round (3) ==
  [N21] IDIO_SHARE60 = -((ts_std(demean(returns), 60) / (ts_std(returns, 60) + 1e-12)))  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [0.0182, 0.0058, 0.0059]
  [N21] IDIO_VOL_TREND20_120 = -((ts_std(demean(returns), 20) / (ts_std(demean(returns), 120) + 1e-12)))  -> short_only (top-quintile excess {'v2019': 0.5, 'v2020': -6.11, 'v2021': 0.9} bp/day: no long-side signal); Rank IC [0.0225, 0.0083, 0.0148]; long bp [0.5, -6.11, 0.9]; turnover 0.038
  [N21] IDIO_DOWNSIDE_SHARE60 = -((ts_std(min(demean(returns), 0), 60) / (ts_std(demean(returns), 60) + 1e-12)))  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC [-0.0167, -0.0039, -0.0117]
  [N22] DVOL_STABILITY60 = -(ts_std(log((dollar_volume + 1)), 60))  -> accepted; Rank IC [0.0256, 0.033, 0.0044]; long bp [2.48, 10.48, 0.82]; turnover 0.006
  [N22] DVOL_CV120 = -((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1)))  -> accepted; Rank IC [0.0218, 0.0341, 0.0042]; long bp [4.78, 9.62, 0.43]; turnover 0.003
  [N22] VOL_FLOOR_RATIO60 = (ts_min(volume, 60) / (ts_mean(volume, 60) + 1))  -> correlated (rank correlation 0.78 with DVOL_STABILITY60); Rank IC [0.0213, 0.0187, 0.009]; long bp [0.32, 3.47, 0.59]; turnover 0.017
  [N23] GAP_INTRA_CORR60 = ts_corr(log((open / delay(close, 1))), log((close / open)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0101, 0.002, -0.0038]
  [N23] UPGAP_FADE60 = ts_mean(where((open > delay(close, 1)), log((close / open)), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0097, 0.0088, -0.0099]
  [N23] DOWNGAP_RECOVERY60 = ts_mean(where((open < delay(close, 1)), ((close - low) / ((high - low) + 1e-12)), 0.5), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0073, 0.0065, -0.0069]
  [N24] TAIL_FREQ120 = -(ts_mean((abs(returns) > 0.05), 120))  -> weak (mean |Rank IC| 0.0120 < 0.015); Rank IC [0.0106, 0.0009, 0.0244]
  [N24] CRASH_FREQ250 = -(ts_mean((returns < -0.05), 250))  -> weak (mean |Rank IC| 0.0105 < 0.015); Rank IC [0.0052, 0.0026, 0.0236]
  [N24] TAIL_ASYM120 = (ts_mean((returns < -0.04), 120) - ts_mean((returns > 0.04), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.002, -0.0029, 0.0111]
  [N25] DAYS_SINCE_VOLPEAK60 = ts_argmax(volume, 60)  -> accepted; Rank IC [-0.0167, -0.0193, -0.0155]; long bp [3.98, 3.12, 3.55]; turnover 0.064
  [N25] VOLPEAK_SPIKE_DECAY = -((ts_max(volume, 20) / (ts_max(volume, 120) + 1)))  -> weak (mean |Rank IC| 0.0139 < 0.015); Rank IC [0.0134, 0.0129, 0.0154]
  [N25] ATTN_FADE_RET = (rank(-((ts_mean(volume, 10) / (ts_mean(volume, 60) + 1)))) + rank(ts_rank(close, 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0049, 0.0119, -0.0076]
  [N26] EVENT_GAP_DRIFT60 = ts_sum(where((volume > (2 * ts_mean(volume, 60))), log((open / delay(close, 1))), 0), 60)  -> weak (mean |Rank IC| 0.0014 < 0.015); Rank IC [-0.0003, -0.0038, -0.0002]
  [N26] EVENT_DAY_RET120 = delay(ts_sum(where((abs(returns) > (2 * ts_std(returns, 60))), returns, 0), 100), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0011, 0.0025, -0.0057]
  [N26] EVENT_HOLD_RATIO = (ts_sum(where((volume > (2 * ts_mean(volume, 60))), returns, 0), 60) - ts_sum(where((volume > (2 * ts_mean(volume, 60))), 0, returns), 60))  -> accepted; Rank IC [-0.0174, -0.0257, -0.0032]; long bp [3.66, 10.11, -3.91]; turnover 0.018
  [N27] VOL_COMMONALITY60 = -(ts_corr(log((volume + 1)), (log((volume + 1)) - demean(log((volume + 1)))), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.01, 0.0028, -0.0115]
  [N27] VOLCHG_COMMONALITY60 = -(ts_corr(delta(log((volume + 1)), 1), (delta(log((volume + 1)), 1) - demean(delta(log((volume + 1)), 1))), 60))  -> accepted; Rank IC [-0.0213, -0.0037, -0.0224]; long bp [-0.29, -1.94, 2.45]; turnover 0.014
  [N27] VOL_MKTRET_SENS60 = -(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60))  -> accepted; Rank IC [-0.0271, -0.0147, -0.021]; long bp [2.65, -0.39, 1.3]; turnover 0.022
  [N28] HIGHVOL_MKT_CORR60 = -(ts_corr(where((volume > ts_mean(volume, 20)), returns, 0), where((volume > ts_mean(volume, 20)), (returns - demean(returns)), 0), 60))  -> correlated (rank correlation 0.90 with MKT_CORR60); Rank IC [-0.0271, -0.0123, -0.0156]; long bp [4.42, -1.13, -1.26]; turnover 0.015
  [N28] QUIET_IDIO_RET60 = ts_mean(where((volume < ts_mean(volume, 20)), demean(returns), 0), 60)  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [0.0122, 0.0182, 0.0054]
  [N28] HIGHVOL_IDIO_RET_NEG60 = -(ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), demean(returns), 0), 60))  -> accepted; Rank IC [0.0215, 0.0139, 0.0106]; long bp [1.64, 1.11, -0.45]; turnover 0.015
  [N29] QUIET_MOM120_20 = delay(ts_sum(where((volume < ts_mean(volume, 20)), returns, 0), 100), 20)  -> accepted; Rank IC [0.0133, 0.0268, 0.0105]; long bp [0.03, 6.17, -2.33]; turnover 0.01
  [N29] QUIET_MINUS_LOUD_MOM250 = delay(ts_sum(where((volume < ts_mean(volume, 20)), returns, -(returns)), 230), 20)  -> invalid (look-back 270 > 252 days)
  [N29] QUIET_MOM_RANKED = (rank(delay(ts_sum(where((volume < ts_mean(volume, 60)), demean(returns), 0), 200), 20)) - rank((ts_mean(volume, 20) / (ts_mean(volume, 250) + 1))))  -> invalid (look-back 280 > 252 days)
  [N30] VOLSHOCK_FOLLOW120 = ts_mean(where((delay(volume, 1) > (1.5 * delay(ts_mean(volume, 20), 1))), (returns * sign(delay(returns, 1))), 0), 120)  -> weak (mean |Rank IC| 0.0045 < 0.015); Rank IC [-0.0031, -0.0086, -0.0017]
  [N30] HIGHVOL_SIGNED_RET120_20 = -(delay(ts_sum(where((volume > ts_mean(volume, 20)), returns, -(returns)), 100), 20))  -> weak (mean |Rank IC| 0.0080 < 0.015); Rank IC [0.0084, 0.008, 0.0076]
  [N30] VOLSHOCK_REVERSAL60 = (-(ts_sum(where((volume > (2 * ts_mean(volume, 60))), demean(returns), 0), 60)) + rank(ts_mean(returns, 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0025, 0.0253, 0.0058]

== Your task (round 4) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N22: Stable, predictable liquidity attracts institutional holders, while erratic trading activity marks retail-driven speculation; the stability  | factors: ['-(ts_std(log((dollar_volume + 1)), 60))', '-((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1)))', '(ts_min(volume, 60) / (ts_mean(volume, 60) + 1))']
   - 1 x mutate N27: Commonality in liquidity: stocks whose trading volume moves with market-wide volume are held by herding retail flows and carry systematic li | factors: ['-(ts_corr(log((volume + 1)), (log((volume + 1)) - demean(log((volume + 1)))), 60))', '-(ts_corr(delta(log((volume + 1)), 1), (delta(log((volume + 1)), 1) - demean(delta(log((volume + 1)), 1))), 60))', '-(ts_corr(log((volume + 1)), abs((returns - demean(returns))), 60))']
   - 1 x mutate N18: Long-horizon momentum is strongest when it is accompanied by low or falling attention: winners that are not crowded (no turnover surge) cont | factors: ['(rank((delay(close, 20) / delay(close, 250))) - rank(log((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1)))))', '(((delay(close, 20) / delay(close, 120)) - 1) / (log((ts_mean(dollar_volume, 120) + 1)) + 1e-12))', '(((delay(close, 20) / delay(close, 250)) - 1) * rank(ts_mean((abs(returns) / (dollar_volume + 1)), 60)))']
   - 1 x crossover N18 x N2: [Long-horizon momentum is strongest when it is accompanied by low or falling attention: win] x [Intermediate and long-horizon momentum, skipping the most recent month, captures slow info]
   - 1 x crossover N18 x N28: [Long-horizon momentum is strongest when it is accompanied by low or falling attention: win] x [Market co-movement measured only on high-volume days shows whether a stock's heavy trading]
   - 1 x crossover N25 x N2: [Attention shocks decay: after a volume peak, prices drift as the attention-driven misprici] x [Intermediate and long-horizon momentum, skipping the most recent month, captures slow info]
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
