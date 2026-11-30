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
      notes: 52-week high proximity, high age and annual range position all flip sign (positive only in 2020); anchoring on the annual high is regime dependent in CSI 1000.
  N272 (explore, parent R, round 28): The volatility term structure (current volatility relative to the stock's own annual norm) marks regime shifts: compress | tried 3, accepted 0, best |IC| 0.0394
      notes: Volatility and range term structures have stable negative IC (0.02-0.05) but are short-only in every form; volatility regime shifts flag losers, not winners.
  N273 (explore, parent R, round 28): Listing age is a firm-maturity signal: recently listed stocks in China carry IPO-premium overvaluation that decays for y | tried 3, accepted 0, best |IC| 0.0141
      notes: Log age is weak (0.014) though positive each year; young-stock drawdown and youth x lottery flip. Listing age is not a usable standalone signal.
  N274 (explore, parent R, round 28): Where the open sits inside the day's bar shows who controls the session: stocks that frequently open at the day's high a | tried 3, accepted 0, best |IC| 0.0036
      notes: Open-at-high/low frequencies and open-location asymmetry are weak or flip; where the open sits in the bar carries no signal.
  N275 (mutate, parent N4, round 28): Instead of return beta, exposure to market volatility (how a stock's intraday range and absolute moves rise with market  | tried 3, accepted 0, best |IC| 0.0085
      notes: Range/absolute-return correlation with market volatility has positive IC every year (0.017-0.043) but residuals flip in 2021; volatility-exposure is absorbed by CORR_INDEX120.
  N276 (mutate, parent N17, round 28): Instead of volume events, range-compression events (narrow-range bars and volatility squeezes) mark coiled supply and de | tried 3, accepted 0, best |IC| 0.0389
      notes: Squeeze rank is strong (0.03-0.056) but short-only; narrow-range frequency and squeeze x trend flip. Range compression flags losers only.
  N277 (mutate, parent N80, round 28): Instead of the cumulative long-run return, the width of the annual price span and the order of the year's peak and troug | tried 3, accepted 0, best |IC| 0.0049
      notes: Annual span is stable (0.03) but redundant with volatility features; span ratio and peak/trough order flip. Annual price span adds nothing.
  N278 (crossover, parent N4, round 28): Market exposure is asymmetric across the tails of the market distribution: stocks that lose little on the market's worst | tried 3, accepted 0, best |IC| 0.0122
      notes: Excess returns in market tails and up/down beta asymmetry all flip; tail-conditional market exposure is regime dependent.
  N279 (crossover, parent N17, round 28): Whether a stock's trading activity is driven by the market or by its own news, and how stable that driver is, separates  | tried 3, accepted 0, best |IC| 0.0180
      notes: Volume/market-move correlation is short-only, its stability is weak and attention-decouple correlation flips; market-driven trading activity is not a long signal.
  N280 (crossover, parent N107, round 28): The annual distribution of a stock's cross-sectional standing at weekly and monthly scales reveals lottery behaviour tha | tried 3, accepted 0, best |IC| 0.0104
      notes: Best-month rank and extreme-rank balance flip, weekly rank skew is weak (0.010); weekly/monthly rank distribution shape is saturated by existing rank factors.
  N281 (explore, parent R, round 29): Within CSI 1000, the cap-weighted index minus the equal-weighted pool return is a large-versus-small style factor; a sto | tried 3, accepted 0, best |IC| 0.0100
      notes: Size-spread correlation, beta and correlation shift are positive in 2019-2020 and flip in 2021; exposure to the large-vs-small style inside CSI 1000 is regime dependent.
  N282 (explore, parent R, round 29): Liquidity depth shows up in how much volume a stock absorbs on days its price barely moves; stocks that trade heavily wi | tried 3, accepted 0, best |IC| 0.0390
      notes: Tiny-move volume share and sticky-day frequency have stable IC (0.018-0.048) but negative long side every year; up-DV share is redundant. Low-impact trading flags losers only.
  N283 (explore, parent R, round 29): Day-over-day bar relations (closing beyond the previous day's high or low, inside days) measure whether price moves are  | tried 3, accepted 0, best |IC| 0.0074
      notes: Follow-through balance and inside-day frequency flip, down-break recovery is weak (0.007); day-over-day bar relations carry no signal.
  N284 (explore, parent R, round 29): The annual-scale relation between where a stock closes in its bar, its returns and abnormal volume reveals whether heavy | tried 3, accepted 0, best |IC| 0.0106
      notes: CLV-volume correlation is redundant, downside volume elasticity weak (0.011) and the 250-day rank correlation exceeded the look-back limit; annual close-location/volume relations add nothing.
  N285 (mutate, parent N4, round 29): Instead of daily return beta, market synchronicity measured by sign agreement, cross-sectional rank response to breadth  | tried 3, accepted 0, best |IC| 0.0096
      notes: Sign agreement has a usable raw IC but residuals flip, rank/breadth correlation flips and the weekly index correlation was invalid; synchronicity is absorbed by CORR_INDEX120.
  N286 (mutate, parent N17, round 29): Instead of discrete volume spikes, the concentration of trading across days (how unevenly volume is spread over a quarte | tried 3, accepted 0, best |IC| 0.0269
      notes: Volume HHI is strong in 2019-2020 (0.04) but residual is ~0, top-day DV share flips in 2021 and median/mean was a repeat; volume concentration is absorbed by volume-ratio features.
  N287 (mutate, parent N80, round 29): Instead of the cumulative long-run return, the consistency and acceleration of the annual price path matter: how often m | tried 3, accepted 0, best |IC| 0.0110
      notes: Monthly win frequency flips, half-year acceleration is redundant and the below-MA frequency was invalid (370-day look-back); annual path consistency adds nothing.
  N288 (crossover, parent N107, round 29): The scale-free shape of the annual excess-return distribution and the floor and stability of market correlation over a y | tried 3, accepted 0, best |IC| 0.0279
      notes: Upper-tail/dispersion was a repeat and both correlation floor and instability forms broke the 252-day look-back; nested windows must stay within 252.
  N289 (crossover, parent N107, round 29): Robust location and upper-tail shape of a stock's annual cross-sectional rank distribution separate typical-day strength | tried 3, accepted 0, best |IC| 0.0046
      notes: Annual median rank and rank upper excess have stable raw IC but residuals flip in 2021; annual rank-distribution shape is saturated by existing rank factors.
  N290 (crossover, parent N80, round 29): Long-run losers are good buys only if their annual excess-return distribution has no lottery tail, and the lower tail of | tried 3, accepted 0, best |IC| 0.0028
      notes: Thin-tail loser was a structural copy of ANNUAL_UPPER_TAIL250_NEG, lagged lower tail is redundant with weak long side, quiet lower tail invalid; loser x tail ideas are exhausted.
  N291 (explore, parent R, round 30): Failed limit attempts (stocks that spike near the limit intraday but cannot close there) and limit-down events mark spec | tried 3, accepted 0, best |IC| 0.0297
  N292 (explore, parent R, round 30): Where volume actually traded inside the daily bar (VWAP relative to the bar midpoint and the open) shows whether the day | tried 3, accepted 0, best |IC| 0.0128
  N293 (explore, parent R, round 30): The split of price variation between overnight and the trading session measures how much information arrives through ret | tried 3, accepted 0, best |IC| 0.0136
  N294 (explore, parent R, round 30): Path efficiency (net move divided by total distance travelled) separates orderly informed trends from noisy back-and-for | tried 3, accepted 0, best |IC| 0.0139
  N295 (mutate, parent N4, round 30): Instead of the level of beta or idiosyncratic risk, the asymmetry of the excess-return distribution (downside versus ups | tried 3, accepted 0, best |IC| 0.0257
  N296 (mutate, parent N17, round 30): Instead of discrete spikes against a quarterly baseline, the decay of attention after a volume climax, shifts in a stock | tried 3, accepted 0, best |IC| 0.0371
  N297 (mutate, parent N80, round 30): Instead of the raw long-run return, the capital gain or loss of the average holder relative to a volume-weighted cost ba | tried 3, accepted 0, best |IC| 0.0160
  N298 (crossover, parent N4, round 30): Idiosyncratic risk splits into a part realised on quiet days and a part realised on heavy-volume event days; only event- | tried 3, accepted 0, best |IC| 0.0032
  N299 (crossover, parent N80, round 30): Long-run reversal should be measured on the idiosyncratic component and conditioned on market linkage: stocks that fell  | tried 3, accepted 0, best |IC| 0.0009
  N300 (crossover, parent N4, round 30): The stability of market exposure at monthly scale and the dispersion of cross-sectional standing on falling-market days  | tried 3, accepted 0, best |IC| 0.0048

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  (1.5 * ts_mean(volume, 60))
  (2 * ts_mean(volume, 60))
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  (ts_sum(volume, 250) + 1)
  (volume / ts_mean(volume, 20))
  (volume < ts_mean(volume, 60))
  (volume > (1.5 * ts_mean(volume, 60)))
  (volume > (2 * ts_mean(volume, 60)))
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  ts_corr(returns, mkt_ret, 20)
  ts_std((returns - mkt_ret), 120)

== Ledger: 900 candidates: unstable 338, redundant 238, weak 110, short_only 104, unoriginal 33, accepted 25, invalid 22, repeat 15, too_complex 7, empty 5, overused 3 ==

== Previous round (30) ==
  [N291] BROKEN_LIMIT_FREQ120_NEG = -(ts_sum(((high > (1.095 * delay(close, 1))) * (1 - limit_up)), 120))  -> redundant (residual IC [-0.0005, 0.0016, -0.0022] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0355, 0.0395, 0.0341]; long bp [11.57, 9.99, 0.6]; turnover 0.005
  [N291] LIMITDOWN_COUNT250_NEG = -(ts_sum(limit_down, 250))  -> repeat (already tested in an earlier round); Rank IC [0.0309, 0.0409, 0.0173]; long bp [-0.36, -4.23, 96.14]; turnover 0.003
  [N291] POST_LIMITUP_FOLLOW120 = ts_sum(where((delay(limit_up, 1) > 0), (returns - mkt_ret), 0), 120)  -> short_only (top-quintile excess {'y2019': -4.72, 'y2020': -13.59, 'y2021': -0.15} bp/day: no long-side signal); Rank IC [-0.0219, -0.0122, -0.0212]; long bp [-4.72, -13.59, -0.15]; turnover 0.014
  [N292] VWAP_BAR_TILT60_NEG = -(ts_mean(((vwap - ((high + low) / 2)) / max((high - low), (0.002 * close))), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.001, -0.002, 0.0222]
  [N292] OPEN_VWAP_DRIFT60 = ts_mean(((vwap - open) / open), 60)  -> redundant (residual IC [0.0019, 0.0025, 0.0039] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0437, -0.0296, -0.0513]; long bp [6.27, -6.1, 9.7]; turnover 0.015
  [N292] VWAP_TILT_INSTAB120_NEG = -(ts_std(((vwap - ((high + low) / 2)) / max((high - low), (0.002 * close))), 120))  -> weak (mean |Rank IC| 0.0128 < 0.015); Rank IC [0.0086, 0.0052, 0.0247]
  [N293] OVERNIGHT_VOL_SHARE60_NEG = -((ts_std((log(open) - log(delay(close, 1))), 60) / (ts_std((log(close) - log(open)), 60) + 1e-06)))  -> weak (mean |Rank IC| 0.0136 < 0.015); Rank IC [0.0248, 0.008, 0.0079]
  [N293] OVERNIGHT_CUM60_NEG = -(ts_sum((log(open) - log(delay(close, 1))), 60))  -> weak (mean |Rank IC| 0.0134 < 0.015); Rank IC [-0.0165, -0.015, -0.0087]
  [N293] OVERNIGHT_INTRADAY_CORR120_NEG = -(ts_corr((log(open) - log(delay(close, 1))), (log(close) - log(open)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0143, -0.0014, 0.0051]
  [N294] PATH_EFFICIENCY120 = ((close - delay(close, 120)) / (ts_sum(abs((close - delay(close, 1))), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0248, 0.0161, -0.0331]
  [N294] VWAP_EFFICIENCY60 = ((vwap - delay(vwap, 60)) / (ts_sum(abs(delta(vwap, 1)), 60) + 1e-06))  -> redundant (residual IC [-0.0009, 0.009, -0.0012] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0378, -0.0078, -0.0505]; long bp [9.99, -21.09, 13.14]; turnover 0.019
  [N294] CHOP_EFFICIENCY20_NEG = -((abs((close - delay(close, 20))) / (ts_sum(abs(delta(close, 1)), 20) + 1e-06)))  -> redundant (residual IC [-0.0039, 0.0037, 0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0353, 0.021, 0.0129]; long bp [18.11, 14.04, 14.28]; turnover 0.196
  [N295] IDIO_SEMIVOL_RATIO120 = (ts_std(min((returns - mkt_ret), 0), 120) / (ts_std(max((returns - mkt_ret), 0), 120) + 1e-06))  -> repeat (already tested in an earlier round); Rank IC [0.0345, 0.0073, 0.0353]; long bp [9.75, -18.28, 16.98]; turnover 0.014
  [N295] MEAN_MEDIAN_GAP120_NEG = -((ts_mean((returns - mkt_ret), 120) - ts_median((returns - mkt_ret), 120)))  -> redundant (residual IC [-0.0003, -0.0055, 0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0478, 0.0364, 0.043]; long bp [12.36, -0.02, 15.12]; turnover 0.016
  [N295] DOWN_MARKET_RANK_MEAN120 = (ts_sum(where((mkt_ret < 0), rank(returns), 0), 120) / (ts_sum((mkt_ret < 0), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.007, 0.0407, -0.0091]
  [N296] VOLUME_AFTERGLOW_NEG = -((ts_mean(volume, 10) / (ts_max(volume, 60) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0238, -0.005, 0.021]
  [N296] DV_RANK_SHIFT20_120_NEG = -((ts_mean(rank(dollar_volume), 20) - ts_mean(rank(dollar_volume), 120)))  -> short_only (top-quintile excess {'y2019': 1.84, 'y2020': -18.03, 'y2021': 8.2} bp/day: no long-side signal); Rank IC [0.0355, 0.0209, 0.055]; long bp [1.84, -18.03, 8.2]; turnover 0.004
  [N296] QUIET_BASE_BREAKOUT = where((delay(ts_mean(volume, 20), 5) < (0.7 * ts_mean(volume, 120))), ts_sum((returns - mkt_ret), 5), 0)  -> weak (mean |Rank IC| 0.0144 < 0.015); Rank IC [-0.0184, -0.0107, -0.014]
  [N297] CGO250 = ((close / (ts_sum((vwap * volume), 250) / (ts_sum(volume, 250) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0312, 0.0125, -0.0292]
  [N297] COST_BASIS_SHIFT60_250 = (((ts_sum((vwap * volume), 60) / (ts_sum(volume, 60) + 1)) / (ts_sum((vwap * volume), 250) / (ts_sum(volume, 250) + 1))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0015, 0.0238, -0.0097]
  [N297] CGO_DV120 = (((close * ts_sum(volume, 120)) / (ts_sum(dollar_volume, 120) + 1)) - 1)  -> redundant (residual IC [-0.0032, 0.0094, -0.0078] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0445, -0.0021, -0.0461]; long bp [13.1, -22.38, 16.21]; turnover 0.018
  [N298] QUIET_IDIO_VOL120_NEG = -(ts_std(where((volume < (0.8 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 120))  -> redundant (residual IC [-0.0007, 0.0045, -0.0134] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0309, 0.0338, 0.0038]; long bp [1.73, 14.1, -15.09]; turnover 0.002
  [N298] SPIKE_IDIO_VAR_SHARE120 = (ts_std(where((volume > (1.3 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 120) / (ts_std((returns - mkt_ret), 120) + 1e-06))  -> redundant (residual IC [-0.0044, 0.0078, -0.0067] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0255, -0.0165, -0.036]; long bp [8.81, 3.52, 20.21]; turnover 0.005
  [N298] SPIKE_DIRECTION_CONSIST120 = ts_mean(where((volume > (1.3 * ts_mean(volume, 60))), sign((returns - mkt_ret)), 0), 120)  -> redundant (residual IC [0.0004, 0.0035, 0.0036] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0261, -0.0086, -0.0223]; long bp [2.96, -8.29, 6.63]; turnover 0.01
  [N299] IDIO_LONG_REVERSAL120 = -(delay(ts_sum((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 120), 20))  -> too_complex (size 23 / depth 10)
  [N299] SYSTEMATIC_LOSER_REBOUND = where((ts_corr(returns, index_ret, 120) > 0.5), -(((delay(close, 20) / delay(close, 220)) - 1)), 0)  -> unoriginal (structural similarity 1.00 with CORR_INDEX120)
  [N299] IR_SCALED_REVERSAL120 = -((delay(ts_sum((returns - mkt_ret), 120), 20) / (ts_std((returns - mkt_ret), 120) + 1e-06)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0015, -0.0125, 0.0166]
  [N300] MONTHLY_BETA_INSTAB120_NEG = -(ts_std((ts_cov(returns, mkt_ret, 20) / ((ts_std(mkt_ret, 20) * ts_std(mkt_ret, 20)) + 1e-12)), 120))  -> redundant (residual IC [-0.0036, -0.0056, 0.0023] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0315, 0.0243, 0.034]; long bp [2.02, -0.99, -0.49]; turnover 0.001
  [N300] MONTHLY_RANK_MKT_CORR120 = ts_corr(ts_mean(rank(returns), 20), ts_mean(mkt_ret, 20), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0047, -0.0056, 0.0039]
  [N300] DOWN_DAY_RANK_DISP120_NEG = -(ts_mean(where((mkt_ret < 0), abs((rank(returns) - 0.5)), 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0002, 0.0305, -0.0163]

== Your task (round 31) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N80: Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives after a volume clim | factors: ['-(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))', 'where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)', '((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)']
   - 1 x crossover N107 x N169: [Instead of the cumulative long-run return, the shape of the annual return distribution mat] x [The dispersion of a stock's cross-sectional rank distribution and the stability of its mon]
   - 1 x crossover N17 x N107: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Instead of the cumulative long-run return, the shape of the annual return distribution mat]
   - 1 x crossover N17 x N35: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Instead of the level of beta or idiosyncratic risk, the stability of market exposure and t]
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
