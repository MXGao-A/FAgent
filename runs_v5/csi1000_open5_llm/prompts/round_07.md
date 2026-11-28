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

== Library: 66 factors in 38 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N21 (explore, parent R, round 3): Volatility regime stability: stocks whose own volatility is stable over time (low vol-of-vol, no recent vol expansion) a | tried 3, accepted 1, best |IC| 0.0318
      notes: Range-based vol-of-vol (RANGE_VOLVOL60) worked with positive long bp every year, while return-based vol-of-vol was weak and the 10/120 vol term ratio was short-only; range dispersion carries more signal than return dispersion.
  N22 (explore, parent R, round 3): Information discreteness (frog-in-the-pan): gains built from many small consistent excess-return days persist, while gai | tried 3, accepted 1, best |IC| 0.0272
      notes: Only the signed frog-in-the-pan composite (FIP_ID60) passed, with long bp negative in 2020; raw excess win rates and their changes are short-only, so discreteness is mainly a loser filter.
  N23 (explore, parent R, round 3): Volatility feedback and clustering: stocks where range expands on up days rather than down days, and whose idiosyncratic | tried 3, accepted 3, best |IC| 0.0308
      notes: All three accepted: return-range correlation, idiosyncratic shock clustering and the leverage effect (lagged return vs range), the last with positive long bp in all years; range-return dynamics are a productive family.
  N24 (explore, parent R, round 3): Cross-sectional rank dynamics: the average daily cross-sectional rank of returns and its stability capture robust relati | tried 3, accepted 0, best |IC| 0.0486
      notes: Cross-sectional return-rank mean and persistence flip sign; rank dispersion is just IVOL60 (0.89), so daily rank dynamics add nothing new.
  N25 (mutate, parent N14, round 3): Price-extreme recency: the time since a stock set its half-year or yearly high and low (not volume spikes) measures anch | tried 3, accepted 1, best |IC| 0.0212
      notes: Days since the 120d high passed with mixed long side; days since the low and the high-low age gap are unstable, so only high-anchoring recency is priced.
  N26 (mutate, parent N4, round 3): Intraday noise versus net movement: stocks whose intraday range is large relative to their close-to-close volatility are | tried 3, accepted 2, best |IC| 0.0268
      notes: Range-to-absolute-return ratio at 60d and range-volume correlation were accepted with positive long bp; the 20d range noise ratio was weak, so the 60d window is needed.
  N27 (mutate, parent N2, round 3): Volume-return dynamics (Llorente et al.): whether high-volume returns continue or reverse reveals informed versus liquid | tried 3, accepted 1, best |IC| 0.0303
      notes: Lagged-return/volume correlation (VOL_RESPONSE60) passed; Llorente-style volume-scaled autocorrelation and high-volume autocovariance were weak, so the simple correlation captures the effect.
  N28 (crossover, parent N2, round 3): Attention-fuelled lottery: lottery-like up-moves accompanied by surging traded value are the most overpriced; quiet stoc | tried 3, accepted 0, best |IC| 0.0550
      notes: Attention-lottery composites have high IC (0.055) but are short-only or 0.75 correlated with IVOL60; combining with illiquidity was weak.
  N29 (crossover, parent N4, round 3): Overnight versus intraday risk split: stocks whose risk is concentrated overnight (auction-driven retail demand) relativ | tried 3, accepted 0, best |IC| 0.0419
      notes: Overnight/intraday risk splits were weak or duplicated MKT_CORR60 (0.92); splitting market correlation by session adds no information.
  N30 (crossover, parent N4, round 3): Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than | tried 3, accepted 3, best |IC| 0.0453
      notes: Best round-3 node: downside/upside idio vol ratio, broken limit-up count and idio tail asymmetry all accepted with IC 0.02-0.05, though long bp turns negative in 2020 for two of them.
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
  N52 (explore, parent R, round 6): Limit-up lottery chasing: stocks that often hit the daily limit-up attract retail lottery demand and become overpriced,  | tried 3, accepted 1, best |IC| 0.0455
  N53 (explore, parent R, round 6): Intraday close location: where the close sits inside the day's high-low range shows end-of-day buying or selling pressur | tried 3, accepted 1, best |IC| 0.0231
  N54 (explore, parent R, round 6): Liquidity trend: stocks whose traded value is drifting down over months are losing investor attention and become cheap,  | tried 3, accepted 0, best |IC| 0.0380
  N55 (mutate, parent N30, round 6): Volume-side asymmetry of risk: instead of the shape of the return distribution, the share of traded value that happens o | tried 3, accepted 0, best |IC| 0.0364
  N56 (mutate, parent N14, round 6): Yearly attention cycle: instead of daily volume-spike timing at 60 days, the position of a stock's smoothed traded value | tried 3, accepted 0, best |IC| 0.0236
  N57 (mutate, parent N23, round 6): Volatility feedback at weekly and monthly horizons and around VWAP: instead of daily range-return correlation, the respo | tried 3, accepted 1, best |IC| 0.0286
  N58 (crossover, parent N14, round 6): Quiet attention and low idiosyncratic risk combined: stocks long past their last attention spike whose idiosyncratic mov | tried 3, accepted 1, best |IC| 0.0286
  N59 (crossover, parent N30, round 6): Downside systematic and idiosyncratic risk: low-risk winners have low exposure to market declines (downside beta and dow | tried 3, accepted 0, best |IC| 0.0125
  N60 (crossover, parent N23, round 6): Illiquidity feedback: price impact per unit traded value (Amihud) that rises on down days, clusters over time, or foreca | tried 3, accepted 0, best |IC| 0.0164

== Over-used sub-formulas (rejected) ==
  ((open / delay(close, 1)) - 1)
  (open / delay(close, 1))
  abs((returns - mkt_ret))
  log((high / low))
  log((volume + 1))

== Ledger: 180 candidates: unstable 55, accepted 46, short_only 28, weak 27, correlated 9, crowded 9, invalid 3, too_complex 2, unoriginal 1 ==

== Previous round (6) ==
  [N51] LTR_SKIP20_250 = -(((delay(close, 20) / delay(close, 250)) - 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.01, -0.0281, 0.0095]
  [N51] LOW52_DIST = -(((close / ts_min(low, 250)) - 1))  -> short_only (top-quintile excess {'v2019': 2.38, 'v2020': -21.99, 'v2021': 8.5} bp/day: no long-side signal); Rank IC [0.0408, 0.007, 0.0501]; long bp [2.38, -21.99, 8.5]; turnover 0.01
  [N51] RANGE52_POS = -(((close - ts_min(low, 250)) / ((ts_max(high, 250) - ts_min(low, 250)) + (0.001 * close))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0199, -0.0162, 0.0324]
  [N52] LIMITUP_CNT120 = -(ts_sum(limit_up, 120))  -> crowded (family IVOL60 already has 4 members (corr 0.57 with IVOL60)); Rank IC [0.056, 0.0472, 0.0334]; long bp [19.74, 15.66, 40.98]; turnover 0.005
  [N52] POST_LIMITUP_DRIFT120 = (ts_sum(where((delay(limit_up, 1) > 0), (returns - mkt_ret), 0), 120) / (ts_sum(delay(limit_up, 1), 120) + 1))  -> short_only (top-quintile excess {'v2019': -4.38, 'v2020': -12.91, 'v2021': 1.47} bp/day: no long-side signal); Rank IC [-0.0209, -0.0088, -0.0232]; long bp [-4.38, -12.91, 1.47]; turnover 0.014
  [N52] LIMIT_BALANCE250 = (ts_sum(limit_down, 250) - ts_sum(limit_up, 250))  -> accepted; Rank IC [0.0374, 0.0441, 0.0265]; long bp [10.24, 10.05, 4.32]; turnover 0.003
  [N53] CLV_MEAN60 = -(ts_mean(((close - low) / ((high - low) + (0.001 * close))), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0119, -0.0125, 0.0219]
  [N53] CLV_STD60 = -(ts_std(((close - low) / ((high - low) + (0.001 * close))), 60))  -> accepted; Rank IC [0.0191, 0.0375, 0.0127]; long bp [3.2, 24.1, -5.75]; turnover 0.014
  [N53] CLV_RET_CORR60 = -(ts_corr(((close - low) / ((high - low) + (0.001 * close))), delay(returns, 1), 60))  -> weak (mean |Rank IC| 0.0052 < 0.015); Rank IC [-0.0033, -0.0041, -0.0081]
  [N54] DVOL_TREND120 = -(ts_slope(log((dollar_volume + 1)), 120))  -> short_only (top-quintile excess {'v2019': -7.64, 'v2020': -8.87, 'v2021': 15.25} bp/day: no long-side signal); Rank IC [0.0157, 0.0183, 0.0515]; long bp [-7.64, -8.87, 15.25]; turnover 0.001
  [N54] DVOL_SHIFT20_120 = -(log(((ts_mean(dollar_volume, 20) + 1) / (ts_mean(dollar_volume, 120) + 1))))  -> short_only (top-quintile excess {'v2019': -3.09, 'v2020': -16.27, 'v2021': 6.14} bp/day: no long-side signal); Rank IC [0.039, 0.0209, 0.054]; long bp [-3.09, -16.27, 6.14]; turnover 0.005
  [N54] DVOL_TREND_ACCEL = -((ts_slope(log((dollar_volume + 1)), 20) - ts_slope(log((dollar_volume + 1)), 120)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0493, 0.0167, -0.0147]
  [N55] DOWNDAY_DVOL_SHARE60 = -((ts_sum((dollar_volume * ((returns - mkt_ret) < 0)), 60) / (ts_sum(dollar_volume, 60) + 1)))  -> crowded (family TREND_SHARPE60 already has 4 members (corr 0.62 with TREND_SHARPE60)); Rank IC [-0.0448, -0.0185, -0.0458]; long bp [13.29, -11.45, 12.81]; turnover 0.025
  [N55] LOSS_VOLUME_CORR60 = ts_corr(min((returns - mkt_ret), 0), (dollar_volume / ts_mean(dollar_volume, 20)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0249, 0.0004, -0.02]
  [N55] UPDOWN_TURNOVER_RATIO60 = (ts_mean(where((returns > mkt_ret), dollar_volume, 0), 60) / (ts_mean(where((returns < mkt_ret), dollar_volume, 0), 60) + 1))  -> crowded (family TREND_SHARPE60 already has 4 members (corr 0.63 with TREND_SHARPE60)); Rank IC [-0.0446, -0.0184, -0.0458]; long bp [13.61, -11.86, 12.5]; turnover 0.025
  [N56] ATTN_PEAK_RATIO250 = -((ts_mean(dollar_volume, 20) / (ts_max(ts_mean(dollar_volume, 20), 250) + 1)))  -> invalid (look-back 270 > 252 days)
  [N56] ATTN_RANK_SHIFT = -((rank(ts_mean(dollar_volume, 20)) - rank(ts_mean(dollar_volume, 250))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.035, -0.0002, 0.036]
  [N56] ATTN_PEAK_AGE250 = ts_argmax(ts_mean(dollar_volume, 20), 250)  -> invalid (look-back 270 > 252 days)
  [N57] WEEKLY_LEVERAGE120 = -(ts_corr(delay(pct_change(close, 5), 5), ts_std(returns, 5), 120))  -> accepted; Rank IC [0.037, 0.0323, 0.0166]; long bp [15.18, 24.0, 5.15]; turnover 0.004
  [N57] MONTHLY_LEVERAGE240 = -(ts_corr(delay(pct_change(close, 20), 20), ts_std(returns, 20), 240))  -> invalid (look-back 280 > 252 days)
  [N57] VWAP_EXCURSION_CORR60 = ts_corr((returns - mkt_ret), (((high + low) - (2 * vwap)) / vwap), 60)  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [0.0074, 0.0061, 0.028]
  [N58] QUIET_AGE_IVOL = (rank(ts_argmax(dollar_volume, 60)) - rank(ts_std((returns - mkt_ret), 20)))  -> crowded (family IVOL60 already has 4 members (corr 0.56 with IVOL60)); Rank IC [0.0209, 0.0289, 0.0359]; long bp [3.33, 5.75, 5.67]; turnover 0.051
  [N58] VOLW_IDIO_RATIO60 = -((ts_sum((abs((returns - mkt_ret)) * dollar_volume), 60) / ((ts_sum(dollar_volume, 60) * ts_mean(abs((returns - mkt_ret)), 60)) + 1e-06)))  -> accepted; Rank IC [0.0316, 0.0307, 0.01]; long bp [7.54, 5.81, 2.71]; turnover 0.021
  [N58] QUIET_DAY_SHARE60 = ts_mean(((volume < ts_median(volume, 60)) * (abs((returns - mkt_ret)) < ts_median(abs((returns - mkt_ret)), 60))), 60)  -> short_only (top-quintile excess {'v2019': -3.19, 'v2020': -6.95, 'v2021': 4.39} bp/day: no long-side signal); Rank IC [0.0131, 0.0124, 0.0405]; long bp [-3.19, -6.95, 4.39]; turnover 0.004
  [N59] DOWNSIDE_BETA120 = -((ts_cov(returns, min(mkt_ret, 0), 120) / (ts_cov(min(mkt_ret, 0), min(mkt_ret, 0), 120) + 1e-08)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0097, 0.0214, -0.0004]
  [N59] DOWN_UP_CORR_ASYM120 = (ts_corr(where((mkt_ret > 0), returns, 0), where((mkt_ret > 0), mkt_ret, 0), 120) - ts_corr(where((mkt_ret < 0), returns, 0), where((mkt_ret < 0), mkt_ret, 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0002, -0.0041, -0.0237]
  [N59] WORST_WEEK_SCALED120 = (ts_min(ts_sum((returns - mkt_ret), 5), 120) / (ts_std((returns - mkt_ret), 120) + 1e-06))  -> weak (mean |Rank IC| 0.0125 < 0.015); Rank IC [-0.0111, -0.0009, -0.0256]
  [N60] AMIHUD_RET_CORR60 = ts_corr(returns, (abs(returns) / (dollar_volume + 1)), 60)  -> short_only (top-quintile excess {'v2019': -1.8, 'v2020': -11.93, 'v2021': 10.63} bp/day: no long-side signal); Rank IC [-0.0097, -0.003, -0.0366]; long bp [-1.8, -11.93, 10.63]; turnover 0.02
  [N60] AMIHUD_CLUSTER60 = -(ts_corr((abs(returns) / (dollar_volume + 1)), delay((abs(returns) / (dollar_volume + 1)), 1), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0089, 0.0153, -0.0089]
  [N60] AMIHUD_LEADS_RANGE60 = -(ts_corr(delay((abs(returns) / (dollar_volume + 1)), 1), ((high - low) / close), 60))  -> weak (mean |Rank IC| 0.0135 < 0.015); Rank IC [-0.0064, -0.0267, -0.0075]

== Your task (round 7) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N30: Asymmetric idiosyncratic risk: low-risk winners are stocks whose idiosyncratic volatility is on the downside rather than upside and who do n | factors: ['(ts_std(min((returns - mkt_ret), 0), 60) / (ts_std(max((returns - mkt_ret), 0), 60) + 1e-12))', '-(ts_sum((((high / delay(close, 1)) > 1.095) * (1 - limit_up)), 60))', '-((ts_quantile((returns - mkt_ret), 60, 0.9) + ts_quantile((returns - mkt_ret), 60, 0.1)))']
   - 1 x mutate N14: Attention shock timing: the recency and persistence of volume spikes reveals retail attention cycles; stocks long past their last attention  | factors: ['ts_argmax(volume, 60)', '-(ts_corr(log((volume + 1)), delay(log((volume + 1)), 1), 60))', '-(ts_mean(where((volume >= ts_max(volume, 20)), returns, 0), 20))']
   - 1 x mutate N23: Volatility feedback and clustering: stocks where range expands on up days rather than down days, and whose idiosyncratic shocks do not clust | factors: ['ts_corr(returns, ((high - low) / delay(close, 1)), 60)', '-(ts_corr(abs((returns - mkt_ret)), delay(abs((returns - mkt_ret)), 1), 60))', 'ts_corr(delay(returns, 1), ((high - low) / delay(close, 1)), 60)']
   - 1 x crossover N14 x N46: [Attention shock timing: the recency and persistence of volume spikes reveals retail attent] x [Return-event recency: instead of volume spikes, the time elapsed since a stock's largest i]
   - 1 x crossover N23 x N4: [Volatility feedback and clustering: stocks where range expands on up days rather than down] x [Low-risk anomaly at a 60-day scale: stocks with low idiosyncratic volatility, low market b]
   - 1 x crossover N14 x N2: [Attention shock timing: the recency and persistence of volume spikes reveals retail attent] x [Illiquidity premium: less liquid stocks (high Amihud price impact, low traded value) earn ]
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
