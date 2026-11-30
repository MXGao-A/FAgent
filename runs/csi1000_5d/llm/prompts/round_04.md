You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 1000, rebalance every 5 days, replacing up to 10 names,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 1000 members on each day (point-in-time), daily bars.
- Target: return from the OPEN of day t+1 to the close of day t+5 (5 trading days held), from factors known at the close of day t.
- Data shown to you: up to the end of 2021; Y1, Y2, Y3 are 2019, 2020, 2021. Later periods exist and are never shown
  to you or used to make decisions.
- A candidate joins the library if ALL hold:
  * formula size <= 40 nodes, depth <= 8, look-back <= 252 days, no over-used sub-formula (listed);
  * structural similarity to every library factor < 0.9 (no re-parameterised copies);
  * single-factor Rank IC has the same sign in Y1, Y2, Y3 and mean magnitude >= 0.015;
  * long side works: after flipping the factor to its predictive sign, the top 20% of stocks beat the day's average on
    average over Y1-Y3 (reported as "long bp", basis points per day);
  * it adds information beyond what the model already has: its daily rank is regressed on the principal components of
    the 158 standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position,
    price-volume correlations over 5-60 days) and on every factor already in the library; the residual's Rank IC
    ("residual IC") must have the factor's sign in Y1, Y2 and Y3 and average >= 0.005.
  Candidates that pass join strongest residual first, each one entering the regression before the next is tested.
  Most formulas that look good on their own fail here because the standard features already contain them: aim for
  information those features do not represent (other time scales, event flags, market-relative behaviour, interactions).


== Factor expression language ==
FIELDS (daily, per stock; prices and volume are split- and dividend-adjusted)
  open, high, low, close, volume, returns (close-to-close), vwap (volume-weighted average price),
  dollar_volume (traded value)
  limit_up, limit_down   1 if the stock closed at its daily price limit (10%, 20% for ChiNext / STAR), else 0
  suspended              1 if the stock did not trade that day, else 0
  age                    trading days since the stock's first trade
MARKET FIELDS (one value per day, the same for every stock; combine with stock fields, e.g. ts_corr)
  mkt_ret                equal-weighted average return of the pool's members
  mkt_breadth            fraction of the pool's members that rose
  index_ret              return of the pool's benchmark index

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

