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

== Library: 38 factors in 26 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N41 (explore, parent R, round 5): The joint behaviour of trading activity and price range reveals quiet accumulation: rising traded value with compressing | tried 3, accepted 0, best |IC| 0.0364
      notes: Activity-versus-range shifts are unstable or short-only; the range-dollar-volume correlation has a stable negative IC and a long side but is absorbed by Alpha158 plus RANGE_VOLVOL60. Quiet accumulation measured through log range does not add information.
  N42 (explore, parent R, round 5): Systematic skewness (coskewness) is priced: stocks that gain when the market makes large moves in either direction are l | tried 3, accepted 0, best |IC| 0.0028
      notes: COSKEW120 has a sign-stable positive IC and a long side but its residual flips in 2021; correlations with |mkt_ret| flip sign. Coskewness mostly repeats market co-movement already in CORR_INDEX120.
  N43 (explore, parent R, round 5): Intraday support on market down days reveals latent demand: stocks that close near their high or recover far off their l | tried 3, accepted 0, best |IC| 0.0205
      notes: Close location on market down days flips sign or is weak; the down-minus-up spread is redundant. Intraday support on down days is not a stable signal.
  N44 (explore, parent R, round 5): Listing age is a slow information-uncertainty variable: seasoned stocks are better understood and less speculative, and  | tried 3, accepted 0, best |IC| 0.0141
      notes: Listing age alone is weak (|IC| 0.014, rising in 2021); age interactions are unstable or redundant with the attention ratio. Age is not useful by itself.
  N45 (mutate, parent N4, round 5): Instead of return co-movement with the market, the way a stock's next-day excess return responds to yesterday's volume-s | tried 3, accepted 0, best |IC| 0.0050
      notes: Flow-conditioned autocorrelations all have a negative IC but residual IC flips sign; next-day response to volume-signed moves is absorbed by reversal and spike features.
  N46 (mutate, parent N17, round 5): Instead of volume spikes, range-compression events (days whose high-low range is the narrowest of recent weeks) mark vol | tried 3, accepted 0, best |IC| 0.0105
      notes: Range-compression counts, timing and post-squeeze returns are weak or flip sign; narrow-range events are not informative.
  N47 (mutate, parent N35, round 5): Instead of the stability of market exposure, the persistence of trading activity matters: smooth, autocorrelated traded  | tried 3, accepted 0, best |IC| 0.0144
      notes: Traded-value persistence (autocorrelation, trend R2, rank persistence) is weak, unstable or redundant; the long side of DV_AUTOCORR60 flips in 2021.
  N48 (crossover, parent N19, round 5): Heavy-trading intraday moves are informative (N19) and lottery gains matter when scaled by normal risk (N40): the larges | tried 3, accepted 0, best |IC| 0.0321
      notes: Risk-scaled heavy-day intraday extremes are short-only; jump-day intraday share has a strong IC but is redundant. Scaling lottery measures by volatility does not create a long side.
  N49 (crossover, parent N4, round 5): Idiosyncratic risk is priced (N4) and the structure of market exposure matters (N35): what matters is how co-movement an | tried 3, accepted 0, best |IC| 0.0081
      notes: Idiosyncratic share of variance has a strong IC and long side but is spanned by IDIO_VOL60 and Alpha158; asymmetric up/down correlation flips sign.
  N50 (crossover, parent N35, round 5): Excess-return drift quality (N35) and lottery jumps (N40) interact: drift that comes from many steady days continues, wh | tried 3, accepted 0, best |IC| 0.0086
      notes: Drift-quality measures (ex-max drift, median minus mean) have strong, stable IC and long sides but residual IC just below threshold or sign-flipping; the skew of excess returns is mostly already in the library.
  N51 (explore, parent R, round 6): Liquidity level and liquidity risk are priced: illiquid stocks earn a premium for the cost of trading them, and stocks w | tried 3, accepted 1, best |IC| 0.0053
      notes: Productive once: DV_LEVEL_NEG60 joined with stable IC (0.031-0.036), positive long side every year and residual IC ~0.01; Amihud illiquidity flips sign and DV_CV120 has a strong long side in 2019-2020 but its residual flips in 2021. Size-like liquidity level works, liquidity risk does not.
  N52 (explore, parent R, round 6): Price trends at the one-year horizon, skipping the most recent month, and position within the annual range capture slow  | tried 3, accepted 0, best |IC| 0.0126
      notes: All one-year trend and annual range-position measures flip sign (2020 positive, 2019/2021 negative); slow momentum is not a stable signal in CSI 1000.
  N53 (explore, parent R, round 6): Returns have annual seasonality and long-run reversal: a stock tends to repeat the return of the same calendar window a  | tried 3, accepted 1, best |IC| 0.0204
      notes: LONG_REVERSAL_60_250 joined with the strongest residual IC in the library (-0.01 to -0.03) and a long side every year; same-calendar-window seasonality and 250-day trend quality are weak. Long-run reversal, not seasonality, is the working ingredient.
  N54 (explore, parent R, round 6): The volatility term structure (current risk versus the stock's own annual norm) and the annual return distribution shape | tried 3, accepted 0, best |IC| 0.0392
      notes: Volatility and range term structures (20 vs 250 days) have strong negative IC but are short-only; SKEW250 has a long side but residual IC below 0.005. Annual-norm risk ratios sit on the short side.
  N55 (mutate, parent N4, round 6): Instead of how a stock follows the market, whether it leads the market matters: stocks whose excess returns anticipate t | tried 3, accepted 0, best |IC| 0.0084
      notes: Lead-lag of excess returns with the market or the style spread is weak (|IC| < 0.01) or flips; stocks do not usefully lead the pool.
  N56 (mutate, parent N17, round 6): Instead of volume events, idiosyncratic news shocks (the largest absolute excess-return days) and their direction mark i | tried 3, accepted 0, best |IC| 0.0158
      notes: Idiosyncratic shock timing is short-only, shock asymmetry flips sign, and the jump net count is redundant with a 2020 long-side failure; news-shock proxies from returns add nothing.
  N57 (mutate, parent N35, round 6): Instead of changes in return co-movement, changes in how a stock's trading activity couples to its own price moves, and  | tried 3, accepted 0, best |IC| 0.0051
      notes: Changes in price-volume coupling and index-versus-pool affinity flip sign; the index-affinity shift is a structural copy of CORR_INDEX120.
  N58 (crossover, parent N17, round 6): Lottery gains matter most when tied to attention events: a big gain on an abnormal-volume day is speculative chasing tha | tried 3, accepted 0, best |IC| 0.0060
      notes: Risk-scaled spike-day max excess return has a long side in every year (11-16 bp) but residual is weak in 2020; rank products that reuse a library factor are flagged unoriginal, and dry-up interactions are redundant.
  N59 (crossover, parent N4, round 6): Lottery gains are mispriced mainly in stocks that move independently of the market: idiosyncratic extreme gains reverse, | tried 3, accepted 0, best |IC| 0.0106
      notes: Idiosyncratic or down-market lottery measures are weak (|IC| ~0.006-0.011); rank products with library ingredients are structural copies. Conditioning lottery on low co-movement does not help.
  N60 (crossover, parent N35, round 6): Instability in market exposure is a second-moment uncertainty: stocks whose correlation with the market and whose range  | tried 3, accepted 0, best |IC| 0.0038
      notes: Correlation volatility is redundant, range-market decoupling flips sign, and the product with RANGE_VOLVOL/CORR_DECOUPLE is unoriginal; exposure instability is already captured by CORR_DECOUPLE20_120.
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
  N72 (explore, parent R, round 8): Where the close sits relative to the day's VWAP measures end-of-session pressure: persistent closes above VWAP reflect l | tried 3, accepted 1, best |IC| 0.0104
  N73 (explore, parent R, round 8): A stock's daily cross-sectional rank strips out market-wide moves; the dispersion and tail asymmetry of that rank over m | tried 3, accepted 1, best |IC| 0.0132
  N74 (explore, parent R, round 8): How concentrated a stock's trading value is within a few days (episodic bursts versus steady flow) measures event-driven | tried 3, accepted 0, best |IC| 0.0263
  N75 (mutate, parent N4, round 8): Instead of exposure to the pool's average return, exposure to the cap-weighted-versus-equal-weighted style spread, to ma | tried 3, accepted 0, best |IC| 0.0149
  N76 (mutate, parent N17, round 8): Instead of volume spikes, information that arrives on quiet, below-average-volume days is under-reacted to, and price mo | tried 3, accepted 0, best |IC| 0.0068
  N77 (mutate, parent N35, round 8): Instead of changes in return co-movement, migration of a stock's cross-sectional liquidity rank and the gap between its  | tried 3, accepted 0, best |IC| 0.0017
  N78 (crossover, parent N4, round 8): Volume-confirmed capitulation matters most when it is idiosyncratic: large stock-specific losses on heavy volume, especi | tried 3, accepted 0, best |IC| 0.0128
  N79 (crossover, parent N35, round 8): Stocks that decouple from the market through volume-confirmed or risk-scaled idiosyncratic losses are temporarily mispri | tried 3, accepted 0, best |IC| 0.0028
  N80 (crossover, parent N17, round 8): Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives | tried 3, accepted 2, best |IC| 0.0053

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))

