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

== Library: 34 factors in 22 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N31 (explore, parent R, round 4): Disposition effect: the gap between the current price and the volume-weighted average cost basis of recent holders (capi | tried 3, accepted 0, best |IC| 0.0096
      notes: Cost-basis gaps (CGO120, cost-basis shift and dispersion) are either sign-unstable or redundant (residual IC near zero in at least one year, long side fails in 2020); disposition measured from VWAP cost basis mostly re-expresses price position and momentum.
  N32 (explore, parent R, round 4): Uncertainty about uncertainty: how much a stock's own volatility fluctuates (vol-of-vol) and how persistently volatility | tried 3, accepted 1, best |IC| 0.0143
      notes: Productive once: RANGE_VOLVOL60 joined with a strong long side (15-31 bp) and sign-stable residual IC; return-based vol-of-vol and volatility clustering are redundant, so the high-low range is the working ingredient for second-moment uncertainty.
  N33 (explore, parent R, round 4): Neglect and trading friction: stocks with many near-zero price changes are under-followed, and neglected stocks earn a p | tried 3, accepted 0, best |IC| 0.0323
      notes: Flat-day shares have sign-stable positive IC but are short-only in every variant (top quintile underperforms); neglect is real but sits on the short side and should only be used conditioned on something else.
  N34 (explore, parent R, round 4): Trend quality by path: how often a stock prints new short-term highs and how deep and lasting its drawdowns are describe | tried 3, accepted 1, best |IC| 0.0072
      notes: DRAWDOWN_DEPTH120 joined but its 2021 IC is near zero and its long side flips; new-high frequency flips sign and ULCER60 was empty. Drawdown path carries some information but weakly.
  N35 (mutate, parent N4, round 4): Instead of the level of beta or idiosyncratic risk, the stability of market exposure and the quality of excess-return dr | tried 3, accepted 1, best |IC| 0.0236
      notes: CORR_DECOUPLE20_120 joined (residual IC positive all years); excess-return information ratio flips in 2020 and beta instability is redundant. The change in correlation structure, not drift quality, is what works.
  N36 (mutate, parent N17, round 4): Instead of the stock's own volume events, behaviour during market-wide shock days and during cross-sectional range extre | tried 3, accepted 0, best |IC| 0.0082
      notes: Market-shock-day excess returns are sign-unstable and the cross-sectional range-event formula was empty (rank threshold too sparse); conditioning on market shocks does not give a stable signal.
  N37 (mutate, parent N19, round 4): Instead of liquidity-conditioned gap and intraday returns over a month, the persistence and consistency of the intraday  | tried 3, accepted 0, best |IC| 0.0231
      notes: Intraday autocorrelation, t-stat and skew are unstable or redundant; persistence of the intraday leg adds nothing beyond ROC0 and HIGHDV_INTRA20, and the close/open sub-formula is now banned.
  N38 (crossover, parent N19, round 4): Heavy-trading intraday moves carry information, and the long side lies in their losses rather than their gains: intraday | tried 3, accepted 0, best |IC| 0.0268
      notes: Heavy-trading intraday losses are short-only, heavy-day close location and heavy-light spreads are redundant with HIGHDV_INTRA20; the long side is not in heavy-day losses.
  N39 (crossover, parent N19, round 4): The intraday leg distributed across heavy and light trading days matters: daytime gains concentrated on high-turnover da | tried 3, accepted 0, best |IC| 0.0141
      notes: Dollar-volume-weighted intraday measures are redundant or weak (|IC| < 0.015); weighting the intraday leg by traded value repeats HIGHDV_INTRA20.
  N40 (crossover, parent N6, round 4): Lottery-style extreme gains predict reversal mainly when scaled by the stock's normal risk and when accompanied by risin | tried 3, accepted 1, best |IC| 0.0152
      notes: LOTTERY_X_ATTENTION20 joined (rank interaction of max return and attention surge) but its residual fades in 2021; risk-scaled max excess return is redundant and tail asymmetry is short-only. Interactions via rank products are the working form.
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
  N62 (explore, parent R, round 7): Price-limit history over a year is a slow speculation and distress label: stocks that repeatedly hit limit-up attract lo | tried 3, accepted 1, best |IC| 0.0155
  N63 (explore, parent R, round 7): Slow information diffusion: stocks whose prices respond to market news with a lag (high correlation with yesterday's mar | tried 3, accepted 0, best |IC| 0.0108
  N64 (explore, parent R, round 7): Path efficiency at the quarterly scale: a 60-day move achieved with little back-and-forth (high efficiency ratio) reflec | tried 3, accepted 0, best |IC| 0.0241
  N65 (mutate, parent N4, round 7): Instead of return co-movement with the market, commonality in trading activity matters: stocks whose turnover and range  | tried 3, accepted 0, best |IC| 0.0223
  N66 (mutate, parent N17, round 7): Instead of the stock's own volume events, market-breadth extremes are events: how a stock behaves on panic days (almost  | tried 3, accepted 0, best |IC| 0.0083
  N67 (mutate, parent N35, round 7): Frog-in-the-pan: information that arrives continuously in many small steps is under-reacted to, while the same return fr | tried 3, accepted 0, best |IC| 0.0266
  N68 (crossover, parent N17, round 7): Long-run reversal is strongest when attention has collapsed: annual losers whose trading has dried up are neglected and  | tried 3, accepted 0, best |IC| 0.0086
  N69 (crossover, parent N35, round 7): Overnight and intraday legs couple to the market differently: stocks whose overnight gaps are driven by market news but  | tried 3, accepted 0, best |IC| 0.0147
  N70 (crossover, parent N17, round 7): Volume-confirmed extremes scaled by normal risk carry the long side in capitulation: a large risk-scaled loss on a volum | tried 3, accepted 1, best |IC| 0.0172

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  log((high / low))
  log((volume + 1))

== Ledger: 210 candidates: unstable 63, redundant 60, short_only 33, weak 28, accepted 14, unoriginal 6, invalid 3, empty 3 ==

== Previous round (7) ==
  [N61] UPSHADOW_MEAN60 = -(ts_mean(((high - max(open, close)) / close), 60))  -> short_only (top-quintile excess {'y2019': -12.39, 'y2020': -4.01, 'y2021': -4.18} bp/day: no long-side signal); Rank IC [0.0326, 0.0398, 0.0442]; long bp [-12.39, -4.01, -4.18]; turnover 0.002
  [N61] SHADOW_IMBALANCE120 = ts_mean((((min(open, close) - low) - (high - max(open, close))) / close), 120)  -> short_only (top-quintile excess {'y2019': -13.12, 'y2020': -0.33, 'y2021': -14.03} bp/day: no long-side signal); Rank IC [0.011, 0.0224, 0.0157]; long bp [-13.12, -0.33, -14.03]; turnover 0.004
  [N61] CLOSE_LOC_MEAN60 = ts_mean(((((2 * close) - high) - low) / ((high - low) + (0.001 * close))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0153, 0.0139, -0.0158]
  [N62] LIMITUP_COUNT250_NEG = -(ts_sum(limit_up, 250))  -> accepted; Rank IC [0.05, 0.0554, 0.0277]; long bp [6.95, 14.3, 5.07]; turnover 0.002; residual IC [0.0156, 0.0189, 0.012]
  [N62] LIMITDOWN_COUNT250_NEG = -(ts_sum(limit_down, 250))  -> redundant (residual IC [0.0059, 0.0032, -0.0023] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0309, 0.0409, 0.0173]; long bp [-0.36, -4.23, 96.14]; turnover 0.003
  [N62] LIMIT_ACTIVITY_RATIO120 = -(((ts_sum((limit_up + limit_down), 120) + 1) / (ts_sum((limit_up + limit_down), 250) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0014, -0.0101, -0.0002]
  [N63] DELAY_MKT_CORR120 = ts_corr(returns, delay(mkt_ret, 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0133, -0.0149, 0.0087]
  [N63] DELAY_INDEX_CORR120 = ts_corr((returns - mkt_ret), delay(index_ret, 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0153, -0.0216, 0.0044]
  [N63] EXRET_AUTOCORR120_NEG = -(ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 120))  -> redundant (residual IC [0.0107, -0.0052, -0.0] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0342, 0.0147, 0.0179]; long bp [13.24, -1.83, 3.42]; turnover 0.013
  [N64] EFF_RATIO60 = ((close - delay(close, 60)) / (ts_sum(abs(delta(close, 1)), 60) + (0.0001 * close)))  -> redundant (residual IC [-0.0021, 0.0061, 0.0009] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.04, -0.0097, -0.0513]; long bp [11.99, -19.21, 13.67]; turnover 0.025
  [N64] EXRET_EFF_RATIO120 = (ts_sum((returns - mkt_ret), 120) / (ts_sum(abs((returns - mkt_ret)), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.038, 0.0028, -0.0371]
  [N64] SIGNED_TREND_R2_60 = (sign(ts_slope(close, 60)) * ts_rsquare(close, 60))  -> redundant (residual IC [-0.004, 0.0016, -0.0109] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0184, -0.005, -0.0526]; long bp [8.22, -9.26, 13.78]; turnover 0.002
  [N65] DV_BREADTH_CORR120_NEG = -(ts_corr((dollar_volume / (ts_mean(dollar_volume, 20) + 1)), mkt_breadth, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0366, -0.0398, 0.0096]
  [N65] DV_MKTABS_CORR120_NEG = -(ts_corr((dollar_volume / (ts_mean(dollar_volume, 60) + 1)), abs(mkt_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.033, -0.0115, 0.0098]
  [N65] RANGE_INDEXABS_CORR120 = ts_corr(((high - low) / close), abs(index_ret), 120)  -> redundant (residual IC [0.0131, 0.009, -0.0019] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0435, 0.0159, 0.0181]; long bp [17.4, -8.74, 14.05]; turnover 0.008
  [N66] PANIC_DAY_EXRET120 = ts_sum(where((mkt_breadth < 0.25), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0011, 0.0296, -0.0057]
  [N66] EUPHORIA_DAY_EXRET120_NEG = -(ts_sum(where((mkt_breadth > 0.75), (returns - mkt_ret), 0), 120))  -> weak (mean |Rank IC| 0.0082 < 0.015); Rank IC [0.0066, 0.0148, 0.0031]
  [N66] BREADTH_DEFENSIVENESS120 = (ts_mean(where((mkt_breadth < 0.3), (returns - mkt_ret), 0), 120) - ts_mean(where((mkt_breadth > 0.7), (returns - mkt_ret), 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0056, 0.0258, -0.0109]
  [N67] FROG_CONT60 = (sign(ts_sum((returns - mkt_ret), 60)) * (ts_mean((returns > mkt_ret), 60) - ts_mean((returns < mkt_ret), 60)))  -> short_only (top-quintile excess {'y2019': 6.11, 'y2020': -11.83, 'y2021': 3.9} bp/day: no long-side signal); Rank IC [0.0299, 0.0178, 0.032]; long bp [6.11, -11.83, 3.9]; turnover 0.097
  [N67] CONT_MOM120 = (rank(ts_sum((returns - mkt_ret), 120)) * rank(ts_mean(sign((returns - mkt_ret)), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0007, 0.0132, 0.0009]
  [N67] MEDIAN_EXRET120 = ts_median((returns - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0094, 0.0366, -0.0026]
  [N68] LONGLOSER_X_NEGLECT = (rank(-(((delay(close, 20) / delay(close, 250)) - 1))) * rank((ts_mean(dollar_volume, 250) / (ts_mean(dollar_volume, 20) + 1))))  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [0.0046, 0.0129, 0.0082]
  [N68] SPIKE_COUNT250_NEG = -(ts_sum((volume > (3 * ts_mean(volume, 250))), 250))  -> invalid (look-back 500 > 252 days)
  [N68] PRICE_VS_SPIKE_PEAK250 = -(((close / (ts_max(where((volume > (2 * ts_mean(volume, 120))), close, 0), 250) + (0.0001 * close))) - 1))  -> invalid (look-back 370 > 252 days)
  [N69] GAP_MKT_CORR60 = ts_corr(((open - delay(close, 1)) / close), mkt_ret, 60)  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [0.0218, 0.0184, 0.0038]
  [N69] GAP_CORR_DECOUPLE20_120 = (ts_corr(((open - delay(close, 1)) / close), mkt_ret, 20) - ts_corr(((open - delay(close, 1)) / close), mkt_ret, 120))  -> weak (mean |Rank IC| 0.0075 < 0.015); Rank IC [0.0112, 0.006, 0.0053]
  [N69] GAP_SHARE_EXRET_CORR60_NEG = -(ts_corr(((open - delay(close, 1)) / close), (returns - mkt_ret), 60))  -> redundant (residual IC [-0.002, -0.002, -0.0038] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0189, 0.0267, 0.0099]; long bp [-5.63, 12.37, -0.94]; turnover 0.019
  [N70] SPIKE_CAPITULATION60 = -((ts_min(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60) / (ts_std(returns, 120) + 1e-06)))  -> accepted; Rank IC [-0.0219, -0.0334, -0.0233]; long bp [6.44, 20.0, 9.16]; turnover 0.021; residual IC [-0.003, -0.0113, -0.0008]
  [N70] ATTN_JUMP_COUNT120_NEG = -(ts_sum((((returns - mkt_ret) > (2 * ts_std((returns - mkt_ret), 120))) * (volume > (1.5 * ts_mean(volume, 60)))), 120))  -> redundant (residual IC [0.0011, -0.0112, -0.0013] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0406, 0.0169, 0.0422]; long bp [18.38, -4.09, 29.06]; turnover 0.007
  [N70] MAXRET_PER_ATTENTION20 = (ts_max(returns, 20) / ((ts_max(volume, 20) / (ts_mean(volume, 120) + 1)) + 1))  -> short_only (top-quintile excess {'y2019': -5.7, 'y2020': -12.93, 'y2021': -5.62} bp/day: no long-side signal); Rank IC [-0.0152, -0.0099, -0.0265]; long bp [-5.7, -12.93, -5.62]; turnover 0.047

== Your task (round 8) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N35: Instead of the level of beta or idiosyncratic risk, the stability of market exposure and the quality of excess-return drift matter: stocks d | factors: ['(ts_mean((returns - mkt_ret), 120) / (ts_std((returns - mkt_ret), 120) + 1e-12))', '(ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))', 'ts_std((ts_cov(returns, mkt_ret, 20) / ((ts_std(mkt_ret, 20) * ts_std(mkt_ret, 20)) + 1e-12)), 120)']
   - 1 x crossover N4 x N70: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [Volume-confirmed extremes scaled by normal risk carry the long side in capitulation: a lar]
   - 1 x crossover N35 x N70: [Instead of the level of beta or idiosyncratic risk, the stability of market exposure and t] x [Volume-confirmed extremes scaled by normal risk carry the long side in capitulation: a lar]
   - 1 x crossover N17 x N53: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Returns have annual seasonality and long-run reversal: a stock tends to repeat the return ]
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
