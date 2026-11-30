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
      notes: Attention share via traded-value rank: the 230/20 gap flips in 2020 (0.021, -0.002, 0.022), rank instability flips in 2021 and liquidity-minus-range is weak (0.013). Cross-sectional attention shifts carry no stable premium; close the branch.
  N132 (explore, parent R, round 14): A stock's volatility placement relative to the pool is persistent; when its cross-sectional range rank moves temporarily | tried 3, accepted 0, best |IC| 0.0156
      notes: Range-rank gap keeps one sign (0.023, 0.011, 0.012) but is short-only (2020 long bp -21); calm-day frequency and volatility-rank slope flip. Volatility placement is a short-side or regime effect; close the branch.
  N133 (explore, parent R, round 14): Year-scale coupling between price level and traded value distinguishes trend-following participation (value rises with p | tried 3, accepted 0, best |IC| 0.0213
      notes: Price-volume level coupling: the 250/20 correlation gap is same-signed with positive long bp but redundant (2020 residual -0.001); level and value-change correlations flip. Coupling is spanned by Alpha158 CORR features.
  N134 (explore, parent R, round 14): Lottery preference: stocks with positively skewed, upside-heavy idiosyncratic return distributions over a year are overp | tried 3, accepted 0, best |IC| 0.0223
      notes: Lottery measures (idiosyncratic skew, semivolatility ratio, weekly skew) all flip in 2021 or 2020. Return-distribution shape is a regime bet in CSI 300; close the branch.
  N135 (mutate, parent N65, round 14): Instead of continuity of relative price gains, continuity of participation: a stock whose traded value is steady day to  | tried 3, accepted 0, best |IC| 0.0333
      notes: Participation continuity (steady-value frequency gap, value CV, quiet-day frequency gap) flips in 2021 or 2019, despite 0.03-0.06 raw IC in 2019-2020. Volume steadiness shares the 2021 break of momentum proxies.
  N136 (mutate, parent N59, round 14): Instead of the close relative to VWAP, where in the day's price range the volume traded: when the volume-weighted price  | tried 3, accepted 0, best |IC| 0.0051
      notes: Where volume trades within the range (VWAP range position, VWAP-above-mid frequency, VWAP-mid tilt) is weak (0.005) or flips. VWAP intraday placement adds nothing; close the branch.
  N137 (mutate, parent N29, round 14): Instead of the level of a stock's own long-horizon strength, its relation to market breadth: stocks that outperform when | tried 3, accepted 0, best |IC| 0.0128
      notes: Breadth relations (relative covariance with breadth, narrow-minus-broad relative return, return-breadth correlation) all flip. Market-breadth sensitivity is a regime effect; close the branch.
  N138 (crossover, parent N59, round 14): Intermediate momentum measured in volume-weighted prices persists when it was built without traded-value shocks: steady  | tried 3, accepted 0, best |IC| 0.0395
      notes: VWAP momentum without spikes is strong raw (0.039, 0.060, 0.007) but redundant; quiet-day drift and value-stable momentum flip in 2021. VWAP intermediate momentum is spanned by the library and Alpha158.
  N139 (crossover, parent N65, round 14): Long-horizon strength is most persistent when it is continuous at the monthly scale: a high share of positive monthly re | tried 3, accepted 0, best |IC| 0.0355
      notes: Monthly continuity combined with position or max-day penalties either flips in 2021 or is redundant with negative long bp in 2019/2021; the median monthly relative return flips. Plain REL_MONTH_POS_FREQ_GAP already captures the ingredient.
  N140 (crossover, parent N65, round 14): Habitual new highs are most informative when they are reached by creeping, continuous gains rather than jumps: a stock t | tried 3, accepted 0, best |IC| 0.0204
      notes: Creeping highs flip in 2021; rising-ceiling and relative-positive-at-high frequency gaps are same-signed but redundant (2020 residual near 0). New-high habits remain saturated by BREAKOUT_FREQ_GAP230.
  N141 (explore, parent R, round 15): Slow information diffusion: stocks whose returns respond to the benchmark with a one-day lag (high price delay) are negl | tried 3, accepted 0, best |IC| 0.0058
      notes: Lagged index response: the 250-day lag correlations are negative in all years (-0.045, -0.010, -0.009) but redundant (2019 residual flips to -0.002); the 240/60 gap is weak (0.005). Price delay is spanned by Alpha158 correlation features; close the branch.
  N142 (explore, parent R, round 15): Holder stickiness under stress: stocks whose holders do not trade heavily on market down days or in broad sell-offs have | tried 3, accepted 0, best |IC| 0.0076
      notes: Holder stickiness: down-day value share and stress volume surges flip in 2021, and the 20/230 down-value share gap is weak (0.008). Trading on market down days is not a stable signal; close the branch.
  N143 (explore, parent R, round 15): Intraday dip absorption: stocks that frequently trade well below the prior close intraday yet finish up have buyers who  | tried 3, accepted 0, best |IC| 0.0136
      notes: Dip absorption: the dip-recovery frequency gap keeps one sign (0.017, 0.013, 0.011) but is just below the 0.015 bar; the recovery share and dip-day relative return flip. Intraday dip buying is real but too weak alone.
  N144 (explore, parent R, round 15): Attention persistence: stocks whose trading volume is highly autocorrelated at weekly and monthly lags have a stable, in | tried 3, accepted 0, best |IC| 0.0238
      notes: Volume autocorrelation at lags 1, 5 and 20 flips sign in 2021 or 2020 in all three forms. Attention persistence measured this way is a regime effect; close the branch.
  N145 (mutate, parent N65, round 15): Instead of how continuously relative gains were earned, when the year's extremes occurred: stocks whose yearly low is fa | tried 3, accepted 0, best |IC| 0.0189
      notes: Extreme timing: peak-minus-trough timing and value-peak age flip; the high/low timing minus value-peak rank is same-signed but redundant (residual 0.002, 0.002, 0.012) with negative 2021 long bp. Argmax/argmin timing is a momentum proxy.
  N146 (mutate, parent N59, round 15): Instead of the close relative to VWAP, the open relative to VWAP: stocks that are bought up after the opening auction (V | tried 3, accepted 0, best |IC| 0.0147
      notes: Open-to-VWAP drift: the 60-day mean and the above-open frequency gap flip; the 230/20 drift gap is weak (0.015 mean, driven by 2019 alone). Post-auction buying adds nothing; close the branch.
  N147 (mutate, parent N29, round 15): Instead of recent long-horizon strength, the year-ago half-year: stocks that lost heavily 6-12 months ago (excluding the | tried 3, accepted 0, best |IC| 0.0229
      notes: Year-ago half-year reversal and year-range narrowness flip in 2021 (strong 2020 at -0.05). Long-horizon reversal is a 2020 regime bet; close the branch.
  N148 (crossover, parent N29, round 15): Long-horizon strength is most persistent when it is both positioned near the year's VWAP high and built by a high share  | tried 3, accepted 0, best |IC| 0.0215
      notes: Monthly-continuity plus yearly VWAP rank flips in 2021; the product with VWAP-high position is a structural copy of REL_MONTH_POS_FREQ_GAP; near-high frequency gap flips. Adding position to continuity reintroduces the 2021 momentum break.
  N149 (crossover, parent N59, round 15): Momentum earned in volume-weighted prices is most persistent when it is continuous at the monthly scale: a high share of | tried 3, accepted 0, best |IC| 0.0274
      notes: VWAP monthly beat frequency gap is same-signed (0.036, 0.030, 0.023) but redundant with REL_MONTH_POS_FREQ_GAP (residual 0.005, 0.002, 0.007); EMA trend gap is redundant and beat-minus-vol is short-only. VWAP versions of the monthly template are copies.
  N150 (crossover, parent N130, round 15): Monthly relative-strength continuity is most persistent when the winning months were quiet: positive relative months wit | tried 3, accepted 0, best |IC| 0.0381
      notes: Quiet or steady-volume winning months are same-signed with positive long bp but redundant (2019 residual -0.002 or 2020 0.001); minus-value-spikes flips in 2021. Volume filters on monthly continuity do not add beyond the library.
  N151 (explore, parent R, round 16): Price impact per unit of traded value (Amihud illiquidity) and its asymmetry between up and down days measure how scarce | tried 3, accepted 0, best |IC| 0.0289
  N152 (explore, parent R, round 16): True price gaps relative to the prior day's range (whole range above the prior high, or opens below the prior low that a | tried 3, accepted 0, best |IC| 0.0110
  N153 (explore, parent R, round 16): Asymmetric co-movement with the benchmark (higher correlation with index down moves than up moves, or relative returns t | tried 3, accepted 0, best |IC| 0.0141
  N154 (explore, parent R, round 16): Within each session, how far the price travels above versus below the open (upside excursion minus downside excursion) s | tried 3, accepted 0, best |IC| 0.0190
  N155 (mutate, parent N65, round 16): Instead of how continuously relative gains were earned, how idiosyncratic the stock's return stream is: stocks decouplin | tried 3, accepted 0, best |IC| 0.0171
  N156 (mutate, parent N59, round 16): Instead of where in the session gains were earned, how evenly traded value is spread over time: a stable floor of daily  | tried 3, accepted 0, best |IC| 0.0262
  N157 (mutate, parent N29, round 16): Instead of price strength versus the 52-week high, the position against holders' volume-weighted cost basis: when price  | tried 3, accepted 0, best |IC| 0.0164
  N158 (crossover, parent N59, round 16): Habitual breakouts are most durable when the session's volume-weighted trading, or the whole day's range, sits above the | tried 3, accepted 0, best |IC| 0.0149
  N159 (crossover, parent N65, round 16): Continuity at the monthly scale works best when it is also continuous within months: months in which most days beat the  | tried 3, accepted 0, best |IC| 0.0033
  N160 (crossover, parent N65, round 16): Relative gains are most persistent when they are continuous in volume-weighted prices: the day's average traded price be | tried 3, accepted 0, best |IC| 0.0196

== Over-used sub-formulas (rejected) ==
  ((close - vwap) / vwap)
  ((close / open) - 1)
  ((high - low) + 1e-12)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (close / ts_max(high, 250))
  (close > delay(ts_max(close, 20), 1))
  (open / delay(close, 1))
  (ts_sum(volume, 250) + 1)
  abs((returns - mkt_ret))
  delay(ts_max(close, 20), 1)
  log((volume + 1))
  ts_sum((returns - index_ret), 20)
  ts_sum((returns - mkt_ret), 20)

== Ledger: 480 candidates: unstable 284, redundant 78, weak 52, short_only 26, accepted 20, unoriginal 13, invalid 4, too_complex 2, empty 1 ==

== Previous round (16) ==
  [N151] AMIHUD_TREND20_230 = (ts_mean((abs(returns) / (dollar_volume + 1)), 230) / (ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-15))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [-0.0152, -0.0068, -0.022]
  [N151] IMPACT_UP_DOWN_ASYM250 = (ts_mean((where((returns > 0), returns, 0) / (dollar_volume + 1)), 250) / (ts_mean((where((returns < 0), -(returns), 0) / (dollar_volume + 1)), 250) + 1e-15))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0268, 0.0692, -0.0094]
  [N151] AMIHUD_RANK_GAP = (ts_mean(rank((abs(returns) / (dollar_volume + 1))), 230) - ts_mean(rank((abs(returns) / (dollar_volume + 1))), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0112, 0.0086, -0.0201]
  [N152] FULL_GAP_UP_FREQ_GAP = (ts_mean((low > delay(high, 1)), 230) - ts_mean((low > delay(high, 1)), 20))  -> redundant (residual IC [0.0065, 0.0007, 0.0068] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0188, 0.0142, 0.0183]; long bp [12.1, 9.91, 7.06]; turnover 0.043
  [N152] GAP_DOWN_RECLAIM_FREQ250 = ts_mean(((open < delay(low, 1)) * (close > delay(low, 1))), 250)  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [-0.0113, -0.0195, -0.0021]
  [N152] GAP_UP_FADE_FREQ250 = -(ts_mean(((open > delay(high, 1)) * (close < open)), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0046, -0.0041, 0.007]
  [N153] DOWNSIDE_CORR_ASYM250 = (ts_corr(returns, min(index_ret, 0), 250) - ts_corr(returns, max(index_ret, 0), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0344, 0.0162, -0.024]
  [N153] REL_ABSINDEX_CORR250 = ts_corr((returns - index_ret), abs(index_ret), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0286, -0.0218, 0.0259]
  [N153] BIG_INDEX_DAY_REL250 = (ts_sum(where((abs(index_ret) > 0.015), (returns - index_ret), 0), 250) - ts_sum(where((abs(index_ret) > 0.015), (returns - index_ret), 0), 20))  -> redundant (residual IC [0.0111, -0.0058, 0.0067] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0297, 0.0282, 0.0104]; long bp [23.44, 27.05, 7.5]; turnover 0.004
  [N154] OPEN_EXCURSION_TILT250 = ts_mean((((high + low) - (2 * open)) / open), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0071, 0.0222, -0.0012]
  [N154] OPEN_EXCURSION_GAP230_20 = (ts_mean((((high + low) - (2 * open)) / open), 230) - ts_mean((((high + low) - (2 * open)) / open), 20))  -> redundant (residual IC [0.0023, -0.0074, -0.0172] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0392, 0.0089, 0.0009]; long bp [6.8, 5.68, -10.19]; turnover 0.051
  [N154] MIDPOINT_ABOVE_PREV_FREQ_GAP = (ts_mean(((high + low) > (2 * delay(close, 1))), 230) - ts_mean(((high + low) > (2 * delay(close, 1))), 20))  -> short_only (top-quintile excess {'y2019': 3.23, 'y2020': 3.21, 'y2021': -8.32} bp/day: no long-side signal); Rank IC [0.0366, 0.0148, 0.0055]; long bp [3.23, 3.21, -8.32]; turnover 0.057
  [N155] INDEX_CORR_GAP250_20 = (ts_corr(returns, index_ret, 250) - ts_corr(returns, index_ret, 20))  -> redundant (residual IC [0.0015, -0.0076, 0.0016] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0172, -0.0032, -0.0304]; long bp [5.99, -5.3, 17.2]; turnover 0.048
  [N155] IDIO_SHARE250 = (ts_std((returns - index_ret), 250) / (ts_std(returns, 250) + 1e-12))  -> short_only (top-quintile excess {'y2019': 12.37, 'y2020': -10.32, 'y2021': -8.29} bp/day: no long-side signal); Rank IC [-0.0398, -0.0092, -0.0024]; long bp [12.37, -10.32, -8.29]; turnover 0.001
  [N155] IDIO_SHARE_GAP = ((ts_std((returns - index_ret), 20) / (ts_std(returns, 20) + 1e-12)) - (ts_std((returns - index_ret), 250) / (ts_std(returns, 250) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0157, 0.0058, -0.0123]
  [N156] VALUE_FLOOR240 = (ts_quantile(dollar_volume, 240, 0.1) / (ts_mean(dollar_volume, 240) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0419, 0.0475, -0.0108]
  [N156] VALUE_CONCENTRATION_GAP = (ts_mean((ts_max(dollar_volume, 20) / (ts_sum(dollar_volume, 20) + 1)), 230) - (ts_max(dollar_volume, 20) / (ts_sum(dollar_volume, 20) + 1)))  -> weak (mean |Rank IC| 0.0147 < 0.015); Rank IC [0.0124, 0.029, 0.0026]
  [N156] VALUE_RANGE_DECOUPLE250 = -(ts_corr(dollar_volume, ((high - low) / open), 250))  -> unoriginal (structural similarity 1.00 with RANGE)
  [N157] CGO250 = ((close / (ts_sum((vwap * volume), 250) / (ts_sum(volume, 250) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0025, 0.0497, -0.0208]
  [N157] TRAPPED_VOLUME_SHARE250 = -((ts_sum((volume * (vwap > close)), 250) / (ts_sum(volume, 250) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.016, 0.037, -0.0078]
  [N157] COST_BASIS_SHIFT20_250 = (((ts_sum((vwap * volume), 20) / (ts_sum(volume, 20) + 1)) / (ts_sum((vwap * volume), 250) / (ts_sum(volume, 250) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0098, 0.0577, -0.0183]
  [N158] VWAP_WEEK_BREAKOUT_GAP = (ts_mean((ts_mean(vwap, 5) > delay(ts_max(vwap, 60), 5)), 180) - ts_mean((ts_mean(vwap, 5) > delay(ts_max(vwap, 60), 5)), 20))  -> redundant (residual IC [-0.0073, 0.0052, 0.0071] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0302, 0.0431, 0.022]; long bp [14.53, 48.51, 4.42]; turnover 0.011
  [N158] QUIET_VWAP_BREAKOUT_GAP = (ts_mean(((vwap > delay(ts_max(high, 20), 1)) * (volume < ts_mean(volume, 20))), 230) - ts_mean(((vwap > delay(ts_max(high, 20), 1)) * (volume < ts_mean(volume, 20))), 20))  -> redundant (residual IC [-0.0059, -0.005, 0.0063] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0215, 0.025, 0.0012]; long bp [10.98, 40.31, -5.31]; turnover 0.023
  [N158] BREAKAWAY_DAY_FREQ_GAP = (ts_mean((low > delay(ts_max(high, 20), 1)), 230) - ts_mean((low > delay(ts_max(high, 20), 1)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0204, 0.0253, -0.0009]
  [N159] MAJORITY_BEAT_MONTH_GAP = (ts_mean((ts_mean((returns > index_ret), 20) > 0.5), 230) - ts_mean((ts_mean((returns > index_ret), 20) > 0.5), 20))  -> redundant (residual IC [-0.0026, 0.0096, -0.0018] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0335, 0.0244, 0.0076]; long bp [9.73, 21.36, -3.34]; turnover 0.007
  [N159] MEDIAN_REL_MONTH_GAP = (ts_mean((ts_median((returns - index_ret), 20) > 0), 230) - ts_mean((ts_median((returns - index_ret), 20) > 0), 20))  -> redundant (residual IC [-0.0015, 0.01, 0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0314, 0.0267, 0.0108]; long bp [9.63, 24.9, -1.68]; turnover 0.006
  [N159] BEAT_IN_WIN_MONTH_GAP = (ts_mean(((returns > index_ret) * (ts_sum((returns - index_ret), 20) > 0)), 230) - ts_mean(((returns > index_ret) * (ts_sum((returns - index_ret), 20) > 0)), 20))  -> redundant (residual IC [0.008, -0.0066, 0.0005] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0475, 0.0282, 0.0185]; long bp [8.56, 5.21, -3.97]; turnover 0.013
  [N160] VWAP_BEAT_FREQ_GAP = (ts_mean((pct_change(vwap, 1) > index_ret), 230) - ts_mean((pct_change(vwap, 1) > index_ret), 20))  -> redundant (residual IC [0.0061, 0.0018, -0.0] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0375, 0.0079, 0.0115]; long bp [4.99, -1.94, 6.18]; turnover 0.052
  [N160] SESSION_BEAT_NO_CHASE_GAP = (ts_mean(((pct_change(vwap, 1) > index_ret) * (close < vwap)), 230) - ts_mean(((pct_change(vwap, 1) > index_ret) * (close < vwap)), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0026, -0.0128, -0.0013]
  [N160] VWAP_WEEK_BEAT_FREQ_GAP = (ts_mean((pct_change(vwap, 5) > ts_sum(index_ret, 5)), 230) - ts_mean((pct_change(vwap, 5) > ts_sum(index_ret, 5)), 20))  -> short_only (top-quintile excess {'y2019': -0.25, 'y2020': -8.65, 'y2021': -7.6} bp/day: no long-side signal); Rank IC [0.0337, 0.0187, 0.0065]; long bp [-0.25, -8.65, -7.6]; turnover 0.017

== Your task (round 17) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N65: Instead of where in the session momentum was earned (VWAP vs close), how continuously it was earned: relative gains spread over many small u | factors: ['(sign(delay(ts_sum((returns - mkt_ret), 120), 20)) * (delay(ts_mean((returns > mkt_ret), 120), 20) - 0.5))', '(rank(delay(ts_mean((returns > mkt_ret), 120), 20)) - rank(delay(ts_max((returns - mkt_ret), 120), 20)))', '(ts_mean((returns > index_ret), 250) - ts_mean((returns > index_ret), 20))']
   - 1 x mutate N59: Intermediate idiosyncratic momentum persists when it was earned during the session's volume-weighted trading rather than through end-of-day  | factors: ['(rank(((delay(vwap, 5) / delay(vwap, 120)) - 1)) - rank(ts_mean(((close - vwap) / vwap), 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 100), 20)) - rank(ts_std(((close - vwap) / vwap), 60)))', '(rank((vwap / ts_max(vwap, 250))) - rank(ts_sum(((close - vwap) / vwap), 20)))']
   - 1 x mutate N29: Long-horizon price strength (52-week-high proximity, yearly price rank, intermediate idiosyncratic momentum) persists when it is achieved ca | factors: ['(rank((close / ts_max(high, 250))) - rank((ts_std(returns, 20) / (ts_std(returns, 240) + 1e-12))))', '(rank(ts_rank(close, 250)) - rank(ts_max(returns, 60)))', '(rank(delay(ts_sum((returns - mkt_ret), 230), 20)) - rank(ts_std((returns - mkt_ret), 60)))']
   - 1 x crossover N59 x N95: [Intermediate idiosyncratic momentum persists when it was earned during the session's volum] x [Instead of how often a stock beats the market day by day, how often it breaks out above it]
   - 1 x crossover N95 x N130: [Instead of how often a stock beats the market day by day, how often it breaks out above it] x [Long-horizon strength is most persistent when it is continuous: the share of the year in w]
   - 1 x crossover N65 x N59: [Instead of where in the session momentum was earned (VWAP vs close), how continuously it w] x [Intermediate idiosyncratic momentum persists when it was earned during the session's volum]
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
