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

== Library: 41 factors in 29 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N111 (explore, parent R, round 12): Price delay: neglected stocks incorporate market-wide information with a lag, so their returns load on yesterday's marke | tried 3, accepted 0, best |IC| 0.0096
      notes: Price delay (correlation with lagged pool return or breadth) is near zero and flips sign in every variant; lagged market information is not priced at 5 days in CSI 1000.
  N112 (explore, parent R, round 12): How a stock behaves on broad-participation days (very high or very low breadth) reveals idiosyncratic demand: stocks tha | tried 3, accepted 0, best |IC| 0.0088
      notes: Excess return on broad-rally or broad-selloff days and breadth correlation are weak (|IC| <= 0.009) or flip; breadth-conditioned behaviour carries no stable signal.
  N113 (explore, parent R, round 12): The lead-lag structure between volume and returns reveals who trades: when abnormal volume predicts the next day's retur | tried 3, accepted 0, best |IC| 0.0256
      notes: Volume-leads-return flips; return-leads-volume has stable IC (0.024-0.042) but residual flips (absorbed by Alpha158 volume features); DV autocorrelation is a repeat. Volume-return lead-lag is used up.
  N114 (explore, parent R, round 12): Trend quality over the half-year scale: a move made efficiently (low path noise) reflects gradual information diffusion, | tried 3, accepted 0, best |IC| 0.0056
      notes: Path efficiency and signed trend R2 flip; excess path efficiency has IC but is redundant with ROC/momentum features. Trend quality at the half-year scale adds nothing.
  N115 (mutate, parent N4, round 12): Instead of return exposure to the market, attention exposure matters: stocks whose trading activity and intraday range s | tried 3, accepted 0, best |IC| 0.0178
      notes: Attention exposure to market moves is short-only or redundant (range-index correlation absorbed by RANGE family), DV-breadth correlation flips in 2021. Attention beta is not new information.
  N116 (mutate, parent N17, round 12): Instead of volume events, microstructure noise at the close matters: when close-to-close returns are noisier than VWAP-t | tried 3, accepted 0, best |IC| 0.0143
      notes: Close-noise ratio and return autocorrelation flip, VWAP-vs-close momentum gap is weak (0.014); close microstructure noise carries no usable signal.
  N117 (mutate, parent N80, round 12): Instead of the size of long-run drift, its timing matters: how long ago a stock made its annual low and high, and how mu | tried 3, accepted 0, best |IC| 0.0104
      notes: Days since annual low/high, extreme ordering and below-trend share all flip sign; the timing of long-run drift is unstable.
  N118 (crossover, parent N4, round 12): The annual tail of returns matters most relative to risk and in relation to the market's own tails: a large upper tail p | tried 3, accepted 0, best |IC| 0.0122
      notes: Risk-scaled annual tail is redundant with ANNUAL_UPPER_TAIL250_NEG and its residual flips; excess return on market crash/boom days flips. Tail scaling and market-extreme conditioning add nothing.
  N119 (crossover, parent N107, round 12): Changes in the tail shape of excess returns, like changes in co-movement, signal regime shifts: a stock whose recent upp | tried 3, accepted 0, best |IC| 0.0002
      notes: Tail shift and tail instability have strong IC (0.038-0.064) but are absorbed by Alpha158 and the library; the decoupling product is a structural copy. Tail dynamics are used up.
  N120 (crossover, parent N17, round 12): Upper tails of returns are most overpriced when they come with attention: the largest excess return on an extreme-volume | tried 3, accepted 0, best |IC| 0.0035
      notes: Spike-day tail, volume tail and tail-day DV share have strong stable IC with long side in places, but residual ~0; attention-conditioned upper tails are absorbed by SPIKE and ANNUAL_UPPER_TAIL factors.
  N121 (explore, parent R, round 13): Within CSI 1000 the equal-weighted pool return and the cap-weighted index return differ by a size/style spread; a stock' | tried 3, accepted 0, best |IC| 0.0097
      notes: Correlation with the index-minus-pool size spread works in 2019-2020 but flips in 2021 in all three variants (IC -0.006 to -0.017); the size/style spread exposure is not stable and should be dropped.
  N122 (explore, parent R, round 13): The stability of a stock's cross-sectional attention rank (its dollar-volume rank among peers) over half a year separate | tried 3, accepted 0, best |IC| 0.0357
      notes: DV rank instability was a repeat, the 20/250 DV rank shift has stable IC (0.016-0.049) but a -13.5 bp long side in 2020, and DV-return rank correlation flips; attention-rank dynamics are short-only or already tested.
  N123 (explore, parent R, round 13): Half-year averages of candle shadows measure persistent selling into strength (upper shadows) and buying into weakness ( | tried 3, accepted 0, best |IC| 0.0304
      notes: Half-year upper and lower shadows have very stable IC (0.023-0.033) but negative long side every year, and close location flips; persistent shadows only identify losers to avoid.
  N124 (explore, parent R, round 13): Anchoring to the 52-week high: investors under-react to good news near the annual high and over-sell stocks far below it | tried 3, accepted 0, best |IC| 0.0102
      notes: Distance to the 52-week high, its vol-adjusted form and annual range position all flip sign (positive only in 2020); 52-week-high anchoring is not usable in CSI 1000.
  N125 (mutate, parent N4, round 13): Instead of return-based beta and residual risk, the persistent cross-sectional rank of intraday risk (high/low range and | tried 3, accepted 0, best |IC| 0.0248
      notes: Persistent range rank is short-only (long side -7 to -19 bp) and VWAP rank instability is redundant (residual flips); the cross-sectional rank of intraday risk adds no long-side information.
  N126 (mutate, parent N17, round 13): Instead of volume events, intraday price excursions away from the day's VWAP show how far prices are pushed by aggressiv | tried 3, accepted 0, best |IC| 0.0356
      notes: Half-year high/VWAP and VWAP/low excursions have the most stable IC seen (0.034-0.038) but are short-only every year; the excursion-DV correlation is weak. VWAP excursions mark losers, not winners.
  N127 (mutate, parent N80, round 13): Instead of the cumulative long-run return, the centre and asymmetry of the annual excess-return distribution, and the we | tried 3, accepted 0, best |IC| 0.0046
      notes: Annual excess skew flips, the annual median excess return is redundant (residual ~0) and the weekly idio std exceeded the look-back limit; the centre and asymmetry of the annual distribution add nothing.
  N128 (crossover, parent N4, round 13): Long-run reversal is strongest among low-risk stocks, and annual systematic exposure to the benchmark index determines h | tried 3, accepted 0, best |IC| 0.0118
      notes: Low-vol losers flip in 2021, annual index beta is weak (0.012) and idio share is redundant despite a long side; conditioning long reversal on risk is exhausted.
  N129 (crossover, parent N17, round 13): The annual tail of attention itself, and the upper tail of returns earned on quiet days, carry the lottery-overpricing s | tried 3, accepted 0, best |IC| 0.0032
      notes: Two of three factors were invalid (nested windows exceeded 252 days) and the annual DV rank tail flips; annual attention tails remain untested properly but the valid one is unstable.
  N130 (crossover, parent N4, round 13): Annual losers that remain well integrated with the benchmark index declined for systematic reasons and revert, while los | tried 3, accepted 0, best |IC| 0.0112
      notes: Index-integration of losers is weak (0.007), flips, or is a structural copy of LONG_REVERSAL_60_250; loser-market integration is used up and should not be revisited.
  N131 (explore, parent R, round 14): Price discreteness and flat-trading days measure illiquidity and neglect that is not captured by volume levels: stocks t | tried 3, accepted 0, best |IC| 0.0312
      notes: Flat-day share and flat-day volume share have stable IC (0.018-0.039) but negative or zero long side every year, and the 20/250 flat-day shift flips in 2020; price discreteness only identifies losers to avoid.
  N132 (explore, parent R, round 14): Investors anchor on their volume-weighted purchase price: the gap between the current price and the annual volume-weight | tried 3, accepted 0, best |IC| 0.0160
      notes: Annual VWAP cost-basis gap and cost-basis migration flip sign (2020 opposite to 2019/2021), and the interaction was too deep; capital-gains-overhang anchoring is not stable in CSI 1000.
  N133 (explore, parent R, round 14): The relation between direction and intraday range reveals speculative demand: stocks whose ranges widen on up days are c | tried 3, accepted 0, best |IC| 0.0088
      notes: Return-range correlation and up-day range share have IC in 2019 and 2021 only and zero residual; the direction-range relation is absorbed by Alpha158 volatility and price-volume correlations.
  N134 (explore, parent R, round 14): How a past return was earned matters: a move made by many small consistent steps (continuous information) persists, whil | tried 3, accepted 0, best |IC| 0.0284
      notes: Annual win rate and sign-consistency of past returns flip sign; the 20/250 win-rate shift has IC but is short-only. How a return was earned adds no long-side signal.
  N135 (mutate, parent N4, round 14): Instead of return exposure, liquidity exposure to the market is priced: stocks whose trading activity collapses when the | tried 3, accepted 0, best |IC| 0.0403
      notes: Liquidity-market correlation and down-market DV share flip in 2021; down-market relative volume was a repeat of a strong earlier test. Liquidity beta is unstable as a new factor.
  N136 (mutate, parent N17, round 14): Instead of volume events, price-level tests mark supply and demand: failed breakdowns (a new 20-day low that closes in t | tried 3, accepted 0, best |IC| 0.0138
      notes: Failed breakdowns, failed breakouts and their net count all flip sign (work only in 2021); 20-day level tests carry no stable signal.
  N137 (mutate, parent N80, round 14): Instead of the cumulative long-run return, discrete price shocks relative to a stock's own volatility carry post-event d | tried 3, accepted 0, best |IC| 0.0187
      notes: Volatility-scaled price-shock drift is short-only, quiet positive shocks are redundant, and shock recency used an over-used sub-formula; discrete price shocks are absorbed by existing spike and tail factors.
  N138 (crossover, parent N17, round 14): Long-run losers whose volume has dried up have exhausted their sellers and revert, while losers still trading heavily ar | tried 3, accepted 0, best |IC| 0.0025
      notes: Loser dry-up and dry-up x long reversal flip; loser spike age is redundant with LOSER_VOLUME_REVIVAL (identical long side). Conditioning losers on volume exhaustion is used up.
  N139 (crossover, parent N4, round 14): Long-run losers revert once their risk stabilises: a loser whose recent volatility has fallen well below its annual leve | tried 3, accepted 0, best |IC| 0.0222
      notes: Loser volatility calm is short-only in 2019-2020, and up/down-market excess return decompositions flip; risk stabilisation of losers adds nothing.
  N140 (crossover, parent N4, round 14): Lottery overpricing in the annual upper tail and systematic co-movement interact: the upper-tail penalty applies to idio | tried 3, accepted 0, best |IC| 0.0368
      notes: Annual high rank quantile has stable IC (0.034-0.038) but no long side, lower excess tail is redundant, and the correlation x tail product was a structural copy; the annual tail theme is exhausted.
  N141 (explore, parent R, round 15): Returns earned overnight (close to next open) and returns earned during the trading session come from different investor | tried 3, accepted 0, best |IC| 0.0119
  N142 (explore, parent R, round 15): Failed limit-up attempts (the high reaches the price limit but the close falls back) and limit-down events are discrete  | tried 3, accepted 0, best |IC| 0.0268
  N143 (explore, parent R, round 15): The opening auction price relative to the day's VWAP measures how much overnight order imbalance is paid for at the open | tried 3, accepted 0, best |IC| 0.0464
  N144 (explore, parent R, round 15): Trading interruptions and listing seasoning carry information: stocks recently resumed from suspension have pent-up pric | tried 3, accepted 0, best |IC| 0.0141
  N145 (mutate, parent N4, round 15): Instead of linear beta and residual risk, investors price nonlinear market exposure: stocks that do well when the market | tried 3, accepted 0, best |IC| 0.0024
  N146 (mutate, parent N17, round 15): Instead of volume spikes, the timing of attention within the trading day matters: when abnormal trading concentrates in  | tried 3, accepted 0, best |IC| 0.0039
  N147 (mutate, parent N80, round 15): Instead of the cumulative annual return, the intermediate-horizon return from one to six months ago carries delayed info | tried 3, accepted 1, best |IC| 0.0229
  N148 (crossover, parent N80, round 15): Long-run losers recover when their market exposure is rising back toward normal, because rising comovement signals re-in | tried 3, accepted 0, best |IC| 0.0085
  N149 (crossover, parent N17, round 15): Attention shocks that coincide with market-wide turbulence are systematic and carry no information, while volume spikes  | tried 3, accepted 0, best |IC| 0.0123
  N150 (crossover, parent N35, round 15): Co-movement measured at the weekly horizon differs from daily co-movement for slowly adjusting stocks; stocks whose week | tried 3, accepted 0, best |IC| 0.0018

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (2 * ts_mean(volume, 60))
  (delay(close, 20) < delay(close, 250))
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

== Ledger: 450 candidates: unstable 161, redundant 123, short_only 58, weak 55, accepted 21, unoriginal 16, invalid 6, repeat 4, empty 3, too_complex 2, overused 1 ==

== Previous round (15) ==
  [N141] OVERNIGHT_MEAN60_NEG = -(ts_mean(((open * (1 + returns)) / close), 60))  -> weak (mean |Rank IC| 0.0119 < 0.015); Rank IC [-0.0149, -0.0132, -0.0075]
  [N141] OVERNIGHT_INTRADAY_CORR120 = ts_corr(((open * (1 + returns)) / close), (close / open), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0143, 0.0017, -0.0054]
  [N141] INTRADAY_MINUS_OVERNIGHT60 = (ts_mean(log((close / open)), 60) - ts_mean(log(((open * (1 + returns)) / close)), 60))  -> redundant (residual IC [0.0018, 0.0028, 0.0059] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0443, -0.0225, -0.0424]; long bp [11.29, -0.63, 12.18]; turnover 0.016
  [N142] FAILED_LIMITUP120_NEG = -(ts_sum(((((high * (1 + returns)) / close) > 1.095) * (limit_up < 0.5)), 120))  -> redundant (residual IC [-0.0009, 0.0011, -0.0029] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0355, 0.0395, 0.0341]; long bp [11.57, 9.99, 0.6]; turnover 0.005
  [N142] LIMITDOWN_COUNT120 = ts_sum(limit_down, 120)  -> redundant (residual IC [-0.0018, -0.0034, 0.0018] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.026, -0.0312, -0.0131]; long bp [nan, -6.08, nan]; turnover 0.007
  [N142] POST_LIMITUP_EXRET250 = ts_sum(where((delay(limit_up, 1) > 0.5), (returns - mkt_ret), 0), 250)  -> short_only (top-quintile excess {'y2019': 1.17, 'y2020': -0.77, 'y2021': -0.68} bp/day: no long-side signal); Rank IC [-0.0319, -0.0263, -0.0221]; long bp [1.17, -0.77, -0.68]; turnover 0.007
  [N143] OPEN_VWAP_PREMIUM60_NEG = -(ts_mean(((open - vwap) / vwap), 60))  -> redundant (residual IC [0.0013, 0.0025, 0.005] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0426, -0.0274, -0.0483]; long bp [6.42, -4.28, 9.03]; turnover 0.016
  [N143] OPEN_VWAP_VOL_CORR120 = ts_corr((open / vwap), (volume / (ts_mean(volume, 20) + 1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0204, -0.0101, 0.0155]
  [N143] OPEN_VWAP_STD60_NEG = -(ts_std((open / vwap), 60))  -> short_only (top-quintile excess {'y2019': -9.92, 'y2020': 3.36, 'y2021': 2.39} bp/day: no long-side signal); Rank IC [0.0394, 0.0465, 0.0532]; long bp [-9.92, 3.36, 2.39]; turnover 0.003
  [N144] SUSPENDED_DAYS250 = ts_sum(suspended, 250)  -> weak (mean |Rank IC| 0.0093 < 0.015); Rank IC [-0.0204, -0.0047, -0.0027]
  [N144] LOG_AGE = log((age + 1))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0068, 0.0107, 0.0248]
  [N144] YOUNG_HIGH_ATTENTION_NEG = -((rank(-(age)) * rank((ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 120) + 1)))))  -> weak (mean |Rank IC| 0.0060 < 0.015); Rank IC [-0.0092, -0.0059, -0.0029]
  [N145] COSKEW_EXRET120_NEG = -(ts_corr((returns - mkt_ret), abs(mkt_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0027, -0.0051, 0.007]
  [N145] OVERNIGHT_MKT_CORR60 = ts_corr(((open * (1 + returns)) / close), mkt_ret, 60)  -> redundant (residual IC [-0.0083, 0.0026, 0.0012] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0222, 0.0199, 0.0039]; long bp [9.24, -2.93, 7.67]; turnover 0.022
  [N145] CLOSE_PRESSURE_STD60_NEG = -(ts_std(log((close / vwap)), 60))  -> redundant (residual IC [-0.004, 0.0158, -0.0031] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0438, 0.0613, 0.046]; long bp [-4.66, 8.94, 0.36]; turnover 0.003
  [N146] HIGHVOL_CLOSE_VWAP60 = ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), ((close - vwap) / vwap), 0), 60)  -> redundant (residual IC [0.0004, -0.01, 0.0045] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0336, -0.0208, -0.0276]; long bp [9.94, 4.55, 7.69]; turnover 0.023
  [N146] HIGHVOL_OPEN_VWAP60_NEG = -(ts_mean(where((volume > (1.5 * ts_mean(volume, 20))), ((open - vwap) / vwap), 0), 60))  -> redundant (residual IC [-0.0051, 0.0029, 0.0022] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0482, -0.0316, -0.0433]; long bp [11.13, 0.84, 4.83]; turnover 0.014
  [N146] LOWVOL_RANGE_SHARE60 = (ts_sum(where((volume < ts_mean(volume, 20)), (high - low), 0), 60) / (ts_sum((high - low), 60) + 1e-06))  -> redundant (residual IC [0.0063, 0.0005, 0.0045] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0538, 0.0272, 0.0429]; long bp [21.49, -4.98, 6.82]; turnover 0.01
  [N147] LAGGED_MOMENTUM_60_120 = ((delay(close, 60) / delay(close, 120)) - 1)  -> redundant (residual IC [-0.0012, 0.0162, -0.0007] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0057, 0.0375, 0.0039]; long bp [2.01, 29.59, 7.79]; turnover 0.023
  [N147] LAGGED_RANK_MEAN120 = delay(ts_mean(rank(returns), 120), 20)  -> accepted; Rank IC [0.0299, 0.0437, 0.0066]; long bp [14.04, 37.24, 1.9]; turnover 0.015; residual IC [0.0091, 0.0141, 0.0071]
  [N147] RANK_MEAN_SHIFT20_120_NEG = -((ts_mean(rank(returns), 20) - ts_mean(rank(returns), 120)))  -> short_only (top-quintile excess {'y2019': 7.29, 'y2020': -4.72, 'y2021': -11.29} bp/day: no long-side signal); Rank IC [0.0462, 0.0183, 0.0041]; long bp [7.29, -4.72, -11.29]; turnover 0.072
  [N148] LOSER_X_REINTEGRATION = (rank(-(((delay(close, 20) / delay(close, 250)) - 1))) * rank((ts_corr(returns, index_ret, 60) - ts_corr(returns, index_ret, 250))))  -> weak (mean |Rank IC| 0.0085 < 0.015); Rank IC [0.0034, 0.0121, 0.01]
  [N148] ANNUAL_ALPHA_NEG = -((ts_mean(returns, 250) - ((ts_cov(returns, mkt_ret, 250) / ((ts_std(mkt_ret, 250) * ts_std(mkt_ret, 250)) + 1e-12)) * ts_mean(mkt_ret, 250))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0122, -0.0127, 0.0185]
  [N148] LOSER_X_STABLE_BETA = (rank(-(((delay(close, 20) / delay(close, 250)) - 1))) * rank(-(ts_std(ts_corr(returns, mkt_ret, 20), 120))))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0039, 0.0129, 0.0066]
  [N149] VOLUME_ABSMKT_CORR120 = ts_corr((volume / (ts_mean(volume, 60) + 1)), abs(mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0344, 0.013, -0.0105]
  [N149] QUIET_MKT_SPIKES120_NEG = -(ts_sum(((volume > (1.5 * ts_mean(volume, 60))) * (abs(mkt_ret) < 0.005)), 120))  -> redundant (residual IC [0.0098, 0.0005, 0.0034] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0343, 0.0226, 0.0354]; long bp [12.15, 3.05, 12.58]; turnover 0.004
  [N149] POST_SPIKE_DECOUPLE = where((ts_argmax(volume, 60) < 10), (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 60)), 0)  -> unoriginal (structural similarity 1.00 with VOL_SPIKE_AGE60)
  [N150] WEEKLY_MINUS_DAILY_CORR240 = (ts_corr(pct_change(close, 5), ts_sum(index_ret, 5), 240) - ts_corr(returns, index_ret, 240))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0061, 0.0106, 0.001]
  [N150] WEEKLY_CORR240 = ts_corr(pct_change(close, 5), ts_sum(index_ret, 5), 240)  -> redundant (residual IC [0.003, 0.0033, -0.0068] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0304, 0.0203, 0.0207]; long bp [12.61, 3.79, 6.75]; turnover 0.001
  [N150] LOSER_X_DELAY = (rank(-(((delay(close, 20) / delay(close, 240)) - 1))) * rank((ts_corr(pct_change(close, 5), ts_sum(index_ret, 5), 240) - ts_corr(returns, index_ret, 240))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0019, -0.0015, 0.0036]

== Your task (round 16) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N80: Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives after a volume clim | factors: ['-(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))', 'where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)', '((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)']
   - 1 x crossover N17 x N107: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Instead of the cumulative long-run return, the shape of the annual return distribution mat]
   - 1 x crossover N4 x N35: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [Instead of the level of beta or idiosyncratic risk, the stability of market exposure and t]
   - 1 x crossover N4 x N17: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ]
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
