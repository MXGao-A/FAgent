You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 300, rebalance every 5 days, replacing up to 10 names,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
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

== Library: 46 factors in 33 families (family size, representative, stats) ==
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
  [1] VOL_ABSMKT_CORR60 = ts_corr(log((volume + 1)), abs(mkt_ret), 60) | Rank IC [0.0355, 0.0068, 0.0271] | long bp [9.76, -11.38, 2.26] | turnover 0.02 | residual IC [0.005, 0.0093, 0.0177]
  [1] QUIET_HIGH52 = (rank((close / ts_max(high, 250))) - rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 240) + 1)))) | Rank IC [0.0165, 0.0302, 0.0132] | long bp [-0.53, 13.38, 2.65] | turnover 0.016 | residual IC [0.0121, 0.0059, 0.0092]
  [1] FAILED_LIMITUP60 = ts_sum(((((high / delay(close, 1)) - 1) > 0.095) * (1 - limit_up)), 60) | Rank IC [-0.0147, -0.0119, -0.0245] | long bp [nan, nan, nan] | turnover 0.014 | residual IC [-0.0042, -0.0087, -0.0054]
  [1] SPIKE_DAY_RET60 = ts_sum(where((volume > (2 * ts_mean(volume, 120))), (returns - mkt_ret), 0), 60) | Rank IC [-0.0317, -0.037, -0.0212] | long bp [10.73, 0.6, 9.01] | turnover 0.02 | residual IC [-0.0008, -0.0139, -0.0018]
  [1] RANGE_VOLVOL60 = (ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-12)) | Rank IC [-0.0548, -0.0632, -0.0006] | long bp [15.75, 54.34, -4.52] | turnover 0.013 | residual IC [-0.0256, -0.0133, -0.005]
  [1] HIGH52_NO_SPIKE = (rank((close / ts_max(high, 250))) - rank(ts_sum((volume > (2 * ts_mean(volume, 120))), 120))) | Rank IC [0.024, 0.0536, 0.0009] | long bp [9.71, 43.71, -14.39] | turnover 0.008 | residual IC [0.0041, 0.0181, 0.0069]
  [1] STEADY_YEAR_RANK = (rank(ts_rank(close, 250)) - rank(ts_max(returns, 60))) | Rank IC [0.007, 0.0416, 0.0078] | long bp [-13.77, 18.44, 0.0] | turnover 0.023 | residual IC [0.004, 0.0002, 0.0166]
  [1] SEASONAL_REL_RET20 = delay(ts_sum((returns - mkt_ret), 20), 230) | Rank IC [0.0169, 0.0287, 0.0167] | long bp [12.98, 30.46, 17.31] | turnover 0.062 | residual IC [0.0116, 0.0066, 0.0007]
  [1] SEASONAL_UPBREADTH_REL = delay(ts_sum(where((mkt_breadth > 0.6), (returns - mkt_ret), 0), 20), 230) | Rank IC [0.0341, 0.0303, 0.0223] | long bp [25.54, 28.99, 21.18] | turnover 0.044 | residual IC [0.0075, 0.0119, 0.0085]
  [1] CLOSE_VWAP_TREND = (ts_mean(rank(((close - vwap) / vwap)), 20) - ts_mean(rank(((close - vwap) / vwap)), 120)) | Rank IC [-0.0207, -0.0268, -0.0033] | long bp [12.69, 14.58, -2.39] | turnover 0.077 | residual IC [-0.0076, -0.0063, -0.0055]
  [1] QUIET_YEAR_VWAP_RANK = (rank(ts_rank(vwap, 250)) - rank(ts_mean(where((volume > ts_mean(volume, 60)), ((close - vwap) / vwap), 0), 20))) | Rank IC [0.0141, 0.0391, 0.0001] | long bp [9.82, 28.01, -6.27] | turnover 0.054 | residual IC [0.0066, 0.0078, 0.0155]
  [1] VWAP_YEAR_POS_MINUS_PRESSURE = (rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20))) | Rank IC [0.0149, 0.0415, 0.0066] | long bp [5.18, 20.87, -0.83] | turnover 0.05 | residual IC [0.0034, 0.0017, 0.0132]
  [1] IDIO_MOM_CLOSE_DISCIPLINE = (rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60))) | Rank IC [0.0163, 0.057, 0.011] | long bp [-6.27, 17.93, -1.03] | turnover 0.014 | residual IC [0.0032, 0.0151, 0.0045]
  [1] CONTINUOUS_IDIO_MOM = (rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20))) | Rank IC [0.0362, 0.053, 0.0225] | long bp [-0.25, 15.41, -0.79] | turnover 0.009 | residual IC [0.012, 0.0145, 0.0086]
  [1] FROG_PAN120 = (sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5)) | Rank IC [-0.0151, -0.0377, -0.0096] | long bp [-1.21, 13.32, 11.89] | turnover 0.06 | residual IC [-0.0033, -0.0001, -0.0117]
  [1] INDEX_BEAT_FREQ250 = (ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20)) | Rank IC [0.0427, 0.0152, 0.0116] | long bp [11.67, -3.38, 0.62] | turnover 0.062 | residual IC [0.0056, 0.0053, 0.0061]
  [1] DOWN_INDEX_BEAT_FREQ_GAP = (ts_mean(where((index_ret < 0), (returns > index_ret), 0.5), 250) - ts_mean(where((index_ret < 0), (returns > index_ret), 0.5), 20)) | Rank IC [0.0311, 0.0097, 0.0195] | long bp [8.33, -4.25, 1.92] | turnover 0.053 | residual IC [0.0117, 0.0036, 0.008]
  [1] BREAKOUT_FREQ_GAP230 = (ts_mean((close > delay(ts_max(close, 20), 1)), 230) - ts_mean((close > delay(ts_max(close, 20), 1)), 20)) | Rank IC [0.0547, 0.0434, 0.0039] | long bp [21.89, 37.0, -7.19] | turnover 0.019 | residual IC [0.013, 0.0203, 0.0057]
  [1] BEAT_BREAKOUT_FREQ_GAP = (ts_mean(((returns > index_ret) * (close > delay(ts_max(close, 20), 1))), 230) - ts_mean(((returns > index_ret) * (close > delay(ts_max(close, 20), 1))), 20)) | Rank IC [0.0573, 0.0456, 0.0047] | long bp [27.47, 33.49, -2.06] | turnover 0.021 | residual IC [0.0066, 0.0114, 0.0038]
  [1] REL_MONTH_POS_FREQ_GAP = (ts_mean((ts_sum((returns - index_ret), 20) > 0), 230) - ts_mean((ts_sum((returns - index_ret), 20) > 0), 20)) | Rank IC [0.0362, 0.0297, 0.0217] | long bp [5.63, 9.12, 0.02] | turnover 0.006 | residual IC [0.0119, 0.0081, 0.0047]
  [1] INTRADAY_RANK_MEAN250 = ts_mean(rank((log(close) - log(open))), 250) | Rank IC [0.0078, 0.0407, 0.0087] | long bp [11.12, 33.84, -6.08] | turnover 0.008 | residual IC [0.0081, 0.0049, 0.0067]
  [1] REL_CONVEXITY_GAP = (ts_corr((returns - index_ret), abs(index_ret), 250) - ts_corr((returns - index_ret), abs(index_ret), 60)) | Rank IC [0.0057, 0.0128, 0.0401] | long bp [0.86, -2.23, 29.85] | turnover 0.021 | residual IC [0.0133, 0.0011, 0.0122]
  [1] CALM_DAY_FREQ_GAP = (ts_mean(((high / low) < ts_median((high / low), 60)), 190) - ts_mean(((high / low) < ts_median((high / low), 60)), 20)) | Rank IC [-0.0195, -0.0129, -0.0292] | long bp [6.9, -4.45, 8.52] | turnover 0.021 | residual IC [-0.0092, -0.0043, -0.004]
  [1] CLOSE_ABOVE_VWAP_FREQ_GAP = (ts_mean((close > vwap), 250) - ts_mean((close > vwap), 20)) | Rank IC [0.0224, 0.0168, 0.0079] | long bp [8.94, -2.43, 1.47] | turnover 0.059 | residual IC [0.0067, 0.0081, 0.0004]
  [1] BREADTH_EXTREME_CONVEXITY_GAP = (ts_corr((returns - mkt_ret), abs((mkt_breadth - 0.5)), 250) - ts_corr((returns - mkt_ret), abs((mkt_breadth - 0.5)), 60)) | Rank IC [0.0118, 0.0283, 0.0207] | long bp [-0.57, 27.17, 19.29] | turnover 0.022 | residual IC [0.0001, 0.0236, 0.0103]
  [1] EXT_DAY_BEAT_SHARE_GAP = (ts_mean(where((abs((mkt_breadth - 0.5)) > 0.25), (returns > mkt_ret), 0.5), 250) - ts_mean(where((abs((mkt_breadth - 0.5)) > 0.25), (returns > mkt_ret), 0.5), 60)) | Rank IC [0.0276, 0.0299, 0.0363] | long bp [5.02, 26.81, 25.35] | turnover 0.022 | residual IC [0.0046, 0.0122, 0.0068]

