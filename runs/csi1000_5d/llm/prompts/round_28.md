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
      notes: Broken limit-up count, limit-down count and panic-dip recovery all have stable IC (0.02-0.04) but residuals near zero; price-limit microstructure is absorbed by LIMITUP_COUNT250_NEG and volatility features.
  N242 (explore, parent R, round 25): Where the volume-weighted price sits relative to the open and to the middle of the daily range shows whether the bulk of | tried 3, accepted 0, best |IC| 0.0415
      notes: Open-to-VWAP drift was a repeat, VWAP mid-range location flips and open location is weak; where the VWAP sits inside the bar carries no new stable signal.
  N243 (explore, parent R, round 25): Information discreteness (frog-in-the-pan): relative performance built from many small, steady daily wins persists, whil | tried 3, accepted 0, best |IC| 0.0189
      notes: Frog-in-the-pan discreteness is short-only, its lagged version and weekly win rate flip; information discreteness does not pick winners in CSI 1000.
  N244 (explore, parent R, round 25): The volume-weighted average cost of recent holders acts as a reference point (capital gains overhang): stocks trading ab | tried 3, accepted 0, best |IC| 0.0309
      notes: CGO was a repeat, volume-price tilt flips its residual in 2021 and trapped-volume share is short-only; capital-gains overhang is not a usable long signal.
  N245 (mutate, parent N4, round 25): Instead of how returns load on the market, how a stock's trading activity responds to the market state shows who trades  | tried 3, accepted 0, best |IC| 0.0131
      notes: Down-market DV share, down/up volume ratio and breadth-DV correlation all flip in 2021; trading-activity response to market state is regime dependent.
  N246 (mutate, parent N17, round 25): Instead of volume spikes against a stock's own baseline, cross-sectional attention jumps, meaning sudden rises in a stoc | tried 3, accepted 0, best |IC| 0.0358
      notes: Cross-sectional attention jumps have stable IC (0.02-0.05) but residuals flip in 2021 and the fade version is short-only; attention-rank jumps are absorbed by volume ratio features.
  N247 (mutate, parent N80, round 25): Instead of the cumulative long-run return, its split into overnight and intraday parts over half a year (tug of war) mat | tried 3, accepted 0, best |IC| 0.0070
      notes: Overnight cumulative and tug-of-war used an over-used sub-formula; intraday cumulative return is redundant (residual 0.0014 in 2021). Use log(close/open) only in new interactions.
  N248 (crossover, parent N4, round 25): Idiosyncratic risk means different things depending on whether it arrives with trading activity: idiosyncratic moves tha | tried 3, accepted 0, best |IC| 0.0056
      notes: Heavy-day idiosyncratic volatility is strong (0.044-0.053) but redundant with IDIO_VOL60; volume-idio-news correlations flip.
  N249 (crossover, parent N4, round 25): Long-run reversal works on the idiosyncratic part of past returns, the drift left after removing beta times the market,  | tried 3, accepted 0, best |IC| 0.0113
      notes: Lagged idiosyncratic and index-relative drifts flip; idiosyncratic volatility decay is strong but redundant. Beta-adjusting long-run reversal does not help.
  N250 (crossover, parent N17, round 25): The shape of the annual excess-return distribution is informative when tied to trading activity: lower tails formed on h | tried 3, accepted 0, best |IC| 0.0364
      notes: Heavy-day lower tail and tail fatness have stable IC but residuals flip; upper-tail DV share was a repeat. Annual distribution shape is saturated by ANNUAL_UPPER_TAIL250_NEG.
  N251 (explore, parent R, round 26): Persistent candle shadows over half a year reveal hidden supply and demand: long upper shadows mean rallies are repeated | tried 3, accepted 0, best |IC| 0.0388
      notes: Mean upper shadow is weak (0.010), mean lower shadow flips and shadow-tilt instability has a stable IC (0.036-0.044) but is short-only; half-year candle shadows do not pick winners.
  N252 (explore, parent R, round 26): Price impact per unit of traded value (Amihud illiquidity) and its changes measure liquidity risk, which is priced separ | tried 3, accepted 0, best |IC| 0.0074
      notes: Rank-based Amihud is weak (0.007); the Amihud shift has a stable IC (0.02-0.047) and Amihud instability is strong in 2019, but both residuals are near zero. Price impact is absorbed by volume and volatility features.
  N253 (explore, parent R, round 26): Serial correlation of returns over half a year measures price-discovery friction: positive autocorrelation means slow in | tried 3, accepted 0, best |IC| 0.0165
      notes: Return autocorrelation was a repeat with a weak long side, rank autocorrelation flips and weekly excess-return autocorrelation is weak (0.009); serial correlation over half a year carries no usable signal.
  N254 (explore, parent R, round 26): Coskewness, how a stock co-moves with large market moves of either sign, is priced: stocks that do well when the market  | tried 3, accepted 0, best |IC| 0.0082
      notes: Coskewness is weak but consistently negative (~0.008); excess-return/market-volatility and idio-variance/market-variance correlations flip. Coskewness proxies are too noisy at a 120-day window.
  N255 (mutate, parent N4, round 26): Instead of close-to-close loading on the market, the late-session price move (close versus VWAP) and its dependence on m | tried 3, accepted 0, best |IC| 0.0149
      notes: Late-session/market correlation has a stable IC (0.019-0.036) and good long side but zero residual (absorbed by CORR_INDEX120 and CLOSE_VWAP_GAP60_NEG); down-market late-day move flips and breadth beta is just below the threshold.
  N256 (mutate, parent N17, round 26): Instead of volume events, price breakout events (closes at a new 60-day high or low) and how often they occur over half  | tried 3, accepted 0, best |IC| 0.0108
      notes: New-high frequency, new-low frequency and their balance all flip sign in 2021 (positive in 2020); breakout frequency is regime dependent.
  N257 (mutate, parent N80, round 26): Instead of cumulative long-run reversal, return seasonality matters: a stock's excess return in the same calendar window | tried 3, accepted 0, best |IC| 0.0132
      notes: Annual seasonality in weekly excess returns flips; monthly and rank seasonality are positive in all years but weak (0.009-0.013). Seasonality exists faintly but is below the IC bar.
  N258 (crossover, parent N80, round 26): Long-run reversal measured with cross-sectional ranks, and the width of the annual rank distribution, separate structura | tried 3, accepted 0, best |IC| 0.0043
      notes: Long-lag rank mean, annual rank spread and rank-mean shift all have stable IC (0.017-0.037) but residuals below 0.005 or flipping; rank-based long-run reversal is absorbed by LAGGED_RANK_MEAN120 and RANK_RET_STD60_NEG.
  N259 (crossover, parent N17, round 26): Annual-scale attention events, the age of the year's volume climax, excess returns on record-volume days, and liquidity  | tried 3, accepted 0, best |IC| 0.0180
      notes: Climax age over a year is short-only, record-DV excess return has residuals that flip and dry-up loser flag flips; annual attention events add nothing beyond SPIKE_DAY_RET60.
  N260 (crossover, parent N4, round 26): The cross-sectional rank of a stock's beta-adjusted or volatility-scaled return, averaged and dispersed over half a year | tried 3, accepted 0, best |IC| 0.0365
      notes: Sharpe-rank mean and idiosyncratic rank mean flip in 2021 (strong 2020); idiosyncratic rank dispersion is stable (0.033-0.042) but short-only. Beta-adjusted rank aggregates do not pick winners.
  N261 (explore, parent R, round 27): Overnight gaps and what happens to them during the session reveal whether overnight news is confirmed by daytime traders | tried 3, accepted 0, best |IC| 0.0025
  N262 (explore, parent R, round 27): Behaviour on extreme market-breadth days reveals defensive quality: stocks that hold up when almost everything falls att | tried 3, accepted 0, best |IC| 0.0144
  N263 (explore, parent R, round 27): The persistence and floor of trading activity over a year measure how stable a stock's investor base is: steady, persist | tried 3, accepted 0, best |IC| 0.0041
  N264 (explore, parent R, round 27): Trend quality, how well the price follows a straight line over a long window and where it sits relative to that line, se | tried 3, accepted 0, best |IC| 0.0373
  N265 (mutate, parent N4, round 27): Instead of contemporaneous exposure to the market, the delay with which a stock incorporates market-wide news (lead-lag  | tried 3, accepted 0, best |IC| 0.0121
  N266 (mutate, parent N17, round 27): Instead of volume spikes, the timing of volume troughs relative to price troughs and the frequency of heavy-volume down  | tried 3, accepted 0, best |IC| 0.0105
  N267 (mutate, parent N80, round 27): Instead of reversal in price, long-horizon reversal in risk and attention matters: stocks whose liquidity and volatility | tried 3, accepted 0, best |IC| 0.0258
  N268 (crossover, parent N107, round 27): A thin annual upper tail and stable market exposure together identify steady, non-lottery stocks; the stability of the c | tried 3, accepted 0, best |IC| 0.0071
  N269 (crossover, parent N80, round 27): Long-run losers are good buys only when their cross-sectional rank behaviour is steady, and lagged quiet-day relative st | tried 3, accepted 0, best |IC| 0.0146
  N270 (crossover, parent N17, round 27): How a stock co-moves with the market specifically on its own heavy-volume days, and its beta on dry-up days, shows wheth | tried 3, accepted 0, best |IC| 0.0107

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((high - low) + (0.001 * close))
  (1.5 * ts_mean(volume, 60))
  (2 * ts_mean(volume, 60))
  (abs(returns) / (dollar_volume + 1))
  (delay(close, 20) < delay(close, 250))
  (open / delay(close, 1))
  (ts_mean(dollar_volume, 120) + 1)
  (volume < ts_mean(volume, 60))
  (volume > (1.5 * ts_mean(volume, 60)))
  (volume > (2 * ts_mean(volume, 60)))
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((volume + 1))
  ts_std((returns - mkt_ret), 120)

== Ledger: 810 candidates: unstable 304, redundant 215, weak 100, short_only 95, unoriginal 31, accepted 25, invalid 15, repeat 11, too_complex 6, empty 5, overused 3 ==

== Previous round (27) ==
  [N261] GAP_FILL_RATE120_NEG = -((ts_sum(where((open > (1.01 * delay(close, 1))), (low < delay(close, 1)), 0), 120) / (ts_sum((open > (1.01 * delay(close, 1))), 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0025, -0.0023, 0.0122]
  [N261] GAP_INTRADAY_CORR120 = ts_corr(((open - delay(close, 1)) / delay(close, 1)), ((close - open) / open), 120)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N261] GAP_DOWN_HOLD120 = (ts_sum(where((open < (0.99 * delay(close, 1))), ((close - open) / open), 0), 120) / (ts_sum((open < (0.99 * delay(close, 1))), 120) + 1))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N262] PANIC_DAY_EXRET250 = (ts_sum(where((mkt_breadth < 0.2), (returns - mkt_ret), 0), 250) / (ts_sum((mkt_breadth < 0.2), 250) + 1))  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [0.0037, 0.0346, 0.0048]
  [N262] EUPHORIA_DAY_EXRET250_NEG = -((ts_sum(where((mkt_breadth > 0.8), (returns - mkt_ret), 0), 250) / (ts_sum((mkt_breadth > 0.8), 250) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0089, 0.0262, 0.0018]
  [N262] INDEX_CRASH_EXRET250 = (ts_sum(where((index_ret < -0.02), (returns - index_ret), 0), 250) / (ts_sum((index_ret < -0.02), 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0081, 0.0275, -0.0012]
  [N263] VOL_AUTOCORR120 = ts_corr(volume, delay(volume, 1), 120)  -> redundant (residual IC [-0.0098, -0.0062, 0.0048] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0294, -0.0309, -0.0095]; long bp [17.9, 22.93, -0.78]; turnover 0.008
  [N263] DV_FLOOR_RATIO250 = (ts_quantile(dollar_volume, 250, 0.1) / (ts_quantile(dollar_volume, 250, 0.9) + 1))  -> redundant (residual IC [0.0183, -0.0042, -0.0121] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0485, 0.0403, 0.0087]; long bp [24.66, 23.7, -2.71]; turnover 0.001
  [N263] DV_TREND_SLOPE120_NEG = -((ts_slope(dollar_volume, 120) / (ts_mean(dollar_volume, 120) + 1)))  -> redundant (residual IC [0.002, 0.0029, 0.0074] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0235, 0.0252, 0.0562]; long bp [1.05, -0.47, 20.09]; turnover 0.002
  [N264] TREND_R2_SIGNED250 = (ts_rsquare(close, 250) * sign(ts_slope(close, 250)))  -> weak (mean |Rank IC| 0.0110 < 0.015); Rank IC [0.0023, 0.0289, 0.0018]
  [N264] TREND_RESI250_NEG = -((ts_resi(close, 250) / (ts_std(close, 250) + 1e-06)))  -> short_only (top-quintile excess {'y2019': 7.37, 'y2020': -20.38, 'y2021': 7.09} bp/day: no long-side signal); Rank IC [0.0448, 0.019, 0.048]; long bp [7.37, -20.38, 7.09]; turnover 0.026
  [N264] TREND_R2_RATIO60_250 = (ts_rsquare(close, 60) - ts_rsquare(close, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0045, -0.0185, 0.0152]
  [N265] LAG_MKT_CORR120 = ts_corr(returns, delay(mkt_ret, 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0133, -0.0149, 0.0087]
  [N265] LAG_INDEX_CORR250 = ts_corr(returns, delay(index_ret, 1), 250)  -> redundant (residual IC [0.0003, 0.0008, -0.0045] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0246, -0.0164, -0.005]; long bp [9.98, 12.32, 0.38]; turnover 0.005
  [N265] PRICE_DELAY_RATIO120 = ((ts_corr(returns, delay(mkt_ret, 1), 120) + ts_corr(returns, delay(mkt_ret, 2), 120)) / (abs(ts_corr(returns, mkt_ret, 120)) + 0.1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0216, -0.0198, 0.0051]
  [N266] DRYUP_AGE250 = ts_argmin(dollar_volume, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0079, -0.019, 0.0178]
  [N266] VOL_PRICE_BOTTOM_LAG120 = ((ts_argmin(volume, 120) - ts_argmin(close, 120)) / 120)  -> weak (mean |Rank IC| 0.0105 < 0.015); Rank IC [0.0012, 0.0265, 0.0038]
  [N266] DISTRIBUTION_DAYS120_NEG = -(ts_mean(where((volume > ts_mean(volume, 20)), (close < open), 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0108, -0.0031, 0.013]
  [N267] DV_YOY_NEG = -((ts_mean(dollar_volume, 60) / (delay(ts_mean(dollar_volume, 60), 180) + 1)))  -> short_only (top-quintile excess {'y2019': 14.35, 'y2020': -13.52, 'y2021': -2.6} bp/day: no long-side signal); Rank IC [0.0335, 0.0031, 0.0191]; long bp [14.35, -13.52, -2.6]; turnover 0.001
  [N267] RANGE_YOY_NEG = -((ts_mean((high / low), 60) / (delay(ts_mean((high / low), 60), 180) + 1e-06)))  -> short_only (top-quintile excess {'y2019': 11.39, 'y2020': -10.69, 'y2021': -8.76} bp/day: no long-side signal); Rank IC [0.0433, 0.0135, 0.0206]; long bp [11.39, -10.69, -8.76]; turnover 0.002
  [N267] VOL_TREND_SLOPE200_NEG = -((ts_slope(ts_std(returns, 20), 200) / (ts_mean(ts_std(returns, 20), 200) + 1e-06)))  -> redundant (residual IC [0.0032, -0.0066, 0.002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0206, 0.0077, 0.0347]; long bp [0.81, -10.91, 14.38]; turnover 0.001
  [N268] THIN_TAIL_X_STABLE_CORR = (rank(-(ts_quantile((returns - mkt_ret), 250, 0.95))) * rank(-(ts_std(ts_corr(returns, mkt_ret, 40), 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0078, 0.0011, -0.0052]
  [N268] DOWNSIDE_CORR250 = ts_corr(where((mkt_ret < 0), returns, 0), where((mkt_ret < 0), mkt_ret, 0), 250)  -> redundant (residual IC [-0.0115, -0.0023, -0.0074] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0268, 0.0202, 0.0243]; long bp [10.4, 0.46, 11.53]; turnover 0.003
  [N268] EXSKEW_X_CORR_STAB = (rank(-(ts_skew((returns - mkt_ret), 250))) * rank(-(ts_std(ts_corr(returns, index_ret, 40), 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0047, -0.0008, 0.0016]
  [N269] STEADY_LOSER_RANK = (rank(-(((delay(close, 20) / delay(close, 220)) - 1))) * rank(-(ts_std(rank(returns), 120))))  -> weak (mean |Rank IC| 0.0121 < 0.015); Rank IC [0.0115, 0.0212, 0.0035]
  [N269] RANK_INFO_RATIO_LAG120 = delay((ts_mean((rank(returns) - 0.5), 120) / (ts_std(rank(returns), 120) + 0.01)), 20)  -> weak (mean |Rank IC| 0.0146 < 0.015); Rank IC [-0.0112, -0.0076, -0.0249]
  [N269] QUIET20_RANK_MEAN_LAG = delay((ts_sum(where((volume < ts_mean(volume, 20)), rank(returns), 0), 120) / (ts_sum((volume < ts_mean(volume, 20)), 120) + 1)), 20)  -> redundant (residual IC [-0.0057, -0.0037, -0.0036] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0302, 0.0399, 0.0135]; long bp [2.28, 19.99, -3.92]; turnover 0.007
  [N270] HEAVY_DAY_MKT_CORR120 = ts_corr(where((volume > ts_mean(volume, 20)), returns, 0), where((volume > ts_mean(volume, 20)), mkt_ret, 0), 120)  -> redundant (residual IC [-0.0039, -0.0075, 0.0027] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0474, 0.0195, 0.0319]; long bp [14.42, -2.19, 19.83]; turnover 0.007
  [N270] SPIKE_AGE_X_INDEX_CORR = (rank(-(ts_argmax(volume, 60))) * rank(ts_corr(returns, index_ret, 60)))  -> unoriginal (structural similarity 1.00 with VOL_SPIKE_AGE60)
  [N270] DRYUP_DAY_BETA120 = (ts_cov(where((volume < ts_mean(volume, 20)), returns, 0), mkt_ret, 120) / (ts_cov(mkt_ret, mkt_ret, 120) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0165, -0.0254, 0.0097]

== Your task (round 28) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N80: Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives after a volume clim | factors: ['-(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))', 'where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)', '((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)']
   - 1 x crossover N4 x N107: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [Instead of the cumulative long-run return, the shape of the annual return distribution mat]
   - 1 x crossover N17 x N35: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Instead of the level of beta or idiosyncratic risk, the stability of market exposure and t]
   - 1 x crossover N107 x N169: [Instead of the cumulative long-run return, the shape of the annual return distribution mat] x [The dispersion of a stock's cross-sectional rank distribution and the stability of its mon]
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
