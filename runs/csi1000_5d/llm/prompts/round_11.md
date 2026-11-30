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

== Library: 39 factors in 27 families (family size, representative, stats) ==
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
  [1] RANGE_VOLVOL60 = (ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-12)) | Rank IC [-0.0515, -0.0423, -0.0077] | long bp [30.76, 18.62, 15.48] | turnover 0.013 | residual IC [-0.02, -0.0162, -0.0067]
  [1] LOTTERY_X_ATTENTION20 = (rank(ts_max(returns, 20)) * rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 120) + 1)))) | Rank IC [-0.034, -0.0144, -0.0099] | long bp [11.59, -3.94, 5.31] | turnover 0.053 | residual IC [-0.0153, -0.0071, -0.0007]
  [1] CORR_DECOUPLE20_120 = (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120)) | Rank IC [0.0491, 0.0274, 0.0289] | long bp [17.71, -3.37, 20.66] | turnover 0.054 | residual IC [0.0039, 0.015, 0.0035]
  [1] DRAWDOWN_DEPTH120 = ts_min((close / ts_max(close, 60)), 60) | Rank IC [0.0216, 0.0322, 0.0007] | long bp [-4.84, 18.28, -13.4] | turnover 0.004 | residual IC [0.0126, 0.0093, 0.0019]
  [1] LONG_REVERSAL_60_250 = -(((delay(close, 60) / delay(close, 250)) - 1)) | Rank IC [-0.0108, -0.0326, -0.0159] | long bp [6.69, 25.75, 15.33] | turnover 0.007 | residual IC [-0.0098, -0.0222, -0.0293]
  [1] DV_LEVEL_NEG60 = -(log((ts_mean(dollar_volume, 60) + 1))) | Rank IC [0.0309, 0.0323, 0.0357] | long bp [5.75, 7.06, 6.33] | turnover 0.0 | residual IC [0.0095, 0.0138, 0.0103]
  [1] LIMITUP_COUNT250_NEG = -(ts_sum(limit_up, 250)) | Rank IC [0.05, 0.0554, 0.0277] | long bp [6.95, 14.3, 5.07] | turnover 0.002 | residual IC [0.0156, 0.0189, 0.012]
  [1] SPIKE_CAPITULATION60 = -((ts_min(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60) / (ts_std(returns, 120) + 1e-06))) | Rank IC [-0.0219, -0.0334, -0.0233] | long bp [6.44, 20.0, 9.16] | turnover 0.021 | residual IC [-0.003, -0.0113, -0.0008]
  [1] RANK_RET_STD60_NEG = -(ts_std(rank(returns), 60)) | Rank IC [0.0409, 0.0431, 0.0544] | long bp [1.29, 1.49, 6.79] | turnover 0.004 | residual IC [0.0021, 0.0112, 0.0126]
  [1] CLOSE_VWAP_GAP60_NEG = -(ts_mean(((close - vwap) / vwap), 60)) | Rank IC [0.0362, 0.0009, 0.0288] | long bp [23.84, -5.76, 18.91] | turnover 0.018 | residual IC [0.0135, 0.001, 0.0016]
  [1] LOSER_VOLUME_REVIVAL = where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0) | Rank IC [-0.0299, -0.0246, -0.0166] | long bp [2.28, 117.39, 28.74] | turnover 0.069 | residual IC [-0.0045, -0.0019, -0.0095]
  [1] LONG_QUIET_DRIFT_NEG = -(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20)) | Rank IC [-0.0279, -0.0319, -0.0085] | long bp [1.87, 9.51, -1.46] | turnover 0.006 | residual IC [-0.0016, -0.0027, -0.0123]
  [1] RANK_LOWQ120 = ts_quantile(rank(returns), 120, 0.1) | Rank IC [0.0328, 0.037, 0.0347] | long bp [-0.28, 9.67, -8.7] | turnover 0.004 | residual IC [0.0072, 0.0074, 0.0031]

