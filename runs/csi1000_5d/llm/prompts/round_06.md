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

== Library: 30 factors in 18 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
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
  N42 (explore, parent R, round 5): Systematic skewness (coskewness) is priced: stocks that gain when the market makes large moves in either direction are l | tried 3, accepted 0, best |IC| 0.0028
  N43 (explore, parent R, round 5): Intraday support on market down days reveals latent demand: stocks that close near their high or recover far off their l | tried 3, accepted 0, best |IC| 0.0205
  N44 (explore, parent R, round 5): Listing age is a slow information-uncertainty variable: seasoned stocks are better understood and less speculative, and  | tried 3, accepted 0, best |IC| 0.0141
  N45 (mutate, parent N4, round 5): Instead of return co-movement with the market, the way a stock's next-day excess return responds to yesterday's volume-s | tried 3, accepted 0, best |IC| 0.0050
  N46 (mutate, parent N17, round 5): Instead of volume spikes, range-compression events (days whose high-low range is the narrowest of recent weeks) mark vol | tried 3, accepted 0, best |IC| 0.0105
  N47 (mutate, parent N35, round 5): Instead of the stability of market exposure, the persistence of trading activity matters: smooth, autocorrelated traded  | tried 3, accepted 0, best |IC| 0.0144
  N48 (crossover, parent N19, round 5): Heavy-trading intraday moves are informative (N19) and lottery gains matter when scaled by normal risk (N40): the larges | tried 3, accepted 0, best |IC| 0.0321
  N49 (crossover, parent N4, round 5): Idiosyncratic risk is priced (N4) and the structure of market exposure matters (N35): what matters is how co-movement an | tried 3, accepted 0, best |IC| 0.0081
  N50 (crossover, parent N35, round 5): Excess-return drift quality (N35) and lottery jumps (N40) interact: drift that comes from many steady days continues, wh | tried 3, accepted 0, best |IC| 0.0086

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  log((high / low))
  log((volume + 1))

== Ledger: 150 candidates: redundant 47, unstable 43, short_only 26, weak 18, accepted 10, empty 3, unoriginal 2, invalid 1 ==

