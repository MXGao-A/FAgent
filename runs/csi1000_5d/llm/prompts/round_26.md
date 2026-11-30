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

== Library: 45 factors in 33 families (family size, representative, stats) ==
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
  [1] ANNUAL_UPPER_TAIL250_NEG = -(ts_quantile((returns - mkt_ret), 250, 0.97)) | Rank IC [0.0489, 0.0477, 0.0384] | long bp [0.7, 14.1, -6.69] | turnover 0.001 | residual IC [0.0052, 0.0101, 0.0043]
  [1] LAGGED_RANK_MEAN120 = delay(ts_mean(rank(returns), 120), 20) | Rank IC [0.0299, 0.0437, 0.0066] | long bp [14.04, 37.24, 1.9] | turnover 0.015 | residual IC [0.0091, 0.0141, 0.0071]
  [1] MONTHLY_RANK_INSTAB120_NEG = -(ts_std(ts_mean(rank(returns), 20), 120)) | Rank IC [0.0245, 0.0182, 0.0288] | long bp [4.2, 3.74, -2.71] | turnover 0.001 | residual IC [0.0059, 0.0038, 0.0074]
  [1] QUIET_DAY_INDEX_CORR120 = ts_corr(where((volume < ts_mean(volume, 60)), returns, 0), where((volume < ts_mean(volume, 60)), index_ret, 0), 120) | Rank IC [0.0267, 0.0074, 0.0262] | long bp [6.38, 5.95, 19.67] | turnover 0.005 | residual IC [0.0031, 0.0025, 0.01]
  [1] QUIET_DAY_RANK_MEAN120 = (ts_sum(where((volume < ts_mean(volume, 60)), rank(returns), 0), 120) / (ts_sum((volume < ts_mean(volume, 60)), 120) + 1)) | Rank IC [0.0275, 0.045, 0.0217] | long bp [4.77, 21.86, 7.48] | turnover 0.009 | residual IC [0.0006, 0.0091, 0.0061]
  [1] CLOSE_LOC_STD120_NEG = -(ts_std(((close - low) / ((high - low) + (0.001 * close))), 120)) | Rank IC [0.0288, 0.0388, 0.0147] | long bp [8.2, 24.52, -0.28] | turnover 0.006 | residual IC [0.0107, 0.0108, 0.0013]

