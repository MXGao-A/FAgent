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
      notes: 120-day trend R2 and extreme ordering flip sign across years and the slope of the monthly rank mean is redundant; trend-quality and extreme-timing measures carry no stable signal.
  N162 (explore, parent R, round 17): Slowly-adjusting stocks respond to market moves with a one-day lag; the lagged response to the index and to breadth meas | tried 3, accepted 0, best |IC| 0.0111
      notes: Lagged index, market and breadth correlations are weak (|IC| <= 0.018) or flip; one-day delayed market response is not priced in CSI 1000.
  N163 (explore, parent R, round 17): Cross-sectional relative strength on days of market stress (low breadth) and on broad rallies measures defensive demand  | tried 3, accepted 0, best |IC| 0.0158
      notes: Stress-day and rally-day relative strength flips in 2021 despite a 0.039 IC in 2020; breadth-conditioned relative strength is regime-dependent.
  N164 (explore, parent R, round 17): True gaps beyond the prior day's range (not ordinary open/close gaps) are discrete information events; whether they hold | tried 3, accepted 0, best |IC| 0.0102
      notes: True gap-up hold has stable IC (~-0.03) and a long side but zero residual, net gap count is weak and gap-down absorption was a ROC0 copy; true gaps are absorbed by existing features.
  N165 (mutate, parent N4, round 17): Instead of how returns load on the market, the efficiency of the price path (net move per unit of total movement) separa | tried 3, accepted 0, best |IC| 0.0231
      notes: Signed path efficiency is redundant with a -19 bp 2020 long side, absolute efficiency is null and excess-return efficiency flips; path efficiency is just momentum.
  N166 (mutate, parent N17, round 17): Instead of discrete volume spikes, the steady trend of a stock's cross-sectional attention rank measures gradual accumul | tried 3, accepted 0, best |IC| 0.0337
      notes: DV rank slope has stable IC but is short-only, DV rank trend quality and quiet accumulation are redundant; attention-rank trends add no long-side information.
  N167 (mutate, parent N80, round 17): Instead of the cumulative long-run return, the annual relation between price direction and volume (signed volume flow an | tried 3, accepted 0, best |IC| 0.0125
      notes: Annual signed volume flow is weak and annual price-volume correlations flip; the annual direction-volume relation carries no signal.
  N168 (crossover, parent N17, round 17): The cross-sectional return distribution measured separately on high-volume and on quiet days reveals whether attention e | tried 3, accepted 1, best |IC| 0.0200
      notes: Quiet-day rank mean was accepted (residual 0.006-0.009 in 2020-2021); spike-day lower rank quantile is redundant and the spike-quiet gap is short-only. Quiet-day rank conditioning is the working form.
  N169 (crossover, parent N107, round 17): The dispersion of a stock's cross-sectional rank distribution and the stability of its monthly rank and index co-movemen | tried 3, accepted 1, best |IC| 0.0315
      notes: Monthly rank instability was accepted (residual 0.004-0.007); rank IQR is short-only and index-correlation instability is redundant. Stability of rank-based measures works, correlation stability does not.
  N170 (crossover, parent N4, round 17): Market exposure differs between attention days and quiet days, and attention arriving on calm market days is idiosyncrat | tried 3, accepted 1, best |IC| 0.0162
      notes: Quiet-day index correlation was accepted (residual 0.0025-0.010); spike-day beta flips and calm-market attention flips. Quiet-day co-movement is the usable split.
  N171 (explore, parent R, round 18): The stability of a stock's cross-sectional liquidity rank measures how dependable its investor base is: stocks whose att | tried 3, accepted 0, best |IC| 0.0261
  N172 (explore, parent R, round 18): Where within the daily range the volume trades and how often prices are rejected from the highs, averaged over months, r | tried 3, accepted 0, best |IC| 0.0255
  N173 (explore, parent R, round 18): The cross-sectional alignment between a stock's attention rank and its return rank shows whether volume follows good new | tried 3, accepted 0, best |IC| 0.0140
  N174 (explore, parent R, round 18): Investors anchor on the annual high and low: stocks near their 52-week high are under-reacted to good news (anchoring),  | tried 3, accepted 0, best |IC| 0.0227
  N175 (mutate, parent N4, round 18): Instead of exposure to the equal-weighted market, exposure to the large-versus-small style spread (benchmark index minus | tried 3, accepted 0, best |IC| 0.0132
  N176 (mutate, parent N17, round 18): Instead of volume events, intraday range events mark information shocks: abnormal range expansions carry post-event drif | tried 3, accepted 0, best |IC| 0.0000
  N177 (mutate, parent N80, round 18): Instead of long-run price reversal, long-run volatility regimes are priced: stocks whose current risk has risen far abov | tried 3, accepted 0, best |IC| 0.0346
  N178 (crossover, parent N169, round 18): Stable cross-sectional rank behaviour combined with stable, symmetric market exposure of that rank identifies dependable | tried 3, accepted 0, best |IC| 0.0086
  N179 (crossover, parent N17, round 18): The annual return-distribution tails mean different things depending on volume: big quiet up-moves are informed and pers | tried 3, accepted 0, best |IC| 0.0000
  N180 (crossover, parent N80, round 18): Long-run drift earned quietly and the shape of the lagged annual rank distribution together separate persistent winners: | tried 3, accepted 0, best |IC| 0.0038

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

== Ledger: 540 candidates: unstable 199, redundant 144, short_only 64, weak 64, accepted 24, unoriginal 23, invalid 10, repeat 6, empty 3, too_complex 2, overused 1 ==

== Previous round (18) ==
  [N171] DV_RANK_STD120_NEG = -(ts_std(rank(dollar_volume), 120))  -> repeat (already tested in an earlier round); Rank IC [0.0335, 0.0411, 0.0038]; long bp [8.19, 16.39, -3.51]; turnover 0.001
  [N171] DV_RANK_FLOOR_GAP120 = (ts_quantile(rank(dollar_volume), 120, 0.1) - ts_mean(rank(dollar_volume), 120))  -> redundant (residual IC [0.0011, 0.0069, -0.0134] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0278, 0.0382, 0.0061]; long bp [3.7, 13.92, -5.92]; turnover 0.002
  [N171] DV_RANK_RANGE60_NEG = -((ts_max(rank(dollar_volume), 60) - ts_min(rank(dollar_volume), 60)))  -> redundant (residual IC [0.0008, 0.0086, -0.0099] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0307, 0.0352, 0.0071]; long bp [6.13, 10.29, -4.59]; turnover 0.011
  [N172] VWAP_MID_POS60 = ts_mean(((vwap - ((high + low) / 2)) / ((high - low) + (0.001 * close))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0008, 0.0022, -0.0221]
  [N172] UPPER_SHADOW_SHARE120 = ts_mean(((high - max(open, close)) / ((high - low) + (0.001 * close))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0095, 0.0064, -0.0088]
  [N172] LOWER_SHADOW_RANK60 = ts_mean(rank(((min(open, close) - low) / close)), 60)  -> short_only (top-quintile excess {'y2019': -9.87, 'y2020': -7.44, 'y2021': 2.8} bp/day: no long-side signal); Rank IC [-0.02, -0.0182, -0.0382]; long bp [-9.87, -7.44, 2.8]; turnover 0.003
  [N173] RANK_RET_DV_CORR120 = ts_corr(rank(returns), rank(dollar_volume), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0122, 0.0025, -0.0322]
  [N173] LEAD_ATTENTION_RANK_CORR120 = ts_corr(rank(returns), delay(rank(dollar_volume), 1), 120)  -> weak (mean |Rank IC| 0.0085 < 0.015); Rank IC [-0.0001, -0.004, -0.0215]
  [N173] EXRET_UPDAY_DV_SHARE60 = (ts_sum(where((returns > mkt_ret), dollar_volume, 0), 60) / (ts_sum(dollar_volume, 60) + 1))  -> redundant (residual IC [-0.009, -0.0, -0.0016] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0442, -0.0184, -0.044]; long bp [13.36, -11.9, 11.34]; turnover 0.025
  [N174] PRICE_POS250 = ((close - ts_min(low, 250)) / ((ts_max(high, 250) - ts_min(low, 250)) + (0.001 * close)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0199, 0.0162, -0.0268]
  [N174] ANNUAL_HIGH_GAP250 = ((close / ts_max(high, 250)) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0056, 0.0313, -0.0085]
  [N174] VOLSCALED_LOW_DIST250 = (((close / ts_min(low, 250)) - 1) / ((ts_std(returns, 250) * 15.8) + 0.01))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.035, 0.004, -0.037]
  [N175] STYLE_SPREAD_CORR120 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.026, 0.0073, -0.0106]
  [N175] STYLE_SPREAD_BETA120 = (ts_cov((returns - mkt_ret), (index_ret - mkt_ret), 120) / ((ts_std((index_ret - mkt_ret), 120) * ts_std((index_ret - mkt_ret), 120)) + 1e-08))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.029, 0.0156, -0.0051]
  [N175] RANK_BREADTH_CORR120 = ts_corr(rank(returns), mkt_breadth, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0005, -0.0322, 0.0039]
  [N176] RANGE_SPIKE_EXRET120 = ts_sum(where((((high - low) / open) > (2 * ts_mean(((high - low) / open), 60))), (returns - mkt_ret), 0), 120)  -> unoriginal (structural similarity 1.00 with RANGE)
  [N176] RANGE_SQUEEZE_COUNT60 = ts_sum((((high - low) / open) < (0.6 * ts_mean(((high - low) / open), 60))), 60)  -> unoriginal (structural similarity 1.00 with RANGE)
  [N176] RANGE_SHOCK_AGE120 = ts_argmax(((high - low) / open), 120)  -> unoriginal (structural similarity 1.00 with RANGE)
  [N177] VOL_REGIME20_250_NEG = -((ts_std(returns, 20) / (ts_std(returns, 250) + 1e-06)))  -> short_only (top-quintile excess {'y2019': -12.38, 'y2020': -15.17, 'y2021': 1.81} bp/day: no long-side signal); Rank IC [0.0322, 0.0216, 0.0471]; long bp [-12.38, -15.17, 1.81]; turnover 0.028
  [N177] VOL_TREND120_NEG = -((ts_slope(ts_std(returns, 20), 120) / (ts_mean(ts_std(returns, 20), 120) + 1e-06)))  -> redundant (residual IC [-0.003, 0.0023, 0.0039] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0103, 0.0166, 0.0397]; long bp [-4.85, -5.22, 17.53]; turnover 0.001
  [N177] RANK_ABSRET_SHIFT20_250_NEG = -((ts_mean(rank(abs(returns)), 20) - ts_mean(rank(abs(returns)), 250)))  -> short_only (top-quintile excess {'y2019': 0.68, 'y2020': -16.48, 'y2021': 5.15} bp/day: no long-side signal); Rank IC [0.041, 0.0165, 0.0462]; long bp [0.68, -16.48, 5.15]; turnover 0.026
  [N178] RANK_MKT_CORR_INSTAB120_NEG = -(ts_std(ts_corr(rank(returns), mkt_ret, 20), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.009, -0.0011, 0.0133]
  [N178] RANK_UPDOWN_ASYM120 = (ts_mean(where((mkt_ret > 0), rank(returns), 0.5), 120) - ts_mean(where((mkt_ret < 0), rank(returns), 0.5), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0045, -0.0251, 0.0037]
  [N178] RANK_STAB_X_DOWN_RANK120 = (rank(-(ts_std(rank(returns), 60))) * rank(ts_mean(where((mkt_ret < 0), rank(returns), 0.5), 120)))  -> unoriginal (structural similarity 1.00 with RANK_RET_STD60_NEG)
  [N179] QUIET_UPPER_TAIL250 = ts_quantile(where((volume < (0.7 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 250, 0.97)  -> invalid (look-back 310 > 252 days)
  [N179] SPIKE_LOWER_TAIL250 = ts_quantile(where((volume > (1.5 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 250, 0.03)  -> invalid (look-back 310 > 252 days)
  [N179] EXTREME_RANK_ATTENTION_CORR250 = ts_corr(abs((rank(returns) - 0.5)), rank((volume / ts_mean(volume, 20))), 250)  -> invalid (look-back 270 > 252 days)
  [N180] LAGGED_RANK_MEDIAN230 = delay(ts_median(rank(returns), 230), 20)  -> redundant (residual IC [0.003, -0.005, -0.0094] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0333, 0.0432, 0.0074]; long bp [15.22, 23.89, 1.87]; turnover 0.015
  [N180] LAGGED_RANK_SKEW120 = delay(ts_skew(rank(returns), 120), 20)  -> redundant (residual IC [-0.0035, 0.0055, -0.0063] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0282, -0.0365, -0.0116]; long bp [9.22, 24.6, 4.04]; turnover 0.013
  [N180] QUIET_UPSIDE_SHARE250 = (ts_sum(where((volume < (0.8 * ts_mean(volume, 60))), max((returns - mkt_ret), 0), 0), 250) / (ts_sum(max((returns - mkt_ret), 0), 250) + 1e-06))  -> invalid (look-back 310 > 252 days)

== Your task (round 19) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N80: Long-run reversal is cleanest in the drift accumulated without attention events, and annual losers whose trading revives after a volume clim | factors: ['-(delay(ts_sum(where((volume < ts_mean(volume, 60)), (returns - mkt_ret), 0), 150), 20))', 'where((delay(close, 20) < delay(close, 250)), (ts_mean(dollar_volume, 20) / (ts_mean(dollar_volume, 250) + 1)), 0)', '((ts_argmax(volume, 250) - ts_argmin(close, 250)) / 250)']
   - 1 x crossover N4 x N107: [Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual ris] x [Instead of the cumulative long-run return, the shape of the annual return distribution mat]
   - 1 x crossover N17 x N169: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [The dispersion of a stock's cross-sectional rank distribution and the stability of its mon]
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