== Previous round (5) ==
  [N41] VOL_UP_RANGE_DOWN20_120 = (rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 120) + 1))) - rank((ts_mean(log((high / low)), 20) / (ts_mean(log((high / low)), 120) + 1e-12))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0035, 0.0095, -0.0136]
  [N41] RANGE_DV_CORR60 = ts_corr(log((high / low)), log((dollar_volume + 1)), 60)  -> redundant (residual IC [-0.0029, 0.0056, 0.0031] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0432, -0.0284, -0.0188]; long bp [19.76, 12.17, 11.43]; turnover 0.017
  [N41] RANGE_PER_DV_SHIFT20_120 = ((ts_mean((log((high / low)) / log((dollar_volume + 1))), 20) / (ts_mean((log((high / low)) / log((dollar_volume + 1))), 120) + 1e-12)) - 1)  -> short_only (top-quintile excess {'y2019': -9.0, 'y2020': -14.43, 'y2021': 2.14} bp/day: no long-side signal); Rank IC [-0.0378, -0.0257, -0.0456]; long bp [-9.0, -14.43, 2.14]; turnover 0.013
  [N42] COSKEW120 = (ts_mean(((returns - ts_mean(returns, 120)) * signed_power((mkt_ret - ts_mean(mkt_ret, 120)), 2)), 120) / ((ts_std(returns, 120) * signed_power(ts_std(mkt_ret, 120), 2)) + 1e-12))  -> redundant (residual IC [0.0032, 0.0062, -0.0072] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0471, 0.0313, 0.0331]; long bp [12.45, 2.43, 16.85]; turnover 0.006
  [N42] CORR_ABSMKT120 = ts_corr(returns, abs(mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0036, -0.0029, -0.0083]
  [N42] EXRET_ABSMKT_CORR60 = ts_corr((returns - mkt_ret), abs(mkt_ret), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0005, 0.0059, -0.0149]
  [N43] DOWNMKT_CLOSELOC60 = ts_mean(where((mkt_ret < 0), ((close - low) / ((high - low) + 1e-12)), 0.5), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0278, 0.0041, -0.0379]
  [N43] DOWNMKT_RECOVERY120 = (ts_mean(where((mkt_ret < -0.01), log((close / low)), 0), 120) / (ts_mean(log((high / low)), 120) + 1e-12))  -> weak (mean |Rank IC| 0.0126 < 0.015); Rank IC [-0.0169, -0.0023, -0.0185]
  [N43] UP_DOWN_CLOSELOC_SPREAD60 = (ts_mean(where((mkt_ret < 0), ((close - low) / ((high - low) + 1e-12)), 0.5), 60) - ts_mean(where((mkt_ret > 0), ((close - low) / ((high - low) + 1e-12)), 0.5), 60))  -> redundant (residual IC [-0.0036, 0.0011, -0.01] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0288, -0.0066, -0.0357]; long bp [5.15, -2.14, 22.78]; turnover 0.011
  [N44] AGE_LOG = log((age + 1))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0068, 0.0107, 0.0248]
  [N44] AGE_X_LOWVOL120 = (rank(age) * rank(-(ts_std(returns, 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.001, 0.0041, -0.0076]
  [N44] AGE_MINUS_ATTN250 = (rank(age) - rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1))))  -> redundant (residual IC [0.0043, -0.0061, 0.0167] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0376, 0.0161, 0.0555]; long bp [7.84, -6.01, 10.34]; turnover 0.002
  [N45] FLOW_REVERSAL_GAMMA120 = ts_corr((returns - mkt_ret), delay((sign((returns - mkt_ret)) * log((dollar_volume + 1))), 1), 120)  -> redundant (residual IC [-0.0087, 0.0029, -0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.024, -0.0106, -0.0129]; long bp [9.15, 1.76, 2.96]; turnover 0.011
  [N45] VR_WEIGHTED_AUTOCORR120 = ts_corr((returns - mkt_ret), delay(((returns - mkt_ret) * (dollar_volume / (ts_mean(dollar_volume, 20) + 1))), 1), 120)  -> redundant (residual IC [-0.0087, 0.0082, 0.0003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0237, -0.0082, -0.0171]; long bp [3.32, -6.17, 4.81]; turnover 0.015
  [N45] LAGDV_IDIOMOVE_CORR120 = ts_corr(abs((returns - mkt_ret)), delay((dollar_volume / (ts_mean(dollar_volume, 60) + 1)), 1), 120)  -> redundant (residual IC [-0.0137, -0.0032, 0.0018] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0364, -0.0287, -0.0105]; long bp [20.36, 24.92, 13.02]; turnover 0.01
  [N46] NARROW_RANGE_DAYS60 = ts_sum((log((high / low)) <= ts_min(log((high / low)), 20)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0074, -0.0059, 0.016]
  [N46] NARROW_RANGE_AGE60 = ts_argmin(log((high / low)), 60)  -> weak (mean |Rank IC| 0.0105 < 0.015); Rank IC [0.0088, 0.007, 0.0156]
  [N46] POST_SQUEEZE_EXRET60 = ts_sum(where((delay(log((high / low)), 1) <= delay(ts_min(log((high / low)), 20), 1)), (returns - mkt_ret), 0), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0064, 0.0028, -0.0117]
  [N47] DV_AUTOCORR60 = ts_corr(dollar_volume, delay(dollar_volume, 1), 60)  -> redundant (residual IC [-0.0068, -0.0133, 0.0035] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0251, -0.0389, -0.0127]; long bp [10.19, 31.96, -5.3]; turnover 0.019
  [N47] DV_TREND_R2_120 = ts_rsquare(log((dollar_volume + 1)), 120)  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [-0.0082, -0.028, -0.0069]
  [N47] DV_RANK_PERSIST120 = ts_corr(rank(dollar_volume), delay(rank(dollar_volume), 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0105, -0.0207, 0.0056]
  [N48] HIGHDV_MAXINTRA_TO_VOL20 = (ts_max(where((dollar_volume > ts_mean(dollar_volume, 20)), log((close / open)), 0), 20) / (ts_std(returns, 120) + 1e-12))  -> short_only (top-quintile excess {'y2019': 12.74, 'y2020': -16.23, 'y2021': -7.94} bp/day: no long-side signal); Rank IC [-0.0453, -0.0186, -0.0324]; long bp [12.74, -16.23, -7.94]; turnover 0.055
  [N48] HIGHDV_GIVEBACK_TO_VOL20 = (ts_sum(where((dollar_volume > ts_mean(dollar_volume, 20)), log((high / close)), 0), 20) / (ts_std(returns, 60) + 1e-12))  -> short_only (top-quintile excess {'y2019': 9.86, 'y2020': -15.31, 'y2021': -18.28} bp/day: no long-side signal); Rank IC [-0.0352, -0.0088, -0.0022]; long bp [9.86, -15.31, -18.28]; turnover 0.026
  [N48] JUMPDAY_INTRA_SHARE60 = ts_mean(where(((returns - mkt_ret) > (2 * ts_std(returns, 60))), log((close / open)), 0), 60)  -> redundant (residual IC [0.0023, 0.0057, -0.0012] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.053, -0.0386, -0.0559]; long bp [24.99, 5.81, 23.27]; turnover 0.016
  [N49] DOWN_UP_CORR_ASYM120 = (ts_corr(where((mkt_ret < 0), returns, 0), where((mkt_ret < 0), mkt_ret, 0), 120) - ts_corr(where((mkt_ret > 0), returns, 0), where((mkt_ret > 0), mkt_ret, 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0002, 0.0041, 0.0204]
  [N49] IDIO_SHARE60 = (ts_std((returns - mkt_ret), 60) / (ts_std(returns, 60) + 1e-12))  -> redundant (residual IC [-0.0036, 0.0048, -0.0026] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0559, -0.026, -0.0451]; long bp [21.95, 3.04, 35.37]; turnover 0.014
  [N49] DOWNSIDE_IDIO_SHARE60 = (ts_std(min((returns - mkt_ret), 0), 60) / (ts_std((returns - mkt_ret), 60) + 1e-12))  -> redundant (residual IC [0.0022, -0.0033, 0.0003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0455, 0.0175, 0.0405]; long bp [11.27, -11.73, 15.62]; turnover 0.025
  [N50] EXRET_EXMAX_DRIFT60 = ((ts_sum((returns - mkt_ret), 60) - ts_max((returns - mkt_ret), 60)) / (ts_std((returns - mkt_ret), 60) + 1e-12))  -> redundant (residual IC [-0.0122, 0.0021, -0.0054] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0515, -0.0177, -0.057]; long bp [18.51, -10.43, 17.06]; turnover 0.021
  [N50] EXRET_MEDIAN_MINUS_MEAN60 = (ts_median((returns - mkt_ret), 60) - ts_mean((returns - mkt_ret), 60))  -> redundant (residual IC [0.0062, 0.0032, 0.0049] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0511, 0.0405, 0.0419]; long bp [11.35, 6.47, 14.08]; turnover 0.033
  [N50] EXRET_MAX_CONCENTRATION60 = (ts_max((returns - mkt_ret), 60) / (ts_sum(abs((returns - mkt_ret)), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [-0.0167, -0.0031, -0.0061]

== Your task (round 6) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N35: Instead of the level of beta or idiosyncratic risk, the stability of market exposure and the quality of excess-return drift matter: stocks d | factors: ['(ts_mean((returns - mkt_ret), 120) / (ts_std((returns - mkt_ret), 120) + 1e-12))', '(ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))', 'ts_std((ts_cov(returns, mkt_ret, 20) / ((ts_std(mkt_ret, 20) * ts_std(mkt_ret, 20)) + 1e-12)), 120)']
   - 1 x crossover N17 x N40: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Lottery-style extreme gains predict reversal mainly when scaled by the stock's normal risk]
   - 1 x crossover N4 x N40: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [Lottery-style extreme gains predict reversal mainly when scaled by the stock's normal risk]
   - 1 x crossover N35 x N32: [Instead of the level of beta or idiosyncratic risk, the stability of market exposure and t] x [Uncertainty about uncertainty: how much a stock's own volatility fluctuates (vol-of-vol) a]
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