== Hypothesis tree (most recent 40 nodes) ==
  N211 (explore, parent R, round 22): How a stock behaves on market-wide stress days (low breadth) versus euphoric days (high breadth) reveals defensive deman | tried 3, accepted 0, best |IC| 0.0158
      notes: Excess return and return rank on low-breadth (stress) days and rank on high-breadth days all flip sign across years (|IC| up to 0.039 only in 2020); breadth-conditioned behaviour is regime-dependent.
  N212 (explore, parent R, round 22): Trend quality over half a year (how linear the log-price path is) and where the price sits relative to its own trend lin | tried 3, accepted 0, best |IC| 0.0057
      notes: Signed R-squared trend quality flips; trend deviation (IC 0.027-0.055) and trend acceleration (0.019-0.038) are stable but residuals flip, absorbed by Alpha158 BETA/RSQR/RESI and reversal features.
  N213 (explore, parent R, round 22): The co-movement of a stock's monthly price trend with its monthly liquidity trend over half a year separates fundamental | tried 3, accepted 0, best |IC| 0.0100
      notes: Price-liquidity co-trend and up-day DV share have stable IC but residuals near zero or flipping; DV-to-vol elasticity flips. Price-liquidity co-movement is absorbed by Alpha158 price-volume correlations.
  N214 (explore, parent R, round 22): How concentrated a stock's trading is in a few heavy days over months (lumpy versus steady liquidity) measures reliance  | tried 3, accepted 0, best |IC| 0.0038
      notes: DV tail concentration and DV floor ratio have strong 2019-2020 IC (0.04-0.05) but weaken in 2021 and the residual flips in 2021; DV skew flips. Lumpiness of liquidity is absorbed by VSTD and DV_LEVEL.
  N215 (mutate, parent N4, round 22): Instead of the contemporaneous loading on the market, the delay with which a stock incorporates market-wide news (lagged | tried 3, accepted 0, best |IC| 0.0115
      notes: Lagged-market correlation flips, the index-delay version was a structural copy of CORR_INDEX120 and the weekly delay is weak (0.0115); price-delay measures add nothing.
  N216 (mutate, parent N17, round 22): Instead of volume events, overnight price-gap shocks (large opens away from the prior close) mark news arrival outside t | tried 3, accepted 0, best |IC| 0.0148
      notes: Overnight gap events (gap excess return, gap-down recovery, gap above prior high) are all weak (|IC| 0.008-0.015) with stable sign; gap shocks are barely priced.
  N217 (mutate, parent N80, round 22): Instead of long-run price reversal, long-run attention decay matters: stocks whose liquidity has trended down for a year | tried 3, accepted 0, best |IC| 0.0263
      notes: DV trend flips, DV rank drift is short-only and the price-DV trend gap residual flips; long-run attention decay is not a clean long signal.
  N218 (crossover, parent N4, round 22): Asymmetric market exposure (co-movement in down markets versus up markets) and the stability of the stock-market correla | tried 3, accepted 0, best |IC| 0.0105
      notes: Down/up correlation gap and correlation instability flip; correlation per idiosyncratic risk has a strong stable IC (0.046-0.056) but zero residual, absorbed by IDIO_VOL60 and CORR_INDEX120.
  N219 (crossover, parent N17, round 22): The tails of the excess-return distribution mean different things depending on whether they occur on heavy-trading or li | tried 3, accepted 0, best |IC| 0.0212
      notes: Heavy-day upper tail is strong (0.034-0.049) but redundant with ANNUAL_UPPER_TAIL250_NEG; light-day lower tail is short-only and heavy-day skew flips. Volume-conditioned tails add nothing.
  N220 (crossover, parent N80, round 22): Long-run reversal is cleaner when measured relative to the width of the annual return distribution, and the lagged asymm | tried 3, accepted 0, best |IC| 0.0162
      notes: Lagged tail asymmetry is short-only, tail-scaled reversal flips in 2021 and lagged rank skew is redundant; scaling long-run reversal by distribution width does not help.
  N221 (explore, parent R, round 23): Price-path efficiency, how much of the total distance travelled by the price over months ends up as net displacement, an | tried 3, accepted 0, best |IC| 0.0289
      notes: Path efficiency is weak (0.005), the lagged signed efficiency flips in 2021 and range efficiency has a stable negative IC (0.02-0.04) but is short-only; price-path efficiency does not pick winners.
  N222 (explore, parent R, round 23): Volatility regimes on an annual scale, whether a stock's current volatility is compressed or expanded relative to its ow | tried 3, accepted 0, best |IC| 0.0336
      notes: Volatility compression 20/250 has a stable negative IC (0.02-0.047) but is short-only, downside variance share flips in 2020 and vol-of-vol broke the 252-day look-back; annual volatility regimes flag losers only.
  N223 (explore, parent R, round 23): The structure of volatility across time scales, intraday range versus close-to-close volatility and multi-week versus da | tried 3, accepted 0, best |IC| 0.0129
      notes: Range-to-close volatility has a stable IC (0.021-0.027) but residual below 0.005, the overnight volatility share is weak and the variance ratio exceeded the look-back; cross-scale volatility structure is absorbed by Alpha158.
  N224 (explore, parent R, round 23): Interactions between intermediate momentum, steadiness and lottery features identify winners better than any single one: | tried 3, accepted 0, best |IC| 0.0067
      notes: All three momentum x steadiness x lottery rank products flip sign with |IC| < 0.013; interacting intermediate momentum with low risk adds no stable signal.
  N225 (mutate, parent N4, round 23): Instead of how close-to-close returns load on the market, how a stock's intraday trading range and intraday excursions r | tried 3, accepted 0, best |IC| 0.0012
      notes: Range-market sensitivity was a structural copy of RANGE, the excursion-market correlation has IC 0.012-0.036 but zero residual (absorbed by CORR_INDEX120) and weekly breadth correlation exceeded the look-back.
  N226 (mutate, parent N17, round 23): Instead of volume events, price-range shocks (days whose intraday range is far above normal) and stock-specific moves on | tried 3, accepted 0, best |IC| 0.0122
      notes: Range-shock age and count were structural copies of RANGE and calm-market excess return flips in 2020; range shocks need a non-range trigger to be original.
  N227 (mutate, parent N80, round 23): Instead of the cumulative long-run return, anchoring to the annual extremes matters: investors anchor on the 52-week hig | tried 3, accepted 0, best |IC| 0.0296
      notes: Lagged nearness to the 52-week high has a strong IC (0.033-0.053) and long side but zero residual, distance to the 52-week low is short-only and low age flips; annual-extreme anchoring is absorbed by price-position features.
  N228 (crossover, parent N4, round 23): A stock's cross-sectional rank behaviour conditioned on the market, how its daily rank co-moves with the benchmark index | tried 3, accepted 0, best |IC| 0.0239
      notes: Rank-index correlation flips, down-market rank instability is short-only and rank-big-move correlation is weak; market-conditioned rank behaviour adds nothing.
  N229 (crossover, parent N17, round 23): How a stock's cross-sectional return rank relates to its abnormal-volume rank, and its rank on volume dry-up days, show  | tried 3, accepted 0, best |IC| 0.0198
      notes: Rank-attention correlation is short-only, dry-up rank mean is redundant with QUIET_DAY_RANK_MEAN120 and attention-leads-rank flips; rank-volume interactions are exhausted.
  N230 (crossover, parent N17, round 23): Long-run reversal depends on attention extremes: the excess return earned on the year's heaviest-volume days, and annual | tried 3, accepted 0, best |IC| 0.0051
      notes: Two of three exceeded the 252-day look-back (nested delays and windows add up) and dry-up loser count flips; lagged attention-reversal factors must keep the sum of nested windows <= 252.
  N231 (explore, parent R, round 24): Where the close settles inside the daily range, averaged over half a year, measures persistent end-of-day buying versus  | tried 3, accepted 1, best |IC| 0.0076
      notes: Mean close location and close-near-high frequency flip sign; only the instability of close location (CLOSE_LOC_STD120_NEG) was accepted, with residual IC ~0.011 in 2019-2020 but near zero in 2021. Persistent closing pressure is not priced, but its erratic behaviour is a little.
  N232 (explore, parent R, round 24): The correlation between price changes and trading activity over a full year (beyond Alpha158's 5-60 day windows) disting | tried 3, accepted 0, best |IC| 0.0070
      notes: All three year-long price-volume correlations (rank, absolute excess return vs log DV, down-move elasticity) flip sign with |IC| < 0.016. Stretching price-volume correlation past 60 days adds no stable signal.
  N233 (explore, parent R, round 24): The frequency of near-zero return days measures investor neglect and stale pricing, and the balance of large up versus l | tried 3, accepted 0, best |IC| 0.0278
      notes: Flat-day frequency has a stable IC (0.02-0.033) but is short-only, and its shift is short-only too. The large up/down jump balance has IC up to 0.036 but its residual is below 0.005. Neglect flags losers rather than winners.
  N234 (explore, parent R, round 24): Intraday reversal events relative to the previous close, trading below it during the day but closing above (support) or  | tried 3, accepted 0, best |IC| 0.0025
      notes: Support-reclaim frequency flips. Rejection frequency and net reclaim have negative IC and a positive long side, but their residuals flip or sit near zero because reversal features absorb them.
  N235 (mutate, parent N4, round 24): Instead of loading on the equal-weighted market, exposure to the small-cap style spread (equal-weighted pool return minu | tried 3, accepted 0, best |IC| 0.0132
      notes: Exposure to the small-minus-index style spread flips sign in every form (daily correlation, excess beta, weekly correlation). Size-style beta is not usable within CSI 1000.
  N236 (mutate, parent N17, round 24): Instead of volume events, price-jump events defined by excess returns far beyond the stock's own volatility mark news ar | tried 3, accepted 0, best |IC| 0.0180
      notes: The signed sum of volatility-scaled jumps is short-only, jump age is weak (0.013) and post-jump drift is about zero. Price-jump events are no better than volume events.
  N237 (mutate, parent N80, round 24): Instead of the cumulative long-run return, the path of recovery from the half-year low (how fast and how far a stock has | tried 3, accepted 0, best |IC| 0.0327
      notes: Recovery speed from the half-year low has a strong negative IC but is short-only. Worst monthly excess return is stable (0.022-0.036) but redundant, and best plus worst month is short-only.
  N238 (crossover, parent N4, round 24): The cross-sectional rank of a stock's beta-adjusted (idiosyncratic) daily return, its dispersion and its average level,  | tried 3, accepted 0, best |IC| 0.0000
      notes: All three were rejected as too complex: putting a beta-adjusted residual inside rank and a time-series operator goes deeper than 8 levels. A simpler beta proxy, such as ts_cov over the market's own ts_cov, is needed.
  N239 (crossover, parent N17, round 24): The shape of the cross-sectional return-rank distribution on abnormal-volume days (upper tail on surges) versus quiet da | tried 3, accepted 0, best |IC| 0.0151
      notes: Filling non-event days with a constant 0.5 broke the quantile (NaN IC). The dry-up rank floor and the surge-minus-quiet rank gap flip in 2021.
  N240 (crossover, parent N17, round 24): Long-run reversal concentrates in excess returns earned on heavy-attention days in the past year, lagged so the recent m | tried 3, accepted 0, best |IC| 0.0102
      notes: The lagged heavy-day excess return is weak (0.010). Top-decile-DV excess return and the heavy-minus-quiet drift have strong stable IC (0.02-0.047) but residuals near zero, absorbed by SPIKE_DAY_RET60 and LOGDV_WEIGHTED_EXRET60.
  N241 (explore, parent R, round 25): Price-limit microstructure events beyond plain limit-up closes, such as broken limit-ups (touching about +9.5% intraday  | tried 3, accepted 0, best |IC| 0.0033
  N242 (explore, parent R, round 25): Where the volume-weighted price sits relative to the open and to the middle of the daily range shows whether the bulk of | tried 3, accepted 0, best |IC| 0.0415
  N243 (explore, parent R, round 25): Information discreteness (frog-in-the-pan): relative performance built from many small, steady daily wins persists, whil | tried 3, accepted 0, best |IC| 0.0189
  N244 (explore, parent R, round 25): The volume-weighted average cost of recent holders acts as a reference point (capital gains overhang): stocks trading ab | tried 3, accepted 0, best |IC| 0.0309
  N245 (mutate, parent N4, round 25): Instead of how returns load on the market, how a stock's trading activity responds to the market state shows who trades  | tried 3, accepted 0, best |IC| 0.0131
  N246 (mutate, parent N17, round 25): Instead of volume spikes against a stock's own baseline, cross-sectional attention jumps, meaning sudden rises in a stoc | tried 3, accepted 0, best |IC| 0.0358
  N247 (mutate, parent N80, round 25): Instead of the cumulative long-run return, its split into overnight and intraday parts over half a year (tug of war) mat | tried 3, accepted 0, best |IC| 0.0070
  N248 (crossover, parent N4, round 25): Idiosyncratic risk means different things depending on whether it arrives with trading activity: idiosyncratic moves tha | tried 3, accepted 0, best |IC| 0.0056
  N249 (crossover, parent N4, round 25): Long-run reversal works on the idiosyncratic part of past returns, the drift left after removing beta times the market,  | tried 3, accepted 0, best |IC| 0.0113
  N250 (crossover, parent N17, round 25): The shape of the annual excess-return distribution is informative when tied to trading activity: lower tails formed on h | tried 3, accepted 0, best |IC| 0.0364

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((high - low) + (0.001 * close))
  (1.5 * ts_mean(volume, 60))
  (2 * ts_mean(volume, 60))
  (delay(close, 20) < delay(close, 250))
  (open / delay(close, 1))
  (volume < ts_mean(volume, 60))
  (volume > (1.5 * ts_mean(volume, 60)))
  (volume > (2 * ts_mean(volume, 60)))
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((volume + 1))
  ts_corr(returns, mkt_ret, 20)
  ts_std((returns - mkt_ret), 120)
  ts_std((returns - mkt_ret), 60)

== Ledger: 750 candidates: unstable 281, redundant 200, short_only 89, weak 88, unoriginal 28, accepted 25, invalid 15, repeat 10, too_complex 6, empty 5, overused 3 ==

== Previous round (25) ==
  [N241] BROKEN_LIMIT_COUNT120_NEG = -(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 120))  -> redundant (residual IC [-0.0005, 0.0016, -0.0022] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0355, 0.0395, 0.0341]; long bp [11.57, 9.99, 0.6]; turnover 0.005
  [N241] LIMITDOWN_COUNT250 = ts_sum(limit_down, 250)  -> redundant (residual IC [-0.0053, -0.0008, 0.0029] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0309, -0.0409, -0.0173]; long bp [-0.36, -4.23, 96.14]; turnover 0.003
  [N241] PANIC_DIP_RECOVERY120 = ts_sum((((low / delay(close, 1)) < 0.93) * (returns > -0.02)), 120)  -> redundant (residual IC [-0.0039, -0.0071, 0.001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0288, -0.0317, -0.0219]; long bp [nan, nan, nan]; turnover 0.008
  [N242] OPEN_VWAP_DRIFT60 = ts_mean(((vwap / open) - 1), 60)  -> repeat (already tested in an earlier round); Rank IC [-0.0437, -0.0296, -0.0513]; long bp [6.27, -6.1, 9.7]; turnover 0.015
  [N242] VWAP_MID_LOC60 = ts_mean(((((2 * vwap) - high) - low) / ((high - low) + (0.01 * close))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0012, 0.0027, -0.0217]
  [N242] OPEN_LOC_MEAN120 = ts_mean(((open - low) / ((high - low) + (0.01 * close))), 120)  -> weak (mean |Rank IC| 0.0097 < 0.015); Rank IC [-0.0002, -0.0181, -0.0108]
  [N243] INFO_DISCRETENESS120 = (sign(ts_sum((returns - mkt_ret), 120)) * (ts_mean((returns < mkt_ret), 120) - ts_mean((returns > mkt_ret), 120)))  -> short_only (top-quintile excess {'y2019': 7.81, 'y2020': -15.6, 'y2021': -0.97} bp/day: no long-side signal); Rank IC [-0.0254, -0.0074, -0.024]; long bp [7.81, -15.6, -0.97]; turnover 0.059
  [N243] LAGGED_INFO_DISCRETENESS120 = delay((sign(ts_sum((returns - mkt_ret), 120)) * (ts_mean((returns < mkt_ret), 120) - ts_mean((returns > mkt_ret), 120))), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0039, 0.0037, -0.0076]
  [N243] WEEKLY_WIN_RATE120 = ts_mean((ts_sum((returns - mkt_ret), 5) > 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0143, 0.0203, -0.0251]
  [N244] CGO120 = ((close / (ts_sum((vwap * volume), 120) / (ts_sum(volume, 120) + 1))) - 1)  -> repeat (already tested in an earlier round); Rank IC [-0.0445, -0.0021, -0.0461]; long bp [13.1, -22.38, 16.21]; turnover 0.018
  [N244] VOLUME_PRICE_TILT120 = (((ts_sum((vwap * volume), 120) / (ts_sum(volume, 120) + 1)) / ts_mean(vwap, 120)) - 1)  -> redundant (residual IC [-0.0039, -0.0057, 0.0078] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0437, -0.0501, -0.005]; long bp [21.38, 24.34, -9.14]; turnover 0.002
  [N244] TRAPPED_VOLUME_SHARE60 = (ts_sum(where((vwap > ts_mean(close, 60)), volume, 0), 60) / (ts_sum(volume, 60) + 1))  -> short_only (top-quintile excess {'y2019': -6.34, 'y2020': -15.27, 'y2021': 15.13} bp/day: no long-side signal); Rank IC [-0.0049, -0.0051, -0.0444]; long bp [-6.34, -15.27, 15.13]; turnover 0.002
  [N245] DOWNMKT_DV_SHARE60 = (ts_sum(where((mkt_ret < 0), dollar_volume, 0), 60) / (ts_sum(dollar_volume, 60) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0222, -0.0189, 0.0018]
  [N245] DOWN_UP_INDEX_VOLRATIO120 = ((ts_sum(where((index_ret < 0), volume, 0), 120) / (ts_sum((index_ret < 0), 120) + 1)) / ((ts_sum(where((index_ret > 0), volume, 0), 120) / (ts_sum((index_ret > 0), 120) + 1)) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0148, -0.0159, 0.0085]
  [N245] BREADTH_DV_CORR120 = ts_corr(dollar_volume, mkt_breadth, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0307, 0.0237, -0.0219]
  [N246] ATTN_JUMP_COUNT120 = ts_sum(((rank(dollar_volume) - ts_mean(rank(dollar_volume), 60)) > 0.3), 120)  -> redundant (residual IC [-0.0063, -0.0024, 0.0136] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0241, -0.0249, -0.005]; long bp [5.77, 1.95, -2.32]; turnover 0.002
  [N246] ATTN_JUMP_RANKRET60 = ts_sum(where(((rank(dollar_volume) - ts_mean(rank(dollar_volume), 60)) > 0.3), (rank(returns) - 0.5), 0), 60)  -> redundant (residual IC [0.0022, 0.0031, -0.0106] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0208, 0.0323, 0.0176]; long bp [2.86, nan, 34.84]; turnover 0.009
  [N246] ATTN_FADE60 = (ts_mean(rank(dollar_volume), 5) - ts_max(rank(dollar_volume), 60))  -> short_only (top-quintile excess {'y2019': 3.3, 'y2020': -21.0, 'y2021': -5.3} bp/day: no long-side signal); Rank IC [-0.0499, -0.0172, -0.0402]; long bp [3.3, -21.0, -5.3]; turnover 0.02
  [N247] OVERNIGHT_CUM120 = ts_sum(log((open / delay(close, 1))), 120)  -> overused (contains over-used sub-formula (open / delay(close, 1)))
  [N247] INTRADAY_CUM120 = ts_sum(log((close / open)), 120)  -> redundant (residual IC [0.0045, 0.0151, 0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0419, -0.0024, -0.0365]; long bp [16.31, -13.85, 18.93]; turnover 0.009
  [N247] TUG_OF_WAR120 = (ts_sum(log((open / delay(close, 1))), 120) - ts_sum(log((close / open)), 120))  -> overused (contains over-used sub-formula (open / delay(close, 1)))
  [N248] HEAVY_EXRET_STD120 = ts_std(where((dollar_volume > ts_mean(dollar_volume, 60)), (returns - mkt_ret), 0), 120)  -> redundant (residual IC [-0.0022, 0.0071, -0.006] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0526, -0.0444, -0.0502]; long bp [9.8, 6.02, 2.35]; turnover 0.002
  [N248] IDIO_NEWS_VOLUME_CORR120 = ts_corr((dollar_volume / ts_mean(dollar_volume, 60)), ((returns - mkt_ret) * (returns - mkt_ret)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0057, 0.0101, -0.0033]
  [N248] IDIO_VS_MKT_VOLUME_CORR120 = (ts_corr((dollar_volume / ts_mean(dollar_volume, 60)), ((returns - mkt_ret) * (returns - mkt_ret)), 120) - ts_corr((dollar_volume / ts_mean(dollar_volume, 60)), (mkt_ret * mkt_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0214, -0.0005, 0.0052]
  [N249] LAGGED_IDIO_DRIFT120_NEG = -(delay(ts_sum((returns - ((ts_cov(returns, mkt_ret, 60) / ts_cov(mkt_ret, mkt_ret, 60)) * mkt_ret)), 120), 20))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0104, -0.0252, 0.0129]
  [N249] LAGGED_INDEX_EXRET120_NEG = -(delay(ts_sum((returns - index_ret), 120), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0017, -0.0284, -0.0073]
  [N249] IDIO_VOL_DECAY60_120 = (delay(ts_std((returns - mkt_ret), 120), 60) - ts_std((returns - mkt_ret), 60))  -> redundant (residual IC [-0.0035, 0.0004, 0.0078] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0266, 0.0309, 0.0492]; long bp [7.47, -2.36, 21.65]; turnover 0.008
  [N250] HEAVY_LOWER_TAIL230 = ts_quantile(where((dollar_volume > (1.5 * ts_mean(dollar_volume, 20))), (returns - mkt_ret), 0), 230, 0.03)  -> redundant (residual IC [0.0049, -0.0026, -0.0048] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.034, 0.0317, 0.021]; long bp [6.78, 7.6, -3.74]; turnover 0.008
  [N250] TAIL_FATNESS230 = ((ts_quantile((returns - mkt_ret), 230, 0.97) - ts_quantile((returns - mkt_ret), 230, 0.03)) / (ts_std((returns - mkt_ret), 230) + 1e-06))  -> redundant (residual IC [-0.0157, -0.0028, 0.0029] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0355, -0.0303, -0.0115]; long bp [5.78, 10.52, -2.4]; turnover 0.01
  [N250] UPPER_TAIL_DV_SHARE120 = (ts_sum(where(((returns - mkt_ret) > ts_quantile((returns - mkt_ret), 120, 0.9)), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1))  -> repeat (already tested in an earlier round); Rank IC [-0.0504, -0.0204, -0.0383]; long bp [19.49, -4.46, 20.15]; turnover 0.009

== Your task (round 26) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N80: Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives after a volume clim | factors: ['-(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))', 'where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)', '((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)']
   - 1 x crossover N80 x N169: [Long-run reversal is cleanest in the drift accumulated without attention events, and annua] x [The dispersion of a stock's cross-sectional rank distribution and the stability of its mon]
   - 1 x crossover N17 x N80: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Long-run reversal is cleanest in the drift accumulated without attention events, and annua]
   - 1 x crossover N4 x N169: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [The dispersion of a stock's cross-sectional rank distribution and the stability of its mon]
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
