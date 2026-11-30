You are a quantitative researcher building a library of formulaic alpha factors for China A-shares.
The library will be combined by a LightGBM model into a long-only portfolio: hold the top 50 of CSI 1000, replace up to 5 names a day,
trade at the next day's open, 0.2% round-trip cost. So factors must be good at picking WINNERS (the long
side), stable over time, and different from each other.

Setting (fixed):
- Universe: CSI 1000 members on each day (point-in-time), daily bars.
- Target: return from the close of day t+1 to the close of day t+2, from factors known at the close of day t.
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

== Library: 32 factors in 20 families (family size, representative, stats) ==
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
  [1] INTRA_MINUS_OVERNIGHT60 = (ts_mean(log((close / open)), 60) - ts_mean(log((open / delay(close, 1))), 60)) | Rank IC [-0.0334, -0.0214, -0.0248] | long bp [3.67, 2.48, 4.21] | turnover 0.016 | residual IC [-0.0158, -0.014, -0.005]
  [1] IDIO_SHARE60 = (ts_std((returns - mkt_ret), 60) / (ts_std(returns, 60) + 1e-12)) | Rank IC [-0.0431, -0.0251, -0.0232] | long bp [6.63, 2.5, 7.67] | turnover 0.014 | residual IC [-0.0099, -0.0064, -0.0097]
  [1] LIMITUP_FREQ60 = ts_sum(limit_up, 60) | Rank IC [-0.0407, -0.0355, -0.0243] | long bp [nan, 17.2, nan] | turnover 0.012 | residual IC [-0.0119, -0.0087, -0.0002]
  [1] UP_VOL_SHARE40 = (ts_sum(where((returns > 0), volume, 0), 40) / (ts_sum(volume, 40) + 1e-12)) | Rank IC [-0.0243, -0.0155, -0.0242] | long bp [2.61, -0.32, 0.71] | turnover 0.036 | residual IC [-0.0052, -0.0055, -0.0052]
  [1] SPIKE_REJECT60 = ts_mean(where(((high / delay(close, 1)) > 1.06), ((high - close) / ((high - low) + 1e-12)), 0), 60) | Rank IC [-0.0385, -0.0355, -0.0328] | long bp [2.69, 1.43, 2.79] | turnover 0.008 | residual IC [-0.0093, -0.0089, -0.0034]
  [1] YOUNG_VOL_INTERACT = (rank(ts_std(returns, 20)) * (1 - rank(log((age + 1))))) | Rank IC [-0.0398, -0.036, -0.0409] | long bp [-0.02, -0.02, 1.71] | turnover 0.02 | residual IC [-0.0045, -0.0049, -0.0079]
  [1] VWAP_CLOSE_GAP_STD60 = ts_std(((close / vwap) - 1), 60) | Rank IC [-0.0363, -0.0383, -0.0332] | long bp [0.86, 2.1, 1.54] | turnover 0.003 | residual IC [-0.0057, -0.0124, -0.0018]
  [1] WEEKLY_SEASON5 = (((((delay(returns, 3) + delay(returns, 8)) + delay(returns, 13)) + delay(returns, 18)) + delay(returns, 23)) / 5) | Rank IC [-0.0214, -0.012, -0.0218] | long bp [3.52, -1.22, 2.78] | turnover 1.021 | residual IC [-0.0119, -0.0039, -0.0052]
  [1] IDIO_CUM_ZSCORE20_120 = ts_zscore(ts_sum((returns - mkt_ret), 20), 120) | Rank IC [-0.0483, -0.028, -0.0226] | long bp [4.45, -0.46, -1.92] | turnover 0.064 | residual IC [-0.0075, -0.0136, -0.0029]
  [1] LOUD_MINUS_QUIET_RET60 = (ts_mean(where((volume > ts_mean(volume, 20)), returns, 0), 60) - ts_mean(where((volume < ts_mean(volume, 20)), returns, 0), 60)) | Rank IC [-0.0305, -0.0247, -0.0273] | long bp [2.33, 0.88, 1.72] | turnover 0.015 | residual IC [-0.0065, -0.0066, -0.0022]
  [1] POST_LIMITUP_VOLJUMP120 = ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120) | Rank IC [-0.036, -0.0316, -0.0208] | long bp [5.12, 3.73, 9.36] | turnover 0.006 | residual IC [-0.0085, -0.0068, -0.0031]
  [1] GAPDOWN_FREQ120 = ts_mean((open < (0.97 * delay(close, 1))), 120) | Rank IC [-0.0296, -0.033, -0.0214] | long bp [1.17, 2.73, 0.51] | turnover 0.006 | residual IC [-0.0057, -0.0126, -0.0008]