== Hypothesis tree (most recent 40 nodes) ==
  N61 (explore, parent R, round 7): Persistent intraday rejection at the highs (long upper shadows) over a quarter reveals overhead supply, while persistent | tried 3, accepted 0, best |IC| 0.0389
      notes: Upper-shadow and shadow-imbalance means have stable positive IC (0.03-0.04) but the top quintile underperforms every year; close location flips sign. Quarterly shadow structure is short-only.
  N62 (explore, parent R, round 7): Price-limit history over a year is a slow speculation and distress label: stocks that repeatedly hit limit-up attract lo | tried 3, accepted 1, best |IC| 0.0155
      notes: LIMITUP_COUNT250_NEG joined with stable residual IC (0.012-0.019) and a long side every year; limit-down counts are redundant and the limit activity ratio flips. Limit-up history is the working ingredient, so other A-share limit events are worth testing.
  N63 (explore, parent R, round 7): Slow information diffusion: stocks whose prices respond to market news with a lag (high correlation with yesterday's mar | tried 3, accepted 0, best |IC| 0.0108
      notes: Lagged correlations with market or index flip sign in 2021; excess-return autocorrelation has stable IC but its residual is absorbed. Slow diffusion via lagged market correlation is not a stable signal.
  N64 (explore, parent R, round 7): Path efficiency at the quarterly scale: a 60-day move achieved with little back-and-forth (high efficiency ratio) reflec | tried 3, accepted 0, best |IC| 0.0241
      notes: Efficiency ratio and signed trend R2 have negative IC but are redundant with Alpha158 momentum features and the long side fails in 2020; excess-return efficiency flips. Path efficiency repeats momentum.
  N65 (mutate, parent N4, round 7): Instead of return co-movement with the market, commonality in trading activity matters: stocks whose turnover and range  | tried 3, accepted 0, best |IC| 0.0223
      notes: Turnover commonality with breadth or |mkt_ret| flips in 2021; range-|index| correlation is stable but its 2021 residual is negative. Activity commonality is not robust.
  N66 (mutate, parent N17, round 7): Instead of the stock's own volume events, market-breadth extremes are events: how a stock behaves on panic days (almost  | tried 3, accepted 0, best |IC| 0.0083
      notes: Breadth-extreme-day excess returns are weak or sign-unstable in all three variants; market panic/euphoria conditioning does not help (consistent with N36).
  N67 (mutate, parent N35, round 7): Frog-in-the-pan: information that arrives continuously in many small steps is under-reacted to, while the same return fr | tried 3, accepted 0, best |IC| 0.0266
      notes: Frog-in-the-pan continuation has positive IC but no 2020 long side; continuous-momentum rank product and median excess return flip. Information continuity does not give a stable long side.
  N68 (crossover, parent N17, round 7): Long-run reversal is strongest when attention has collapsed: annual losers whose trading has dried up are neglected and  | tried 3, accepted 0, best |IC| 0.0086
      notes: Long-loser x neglect rank product is weak (|IC| 0.009); the two other formulas were invalid because nested windows exceeded 252 days. Nested look-backs must be summed.
  N69 (crossover, parent N35, round 7): Overnight and intraday legs couple to the market differently: stocks whose overnight gaps are driven by market news but  | tried 3, accepted 0, best |IC| 0.0147
      notes: Gap-market correlations are weak (|IC| < 0.015) and gap-share correlation is redundant; overnight coupling to the market adds nothing.
  N70 (crossover, parent N17, round 7): Volume-confirmed extremes scaled by normal risk carry the long side in capitulation: a large risk-scaled loss on a volum | tried 3, accepted 1, best |IC| 0.0172
      notes: SPIKE_CAPITULATION60 joined (long side 6-20 bp, residual weak in 2019/2021); attention-jump counts are redundant and max return per attention is short-only. Volume-confirmed downside, not upside, carries the long side.
  N71 (explore, parent R, round 8): Failed limit-up attempts (intraday touches near the limit that close below it) mark speculative buying that met supply,  | tried 3, accepted 0, best |IC| 0.0007
      notes: Failed limit-up counts and give-back have stable positive IC (0.033-0.050) but residual IC is ~0 and the long side fails in 2021; they are absorbed by LIMITUP_COUNT250_NEG plus Alpha158 volatility. Limit-rescue counts are sparse (nan long side).
  N72 (explore, parent R, round 8): Where the close sits relative to the day's VWAP measures end-of-session pressure: persistent closes above VWAP reflect l | tried 3, accepted 1, best |IC| 0.0104
      notes: CLOSE_VWAP_GAP60_NEG joined (long side 19-24 bp in 2019/2021, weak 2020); dollar-volume share below VWAP flips sign and the short-vs-long VWAP shock is redundant. The level of close versus VWAP works, its changes do not.
  N73 (explore, parent R, round 8): A stock's daily cross-sectional rank strips out market-wide moves; the dispersion and tail asymmetry of that rank over m | tried 3, accepted 1, best |IC| 0.0132
      notes: RANK_RET_STD60_NEG joined with stable IC (0.041-0.054) and rising residual; rank tail asymmetry and rank return-volume correlation flip sign. Dispersion of cross-sectional rank is the working ingredient.
  N74 (explore, parent R, round 8): How concentrated a stock's trading value is within a few days (episodic bursts versus steady flow) measures event-driven | tried 3, accepted 0, best |IC| 0.0263
      notes: Trading-value concentration (peak share, skew, tail spread) is strong in 2019-2020 but fades or flips in 2021; the tail spread is redundant. Episodic trading is not stable after 2020.
  N75 (mutate, parent N4, round 8): Instead of exposure to the pool's average return, exposure to the cap-weighted-versus-equal-weighted style spread, to ma | tried 3, accepted 0, best |IC| 0.0149
      notes: Style-spread beta, breadth correlation and bear-regime excess returns all flip sign; exposure to style or regime is not a stable signal in CSI 1000.
  N76 (mutate, parent N17, round 8): Instead of volume spikes, information that arrives on quiet, below-average-volume days is under-reacted to, and price mo | tried 3, accepted 0, best |IC| 0.0068
      notes: Quiet-day excess return and abs-move/volume correlation flip; quiet-day range share has IC but its residual flips in 2020. Quiet-day information is only useful when delayed and long-horizon (see N80).
  N77 (mutate, parent N35, round 8): Instead of changes in return co-movement, migration of a stock's cross-sectional liquidity rank and the gap between its  | tried 3, accepted 0, best |IC| 0.0017
      notes: Liquidity-rank slope and rank volatility have positive IC but residual flips sign; range-minus-liquidity rank flips. Liquidity rank migration is already in DV_LEVEL_NEG60 and Alpha158 volume ratios.
  N78 (crossover, parent N4, round 8): Volume-confirmed capitulation matters most when it is idiosyncratic: large stock-specific losses on heavy volume, especi | tried 3, accepted 0, best |IC| 0.0128
      notes: Idiosyncratic capitulation counts are redundant, the variance-share version is weak (|IC| 0.013) and the up-market spike-loss formula was too deep. Making capitulation idiosyncratic adds nothing over SPIKE_CAPITULATION60.
  N79 (crossover, parent N35, round 8): Stocks that decouple from the market through volume-confirmed or risk-scaled idiosyncratic losses are temporarily mispri | tried 3, accepted 0, best |IC| 0.0028
      notes: Spike-day share of idiosyncratic movement has stable IC (-0.035 to -0.042) and long side every year but residual ~0; decoupling interactions flip or are redundant. Absorbed by SPIKE_DAY_RET60 and IDIO_VOL60.
  N80 (crossover, parent N17, round 8): Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives | tried 3, accepted 2, best |IC| 0.0053
      notes: Productive: LONG_QUIET_DRIFT_NEG and LOSER_VOLUME_REVIVAL joined (residual sign-stable but small; revival long side huge in 2020); climax-before-low timing flips. Long-horizon drift and loser liquidity revival work, event timing does not.
  N81 (explore, parent R, round 9): Capital gains overhang: investors anchor to their volume-weighted purchase price, and the disposition effect makes stock | tried 3, accepted 0, best |IC| 0.0309
      notes: Capital gains overhang fails: CGO120 is a repeat with no 2020 long side, CGO250 and the cost-basis shift flip sign. VWAP-anchored cost basis is not stable in CSI 1000.
  N82 (explore, parent R, round 9): Where volume trades within the day reveals who is trading: opens far above the day's VWAP reflect retail overnight enthu | tried 3, accepted 0, best |IC| 0.0156
      notes: Open-vs-VWAP gap has stable IC (0.027-0.048) but its residual is absorbed by CLOSE_VWAP_GAP60_NEG and Alpha158; VWAP range position flips and excursion skew is short-only. Intraday VWAP location is used up.
  N83 (explore, parent R, round 9): Liquidity provision on market down days: stocks that keep attracting trading value when the pool falls have committed bu | tried 3, accepted 0, best |IC| 0.0061
      notes: Down-market liquidity provision gives nothing new: down-day dollar-volume share flips, and excess-up-day volume share and index-down relative volume have stable IC but zero residual.
  N84 (explore, parent R, round 9): Bar-to-bar structure (inside days, outside days, higher lows) describes consolidation versus indecision: frequent inside | tried 3, accepted 0, best |IC| 0.0109
      notes: Bar-pattern counts (inside, outside, higher-low days) are weak or flip; candlestick structure carries no stable signal.
  N85 (mutate, parent N4, round 9): Instead of the level of beta or idiosyncratic risk, the time-scale structure of idiosyncratic variance matters: excess r | tried 3, accepted 0, best |IC| 0.0134
      notes: Variance ratios of excess returns and weekly-minus-daily correlation are weak (|IC| <= 0.013) or flip; the time-scale structure of idiosyncratic variance does not help.
  N86 (mutate, parent N17, round 9): Instead of volume events, price-breakout events (closes at new multi-week highs or lows) mark attention and anchoring sh | tried 3, accepted 0, best |IC| 0.0164
      notes: New-high and new-low counts flip sign in 2020 in all three variants; breakout events behave like momentum, which is unstable here.
  N87 (mutate, parent N80, round 9): Instead of long-run reversal at one year, intermediate-horizon residual momentum (months 2-6 excess return scaled by idi | tried 3, accepted 0, best |IC| 0.0103
      notes: Intermediate residual momentum (months 2-6) and beat-market frequency flip sign in 2021; only the 1-year horizon reversal is stable, not intermediate momentum.
  N88 (crossover, parent N80, round 9): Long-run losers that have gone through a volume-confirmed, risk-scaled capitulation have flushed out weak holders, so th | tried 3, accepted 0, best |IC| 0.0125
      notes: Capitulation-revival has strong stable IC (0.041-0.050) and a long side every year, but its 2020 residual is negative (absorbed by SPIKE_CAPITULATION60); loser-conditioned depth is weak and non-spike drift flips.
  N89 (crossover, parent N4, round 9): Long-run reversal lives in the idiosyncratic component: stocks with large lagged stock-specific losses relative to their | tried 3, accepted 0, best |IC| 0.0129
      notes: Idiosyncratic long reversal is weak, and rank-based long reversal is redundant with LONG_REVERSAL_60_250; long reversal is already captured, and making it idiosyncratic adds nothing.
  N90 (crossover, parent N17, round 9): Selling exhaustion: after a volume-confirmed capitulation, a subsequent volume dry-up means sellers are gone, so capitul | tried 3, accepted 0, best |IC| 0.0269
      notes: Capitulation age and dry-up products are redundant or flip, and volume exhaustion is short-only; selling-exhaustion timing adds nothing over SPIKE_CAPITULATION60.
  N91 (explore, parent R, round 10): Listing age and suspension history are slow A-share life-cycle labels: recently listed stocks still carry IPO overvaluat | tried 3, accepted 0, best |IC| 0.0141
  N92 (explore, parent R, round 10): The secular trend of a stock's trading value over a year shows slow attention migration: stocks whose turnover has stead | tried 3, accepted 0, best |IC| 0.0121
  N93 (explore, parent R, round 10): The tug of war between overnight gaps and the following session shows who sets prices: stocks whose intraday session rou | tried 3, accepted 0, best |IC| 0.0239
  N94 (explore, parent R, round 10): A stock's cross-sectional daily rank removes market moves; how often it lands in the extreme tails, and how low its typi | tried 3, accepted 1, best |IC| 0.0136
  N95 (mutate, parent N4, round 10): Instead of beta and idiosyncratic volatility, higher-moment exposure matters: stocks that do well when the market makes  | tried 3, accepted 0, best |IC| 0.0117
  N96 (mutate, parent N17, round 10): Instead of volume spikes, price-limit events and how they trade carry the attention signal: limit-ups sealed on thin vol | tried 3, accepted 0, best |IC| 0.0184
  N97 (mutate, parent N80, round 10): Instead of splitting long-run drift by volume, split it by session: long-run reversal comes from the overnight leg, wher | tried 3, accepted 0, best |IC| 0.0087
  N98 (crossover, parent N80, round 10): Long-run losers recover when they re-integrate with the market: annual losers whose short-term correlation with the pool | tried 3, accepted 0, best |IC| 0.0086
  N99 (crossover, parent N17, round 10): Long-run reversal is strongest in the part of the past return made on extreme-attention days: overreaction on climactic  | tried 3, accepted 0, best |IC| 0.0150
  N100 (crossover, parent N4, round 10): The change in systematic exposure, not its level, is priced: stocks whose short-term beta has fallen below their long-ru | tried 3, accepted 0, best |IC| 0.0005

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (2 * ts_mean(volume, 60))
  (open / delay(close, 1))
  (volume > (2 * ts_mean(volume, 60)))
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  ts_corr(returns, mkt_ret, 120)
  ts_corr(returns, mkt_ret, 20)
  ts_std((returns - mkt_ret), 120)
  where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0)

== Ledger: 300 candidates: unstable 101, redundant 84, weak 43, short_only 37, accepted 19, unoriginal 8, invalid 3, empty 3, too_complex 1, repeat 1 ==

== Previous round (10) ==
  [N91] AGE_LOG = log((age + 1))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0068, 0.0107, 0.0248]
  [N91] SUSPENDED_COUNT250_NEG = -(ts_sum(suspended, 250))  -> weak (mean |Rank IC| 0.0093 < 0.015); Rank IC [0.0204, 0.0047, 0.0027]
  [N91] LIMITUP_RECENCY250 = ts_argmax(limit_up, 250)  -> weak (mean |Rank IC| 0.0089 < 0.015); Rank IC [-0.0219, -0.0033, -0.0014]
  [N92] DV_SLOPE250_NEG = -(ts_slope(log((dollar_volume + 1)), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0284, -0.0065, 0.0144]
  [N92] DV_TREND_QUALITY250_NEG = -((ts_rsquare(log((dollar_volume + 1)), 250) * sign(ts_slope(log((dollar_volume + 1)), 250))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0238, -0.0112, 0.014]
  [N92] DV_FLOOR_RATIO200 = (ts_min(ts_mean(dollar_volume, 20), 200) / (ts_mean(dollar_volume, 20) + 1))  -> redundant (residual IC [0.0143, -0.0111, -0.0062] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0563, 0.0254, 0.0485]; long bp [11.34, -12.08, 5.19]; turnover 0.005
  [N93] GAP_INTRA_CORR60_NEG = -(ts_corr((open - delay(close, 1)), (close - open), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0139, -0.0022, 0.0054]
  [N93] GAPDOWN_RECOVERY60 = (ts_sum(where((open < delay(low, 1)), (close - open), 0), 60) / close)  -> redundant (residual IC [0.0053, -0.0081, -0.0026] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0087, -0.0206, -0.0211]; long bp [-0.89, -6.05, 7.67]; turnover 0.02
  [N93] OPEN_DRIVE_SHARE60_NEG = -(ts_mean(((high - open) / ((high - low) + (0.001 * close))), 60))  -> short_only (top-quintile excess {'y2019': -7.77, 'y2020': -13.76, 'y2021': 0.69} bp/day: no long-side signal); Rank IC [0.0178, 0.0145, 0.0395]; long bp [-7.77, -13.76, 0.69]; turnover 0.013
  [N94] RANK_TAIL_FREQ120_NEG = -(ts_sum(((rank(returns) > 0.95) + (rank(returns) < 0.05)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0078, 0.0133, -0.0202]
  [N94] RANK_LOWQ120 = ts_quantile(rank(returns), 120, 0.1)  -> accepted; Rank IC [0.0328, 0.037, 0.0347]; long bp [-0.28, 9.67, -8.7]; turnover 0.004; residual IC [0.0072, 0.0074, 0.0031]
  [N94] RANK_MEDIAN120 = ts_median(rank(returns), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0121, 0.0327, -0.0041]
  [N95] COSKEW_MKT120_NEG = -(ts_corr(returns, (mkt_ret * mkt_ret), 120))  -> weak (mean |Rank IC| 0.0082 < 0.015); Rank IC [0.0095, 0.0055, 0.0095]
  [N95] COSKEW_INDEX_EXCESS120_NEG = -(ts_corr((returns - mkt_ret), (index_ret * index_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0024, -0.0103, 0.0095]
  [N95] IDIO_SKEW120_NEG = -(ts_skew((returns - mkt_ret), 120))  -> weak (mean |Rank IC| 0.0117 < 0.015); Rank IC [0.0156, 0.0063, 0.0132]
  [N96] THIN_LIMITUP_COUNT120 = ts_sum((limit_up * (volume < ts_mean(volume, 20))), 120)  -> redundant (residual IC [-0.0058, -0.0086, 0.0035] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0341, -0.0355, -0.0153]; long bp [nan, nan, nan]; turnover 0.008
  [N96] LIMITUP_FOLLOWTHROUGH120 = ts_sum((delay(limit_up, 1) * (returns - mkt_ret)), 120)  -> short_only (top-quintile excess {'y2019': -4.72, 'y2020': -13.59, 'y2021': -0.15} bp/day: no long-side signal); Rank IC [-0.0219, -0.0122, -0.0212]; long bp [-4.72, -13.59, -0.15]; turnover 0.014
  [N96] LIMITDOWN_RECENCY120 = ts_argmax(limit_down, 120)  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC [-0.0138, -0.006, -0.013]
  [N97] LONG_OVERNIGHT_DRIFT_NEG = -(delay(ts_sum((log(open) - delay(log(close), 1)), 190), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0143, -0.0139, 0.0027]
  [N97] LONG_INTRADAY_DRIFT = delay(ts_sum((log(close) - log(open)), 190), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.003, 0.017, 0.012]
  [N97] SESSION_SPLIT120 = (ts_sum((log(close) - log(open)), 120) - ts_sum((log(open) - delay(log(close), 1)), 120))  -> redundant (residual IC [0.0067, 0.0127, 0.0045] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0355, -0.008, -0.0316]; long bp [11.99, -9.46, 18.16]; turnover 0.007
  [N98] LOSER_REINTEGRATION = where((delay(close, 20) < delay(close, 250)), (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120)), 0)  -> unoriginal (structural similarity 1.00 with CORR_DECOUPLE20_120)
  [N98] CONTRARY_DAY_DRIFT_NEG = -(delay(ts_sum(where(((returns * mkt_ret) < 0), (returns - mkt_ret), 0), 150), 20))  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [0.0118, 0.004, 0.0101]
  [N98] STABLE_CORR_LONG_REVERSAL = (-(delay(ts_sum((returns - mkt_ret), 150), 20)) / (ts_std(ts_corr(returns, mkt_ret, 20), 100) + 0.05))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0024, -0.0151, 0.0144]
  [N99] CLIMAX_LONG_REVERSAL_NEG = -(delay(ts_sum(where((volume > (3 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 150), 20))  -> weak (mean |Rank IC| 0.0150 < 0.015); Rank IC [0.0232, 0.0168, 0.005]
  [N99] LOSER_CLIMAX_COUNT = where((delay(close, 60) < delay(close, 250)), ts_sum((volume > (3 * ts_mean(volume, 60))), 120), 0)  -> redundant (residual IC [-0.0035, -0.0022, -0.0022] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0268, -0.0305, -0.0239]; long bp [22.3, 71.99, 38.14]; turnover 0.059
  [N99] CLIMAXFREE_LOSER_NEG = (-(delay(ts_sum((returns - mkt_ret), 190), 60)) * (ts_sum((volume > (3 * ts_mean(volume, 60))), 190) < 2))  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [-0.0068, -0.0182, -0.001]
  [N100] BETA_SHIFT20_120_NEG = -(((ts_cov(returns, mkt_ret, 20) / ((ts_std(mkt_ret, 20) * ts_std(mkt_ret, 20)) + 1e-12)) - (ts_cov(returns, mkt_ret, 120) / ((ts_std(mkt_ret, 120) * ts_std(mkt_ret, 120)) + 1e-12))))  -> redundant (residual IC [0.004, -0.0036, 0.0023] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0276, -0.0123, -0.0067]; long bp [15.49, 10.11, 13.55]; turnover 0.062
  [N100] DOWNSIDE_CORR_GAP120_NEG = -((ts_corr(returns, min(mkt_ret, 0), 120) - ts_corr(returns, max(mkt_ret, 0), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.011, -0.001, -0.0085]
  [N100] CORR_PER_IDIO60 = (ts_corr(returns, index_ret, 120) / (ts_std((returns - mkt_ret), 60) + 0.001))  -> unoriginal (structural similarity 1.00 with CORR_INDEX120)

== Your task (round 11) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N80: Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives after a volume clim | factors: ['-(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))', 'where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)', '((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)']
   - 1 x crossover N4 x N80: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [Long-run reversal is cleanest in the drift accumulated without attention events, and annua]
   - 1 x crossover N17 x N53: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Returns have annual seasonality and long-run reversal: a stock tends to repeat the return ]
   - 1 x crossover N80 x N53: [Long-run reversal is cleanest in the drift accumulated without attention events, and annua] x [Returns have annual seasonality and long-run reversal: a stock tends to repeat the return ]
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
