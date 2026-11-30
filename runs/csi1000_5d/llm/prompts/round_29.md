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
      notes: Gap-fill rate flips in 2021 and both gap/intraday forms were judged identical to ROC0; overnight-gap structure collapses onto the open-close body and carries no separate signal.
  N262 (explore, parent R, round 27): Behaviour on extreme market-breadth days reveals defensive quality: stocks that hold up when almost everything falls att | tried 3, accepted 0, best |IC| 0.0144
      notes: Panic-day excess return is positive in all three years but weak (0.004-0.035, mean 0.014); euphoria-day and index-crash versions flip. Defensive behaviour on extreme days is real only in 2020.
  N263 (explore, parent R, round 27): The persistence and floor of trading activity over a year measure how stable a stock's investor base is: steady, persist | tried 3, accepted 0, best |IC| 0.0041
      notes: Volume autocorrelation, DV floor ratio and DV trend slope have usable raw IC (up to 0.056) but residuals flip or sit below 0.005; persistence of trading activity is absorbed by volume and DV-level features.
  N264 (explore, parent R, round 27): Trend quality, how well the price follows a straight line over a long window and where it sits relative to that line, se | tried 3, accepted 0, best |IC| 0.0373
      notes: Signed trend R2 is weak and R2 ratio flips; the detrended residual has strong IC (0.019-0.048) but is short-only (2020 long side -20 bp). Trend quality flags losers, not winners.
  N265 (mutate, parent N4, round 27): Instead of contemporaneous exposure to the market, the delay with which a stock incorporates market-wide news (lead-lag  | tried 3, accepted 0, best |IC| 0.0121
      notes: Lagged market/index correlations and the price-delay ratio either flip in 2021 or have zero residual; lead-lag market response is not a stable long signal in CSI 1000.
  N266 (mutate, parent N17, round 27): Instead of volume spikes, the timing of volume troughs relative to price troughs and the frequency of heavy-volume down  | tried 3, accepted 0, best |IC| 0.0105
      notes: Dry-up age flips, volume-vs-price bottom lag is weak (0.011) and heavy-volume down-day frequency flips; timing of volume troughs adds nothing.
  N267 (mutate, parent N80, round 27): Instead of reversal in price, long-horizon reversal in risk and attention matters: stocks whose liquidity and volatility | tried 3, accepted 0, best |IC| 0.0258
      notes: DV and range year-over-year shifts have positive IC but are short-only; volatility trend slope is redundant. Long-horizon reversal in risk/attention does not pick winners.
  N268 (crossover, parent N107, round 27): A thin annual upper tail and stable market exposure together identify steady, non-lottery stocks; the stability of the c | tried 3, accepted 0, best |IC| 0.0071
      notes: Rank products of thin tail and correlation stability flip around zero; downside correlation is stable (0.020-0.027) but redundant with CORR_INDEX120. Multiplying two library ideas destroys their signal.
  N269 (crossover, parent N80, round 27): Long-run losers are good buys only when their cross-sectional rank behaviour is steady, and lagged quiet-day relative st | tried 3, accepted 0, best |IC| 0.0146
      notes: Steady-loser product and lagged rank information ratio are weak (0.012-0.015); quiet-day rank mean with a 20-day baseline is redundant with QUIET_DAY_RANK_MEAN120.
  N270 (crossover, parent N17, round 27): How a stock co-moves with the market specifically on its own heavy-volume days, and its beta on dry-up days, shows wheth | tried 3, accepted 0, best |IC| 0.0107
      notes: Heavy-day market correlation is stable but redundant (residual flips in 2021), spike-age x correlation is a copy of VOL_SPIKE_AGE60 and dry-up-day beta flips; conditional market co-movement is saturated.
  N271 (explore, parent R, round 28): Investors anchor on the 52-week high and low: stocks near their annual high are under-reacted to good news, and the timi | tried 3, accepted 0, best |IC| 0.0102
  N272 (explore, parent R, round 28): The volatility term structure (current volatility relative to the stock's own annual norm) marks regime shifts: compress | tried 3, accepted 0, best |IC| 0.0394
  N273 (explore, parent R, round 28): Listing age is a firm-maturity signal: recently listed stocks in China carry IPO-premium overvaluation that decays for y | tried 3, accepted 0, best |IC| 0.0141
  N274 (explore, parent R, round 28): Where the open sits inside the day's bar shows who controls the session: stocks that frequently open at the day's high a | tried 3, accepted 0, best |IC| 0.0036
  N275 (mutate, parent N4, round 28): Instead of return beta, exposure to market volatility (how a stock's intraday range and absolute moves rise with market  | tried 3, accepted 0, best |IC| 0.0085
  N276 (mutate, parent N17, round 28): Instead of volume events, range-compression events (narrow-range bars and volatility squeezes) mark coiled supply and de | tried 3, accepted 0, best |IC| 0.0389
  N277 (mutate, parent N80, round 28): Instead of the cumulative long-run return, the width of the annual price span and the order of the year's peak and troug | tried 3, accepted 0, best |IC| 0.0049
  N278 (crossover, parent N4, round 28): Market exposure is asymmetric across the tails of the market distribution: stocks that lose little on the market's worst | tried 3, accepted 0, best |IC| 0.0122
  N279 (crossover, parent N17, round 28): Whether a stock's trading activity is driven by the market or by its own news, and how stable that driver is, separates  | tried 3, accepted 0, best |IC| 0.0180
  N280 (crossover, parent N107, round 28): The annual distribution of a stock's cross-sectional standing at weekly and monthly scales reveals lottery behaviour tha | tried 3, accepted 0, best |IC| 0.0104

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
  log((high / low))
  ts_corr(returns, mkt_ret, 20)

== Ledger: 840 candidates: unstable 320, redundant 220, weak 104, short_only 100, unoriginal 31, accepted 25, invalid 15, repeat 11, too_complex 6, empty 5, overused 3 ==

== Previous round (28) ==
  [N271] HIGH52_PROXIMITY = (close / ts_max(high, 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0056, 0.0313, -0.0085]
  [N271] ANNUAL_HIGH_AGE250 = ts_argmax(high, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0119, 0.0135, -0.0002]
  [N271] ANNUAL_RANGE_POSITION = ((close - ts_min(low, 250)) / ((ts_max(high, 250) - ts_min(low, 250)) + (0.001 * close)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0199, 0.0162, -0.0268]
  [N272] VOL_TERM20_250 = (ts_std(returns, 20) / (ts_std(returns, 250) + 1e-06))  -> short_only (top-quintile excess {'y2019': -12.38, 'y2020': -15.17, 'y2021': 1.81} bp/day: no long-side signal); Rank IC [-0.0322, -0.0216, -0.0471]; long bp [-12.38, -15.17, 1.81]; turnover 0.028
  [N272] RANGE_TERM20_250 = (ts_mean(log((high / low)), 20) / (ts_mean(log((high / low)), 250) + 1e-06))  -> short_only (top-quintile excess {'y2019': -4.21, 'y2020': -21.08, 'y2021': -1.53} bp/day: no long-side signal); Rank IC [-0.0452, -0.0218, -0.0513]; long bp [-4.21, -21.08, -1.53]; turnover 0.009
  [N272] VOL_REGIME_RANK220 = ts_rank(ts_std(returns, 20), 220)  -> short_only (top-quintile excess {'y2019': -1.93, 'y2020': -14.11, 'y2021': -3.68} bp/day: no long-side signal); Rank IC [-0.044, -0.0212, -0.0423]; long bp [-1.93, -14.11, -3.68]; turnover 0.036
  [N273] LOG_AGE = log((age + 1))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0068, 0.0107, 0.0248]
  [N273] YOUNG_STOCK_DRAWDOWN = where((age < 750), (close / ts_max(close, 250)), 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0109, -0.0088, 0.0183]
  [N273] YOUTH_X_LOTTERY = (rank(-(log((age + 1)))) * rank(ts_max(returns, 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0048, 0.0015, -0.0036]
  [N274] OPEN_AT_HIGH_FREQ120 = ts_mean((open > (0.998 * high)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0061, -0.0081, 0.012]
  [N274] OPEN_AT_LOW_FREQ120 = ts_mean((open < (1.002 * low)), 120)  -> weak (mean |Rank IC| 0.0036 < 0.015); Rank IC [0.0061, 0.0041, 0.0006]
  [N274] INTRADAY_ASYM_RANK120 = ts_mean((rank(log((high / open))) - rank(log((open / low)))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0005, 0.0114, -0.0099]
  [N275] RANGE_MKTVOL_CORR120 = ts_corr(log((high / low)), abs(mkt_ret), 120)  -> redundant (residual IC [0.0129, 0.0115, -0.003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.043, 0.0172, 0.0192]; long bp [15.04, -7.78, 5.68]; turnover 0.008
  [N275] ABSRET_INDEX_VOL_CORR250 = ts_corr(abs(returns), abs(index_ret), 250)  -> redundant (residual IC [0.0062, 0.0004, 0.0024] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0393, 0.0192, 0.0216]; long bp [10.51, -6.3, 8.3]; turnover 0.003
  [N275] RANGE_BREADTH_CORR120 = ts_corr(log((high / low)), abs((mkt_breadth - 0.5)), 120)  -> redundant (residual IC [0.0133, 0.0126, -0.0005] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0434, 0.0178, 0.025]; long bp [19.77, 1.17, 1.35]; turnover 0.008
  [N276] NARROW_RANGE_FREQ60 = ts_mean(((high / low) < delay(ts_min((high / low), 7), 1)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0112, -0.0102, 0.0033]
  [N276] SQUEEZE_RANK120 = ts_rank(ts_mean(log((high / low)), 5), 120)  -> short_only (top-quintile excess {'y2019': 0.92, 'y2020': -11.23, 'y2021': -10.99} bp/day: no long-side signal); Rank IC [-0.0556, -0.0296, -0.0316]; long bp [0.92, -11.23, -10.99]; turnover 0.094
  [N276] SQUEEZE_X_TREND20 = where((ts_mean(log((high / low)), 5) < ts_quantile(log((high / low)), 120, 0.2)), ((close / delay(close, 20)) - 1), 0)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0068, 0.0058, -0.0003]
  [N277] ANNUAL_SPAN250_NEG = -(log((ts_max(high, 250) / ts_min(low, 250))))  -> redundant (residual IC [0.0007, -0.0052, 0.003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0295, 0.0304, 0.0357]; long bp [-5.16, 5.74, 5.24]; turnover 0.001
  [N277] SPAN_RATIO60_250 = (log((ts_max(high, 60) / ts_min(low, 60))) / (log((ts_max(high, 250) / ts_min(low, 250))) + 1e-06))  -> redundant (residual IC [0.0048, -0.0056, 0.0052] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0183, -0.0213, -0.0063]; long bp [2.1, 13.16, -9.9]; turnover 0.008
  [N277] PEAK_TROUGH_ORDER250 = sign((ts_argmin(low, 250) - ts_argmax(high, 250)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0016, -0.0142, 0.001]
  [N278] MKT_LOWER_TAIL_EXRET120 = (ts_sum(where((mkt_ret < ts_quantile(mkt_ret, 120, 0.1)), (returns - mkt_ret), 0), 120) / (ts_sum((mkt_ret < ts_quantile(mkt_ret, 120, 0.1)), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0043, 0.0278, -0.0138]
  [N278] MKT_UPPER_TAIL_EXRET120 = (ts_sum(where((mkt_ret > ts_quantile(mkt_ret, 120, 0.9)), (returns - mkt_ret), 0), 120) / (ts_sum((mkt_ret > ts_quantile(mkt_ret, 120, 0.9)), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0028, -0.0229, -0.0165]
  [N278] UPDOWN_BETA_ASYM250 = (ts_cov(returns, max(mkt_ret, 0), 250) / (abs(ts_cov(returns, min(mkt_ret, 0), 250)) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0229, -0.01, 0.0077]
  [N279] VOL_MKTMOVE_CORR120 = ts_corr(volume, abs(mkt_ret), 120)  -> short_only (top-quintile excess {'y2019': 12.53, 'y2020': -9.74, 'y2021': -9.58} bp/day: no long-side signal); Rank IC [0.0434, 0.0099, 0.0008]; long bp [12.53, -9.74, -9.58]; turnover 0.009
  [N279] VOL_MKTMOVE_CORR_STAB120_NEG = -(ts_std(ts_corr(volume, abs(mkt_ret), 20), 120))  -> weak (mean |Rank IC| 0.0096 < 0.015); Rank IC [0.013, 0.0095, 0.0063]
  [N279] ATTENTION_DECOUPLE_CORR120 = ts_corr((ts_mean(volume, 5) / ts_mean(volume, 60)), ts_corr(returns, mkt_ret, 20), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0162, 0.0279, -0.0063]
  [N280] BEST_MONTH_RANK230_NEG = -(ts_max(ts_mean(rank(returns), 20), 230))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0052, 0.0, 0.0124]
  [N280] WEEKLY_RANK_SKEW240_NEG = -(ts_skew(ts_mean(rank(returns), 5), 240))  -> weak (mean |Rank IC| 0.0104 < 0.015); Rank IC [0.0099, 0.0191, 0.0022]
  [N280] EXTREME_RANK_BALANCE250 = (ts_mean((rank(returns) > 0.95), 250) - ts_mean((rank(returns) < 0.05), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0145, 0.022, -0.0083]

== Your task (round 29) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N80: Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives after a volume clim | factors: ['-(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))', 'where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)', '((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)']
   - 1 x crossover N107 x N35: [Instead of the cumulative long-run return, the shape of the annual return distribution mat] x [Instead of the level of beta or idiosyncratic risk, the stability of market exposure and t]
   - 1 x crossover N107 x N169: [Instead of the cumulative long-run return, the shape of the annual return distribution mat] x [The dispersion of a stock's cross-sectional rank distribution and the stability of its mon]
   - 1 x crossover N80 x N107: [Long-run reversal is cleanest in the drift accumulated without attention events, and annua] x [Instead of the cumulative long-run return, the shape of the annual return distribution mat]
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
