You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 300, replace up to 5 names a day,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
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

== Library: 31 factors in 18 families (family size, representative, stats) ==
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
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] XS_RANK_MEAN120 = ts_mean(rank(returns), 120) | Rank IC [0.0064, 0.0302, 0.0115] | long bp [2.66, 10.6, -3.71] | turnover 0.014 | residual IC [0.0043, 0.0251, 0.0035]
  [1] BREADTH_CORR60 = ts_corr(returns, mkt_breadth, 60) | Rank IC [0.0264, 0.0061, 0.0169] | long bp [2.47, -1.87, -0.13] | turnover 0.01 | residual IC [0.0176, 0.0048, 0.0068]
  [1] RANGE_VOV60 = (ts_std(((high / low) - 1), 60) / (ts_mean(((high / low) - 1), 60) + 1e-06)) | Rank IC [-0.0258, -0.0293, -0.0036] | long bp [3.44, 10.67, -0.27] | turnover 0.013 | residual IC [-0.0091, -0.0126, -0.0032]
  [1] MOM_250_20 = ((delay(close, 20) / delay(close, 250)) - 1) | Rank IC [0.0167, 0.0322, 0.0053] | long bp [2.7, 14.37, -1.64] | turnover 0.005 | residual IC [0.0022, 0.0103, 0.0053]
  [1] VOL_AUTOCORR120 = ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 120) | Rank IC [-0.0196, -0.0265, -0.0075] | long bp [4.57, 9.48, 2.42] | turnover 0.003 | residual IC [-0.0203, -0.0056, -0.0008]
  [1] ANNUAL_SEASON_RANK = delay(ts_mean(rank(returns), 20), 228) | Rank IC [0.0141, 0.0221, 0.0148] | long bp [3.81, 7.0, 3.94] | turnover 0.068 | residual IC [0.0025, 0.0126, 0.0059]
  [1] WEEKDAY_SEASON = (((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18)) | Rank IC [-0.0178, -0.0114, -0.0231] | long bp [3.39, 5.64, 4.61] | turnover 1.015 | residual IC [-0.0105, -0.0052, -0.0014]
  [1] RANK_SLOPE120 = ts_slope(ts_mean(rank(returns), 10), 120) | Rank IC [-0.0112, -0.0176, -0.0175] | long bp [1.17, 5.88, 6.9] | turnover 0.006 | residual IC [-0.0058, -0.0119, -0.0009]
  [1] OVERNIGHT_RANK_MEAN120 = ts_mean(rank(((open - delay(close, 1)) / delay(close, 1))), 120) | Rank IC [0.021, 0.0172, 0.0083] | long bp [2.32, 5.0, -1.41] | turnover 0.006 | residual IC [0.0051, 0.007, 0.0078]
  [1] ATTN_SOURCE_GAP120 = (ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120) - ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120)) | Rank IC [-0.0282, -0.0151, -0.0057] | long bp [1.18, -2.74, 2.27] | turnover 0.008 | residual IC [-0.0025, -0.0046, -0.0086]
  [1] TREND_RESI120_VOLADJ = (ts_resi(log(close), 120) / (ts_std(returns, 120) + 0.005)) | Rank IC [-0.0231, -0.0233, -0.0205] | long bp [0.75, 3.17, 1.35] | turnover 0.034 | residual IC [-0.0036, -0.0085, -0.003]