== Hypothesis tree (most recent 40 nodes) ==
  N61 (explore, parent R, round 7): Stocks that respond to market-wide news with a delay (price delay, Hou-Moskowitz) are neglected and their returns lag th | tried 3, accepted 0, best |IC| 0.0052
      notes: Lagged market correlation is sign-unstable and near zero; the delay-minus-contemporaneous index correlation has IC -0.038/-0.026/-0.016 with good long bp but residual fades to -0.001 in 2021, so price delay is spanned by IDIO_SHARE60.
  N62 (explore, parent R, round 7): Retail lottery demand overprices stocks with extreme recent maximum returns relative to their usual risk (MAX effect), a | tried 3, accepted 0, best |IC| 0.0174
      notes: MAX-effect variants have raw IC -0.02 to -0.04 but residuals are ~0 or wrong-signed and the 95% quantile ratio is short-only; lottery demand is already captured by Alpha158 volatility and the idiosyncratic library factors.
  N63 (explore, parent R, round 7): Whether a stock's trading activity is driven by market-wide herding (volume rising on broad market moves) or by stock-sp | tried 3, accepted 0, best |IC| 0.0134
      notes: Volume-breadth correlation flips in 2021, volume vs absolute market move fades (0.033 to 0.002) and the idio-shock coupling is weak; herding-driven volume is not a stable signal.
  N64 (explore, parent R, round 7): The share of total price movement that happens overnight as gaps, and whether gaps are continued or filled during the da | tried 3, accepted 0, best |IC| 0.0124
      notes: Gap share, gap continuation and gap-fill frequency are all weak (|IC| <= 0.012); the size and filling of overnight gaps carry little information.
  N65 (mutate, parent N44, round 7): Instead of short-term idiosyncratic overshoot, the slow quality of idiosyncratic performance over half a year (risk-adju | tried 3, accepted 0, best |IC| 0.0069
      notes: Six-month idiosyncratic information ratio is redundant with a negative 2020 long side, and skip-month idio momentum and beat-market frequency flip sign; slow idiosyncratic quality is not usable.
  N66 (mutate, parent N1, round 7): Instead of closes at the price limit, deep intraday dips (lows far below the prior close) and how strongly they are boug | tried 3, accepted 0, best |IC| 0.0053
      notes: Deep-dip frequency, crash recovery and dip rebound have raw IC ~-0.03 with positive long bp but residuals near zero; deep intraday dips are spanned by volatility features and SPIKE_REJECT60.
  N67 (mutate, parent N2, round 7): Instead of splitting returns at the open, the ratio of close-to-close volatility to intraday range volatility shows whet | tried 3, accepted 0, best |IC| 0.0137
      notes: Close-to-close vs Parkinson ratios stay just below the threshold (0.0137) and the idiosyncratic version is redundant; the vol-ratio idea is consistently negative but too weak on its own.
  N68 (crossover, parent N1, round 7): Limit events are informative when they go against the market: a limit-up close on a falling-market day signals strong st | tried 3, accepted 0, best |IC| 0.0149
      notes: Limit-ups on falling-market days are redundant with LIMITUP_FREQ60 and long bp is undefined; limit-downs on rising days are just below the threshold, so market-conditioning limits adds nothing.
  N69 (crossover, parent N2, round 7): The overnight/intraday clientele split and the loud/quiet volume split interact: overnight gaps on heavy-volume days are | tried 3, accepted 0, best |IC| 0.0031
      notes: Loud-day overnight returns are weak, quiet intraday returns are unstable, and loud intraday-minus-overnight is redundant with INTRA_MINUS_OVERNIGHT60 and LOUD_MINUS_QUIET_RET60.
  N70 (crossover, parent N1, round 7): How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the bo | tried 3, accepted 1, best |IC| 0.0265
      notes: Next-day volume jump after a limit-up was accepted (residual -0.003 to -0.009, strong long bp); limit-day volume share is redundant with LIMITUP_FREQ60 and the limit volume balance is short-only.
  N71 (explore, parent R, round 8): Price relative to the volume-weighted average cost of recent holders (capital gains overhang) shapes selling pressure: h | tried 3, accepted 0, best |IC| 0.0106
      notes: Capital-gains overhang versions (60/120-day VWAP cost, cost shift) are redundant or weak: CGO has raw IC -0.04/-0.02/-0.03 but a negative 2020 long side and residual near zero, so price-vs-holder-cost is spanned by Alpha158 price-position and MA features.
  N72 (explore, parent R, round 8): A stock's share of market-wide trading attention (its cross-sectional rank of traded value) and how that share shifts ca | tried 3, accepted 0, best |IC| 0.0355
      notes: Attention-share factors (rank of dollar volume, its shift and z-score) have the strongest raw IC of the round (-0.058) but are short-only or redundant with Alpha158 volume ratios; market attention share is a short-side signal.
  N73 (explore, parent R, round 8): The serial dependence of a stock's daily returns (autocorrelation, variance ratio) reveals whether its price is driven b | tried 3, accepted 0, best |IC| 0.0087
      notes: Return autocorrelation and variance ratios are weak (|IC| < 0.01) or unstable; only the 120-day idiosyncratic autocorrelation reaches -0.02 raw IC and it is redundant, so serial dependence carries no new information.
  N74 (explore, parent R, round 8): How persistently a stock holds its place in the daily cross-sectional return ranking (consistency of relative strength r | tried 3, accepted 0, best |IC| 0.0156
      notes: Cross-sectional rank persistence is weak, rank skew is unstable and extreme-rank frequency is short-only; consistency of relative strength is not usable.
  N75 (mutate, parent N44, round 8): Instead of idiosyncratic return overshoot, persistent end-of-day pressure, measured by where the close sits against the  | tried 3, accepted 0, best |IC| 0.0130
      notes: Close-vs-VWAP pressure measures are redundant with VWAP_CLOSE_GAP_STD60, weak or sign-unstable; end-of-day pressure is already in the library.
  N76 (mutate, parent N1, round 8): Instead of closes at the price limit, large overnight gaps (opens far from the prior close) mark news arriving outside t | tried 3, accepted 1, best |IC| 0.0064
      notes: Gap-down frequency over 120 days was accepted (residual -0.006/-0.013/-0.001, positive long bp), while gap recovery and gap fade were structurally identical to ROC0; event-frequency forms avoid the candle-return structure.
  N77 (mutate, parent N70, round 8): Instead of volume on limit days, where the price closes within the range on heavy-volume days (not only limit days) show | tried 3, accepted 0, best |IC| 0.0144
      notes: Close location and VWAP position on heavy-volume days are weak or redundant and post-volume-spike returns are unstable; heavy-day candle placement adds nothing.
  N78 (crossover, parent N44, round 8): Idiosyncratic overshoot should be measured against a beta-adjusted or benchmark-relative baseline and matters most for s | tried 3, accepted 0, best |IC| 0.0334
      notes: Beta-adjusted and index-relative idiosyncratic overshoots have strong raw IC (-0.049) but negative 2020-2021 long side or zero residual, and the correlation interaction is unstable; baseline choice does not rescue short-horizon overshoot.
  N79 (crossover, parent N70, round 8): Limit-up volume dynamics are informative relative to the market: limit-up volume bursts against a weak market and stock- | tried 3, accepted 0, best |IC| 0.0147
      notes: Market-conditioned limit-up volume is redundant with LIMITUP_FREQ60 and undefined on the long side, the idiosyncratic post-limit volume return is just below threshold (0.0147); limit-volume dynamics are saturated.
  N80 (crossover, parent N1, round 8): How limit-up events split into overnight and intraday parts tells whether the shock came from overnight news (gap to the | tried 3, accepted 0, best |IC| 0.0166
      notes: Limit-up gap share is short-only, post-limit intraday return equals ROC0 structurally and post-limit-down overnight return has positive raw IC but residual flips in 2021; the overnight/intraday split of limit events is exhausted.
  N81 (explore, parent R, round 9): Trend quality, meaning how efficiently price travels from start to end of a window rather than how far it travels, separ | tried 3, accepted 0, best |IC| 0.0118
      notes: Path efficiency is weak (0.0118) and fades in 2021, the signed smooth-return ratio has raw IC -0.03 but zero residual and a negative 2020 long side, and trend R2 flips sign; trend quality is spanned by Alpha158 momentum.
  N82 (explore, parent R, round 9): Price stickiness and absorption: days on which the stock barely moves (zero-return days, tiny ranges, or heavy volume wi | tried 3, accepted 0, best |IC| 0.0170
      notes: Zero-return frequency has a stable positive raw IC (0.013-0.021) but no long side, tiny-range frequency is structurally RANGE and heavy-volume absorption is near zero; price stickiness is a short-side signal at best.
  N83 (explore, parent R, round 9): How much a stock is traded on market-wide down days relative to up days shows whether it is a liquidity source sold in p | tried 3, accepted 0, best |IC| 0.0079
      notes: Down-market volume ratio flips in 2021 and sell-off relative volume has raw IC -0.02 with positive long bp but residual near zero; trading on market down days is spanned by Alpha158 volume ratios.
  N84 (explore, parent R, round 9): Multi-day candle patterns (inside days, outside days, rising lows) describe range compression and expansion relative to  | tried 3, accepted 0, best |IC| 0.0134
      notes: Inside-day and outside-day frequencies are sign-unstable and near zero, and the higher-low balance is weak (0.0134) and decays after 2019; multi-day candle patterns carry no stable information.
  N85 (mutate, parent N44, round 9): Instead of the size of idiosyncratic moves, the timing of extreme days (how recently the worst return, best return or pe | tried 3, accepted 0, best |IC| 0.0224
      notes: Days since the worst return is unstable, days since the best return is redundant with a negative 2020 long side, and days since the volume peak was a repeat; timing of extreme days is spanned.
  N86 (mutate, parent N1, round 9): Instead of price limits, volume extremes at the low end (volume drying up relative to its recent peak) mark seller exhau | tried 3, accepted 0, best |IC| 0.0089
      notes: Volume dry-up ratios flip sign and the 120-day volume percentile has strong raw IC (-0.05) but zero residual; low-end volume extremes are captured by Alpha158 volume features.
  N87 (mutate, parent N70, round 9): Instead of volume on limit days, the location within the day's range at which the bulk of volume trades (VWAP relative t | tried 3, accepted 0, best |IC| 0.0057
      notes: VWAP position in the range is weak, and its std and the high-VWAP gap have raw IC -0.017 to -0.035 but zero residual next to VWAP_CLOSE_GAP_STD60 and RANGE; intraday volume location is exhausted.
  N88 (crossover, parent N70, round 9): After a limit-up, whether the next days trade on quiet or loud volume separates locked-in conviction (quiet follow-throu | tried 3, accepted 0, best |IC| 0.0123
      notes: Post-limit-up quiet returns and the loud-minus-quiet split are weak (<= 0.0123), and the quiet follow-through frequency is redundant with undefined long bp; follow-through volume after limits adds nothing.
  N89 (crossover, parent N44, round 9): Changes in a stock's idiosyncratic share of risk, and idiosyncratic overshoot measured over a medium horizon against the | tried 3, accepted 0, best |IC| 0.0029
      notes: Changes in idiosyncratic share, index-relative 40-day z-scores and 60-day scaled idio drift all have raw IC -0.02 to -0.037 but residuals near zero with mixed signs; medium-horizon idio overshoot is saturated by IDIO_CUM_ZSCORE20_120 and IDIO_SHARE60.
  N90 (crossover, parent N1, round 9): Stocks with a recent history of price-limit events behave differently on quiet days: quiet drift after limit-downs refle | tried 3, accepted 0, best |IC| 0.0111
      notes: Quiet-day drift after limit-downs or excluding limits is weak (positive IC 0.008-0.011), and the limit x quiet-return interaction is zero; quiet drift around limits is not usable.
  N91 (explore, parent R, round 10): Asymmetric co-movement with the market (higher correlation in down markets than up markets, and co-skewness with squared | tried 3, accepted 0, best |IC| 0.0026
  N92 (explore, parent R, round 10): The spread between the equal-weighted pool return and the benchmark index return is a small-cap style factor; a stock's  | tried 3, accepted 0, best |IC| 0.0062
  N93 (explore, parent R, round 10): The asymmetry of the return distribution over half a year (downside semi-deviation share, tail asymmetry, balance of lar | tried 3, accepted 0, best |IC| 0.0190
  N94 (explore, parent R, round 10): The lead-lag between volume and volatility shows whether trading is informed (volume leads price moves) or reactive (vol | tried 3, accepted 0, best |IC| 0.0138
  N95 (mutate, parent N44, round 10): Instead of short-term idiosyncratic overshoot, a stock's relative performance during rare market-wide panic and euphoria | tried 3, accepted 0, best |IC| 0.0071
  N96 (mutate, parent N1, round 10): Instead of price-limit events, the concentration of trading and price movement in a few days (volume Herfindahl, jump sh | tried 3, accepted 0, best |IC| 0.0049
  N97 (mutate, parent N70, round 10): Instead of volume around limit days, the calendar seasonality of volume and volatility (same weekday and same position i | tried 3, accepted 0, best |IC| 0.0039
  N98 (crossover, parent N70, round 10): Limit-ups sealed from the open (one-price boards driven by overnight news) differ from boards built intraday by day trad | tried 3, accepted 0, best |IC| 0.0124
  N99 (crossover, parent N1, round 10): Price-limit events mean different things for market-synchronous stocks (theme or sector-wide limits) and idiosyncratic s | tried 3, accepted 0, best |IC| 0.0101
  N100 (crossover, parent N44, round 10): Whether a stock's idiosyncratic shocks and its market co-movement are realised during the trading session or overnight t | tried 3, accepted 0, best |IC| 0.0084

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  (open - delay(close, 1))
  (open / delay(close, 1))
  (ts_sum(volume, 60) + 1e-12)
  (volume < ts_mean(volume, 20))
  log((age + 1))
  log((close / open))
  log((open / delay(close, 1)))

== Ledger: 300 candidates: redundant 99, weak 78, unstable 67, short_only 27, accepted 12, unoriginal 11, repeat 4, too_complex 1, empty 1 ==

== Previous round (10) ==
  [N91] DOWNSIDE_CORR_GAP120 = (ts_corr(returns, min(mkt_ret, 0), 120) - ts_corr(returns, max(mkt_ret, 0), 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.002, 0.0044, 0.0055]
  [N91] COSKEW120 = ts_corr((returns - mkt_ret), (mkt_ret * mkt_ret), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0025, 0.0009, -0.0026]
  [N91] DOWNMKT_REL120 = (ts_sum(where((mkt_ret < -0.01), (returns - mkt_ret), 0), 120) / (ts_sum((mkt_ret < -0.01), 120) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0006, 0.0063, 0.0005]
  [N92] SIZE_SPREAD_CORR60 = ts_corr(returns, (mkt_ret - index_ret), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0028, -0.0122, 0.0]
  [N92] SIZE_SPREAD_CORR_CHG = (ts_corr(returns, (mkt_ret - index_ret), 20) - ts_corr(returns, (mkt_ret - index_ret), 120))  -> weak (mean |Rank IC| 0.0062 < 0.015); Rank IC [0.0089, 0.0056, 0.004]
  [N92] INDEX_MINUS_POOL_CORR120 = (ts_corr(returns, index_ret, 120) - ts_corr(returns, mkt_ret, 120))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0106, 0.009, -0.0074]
  [N93] DOWN_SEMIDEV_SHARE120 = (ts_std(min(returns, 0), 120) / (ts_std(returns, 120) + 1e-12))  -> repeat (already tested in an earlier round); Rank IC [0.0252, 0.0081, 0.0237]; long bp [1.93, -2.83, 2.7]; turnover 0.013
  [N93] TAIL_ASYM120 = (ts_quantile(returns, 120, 0.9) + ts_quantile(returns, 120, 0.1))  -> weak (mean |Rank IC| 0.0133 < 0.015); Rank IC [-0.0146, -0.0075, -0.0178]
  [N93] BIG_MOVE_BALANCE120 = (ts_mean((returns < -0.05), 120) - ts_mean((returns > 0.05), 120))  -> redundant (residual IC [-0.0034, -0.0037, -0.0019] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0191, 0.0108, 0.0208]; long bp [1.23, -3.96, 4.16]; turnover 0.01
  [N94] VOL_LEADS_VOLATILITY60 = (ts_corr(delay(volume, 1), abs(returns), 60) - ts_corr(volume, delay(abs(returns), 1), 60))  -> weak (mean |Rank IC| 0.0138 < 0.015); Rank IC [0.0167, 0.0072, 0.0174]
  [N94] VOL_ABSRET_CORR120 = ts_corr(log((volume + 1)), abs(returns), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0006, -0.0023, -0.0018]
  [N94] VOLCHG_IDIO_SHOCK_CORR60 = ts_corr(delta(log((volume + 1)), 1), abs((returns - mkt_ret)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0031, 0.0032, -0.0096]
  [N95] PANIC_REL250 = (ts_sum(where((mkt_breadth < 0.2), (returns - mkt_ret), 0), 250) / (ts_sum((mkt_breadth < 0.2), 250) + 1))  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC [0.0007, 0.012, 0.0085]
  [N95] EUPHORIA_REL250 = (ts_sum(where((mkt_breadth > 0.8), (returns - mkt_ret), 0), 250) / (ts_sum((mkt_breadth > 0.8), 250) + 1))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0035, -0.0095, -0.0057]
  [N95] PANIC_MINUS_EUPHORIA250 = (ts_mean(where((mkt_breadth < 0.2), (returns - mkt_ret), 0), 250) - ts_mean(where((mkt_breadth > 0.8), (returns - mkt_ret), 0), 250))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0008, 0.0118, 0.0081]
  [N96] VOL_HHI60 = (ts_sum((volume * volume), 60) / ((ts_sum(volume, 60) * ts_sum(volume, 60)) + 1))  -> redundant (residual IC [-0.0043, -0.0081, -0.0024] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0267, -0.0291, -0.0111]; long bp [4.88, 7.92, 0.16]; turnover 0.011
  [N96] RET_JUMP_SHARE120 = (ts_sum(where((abs(returns) > 0.05), (returns * returns), 0), 120) / (ts_sum((returns * returns), 120) + 1e-12))  -> redundant (residual IC [-0.0058, 0.0022, 0.0037] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0389, -0.0347, -0.0305]; long bp [2.54, 2.48, 1.32]; turnover 0.003
  [N96] MAXDAY_DV_SHARE60 = (ts_max(dollar_volume, 60) / (ts_sum(dollar_volume, 60) + 1))  -> redundant (residual IC [-0.0003, -0.0062, 0.0012] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0237, -0.027, -0.0069]; long bp [5.08, 7.95, 1.81]; turnover 0.025
  [N97] VOL_SEASON5 = ((((delay(volume, 3) + delay(volume, 8)) + delay(volume, 13)) + delay(volume, 18)) / ((4 * ts_mean(volume, 20)) + 1))  -> weak (mean |Rank IC| 0.0039 < 0.015); Rank IC [0.0081, 0.0009, 0.0026]
  [N97] ABSRET_SEASON5 = ((((abs(delay(returns, 3)) + abs(delay(returns, 8))) + abs(delay(returns, 13))) + abs(delay(returns, 18))) / ((4 * ts_mean(abs(returns), 20)) + 1e-06))  -> weak (mean |Rank IC| 0.0025 < 0.015); Rank IC [0.0019, 0.0028, 0.0027]
  [N97] MONTHLY_SEASON21 = (((delay(returns, 19) + delay(returns, 40)) + delay(returns, 61)) / 3)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0034, 0.0025, -0.0038]
  [N98] INTRADAY_BOARD_SHARE120 = (ts_sum((limit_up * (low < (0.97 * high))), 120) / (ts_sum(limit_up, 120) + 1))  -> redundant (residual IC [-0.0063, 0.0042, 0.0001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0363, -0.0287, -0.0217]; long bp [5.73, 4.14, 7.36]; turnover 0.006
  [N98] SEALED_BOARD120 = ts_sum((limit_up * (low > (0.99 * high))), 120)  -> weak (mean |Rank IC| 0.0124 < 0.015); Rank IC [-0.0144, -0.0167, -0.006]
  [N98] GAPUP_VOLJUMP120 = ts_mean(where((open > (1.03 * delay(close, 1))), (volume / (delay(volume, 1) + 1)), 0), 120)  -> redundant (residual IC [0.0049, -0.0046, 0.0035] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0239, -0.0248, -0.0151]; long bp [1.79, 2.7, 0.92]; turnover 0.007
  [N99] LIMIT_SYNC_X = (rank(ts_sum((limit_up + limit_down), 120)) * rank(ts_corr(returns, mkt_ret, 60)))  -> weak (mean |Rank IC| 0.0068 < 0.015); Rank IC [0.011, 0.0072, 0.0022]
  [N99] LIMIT_BETA_SHIFT60 = (ts_sum(limit_up, 60) * (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120)))  -> unoriginal (structural similarity 1.00 with LIMITUP_FREQ60)
  [N99] POST_LIMIT_IDX_REL120 = ts_mean(where((delay(ts_sum(limit_up, 5), 1) > 0), (returns - index_ret), 0), 120)  -> weak (mean |Rank IC| 0.0101 < 0.015); Rank IC [-0.0097, -0.0061, -0.0145]
  [N100] INTRA_BETA_GAP60 = (ts_corr(((close / open) - 1), mkt_ret, 60) - ts_corr(returns, mkt_ret, 60))  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [-0.0086, -0.015, -0.0016]
  [N100] IDIO_SHOCK_INTRA_AGREE60 = ts_mean(where((abs((returns - mkt_ret)) > 0.03), (sign((close - open)) * sign((returns - mkt_ret))), 0), 60)  -> redundant (residual IC [-0.0001, 0.008, 0.0015] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0396, -0.0301, -0.035]; long bp [3.28, 2.14, 2.1]; turnover 0.003
  [N100] IDIO_INTRA_Z20 = (ts_sum((((close / open) - 1) - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))  -> redundant (residual IC [-0.0031, 0.0005, -0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0501, -0.0278, -0.0326]; long bp [4.99, 0.94, -0.23]; turnover 0.056

== Your task (round 11) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N70: How much of a stock's volume is concentrated on limit days, and whether volume explodes the day after a limit-up (the board opening and hold | factors: ['(ts_sum(where((limit_up > 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))', 'ts_mean(where((delay(limit_up, 1) > 0), (volume / (delay(volume, 1) + 1)), 0), 120)', '((ts_sum(where((limit_down > 0), volume, 0), 60) - ts_sum(where((limit_up > 0), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))']
   - 1 x crossover N44 x N70: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [How much of a stock's volume is concentrated on limit days, and whether volume explodes th]
   - 1 x crossover N1 x N4: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative str]
   - 1 x crossover N70 x N4: [How much of a stock's volume is concentrated on limit days, and whether volume explodes th] x [Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative str]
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
