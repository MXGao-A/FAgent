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

== Library: 40 factors in 28 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N81 (explore, parent R, round 9): Capital gains overhang: investors anchor to their volume-weighted purchase price, and the disposition effect makes stock | tried 3, accepted 0, best |IC| 0.0309
      notes: Capital gains overhang fails: CGO120 is a repeat with no 2020 long side, CGO250 and the cost-basis shift flip sign. VWAP-anchored cost basis is not stable in CSI 1000.
  N82 (explore, parent R, round 9): Where volume trades within the day reveals who is trading: opens far above the day's VWAP reflect retail overnight enthu | tried 3, accepted 0, best |IC| 0.0156
      notes: Open-vs-VWAP gap has stable IC (0.027-0.048) but its residual is absorbed by CLOSE_VWAP_GAP60_NEG and Alpha158; VWAP range position flips and excursion skew is short-only. Intraday VWAP location is used up.
  N83 (explore, parent R, round 9): Liquidity provision on market down days: stocks that keep attracting trading value when the pool falls have committed bu | tried 3, accepted 0, best |IC| 0.0061
      notes: Down-market liquidity provision gives nothing new: down-day dollar-volume share flips, and excess-up-day volume share and index-down relative volume have stable IC but zero residual.
  N84 (explore, parent R, round 9): Bar-to-bar structure (inside days, outside days, higher lows) describes consolidation versus indecision: frequent inside | tried 3, accepted 0, best |IC| 0.0109
      notes: Bar-pattern counts (inside, outside, higher-low days) are weak or flip; candlestick structure carries no stable signal.
  N85 (mutate, parent N4, round 9): Instead of the level of beta or idiosyncratic risk, the time-scale structure of idiosyncratic variance matters: excess r | tried 3, accepted 0, best |IC| 0.0134
      notes: Variance ratios of excess returns and weekly-minus-daily correlation are weak (|IC| <= 0.013) or flip; the time-scale structure of idiosyncratic variance does not help.
  N86 (mutate, parent N17, round 9): Instead of volume events, price-breakout events (closes at new multi-week highs or lows) mark attention and anchoring sh | tried 3, accepted 0, best |IC| 0.0164
      notes: New-high and new-low counts flip sign in 2020 in all three variants; breakout events behave like momentum, which is unstable here.
  N87 (mutate, parent N80, round 9): Instead of long-run reversal at one year, intermediate-horizon residual momentum (months 2-6 excess return scaled by idi | tried 3, accepted 0, best |IC| 0.0103
      notes: Intermediate residual momentum (months 2-6) and beat-market frequency flip sign in 2021; only the 1-year horizon reversal is stable, not intermediate momentum.
  N88 (crossover, parent N80, round 9): Long-run losers that have gone through a volume-confirmed, risk-scaled capitulation have flushed out weak holders, so th | tried 3, accepted 0, best |IC| 0.0125
      notes: Capitulation-revival has strong stable IC (0.041-0.050) and a long side every year, but its 2020 residual is negative (absorbed by SPIKE_CAPITULATION60); loser-conditioned depth is weak and non-spike drift flips.
  N89 (crossover, parent N4, round 9): Long-run reversal lives in the idiosyncratic component: stocks with large lagged stock-specific losses relative to their | tried 3, accepted 0, best |IC| 0.0129
      notes: Idiosyncratic long reversal is weak, and rank-based long reversal is redundant with LONG_REVERSAL_60_250; long reversal is already captured, and making it idiosyncratic adds nothing.
  N90 (crossover, parent N17, round 9): Selling exhaustion: after a volume-confirmed capitulation, a subsequent volume dry-up means sellers are gone, so capitul | tried 3, accepted 0, best |IC| 0.0269
      notes: Capitulation age and dry-up products are redundant or flip, and volume exhaustion is short-only; selling-exhaustion timing adds nothing over SPIKE_CAPITULATION60.
  N91 (explore, parent R, round 10): Listing age and suspension history are slow A-share life-cycle labels: recently listed stocks still carry IPO overvaluat | tried 3, accepted 0, best |IC| 0.0141
      notes: Listing age, suspension counts and limit-up recency are all weak (|IC| 0.009-0.014); A-share life-cycle labels carry little signal inside CSI 1000, where most members are seasoned.
  N92 (explore, parent R, round 10): The secular trend of a stock's trading value over a year shows slow attention migration: stocks whose turnover has stead | tried 3, accepted 0, best |IC| 0.0121
      notes: Annual dollar-volume slope and trend quality flip sign in 2020; the dollar-volume floor ratio has strong IC (0.025-0.056) but is absorbed by DV_LEVEL_NEG60 and Alpha158 volume ratios. Slow attention trend is not new information.
  N93 (explore, parent R, round 10): The tug of war between overnight gaps and the following session shows who sets prices: stocks whose intraday session rou | tried 3, accepted 0, best |IC| 0.0239
      notes: Gap-session correlation flips, gap-down recovery is redundant and open-drive share is short-only; the overnight-vs-intraday tug of war adds nothing to the library.
  N94 (explore, parent R, round 10): A stock's cross-sectional daily rank removes market moves; how often it lands in the extreme tails, and how low its typi | tried 3, accepted 1, best |IC| 0.0136
      notes: RANK_LOWQ120 joined (stable IC 0.033-0.037, small residual); tail-frequency and median rank flip. The lower quantile of cross-sectional rank works, the centre and tail counts do not.
  N95 (mutate, parent N4, round 10): Instead of beta and idiosyncratic volatility, higher-moment exposure matters: stocks that do well when the market makes  | tried 3, accepted 0, best |IC| 0.0117
      notes: Coskewness with the pool or index and idiosyncratic skew are weak or flip (|IC| <= 0.012); higher-moment exposure is not priced in CSI 1000 at 5 days.
  N96 (mutate, parent N17, round 10): Instead of volume spikes, price-limit events and how they trade carry the attention signal: limit-ups sealed on thin vol | tried 3, accepted 0, best |IC| 0.0184
      notes: Thin-volume limit-ups are redundant with LIMITUP_COUNT250_NEG (and too sparse for a long side), limit-up follow-through is short-only and limit-down recency is weak. Limit-event variants are used up.
  N97 (mutate, parent N80, round 10): Instead of splitting long-run drift by volume, split it by session: long-run reversal comes from the overnight leg, wher | tried 3, accepted 0, best |IC| 0.0087
      notes: Splitting long-run drift into overnight and intraday legs flips sign in 2020/2021; the session split has IC but is redundant. Session decomposition does not sharpen long reversal.
  N98 (crossover, parent N80, round 10): Long-run losers recover when they re-integrate with the market: annual losers whose short-term correlation with the pool | tried 3, accepted 0, best |IC| 0.0086
      notes: Loser re-integration is a copy of CORR_DECOUPLE20_120, contrary-day drift is weak and correlation-stability scaling flips; market re-integration of losers adds nothing.
  N99 (crossover, parent N17, round 10): Long-run reversal is strongest in the part of the past return made on extreme-attention days: overreaction on climactic  | tried 3, accepted 0, best |IC| 0.0150
      notes: Climax-day long reversal is borderline weak (0.015), loser climax counts have strong long side (22-72 bp) but zero residual, climax-free losers are weak. Attention-split long reversal is absorbed by existing factors.
  N100 (crossover, parent N4, round 10): The change in systematic exposure, not its level, is priced: stocks whose short-term beta has fallen below their long-ru | tried 3, accepted 0, best |IC| 0.0005
      notes: Beta shift has a long side every year but residual ~0 (absorbed by CORR_DECOUPLE20_120); downside-minus-upside correlation flips; correlation per idio vol is a copy. Changes in systematic exposure are already covered.
  N101 (explore, parent R, round 11): Price impact per unit of traded value (Amihud illiquidity) has a structure beyond its level: its asymmetry between down  | tried 3, accepted 0, best |IC| 0.0115
      notes: Amihud asymmetry and instability flip sign across years; the 20/120 Amihud shift has rising IC (0.020-0.047) but no long side in 2019-2020 and zero residual. Illiquidity structure is absorbed by DV_LEVEL_NEG60 and Alpha158 volume/volatility.
  N102 (explore, parent R, round 11): Volatility regimes matter more than volatility levels: a compression of recent volatility below its half-year norm, and  | tried 3, accepted 0, best |IC| 0.0289
      notes: Volatility compression has stable IC but is short-only (top quintile -3 to -15 bp); downside variance share is redundant; range-to-close vol is a copy of RANGE. Volatility regimes add nothing on the long side.
  N103 (explore, parent R, round 11): True gaps in price (whole bars above the prior high or below the prior low) are rare information shocks that the market  | tried 3, accepted 0, best |IC| 0.0105
      notes: Unfilled true gaps have small, mostly stable IC (0.016-0.026) but residual ~0; the gap-day excess return is weak. Gap events are absorbed by existing volatility and reversal features.
  N104 (explore, parent R, round 11): Short-term reversal is a liquidity-provision premium that is strongest when the recent move happened without news (low v | tried 3, accepted 0, best |IC| 0.0098
      notes: Volume- or attention-conditioned short reversal is weak (0.010) or redundant, and range scaling is a copy of RANGE. Short-term reversal is fully covered by ROC5 family and Alpha158.
  N105 (mutate, parent N4, round 11): Instead of the level of beta or idiosyncratic risk, uncertainty about risk is priced: stocks whose idiosyncratic volatil | tried 3, accepted 0, best |IC| 0.0191
      notes: Idiosyncratic vol-of-vol flips in 2021, shock clustering has IC in 2019-2020 but residual and long side fail in 2021, intraday-market correlation is a copy of ROC0. Risk uncertainty is not stable.
  N106 (mutate, parent N17, round 11): Instead of volume events, range events (days whose high-low range is far above normal) mark volatility shocks; how the s | tried 3, accepted 0, best |IC| 0.0336
      notes: Range-shock count has strong stable IC (0.033-0.044) and long side every year but zero residual; range-shock excess return is short-only and close location is redundant. Range events are already in Alpha158 volatility.
  N107 (mutate, parent N80, round 11): Instead of the cumulative long-run return, the shape of the annual return distribution matters: the size of a stock's ex | tried 3, accepted 1, best |IC| 0.0317
      notes: Productive: ANNUAL_UPPER_TAIL250_NEG joined (IC 0.038-0.049, small positive residual); tail asymmetry is short-only and annual range width redundant. The annual upper tail of excess returns is the working ingredient.
  N108 (crossover, parent N4, round 11): Long-run losers recover when their decline was systematic or quiet rather than driven by stock-specific risk: a loss acc | tried 3, accepted 0, best |IC| 0.0042
      notes: Systematic loser is a copy of CORR_INDEX120, quiet loser residual flips in 2021, idio-scaled long reversal is unstable. Conditioning long reversal on risk type adds nothing.
  N109 (crossover, parent N17, round 11): Attention has annual seasonality: earnings reports and shareholder meetings recur in the same calendar week each year, s | tried 3, accepted 0, best |IC| 0.0282
      notes: Annual-seasonality attention and return factors all flip sign; the seasonal attention gap has IC but is short-only in 2020-2021. Calendar seasonality is not usable in CSI 1000 at 5 days.
  N110 (crossover, parent N80, round 11): Annual seasonality is cleanest net of the long-run trend, and it matters most for long-run losers, where the recurring g | tried 3, accepted 0, best |IC| 0.0072
      notes: Seasonality net of trend or conditioned on losers flips sign in every variant; seasonality is dead and should not be revisited.
  N111 (explore, parent R, round 12): Price delay: neglected stocks incorporate market-wide information with a lag, so their returns load on yesterday's marke | tried 3, accepted 0, best |IC| 0.0096
  N112 (explore, parent R, round 12): How a stock behaves on broad-participation days (very high or very low breadth) reveals idiosyncratic demand: stocks tha | tried 3, accepted 0, best |IC| 0.0088
  N113 (explore, parent R, round 12): The lead-lag structure between volume and returns reveals who trades: when abnormal volume predicts the next day's retur | tried 3, accepted 0, best |IC| 0.0256
  N114 (explore, parent R, round 12): Trend quality over the half-year scale: a move made efficiently (low path noise) reflects gradual information diffusion, | tried 3, accepted 0, best |IC| 0.0056
  N115 (mutate, parent N4, round 12): Instead of return exposure to the market, attention exposure matters: stocks whose trading activity and intraday range s | tried 3, accepted 0, best |IC| 0.0178
  N116 (mutate, parent N17, round 12): Instead of volume events, microstructure noise at the close matters: when close-to-close returns are noisier than VWAP-t | tried 3, accepted 0, best |IC| 0.0143
  N117 (mutate, parent N80, round 12): Instead of the size of long-run drift, its timing matters: how long ago a stock made its annual low and high, and how mu | tried 3, accepted 0, best |IC| 0.0104
  N118 (crossover, parent N4, round 12): The annual tail of returns matters most relative to risk and in relation to the market's own tails: a large upper tail p | tried 3, accepted 0, best |IC| 0.0122
  N119 (crossover, parent N107, round 12): Changes in the tail shape of excess returns, like changes in co-movement, signal regime shifts: a stock whose recent upp | tried 3, accepted 0, best |IC| 0.0002
  N120 (crossover, parent N17, round 12): Upper tails of returns are most overpriced when they come with attention: the largest excess return on an extreme-volume | tried 3, accepted 0, best |IC| 0.0035

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (2 * ts_mean(volume, 60))
  (open / delay(close, 1))
  (volume > (2 * ts_mean(volume, 60)))
  abs((returns - mkt_ret))
  log((dollar_volume + 1))
  log((high / low))
  log((volume + 1))
  ts_corr(returns, mkt_ret, 120)
  ts_corr(returns, mkt_ret, 20)
  ts_std((returns - mkt_ret), 120)
  ts_std((returns - mkt_ret), 60)
  where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0)

== Ledger: 360 candidates: unstable 126, redundant 103, weak 47, short_only 42, accepted 20, unoriginal 13, invalid 3, empty 3, repeat 2, too_complex 1 ==

== Previous round (12) ==
  [N111] LAG_MKT_CORR60 = ts_corr(returns, delay(mkt_ret, 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0039, 0.0005, 0.0004]
  [N111] LAG_MKT_CORR2_120 = (ts_corr(returns, delay(mkt_ret, 1), 120) + ts_corr(returns, delay(mkt_ret, 2), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0202, -0.0188, 0.0102]
  [N111] LAG_BREADTH_CORR60 = ts_corr(returns, delay(mkt_breadth, 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0011, 0.0046, 0.002]
  [N112] BROAD_RALLY_EXRET120 = ts_sum(where((mkt_breadth > 0.7), (returns - mkt_ret), 0), 120)  -> weak (mean |Rank IC| 0.0086 < 0.015); Rank IC [-0.0053, -0.0142, -0.0064]
  [N112] BROAD_SELLOFF_EXRET120 = ts_sum(where((mkt_breadth < 0.3), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0005, 0.0297, -0.0178]
  [N112] BREADTH_EXRET_CORR120 = ts_corr((returns - mkt_ret), mkt_breadth, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0026, -0.0264, 0.0027]
  [N113] VOL_LEADS_RET60 = ts_corr(delay((volume / ts_mean(volume, 20)), 1), returns, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0002, 0.012, -0.0031]
  [N113] RET_LEADS_VOL60 = ts_corr(abs(delay(returns, 1)), (volume / ts_mean(volume, 20)), 60)  -> redundant (residual IC [-0.0085, 0.0023, 0.0091] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0423, -0.0285, -0.0235]; long bp [12.14, 5.84, -0.25]; turnover 0.024
  [N113] DV_AUTOCORR60 = ts_corr(dollar_volume, delay(dollar_volume, 1), 60)  -> repeat (already tested in an earlier round); Rank IC [-0.0251, -0.0389, -0.0127]; long bp [10.19, 31.96, -5.3]; turnover 0.019
  [N114] PATH_EFFICIENCY120 = (abs(ts_sum(returns, 120)) / (ts_sum(abs(returns), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0065, -0.0009, 0.0013]
  [N114] EXCESS_PATH_EFFICIENCY60 = (ts_sum((returns - mkt_ret), 60) / (ts_sum(abs(returns), 60) + 1e-06))  -> redundant (residual IC [-0.0064, 0.0046, -0.003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0502, -0.018, -0.0561]; long bp [14.93, -12.94, 13.98]; turnover 0.022
  [N114] SIGNED_TREND_R2_120 = (ts_rsquare(close, 120) * sign(ts_slope(close, 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0001, 0.0183, -0.0353]
  [N115] VOL_MKTMOVE_CORR60 = ts_corr((volume / ts_mean(volume, 20)), abs(mkt_ret), 60)  -> short_only (top-quintile excess {'y2019': 4.79, 'y2020': -0.45, 'y2021': -5.46} bp/day: no long-side signal); Rank IC [0.0272, 0.0166, 0.0096]; long bp [4.79, -0.45, -5.46]; turnover 0.019
  [N115] RANGE_INDEXMOVE_CORR60 = ts_corr((high / low), abs(index_ret), 60)  -> redundant (residual IC [0.0025, -0.0006, 0.0002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0381, 0.0071, 0.0245]; long bp [6.81, -15.72, 17.61]; turnover 0.02
  [N115] DV_BREADTH_CORR60 = ts_corr(dollar_volume, mkt_breadth, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.028, 0.0291, -0.0043]
  [N116] CLOSE_NOISE60 = (ts_std(returns, 60) / (ts_std(((vwap / delay(vwap, 1)) - 1), 60) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0123, -0.0071, -0.0045]
  [N116] VWAP_CLOSE_MOM_GAP20 = ((vwap / delay(vwap, 20)) - (close / delay(close, 20)))  -> weak (mean |Rank IC| 0.0143 < 0.015); Rank IC [0.0165, 0.0086, 0.0179]
  [N116] RET_AUTOCORR60 = ts_corr(returns, delay(returns, 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.018, 0.0008, 0.0002]
  [N117] DAYS_SINCE_ANNUAL_LOW = ts_argmin(close, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0162, -0.0185, 0.0035]
  [N117] ANNUAL_EXTREME_ORDER = ((ts_argmax(close, 250) - ts_argmin(close, 250)) / 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0029, 0.0219, -0.0013]
  [N117] BELOW_TREND_SHARE200 = ts_mean((close < ts_mean(close, 20)), 200)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0047, -0.0283, 0.0031]
  [N118] TAIL_TO_IDIOVOL250_NEG = -((ts_quantile((returns - mkt_ret), 250, 0.97) / (ts_std((returns - mkt_ret), 250) + 1e-06)))  -> redundant (residual IC [0.0155, -0.0048, -0.0103] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0436, 0.026, 0.0141]; long bp [10.52, -0.96, -6.83]; turnover 0.007
  [N118] MKT_CRASH_EXRET120 = ts_sum(where((mkt_ret < ts_quantile(mkt_ret, 120, 0.1)), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0043, 0.0278, -0.0138]
  [N118] MKT_BOOM_EXRET120 = ts_sum(where((mkt_ret > ts_quantile(mkt_ret, 120, 0.9)), (returns - mkt_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0028, -0.0229, -0.0165]
  [N119] TAIL_SHIFT20_250 = (ts_quantile((returns - mkt_ret), 20, 0.9) - ts_quantile((returns - mkt_ret), 250, 0.9))  -> redundant (residual IC [-0.0093, 0.003, 0.0064] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.064, -0.0196, -0.0356]; long bp [13.33, -9.22, -0.81]; turnover 0.048
  [N119] TAIL_X_INDEX_DECOUPLE = (rank(-(ts_quantile((returns - mkt_ret), 250, 0.97))) * rank((ts_corr(returns, index_ret, 20) - ts_corr(returns, index_ret, 250))))  -> unoriginal (structural similarity 1.00 with ANNUAL_UPPER_TAIL250_NEG)
  [N119] TAIL_INSTABILITY120 = ts_std(ts_quantile((returns - mkt_ret), 20, 0.9), 120)  -> redundant (residual IC [-0.0021, -0.0013, 0.0041] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0492, -0.0463, -0.0384]; long bp [9.21, 6.67, -0.46]; turnover 0.001
  [N120] SPIKE_TAIL120_NEG = -(ts_max(where((volume > (3 * ts_mean(volume, 120))), (returns - mkt_ret), 0), 120))  -> redundant (residual IC [0.0006, 0.0025, -0.0055] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0435, 0.0352, 0.0265]; long bp [26.04, 15.58, 2.8]; turnover 0.01
  [N120] VOLUME_TAIL120 = ts_quantile((volume / (ts_mean(volume, 120) + 1)), 120, 0.95)  -> redundant (residual IC [-0.0079, -0.0, -0.0025] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0369, -0.0286, -0.0385]; long bp [11.3, 10.14, 20.78]; turnover 0.004
  [N120] TAIL_DAY_DV_SHARE120 = (ts_sum(where(((returns - mkt_ret) > ts_quantile((returns - mkt_ret), 120, 0.9)), dollar_volume, 0), 120) / (ts_sum(dollar_volume, 120) + 1))  -> redundant (residual IC [-0.0058, 0.0137, 0.0019] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0504, -0.0204, -0.0383]; long bp [19.49, -4.46, 20.15]; turnover 0.009

== Your task (round 13) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N80: Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives after a volume clim | factors: ['-(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))', 'where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)', '((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)']
   - 1 x crossover N4 x N53: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [Returns have annual seasonality and long-run reversal: a stock tends to repeat the return ]
   - 1 x crossover N17 x N107: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Instead of the cumulative long-run return, the shape of the annual return distribution mat]
   - 1 x crossover N4 x N80: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [Long-run reversal is cleanest in the drift accumulated without attention events, and annua]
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