== Ledger: 240 candidates: unstable 76, redundant 71, short_only 33, weak 29, accepted 18, unoriginal 6, invalid 3, empty 3, too_complex 1 ==

== Previous round (8) ==
  [N71] BROKEN_LIMIT_COUNT120_NEG = -(ts_sum(((high > (1.09 * delay(close, 1))) * (1 - limit_up)), 120))  -> redundant (residual IC [0.0011, 0.0023, -0.0016] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0379, 0.0428, 0.0364]; long bp [7.83, 6.84, -0.97]; turnover 0.004
  [N71] LIMIT_FADE_GIVEBACK120_NEG = -(ts_sum(where((high > (1.09 * delay(close, 1))), ((high - close) / delay(close, 1)), 0), 120))  -> redundant (residual IC [0.002, 0.0035, -0.006] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.041, 0.0503, 0.0325]; long bp [9.55, 5.7, -2.07]; turnover 0.005
  [N71] LIMITDOWN_RESCUE_COUNT120 = ts_sum((((low < (0.92 * delay(close, 1))) * (limit_down < 0.5)) * (close > (1.04 * low))), 120)  -> redundant (residual IC [0.0016, 0.0001, 0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0233, -0.0312, -0.0239]; long bp [nan, 7.61, nan]; turnover 0.007
  [N72] CLOSE_VWAP_GAP60_NEG = -(ts_mean(((close - vwap) / vwap), 60))  -> accepted; Rank IC [0.0362, 0.0009, 0.0288]; long bp [23.84, -5.76, 18.91]; turnover 0.018; residual IC [0.0135, 0.001, 0.0016]
  [N72] BELOW_VWAP_DV_SHARE60 = (ts_sum(where((close < vwap), dollar_volume, 0), 60) / (ts_sum(dollar_volume, 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0186, -0.0055, 0.0182]
  [N72] CLOSE_VWAP_SHOCK5_120_NEG = -(((ts_mean(((close - vwap) / vwap), 5) - ts_mean(((close - vwap) / vwap), 120)) / (ts_std(((close - vwap) / vwap), 120) + 1e-06)))  -> redundant (residual IC [-0.0028, 0.0119, 0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0194, 0.0137, 0.0124]; long bp [-1.75, 0.92, 11.03]; turnover 0.246
  [N73] RANK_RET_STD60_NEG = -(ts_std(rank(returns), 60))  -> accepted; Rank IC [0.0409, 0.0431, 0.0544]; long bp [1.29, 1.49, 6.79]; turnover 0.004; residual IC [0.0021, 0.0112, 0.0126]
  [N73] RANK_TAIL_ASYM120_NEG = -((ts_mean((rank(returns) > 0.9), 120) - ts_mean((rank(returns) < 0.1), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0079, -0.0087, 0.0235]
  [N73] RANK_RET_DV_CORR60_NEG = -(ts_corr(rank(returns), rank(dollar_volume), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0205, -0.0024, 0.0215]
  [N74] DV_PEAK_SHARE120_NEG = -((ts_max(dollar_volume, 120) / (ts_sum(dollar_volume, 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0402, 0.0389, -0.0003]
  [N74] DV_SKEW120_NEG = -(ts_skew(dollar_volume, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0259, 0.0235, -0.0086]
  [N74] DV_TAIL_SPREAD120_NEG = -((ts_quantile(dollar_volume, 120, 0.9) / (ts_quantile(dollar_volume, 120, 0.1) + 1)))  -> redundant (residual IC [0.0049, 0.0022, -0.0096] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0483, 0.045, 0.0141]; long bp [27.55, 32.09, 3.34]; turnover 0.003
  [N75] STYLE_BETA120 = (ts_cov((returns - mkt_ret), (index_ret - mkt_ret), 120) / ((ts_std((index_ret - mkt_ret), 120) * ts_std((index_ret - mkt_ret), 120)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.029, 0.0156, -0.0051]
  [N75] BREADTH_EXCESS_CORR120 = ts_corr((returns - mkt_ret), mkt_breadth, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0026, -0.0264, 0.0027]
  [N75] BEAR_REGIME_EXRET120 = ts_sum(where((delay(ts_sum(mkt_ret, 20), 1) < 0), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0233, 0.0134, -0.0348]
  [N76] QUIET_DAY_EXRET60 = ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0016, 0.0255, -0.0067]
  [N76] ABSMOVE_VOLUME_CORR120_NEG = -(ts_corr(abs((returns - mkt_ret)), (volume / (ts_mean(volume, 20) + 1)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0085, -0.0092, 0.0078]
  [N76] QUIET_RANGE_SHARE120 = (ts_sum(where((volume < ts_mean(volume, 60)), ((high - low) / close), 0), 120) / (ts_sum(((high - low) / close), 120) + 1e-06))  -> redundant (residual IC [0.0029, -0.009, 0.0078] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0265, 0.0149, 0.0529]; long bp [0.02, -4.74, 23.9]; turnover 0.002
  [N77] DV_RANK_SLOPE120_NEG = -(ts_slope(rank(dollar_volume), 120))  -> redundant (residual IC [0.0059, -0.0063, 0.003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0224, 0.0226, 0.047]; long bp [1.96, -5.87, 8.65]; turnover 0.007
  [N77] DV_RANK_STD120_NEG = -(ts_std(rank(dollar_volume), 120))  -> redundant (residual IC [0.0031, 0.0127, -0.0142] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0335, 0.0411, 0.0038]; long bp [8.19, 16.39, -3.51]; turnover 0.001
  [N77] RANGE_RANK_MINUS_DV_RANK60 = ts_mean((rank(((high - low) / close)) - rank(dollar_volume)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0046, -0.0024, -0.0019]
  [N78] IDIO_CAPIT_COUNT120 = ts_sum((((returns - mkt_ret) < (-2 * ts_std((returns - mkt_ret), 120))) * (volume > (1.5 * ts_mean(volume, 60)))), 120)  -> redundant (residual IC [-0.0043, 0.0063, 0.0027] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0134, -0.0188, -0.0146]; long bp [3.99, 5.87, 3.37]; turnover 0.009
  [N78] SPIKE_LOSS_UPMKT120_NEG = -((ts_sum(where(((volume > (2 * ts_mean(volume, 60))) * (mkt_ret > 0)), min((returns - mkt_ret), 0), 0), 120) / (ts_std((returns - mkt_ret), 120) + 1e-06)))  -> too_complex (size 29 / depth 9)
  [N78] CAPIT_IDIO_VAR_SHARE120 = (ts_sum(where(((volume > (2 * ts_mean(volume, 60))) * (returns < mkt_ret)), ((returns - mkt_ret) * (returns - mkt_ret)), 0), 120) / (ts_sum(((returns - mkt_ret) * (returns - mkt_ret)), 120) + 1e-08))  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC [-0.0097, -0.0173, -0.0113]
  [N79] SPIKE_IDIO_SHARE60 = (ts_sum(where((volume > (2 * ts_mean(volume, 60))), abs((returns - mkt_ret)), 0), 60) / (ts_sum(abs((returns - mkt_ret)), 60) + 1e-06))  -> redundant (residual IC [0.0011, -0.0017, -0.0012] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0345, -0.0422, -0.0412]; long bp [12.71, 13.94, 10.54]; turnover 0.009
  [N79] DECOUPLED_LOSS10 = (-((ts_sum((returns - mkt_ret), 10) / (ts_std((returns - mkt_ret), 120) + 1e-06))) * (ts_corr(returns, mkt_ret, 120) - ts_corr(returns, mkt_ret, 20)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0119, -0.0031, -0.0004]
  [N79] DECOUPLED_WORST_DAY20 = (-((ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-06))) * (1 - ts_corr(returns, mkt_ret, 20)))  -> redundant (residual IC [-0.0021, 0.0047, -0.007] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0463, -0.0282, -0.0461]; long bp [12.74, -7.88, 24.36]; turnover 0.049
  [N80] LONG_QUIET_DRIFT_NEG = -(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))  -> accepted; Rank IC [-0.0279, -0.0319, -0.0085]; long bp [1.87, 9.51, -1.46]; turnover 0.006; residual IC [-0.0016, -0.0027, -0.0123]
  [N80] LOSER_VOLUME_REVIVAL = where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)  -> accepted; Rank IC [-0.0299, -0.0246, -0.0166]; long bp [2.28, 117.39, 28.74]; turnover 0.069; residual IC [-0.0045, -0.0019, -0.0095]
  [N80] CLIMAX_BEFORE_LOW250 = ((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0095, 0.0046, -0.0108]

== Your task (round 9) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N80: Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives after a volume clim | factors: ['-(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))', 'where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)', '((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)']
   - 1 x crossover N80 x N70: [Long-run reversal is cleanest in the drift accumulated without attention events, and annua] x [Volume-confirmed extremes scaled by normal risk carry the long side in capitulation: a lar]
   - 1 x crossover N4 x N53: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [Returns have annual seasonality and long-run reversal: a stock tends to repeat the return ]
   - 1 x crossover N17 x N70: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Volume-confirmed extremes scaled by normal risk carry the long side in capitulation: a lar]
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
