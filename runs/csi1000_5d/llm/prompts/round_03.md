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

== Library: 25 factors in 13 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Root holds only the 20 short-horizon (1-20 day) Alpha158 seeds on price, volume ratio, range and price position; no evidence yet beyond them, so round 1 spreads over event flags, gaps, liquidity, market-relative, long-horizon and distribution-shape mechanisms that the seeds and Alpha158 PCs do not r
  N1 (explore, parent R, round 1): Price-limit events (limit-up closes, failed limit-up touches, limit-down closes) mark speculative attention and supply-d | tried 3, accepted 0, best |IC| 0.0441
      notes: Limit-event counts have strong, sign-stable negative IC (-0.04 to -0.07) but are absorbed by Alpha158 short-term momentum/volatility (residual IC mixed sign) or only work on the short side; raw counts mostly re-express recent extreme returns.
  N2 (explore, parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor groups, and their persis | tried 3, accepted 0, best |IC| 0.0324
      notes: Overnight/intraday split is unstable at 20-60 days (IC sign flips) and the intraday-minus-overnight spread is short-only; the overnight leg alone carries little stable cross-sectional information.
  N3 (explore, parent R, round 1): Liquidity level and liquidity trends earn a premium: illiquid stocks and stocks whose traded value is drying up relative | tried 3, accepted 0, best |IC| 0.0353
      notes: Liquidity level and trend give sign-stable IC (-0.01 to -0.05) but no long-side edge and are largely captured by Alpha158 volume features; liquidity needs to be conditioned on something else to help picking winners.
  N4 (explore, parent R, round 1): Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low- | tried 3, accepted 2, best |IC| 0.0226
      notes: Most productive node: IDIO_VOL60 (residual IC -0.024/-0.031/-0.013) and CORR_INDEX120 (residual IC barely positive in 2020) joined; plain beta is unstable, so co-movement structure at 60-120 days is informative while beta level is not.
  N5 (explore, parent R, round 1): Long-horizon (6-12 month) trend and price position carry information beyond the 5-60 day Alpha158 window. | tried 3, accepted 0, best |IC| 0.0126
      notes: 6-12 month momentum, 250-day price position and trend R-squared all flip sign across years; long-horizon trend level is not a stable signal in CSI 1000.
  N6 (explore, parent R, round 1): The shape of the return distribution (extreme daily gains, skewness, downside asymmetry) captures lottery preference, wh | tried 3, accepted 0, best |IC| 0.0504
      notes: MAX_RET20 has strong negative IC (-0.04 to -0.06) but is short-only; skew and downside asymmetry are redundant with Alpha158 volatility features; lottery effect is real but sits on the short side.
  N7 (explore, parent R, round 1): How volume aligns with price moves and with the VWAP reveals whether trading is informed accumulation or noisy speculati | tried 3, accepted 0, best |IC| 0.0269
      notes: Volume-price alignment and VWAP deviation are weak or redundant; up-day volume share is short-only; short-window volume-price interactions are already spanned by Alpha158 CORR/CORD features.
  N8 (explore, parent R, round 1): Average intraday bar structure over a month (where the close and VWAP sit in the daily range, how long upper shadows are | tried 3, accepted 0, best |IC| 0.0072
      notes: Monthly-average bar structure (close location, upper shadow, VWAP position) is weak and sign-unstable; this direction looks exhausted.
  N9 (explore, parent R, round 1): Behaviour relative to the market in specific market states (down days, broad rallies) and consistency of beating the mar | tried 3, accepted 0, best |IC| 0.0205
      notes: Market-state-conditional relative returns have negative IC but are short-only or redundant with reversal; conditioning plain excess returns on market states adds little.
  N10 (explore, parent R, round 1): Volatility regime shifts (recent volatility or range versus a longer baseline) and listing age signal changing uncertain | tried 3, accepted 0, best |IC| 0.0293
      notes: Volatility/range regime ratios are sign-stable negative but short-only; listing age is just below the IC threshold (0.014) with rising strength, suggesting a weak but persistent age effect.
  N11 (explore, parent R, round 2): Small caps respond to market-wide news with a delay; stocks whose returns load on yesterday's market move (slow informat | tried 3, accepted 0, best |IC| 0.0113
  N12 (explore, parent R, round 2): Investors under-react to information that arrives in many small steps (frog-in-the-pan) and over-react to discrete jumps | tried 3, accepted 0, best |IC| 0.0155
  N13 (explore, parent R, round 2): Retail attention in small caps is driven by market-wide sentiment; stocks whose trading activity surges with market brea | tried 3, accepted 0, best |IC| 0.0161
  N14 (explore, parent R, round 2): Volume-price relations at long horizons (4-12 months) capture accumulation and distribution by slower investors, distinc | tried 3, accepted 0, best |IC| 0.0158
  N15 (mutate, parent N4, round 2): Instead of return beta, commonality in volatility and trading activity with the market (range and volume reacting to mar | tried 3, accepted 0, best |IC| 0.0179
  N16 (mutate, parent N6, round 2): Attention-driven lottery demand shows up in the distribution of trading activity (volume spikes and their skew) rather t | tried 3, accepted 0, best |IC| 0.0240
  N17 (mutate, parent N1, round 2): Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attent | tried 3, accepted 2, best |IC| 0.0093
  N18 (crossover, parent N4, round 2): Price-limit and jump events are informative mainly when they are idiosyncratic: a limit-up on a down-market day is genui | tried 3, accepted 0, best |IC| 0.0046
  N19 (crossover, parent N3, round 2): Overnight and intraday returns mean different things depending on liquidity: overnight gaps on thin trading are noise th | tried 3, accepted 1, best |IC| 0.0159
  N20 (crossover, parent N6, round 2): Lottery demand in A-shares is expressed mostly overnight (retail orders at the open), so the shape of the overnight-gap  | tried 3, accepted 0, best |IC| 0.0247

== Over-used sub-formulas (rejected) ==
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))

== Ledger: 60 candidates: unstable 19, redundant 16, short_only 14, accepted 5, weak 5, invalid 1 ==

== Previous round (2) ==
  [N11] LAG_INDEX_CORR60 = ts_corr(returns, delay(index_ret, 1), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0043, 0.0023, -0.0007]
  [N11] DELAY_SHARE120 = (ts_corr(returns, delay(mkt_ret, 1), 120) - ts_corr(returns, mkt_ret, 120))  -> redundant (residual IC [0.0055, 0.0027, -0.0029] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0462, -0.0246, -0.0301]; long bp [11.22, 1.19, 19.09]; turnover 0.007
  [N11] LAG_BETA120 = (ts_cov(returns, delay(mkt_ret, 1), 120) / ((ts_std(mkt_ret, 120) * ts_std(mkt_ret, 120)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0145, -0.0236, 0.0043]
  [N12] FIP_ID60 = (sign(ts_sum(returns, 60)) * (ts_mean((returns < 0), 60) - ts_mean((returns > 0), 60)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0175, 0.0188, -0.0014]
  [N12] PATH_EFF120 = (ts_sum(returns, 120) / (ts_sum(abs(returns), 120) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0249, 0.0137, -0.0353]
  [N12] UP_DAY_STREAK_SHARE60 = (ts_mean(((returns > 0) * (delay(returns, 1) > 0)), 60) - ts_mean(((returns < 0) * (delay(returns, 1) < 0)), 60))  -> short_only (top-quintile excess {'y2019': 10.35, 'y2020': -16.48, 'y2021': 0.89} bp/day: no long-side signal); Rank IC [-0.0206, -0.0019, -0.023]; long bp [10.35, -16.48, 0.89]; turnover 0.011
  [N13] VOL_BREADTH_CORR60 = ts_corr(log((volume + 1)), mkt_breadth, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0279, 0.0325, -0.0122]
  [N13] DV_ABSMKT_CORR120 = ts_corr(delta(log((dollar_volume + 1)), 1), abs(mkt_ret), 120)  -> redundant (residual IC [0.0081, 0.0065, 0.0] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0358, 0.0227, 0.015]; long bp [4.1, -2.75, 2.06]; turnover 0.009
  [N13] EXRET_AUTOCORR60 = ts_corr((returns - mkt_ret), delay((returns - mkt_ret), 1), 60)  -> redundant (residual IC [-0.0064, 0.0054, 0.0054] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0293, -0.0093, -0.0129]; long bp [11.26, -4.45, 4.57]; turnover 0.026
  [N14] PV_CORR120 = ts_corr(close, log((volume + 1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0221, -0.0341, 0.0087]
  [N14] TURN_RANK250 = ts_rank(ts_mean(dollar_volume, 5), 250)  -> invalid (look-back 255 > 252 days)
  [N14] RET_DVOL_CORR120 = ts_corr(returns, delta(log((volume + 1)), 1), 120)  -> redundant (residual IC [0.0013, 0.0079, -0.0001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0249, -0.0043, -0.0164]; long bp [6.95, -8.4, 4.53]; turnover 0.006
  [N15] RANGE_MKT_COMMON60 = ts_corr(((high - low) / close), abs(mkt_ret), 60)  -> redundant (residual IC [0.0018, 0.0018, -0.0016] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0367, 0.0078, 0.025]; long bp [7.12, -17.82, 13.6]; turnover 0.02
  [N15] VOL_INDEX_COMMON60 = ts_corr(log((volume + 1)), abs(index_ret), 60)  -> short_only (top-quintile excess {'y2019': 3.7, 'y2020': -6.36, 'y2021': 1.02} bp/day: no long-side signal); Rank IC [0.0339, 0.0116, 0.0083]; long bp [3.7, -6.36, 1.02]; turnover 0.019
  [N15] COCRASH_COUNT120 = (ts_sum(((returns < -0.05) * (mkt_ret < -0.015)), 120) - ts_sum(((returns < -0.05) * (mkt_ret > -0.015)), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0024, -0.001, 0.0232]
  [N16] VOL_SKEW60 = ts_skew(log((volume + 1)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0021, -0.0027, 0.0109]
  [N16] VOL_PEAK_MEDIAN120 = log(((ts_max(volume, 120) + 1) / (ts_median(volume, 120) + 1)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0371, -0.0351, 0.0001]
  [N16] DV_QUANTILE_GAP120 = log(((ts_quantile(dollar_volume, 120, 0.9) + 1) / (ts_quantile(dollar_volume, 120, 0.1) + 1)))  -> redundant (residual IC [-0.0117, -0.0117, 0.0057] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0483, -0.045, -0.0141]; long bp [27.54, 32.09, 3.31]; turnover 0.003
  [N17] VOL_SPIKE_AGE60 = ts_argmax(volume, 60)  -> accepted; Rank IC [-0.0454, -0.0179, -0.0287]; long bp [15.74, -4.47, 3.68]; turnover 0.061; residual IC [-0.0123, -0.005, -0.0016]
  [N17] SPIKE_DAY_RET60 = ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)  -> accepted; Rank IC [-0.0452, -0.0392, -0.0457]; long bp [9.21, -6.47, 11.37]; turnover 0.019; residual IC [-0.0007, -0.0086, -0.0142]
  [N17] QUIET_DAYS20 = ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0089, -0.0065, 0.0256]
  [N18] LU_DOWNMKT120 = ts_sum((limit_up * (mkt_ret < 0)), 120)  -> redundant (residual IC [-0.0085, -0.007, 0.0038] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0472, -0.0418, -0.0233]; long bp [nan, nan, nan]; turnover 0.007
  [N18] LD_UPMKT120 = ts_sum((limit_down * (mkt_ret > 0)), 120)  -> redundant (residual IC [-0.0039, -0.0095, -0.001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0176, -0.0237, -0.0153]; long bp [nan, nan, nan]; turnover 0.008
  [N18] IDIO_JUMP_NET60 = (ts_sum(((returns - mkt_ret) > 0.06), 60) - ts_sum(((returns - mkt_ret) < -0.06), 60))  -> redundant (residual IC [-0.0021, 0.0026, 0.0026] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0484, -0.0342, -0.0459]; long bp [4.59, -6.74, 10.92]; turnover 0.019
  [N19] OVN_ILLIQ20 = ts_mean((abs(((open / delay(close, 1)) - 1)) / (dollar_volume + 1)), 20)  -> short_only (top-quintile excess {'y2019': -1.57, 'y2020': -0.82, 'y2021': -3.12} bp/day: no long-side signal); Rank IC [0.0071, 0.0156, 0.025]; long bp [-1.57, -0.82, -3.12]; turnover 0.006
  [N19] OVN_VOLSHOCK_CORR60 = ts_corr(((open / delay(close, 1)) - 1), log(((volume + 1) / (ts_mean(volume, 20) + 1))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0008, 0.0145, -0.0086]
  [N19] HIGHDV_INTRA20 = ts_sum(where((dollar_volume > ts_mean(dollar_volume, 20)), ((close / open) - 1), 0), 20)  -> accepted; Rank IC [-0.0706, -0.0323, -0.0406]; long bp [26.91, 0.58, 0.21]; turnover 0.057; residual IC [-0.0092, -0.0061, -0.0071]
  [N20] OVN_SKEW60 = ts_skew(((open / delay(close, 1)) - 1), 60)  -> weak (mean |Rank IC| 0.0129 < 0.015); Rank IC [-0.0137, -0.0227, -0.0024]
  [N20] INTRA_MINUS_OVN_MAX20 = (ts_max(((close / open) - 1), 20) - ts_max(((open / delay(close, 1)) - 1), 20))  -> short_only (top-quintile excess {'y2019': -11.8, 'y2020': -12.58, 'y2021': 0.06} bp/day: no long-side signal); Rank IC [-0.022, -0.0163, -0.0358]; long bp [-11.8, -12.58, 0.06]; turnover 0.059
  [N20] OVN_DOWN_UP_VOL60 = (ts_std(min(((open / delay(close, 1)) - 1), 0), 60) / (ts_std(max(((open / delay(close, 1)) - 1), 0), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0069 < 0.015); Rank IC [0.0065, 0.0119, 0.0023]

== Your task (round 3) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N4: Systematic exposure to the pool's equal-weighted market and the idiosyncratic residual risk are priced differently: low-beta, low-idiosyncra | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', 'ts_corr(returns, index_ret, 120)', 'ts_std((returns - ((ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12)) * mkt_ret)), 60)']
   - 1 x mutate N17: Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time elapsed since them mark attention shocks whose aft | factors: ['ts_argmax(volume, 60)', 'ts_sum(where((volume > (2 * ts_mean(volume, 60))), (returns - mkt_ret), 0), 60)', 'ts_sum((volume < (0.5 * ts_mean(volume, 60))), 20)']
   - 1 x mutate N19: Overnight and intraday returns mean different things depending on liquidity: overnight gaps on thin trading are noise that reverses, while i | factors: ['ts_mean((abs(((open / delay(close, 1)) - 1)) / (dollar_volume + 1)), 20)', 'ts_corr(((open / delay(close, 1)) - 1), log(((volume + 1) / (ts_mean(volume, 20) + 1))), 60)', 'ts_sum(where((dollar_volume > ts_mean(dollar_volume, 20)), ((close / open) - 1), 0), 20)']
   - 1 x crossover N19 x N6: [Overnight and intraday returns mean different things depending on liquidity: overnight gap] x [The shape of the return distribution (extreme daily gains, skewness, downside asymmetry) c]
   - 1 x crossover N17 x N1: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [Price-limit events (limit-up closes, failed limit-up touches, limit-down closes) mark spec]
   - 1 x crossover N17 x N6: [Abnormal volume events (spikes and dry-ups relative to a quarterly baseline) and the time ] x [The shape of the return distribution (extreme daily gains, skewness, downside asymmetry) c]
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