== Hypothesis tree (most recent 40 nodes) ==
  N231 (explore, parent R, round 24): A stock's loading on the large-cap style spread (cap-weighted index return minus equal-weighted pool return) measures it | tried 3, accepted 0, best |IC| 0.0141
      notes: Style-spread correlation and beta are positive in 2019-2020 (0.017-0.024) but flip in 2021; the 60-vs-250 shift is consistent but weak (0.008). Large-cap style loading is regime-dependent, so prune.
  N232 (explore, parent R, round 24): Feedback trading: how strongly a stock's trading activity responds to its own previous-day return shows whether its inve | tried 3, accepted 0, best |IC| 0.0081
      notes: Volume feedback to the previous-day return flips in 2021 in raw and asymmetric forms, and the excess form is near zero (0.004). Feedback trading carries no stable signal, so prune.
  N233 (explore, parent R, round 24): Serial dependence of market-relative returns (daily autocorrelation, weekly autocorrelation, variance ratio) measures ho | tried 3, accepted 0, best |IC| 0.0065
      notes: Excess-return autocorrelation flips; weekly autocorrelation and the variance ratio are negative every year but weak (0.005-0.007). Serial dependence is too weak, so prune.
  N234 (explore, parent R, round 24): Trend quality on half-year and yearly scales (how well log price fits a straight line, signed by its direction, and the  | tried 3, accepted 1, best |IC| 0.0104
      notes: Vol-adjusted 120-day trend residual was accepted (negative every year, 0.021-0.023, positive long bp). Signed R2 is weak at 120 days and redundant at 250 days. Trend residual level is the working ingredient, not trend fit quality.
  N235 (mutate, parent N62, round 24): Instead of calendar recurrence, drawdown resilience: the depth of a stock's worst peak-to-trough loss over the past half | tried 3, accepted 0, best |IC| 0.0168
      notes: Max drawdown is positive every year (0.010-0.021) but short-only (2019 long bp -3.9); vol-adjusted drawdown and worst 10-day excess are consistent but weak (0.010-0.012). Drawdown resilience flags losers only, so prune.
  N236 (mutate, parent N193, round 24): Instead of what drives volume, the information content of volume (Llorente-Michaely-Saar-Wang): whether high-volume retu | tried 3, accepted 0, best |IC| 0.0070
      notes: LMSW volume-return continuation measures are negative but weak (0.005-0.007) and the high-vs-low volume gap flips. Volume information content is not a carrier, so prune.
  N237 (mutate, parent N145, round 24): Instead of the trajectory of standing, the frog-in-the-pan effect (Da-Gurun-Warachka): momentum built from many small mo | tried 3, accepted 0, best |IC| 0.0094
      notes: Frog-in-the-pan information discreteness flips sign in every variant (120 and 250 days, raw and excess). FIP does not work in CSI 300, so prune.
  N238 (crossover, parent N62, round 24): Seasonal volatility: the volatility a stock showed in the coming window one year ago forecasts a recurring event such as | tried 3, accepted 0, best |IC| 0.0076
      notes: Seasonal volatility and range ahead are positive but weak (0.007-0.008), and the idiosyncratic form is zero in 2021. Seasonal volatility does not carry signal, so prune.
  N239 (crossover, parent N193, round 24): Stocks whose trading is driven by market-wide moves and whose activity or volatility does not persist on its own are tra | tried 3, accepted 0, best |IC| 0.0122
      notes: Attention-minus-volume-persistence was a structural copy of VOL_AUTOCORR120; the vol-cluster form is strong raw (0.014-0.029) but redundant; lingering market attention is negative and just weak (0.012). Market attention needs a partner not already in Alpha158 or the library.
  N240 (crossover, parent N193, round 24): Liquidity commonality and the trajectory of cross-sectional standing combine as time variation: a rising share of market | tried 3, accepted 0, best |IC| 0.0207
      notes: Attention inflection is positive every year (0.015) with good long bp, but its residual flips in 2020; standing on big days is near zero; attention minus rank slope is short-only. Attention change over time is close but redundant.
  N241 (explore, parent R, round 25): Gap-fill behaviour: stocks whose opening gaps are repeatedly filled during the session (gap up then trade below the prio | tried 3, accepted 0, best |IC| 0.0068
      notes: Gap-fill rates and balance are near zero (|IC| <= 0.005) and the cross-sectional gap-recovery form flips. Gap-fill behaviour carries no signal, so prune.
  N242 (explore, parent R, round 25): Volume spikiness: whether a stock's trading is concentrated in a few burst days or spread evenly over a quarter separate | tried 3, accepted 0, best |IC| 0.0144
      notes: Volume max share and burst count are negative every year (0.019-0.025) with positive long bp, but redundant (residual flips). The DV-burst excess is just weak (0.0144). Volume spikiness is already in Alpha158 volume ratios.
  N243 (explore, parent R, round 25): Volatility regime: the term structure of idiosyncratic risk (recent month versus the past year) and the asymmetry betwee | tried 3, accepted 0, best |IC| 0.0151
      notes: Idiosyncratic vol term structure is negative every year but short-only; semivol gap and range term are weak (0.008-0.014). Volatility regime levels flag losers, not winners.
  N244 (explore, parent R, round 25): Capture asymmetry against the benchmark: how much of the index's up-day gains versus down-day losses a stock captures me | tried 3, accepted 0, best |IC| 0.0082
      notes: Capture gap, down-day excess and up-vs-down standing all flip in one year. Benchmark capture asymmetry is unstable, so prune.
  N245 (mutate, parent N62, round 25): Instead of calendar recurrence, herding sensitivity: how a stock's market-relative return behaves on days when breadth i | tried 3, accepted 0, best |IC| 0.0087
      notes: Herding sensitivity in correlation, conditional-mean and breadth-gap forms all flip sign. Herding sensitivity does not carry signal, so prune.
  N246 (mutate, parent N193, round 25): Instead of what drives volume, where volume trades within the day's range: a VWAP sitting above the range midpoint shows | tried 3, accepted 0, best |IC| 0.0042
      notes: VWAP position within the range flips (positive only in 2020) in every form; one form used an over-used sub-formula. VWAP-in-range location is not a carrier, so prune.
  N247 (mutate, parent N145, round 25): Instead of close-to-close standing, opening-auction standing: where a stock opens relative to the day's VWAP, ranked acr | tried 3, accepted 0, best |IC| 0.0131
      notes: Open-vs-VWAP standing flips in level forms; the 20-vs-120 shift is positive every year but weak (0.013). Opening-auction standing is a weak ingredient only.
  N248 (crossover, parent N62, round 25): Attention recurs at calendar lags: abnormal trading activity a stock showed in the coming window one year ago (earnings, | tried 3, accepted 0, best |IC| 0.0087
      notes: Seasonal volume ahead is positive but weak (0.009); seasonal DV standing gap flips; the active-excess form broke the look-back limit. Seasonal attention is too weak, so prune.
  N249 (crossover, parent N62, round 25): Seasonal standing is more informative as a trajectory: the change in a stock's cross-sectional standing one year ago acr | tried 3, accepted 0, best |IC| 0.0097
      notes: Seasonal rank inflection broke the look-back limit, the season-minus-current form was a copy of XS_RANK_MEAN120, and the confirmed form is weak (0.010). Seasonal trajectory does not add, so prune.
  N250 (crossover, parent N193, round 25): Stocks whose trading activity responds to market-wide moves and whose own activity and volatility shocks do not persist  | tried 3, accepted 0, best |IC| 0.0039
      notes: Market attention minus persistence is strong raw (0.012-0.037) but residuals flip in 2020-2021; the rank product flips. Market attention combined with persistence remains redundant; needs a return-based partner.
  N251 (explore, parent R, round 26): Anchoring to the 52-week high (George-Hwang): investors under-react to good news for stocks near their annual high, so p | tried 3, accepted 0, best |IC| 0.0123
      notes: Vol-adjusted 52-week-high distance flips in 2021 and high/low recency is weak (0.012); the 250-vs-60 high gap is positive every year but redundant (residual 0.003-0.006). Anchoring is already captured by price-position features, so prune.
  N252 (explore, parent R, round 26): Coskewness (Harvey-Siddique): stocks that do well when the market makes large moves (positive coskewness) are hedges inv | tried 3, accepted 0, best |IC| 0.0126
      notes: Excess coskewness and excess skew flip sign; index coskewness at 250 days is positive every year but weak (0.0126). Coskewness does not carry a stable signal, so prune.
  N253 (explore, parent R, round 26): Extreme-move events: the count of near-limit up and down days over half a year marks stocks with retail speculative epis | tried 3, accepted 0, best |IC| 0.0085
      notes: Big-move and limit-event net counts are negative every year but weak (0.008-0.009); the big-up share flips. Extreme-move counts are too sparse to carry signal, so prune.
  N254 (explore, parent R, round 26): Overnight risk share: stocks whose volatility comes mainly from overnight gaps carry information arriving outside tradin | tried 3, accepted 0, best |IC| 0.0094
      notes: Overnight volatility share and overnight absolute-gap standing flip; the overnight vol term structure is negative every year but weak (0.009). Overnight risk share is not a carrier, so prune.
  N255 (mutate, parent N62, round 26): Instead of calendar recurrence, idiosyncratic (beta-hedged) momentum: the part of half-year and yearly returns not expla | tried 3, accepted 0, best |IC| 0.0049
      notes: Beta-hedged momentum at 120 days and the idiosyncratic Sharpe flip; the 230-day skip-20 form is strong raw (0.020-0.029) but its residual flips in 2021 against MOM_250_20. Idiosyncratic momentum is redundant, so prune.
  N256 (mutate, parent N193, round 26): Instead of what drives volume, liquidity stability: stocks whose traded-value standing is stable over half a year have a | tried 3, accepted 0, best |IC| 0.0153
      notes: DV rank std was a repeat, DV CV flips in 2021, and the DV rank range is negative every year but weak (0.0139). Liquidity stability is consistent but just below the strength bar.
  N257 (mutate, parent N145, round 26): Instead of the trajectory of close-to-close standing, persistent intraday close location: stocks that repeatedly close n | tried 3, accepted 0, best |IC| 0.0122
      notes: 120-day close location flips; upper-shadow standing is positive every year but weak (0.009); the 20-vs-250 close-location shift is negative every year but weak (0.012). Close location is a weak ingredient only.
  N258 (crossover, parent N145, round 26): An improvement in cross-sectional standing is more durable when it happens during a volatility contraction: quiet relati | tried 3, accepted 0, best |IC| 0.0128
      notes: Calm-conditioned inflection is weak (0.013), the range-contraction product flips, and the vol-term scaled inflection is negative every year with positive long bp but its residual flips in 2021. Volatility contraction does not add to standing inflection.
  N259 (crossover, parent N193, round 26): Stocks whose trading is driven by market-wide moves and that hold a strong long-horizon relative standing (excluding the | tried 3, accepted 0, best |IC| 0.0165
      notes: The attention x skip-standing product was a structural copy of XS_RANK_MEAN120, attention minus rank volatility is short-only, and DV-standing market correlation flips. Standing is a poor partner for market attention.
  N260 (crossover, parent N62, round 26): Calendar-recurring strength is more likely to recur when the stock is currently in a calm volatility regime, because rec | tried 3, accepted 0, best |IC| 0.0126
      notes: Calm-range seasonal rank is positive every year but weak (0.0126), vol-adjusted weekday seasonality is near zero, and the vol-term product flips. Calm-regime conditioning does not lift seasonality, so prune.
  N261 (explore, parent R, round 27): Listing maturity: how long a stock has traded is a slow characteristic that no price-volume feature represents; recently | tried 3, accepted 0, best |IC| 0.0084
  N262 (explore, parent R, round 27): Price delay (Hou-Moskowitz): stocks whose returns respond to the market with a lag incorporate information slowly, and t | tried 3, accepted 0, best |IC| 0.0115
  N263 (explore, parent R, round 27): Lottery demand (Bali-Cakici-Whitelaw MAX): retail investors overpay for stocks with occasional extreme up days relative  | tried 3, accepted 0, best |IC| 0.0129
  N264 (explore, parent R, round 27): Long-horizon price-volume coupling: over a full year, stocks whose up moves come with rising volume are accumulated by i | tried 3, accepted 0, best |IC| 0.0095
  N265 (mutate, parent N62, round 27): Instead of calendar recurrence, quiet-day drift: market-relative returns earned on low-volume days reflect gradual, unat | tried 3, accepted 0, best |IC| 0.0149
  N266 (mutate, parent N193, round 27): Instead of what drives volume, volume-volatility elasticity: if a stock's volume surges come with wide ranges, its tradi | tried 3, accepted 0, best |IC| 0.0068
  N267 (mutate, parent N145, round 27): Instead of return standing, traded-value standing: a stock climbing the cross-sectional ranking of traded value relative | tried 3, accepted 0, best |IC| 0.0151
  N268 (crossover, parent N33, round 27): Long-horizon trend strength is more reliable when the stock's volatility and trading activity do not cluster: steady tre | tried 3, accepted 0, best |IC| 0.0146
  N269 (crossover, parent N145, round 27): Acceleration of relative strength is informative when measured in volatility units or when uncertainty about volatility  | tried 3, accepted 0, best |IC| 0.0040
  N270 (crossover, parent N193, round 27): Market-driven attention (trading that reacts to index moves rather than own news) is a strong raw signal; paired with lo | tried 3, accepted 0, best |IC| 0.0083

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((high - low) / vwap)
  ((open - delay(close, 1)) / delay(close, 1))
  (abs(returns) / (dollar_volume + 1))
  (open - delay(close, 1))
  (open / delay(close, 1))
  (volume / ts_mean(volume, 20))
  abs((returns - mkt_ret))
  delay((returns - mkt_ret), 1)
  log((age + 1))
  log((dollar_volume + 1))
  log((volume + 1))
  ts_mean(rank(dollar_volume), 20)
  ts_mean(rank(returns), 20)
  ts_mean(rank(returns), 60)

== Ledger: 810 candidates: unstable 327, weak 295, redundant 76, unoriginal 38, short_only 35, invalid 14, accepted 11, repeat 5, too_complex 4, empty 4, overused 1 ==

== Previous round (27) ==
  [N261] LISTING_AGE_LOG = log((age + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0042, -0.0016, 0.0056]
  [N261] YOUNG_EXCESS_MOM60 = (ts_sum((returns - mkt_ret), 60) / log((age + 10)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.012, 0.0081, -0.0119]
  [N261] AGE_CALM_GAP = (rank(log((age + 1))) - rank(ts_std(returns, 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0088, -0.0014, 0.0178]
  [N262] PRICE_DELAY_INDEX120 = ts_corr(returns, delay(index_ret, 1), 120)  -> weak (mean |Rank IC| 0.0108 < 0.015); Rank IC [-0.0217, -0.0046, -0.0061]
  [N262] PRICE_DELAY_EXCESS250 = ts_corr((returns - mkt_ret), delay(mkt_ret, 1), 250)  -> redundant (residual IC [-0.0061, 0.0051, 0.0055] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.027, -0.0115, -0.0101]; long bp [4.79, -1.38, 0.19]; turnover 0.005
  [N262] PRICE_DELAY_WEEK120 = ts_corr(returns, ts_sum(delay(index_ret, 1), 4), 120)  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [-0.0196, -0.0139, -0.001]
  [N263] MAX_JUMP_VOLADJ = (ts_max(returns, 20) / (ts_std(returns, 120) + 0.005))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [-0.0099, -0.0082, -0.0154]
  [N263] MAX_MIN_ASYM60 = ((ts_max((returns - mkt_ret), 60) + ts_min((returns - mkt_ret), 60)) / (ts_std((returns - mkt_ret), 60) + 0.005))  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC [-0.0139, -0.0032, -0.0041]
  [N263] XS_EXTREME_DAY_NET120 = (ts_mean((rank(returns) > 0.95), 120) - ts_mean((rank(returns) < 0.05), 120))  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [0.0086, 0.0294, 0.0007]
  [N264] RET_VCHG_CORR250 = ts_corr(returns, (volume / delay(volume, 1)), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0084, -0.0251, 0.0162]
  [N264] RET_DV_RANKCORR250 = ts_corr(rank(returns), rank(dollar_volume), 250)  -> weak (mean |Rank IC| 0.0095 < 0.015); Rank IC [-0.0188, -0.0042, -0.0054]
  [N264] PV_CORR_SHIFT60_250 = (ts_corr(returns, (volume / delay(volume, 1)), 60) - ts_corr(returns, (volume / delay(volume, 1)), 250))  -> weak (mean |Rank IC| 0.0091 < 0.015); Rank IC [-0.0077, -0.0027, -0.017]
  [N265] QUIET_DAY_EXCESS120 = ts_sum(((returns - mkt_ret) * (volume < ts_median(volume, 60))), 120)  -> weak (mean |Rank IC| 0.0149 < 0.015); Rank IC [0.0114, 0.0256, 0.0076]
  [N265] QUIET_MINUS_LOUD120 = ts_sum(((returns - mkt_ret) * ((volume < ts_median(volume, 60)) - (volume > ts_median(volume, 60)))), 120)  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC [0.0154, 0.0082, 0.0085]
  [N265] QUIET_DAY_RANK200_SKIP20 = delay(ts_mean((rank(returns) * (dollar_volume < ts_median(dollar_volume, 20))), 200), 20)  -> redundant (residual IC [0.0095, 0.0038, 0.0002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0263, 0.0305, 0.0143]; long bp [0.28, 2.37, -1.05]; turnover 0.007
  [N266] VOLSURGE_RANGE_CORR120 = ts_corr((volume / ts_mean(volume, 60)), ((high - low) / vwap), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0043, -0.0065, 0.0044]
  [N266] DV_RANGE_RANKCORR120 = ts_corr(rank(dollar_volume), rank(((high - low) / vwap)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0077, -0.0205, 0.0077]
  [N266] VOLSURGE_BODY_CORR120 = ts_corr((volume / ts_mean(volume, 60)), (abs((close - open)) / vwap), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0053, -0.004, -0.0009]
  [N267] DV_STANDING_SHIFT20_250 = (ts_mean(rank(dollar_volume), 20) - ts_mean(rank(dollar_volume), 250))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [-0.0173, -0.0047, -0.0137]
  [N267] DV_STANDING_TSRANK250 = ts_rank(ts_mean(rank(dollar_volume), 20), 230)  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [-0.0214, -0.0069, -0.0147]
  [N267] DV_STANDING_SHIFT_Z = ((ts_mean(rank(dollar_volume), 20) - ts_mean(rank(dollar_volume), 120)) / (ts_std(rank(dollar_volume), 120) + 0.01))  -> short_only (top-quintile excess {'y2019': 0.18, 'y2020': -2.5, 'y2021': 1.79} bp/day: no long-side signal); Rank IC [-0.0185, -0.0093, -0.0175]; long bp [0.18, -2.5, 1.79]; turnover 0.006
  [N268] HIGH250_MINUS_VOLCLUSTER = (rank((close / ts_max(close, 250))) - rank(ts_corr(abs(returns), delay(abs(returns), 1), 120)))  -> weak (mean |Rank IC| 0.0146 < 0.015); Rank IC [0.0145, 0.0247, 0.0045]
  [N268] MOM_SKIP_X_DV_NONPERSIST = (((delay(close, 20) / delay(close, 230)) - 1) * (1 - ts_corr(dollar_volume, delay(dollar_volume, 1), 120)))  -> redundant (residual IC [0.0091, 0.0019, -0.0047] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0155, 0.0293, 0.0037]; long bp [4.3, 15.34, -1.82]; turnover 0.006
  [N268] TREND_SHARPE_MINUS_VOLCLUSTER = (rank((ts_slope(log(close), 250) / (ts_std(returns, 250) + 0.005))) - rank(ts_corr(abs(returns), delay(abs(returns), 1), 120)))  -> redundant (residual IC [-0.0006, 0.004, -0.0001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.022, 0.0293, 0.0039]; long bp [3.9, 11.43, -0.47]; turnover 0.004
  [N269] EXCESS_ACCEL_VOLADJ = ((ts_sum((returns - mkt_ret), 40) - delay(ts_sum((returns - mkt_ret), 40), 40)) / (ts_std(returns, 120) + 0.005))  -> redundant (residual IC [-0.0044, 0.0003, -0.0018] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0236, -0.0124, -0.0177]; long bp [1.86, 2.1, 2.49]; turnover 0.041
  [N269] RANK_INFLECT_LOW_VOV = ((ts_mean(rank(returns), 40) - delay(ts_mean(rank(returns), 40), 40)) / ((ts_std(ts_std(returns, 20), 120) / (ts_std(returns, 120) + 0.001)) + 0.5))  -> redundant (residual IC [-0.0022, -0.0013, -0.0022] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.019, -0.0174, -0.0173]; long bp [1.29, 6.85, 2.07]; turnover 0.054
  [N269] RANK_INFLECT_X_VWAPRANGE_CONTRACT = ((ts_mean(rank(returns), 30) - delay(ts_mean(rank(returns), 30), 60)) * rank((ts_mean(((high - low) / vwap), 120) - ts_mean(((high - low) / vwap), 20))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0064, -0.0003, 0.006]
  [N270] DVATTN_X_HIGH250 = (rank(ts_corr((dollar_volume / ts_mean(dollar_volume, 20)), abs(index_ret), 120)) * rank((close / ts_max(close, 250))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0034, 0.0007, -0.0024]
  [N270] DVATTN_PLUS_MOM_SKIP = (rank(ts_corr((dollar_volume / ts_mean(dollar_volume, 20)), abs(index_ret), 120)) + rank(((delay(close, 20) / delay(close, 200)) - 1)))  -> redundant (residual IC [0.0036, 0.0025, 0.0002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0279, 0.0275, 0.0129]; long bp [1.99, 9.1, -2.1]; turnover 0.008
  [N270] DVATTN_SIGNED_BY_TREND = (ts_corr((dollar_volume / ts_mean(dollar_volume, 20)), abs(index_ret), 120) * sign(ts_slope(log(close), 250)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0174, 0.0176, -0.0101]

== Your task (round 28) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N62: Stock returns have seasonality at fixed calendar lags (the same period one year earlier, and the same weekday). Recurring flows such as earn | factors: ['delay(ts_sum((returns - mkt_ret), 20), 228)', 'delay(ts_mean(rank(returns), 20), 228)', '(((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 18))']
   - 1 x mutate N193: Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves while others react to their own news; stocks whose v | factors: ['ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120)', 'ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120)', '(ts_corr((volume / ts_mean(volume, 20)), signed_power((returns - mkt_ret), 2), 120) - ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 120))']
   - 1 x mutate N145: Instead of calendar recurrence, the inflection of a stock's cross-sectional standing (relative-strength acceleration between consecutive qua | factors: ['(ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60))', 'ts_slope(ts_mean(rank(returns), 10), 120)', '((ts_mean(rank(returns), 60) - delay(ts_mean(rank(returns), 60), 60)) / (ts_std(rank(returns), 120) + 0.01))']
   - 1 x crossover N62 x N33: [Stock returns have seasonality at fixed calendar lags (the same period one year earlier, a] x [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus]
   - 1 x crossover N193 x N5: [Liquidity commonality: some stocks' trading activity reacts mainly to market-wide moves wh] x [Long-horizon trend strength and smoothness (12-1 momentum, trend R-squared, 52-week high p]
   - 1 x crossover N33 x N9: [Persistence of trading activity and of volatility (volume autocorrelation, volatility clus] x [Volatility regimes (short-versus-long vol, range expansion, vol-of-vol) indicate uncertain]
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