== Hypothesis tree (most recent 40 nodes) ==
  N261 (explore, parent R, round 27): Price impact / illiquidity regime: stocks whose recent Amihud price impact (absolute return per unit of traded value) ha | tried 3, accepted 0, best |IC| 0.0153
      notes: Amihud impact gaps are one-signed raw only in the gap form (-0.017,-0.006,-0.023) but short-only; the rank trend flips; the down-day impact gap is strong raw (-0.039 to -0.020) but redundant. Price impact is spanned by volume and volatility features; close.
  N262 (explore, parent R, round 27): Trend quality at long horizons: a smooth, linear yearly price path (high R-squared of log price on time) with positive s | tried 3, accepted 0, best |IC| 0.0266
      notes: The signed R-squared gap is one-signed with good long bp (10, 19, 28) but its residual is near zero; the 250-day signed R-squared flips in 2021 and the trend residual is short-only. Trend quality is spanned by momentum and breakout features.
  N263 (explore, parent R, round 27): Downside versus upside co-movement: stocks whose relative return holds up specifically on index down days (low downside  | tried 3, accepted 0, best |IC| 0.0178
      notes: Downside correlation gap is weak (0.012); the down-minus-up beta and down-day depth gap flip. Splitting co-movement into up and down sides does not work; only the convexity forms against abs moves carry signal.
  N264 (explore, parent R, round 27): Gap-fill behaviour: when a stock gaps up at the open but then trades back below the prior close (gap filled), the gap wa | tried 3, accepted 0, best |IC| 0.0097
      notes: Gap-hold frequency is weak; gap-fill share and gap-down reclaim flip in 2021. Gap-fill behaviour adds nothing in CSI 300; close.
  N265 (mutate, parent N65, round 27): Instead of continuity of relative price gains, stability of trading interest: stocks whose traded value is steady day to | tried 3, accepted 0, best |IC| 0.0325
      notes: Value stability gap is weak; the median/mean value ratio is strong in 2019-20 (0.053, 0.054) but flips in 2021; the median value shift flips. Trading-interest stability hits the 2021 break.
  N266 (mutate, parent N59, round 27): Instead of the close versus VWAP within the session, the split of long-horizon returns into overnight and intraday parts | tried 3, accepted 0, best |IC| 0.0061
      notes: Overnight momentum, overnight-minus-intraday and overnight share all flip sign. Splitting long-horizon returns into sessions is unstable; close.
  N267 (mutate, parent N29, round 27): Instead of long-horizon price strength, drawdown recovery dynamics: how far the stock has recovered from its yearly low  | tried 3, accepted 0, best |IC| 0.0180
      notes: Underwater time, recovery speed and drawdown depth ratio all flip (strong 2020, negative 2021). Drawdown recovery shares the long-horizon 2021 break; close.
  N268 (crossover, parent N95, round 27): Breakouts that happen on lopsided-market days are informative: stocks whose new 20-day highs co-occur with breadth extre | tried 3, accepted 0, best |IC| 0.0103
      notes: Up-breadth breakout frequency gap is strong raw (0.041, 0.045, 0.023) but redundant; breadth-extreme breakout correlation flips; down-breadth hold is weak. Breadth-conditioned breakouts are spanned by BREAKOUT_FREQ_GAP230.
  N269 (crossover, parent N29, round 27): Long-horizon strength is most persistent when it is continuous across months: the share of rolling 60-day windows over t | tried 3, accepted 0, best |IC| 0.0220
      notes: Quarter-continuity share of VWAP is strong in 2020 but redundant or flips with the year-position combo; continuity minus jump is one-signed raw but residual flips. Long-horizon continuity is saturated.
  N270 (crossover, parent N59, round 27): Session-earned (VWAP-based) relative gains are most informative on lopsided-breadth days: stocks whose VWAP-to-VWAP rela | tried 3, accepted 0, best |IC| 0.0144
      notes: VWAP-based relative convexity to breadth extremes and abs index move are one-signed but just under the 0.015 bar (0.014, 0.013); the extreme-breadth VWAP relative sum flips residual. The close-based convexity remains the better form.
  N271 (explore, parent R, round 28): Serial dependence of idiosyncratic returns: stocks whose relative returns habitually continue (positive autocorrelation, | tried 3, accepted 0, best |IC| 0.0076
      notes: Relative-return autocorrelation gap is weak (0.008); variance ratio and weekly rank persistence flip. Serial dependence of idiosyncratic returns is absent in CSI 300; close.
  N272 (explore, parent R, round 28): Precise calendar anniversaries: the index-relative return a stock earned in the trading days that correspond exactly to  | tried 3, accepted 0, best |IC| 0.0135
      notes: Exact-anniversary 40-day relative sum is strong raw (0.022, 0.060, 0.014) with good long bp, but its residual flips in 2021 against the SEASONAL family; 10-day form weak, extreme-breadth form redundant. Anniversaries are spanned by SEASONAL_UPBREADTH_REL; close.
  N273 (explore, parent R, round 28): Attention allocation under market stress: stocks whose trading surges mainly when the market is moving (passive, macro-d | tried 3, accepted 0, best |IC| 0.0144
      notes: Value-surge vs abs index gap is one-signed but weak (0.014); quiet-market value share flips in 2019; the breadth version is a structural copy of VRATIO10. Attention under stress adds nothing; close.
  N274 (explore, parent R, round 28): Event follow-through: how a stock behaves on the day after a large idiosyncratic move (continuation versus reversal) is  | tried 3, accepted 0, best |IC| 0.0056
      notes: Next-day follow-through after big relative moves flips sign in every form. Event follow-through is noise at this horizon; close.
  N275 (mutate, parent N65, round 28): Instead of how continuously relative gains are earned, how extreme a stock's daily cross-sectional position is: stocks t | tried 3, accepted 0, best |IC| 0.0103
      notes: Rank extremity gap is strong raw (-0.048, -0.023, -0.012) with positive long bp but its residual flips in 2020; rank std and value-surge rank gap flip in 2021. Extremity is spanned by volatility features.
  N276 (mutate, parent N59, round 28): Instead of where in the session momentum was earned, on which days it was earned by volume: relative gains on below-medi | tried 3, accepted 0, best |IC| 0.0082
      notes: Quiet-day relative momentum is strong raw (0.023, 0.045, 0.010) but fully redundant vs idiosyncratic-momentum factors; quiet-minus-loud is weak; quiet-day index gap residual flips. Close.
  N277 (mutate, parent N29, round 28): Instead of price position against the 52-week high, position against holders' cost basis: the value-weighted average pur | tried 3, accepted 0, best |IC| 0.0256
      notes: Capital-gains overhang, cost-basis shift and CGO minus heat are strong in 2020 (0.05-0.06) but flip in 2021. Cost-basis position shares the 2021 break of long-horizon strength; close.
  N278 (crossover, parent N65, round 28): Breakouts are most informative when they come against the tape or without attention: 20-day highs set on index down days | tried 3, accepted 0, best |IC| 0.0282
      notes: Down-index breakout gap is redundant (residual flips); quiet breakouts and breakout follow-through are strong 2019-20 but flip in 2021. Conditioning breakouts on tape or attention does not help.
  N279 (crossover, parent N59, round 28): Convexity to lopsided markets has a direction: relative returns that rise on euphoric-breadth days differ from those tha | tried 3, accepted 0, best |IC| 0.0074
      notes: Directional (up-only or down-only) breadth convexity flips or is weak; the VWAP-open breadth version is one-signed raw but redundant. Only the absolute-extreme convexity form works; close.
  N280 (crossover, parent N95, round 28): Breakouts of the relative-strength line rather than the price, and price breakouts that happen in calm regimes, are long | tried 3, accepted 0, best |IC| 0.0283
      notes: Relative-strength-line breakout gap is one-signed raw (0.037, 0.025, 0.009) but redundant; calm breakouts flip in 2021; breakout share minus relative vol is short-only. Breakout variants remain saturated.
  N281 (explore, parent R, round 29): Close location within the daily range as a long-horizon habit: stocks that habitually close in the upper half of their r | tried 3, accepted 0, best |IC| 0.0212
      notes: Close-location habits are one-signed but weak (0.012); the raw 250-day close location flips in 2021. Close location is spanned by Alpha158 candle/RSV features; close.
  N282 (explore, parent R, round 29): Bar-structure trend quality: the frequency of higher lows (and higher highs with higher lows) over a year marks an order | tried 3, accepted 0, best |IC| 0.0166
      notes: Higher-low frequency gap is one-signed raw (0.024, 0.010, 0.016) but short-only; uptrend-bar gap was a repeat; low/high persistence asymmetry is noise. Bar-structure trend quality adds nothing; close.
  N283 (explore, parent R, round 29): Market co-movement level and change: stocks decoupling from the index (falling correlation, low beta) carry stock-specif | tried 3, accepted 0, best |IC| 0.0173
      notes: Index correlation gap is consistently positive but weak (0.012); beta and market correlation levels flip in 2021. Co-movement level carries no stable long signal; close.
  N284 (explore, parent R, round 29): Crash-tail behaviour: how often and how deep a stock dips intraday (low versus prior close or open) over a year measures | tried 3, accepted 0, best |IC| 0.0106
      notes: Crash-day frequency gap is weak (0.011); relative tail asymmetry and worst intraday dip flip. Crash-tail behaviour is unstable; close.
  N285 (mutate, parent N65, round 29): Instead of how continuously relative gains are earned, the asymmetry of intraday excursions from the open: stocks whose  | tried 3, accepted 0, best |IC| 0.0166
      notes: Excursion asymmetry gap flips in 2021; open-at-low flips; the high-vs-low excursion rank balance is one-signed (0.012, 0.018, 0.014) just under the bar. Only the rank-balance form is worth a single refinement.
  N286 (mutate, parent N59, round 29): Instead of where in the session momentum was earned, whether it was earned on news days: relative gains on large-overnig | tried 3, accepted 0, best |IC| 0.0076
      notes: Gap-day relative momentum was too deep (depth 9) and never tested; gap-day intraday follow-through is weak (0.008). News-day split is untested rather than refuted, but low priority.
  N287 (mutate, parent N29, round 29): Instead of long-horizon price strength, long-horizon growth of trading interest: stocks whose traded value is trending u | tried 3, accepted 0, best |IC| 0.0038
      notes: Value trend, value-rank slope and value-rank gap all flip (positive only in 2020). Long-horizon growth of trading interest hits the 2021 break; close.
  N288 (crossover, parent N95, round 29): Breakouts that occur on extreme market days or with big index moves are flow-driven and fade, while breakouts on ordinar | tried 3, accepted 0, best |IC| 0.0151
      notes: Big-index breakout correlation and squared-breadth breakout gaps flip; extreme-breadth breakout gap is strong raw (0.039, 0.043, 0.022) but redundant. Breadth-conditioned breakouts are spanned; close.
  N289 (crossover, parent N95, round 29): Continuous long-horizon strength is visible as the absence of breakdowns as well as the presence of breakouts: stocks th | tried 3, accepted 0, best |IC| 0.0048
      notes: New-low, break-balance and 60-day-high frequency gaps are strong raw but all redundant against BREAKOUT_FREQ_GAP230 and Alpha158. Breakout/breakdown frequency is saturated; stop.
  N290 (crossover, parent N29, round 29): Breakouts are most durable when they happen near the stock's half-year high, and long-run breakout habits are most relia | tried 3, accepted 0, best |IC| 0.0300
      notes: Near-high breakout gap and relative momentum plus breakout gap are redundant; breakout share minus jump is short-only. Long-horizon strength crossed with breakouts is saturated.
  N291 (explore, parent R, round 30): Listing seasoning: recently listed index members carry IPO-overhang, lock-up expiries and speculative valuation, while s | tried 3, accepted 0, best |IC| 0.0072
  N292 (explore, parent R, round 30): Price-limit history: stocks that repeatedly closed limit-up or limit-down attract retail speculation and later mean-reve | tried 3, accepted 0, best |IC| 0.0068
  N293 (explore, parent R, round 30): Long-horizon price-volume coupling: whether a stock's trading value rises on its up days or on its large moves over a fu | tried 3, accepted 0, best |IC| 0.0100
  N294 (explore, parent R, round 30): Intraday noise versus daily trend: the ratio of average intraday range to close-to-close volatility measures how much pr | tried 3, accepted 0, best |IC| 0.0244
  N295 (mutate, parent N65, round 30): Instead of how continuously relative gains were earned, where volume traded inside the daily range: a VWAP habitually in | tried 3, accepted 0, best |IC| 0.0136
  N296 (mutate, parent N59, round 30): Instead of where in the session momentum was earned, the asymmetry of idiosyncratic risk: stocks whose relative-return v | tried 3, accepted 0, best |IC| 0.0040
  N297 (mutate, parent N29, round 30): Instead of long-horizon price strength, the level and stability of liquidity: absolute traded value (a size and liquidit | tried 3, accepted 0, best |IC| 0.0184
  N298 (crossover, parent N65, round 30): Continuous relative gains measured on the volume-weighted price: a year-long habit of VWAP-to-VWAP gains beating the mar | tried 3, accepted 0, best |IC| 0.0227
  N299 (crossover, parent N29, round 30): Long-horizon relative strength earned on extreme-breadth days, and year-high proximity combined with convexity to lopsid | tried 3, accepted 1, best |IC| 0.0079
  N300 (crossover, parent N65, round 30): Continuous strength is visible as a year-long habit of standing in the upper half of the cross-section while also tradin | tried 3, accepted 0, best |IC| 0.0000

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((close / open) - 1)
  ((high - low) + 1e-12)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (close / ts_max(high, 250))
  (close >= ts_max(close, 20))
  (log(close) - log(open))
  (open / delay(close, 1))
  (vwap / delay(vwap, 1))
  abs((mkt_breadth - 0.5))
  abs((returns - mkt_ret))
  log((volume + 1))
  ts_sum((returns - index_ret), 20)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 900 candidates: unstable 492, redundant 166, weak 124, short_only 48, accepted 26, unoriginal 17, invalid 12, empty 7, too_complex 6, repeat 2 ==

== Previous round (30) ==
  [N291] LISTING_SEASONING = log((age + 1))  -> weak (mean |Rank IC| 0.0072 < 0.015); Rank IC [0.0085, 0.0024, 0.0108]
  [N291] SEASONED_LOWVOL = (rank(log((age + 1))) - rank(ts_std(returns, 250)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0052, -0.0084, 0.0251]
  [N291] YOUNG_REL_STRENGTH = ((age > 750) * rank(delay(ts_sum((returns - index_ret), 120), 20)))  -> redundant (residual IC [0.0008, 0.0087, -0.0015] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0177, 0.0565, 0.0078]; long bp [15.66, 63.93, 7.91]; turnover 0.012
  [N292] LIMITUP_FREQ_GAP = (ts_mean(limit_up, 250) - ts_mean(limit_up, 20))  -> weak (mean |Rank IC| 0.0066 < 0.015); Rank IC [0.018, 0.0007, 0.0011]
  [N292] NEG_LIMITDOWN250 = -(ts_sum(limit_down, 250))  -> weak (mean |Rank IC| 0.0030 < 0.015); Rank IC [0.0014, 0.0004, 0.0073]
  [N292] LIMIT_BALANCE_DELAYED = delay(ts_sum((limit_up - limit_down), 230), 20)  -> weak (mean |Rank IC| 0.0068 < 0.015); Rank IC [-0.0085, -0.0046, -0.0073]
  [N293] RET_VALUE_CORR250 = ts_corr(returns, log((dollar_volume + 1)), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0004, -0.0159, -0.0146]
  [N293] PV_CORR_GAP250_60 = (ts_corr(close, volume, 250) - ts_corr(close, volume, 60))  -> redundant (residual IC [0.0027, -0.0019, 0.0064] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0267, 0.0153, 0.0169]; long bp [11.98, 23.0, 8.78]; turnover 0.006
  [N293] ABSRET_VALUE_SURGE_CORR250 = ts_corr(abs(returns), (dollar_volume / ts_mean(dollar_volume, 20)), 250)  -> invalid (look-back 270 > 252 days)
  [N294] RANGE_TO_TREND_VOL250 = (ts_mean(((high / low) - 1), 250) / (ts_std(returns, 250) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.008, 0.0465, -0.0077]
  [N294] NOISE_RATIO_GAP = ((ts_mean(((high / low) - 1), 250) / (ts_std(returns, 250) + 1e-12)) - (ts_mean(((high / low) - 1), 20) / (ts_std(returns, 20) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0087, 0.0152, -0.0107]
  [N294] PATH_EFFICIENCY240 = ((close - delay(close, 240)) / (ts_sum(abs(delta(close, 1)), 240) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0256, 0.0639, -0.0162]
  [N295] VWAP_MID_RANK_GAP = (ts_mean(rank((vwap / (high + low))), 250) - ts_mean(rank((vwap / (high + low))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0156, -0.0034, -0.001]
  [N295] VWAP_UPPER_FREQ250 = ts_mean(((2 * vwap) > (high + low)), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0043, 0.0527, -0.0075]
  [N295] VWAP_LOC_MEAN120 = ts_mean(((vwap - low) / ((high - low) + (0.001 * close))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0075, 0.0552, -0.017]
  [N296] REL_DOWNSIDE_SHARE250 = (ts_std(min((returns - index_ret), 0), 250) / (ts_std((returns - index_ret), 250) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0151, -0.0165, 0.009]
  [N296] DOWN_UP_SEMIVOL_GAP250 = (ts_std(min(returns, 0), 250) - ts_std(max(returns, 0), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0187, -0.015, 0.0216]
  [N296] REL_DOWNSIDE_SHARE_GAP = ((ts_std(min((returns - index_ret), 0), 250) / (ts_std((returns - index_ret), 250) + 1e-12)) - (ts_std(min((returns - index_ret), 0), 60) / (ts_std((returns - index_ret), 60) + 1e-12)))  -> redundant (residual IC [-0.0146, 0.0053, 0.0066] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0219, -0.0062, -0.0243]; long bp [0.69, -1.34, 13.31]; turnover 0.024
  [N297] LIQ_LEVEL250 = log((ts_mean(dollar_volume, 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0348, 0.0278, -0.016]
  [N297] REL_MOM_LESS_CROWDED = (rank(delay(ts_sum((returns - index_ret), 120), 20)) - rank(ts_mean(dollar_volume, 250)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0124, 0.0253, 0.0182]
  [N297] LIQ_RANK_STABILITY250 = -(ts_std(rank(dollar_volume), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0305, 0.0333, -0.0085]
  [N298] VWAP_BEAT_FREQ_GAP = (ts_mean((((vwap / delay(vwap, 1)) - 1) > index_ret), 230) - ts_mean((((vwap / delay(vwap, 1)) - 1) > index_ret), 20))  -> redundant (residual IC [0.0037, -0.0024, -0.0004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0375, 0.0079, 0.0115]; long bp [4.99, -1.94, 6.18]; turnover 0.052
  [N298] BEAT_AND_VWAP_UP_GAP = (ts_mean(((returns > mkt_ret) * (vwap > delay(vwap, 1))), 230) - ts_mean(((returns > mkt_ret) * (vwap > delay(vwap, 1))), 20))  -> short_only (top-quintile excess {'y2019': 11.1, 'y2020': -17.35, 'y2021': 4.41} bp/day: no long-side signal); Rank IC [0.0481, 0.0079, 0.012]; long bp [11.1, -17.35, 4.41]; turnover 0.052
  [N298] CONT_MINUS_VWAP_JUMP = (rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(ts_max((vwap / delay(vwap, 1)), 60)))  -> redundant (residual IC [-0.0082, -0.0049, -0.0068] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0291, 0.0528, 0.0253]; long bp [-10.0, 9.99, 0.12]; turnover 0.014
  [N299] PANIC_DAY_REL_YEAR = delay(ts_sum(where((mkt_breadth < 0.3), (returns - mkt_ret), 0), 230), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0167, 0.024, 0.0099]
  [N299] YEAR_POS_PLUS_CONVEXITY = (rank((close / ts_max(close, 250))) + rank(ts_corr((returns - mkt_ret), abs((mkt_breadth - 0.5)), 250)))  -> redundant (residual IC [0.012, -0.0039, 0.0094] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0215, 0.0202, 0.0095]; long bp [3.47, 19.13, 8.59]; turnover 0.007
  [N299] EXT_DAY_BEAT_SHARE_GAP = (ts_mean(where((abs((mkt_breadth - 0.5)) > 0.25), (returns > mkt_ret), 0.5), 250) - ts_mean(where((abs((mkt_breadth - 0.5)) > 0.25), (returns > mkt_ret), 0.5), 60))  -> accepted; Rank IC [0.0276, 0.0299, 0.0363]; long bp [5.02, 26.81, 25.35]; turnover 0.022; residual IC [0.0046, 0.0122, 0.0068]
  [N300] RANK_TREND_SHARE_GAP = (ts_mean(((rank(returns) > 0.5) * (close > ts_mean(close, 60))), 250) - ts_mean(((rank(returns) > 0.5) * (close > ts_mean(close, 60))), 20))  -> invalid (look-back 310 > 252 days)
  [N300] UPPER_YEAR_RANGE_SHARE_GAP = (ts_mean((close > ((ts_max(close, 120) + ts_min(close, 120)) / 2)), 230) - ts_mean((close > ((ts_max(close, 120) + ts_min(close, 120)) / 2)), 20))  -> invalid (look-back 350 > 252 days)
  [N300] WEEKLY_RANK_PERSIST_GAP = (ts_mean(rank(ts_sum(returns, 5)), 250) - ts_mean(rank(ts_sum(returns, 5)), 20))  -> invalid (look-back 255 > 252 days)

== Your task (round 31) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N95 x N130: [Instead of how often a stock beats the market day by day, how often it breaks out above it] x [Long-horizon strength is most persistent when it is continuous: the share of the year in w]
   - 1 x crossover N59 x N95: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Instead of how often a stock beats the market day by day, how often it breaks out above it]
   - 1 x crossover N59 x N222: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Behaviour on extreme-breadth days: stocks whose relative returns improve when the market i]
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