== Library: 26 factors in 14 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [2] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] IDIO_VOL60 = ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60) | Rank IC [-0.0562, -0.0557, -0.0573] | long bp [5.28, 7.51, 11.13] | turnover 0.004 | residual IC [-0.024, -0.031, -0.0127]
  [1] CORR_INDEX120 = ts_corr(returns, index_ret, 120) | Rank IC [0.0486, 0.0243, 0.0388] | long bp [15.32, -0.23, 34.51] | turnover 0.005 | residual IC [0.0147, 0.0002, 0.015]
  [1] SPIKE_DAY_RET60 = ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60) | Rank IC [-0.0452, -0.0392, -0.0457] | long bp [9.21, -6.47, 11.37] | turnover 0.019 | residual IC [-0.0007, -0.0086, -0.0142]
  [1] HIGHDV_INTRA20 = ts_sum(where((dollar_volume > ts_mean(dollar_volume, 20)), ((close / open) - 1), 0), 20) | Rank IC [-0.0706, -0.0323, -0.0406] | long bp [26.91, 0.58, 0.21] | turnover 0.057 | residual IC [-0.0092, -0.0061, -0.0071]
  [1] VOL_SPIKE_AGE60 = ts_argmax(volume, 60) | Rank IC [-0.0454, -0.0179, -0.0287] | long bp [15.74, -4.47, 3.68] | turnover 0.061 | residual IC [-0.0123, -0.005, -0.0016]
  [1] LOGDV_WEIGHTED_EXRET60 = ((ts_sum(((returns - mkt_ret) * log((dollar_volume + 1))), 60) / (ts_sum(log((dollar_volume + 1)), 60) + 1e-12)) - ts_mean((returns - mkt_ret), 60)) | Rank IC [-0.0554, -0.0424, -0.0509] | long bp [6.86, 1.59, 8.38] | turnover 0.026 | residual IC [-0.0079, -0.0028, -0.0068]

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Root holds only the 20 short-horizon (1-20 day) Alpha158 seeds on price, volume ratio, range and price position; no evidence yet beyond them, so round 1 spreads over event flags, gaps, liquidity, market-relative, long-horizon and distribution-shape mechanisms that the seeds and Alpha158 PCs do not r
  N1 (explore, parent R, round 1): Price-limit events (limit-up closes, failed limit-up touches, limit-down closes) mark speculative attention and supply-d | tried 3, accepted 0, best |IC| 0.0441
      notes: Limit-event counts have strong, sign-stable negative IC (-0.04 to -0.07) but are absorbed by Alpha158 short-term momentum/volatility (residual IC mixed sign) or only work on the short side; raw counts mostly re-express recent extreme returns.
  N2 (explore, parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor groups, and their persis | tried 3, accepted 0, best |IC| 0.0324
      notes: Overnight/intraday split is unstable at 20-60 days (IC sign flips) and the intraday-minus-overnight spread is short-only; the overnight leg alone carries little stable cross-sectional information.
  N3 (explore, parent R, round 1): Liquidity level and liquidity trends earn a premium: illiquid stocks and stocks whose traded value is drying up relative | tried 3, accepted 0, best |IC| 0.0353
      notes: Liquidity level and trend give sign-stable IC (-0.01 to -0.05) but no long-side edge and are largely captured by Alpha158 volume features; liquidity needs to be conditioned on something else to help picking winners.
  N4 (explore, parent R, round 1): Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low- | tried 3, accepted 2, best |IC| 0.0226
      notes: Most productive node: IDIO_VOL60 (residual IC -0.024/-0.031/-0.013) and CORR_INDEX120 (residual IC barely positive in 2020) joined; plain beta is unstable, so co-movement structure at 60-120 days is informative while beta level is not.
  N5 (explore, parent R, round 1): Long-horizon (6-12 month) trend and price position carry information beyond the 5-60 day Alpha158 window. | tried 3, accepted 0, best |IC| 0.0126
      notes: 6-12 month momentum, 250-day price position and trend R-squared all flip sign across years; long-horizon trend level is not a stable signal in CSI 1000.
  N6 (explore, parent R, round 1): The shape of the return distribution (extreme daily gains, skewness, downside asymmetry) captures lottery preference, wh | tried 3, accepted 0, best |IC| 0.0504
      notes: MAX_RET20 has strong negative IC (-0.04 to -0.06) but is short-only; skew and downside asymmetry are redundant with Alpha158 volatility features; lottery effect is real but sits on the short side.
  N7 (explore, parent R, round 1): How volume aligns with price moves and with the VWAP reveals whether trading is informed accumulation or noisy speculati | tried 3, accepted 0, best |IC| 0.0269
      notes: Volume-price alignment and VWAP deviation are weak or redundant; up-day volume share is short-only; short-window volume-price interactions are already spanned by Alpha158 CORR/CORD features.
  N8 (explore, parent R, round 1): Average intraday bar structure over a month (where the close and VWAP sit in the daily range, how long upper shadows are | tried 3, accepted 0, best |IC| 0.0072
      notes: Monthly-average bar structure (close location, upper shadow, VWAP position) is weak and sign-unstable; this direction looks exhausted.
  N9 (explore, parent R, round 1): Behaviour relative to the market in specific market states (down days, broad rallies) and consistency of beating the mar | tried 3, accepted 0, best |IC| 0.0205
      notes: Market-state-conditional relative returns have negative IC but are short-only or redundant with reversal; conditioning plain excess returns on market states adds little.
  N10 (explore, parent R, round 1): Volatility regime shifts (recent volatility or range versus a longer baseline) and listing age signal changing uncertain | tried 3, accepted 0, best |IC| 0.0293
      notes: Volatility/range regime ratios are sign-stable negative but short-only; listing age is just below the IC threshold (0.014) with rising strength, suggesting a weak but persistent age effect.
  N11 (explore, parent R, round 2): Small caps respond to market-wide news with a delay; stocks whose returns load on yesterday's market move (slow informat | tried 3, accepted 0, best |IC| 0.0113
      notes: Lagged market response is not stable: lag correlation and lag beta flip sign; DELAY_SHARE120 has a stable negative IC but its residual mostly duplicates CORR_INDEX120 and flips in 2021. Delayed reaction adds little beyond contemporaneous co-movement.
  N12 (explore, parent R, round 2): Investors under-react to information that arrives in many small steps (frog-in-the-pan) and over-react to discrete jumps | tried 3, accepted 0, best |IC| 0.0155
      notes: Frog-in-the-pan and path-efficiency measures flip sign across years; up-streak share is short-only. Information discreteness does not give a stable signal in CSI 1000.
  N13 (explore, parent R, round 2): Retail attention in small caps is driven by market-wide sentiment; stocks whose trading activity surges with market brea | tried 3, accepted 0, best |IC| 0.0161
      notes: Activity-sentiment co-movement is weak: the volume-breadth correlation flips in 2021, and the dollar-volume/|mkt| correlation and excess-return autocorrelation have a stable IC but residual IC below 0.005 with one year at about zero.
  N14 (explore, parent R, round 2): Volume-price relations at long horizons (4-12 months) capture accumulation and distribution by slower investors, distinc | tried 3, accepted 0, best |IC| 0.0158
      notes: Long-horizon price-volume correlations are unstable or redundant; TURN_RANK250 was invalid because its look-back exceeded 252. Slow accumulation/distribution measured by correlation does not add information.
  N15 (mutate, parent N4, round 2): Instead of return beta, commonality in volatility and trading activity with the market (range and volume reacting to mar | tried 3, accepted 0, best |IC| 0.0179
      notes: Range and volume commonality with market moves has a positive IC but no long side and is absorbed by Alpha158 volatility; co-crash counts are unstable. Volatility commonality is not a substitute for return co-movement.
  N16 (mutate, parent N6, round 2): Attention-driven lottery demand shows up in the distribution of trading activity (volume spikes and their skew) rather t | tried 3, accepted 0, best |IC| 0.0240
      notes: Volume-distribution shape (skew, peak/median) is unstable; the dollar-volume quantile gap has a strong IC and long side in 2019-2020 but fades in 2021, and its residual flips sign, so it is mostly a liquidity-volatility proxy.
  N17 (mutate, parent N1, round 2): Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attent | tried 3, accepted 2, best |IC| 0.0093
      notes: Productive: VOL_SPIKE_AGE60 and SPIKE_DAY_RET60 joined, both negative (recent spikes and spike-day outperformance reverse); dry-up counts are unstable. Event timing and event-day returns carry information the ratios do not.
  N18 (crossover, parent N4, round 2): Price-limit and jump events are informative mainly when they are idiosyncratic: a limit-up on a down-market day is genui | tried 3, accepted 0, best |IC| 0.0046
      notes: Idiosyncratic limit/jump events keep a strong negative IC but are redundant after the library, and limit counts give no long-side measurement (too many ties at zero); continuous measures are needed.
  N19 (crossover, parent N3, round 2): Overnight and intraday returns mean different things depending on liquidity: overnight gaps on thin trading are noise th | tried 3, accepted 1, best |IC| 0.0159
      notes: HIGHDV_INTRA20 joined (intraday gains on heavy trading reverse); gap-based measures fail (short-only or unstable) and the gap sub-formula is now banned. The intraday leg conditioned on liquidity is the working ingredient.
  N20 (crossover, parent N6, round 2): Lottery demand in A-shares is expressed mostly overnight (retail orders at the open), so the shape of the overnight-gap  | tried 3, accepted 0, best |IC| 0.0247
      notes: Overnight-gap distribution shape is weak (|IC| < 0.015) or short-only; the lottery effect does not sit in overnight gaps.
  N21 (explore, parent R, round 3): Price efficiency at the weekly scale (variance ratios, intraday noise relative to close-to-close volatility) separates s | tried 3, accepted 0, best |IC| 0.0095
  N22 (explore, parent R, round 3): How returns are spread across heavy and light trading days matters: a gain on quiet days is a slow, uncontested drift, w | tried 3, accepted 1, best |IC| 0.0058
  N23 (explore, parent R, round 3): The elasticity of trading activity to price moves (how much volume a given move draws, and whether up moves or down move | tried 3, accepted 0, best |IC| 0.0159
  N24 (explore, parent R, round 3): Behaviour in cross-sectional rank space, free of return magnitude (average daily rank, rank instability, drift in traded | tried 3, accepted 0, best |IC| 0.0337
  N25 (mutate, parent N4, round 3): Instead of loading on the market, the loading on within-pool style spreads (cap-weighted index versus equal-weighted poo | tried 3, accepted 0, best |IC| 0.0096
  N26 (mutate, parent N17, round 3): Trading interruptions and long-range price extremes are non-volume events: suspensions (and the repricing on resumption) | tried 3, accepted 0, best |IC| 0.0073
  N27 (mutate, parent N19, round 3): Within-day timing of trading pressure (close versus VWAP weighted by traded value), intraday co-movement with the market | tried 3, accepted 0, best |IC| 0.0173
  N28 (crossover, parent N19, round 3): Lottery demand shows up as extreme gains conditioned on liquidity: extreme gains on thin trading are noise, extreme intr | tried 3, accepted 0, best |IC| 0.0493
  N29 (crossover, parent N17, round 3): Price-limit events mean different things depending on the volume around them: a limit-up sealed on light volume shows on | tried 3, accepted 0, best |IC| 0.0287
  N30 (crossover, parent N17, round 3): Volume confirmation of the tails of the return distribution matters: extreme gains on abnormal volume are lottery chasin | tried 3, accepted 0, best |IC| 0.0035

== Over-used sub-formulas (rejected) ==
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  log((volume + 1))

== Ledger: 90 candidates: unstable 27, redundant 24, short_only 18, weak 11, accepted 6, unoriginal 2, invalid 1, empty 1 ==

== Previous round (3) ==
  [N21] VR5_60 = (ts_std(delta(log(close), 5), 60) / ((ts_std(returns, 60) * 2.236) + 1e-12))  -> weak (mean |Rank IC| 0.0058 < 0.015); Rank IC [0.0006, 0.0086, 0.0083]
  [N21] NOISE_RATIO20 = (ts_mean(log((high / low)), 20) / (ts_std(returns, 20) + 1e-12))  -> weak (mean |Rank IC| 0.0095 < 0.015); Rank IC [0.0077, 0.0092, 0.0116]
  [N21] WEEKLY_AUTOCORR120 = ts_corr(delta(log(close), 5), delay(delta(log(close), 5), 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0014, 0.0008, -0.005]
  [N22] VW_MOM_GAP20 = ((ts_sum((returns * volume), 20) / (ts_sum(volume, 20) + 1)) - ts_mean(returns, 20))  -> redundant (residual IC [0.0018, -0.0007, -0.0044] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0534, -0.0205, -0.0317]; long bp [17.71, -11.48, -1.12]; turnover 0.071
  [N22] QUIET_DAY_EXRET60 = ts_sum(where((volume < ts_median(volume, 60)), (returns - mkt_ret), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0044, 0.0214, -0.0131]
  [N22] LOGDV_WEIGHTED_EXRET60 = ((ts_sum(((returns - mkt_ret) * log((dollar_volume + 1))), 60) / (ts_sum(log((dollar_volume + 1)), 60) + 1e-12)) - ts_mean((returns - mkt_ret), 60))  -> accepted; Rank IC [-0.0554, -0.0424, -0.0509]; long bp [6.86, 1.59, 8.38]; turnover 0.026; residual IC [-0.0079, -0.0028, -0.0068]
  [N23] VOL_ABSEXRET_CORR60 = ts_corr(log((volume + 1)), abs((returns - mkt_ret)), 60)  -> weak (mean |Rank IC| 0.0122 < 0.015); Rank IC [-0.0162, -0.0067, -0.0136]
  [N23] VOL_UPDOWN_ASYM60 = (ts_corr(log((volume + 1)), max(returns, 0), 60) - ts_corr(log((volume + 1)), max(-(returns), 0), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0212, 0.0046, -0.0312]
  [N23] AMIHUD_SHIFT20_120 = (log(((ts_mean(abs(returns), 20) / (ts_mean(dollar_volume, 20) + 1)) + 1e-12)) - log(((ts_mean(abs(returns), 120) / (ts_mean(dollar_volume, 120) + 1)) + 1e-12)))  -> redundant (residual IC [-0.0059, -0.0043, 0.0113] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0267, 0.016, 0.0495]; long bp [3.99, -13.32, 10.59]; turnover 0.015
  [N24] RANK_RET_MEAN60 = ts_mean(rank(returns), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0125, 0.0124, -0.0238]
  [N24] RANK_RET_STD60 = ts_std(rank(returns), 60)  -> redundant (residual IC [0.0056, -0.005, -0.0088] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0409, -0.0431, -0.0544]; long bp [1.29, 1.49, 6.79]; turnover 0.004
  [N24] RANK_DV_SLOPE60 = ts_slope(rank(dollar_volume), 60)  -> short_only (top-quintile excess {'y2019': 0.08, 'y2020': -18.05, 'y2021': 7.84} bp/day: no long-side signal); Rank IC [-0.04, -0.0137, -0.0475]; long bp [0.08, -18.05, 7.84]; turnover 0.009
  [N25] SIZE_STYLE_CORR120 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.026, 0.0073, -0.0106]
  [N25] SIZE_STYLE_BETA60 = (ts_cov((returns - mkt_ret), (index_ret - mkt_ret), 60) / ((ts_std((index_ret - mkt_ret), 60) * ts_std((index_ret - mkt_ret), 60)) + 1e-12))  -> weak (mean |Rank IC| 0.0096 < 0.015); Rank IC [0.0147, 0.013, 0.0011]
  [N25] BREADTH_EXCESS_CORR120 = ts_corr((returns - mkt_ret), mkt_breadth, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0026, -0.0264, 0.0027]
  [N26] SUSP_COUNT120 = ts_sum(suspended, 120)  -> weak (mean |Rank IC| 0.0073 < 0.015); Rank IC [-0.015, -0.0029, -0.0039]
  [N26] RESUME_EXRET60 = ts_sum(where((delay(suspended, 1) > 0), (returns - mkt_ret), 0), 60)  -> empty (constant or mostly missing on the training period)
  [N26] EXTREME_TIMING120 = (ts_argmin(close, 120) - ts_argmax(close, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0068, -0.0162, 0.0284]
  [N27] CLOSE_VWAP_DV10 = (ts_sum((((close - vwap) / vwap) * dollar_volume), 10) / (ts_sum(dollar_volume, 10) + 1))  -> short_only (top-quintile excess {'y2019': 0.95, 'y2020': -10.64, 'y2021': 8.45} bp/day: no long-side signal); Rank IC [-0.0283, -0.0039, -0.0198]; long bp [0.95, -10.64, 8.45]; turnover 0.148
  [N27] INTRA_MKT_CORR60 = ts_corr(((close - open) / open), mkt_ret, 60)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N27] INTRA_VAR_SHARE60 = (ts_std(((close - open) / open), 60) / (ts_std(returns, 60) + 1e-12))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N28] THIN_MAX_RET20 = ts_max(where((dollar_volume < ts_mean(dollar_volume, 20)), returns, 0), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0109, -0.0018, -0.0276]
  [N28] HIGHDV_MAX_INTRA20 = ts_max(where((dollar_volume > ts_mean(dollar_volume, 20)), ((close / open) - 1), 0), 20)  -> short_only (top-quintile excess {'y2019': 9.51, 'y2020': -8.23, 'y2021': -3.58} bp/day: no long-side signal); Rank IC [-0.0566, -0.0417, -0.0495]; long bp [9.51, -8.23, -3.58]; turnover 0.048
  [N28] ILLIQ_PEAK_RATIO20 = (ts_max((abs(returns) / (dollar_volume + 1)), 20) / (ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-12))  -> weak (mean |Rank IC| 0.0067 < 0.015); Rank IC [-0.0161, -0.0027, -0.0013]
  [N29] LU_VOLUME_SHARE60 = (ts_sum((limit_up * volume), 60) / (ts_sum(volume, 60) + 1))  -> redundant (residual IC [-0.0096, -0.0083, 0.0041] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0544, -0.0498, -0.0372]; long bp [nan, 75.19, nan]; turnover 0.015
  [N29] LU_QUIET_MINUS_SPIKE60 = (ts_sum((limit_up * (volume < ts_mean(volume, 60))), 60) - ts_sum((limit_up * (volume > (2 * ts_mean(volume, 60)))), 60))  -> short_only (top-quintile excess {'y2019': -15.65, 'y2020': -28.16, 'y2021': 3.25} bp/day: no long-side signal); Rank IC [0.0261, 0.0335, 0.0264]; long bp [-15.65, -28.16, 3.25]; turnover 0.016
  [N29] LIMIT_VOLSPIKE_AGE60 = ts_argmax((((limit_up + limit_down) + 1) * volume), 60)  -> redundant (residual IC [0.0017, 0.0056, 0.0036] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0426, -0.0163, -0.0259]; long bp [15.35, -2.08, 2.82]; turnover 0.062
  [N30] TOPRET_VOLCONF60 = ts_sum(where((returns > ts_quantile(returns, 60, 0.9)), log(((volume + 1) / (ts_mean(volume, 60) + 1))), 0), 60)  -> redundant (residual IC [-0.0008, -0.0014, -0.0065] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0352, -0.0295, -0.0496]; long bp [7.58, -5.63, 14.1]; turnover 0.01
  [N30] BOTRET_CAPITULATION60 = ts_sum(where((returns < ts_quantile(returns, 60, 0.1)), log(((volume + 1) / (ts_mean(volume, 60) + 1))), 0), 60)  -> redundant (residual IC [-0.0005, -0.0067, 0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.014, -0.0266, -0.0299]; long bp [-2.73, -5.38, 9.87]; turnover 0.011
  [N30] QUIET_BIGUP60 = ts_sum(((returns > 0.05) * (volume < ts_mean(volume, 60))), 60)  -> redundant (residual IC [-0.0101, -0.0059, 0.0042] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0285, -0.0235, -0.0132]; long bp [nan, nan, nan]; turnover 0.014

== Your task (round 4) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N19: Overnight and intraday returns mean different things depending on liquidity: overnight gaps on thin trading are noise that reverses, while i | factors: ['ts_mean((abs(((open / delay(close, 1)) - 1)) / (dollar_volume + 1)), 20)', 'ts_corr(((open / delay(close, 1)) - 1), log(((volume + 1) / (ts_mean(volume, 20) + 1))), 60)', 'ts_sum(where((dollar_volume > ts_mean(dollar_volume, 20)), ((close / open) - 1), 0), 20)']
   - 1 x crossover N19 x N28: [Overnight and intraday returns mean different things depending on liquidity: overnight gap] x [Lottery demand shows up as extreme gains conditioned on liquidity: extreme gains on thin t]
   - 1 x crossover N19 x N22: [Overnight and intraday returns mean different things depending on liquidity: overnight gap] x [How returns are spread across heavy and light trading days matters: a gain on quiet days i]
   - 1 x crossover N6 x N28: [The shape of the return distribution (extreme daily gains, skewness, downside asymmetry) c] x [Lottery demand shows up as extreme gains conditioned on liquidity: extreme gains on thin t]
   - explore: a new mechanism that no family in the library covers (parent "R").
   - mutate (orthogonal): read the given node's hypothesis and factors, then propose a DIFFERENT market mechanism
     that uses different fields or a different time scale, so that its factors are unlikely to correlate with the
     parent's. Do not re-parameterise the parent.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Look at the library table: full families (original rule) are closed; under-represented themes (for example volume-price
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
