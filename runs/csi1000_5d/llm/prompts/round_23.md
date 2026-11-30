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

== Library: 44 factors in 32 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N181 (explore, parent R, round 19): The frequency with which a stock beats the market (win rate), as opposed to the size of its excess return, measures stea | tried 3, accepted 0, best |IC| 0.0143
      notes: Win-rate versus market or index flips sign across years (2020 positive, 2019/2021 negative or near zero); the frequency of beating the market is not a stable signal.
  N182 (explore, parent R, round 19): A stock's cross-sectional liquidity rank relative to its cross-sectional movement rank over months measures how much tra | tried 3, accepted 0, best |IC| 0.0386
      notes: Liquidity-minus-movement rank depth is weak (0.007); the upper quantile of absolute-return rank and the depth shift have stable IC (0.02-0.04) but are short-only. They identify losers, not winners.
  N183 (explore, parent R, round 19): Where the close lands within the daily range, ranked across stocks and averaged over months, measures persistent end-of- | tried 3, accepted 0, best |IC| 0.0112
      notes: Close-location rank mean and its lag flip sign; close-location rank instability has a stable IC and long side but the residual is not significant (redundant with Alpha158 candle features).
  N184 (explore, parent R, round 19): The average pain of being under water (depth and duration of drawdowns over months), rather than the worst drawdown, mea | tried 3, accepted 0, best |IC| 0.0197
      notes: The ulcer index came out empty and pain-to-gain was too complex (depth 9); under-water time flips in 2021. Drawdown-duration measures are regime-dependent.
  N185 (mutate, parent N4, round 19): Instead of how close-to-close returns load on the market, the cross-sectional rank of the intraday session return (open  | tried 3, accepted 0, best |IC| 0.0336
      notes: Intraday-session rank mean flips; rank std and low quantile have stable IC (0.024-0.042) but are short-only. Stability of the intraday rank only flags losers.
  N186 (mutate, parent N17, round 19): Instead of volume events, price-level events (new 60-day highs and lows) and their frequency over half a year mark discr | tried 3, accepted 0, best |IC| 0.0138
      notes: 60-day new-high and new-low frequencies and the lagged net breakout all flip in 2021 after a positive 2020; price-level breakout events are regime-dependent.
  N187 (mutate, parent N80, round 19): Instead of the cumulative long-run return, how often a stock sat in the extreme top or bottom of the daily cross-section | tried 3, accepted 0, best |IC| 0.0085
      notes: Lagged top-tail frequency came out empty (constant); bottom-tail frequency and tail balance flip in 2021. Extreme cross-sectional rank frequencies add nothing.
  N188 (crossover, parent N4, round 19): The shape of the annual excess-return distribution scaled by total risk (tails per unit of volatility) separates idiosyn | tried 3, accepted 0, best |IC| 0.0128
      notes: The vol-scaled annual upper tail has a strong IC (0.024-0.054) but the residual flips (absorbed by ANNUAL_UPPER_TAIL250_NEG); the lower tail is weak and the tail asymmetry is redundant.
  N189 (crossover, parent N17, round 19): The stability of a stock's attention (monthly abnormal-volume rank) and of its return rank on attention days identifies  | tried 3, accepted 0, best |IC| 0.0107
      notes: Attention-rank instability flips, attention-day rank mean is weak, and attention-day rank std is a strong IC but redundant with RANK_RET_STD60_NEG; attention conditioning adds no new signal here.
  N190 (crossover, parent N17, round 19): Whether a stock's trading activity moves with market-wide conditions (systematic attention) and how stable that link is  | tried 3, accepted 0, best |IC| 0.0192
      notes: Correlations of activity with breadth and the index flip in 2021, and the stability of the volume-|index| link is weak; systematic attention is not stably priced.
  N191 (explore, parent R, round 20): Limit-down events and how stocks behave near the lower price limit mark distress and speculative two-way trading. Stocks | tried 3, accepted 0, best |IC| 0.0297
      notes: Limit-down count was a repeat; limit-down rescue and two-way limit trading have stable IC (0.02-0.04) but zero residual and sparse long sides (nan). Limit-down events are absorbed by volatility and LIMITUP_COUNT.
  N192 (explore, parent R, round 20): Listing age is a lifecycle state: younger listed companies carry IPO-related speculative overpricing and supply overhang | tried 3, accepted 0, best |IC| 0.0141
      notes: Listing age is weak (0.014) and young-stock drift and DV surge flip sign; lifecycle age carries no stable signal in CSI 1000.
  N193 (explore, parent R, round 20): The overnight session (close to next open) and the trading session reflect different investor clienteles. A stock's pers | tried 3, accepted 0, best |IC| 0.0363
      notes: Overnight rank mean is redundant (negative residual), overnight rank std is short-only and the overnight-intraday tug is weak; overnight clientele measures add nothing.
  N194 (explore, parent R, round 20): Where the volume-weighted price sits relative to the open, the high and the low, averaged over a quarter, shows whether  | tried 3, accepted 0, best |IC| 0.0436
      notes: VWAP-open drift is redundant; VWAP-high rejection and VWAP-low support have strong IC (0.02-0.05) but are short-only. VWAP placement in the range flags losers only.
  N195 (mutate, parent N4, round 20): Instead of how returns load on the market, the way excess returns are accumulated matters: momentum built from many smal | tried 3, accepted 0, best |IC| 0.0237
      notes: Information discreteness is short-only or flips and smooth excess drift flips in 2020; the way excess returns accumulate is not stably priced.
  N196 (mutate, parent N17, round 20): Instead of volume events, price-limit touch events matter: days when the stock touched the upper limit intraday but fail | tried 3, accepted 0, best |IC| 0.0038
      notes: Broken limit-up touches, seal rate and touch give-back have stable IC (0.014-0.05) but residual near zero; limit-touch events are absorbed by LIMITUP_COUNT and candle features.
  N197 (mutate, parent N80, round 20): Instead of the raw long-run return, the gap between the price and the volume-weighted average cost of the past year's ho | tried 3, accepted 0, best |IC| 0.0160
      notes: Capital-gains overhang and cost-basis shift flip in 2020; VWAP cost-basis anchoring is regime-dependent.
  N198 (crossover, parent N17, round 20): The market co-movement measured on low-volume days relative to a median baseline, and its stability, shows how much of a | tried 3, accepted 0, best |IC| 0.0099
      notes: Quiet-minus-all correlation residual flips in 2020; instability and floor of quiet-day index correlation flip sign; the accepted QUIET_DAY_INDEX_CORR120 already captures this.
  N199 (crossover, parent N4, round 20): The stability of a stock's cross-sectional rank in idiosyncratic volatility and in index co-movement, rather than their  | tried 3, accepted 0, best |IC| 0.0120
      notes: Idio-vol rank instability flips in 2021, index-corr rank instability is weak and the index-corr floor is redundant with CORR_INDEX120; rank stability of risk measures adds nothing.
  N200 (crossover, parent N107, round 20): The stability of the monthly return-distribution shape (monthly upper tails and worst monthly median rank), rather than  | tried 3, accepted 0, best |IC| 0.0041
      notes: Monthly max instability, monthly upper-rank-quantile instability and worst monthly median rank all have IC 0.02-0.04 but residual flips; monthly distribution-shape stability is absorbed by existing rank factors.
  N201 (explore, parent R, round 21): Serial correlation of a stock's own daily and weekly returns measures how slowly information is incorporated: stocks wit | tried 3, accepted 0, best |IC| 0.0116
      notes: Daily return autocorrelation has a stable negative IC but its residual is below 0.005 and the long side is negative in 2020-2021; the rank and weekly versions flip or are weak. Serial correlation is absorbed by Alpha158 reversal features.
  N202 (explore, parent R, round 21): Discrete intraday events, opening at the day's high (sold from the open) or at the day's low (bought from the open) and  | tried 3, accepted 0, best |IC| 0.0073
      notes: Open-at-high/low event frequencies all flip sign across years (|IC| < 0.02); discrete opening-extreme events are not priced.
  N203 (explore, parent R, round 21): Coskewness with the market is priced: stocks that do relatively better when the market makes large moves in either direc | tried 3, accepted 0, best |IC| 0.0082
      notes: Coskewness with the market or index is weak (0.008) or flips; nonlinear market exposure adds nothing in CSI 1000.
  N204 (explore, parent R, round 21): Price impact per unit of traded value (Amihud illiquidity), its recent change and its asymmetry between down and up days | tried 3, accepted 0, best |IC| 0.0095
      notes: Amihud level is weak and down/up impact asymmetry flips; the Amihud shift has a strong IC (0.02-0.047) but the residual flips (absorbed by volume ratio and DV_LEVEL features).
  N205 (mutate, parent N4, round 21): Instead of how close-to-close returns load on the market, the co-movement of overnight gaps and of late-session pressure | tried 3, accepted 0, best |IC| 0.0044
      notes: Overnight-gap and close-pressure correlations with the index/breadth have stable IC (up to 0.045) and long side, but residuals are negative: they are absorbed by CORR_INDEX120 and CLOSE_VWAP_GAP60_NEG.
  N206 (mutate, parent N17, round 21): Instead of discrete volume spikes, the persistence of trading activity (volume autocorrelation) and how strongly volume  | tried 3, accepted 0, best |IC| 0.0085
      notes: Volume autocorrelation and volume chasing of past moves have stable IC (0.02-0.04) but residuals flip in 2021; DV rank persistence flips. Volume persistence is absorbed by VSTD and DV_LEVEL.
  N207 (mutate, parent N80, round 21): Instead of long-run cumulative reversal, annual seasonality matters: returns and trading activity recur at the same cale | tried 3, accepted 0, best |IC| 0.0146
      notes: Annual seasonality of returns flips, of ranks and dollar volume is weak (<0.015); calendar recurrence is not usable.
  N208 (crossover, parent N107, round 21): The shape of a stock's cross-sectional rank distribution (its skew and the gap between mean and median rank) and the sta | tried 3, accepted 0, best |IC| 0.0039
      notes: Rank skew and mean-median gap have IC 0.02-0.03 in 2019-2020 but residuals near zero or flipping; floor instability flips. Rank-distribution shape is absorbed by existing rank factors.
  N209 (crossover, parent N17, round 21): Rank behaviour measured relative to volume events, the stability of the return rank on quiet days and the relative stren | tried 3, accepted 0, best |IC| 0.0124
      notes: Quiet-day rank instability and floor are weak (<0.0125) and post-surge rank flips; volume-event conditioning of ranks adds nothing new.
  N210 (crossover, parent N169, round 21): Stocks with a stable monthly rank and a stable market exposure are dependable: combining rank stability with beta stabil | tried 3, accepted 0, best |IC| 0.0313
      notes: Beta instability has a strong stable IC (0.027-0.035) but is short-only; the combination with rank stability was a structural copy and monthly-rank market timing flips.
  N211 (explore, parent R, round 22): How a stock behaves on market-wide stress days (low breadth) versus euphoric days (high breadth) reveals defensive deman | tried 3, accepted 0, best |IC| 0.0158
  N212 (explore, parent R, round 22): Trend quality over half a year (how linear the log-price path is) and where the price sits relative to its own trend lin | tried 3, accepted 0, best |IC| 0.0057
  N213 (explore, parent R, round 22): The co-movement of a stock's monthly price trend with its monthly liquidity trend over half a year separates fundamental | tried 3, accepted 0, best |IC| 0.0100
  N214 (explore, parent R, round 22): How concentrated a stock's trading is in a few heavy days over months (lumpy versus steady liquidity) measures reliance  | tried 3, accepted 0, best |IC| 0.0038
  N215 (mutate, parent N4, round 22): Instead of the contemporaneous loading on the market, the delay with which a stock incorporates market-wide news (lagged | tried 3, accepted 0, best |IC| 0.0115
  N216 (mutate, parent N17, round 22): Instead of volume events, overnight price-gap shocks (large opens away from the prior close) mark news arrival outside t | tried 3, accepted 0, best |IC| 0.0148
  N217 (mutate, parent N80, round 22): Instead of long-run price reversal, long-run attention decay matters: stocks whose liquidity has trended down for a year | tried 3, accepted 0, best |IC| 0.0263
  N218 (crossover, parent N4, round 22): Asymmetric market exposure (co-movement in down markets versus up markets) and the stability of the stock-market correla | tried 3, accepted 0, best |IC| 0.0105
  N219 (crossover, parent N17, round 22): The tails of the excess-return distribution mean different things depending on whether they occur on heavy-trading or li | tried 3, accepted 0, best |IC| 0.0212
  N220 (crossover, parent N80, round 22): Long-run reversal is cleaner when measured relative to the width of the annual return distribution, and the lagged asymm | tried 3, accepted 0, best |IC| 0.0162

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((high - low) + (0.001 * close))
  (2 * ts_mean(volume, 60))
  (abs(returns) / (dollar_volume + 1))
  (ts_mean(dollar_volume, 120) + 1)
  (ts_sum(volume, 250) + 1)
  (volume < ts_mean(volume, 60))
  (volume > (2 * ts_mean(volume, 60)))
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  ts_corr(returns, mkt_ret, 20)
  ts_std((returns - mkt_ret), 120)
  ts_std((returns - mkt_ret), 60)

== Ledger: 660 candidates: unstable 248, redundant 179, weak 82, short_only 76, unoriginal 25, accepted 24, invalid 10, repeat 7, empty 5, too_complex 3, overused 1 ==

== Previous round (22) ==
  [N211] WEAKDAY_EXRET120 = (ts_sum(where((mkt_breadth < 0.3), (returns - mkt_ret), 0), 120) / (ts_sum((mkt_breadth < 0.3), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0005, 0.0297, -0.0178]
  [N211] WEAKDAY_RANK_MEAN120 = (ts_sum(where((mkt_breadth < 0.3), rank(returns), 0), 120) / (ts_sum((mkt_breadth < 0.3), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0124, 0.0389, -0.0039]
  [N211] STRONGDAY_RANK_MEAN120_NEG = -((ts_sum(where((mkt_breadth > 0.7), rank(returns), 0), 120) / (ts_sum((mkt_breadth > 0.7), 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0035, 0.0129, -0.0021]
  [N212] TREND_QUALITY120 = (ts_rsquare(log(close), 120) * sign(ts_slope(log(close), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0001, 0.0185, -0.0355]
  [N212] TREND_DEVIATION250_NEG = -((ts_resi(log(close), 250) / ((ts_std(returns, 250) * 16) + 1e-06)))  -> redundant (residual IC [-0.0115, -0.0041, 0.0085] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0437, 0.0268, 0.055]; long bp [7.66, -8.72, 16.7]; turnover 0.022
  [N212] TREND_ACCEL60 = (ts_slope(log(close), 60) - delay(ts_slope(log(close), 60), 60))  -> redundant (residual IC [0.0053, -0.0115, -0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0187, -0.0332, -0.0382]; long bp [-1.25, 11.54, 5.85]; turnover 0.002
  [N213] PRICE_LIQ_COTREND120 = ts_corr(ts_mean(returns, 20), ts_mean(log((dollar_volume + 1)), 20), 120)  -> redundant (residual IC [-0.004, -0.0028, -0.0009] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0193, -0.0204, -0.0242]; long bp [7.4, 7.22, 1.01]; turnover 0.002
  [N213] DV_TO_VOL_ELASTIC120_NEG = -((ts_cov(log((dollar_volume + 1)), ts_std(returns, 5), 120) / ((ts_std(ts_std(returns, 5), 120) * ts_std(ts_std(returns, 5), 120)) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0243, 0.0088, -0.0032]
  [N213] UPDAY_DV_SHARE120 = (ts_sum(where((returns > mkt_ret), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1))  -> redundant (residual IC [-0.0116, 0.0034, -0.0004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0402, -0.0052, -0.0284]; long bp [11.24, -8.96, 9.45]; turnover 0.013
  [N214] DV_TAIL_CONCENTRATION120_NEG = -((ts_quantile(dollar_volume, 120, 0.9) / (ts_median(dollar_volume, 120) + 1)))  -> redundant (residual IC [0.005, 0.0051, -0.008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0391, 0.0437, 0.0113]; long bp [22.86, 35.24, -0.73]; turnover 0.005
  [N214] DV_SKEW120_NEG = -(ts_skew(log((dollar_volume + 1)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0042, 0.0106, -0.0034]
  [N214] DV_FLOOR_RATIO120 = (ts_quantile(dollar_volume, 120, 0.1) / (ts_mean(dollar_volume, 120) + 1))  -> redundant (residual IC [0.0076, 0.0052, -0.0082] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0511, 0.0458, 0.014]; long bp [31.83, 29.14, 5.4]; turnover 0.002
  [N215] PRICE_DELAY_MKT120 = ts_corr(returns, delay(mkt_ret, 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0133, -0.0149, 0.0087]
  [N215] PRICE_DELAY_INDEX120 = (ts_corr(returns, delay(index_ret, 1), 120) - (ts_corr(returns, index_ret, 120) * 0.2))  -> unoriginal (structural similarity 1.00 with CORR_INDEX120)
  [N215] WEEKLY_DELAY_MKT200 = ts_corr(ts_sum(returns, 5), delay(ts_sum(mkt_ret, 5), 5), 200)  -> weak (mean |Rank IC| 0.0115 < 0.015); Rank IC [-0.0231, -0.0041, -0.0074]
  [N216] GAP_EVENT_EXRET60 = ts_sum(where((abs((log(open) - log(delay(close, 1)))) > 0.03), (returns - mkt_ret), 0), 60)  -> weak (mean |Rank IC| 0.0079 < 0.015); Rank IC [-0.0079, -0.0062, -0.0097]
  [N216] GAPDOWN_RECOVERY120 = ts_sum(where((open < delay(low, 1)), (close > delay(close, 1)), 0), 120)  -> weak (mean |Rank IC| 0.0148 < 0.015); Rank IC [-0.0041, -0.0258, -0.0146]
  [N216] GAPUP_ABOVE_HIGH120_NEG = -(ts_sum((open > delay(high, 1)), 120))  -> weak (mean |Rank IC| 0.0137 < 0.015); Rank IC [0.0178, 0.0115, 0.0119]
  [N217] DV_TREND250_NEG = -(ts_slope(log((dollar_volume + 1)), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0284, -0.0065, 0.0144]
  [N217] DV_RANK_DRIFT200_NEG = -((ts_mean(rank(dollar_volume), 20) - delay(ts_mean(rank(dollar_volume), 20), 200)))  -> short_only (top-quintile excess {'y2019': 16.35, 'y2020': -14.82, 'y2021': -6.75} bp/day: no long-side signal); Rank IC [0.0468, 0.0081, 0.0239]; long bp [16.35, -14.82, -6.75]; turnover 0.002
  [N217] PRICE_DV_TREND_GAP250 = (rank(ts_slope(log((dollar_volume + 1)), 250)) - rank(ts_slope(log(close), 250)))  -> redundant (residual IC [-0.0109, 0.0069, 0.0153] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0329, -0.0273, -0.0191]; long bp [9.78, 11.03, -0.69]; turnover 0.001
  [N218] DOWNSIDE_CORR_GAP120_NEG = -((ts_corr(where((mkt_ret < 0), returns, 0), where((mkt_ret < 0), mkt_ret, 0), 120) - ts_corr(where((mkt_ret > 0), returns, 0), where((mkt_ret > 0), mkt_ret, 0), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0002, -0.0041, -0.0204]
  [N218] MKT_CORR_INSTAB60_120_NEG = -(ts_std(ts_corr(returns, mkt_ret, 60), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0255, 0.0059, 0.0]
  [N218] CORR_PER_IDIO90 = (ts_corr(returns, mkt_ret, 90) / ((ts_std((returns - mkt_ret), 90) * 16) + 0.01))  -> redundant (residual IC [0.0019, 0.0012, -0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0563, 0.0456, 0.0549]; long bp [10.12, 10.89, 18.88]; turnover 0.005
  [N219] HEAVYDAY_UPPER_TAIL180_NEG = -(ts_quantile(where((dollar_volume > ts_mean(dollar_volume, 60)), (returns - mkt_ret), 0), 180, 0.95))  -> redundant (residual IC [0.0033, -0.0014, -0.0035] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0493, 0.0338, 0.0421]; long bp [6.59, 5.37, -2.55]; turnover 0.003
  [N219] LIGHTDAY_LOWER_TAIL180 = ts_quantile(where((dollar_volume < ts_median(dollar_volume, 60)), (returns - mkt_ret), 0), 180, 0.05)  -> short_only (top-quintile excess {'y2019': -10.67, 'y2020': 2.46, 'y2021': -5.53} bp/day: no long-side signal); Rank IC [0.0127, 0.0292, 0.0218]; long bp [-10.67, 2.46, -5.53]; turnover 0.002
  [N219] HEAVYDAY_SKEW180_NEG = -(ts_skew(where((volume > ts_median(volume, 60)), (returns - mkt_ret), 0), 180))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0091, -0.002, 0.0073]
  [N220] LAGGED_TAIL_ASYM220_NEG = -(delay((ts_quantile((returns - mkt_ret), 220, 0.95) + ts_quantile((returns - mkt_ret), 220, 0.05)), 20))  -> short_only (top-quintile excess {'y2019': -3.78, 'y2020': -11.0, 'y2021': -11.66} bp/day: no long-side signal); Rank IC [0.0158, 0.0146, 0.0182]; long bp [-3.78, -11.0, -11.66]; turnover 0.008
  [N220] TAIL_SCALED_REVERSAL240_NEG = -((((delay(close, 20) / delay(close, 240)) - 1) / ((ts_quantile(returns, 240, 0.95) - ts_quantile(returns, 240, 0.05)) + 0.0001)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0126, -0.0282, 0.0053]
  [N220] LAGGED_RANK_SKEW200_NEG = -(delay(ts_skew(rank(returns), 200), 20))  -> redundant (residual IC [-0.0019, -0.0019, -0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0296, 0.0404, 0.0103]; long bp [9.65, 22.81, -0.19]; turnover 0.01

== Your task (round 23) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N80: Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives after a volume clim | factors: ['-(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))', 'where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)', '((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)']
   - 1 x crossover N4 x N169: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [The dispersion of a stock's cross-sectional rank distribution and the stability of its mon]
   - 1 x crossover N17 x N169: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [The dispersion of a stock's cross-sectional rank distribution and the stability of its mon]
   - 1 x crossover N17 x N80: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Long-run reversal is cleanest in the drift accumulated without attention events, and annua]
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
