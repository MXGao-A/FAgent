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
      notes: Overnight mean is weak (0.012), overnight-intraday correlation flips, and the intraday-minus-overnight gap has stable IC (0.022-0.044) but zero residual; the overnight/intraday split is absorbed by ROC0/ROC1 features.
  N142 (explore, parent R, round 15): Failed limit-up attempts (the high reaches the price limit but the close falls back) and limit-down events are discrete  | tried 3, accepted 0, best |IC| 0.0268
      notes: Failed limit-up count and limit-down count have stable IC (0.013-0.040) but residual ~0 (absorbed by LIMITUP_COUNT250_NEG and volatility), post-limit-up drift is short-only; limit events are used up.
  N143 (explore, parent R, round 15): The opening auction price relative to the day's VWAP measures how much overnight order imbalance is paid for at the open | tried 3, accepted 0, best |IC| 0.0464
      notes: Open/VWAP premium is redundant with CLOSE_VWAP_GAP60_NEG, its std is short-only in 2019 despite strong IC (0.039-0.053), and the volume correlation flips; opening-auction pricing adds no long-side information.
  N144 (explore, parent R, round 15): Trading interruptions and listing seasoning carry information: stocks recently resumed from suspension have pent-up pric | tried 3, accepted 0, best |IC| 0.0141
      notes: Suspension count, listing age and young x attention are all weak (|IC| <= 0.014); interruptions and seasoning carry no usable signal in CSI 1000.
  N145 (mutate, parent N4, round 15): Instead of linear beta and residual risk, investors price nonlinear market exposure: stocks that do well when the market | tried 3, accepted 0, best |IC| 0.0024
      notes: Coskewness flips, overnight-market correlation and close-pressure std are redundant (residual flips); nonlinear market exposure adds nothing beyond beta and volatility features.
  N146 (mutate, parent N17, round 15): Instead of volume spikes, the timing of attention within the trading day matters: when abnormal trading concentrates in  | tried 3, accepted 0, best |IC| 0.0039
      notes: High-volume close/open VWAP gaps and low-volume range share have stable IC with long side in places but residual flips or < 0.005; intraday timing of attention is absorbed by VWAP gap and RANGE factors.
  N147 (mutate, parent N80, round 15): Instead of the cumulative annual return, the intermediate-horizon return from one to six months ago carries delayed info | tried 3, accepted 1, best |IC| 0.0229
      notes: Lagged rank-mean momentum was accepted (residual 0.007-0.014); price-based lagged momentum is redundant and the 20/120 rank-mean shift is short-only. Delayed cross-sectional rank averages are the working form.
  N148 (crossover, parent N80, round 15): Long-run losers recover when their market exposure is rising back toward normal, because rising comovement signals re-in | tried 3, accepted 0, best |IC| 0.0085
      notes: Loser x reintegration is weak, annual alpha and loser x stable beta flip; conditioning long reversal on changing market exposure does not work.
  N149 (crossover, parent N17, round 15): Attention shocks that coincide with market-wide turbulence are systematic and carry no information, while volume spikes  | tried 3, accepted 0, best |IC| 0.0123
      notes: Volume-|mkt| correlation flips in 2021, quiet-market spikes have stable IC (0.023-0.035) and long side but residual too small in 2020, and the post-spike decouple was a structural copy; market-conditioned attention is nearly but not quite new.
  N150 (crossover, parent N35, round 15): Co-movement measured at the weekly horizon differs from daily co-movement for slowly adjusting stocks; stocks whose week | tried 3, accepted 0, best |IC| 0.0018
      notes: Weekly-minus-daily correlation and loser x delay flip; weekly index correlation is redundant with CORR_INDEX120. Horizon-dependent co-movement is used up.
  N151 (explore, parent R, round 16): The shape of a stock's volume distribution (how concentrated trading is in a few days, and how low the liquidity floor s | tried 3, accepted 0, best |IC| 0.0100
      notes: Volume concentration (HHI) and median/mean volume have IC with a long side in 2019-2020, but the residual flips in 2021 and the DV floor flips; volume-distribution shape is absorbed by VSTD/VRATIO features.
  N152 (explore, parent R, round 16): Good and bad volatility are priced differently: the share of realised variance coming from down days and the asymmetry o | tried 3, accepted 0, best |IC| 0.0221
      notes: Downside variance share and jump net count flip in 2020, and the excess semideviation ratio is redundant with a -18 bp 2020 long side; the good/bad volatility split is not usable.
  N153 (explore, parent R, round 16): The weekly-horizon serial correlation of a stock's own returns measures whether it trends or mean-reverts at the holding | tried 3, accepted 0, best |IC| 0.0085
      notes: Weekly and biweekly return autocorrelations are weak (|IC| < 0.013) or flip; serial correlation at the holding horizon carries no signal.
  N154 (explore, parent R, round 16): Short-term reversal profits are concentrated in stable, high-quality names: a recent dip in a calm or persistently stron | tried 3, accepted 0, best |IC| 0.0021
      notes: Dip-in-quality interactions are near zero and flip, and the range variant was a copy of RANGE; conditioning short-term reversal on quality is dead.
  N155 (mutate, parent N4, round 16): Instead of how returns load on the market, the noise structure of the price process matters: variance ratios across hori | tried 3, accepted 0, best |IC| 0.0127
      notes: Variance ratio and overnight variance share are weak (0.010-0.013), Parkinson ratio was a copy of RANGE; noise-structure measures add nothing.
  N156 (mutate, parent N17, round 16): Instead of volume events, the price impact per unit of traded value (Amihud illiquidity), its recent shift, its instabil | tried 3, accepted 0, best |IC| 0.0110
      notes: Amihud shift has stable IC (0.023-0.039) but is redundant with a -11 bp 2020 long side, Amihud instability is redundant and impact asymmetry flips; price impact is absorbed by DV and volatility features.
  N157 (mutate, parent N80, round 16): Instead of cumulative long-run drift, annual return seasonality matters: a stock's return in the same calendar window on | tried 3, accepted 0, best |IC| 0.0063
      notes: All annual seasonality variants (week, month, excess week) flip sign in 2021; return seasonality does not exist in CSI 1000 at this horizon.
  N158 (crossover, parent N17, round 16): The distribution shape of abnormal volume and of returns earned on high-volume days, rather than counts of spikes, measu | tried 3, accepted 0, best |IC| 0.0127
      notes: Abnormal-volume skew flips in 2021, high-volume return skew is null, and the abnormal-volume 90% quantile has stable IC and long side but is redundant; abnormal-volume shape is covered by existing spike factors.
  N159 (crossover, parent N4, round 16): The stability of beta and of idiosyncratic risk, not their levels, is priced: stocks whose market exposure and residual  | tried 3, accepted 0, best |IC| 0.0299
      notes: Beta instability was a repeat, idio vol-of-vol flips in 2021 and the 20/250 idio vol shift is redundant; stability of risk exposures adds no new information.
  N160 (crossover, parent N4, round 16): Idiosyncratic risk means different things depending on whether it arrives with attention: idiosyncratic variance concent | tried 3, accepted 0, best |IC| 0.0118
      notes: High-volume idio variance share is redundant (residual flips), volume-idio correlation and quiet idio vol flip; splitting idiosyncratic risk by attention does not work.
  N161 (explore, parent R, round 17): The timing of a stock's recent price extremes and the linearity of its half-year path measure trend quality: stocks whos | tried 3, accepted 0, best |IC| 0.0074
  N162 (explore, parent R, round 17): Slowly-adjusting stocks respond to market moves with a one-day lag; the lagged response to the index and to breadth meas | tried 3, accepted 0, best |IC| 0.0111
  N163 (explore, parent R, round 17): Cross-sectional relative strength on days of market stress (low breadth) and on broad rallies measures defensive demand  | tried 3, accepted 0, best |IC| 0.0158
  N164 (explore, parent R, round 17): True gaps beyond the prior day's range (not ordinary open/close gaps) are discrete information events; whether they hold | tried 3, accepted 0, best |IC| 0.0102
  N165 (mutate, parent N4, round 17): Instead of how returns load on the market, the efficiency of the price path (net move per unit of total movement) separa | tried 3, accepted 0, best |IC| 0.0231
  N166 (mutate, parent N17, round 17): Instead of discrete volume spikes, the steady trend of a stock's cross-sectional attention rank measures gradual accumul | tried 3, accepted 0, best |IC| 0.0337
  N167 (mutate, parent N80, round 17): Instead of the cumulative long-run return, the annual relation between price direction and volume (signed volume flow an | tried 3, accepted 0, best |IC| 0.0125
  N168 (crossover, parent N17, round 17): The cross-sectional return distribution measured separately on high-volume and on quiet days reveals whether attention e | tried 3, accepted 1, best |IC| 0.0200
  N169 (crossover, parent N107, round 17): The dispersion of a stock's cross-sectional rank distribution and the stability of its monthly rank and index co-movemen | tried 3, accepted 1, best |IC| 0.0315
  N170 (crossover, parent N4, round 17): Market exposure differs between attention days and quiet days, and attention arriving on calm market days is idiosyncrat | tried 3, accepted 1, best |IC| 0.0162

== Over-used sub-formulas (rejected) ==
  ((close / open) - 1)
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (2 * ts_mean(volume, 60))
  (delay(close, 20) < delay(close, 250))
  (open / delay(close, 1))
  (volume < ts_mean(volume, 60))
  (volume > (2 * ts_mean(volume, 60)))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))
  ts_corr(returns, mkt_ret, 120)
  ts_corr(returns, mkt_ret, 20)
  ts_std((returns - mkt_ret), 120)
  ts_std((returns - mkt_ret), 60)

