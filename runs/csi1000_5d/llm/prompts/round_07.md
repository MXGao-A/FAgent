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

== Library: 32 factors in 20 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N21 (explore, parent R, round 3): Price efficiency at the weekly scale (variance ratios, intraday noise relative to close-to-close volatility) separates s | tried 3, accepted 0, best |IC| 0.0095
      notes: Weekly price-efficiency measures (variance ratio, noise ratio, weekly autocorrelation) are weak (|IC| < 0.01) or sign-flipping; return-scale efficiency is not informative in CSI 1000.
  N22 (explore, parent R, round 3): How returns are spread across heavy and light trading days matters: a gain on quiet days is a slow, uncontested drift, w | tried 3, accepted 1, best |IC| 0.0058
      notes: Productive once: LOGDV_WEIGHTED_EXRET60 joined (returns concentrated on heavy days reverse); raw volume-weighting at 20 days is redundant and quiet-day excess return flips sign, so the 60-day, log-dampened weighting is the working form.
  N23 (explore, parent R, round 3): The elasticity of trading activity to price moves (how much volume a given move draws, and whether up moves or down move | tried 3, accepted 0, best |IC| 0.0159
      notes: Volume elasticity to price moves is weak or unstable; the Amihud shift has a stable positive IC but its residual flips in 2021 and its long side fails in 2020.
  N24 (explore, parent R, round 3): Behaviour in cross-sectional rank space, free of return magnitude (average daily rank, rank instability, drift in traded | tried 3, accepted 0, best |IC| 0.0337
      notes: Rank-space behaviour: rank-return volatility has strong IC but is spanned by volatility features; dollar-volume rank trend is short-only; mean rank flips sign.
  N25 (mutate, parent N4, round 3): Instead of loading on the market, the loading on within-pool style spreads (cap-weighted index versus equal-weighted poo | tried 3, accepted 0, best |IC| 0.0096
      notes: Loading on the cap-weighted versus equal-weighted style spread and on breadth is weak or unstable; style exposure adds nothing beyond CORR_INDEX120.
  N26 (mutate, parent N17, round 3): Trading interruptions and long-range price extremes are non-volume events: suspensions (and the repricing on resumption) | tried 3, accepted 0, best |IC| 0.0073
      notes: Suspension counts are weak, resumption returns are too sparse to measure, and extreme timing flips sign; non-volume event timing is not a usable signal.
  N27 (mutate, parent N19, round 3): Within-day timing of trading pressure (close versus VWAP weighted by traded value), intraday co-movement with the market | tried 3, accepted 0, best |IC| 0.0173
      notes: Close-versus-VWAP pressure is short-only and intraday market co-movement or variance share are structurally identical to ROC0; within-day timing adds nothing new.
  N28 (crossover, parent N19, round 3): Lottery demand shows up as extreme gains conditioned on liquidity: extreme gains on thin trading are noise, extreme intr | tried 3, accepted 0, best |IC| 0.0493
      notes: Heavy-volume extreme intraday gains keep a strong negative IC but are short-only; thin-trading extremes and illiquidity peaks are unstable or weak. Lottery-by-liquidity still lacks a long side.
  N29 (crossover, parent N17, round 3): Price-limit events mean different things depending on the volume around them: a limit-up sealed on light volume shows on | tried 3, accepted 0, best |IC| 0.0287
      notes: Limit-up volume share and limit-spike timing have stable negative IC but are redundant with the library; quiet-minus-spike limit counts are short-only. Limit events conditioned on volume are already absorbed.
  N30 (crossover, parent N17, round 3): Volume confirmation of the tails of the return distribution matters: extreme gains on abnormal volume are lottery chasin | tried 3, accepted 0, best |IC| 0.0035
      notes: Volume confirmation of return tails is consistently redundant (residual |IC| < 0.007); tail-day volume reuses information in SPIKE_DAY_RET60 and the Alpha158 volume ratios.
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
  N52 (explore, parent R, round 6): Price trends at the one-year horizon, skipping the most recent month, and position within the annual range capture slow  | tried 3, accepted 0, best |IC| 0.0126
  N53 (explore, parent R, round 6): Returns have annual seasonality and long-run reversal: a stock tends to repeat the return of the same calendar window a  | tried 3, accepted 1, best |IC| 0.0204
  N54 (explore, parent R, round 6): The volatility term structure (current risk versus the stock's own annual norm) and the annual return distribution shape | tried 3, accepted 0, best |IC| 0.0392
  N55 (mutate, parent N4, round 6): Instead of how a stock follows the market, whether it leads the market matters: stocks whose excess returns anticipate t | tried 3, accepted 0, best |IC| 0.0084
  N56 (mutate, parent N17, round 6): Instead of volume events, idiosyncratic news shocks (the largest absolute excess-return days) and their direction mark i | tried 3, accepted 0, best |IC| 0.0158
  N57 (mutate, parent N35, round 6): Instead of changes in return co-movement, changes in how a stock's trading activity couples to its own price moves, and  | tried 3, accepted 0, best |IC| 0.0051
  N58 (crossover, parent N17, round 6): Lottery gains matter most when tied to attention events: a big gain on an abnormal-volume day is speculative chasing tha | tried 3, accepted 0, best |IC| 0.0060
  N59 (crossover, parent N4, round 6): Lottery gains are mispriced mainly in stocks that move independently of the market: idiosyncratic extreme gains reverse, | tried 3, accepted 0, best |IC| 0.0106
  N60 (crossover, parent N35, round 6): Instability in market exposure is a second-moment uncertainty: stocks whose correlation with the market and whose range  | tried 3, accepted 0, best |IC| 0.0038

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  log((high / low))
  log((volume + 1))

== Ledger: 180 candidates: redundant 53, unstable 52, short_only 29, weak 24, accepted 12, unoriginal 6, empty 3, invalid 1 ==

== Previous round (6) ==
  [N51] AMIHUD120 = log((ts_mean((abs(returns) / (dollar_volume + 1)), 120) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0015, -0.0039, 0.0115]
  [N51] DV_LEVEL_NEG60 = -(log((ts_mean(dollar_volume, 60) + 1)))  -> accepted; Rank IC [0.0309, 0.0323, 0.0357]; long bp [5.75, 7.06, 6.33]; turnover 0.0; residual IC [0.0095, 0.0138, 0.0103]
  [N51] DV_CV120 = (ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1))  -> redundant (residual IC [-0.0089, -0.0104, 0.0092] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.049, -0.0476, -0.0092]; long bp [26.75, 37.35, -3.86]; turnover 0.005
  [N52] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.01, 0.0281, -0.0004]
  [N52] HIGH250_PROX = ((close / ts_max(high, 250)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0056, 0.0313, -0.0085]
  [N52] PRICE_POS250 = ((close - ts_min(low, 250)) / ((ts_max(high, 250) - ts_min(low, 250)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0199, 0.0162, -0.0268]
  [N53] SEASONAL_RET_LAG1Y = ((delay(close, 232) / delay(close, 250)) - 1)  -> weak (mean |Rank IC| 0.0080 < 0.015); Rank IC [0.0019, 0.0184, 0.0038]
  [N53] LONG_REVERSAL_60_250 = -(((delay(close, 60) / delay(close, 250)) - 1))  -> accepted; Rank IC [-0.0108, -0.0326, -0.0159]; long bp [6.69, 25.75, 15.33]; turnover 0.007; residual IC [-0.0098, -0.0222, -0.0293]
  [N53] TREND_QUALITY250 = (ts_slope(log(close), 250) * ts_rsquare(log(close), 250))  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC [0.0025, 0.0279, 0.0017]
  [N54] VOL_TERM20_250 = (ts_std(returns, 20) / (ts_std(returns, 250) + 1e-12))  -> short_only (top-quintile excess {'y2019': -12.38, 'y2020': -15.16, 'y2021': 1.8} bp/day: no long-side signal); Rank IC [-0.0322, -0.0216, -0.0471]; long bp [-12.38, -15.16, 1.8]; turnover 0.028
  [N54] RANGE_TERM20_250 = (ts_mean(((high - low) / close), 20) / (ts_mean(((high - low) / close), 250) + 1e-12))  -> short_only (top-quintile excess {'y2019': -4.19, 'y2020': -20.49, 'y2021': -1.26} bp/day: no long-side signal); Rank IC [-0.0447, -0.0216, -0.0512]; long bp [-4.19, -20.49, -1.26]; turnover 0.009
  [N54] SKEW250 = -(ts_skew(returns, 250))  -> redundant (residual IC [0.0069, 0.0037, 0.004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.028, 0.0146, 0.0105]; long bp [7.53, 2.46, 5.56]; turnover 0.006
  [N55] LEAD_MKT120 = ts_corr(delay((returns - mkt_ret), 1), mkt_ret, 120)  -> weak (mean |Rank IC| 0.0064 < 0.015); Rank IC [0.0109, 0.0004, 0.0079]
  [N55] LEAD_STYLE120 = ts_corr(delay((returns - mkt_ret), 1), (index_ret - mkt_ret), 120)  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [0.0014, 0.0233, 0.0004]
  [N55] LEAD_MKT_WEEKLY200 = ts_corr(delay(pct_change(close, 5), 5), ts_sum(mkt_ret, 5), 200)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0054, 0.0111, -0.0139]
  [N56] NEWS_SHOCK_AGE60 = ts_argmax(abs((returns - mkt_ret)), 60)  -> short_only (top-quintile excess {'y2019': 1.15, 'y2020': -8.8, 'y2021': 0.31} bp/day: no long-side signal); Rank IC [-0.0241, -0.0083, -0.015]; long bp [1.15, -8.8, 0.31]; turnover 0.063
  [N56] SHOCK_ASYM60 = ((ts_max((returns - mkt_ret), 60) + ts_min((returns - mkt_ret), 60)) / (ts_std((returns - mkt_ret), 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0197, 0.0014, -0.013]
  [N56] JUMP_NET_COUNT120 = ts_sum(where((abs((returns - mkt_ret)) > (3 * ts_std((returns - mkt_ret), 120))), sign((returns - mkt_ret)), 0), 120)  -> redundant (residual IC [0.004, 0.0129, 0.0045] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0307, -0.0093, -0.0278]; long bp [9.84, -14.05, 17.62]; turnover 0.009
  [N57] PV_DECOUPLE20_120 = (ts_corr(abs(returns), dollar_volume, 20) - ts_corr(abs(returns), dollar_volume, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0009, -0.0161, 0.0017]
  [N57] INDEX_AFFINITY60 = (ts_corr(returns, index_ret, 60) - ts_corr(returns, mkt_ret, 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0132, 0.0124, -0.0128]
  [N57] INDEX_AFFINITY_SHIFT = ((ts_corr(returns, index_ret, 20) - ts_corr(returns, mkt_ret, 20)) - (ts_corr(returns, index_ret, 120) - ts_corr(returns, mkt_ret, 120)))  -> unoriginal (structural similarity 1.00 with CORR_INDEX120)
  [N58] SPIKE_MAXEXRET_TO_VOL60 = (ts_max(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60) / (ts_std(returns, 120) + 1e-12))  -> redundant (residual IC [0.0106, 0.0037, 0.0075] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0291, -0.0276, -0.0301]; long bp [15.89, 10.56, 11.34]; turnover 0.022
  [N58] MAXRET_X_SPIKE_AGE = (rank(ts_max(returns, 20)) * rank(-(ts_argmax(volume, 60))))  -> unoriginal (structural similarity 1.00 with VOL_SPIKE_AGE60)
  [N58] MAXRET_X_DRYUP = (rank(ts_max(returns, 20)) * rank(ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)))  -> redundant (residual IC [-0.0056, -0.0044, 0.0069] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0242, 0.0124, 0.0128]; long bp [5.13, -4.89, 9.95]; turnover 0.066
  [N59] LOTTERY_X_LOWCORR = (rank(ts_max(returns, 20)) * rank(-(ts_corr(returns, mkt_ret, 120))))  -> weak (mean |Rank IC| 0.0061 < 0.015); Rank IC [-0.0017, -0.0109, -0.0056]
  [N59] DOWNMKT_MAX_EXRET60 = (ts_max(where((mkt_ret < -0.005), (returns - mkt_ret), 0), 60) / (ts_std((returns - mkt_ret), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0106 < 0.015); Rank IC [-0.018, -0.0002, -0.0135]
  [N59] MINRET_X_CORR = (rank(ts_min(returns, 20)) * rank(ts_corr(returns, index_ret, 120)))  -> unoriginal (structural similarity 1.00 with CORR_INDEX120)
  [N60] CORR_VOLATILITY120 = ts_std(ts_corr(returns, mkt_ret, 20), 120)  -> redundant (residual IC [0.0024, -0.0007, -0.0001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0283, -0.0108, -0.0126]; long bp [8.88, -0.74, 2.26]; turnover 0.001
  [N60] RANGE_MKT_DECOUPLE20_120 = (ts_corr(((high - low) / close), abs(mkt_ret), 20) - ts_corr(((high - low) / close), abs(mkt_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.016, -0.0103, 0.0057]
  [N60] RANGEVOLVOL_X_DECOUPLE = (rank((ts_std(((high - low) / close), 60) / (ts_mean(((high - low) / close), 60) + 1e-12))) * rank((ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))))  -> unoriginal (structural similarity 1.00 with CORR_DECOUPLE20_120)

== Your task (round 7) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N35: Instead of the level of beta or idiosyncratic risk, the stability of market exposure and the quality of excess-return drift matter: stocks d | factors: ['(ts_mean((returns - mkt_ret), 120) / (ts_std((returns - mkt_ret), 120) + 1e-12))', '(ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))', 'ts_std((ts_cov(returns, mkt_ret, 20) / ((ts_std(mkt_ret, 20) * ts_std(mkt_ret, 20)) + 1e-12)), 120)']
   - 1 x crossover N17 x N53: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Returns have annual seasonality and long-run reversal: a stock tends to repeat the return ]
   - 1 x crossover N35 x N19: [Instead of the level of beta or idiosyncratic risk, the stability of market exposure and t] x [Overnight and intraday returns mean different things depending on liquidity: overnight gap]
   - 1 x crossover N17 x N40: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Lottery-style extreme gains predict reversal mainly when scaled by the stock's normal risk]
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
