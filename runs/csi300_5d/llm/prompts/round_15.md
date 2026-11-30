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

== Library: 40 factors in 27 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N101 (explore, parent R, round 11): Year-scale co-movement with the benchmark (beta, synchronicity, downside versus upside correlation) is priced: low-beta, | tried 3, accepted 0, best |IC| 0.0174
      notes: Index beta and downside-correlation gap flip sign (beta 0.044, 0.021, -0.014); idiosyncratic share is short-only (2020 long bp -19). Year-scale co-movement with the benchmark is a regime bet; close the branch.
  N102 (explore, parent R, round 11): Price impact per unit of traded value (Amihud illiquidity) at the one-year scale, and its recent change, carry a liquidi | tried 3, accepted 0, best |IC| 0.0289
      notes: Amihud level is negative in 2019-2020 but fully redundant (residual flips); its 20/250 gap is short-only and down/up impact asymmetry flips. Price impact is already spanned by volume and volatility features; close the branch.
  N103 (explore, parent R, round 11): The year-scale elasticity of price moves to abnormal trading activity shows market depth: in stocks where heavy volume d | tried 3, accepted 0, best |IC| 0.0200
      notes: Volume elasticity of absolute and signed returns flips across years and the 190/20 gap is weak (0.010). Return-volume elasticity at daily scale adds nothing; close the branch.
  N104 (explore, parent R, round 11): Listing seasoning and a history of price-limit events reveal how speculative a stock's holder base is: young stocks with | tried 3, accepted 0, best |IC| 0.0136
      notes: Age, net limit events and seasoned-no-limit keep stable signs (seasoned-no-limit positive every year) but all sit below the 0.015 strength bar (0.007-0.014). Holder-base speculation is consistent but too weak alone.
  N105 (mutate, parent N65, round 11): Instead of how often a stock's returns beat the market, how often volume confirms its direction: a year of up days on ri | tried 3, accepted 0, best |IC| 0.0174
      notes: Accumulation/distribution frequency is short-only (2020 long bp -18), the gap version was too complex and up-value share flips. Volume-confirmed direction is not a long-side signal; close the branch.
  N106 (mutate, parent N59, round 11): Instead of where in the session gains were earned, how a stock's relative return responds to the size of market moves (c | tried 3, accepted 0, best |IC| 0.0152
      notes: All three coskewness forms are positive in 2019 and 2021 but negative in 2020 (0.037, -0.021, 0.030). Response to market-move size is a 2020 regime effect; close the branch.
  N107 (mutate, parent N29, round 11): Instead of long-horizon price strength, opening dominance in the session: stocks that frequently open at the day's low ( | tried 3, accepted 0, best |IC| 0.0184
      notes: Open-at-low/high frequencies flip (2021 sign change) with |IC| <= 0.04. Opening dominance in the session carries no stable premium; close the branch.
  N108 (crossover, parent N65, round 11): Continuous out-performance combined with long-horizon strength, measured robustly: the median and lower-quartile market- | tried 3, accepted 0, best |IC| 0.0045
      notes: Relative median gap 250/20 is strong and same-signed (0.053, 0.048, 0.013) with good long bp but redundant against INDEX_BEAT_FREQ250; lower quartile flips; adding year position is a structural copy. Robust beat measures are already in the library.
  N109 (crossover, parent N59, round 11): Out-performance earned in volume-weighted prices on ordinary-volume days, measured as a long-minus-short frequency, show | tried 3, accepted 0, best |IC| 0.0406
      notes: Quiet VWAP-up frequency is weak (0.014), quiet VWAP relative drift gap is redundant, and VWAP momentum minus value peak flips in 2021. Quiet-day VWAP filters do not add to beat frequency.
  N110 (crossover, parent N29, round 11): Long-horizon strength expressed as a frequency of new highs (breakouts) is most persistent when breakouts happen on ordi | tried 3, accepted 0, best |IC| 0.0197
      notes: 60-day new-high frequency gap is same-signed (0.037, 0.044, 0.024) with positive long bp but redundant against BREAKOUT_FREQ_GAP230; quiet-breakout filtering flips in 2021. Breakout frequency is captured; new ingredients must be non-volume.
  N111 (explore, parent R, round 12): The split of a stock's returns into overnight and intraday parts over a year (tug of war between overnight retail/news f | tried 3, accepted 0, best |IC| 0.0139
      notes: Overnight/intraday split: the 230/20 overnight gap keeps one raw sign (0.014, 0.010, 0.022) but its residual flips in 2019; overnight-up frequency is weak (0.014) and intraday-minus-overnight is a copy of ROC0. Overnight split is spanned by the candle features; close the branch.
  N112 (explore, parent R, round 12): How often a stock lands in the cross-sectional tails of the daily return distribution (top or bottom decile of the pool, | tried 3, accepted 0, best |IC| 0.0187
      notes: Return-tail frequency: bottom-decile frequency gap is negative every year (-0.044, -0.019, -0.021) but redundant with negative 2020 long bp; top-decile gap was empty and middle-pack frequency flips in 2021. Tail-landing frequency is a volatility proxy.
  N113 (explore, parent R, round 12): Serial dependence of returns at daily and weekly scales over a year (variance ratio, autocorrelation of market-relative  | tried 3, accepted 0, best |IC| 0.0098
      notes: Serial dependence (variance ratio, lag-1 autocorrelation, weekly relative autocorrelation) is weak (<= 0.0095) or flips. Return autocorrelation at daily/weekly scale is not priced in CSI 300; close the branch.
  N114 (explore, parent R, round 12): Price stickiness (frequency of near-zero daily moves, or days that track the index closely) over a year marks neglected, | tried 3, accepted 0, best |IC| 0.0063
      notes: Price stickiness (near-zero move frequency, index-tracking frequency, and its gap) flips sign in 2021 in all three forms. Neglect measured by stickiness is a regime bet; close the branch.
  N115 (mutate, parent N65, round 12): Instead of how continuously relative gains were earned, how often the price consolidates: frequent inside days and narro | tried 3, accepted 0, best |IC| 0.0139
      notes: Consolidation patterns (inside days, NR7, bullish outside days) all flip across years with |IC| <= 0.027. Candlestick consolidation frequency adds nothing; close the branch.
  N116 (mutate, parent N59, round 12): Instead of where in the session momentum was earned, how weekly volume changes interact with weekly returns over a year: | tried 3, accepted 0, best |IC| 0.0185
      notes: Weekly volume-return interaction flips (corr, lead) or is short-only (relative value response, 2021 long bp -14). Weekly price-volume coupling is not a long-side signal; close the branch.
  N117 (mutate, parent N29, round 12): Instead of the level of long-horizon strength, its path efficiency: the net relative move divided by the total distance  | tried 3, accepted 0, best |IC| 0.0244
      notes: Path efficiency of price and relative moves is strong in 2020 (0.05-0.064) but negative in 2021 for all three, including the skip-month version. Efficiency is another momentum proxy sharing the 2021 break.
  N118 (crossover, parent N65, round 12): Breakouts are most informative when they are also market-relative wins, and the relative-strength line itself breaking t | tried 3, accepted 1, best |IC| 0.0154
      notes: BEAT_BREAKOUT_FREQ_GAP was accepted (residual 0.007, 0.011, 0.004); relative-line highs and the beat share of breakouts flip in 2021. Again only the plain 230/20 long-minus-short frequency template survives.
  N119 (crossover, parent N95, round 12): Habitual upside breakouts are most persistent when the stock's recent history has no traded-value shock and when breakou | tried 3, accepted 0, best |IC| 0.0184
      notes: Rank combinations of breakout gap with value-peak or spike penalties are structural copies of BREAKOUT_FREQ_GAP230; calm-range breakouts flip in 2021. Filtering breakouts by range or volume does not add.
  N120 (crossover, parent N59, round 12): Breakouts that hold through the session (close above VWAP, low above the prior high, or VWAP above the prior high) refle | tried 3, accepted 0, best |IC| 0.0324
      notes: Holding breakouts (close>VWAP, gap-hold) flip in 2021 by a hair; VWAP-above-prior-high gap keeps its sign but residual flips in 2020. Breakout-quality variants are saturated; new gap-template ingredients must be outside breakouts.
  N121 (explore, parent R, round 13): Annual seasonality extends beyond plain relative return sums: how often a stock beat the benchmark, and how strongly it  | tried 3, accepted 0, best |IC| 0.0124
      notes: Seasonal beat frequency is weak (0.012) and seasonal close strength flips in 2021; the aligned 10-day seasonal relative sum has strong raw IC but its residual flips in 2019 against SEASONAL_REL_RET20. Seasonality is captured by the two library factors; close the branch.
  N122 (explore, parent R, round 13): A habit of strong closes (finishing in the upper half or at the top of the day's range) over a year, relative to the las | tried 3, accepted 0, best |IC| 0.0121
      notes: Strong-close habits (upper-half close, close at high, upper-shadow frequency) are weak (<=0.012) or flip. Close location within the range carries no stable year-scale premium; close the branch.
  N123 (explore, parent R, round 13): A year free of large idiosyncratic crashes and price-limit events, especially in seasoned stocks, marks a stable holder  | tried 3, accepted 0, best |IC| 0.0128
      notes: Idiosyncratic crash frequency gap keeps a positive sign every year with positive long bp but is redundant (residual 2019 near 0); seasoned-no-crash flips and seasoned-limit-free is weak (0.013). Crash avoidance is spanned by volatility features.
  N124 (explore, parent R, round 13): The stability of a stock's daily cross-sectional return rank over a year (consistent mid-to-high placement versus errati | tried 3, accepted 0, best |IC| 0.0171
      notes: Cross-sectional rank stability flips in 2021; rank information-ratio gap is strong (0.048) but residual flips in 2020; rank-return/value correlation is short-only. Rank-based return habits are copies of beat frequency.
  N125 (mutate, parent N65, round 13): Instead of how often daily returns beat the market, how much of the year the price spends in the upper zone of its own r | tried 3, accepted 0, best |IC| 0.0227
      notes: Upper-zone and above-month-mean frequency gaps are strong in 2019 but redundant with negative 2021 long bp; weekly beat frequency gap is short-only. Price-zone habits are momentum proxies already spanned.
  N126 (mutate, parent N59, round 13): Instead of VWAP versus close within the day, whether gains came on heavy-volume or light-volume days across months, and  | tried 3, accepted 0, best |IC| 0.0299
      notes: Volume-weighted return tilt is consistently negative but short-only (2020 long bp -12); range-adjusted relative gap is redundant and DV-weighted drift flips. Heavy-volume-day gains are not a long-side signal.
  N127 (mutate, parent N29, round 13): Instead of the level of long-horizon strength, drawdown resilience: how deep the stock's worst monthly setback was over  | tried 3, accepted 0, best |IC| 0.0057
      notes: Drawdown resilience (worst monthly drawdown, worst relative month) flips; drawdown frequency gap is negative every year but fully redundant. Drawdown depth is a volatility/reversal proxy; close the branch.
  N128 (crossover, parent N65, round 13): The long-minus-short beat frequency works best when the beats are meaningful: large margin beats, rising outright on ind | tried 3, accepted 0, best |IC| 0.0200
      notes: Large-margin beat and beat-streak gaps are strong raw (0.040, 0.043 in 2019) but residuals flip; down-day rise frequency is short-only. Qualifying the beats does not add beyond INDEX_BEAT_FREQ250.
  N129 (crossover, parent N59, round 13): Breakouts that are confirmed by volume-weighted prices or followed through over the next week mark durable demand; their | tried 3, accepted 0, best |IC| 0.0009
      notes: VWAP breakouts are a redundant copy of BREAKOUT_FREQ_GAP230 and two follow-through forms exceeded the 252-day look-back. Breakout confirmation variants are saturated; keep total look-back under 252.
  N130 (crossover, parent N65, round 13): Long-horizon strength is most persistent when it is continuous: the share of the year in which the stock's monthly relat | tried 3, accepted 1, best |IC| 0.0243
      notes: REL_MONTH_POS_FREQ_GAP accepted (residual 0.012, 0.008, 0.005, very low turnover); quarter rank habit gap is redundant and beat habit minus recent position flips. The 230/20 frequency gap works best on a smoothed (monthly) relative-strength ingredient.
  N131 (explore, parent R, round 14): Shifts in a stock's share of market attention, measured as its cross-sectional traded-value rank over a year versus the  | tried 3, accepted 0, best |IC| 0.0199
  N132 (explore, parent R, round 14): A stock's volatility placement relative to the pool is persistent; when its cross-sectional range rank moves temporarily | tried 3, accepted 0, best |IC| 0.0156
  N133 (explore, parent R, round 14): Year-scale coupling between price level and traded value distinguishes trend-following participation (value rises with p | tried 3, accepted 0, best |IC| 0.0213
  N134 (explore, parent R, round 14): Lottery preference: stocks with positively skewed, upside-heavy idiosyncratic return distributions over a year are overp | tried 3, accepted 0, best |IC| 0.0223
  N135 (mutate, parent N65, round 14): Instead of continuity of relative price gains, continuity of participation: a stock whose traded value is steady day to  | tried 3, accepted 0, best |IC| 0.0333
  N136 (mutate, parent N59, round 14): Instead of the close relative to VWAP, where in the day's price range the volume traded: when the volume-weighted price  | tried 3, accepted 0, best |IC| 0.0051
  N137 (mutate, parent N29, round 14): Instead of the level of a stock's own long-horizon strength, its relation to market breadth: stocks that outperform when | tried 3, accepted 0, best |IC| 0.0128
  N138 (crossover, parent N59, round 14): Intermediate momentum measured in volume-weighted prices persists when it was built without traded-value shocks: steady  | tried 3, accepted 0, best |IC| 0.0395
  N139 (crossover, parent N65, round 14): Long-horizon strength is most persistent when it is continuous at the monthly scale: a high share of positive monthly re | tried 3, accepted 0, best |IC| 0.0355
  N140 (crossover, parent N65, round 14): Habitual new highs are most informative when they are reached by creeping, continuous gains rather than jumps: a stock t | tried 3, accepted 0, best |IC| 0.0204

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((close / open) - 1)
  ((high - low) + 1e-12)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (2 * ts_mean(volume, 120))
  (close / ts_max(high, 250))
  (close > delay(ts_max(close, 20), 1))
  (open / delay(close, 1))
  (volume > (2 * ts_mean(volume, 120)))
  abs((returns - mkt_ret))
  delay(ts_max(close, 20), 1)
  log((high / low))
  log((volume + 1))
  ts_sum((returns - mkt_ret), 20)

== Ledger: 420 candidates: unstable 254, redundant 61, weak 45, short_only 22, accepted 20, unoriginal 11, invalid 4, too_complex 2, empty 1 ==

== Previous round (14) ==
  [N131] DV_RANK_GAP230 = (ts_mean(rank(dollar_volume), 230) - ts_mean(rank(dollar_volume), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0207, -0.0024, 0.0222]
  [N131] DV_RANK_INSTABILITY120 = ts_std(rank(dollar_volume), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0239, -0.0383, 0.0025]
  [N131] LIQ_RANK_MINUS_RANGE230 = (rank(ts_mean(rank(dollar_volume), 230)) - rank(ts_mean(((high - low) / close), 230)))  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC [0.0142, 0.0081, 0.0162]
  [N132] RANGE_RANK_GAP230 = (ts_mean(rank(((high - low) / close)), 230) - ts_mean(rank(((high - low) / close)), 20))  -> short_only (top-quintile excess {'y2019': -0.98, 'y2020': -20.98, 'y2021': -6.47} bp/day: no long-side signal); Rank IC [0.0232, 0.0114, 0.0121]; long bp [-0.98, -20.98, -6.47]; turnover 0.009
  [N132] CALM_DAY_FREQ_GAP = (ts_mean((rank(((high - low) / close)) < 0.3), 230) - ts_mean((rank(((high - low) / close)) < 0.3), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0333, -0.0066, 0.0025]
  [N132] VOL_RANK_SLOPE120 = ts_slope(rank(ts_std(returns, 20)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0051, 0.001, -0.0041]
  [N133] PV_LEVEL_CORR250 = ts_corr(close, log((dollar_volume + 1)), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0014, -0.0044, 0.0185]
  [N133] PV_CORR_GAP250_20 = (ts_corr(close, volume, 250) - ts_corr(close, volume, 20))  -> redundant (residual IC [0.0066, -0.0013, 0.0098] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0333, 0.0128, 0.0158]; long bp [21.83, 2.03, 2.39]; turnover 0.038
  [N133] RET_VALUE_CHANGE_CORR250 = ts_corr(returns, delta(log((dollar_volume + 1)), 1), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0254, -0.0468, 0.0082]
  [N134] IDIO_SKEW250 = ts_skew((returns - mkt_ret), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0345, -0.0352, 0.0029]
  [N134] IDIO_SEMIVOL_RATIO250 = (ts_std(min((returns - mkt_ret), 0), 250) / (ts_std(max((returns - mkt_ret), 0), 250) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0294, -0.0016, 0.0077]
  [N134] WEEKLY_SKEW245 = ts_skew(pct_change(close, 5), 245)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0, -0.024, -0.0106]
  [N135] STEADY_VALUE_FREQ_GAP = (ts_mean((dollar_volume > ts_median(dollar_volume, 20)), 230) - ts_mean((dollar_volume > ts_median(dollar_volume, 20)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0394, 0.0288, -0.0067]
  [N135] VALUE_CV250 = (ts_std(dollar_volume, 250) / (ts_mean(dollar_volume, 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0564, -0.0602, 0.0167]
  [N135] QUIET_DAY_FREQ_GAP = (ts_mean((volume < (0.7 * ts_mean(volume, 20))), 230) - ts_mean((volume < (0.7 * ts_mean(volume, 20))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0124, 0.0004, 0.0284]
  [N136] VWAP_RANGE_POS_GAP = (ts_mean(((vwap - low) / ((high - low) + (0.001 * close))), 230) - ts_mean(((vwap - low) / ((high - low) + (0.001 * close))), 20))  -> weak (mean |Rank IC| 0.0051 < 0.015); Rank IC [0.0116, 0.0027, 0.0009]
  [N136] VWAP_ABOVE_MID_FREQ_GAP = (ts_mean((vwap > ((high + low) / 2)), 230) - ts_mean((vwap > ((high + low) / 2)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0115, -0.0016, -0.0002]
  [N136] VWAP_MID_TILT120 = ts_mean(((vwap - ((high + low) / 2)) / close), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0241, 0.0262, -0.0059]
  [N137] BREADTH_REL_COV250 = ts_cov((returns - mkt_ret), mkt_breadth, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0347, 0.0057, -0.0064]
  [N137] NARROW_MINUS_BROAD_REL250 = (ts_mean(where((mkt_breadth < 0.4), (returns - mkt_ret), 0), 250) - ts_mean(where((mkt_breadth > 0.6), (returns - mkt_ret), 0), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0368, -0.0025, 0.0062]
  [N137] BREADTH_RET_CORR120 = ts_corr(returns, mkt_breadth, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0265, -0.0101, 0.0219]
  [N138] VWAP_MOM_NO_SPIKE = (rank(((delay(vwap, 20) / delay(vwap, 200)) - 1)) - rank(ts_sum((volume > (2 * ts_mean(volume, 120))), 120)))  -> redundant (residual IC [-0.008, 0.0023, -0.0057] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0391, 0.0604, 0.007]; long bp [10.83, 47.29, -4.55]; turnover 0.005
  [N138] QUIET_DAY_REL_DRIFT150 = delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0231, 0.059, -0.001]
  [N138] VWAP_MOM_VALUE_STABLE = (rank(((delay(vwap, 20) / delay(vwap, 220)) - 1)) - rank((ts_std(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0499, 0.0735, -0.0048]
  [N139] REL_MONTH_POS_X_NEAR_HIGH = (rank(ts_mean((ts_sum((returns - mkt_ret), 20) > 0), 230)) - rank((ts_max(close, 230) / close)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0175, 0.0629, -0.0152]
  [N139] MEDIAN_MONTH_REL230 = ts_median(ts_sum((returns - mkt_ret), 20), 230)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0365, 0.0732, -0.0032]
  [N139] REL_MONTH_POS_MINUS_MAXDAY = (rank(ts_mean((ts_sum((returns - mkt_ret), 20) > 0), 230)) - rank(ts_max((returns - mkt_ret), 120)))  -> redundant (residual IC [-0.0037, -0.0011, -0.0134] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0324, 0.0624, 0.007]; long bp [-8.88, 26.09, -13.57]; turnover 0.006
  [N140] CREEP_HIGH_FREQ_GAP = (ts_mean(((close >= ts_max(close, 20)) * (returns < 0.03)), 230) - ts_mean(((close >= ts_max(close, 20)) * (returns < 0.03)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0356, 0.0335, -0.0078]
  [N140] RISING_CEILING_FREQ_GAP = (ts_mean((ts_max(close, 20) > delay(ts_max(close, 20), 5)), 225) - ts_mean((ts_max(close, 20) > delay(ts_max(close, 20), 5)), 20))  -> redundant (residual IC [0.0079, -0.0046, 0.0091] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0466, 0.0385, 0.0134]; long bp [21.03, 29.78, -0.51]; turnover 0.009
  [N140] REL_POS_AT_HIGH_FREQ_GAP = (ts_mean(((ts_sum((returns - mkt_ret), 20) > 0) * (close >= ts_max(close, 60))), 190) - ts_mean(((ts_sum((returns - mkt_ret), 20) > 0) * (close >= ts_max(close, 60))), 20))  -> redundant (residual IC [-0.0057, -0.0, 0.0054] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0379, 0.0425, 0.0212]; long bp [13.47, 54.06, 1.41]; turnover 0.015

== Your task (round 15) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N29 x N130: [Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idios] x [Long-horizon strength is most persistent when it is continuous: the share of the year in w]
   - 1 x crossover N59 x N130: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Long-horizon strength is most persistent when it is continuous: the share of the year in w]
   - 1 x crossover N130 x N30: [Long-horizon strength is most persistent when it is continuous: the share of the year in w] x [Long-horizon strength built without discrete volume shocks (quiet-day drift, few spikes, n]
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