== Ledger: 510 candidates: unstable 188, redundant 138, weak 63, short_only 61, accepted 24, unoriginal 19, invalid 6, repeat 5, empty 3, too_complex 2, overused 1 ==

== Previous round (17) ==
  [N161] TREND_R2_SIGNED120 = (ts_rsquare(close, 120) * sign(ts_slope(close, 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0001, 0.0183, -0.0353]
  [N161] EXTREME_ORDER120 = ((ts_argmin(low, 120) - ts_argmax(high, 120)) / 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0065, -0.0125, 0.0282]
  [N161] RANK_MEAN_SLOPE60 = ts_slope(ts_mean(rank(returns), 20), 60)  -> redundant (residual IC [-0.0096, 0.0031, -0.0012] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0449, -0.0083, -0.0123]; long bp [13.52, -4.02, -7.83]; turnover 0.006
  [N162] LAG_INDEX_CORR120 = ts_corr(returns, delay(index_ret, 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0136, -0.0139, 0.0081]
  [N162] LAG_MKT_CORR_RATIO120 = (ts_corr(returns, delay(mkt_ret, 1), 120) / (abs(ts_corr(returns, mkt_ret, 60)) + 0.1))  -> weak (mean |Rank IC| 0.0111 < 0.015); Rank IC [-0.0152, -0.0181, -0.0001]
  [N162] LAG_BREADTH_CORR120 = ts_corr(returns, delay(mkt_breadth, 1), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.014, -0.0067, 0.0055]
  [N163] STRESS_DAY_EXRET120 = (ts_sum(where((mkt_breadth < 0.25), (returns - mkt_ret), 0), 120) / (ts_sum((mkt_breadth < 0.25), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0011, 0.0296, -0.0057]
  [N163] STRESS_RANK_MEAN120 = (ts_sum(where((mkt_breadth < 0.3), rank(returns), 0), 120) / (ts_sum((mkt_breadth < 0.3), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0124, 0.0389, -0.0039]
  [N163] RALLY_RANK_MEAN120_NEG = -((ts_sum(where((mkt_breadth > 0.7), rank(returns), 0), 120) / (ts_sum((mkt_breadth > 0.7), 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0035, 0.0129, -0.0021]
  [N164] GAP_UP_HOLD120 = ts_sum(where((open > delay(high, 1)), ((close - delay(high, 1)) / delay(high, 1)), 0), 120)  -> redundant (residual IC [0.0012, 0.005, -0.0066] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0289, -0.0299, -0.0309]; long bp [6.35, 17.87, 6.6]; turnover 0.009
  [N164] NET_TRUE_GAP120 = ts_sum(((open > delay(high, 1)) - (open < delay(low, 1))), 120)  -> weak (mean |Rank IC| 0.0102 < 0.015); Rank IC [0.0087, 0.0211, 0.0008]
  [N164] GAP_DOWN_ABSORB120 = ts_sum(where((open < delay(low, 1)), ((close - open) / open), 0), 120)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N165] EFFICIENCY_SIGNED60 = ((close - delay(close, 60)) / (ts_sum(abs(delta(close, 1)), 60) + 1e-06))  -> redundant (residual IC [-0.002, 0.0047, -0.0007] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.04, -0.0097, -0.0513]; long bp [11.99, -19.21, 13.67]; turnover 0.025
  [N165] EFFICIENCY_ABS120 = (abs((close - delay(close, 120))) / (ts_sum(abs(delta(close, 1)), 120) + 1e-06))  -> weak (mean |Rank IC| 0.0046 < 0.015); Rank IC [-0.0068, -0.006, -0.001]
  [N165] EXRET_EFFICIENCY120 = (ts_sum((returns - mkt_ret), 120) / (ts_sum(abs(returns), 120) + 1e-06))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0365, 0.0036, -0.0364]
  [N166] DV_RANK_SLOPE60 = ts_slope(rank(dollar_volume), 60)  -> short_only (top-quintile excess {'y2019': 0.08, 'y2020': -18.05, 'y2021': 7.84} bp/day: no long-side signal); Rank IC [-0.04, -0.0137, -0.0475]; long bp [0.08, -18.05, 7.84]; turnover 0.009
  [N166] DV_RANK_TREND_QUALITY120 = (ts_rsquare(rank(dollar_volume), 120) * sign(ts_slope(rank(dollar_volume), 120)))  -> redundant (residual IC [-0.0078, 0.0036, -0.0092] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0228, -0.022, -0.0515]; long bp [5.28, -6.31, 15.87]; turnover 0.003
  [N166] QUIET_ACCUMULATION60 = (rank(ts_slope(rank(dollar_volume), 60)) * rank(-(abs(ts_sum((returns - mkt_ret), 60)))))  -> redundant (residual IC [0.0059, 0.001, 0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0256, 0.0069, 0.0225]; long bp [4.95, -10.29, 6.1]; turnover 0.083
  [N167] SIGNED_VOL_FLOW250 = (ts_sum((sign(returns) * volume), 250) / (ts_sum(volume, 250) + 1))  -> weak (mean |Rank IC| 0.0125 < 0.015); Rank IC [-0.0258, -0.0011, -0.0106]
  [N167] PV_CORR250 = ts_corr(close, dollar_volume, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0044, -0.0217, 0.0025]
  [N167] RET_VOLCHG_CORR250 = ts_corr(returns, pct_change(volume, 1), 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0028, 0.0187, 0.0179]
  [N168] QUIET_DAY_RANK_MEAN120 = (ts_sum(where((volume < ts_mean(volume, 60)), rank(returns), 0), 120) / (ts_sum((volume < ts_mean(volume, 60)), 120) + 1))  -> accepted; Rank IC [0.0275, 0.045, 0.0217]; long bp [4.77, 21.86, 7.48]; turnover 0.009; residual IC [0.0006, 0.0091, 0.0061]
  [N168] SPIKE_RANK_LOWQ120 = ts_quantile(where((volume > (1.5 * ts_mean(volume, 60))), rank(returns), 0.5), 120, 0.1)  -> redundant (residual IC [0.003, -0.0017, 0.0003] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0156, 0.0113, 0.0276]; long bp [1.16, -1.1, 2.47]; turnover 0.005
  [N168] SPIKE_QUIET_RANK_GAP120 = (ts_mean(where((volume > (1.5 * ts_mean(volume, 60))), rank(returns), 0.5), 120) - ts_mean(where((volume < ts_mean(volume, 60)), rank(returns), 0.5), 120))  -> short_only (top-quintile excess {'y2019': -1.93, 'y2020': -12.91, 'y2021': 14.05} bp/day: no long-side signal); Rank IC [0.0118, 0.0056, 0.0426]; long bp [-1.93, -12.91, 14.05]; turnover 0.002
  [N169] RANK_IQR120_NEG = -((ts_quantile(rank(returns), 120, 0.75) - ts_quantile(rank(returns), 120, 0.25)))  -> short_only (top-quintile excess {'y2019': -2.82, 'y2020': 0.87, 'y2021': -5.67} bp/day: no long-side signal); Rank IC [0.0266, 0.027, 0.041]; long bp [-2.82, 0.87, -5.67]; turnover 0.004
  [N169] MONTHLY_RANK_INSTAB120_NEG = -(ts_std(ts_mean(rank(returns), 20), 120))  -> accepted; Rank IC [0.0245, 0.0182, 0.0288]; long bp [4.2, 3.74, -2.71]; turnover 0.001; residual IC [0.0059, 0.0038, 0.0074]
  [N169] INDEX_CORR_INSTAB120_NEG = -(ts_std(ts_corr(returns, index_ret, 20), 120))  -> redundant (residual IC [-0.0019, 0.0036, 0.0034] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0292, 0.0141, 0.0129]; long bp [10.79, 4.91, -0.81]; turnover 0.001
  [N170] SPIKE_DAY_BETA120 = (ts_sum(where((volume > (1.5 * ts_mean(volume, 60))), (returns * mkt_ret), 0), 120) / (ts_sum(where((volume > (1.5 * ts_mean(volume, 60))), (mkt_ret * mkt_ret), 0), 120) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0018, -0.0071, 0.0072]
  [N170] QUIET_DAY_INDEX_CORR120 = ts_corr(where((volume < ts_mean(volume, 60)), returns, 0), where((volume < ts_mean(volume, 60)), index_ret, 0), 120)  -> accepted; Rank IC [0.0267, 0.0074, 0.0262]; long bp [6.38, 5.95, 19.67]; turnover 0.005; residual IC [0.0031, 0.0025, 0.01]
  [N170] CALM_MKT_ATTENTION_RANK120 = ts_mean(where((abs(index_ret) < 0.005), rank((volume / ts_mean(volume, 20))), 0.5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0176, 0.0012, -0.0321]

== Your task (round 18) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N80: Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives after a volume clim | factors: ['-(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))', 'where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)', '((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)']
   - 1 x crossover N169 x N35: [The dispersion of a stock's cross-sectional rank distribution and the stability of its mon] x [Instead of the level of beta or idiosyncratic risk, the stability of market exposure and t]
   - 1 x crossover N17 x N107: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Instead of the cumulative long-run return, the shape of the annual return distribution mat]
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
