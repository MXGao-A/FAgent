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
  * rank correlation with every library factor < 0.7;
  * its family is not full: a family is a group of factors with |rank correlation| >= 0.5; at most 4 per family.
  Candidates that pass join strongest first.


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

== Library: 71 factors in 42 families (family size, representative, stats) ==
  [6 FULL] ROC5 = (close - delay(close, 5)) / delay(close, 5) | seed
        also: ROC10, RSV5, RSV10, LOW_RATIO5, MA_RATIO5_10
  [4 FULL] ROC0 = (close - open) / open | seed
        also: ROC1, SHADOW_RATIO, BODY_RATIO
  [4 FULL] IVOL60 = -(ts_std((returns - mkt_ret), 60)) | Rank IC [0.0567, 0.0572, 0.0645] | long bp [6.3, 8.11, 16.12] | turnover 0.004
        also: GAP_STD20, MKT_CORR60, LOG_DVOL60
  [4 FULL] TREND_SHARPE60 = (ts_slope(log(close), 60) / (ts_std(returns, 60) + 1e-12)) | Rank IC [-0.02, -0.0034, -0.0548] | long bp [6.15, -11.05, 17.18] | turnover 0.002
        also: ITAIL_ASYM60, FIP_ID60, EXCURSION_ASYM60
  [4 FULL] SKEW60 = -(ts_skew(returns, 60)) | Rank IC [0.0295, 0.0106, 0.0169] | long bp [9.65, -10.72, 5.19] | turnover 0.025
        also: UP_DOWN_IVOL60, RET_RANGE_CORR60, IDIO_DVOL_CHANGE_CORR60
  [3] ROC20 = (close - delay(close, 20)) / delay(close, 20) | seed
        also: MA_RATIO10_20, VMAX_RET_SIGN20
  [3] VOL_AUTOCORR60 = -(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60)) | Rank IC [0.0232, 0.032, 0.0064] | long bp [11.76, 26.01, -11.24] | turnover 0.008
        also: VOL_TAIL_RATIO60, VOLW_IDIO_RATIO60
  [3] RANGE_ABSRET60 = -((ts_mean(log((high / low)), 60) / (ts_mean(abs(returns), 60) + 1e-12))) | Rank IC [-0.0231, -0.0365, -0.0195] | long bp [4.63, 19.2, 4.36] | turnover 0.018
        also: RANGE_OVERLAP60, CLV_STD60
  [2] VRATIO5 = volume / ts_mean(volume, 5) | seed
        also: VRATIO10
  [2] RANGE = (high - low) / open | seed
        also: VOLATILITY5
  [2] VOLATILITY10 = ts_std(close, 10) / close | seed
        also: RET_VOL5
  [2] DVOL_INSTAB20 = -(ts_std(log((dollar_volume + 1)), 20)) | Rank IC [0.0666, 0.0369, 0.0215] | long bp [23.03, 12.59, -6.27] | turnover 0.037
        also: PV_CORR20
  [2] VOL_RESPONSE60 = -(ts_corr(delay(returns, 1), log((volume + 1)), 60)) | Rank IC [0.0348, 0.03, 0.026] | long bp [10.88, 10.84, -0.14] | turnover 0.03
        also: LEVERAGE_EFFECT60
  [2] UPVOL_PEAK_AGE120 = ts_argmax(where((returns > mkt_ret), dollar_volume, 0), 120) | Rank IC [-0.0405, -0.0241, -0.0417] | long bp [17.52, 3.21, 16.41] | turnover 0.037
        also: DOWNVOL_PEAK_AGE120
  [1] VSTD5_RATIO = ts_std(volume, 5) / ts_mean(volume, 5) | seed
  [1] HIGH_RATIO5 = close / ts_max(high, 5) - 1 | seed
  [1] VMAX_AGE60 = ts_argmax(volume, 60) | Rank IC [-0.0454, -0.0179, -0.0245] | long bp [15.74, -4.47, 1.63] | turnover 0.061
  [1] LIMITDOWN_CNT60 = -(ts_sum(limit_down, 60)) | Rank IC [0.0193, 0.022, 0.0233] | long bp [nan, -65.11, nan] | turnover 0.014
  [1] DELAY_SHARE60 = (abs(ts_corr(returns, delay(mkt_ret, 1), 60)) / ((abs(ts_corr(returns, delay(mkt_ret, 1), 60)) + abs(ts_corr(returns, mkt_ret, 60))) + 1e-06)) | Rank IC [-0.0226, -0.0111, -0.0234] | long bp [10.62, -1.52, 9.7] | turnover 0.069
  [1] BROKEN_LIMIT60 = -(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60)) | Rank IC [0.0429, 0.0465, 0.0465] | long bp [40.63, -4.76, nan] | turnover 0.012
  [1] RANGE_VOLVOL60 = -((ts_std(log((high / low)), 60) / (ts_mean(log((high / low)), 60) + 1e-12))) | Rank IC [0.0515, 0.0423, 0.0016] | long bp [30.76, 18.62, 8.16] | turnover 0.013
  [1] RANGE_VOL_CORR60 = -(ts_corr(log((high / low)), log((volume + 1)), 60)) | Rank IC [0.0416, 0.0264, 0.0125] | long bp [17.33, 7.19, 10.61] | turnover 0.017
  [1] HIGH_AGE120 = ts_argmax(high, 120) | Rank IC [-0.0289, -0.0062, -0.0286] | long bp [13.01, -9.09, 14.88] | turnover 0.032
  [1] VOL_CLUSTER60 = -(ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 60)) | Rank IC [0.0336, 0.0295, 0.0001] | long bp [18.97, 13.32, -8.75] | turnover 0.021
  [1] PRICE_RANGE_CORR60 = -(ts_corr(close, log((high / low)), 60)) | Rank IC [0.0496, 0.035, 0.017] | long bp [25.07, 14.94, -1.92] | turnover 0.011
  [1] ATTN_RANK_STD60 = -(ts_std(rank(dollar_volume), 60)) | Rank IC [0.0379, 0.0402, 0.0089] | long bp [11.24, 10.13, -4.38] | turnover 0.004
  [1] SPIKE_FADE120 = (ts_sum(where(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), (returns - mkt_ret), 0), 120) / (ts_sum(((delay(returns, 1) - delay(mkt_ret, 1)) > 0.04), 120) + 1)) | Rank IC [-0.0304, -0.0106, -0.0294] | long bp [9.26, -9.86, 11.48] | turnover 0.013
  [1] VOL_GAP_CORR60 = -(ts_corr(delay(log((volume + 1)), 1), ((open / delay(close, 1)) - 1), 60)) | Rank IC [-0.0211, -0.0283, -0.0056] | long bp [-2.77, 13.77, 10.82] | turnover 0.024
  [1] IDIO_GAP_CONT60 = -(ts_corr(delay((returns - mkt_ret), 1), ((open / delay(close, 1)) - 1), 60)) | Rank IC [0.0196, 0.0226, 0.0121] | long bp [1.4, 1.21, -0.73] | turnover 0.021
  [1] NEAR_LIMITDOWN_CNT60 = -(ts_sum((((low / delay(close, 1)) < 0.92) * (1 - limit_down)), 60)) | Rank IC [0.0302, 0.0462, 0.0393] | long bp [14.3, 16.69, nan] | turnover 0.012
  [1] RANGE_PEAK_AGE120 = ts_argmax(((high - low) / delay(close, 1)), 120) | Rank IC [-0.0272, -0.0319, -0.0286] | long bp [5.74, 12.29, 12.69] | turnover 0.034
  [1] HEAVYDAY_IVOL_SHARE60 = -((ts_std(where((dollar_volume > ts_median(dollar_volume, 60)), (returns - mkt_ret), 0), 60) / (ts_std((returns - mkt_ret), 60) + 1e-06))) | Rank IC [0.0198, 0.0149, 0.0526] | long bp [-1.78, -12.5, 21.32] | turnover 0.007
  [1] RANGE_ATTRACTS_DVOL60 = -(ts_corr(delay(((high - low) / close), 1), (dollar_volume / ts_mean(dollar_volume, 20)), 60)) | Rank IC [0.0359, 0.0318, 0.0161] | long bp [7.76, 10.61, -2.19] | turnover 0.022
  [1] MAXRET_AGE120 = ts_argmax((returns - mkt_ret), 120) | Rank IC [-0.0221, -0.0211, -0.0283] | long bp [-2.37, 12.52, 8.29] | turnover 0.034
  [1] CLOSE_VWAP_PREM60 = -(ts_mean(((close - vwap) / vwap), 60)) | Rank IC [0.0362, 0.0009, 0.0288] | long bp [23.84, -5.76, 17.25] | turnover 0.018
  [1] OPEN_ABOVE_HIGH60 = -(ts_mean((open > delay(high, 1)), 60)) | Rank IC [0.0194, 0.0165, 0.0166] | long bp [8.09, 7.78, 7.08] | turnover 0.014
  [1] MINRET_AGE120 = ts_argmin((returns - mkt_ret), 120) | Rank IC [-0.0066, -0.0134, -0.0271] | long bp [-1.34, -0.88, 18.71] | turnover 0.033
  [1] LIMIT_BALANCE250 = (ts_sum(limit_down, 250) - ts_sum(limit_up, 250)) | Rank IC [0.0374, 0.0441, 0.0265] | long bp [10.24, 10.05, 4.32] | turnover 0.003
  [1] WEEKLY_LEVERAGE120 = -(ts_corr(delay(pct_change(close, 5), 5), ts_std(returns, 5), 120)) | Rank IC [0.037, 0.0323, 0.0166] | long bp [15.18, 24.0, 5.15] | turnover 0.004
  [1] ILLIQ_REBUILD20_120 = (ts_mean((abs(returns) / (dollar_volume + 1)), 20) / (ts_mean((abs(returns) / (dollar_volume + 1)), 120) + 1e-12)) | Rank IC [0.0204, 0.0367, 0.0439] | long bp [-1.32, -0.67, 4.21] | turnover 0.014
  [1] RANGE_MKT_SENS120 = -(ts_corr(((high - low) / close), abs(index_ret), 120)) | Rank IC [-0.0435, -0.0159, -0.0164] | long bp [17.4, -8.74, 12.61] | turnover 0.008
  [1] QUIET_DAY_DRIFT60 = ts_mean(where((dollar_volume < ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 60) | Rank IC [0.0116, 0.0306, 0.0056] | long bp [-6.7, 20.56, -7.48] | turnover 0.018

== Hypothesis tree (most recent 40 nodes) ==
  N31 (explore, parent R, round 4): Amplitude location: stocks whose daily amplitude is large when the price is high (relative to its own recent range) attr | tried 3, accepted 1, best |IC| 0.0399
      notes: Only the price-level/range correlation (PRICE_RANGE_CORR60) passed with positive long bp in 2019-2020; the amplitude-above-median split duplicated ROC20 (-0.71) and the high-price volume share was short-only, so amplitude location works only as a plain time-series correlation.
  N32 (explore, parent R, round 4): Shape of the volume distribution: stocks whose trading is dominated by rare, extreme volume bursts (right-skewed, fat-ta | tried 3, accepted 1, best |IC| 0.0272
      notes: The upper-tail/median volume ratio (VOL_TAIL_RATIO60) passed with IC ~0.03 but long bp negative in 2021; volume skew and the dollar-volume floor ratio flipped sign, so only robust quantile-based volume shape is priced.
  N33 (explore, parent R, round 4): Resilience on extreme-breadth days: stocks that hold up when almost the whole market falls have genuine buyer support, w | tried 3, accepted 0, best |IC| 0.0128
      notes: All extreme-breadth conditional measures were unstable or weak (|IC| <= 0.013); resilience on crash or euphoria days carries no stable signal and should be abandoned.
  N34 (explore, parent R, round 4): Post-shock response: how a stock trades on the day after a large idiosyncratic move reveals whether shocks are liquidity | tried 3, accepted 1, best |IC| 0.0235
      notes: Fade after large idiosyncratic up-spikes (SPIKE_FADE120) passed with IC ~-0.025 and mixed long side; drop rebounds and volume-shock drift were unstable or weak, so only the upside-shock response matters.
  N35 (mutate, parent N30, round 4): Intraday and overnight excursion asymmetry: instead of the close-to-close return distribution, the intraday path (open-t | tried 3, accepted 1, best |IC| 0.0456
      notes: Open-to-low vs open-to-high excursion asymmetry passed with IC 0.02-0.05 but long bp negative in 2020; the intraday spike frequency was 0.70 correlated with IVOL60 and gap asymmetry was weak.
  N36 (mutate, parent N14, round 4): Cross-sectional attention dynamics: instead of the timing of a stock's own volume spikes, its position in the daily cros | tried 3, accepted 1, best |IC| 0.0416
      notes: Stability of the cross-sectional dollar-volume rank (ATTN_RANK_STD60) passed with positive long bp in 2019-2020; rank shifts were short-only and rank-return correlation unstable.
  N37 (mutate, parent N23, round 4): Overnight continuation of daytime moves: retail investors who react overnight to the previous session's move or volume p | tried 3, accepted 2, best |IC| 0.0183
      notes: Two gap-continuation correlations passed with small IC (~0.015-0.02) and near-zero long bp; intraday-to-gap continuation was weak, and the gap sub-formula is now over-used, so this direction is exhausted.
  N38 (crossover, parent N23, round 4): Directional noise asymmetry: combining volatility feedback (range expanding with direction) with intraday noise (range r | tried 3, accepted 0, best |IC| 0.0289
      notes: No acceptance: range-idio correlation and range trend were short-only and the up/down range ratio was too complex; directional noise composites identify losers, not winners.
  N39 (crossover, parent N23, round 4): Idiosyncratic risk spillover and downside clustering: low-risk winners are stocks whose idiosyncratic shocks are not set | tried 3, accepted 0, best |IC| 0.0036
      notes: Spillover and downside-clustering correlations were essentially zero or flipped sign; idiosyncratic risk timing adds nothing beyond IVOL60 and VOL_CLUSTER60.
  N40 (crossover, parent N2, round 4): Liquidity-driven intraday noise: combining the illiquidity premium with intraday noise, range-based spread estimates and | tried 3, accepted 1, best |IC| 0.0342
      notes: The two-day range overlap ratio (RANGE_OVERLAP60) passed with IC ~0.02; thin-day noise was crowded into the TREND_SHARPE60 family and close-VWAP dislocation was unstable.
  N41 (explore, parent R, round 5): Jump versus diffusive risk: stocks whose 60-day movement is dominated by a few extreme days (fat tails, mean pulled away | tried 3, accepted 0, best |IC| 0.0242
      notes: Jump share and quantile-range Gaussianity were unstable or weak (|IC| <= 0.013); the median-mean gap had decent IC but fell into the full SKEW60 family, so jump-versus-diffusion shape is just skewness again. Abandon.
  N42 (explore, parent R, round 5): Closing pressure relative to VWAP: stocks that persistently close above the day's volume-weighted price are pushed up by | tried 3, accepted 1, best |IC| 0.0220
      notes: The 60d mean close-VWAP premium was accepted (IC 0.036/0.001/0.029, long bp positive in 2019 and 2021). Its correlations with volume and its own lag were weak or unstable, so only the level of closing pressure is priced.
  N43 (explore, parent R, round 5): Opening-auction location: where the open lands within the previous day's range reflects auction demand from overnight re | tried 3, accepted 1, best |IC| 0.0175
      notes: Only the open-above-previous-high frequency passed, with small but very steady IC (~0.017) and positive long bp every year. Open location in the range and open-at-high flipped sign, so only the extreme auction-gap event carries signal.
  N44 (explore, parent R, round 5): Path persistence and drawdown pain: stocks whose price range over 60 days is small relative to their daily volatility (m | tried 3, accepted 0, best |IC| 0.0121
      notes: All three path or drawdown measures (Hurst proxy, ulcer, new-high frequency) flipped sign across years. Path persistence at 60d is not a stable signal. Abandon.
  N45 (mutate, parent N30, round 5): Asymmetric risk at the weekly horizon and in the intraday wick structure: stocks whose weekly losses are milder than wee | tried 3, accepted 1, best |IC| 0.0386
      notes: The near-limit-down count was accepted with strong, steady IC (0.03-0.046). Weekly semivolatility asymmetry flipped sign and wick asymmetry was weak, so near-limit tail events beat smooth asymmetry measures.
  N46 (mutate, parent N14, round 5): Return-event recency: instead of volume spikes, the time elapsed since a stock's largest idiosyncratic up-move, down-mov | tried 3, accepted 3, best |IC| 0.0292
      notes: All three event-recency factors were accepted (IC ~0.02-0.03), and the range-peak age had positive long bp in every year. Time since an extreme event is a productive and fairly orthogonal construction.
  N47 (mutate, parent N23, round 5): Volume as an information clock: in the mixture-of-distributions view, volume leads volatility for informed stocks, where | tried 3, accepted 0, best |IC| 0.0176
      notes: Volume leading risk flipped in 2021, the intraday-volume chase copied ROC0, and the VWAP-return correlation was unstable. The volume information clock adds nothing new.
  N48 (crossover, parent N4, round 5): Quiet illiquid stocks: the low-risk premium and the illiquidity premium combine when price risk is low relative to liqui | tried 3, accepted 1, best |IC| 0.0590
      notes: Quiet-illiquid rank composites have high IC (0.06) but correlate 0.75 with IVOL60, and price-to-liquidity risk was short-only. Only the heavy-day idio-vol share passed, and its long side was weak in 2019-2020.
  N49 (crossover, parent N30, round 5): Asymmetric range feedback: low-risk winners are stocks whose intraday range expands with idiosyncratic gains rather than | tried 3, accepted 0, best |IC| 0.0344
      notes: Range asymmetry conditioned on idiosyncratic sign either crowded into TREND_SHARPE60 or flipped sign. Directional range feedback is exhausted.
  N50 (crossover, parent N23, round 5): Liquidity feedback: in illiquid A-shares, how traded value responds to range and idiosyncratic returns reveals attention | tried 3, accepted 2, best |IC| 0.0279
      notes: Two liquidity-feedback correlations were accepted (range attracting dollar volume, idio return vs dollar-volume change), the latter with positive long bp every year. Rank-gap stability was weak. Correlations involving traded value remain productive.
  N51 (explore, parent R, round 6): Long-horizon anchoring and reversal: A-share retail investors overreact over 6-12 month horizons, so stocks that fell ov | tried 3, accepted 0, best |IC| 0.0326
      notes: Long-horizon reversal is not stable: skip-month 12m return flipped sign and 52-week range position was unstable; distance to the 52w low had IC 0.04/0.007/0.05 but was short-only (2020 long bp -22). Abandon long-horizon anchoring.
  N52 (explore, parent R, round 6): Limit-up lottery chasing: stocks that often hit the daily limit-up attract retail lottery demand and become overpriced,  | tried 3, accepted 1, best |IC| 0.0455
      notes: Limit-up frequency is strongly priced (LIMITUP_CNT120 IC 0.03-0.056, long bp positive every year) but crowded into IVOL60; the down-minus-up limit balance over 250d passed with positive long bp in all years, and post-limit-up drift was short-only.
  N53 (explore, parent R, round 6): Intraday close location: where the close sits inside the day's high-low range shows end-of-day buying or selling pressur | tried 3, accepted 1, best |IC| 0.0231
      notes: Close location mean flipped sign; only its 60d dispersion (CLV_STD60) passed, with negative long bp in 2021; close-location vs lagged return was weak, so close location matters only through its instability.
  N54 (explore, parent R, round 6): Liquidity trend: stocks whose traded value is drifting down over months are losing investor attention and become cheap,  | tried 3, accepted 0, best |IC| 0.0380
      notes: Dollar-volume trends have decent IC (0.02-0.05) but are short-only (negative long bp in 2019-2020) or unstable when using acceleration; liquidity drift identifies losers, not winners.
  N55 (mutate, parent N30, round 6): Volume-side asymmetry of risk: instead of the shape of the return distribution, the share of traded value that happens o | tried 3, accepted 0, best |IC| 0.0364
      notes: Down-day traded-value share and up/down turnover ratio had IC ~0.045 but crowded into TREND_SHARPE60 (0.62); loss-volume correlation was unstable. Volume-side asymmetry is just trend quality again.
  N56 (mutate, parent N14, round 6): Yearly attention cycle: instead of daily volume-spike timing at 60 days, the position of a stock's smoothed traded value | tried 3, accepted 0, best |IC| 0.0236
      notes: Two of three factors were invalid because nested 20d means inside 250d windows exceed the 252 look-back; the attention rank shift flipped sign in 2020. Keep nested windows within budget.
  N57 (mutate, parent N23, round 6): Volatility feedback at weekly and monthly horizons and around VWAP: instead of daily range-return correlation, the respo | tried 3, accepted 1, best |IC| 0.0286
      notes: Weekly leverage effect (lagged weekly return vs next-week vol, 120d) was accepted with positive long bp every year; the monthly version exceeded look-back and the VWAP excursion correlation was weak.
  N58 (crossover, parent N14, round 6): Quiet attention and low idiosyncratic risk combined: stocks long past their last attention spike whose idiosyncratic mov | tried 3, accepted 1, best |IC| 0.0286
      notes: Volume-weighted idio-move ratio passed with positive long bp in all years (small); the quiet-age/idio-vol rank combo crowded into IVOL60 and the quiet-day share was short-only.
  N59 (crossover, parent N30, round 6): Downside systematic and idiosyncratic risk: low-risk winners have low exposure to market declines (downside beta and dow | tried 3, accepted 0, best |IC| 0.0125
      notes: Downside beta, up/down correlation asymmetry and worst-week scaled loss were all unstable or weak (|IC| <= 0.021); systematic downside risk is not priced in CSI 1000 at these horizons. Abandon.
  N60 (crossover, parent N23, round 6): Illiquidity feedback: price impact per unit traded value (Amihud) that rises on down days, clusters over time, or foreca | tried 3, accepted 0, best |IC| 0.0164
      notes: Amihud-based feedback (return vs impact, impact clustering, impact leading range) were weak, unstable or short-only; illiquidity dynamics add little beyond levels already in the library.
  N61 (explore, parent R, round 7): Style exposure to the small-minus-large spread: stocks whose returns co-move with the gap between the equal-weighted poo | tried 3, accepted 0, best |IC| 0.0191
  N62 (explore, parent R, round 7): Persistent candle-wick structure: stocks that repeatedly print long lower shadows show steady dip buying (support), whil | tried 3, accepted 0, best |IC| 0.0414
  N63 (explore, parent R, round 7): Return seasonality: stocks that did well over the same calendar window one year ago and one quarter ago tend to repeat,  | tried 3, accepted 0, best |IC| 0.0094
  N64 (explore, parent R, round 7): Trading interruptions and listing seasoning: stocks with recent suspensions carry unresolved event risk and stocks recen | tried 3, accepted 0, best |IC| 0.0539
  N65 (mutate, parent N30, round 7): Intraday asymmetry around VWAP: instead of close-to-close idiosyncratic semivolatility, stocks whose intraday extremes l | tried 3, accepted 0, best |IC| 0.0444
  N66 (mutate, parent N14, round 7): Where returns happen in volume time: instead of the timing of volume spikes, the excess returns earned on quiet low-volu | tried 3, accepted 1, best |IC| 0.0159
  N67 (mutate, parent N23, round 7): Co-skewness and market-volatility feedback: instead of a stock's own range-return feedback, how its return responds to t | tried 3, accepted 1, best |IC| 0.0253
  N68 (crossover, parent N14, round 7): Signed attention-event recency: the time since a stock's biggest volume day matters differently depending on whether tha | tried 3, accepted 2, best |IC| 0.0354
  N69 (crossover, parent N23, round 7): Low downside range feedback: low-risk winners are stocks whose intraday range does not expand when they or the market fa | tried 3, accepted 0, best |IC| 0.0344
  N70 (crossover, parent N14, round 7): Timing of liquidity events: the recency of a stock's worst price impact and its most illiquid day, combining attention-s | tried 3, accepted 1, best |IC| 0.0337

== Over-used sub-formulas (rejected) ==
  ((high - low) / close)
  ((open / delay(close, 1)) - 1)
  (abs(returns) / (dollar_volume + 1))
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))

== Ledger: 210 candidates: unstable 65, accepted 51, short_only 33, weak 32, crowded 11, correlated 10, unoriginal 3, invalid 3, too_complex 2 ==

== Previous round (7) ==
  [N61] STYLE_SPREAD_CORR120 = -(ts_corr((returns - mkt_ret), (mkt_ret - index_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.026, 0.0073, -0.0204]
  [N61] BREADTH_SENS120 = -(ts_corr((returns - mkt_ret), mkt_breadth, 120))  -> weak (mean |Rank IC| 0.0100 < 0.015); Rank IC [0.0026, 0.0264, 0.001]
  [N61] INDEX_BETA_GAP120 = ((ts_cov(returns, index_ret, 120) / ((ts_std(index_ret, 120) * ts_std(index_ret, 120)) + 1e-08)) - (ts_cov(returns, mkt_ret, 120) / ((ts_std(mkt_ret, 120) * ts_std(mkt_ret, 120)) + 1e-08)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.036, 0.0329, -0.0117]
  [N62] LOWER_WICK_MEAN60 = ts_mean(((min(open, close) - low) / close), 60)  -> short_only (top-quintile excess {'v2019': -7.09, 'v2020': -3.34, 'v2021': 7.72} bp/day: no long-side signal); Rank IC [-0.0293, -0.0304, -0.051]; long bp [-7.09, -3.34, 7.72]; turnover 0.002
  [N62] UPPER_WICK_MEAN60 = -(ts_mean(((high - max(open, close)) / close), 60))  -> short_only (top-quintile excess {'v2019': -12.39, 'v2020': -4.01, 'v2021': 1.25} bp/day: no long-side signal); Rank IC [0.0326, 0.0398, 0.0518]; long bp [-12.39, -4.01, 1.25]; turnover 0.002
  [N62] WICK_BALANCE60 = ((ts_sum((min(open, close) - low), 60) - ts_sum((high - max(open, close)), 60)) / (ts_sum((high - low), 60) + (0.001 * close)))  -> short_only (top-quintile excess {'v2019': -7.24, 'v2020': -4.88, 'v2021': -8.58} bp/day: no long-side signal); Rank IC [0.0146, 0.0195, 0.0148]; long bp [-7.24, -4.88, -8.58]; turnover 0.011
  [N63] ANNUAL_SEASONAL20 = ts_mean(delay((returns - mkt_ret), 230), 20)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0061, 0.0203, -0.0046]
  [N63] ANNUAL_SEASONAL5 = ts_sum(delay((returns - mkt_ret), 240), 5)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0014, -0.0003, 0.0054]
  [N63] QUARTER_SEASONAL10 = ts_mean(delay((returns - mkt_ret), 55), 10)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0291, 0.0023, -0.0032]
  [N64] SUSPEND_CNT250 = -(ts_sum(suspended, 250))  -> weak (mean |Rank IC| 0.0093 < 0.015); Rank IC [0.0204, 0.0047, 0.0027]
  [N64] LOG_AGE = log((age + 1))  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0068, 0.0107, 0.0249]
  [N64] YOUNG_VOL_PENALTY = -((ts_std(returns, 60) / log((age + 2))))  -> correlated (rank correlation 0.88 with IVOL60); Rank IC [0.0462, 0.0534, 0.0622]; long bp [-5.47, 4.89, 9.27]; turnover 0.003
  [N65] VWAP_WICK_ASYM60 = -((ts_sum(((high - vwap) / vwap), 60) / (ts_sum(((vwap - low) / vwap), 60) + 1e-06)))  -> short_only (top-quintile excess {'v2019': -4.55, 'v2020': -13.96, 'v2021': 9.06} bp/day: no long-side signal); Rank IC [-0.008, -0.0027, -0.0371]; long bp [-4.55, -13.96, 9.06]; turnover 0.016
  [N65] HIGH_GIVEBACK_MAX20 = -(ts_max(((high - close) / high), 20))  -> crowded (family IVOL60 already has 4 members (corr 0.52 with IVOL60)); Rank IC [0.0365, 0.0458, 0.051]; long bp [-4.07, 3.36, 7.84]; turnover 0.031
  [N65] WEEKLY_TAIL_SUM120 = (ts_quantile(pct_change(close, 5), 120, 0.1) + ts_quantile(pct_change(close, 5), 120, 0.9))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0259, 0.0077, -0.0428]
  [N66] QUIET_DAY_DRIFT60 = ts_mean(where((dollar_volume < ts_median(dollar_volume, 20)), (returns - mkt_ret), 0), 60)  -> accepted; Rank IC [0.0116, 0.0306, 0.0056]; long bp [-6.7, 20.56, -7.48]; turnover 0.018
  [N66] DVOL_WEIGHTED_BODY20 = (ts_sum((dollar_volume * ((close - open) / open)), 20) / (ts_sum(dollar_volume, 20) + 1))  -> unoriginal (structural similarity 1.00 with ROC0)
  [N66] RANK_PV_CORR60 = -(ts_corr(rank(returns), rank(dollar_volume), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0205, -0.0024, 0.0209]
  [N67] COSKEW120 = -(ts_corr((returns - mkt_ret), (mkt_ret * mkt_ret), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0009, -0.0133, 0.0075]
  [N67] MKT_VOL_FEEDBACK120 = -(ts_corr(returns, delay(abs(mkt_ret), 1), 120))  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [0.007, 0.0132, 0.0059]
  [N67] RANGE_MKT_SENS120 = -(ts_corr(((high - low) / close), abs(index_ret), 120))  -> accepted; Rank IC [-0.0435, -0.0159, -0.0164]; long bp [17.4, -8.74, 12.61]; turnover 0.008
  [N68] UPVOL_PEAK_AGE120 = ts_argmax(where((returns > mkt_ret), dollar_volume, 0), 120)  -> accepted; Rank IC [-0.0405, -0.0241, -0.0417]; long bp [17.52, 3.21, 16.41]; turnover 0.037
  [N68] DOWNVOL_PEAK_AGE120 = -(ts_argmax(where((returns < mkt_ret), dollar_volume, 0), 120))  -> accepted; Rank IC [0.0325, 0.0243, 0.0415]; long bp [13.17, 10.94, 15.09]; turnover 0.037
  [N68] VOL_RET_PEAK_GAP120 = (ts_argmax(dollar_volume, 120) - ts_argmax((returns - mkt_ret), 120))  -> unoriginal (structural similarity 1.00 with MAXRET_AGE120)
  [N69] RANGE_MKT_CORR60 = ts_corr(((high - low) / delay(close, 1)), mkt_ret, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0025, 0.0077, -0.0194]
  [N69] DOWN_RANGE_SHARE60 = -((ts_sum((((high - low) / close) * (returns < mkt_ret)), 60) / (ts_sum(((high - low) / close), 60) + 1e-06)))  -> crowded (family TREND_SHARPE60 already has 4 members (corr 0.65 with TREND_SHARPE60)); Rank IC [-0.0418, -0.0147, -0.0466]; long bp [16.54, -9.12, 13.63]; turnover 0.022
  [N69] VOL_IN_MEAN60 = -(ts_corr((returns - mkt_ret), delay(ts_std(returns, 5), 1), 60))  -> weak (mean |Rank IC| 0.0080 < 0.015); Rank IC [0.0063, 0.0069, 0.0108]
  [N70] IMPACT_PEAK_AGE120 = ts_argmax((abs(returns) / (dollar_volume + 1)), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0077, 0.0043, 0.0289]
  [N70] DVOL_TROUGH_AGE60 = -(ts_argmin(dollar_volume, 60))  -> short_only (top-quintile excess {'v2019': 1.06, 'v2020': -30.56, 'v2021': -17.95} bp/day: no long-side signal); Rank IC [-0.0097, -0.005, -0.0346]; long bp [1.06, -30.56, -17.95]; turnover 0.058
  [N70] ILLIQ_REBUILD20_120 = (ts_mean((abs(returns) / (dollar_volume + 1)), 20) / (ts_mean((abs(returns) / (dollar_volume + 1)), 120) + 1e-12))  -> accepted; Rank IC [0.0204, 0.0367, 0.0439]; long bp [-1.32, -0.67, 4.21]; turnover 0.014

== Your task (round 8) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N14: Attention shock timing: the recency and persistence of volume spikes reveals retail attention cycles; stocks long past their last attention  | factors: ['ts_argmax(volume, 60)', '-(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60))', '-(ts_mean(where((volume >= ts_max(volume, 20)), returns, 0), 20))']
   - 1 x mutate N23: Volatility feedback and clustering: stocks where range expands on up days rather than down days, and whose idiosyncratic shocks do not clust | factors: ['ts_corr(returns, ((high - low) / delay(close, 1)), 60)', '-(ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 60))', 'ts_corr(delay(returns, 1), ((high - low) / delay(close, 1)), 60)']
   - 1 x crossover N30 x N4: [Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility ] x [Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market b]
   - 1 x crossover N23 x N4: [Volatility feedback and clustering: stocks where range expands on up days rather than down] x [Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market b]
   - 1 x crossover N14 x N46: [Attention shock timing: the recency and persistence of volume spikes reveals retail attent] x [Return-event recency: instead of volume spikes, the time elapsed since a stock's largest i]
   - explore: a new mechanism that no family in the library covers (parent "R").
   - mutate (orthogonal): read the given node's hypothesis and factors, then propose a DIFFERENT market mechanism
     that uses different fields or a different time scale, so that its factors are unlikely to correlate with the
     parent's. Do not re-parameterise the parent.
   - crossover: combine the working ingredients of the two given nodes into one new hypothesis.
   Look at the family table: full families are closed; under-represented themes (for example volume-price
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
