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

== Library: 30 factors in 18 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N11 (explore, parent R, round 2): Small caps incorporate market-wide information with a lag; stocks whose returns follow yesterday's market move (slow dif | tried 3, accepted 0, best |IC| 0.0051
      notes: Lagged market correlation alone is sign-unstable and lagged index beta is weak; lag-minus-sync correlation has solid raw IC and long bp but its residual flips sign in 2021, so slow diffusion is largely spanned by IDIO_SHARE60 and Alpha158.
  N12 (explore, parent R, round 2): Trading interruptions and listing age mark information and supply events: recently resumed stocks and young listings car | tried 3, accepted 1, best |IC| 0.0102
      notes: Suspension frequency and raw age are weak alone, but the young-and-volatile interaction passed with consistent residual IC (-0.005 to -0.008); age works as a conditioning variable, not a standalone signal.
  N13 (explore, parent R, round 2): Whether volume chases past returns (attention-driven trading) or leads returns (informed trading) reveals the clientele  | tried 3, accepted 0, best |IC| 0.0055
      notes: Return-volume lead/lag correlations are sign-unstable; attention correlation (abs return vs next volume) has good raw IC but zero residual, so volume-chasing is spanned by Alpha158 volume and volatility features.
  N14 (explore, parent R, round 2): The intraday path shape (upside excursion from the open versus downside probing, and where volume-weighted trading sits  | tried 3, accepted 0, best |IC| 0.0098
      notes: Excursion asymmetry has raw IC near -0.03 but mixed-sign residual and no long side; VWAP range position is unstable or weak, so intraday path shape adds little beyond candle features.
  N15 (mutate, parent N1, round 2): Near-limit intraday extremes that fail to hold (broken limit-ups, deep intraday panics that recover) reveal supply/deman | tried 3, accepted 1, best |IC| 0.0072
      notes: Spike rejection (failed +6% highs) passed with steady residual IC; broken limits and panic absorption have similar raw IC but sparse long sides and residuals fading in 2021, so the continuous rejection fraction works better than event counts.
  N16 (mutate, parent N2, round 2): The risk structure of overnight versus intraday returns (how much variance arrives overnight, how often large gaps occur | tried 3, accepted 0, best |IC| 0.0083
      notes: Overnight variance share is weak; big-gap frequency has strong raw IC and long bp but residual collapses in 2019/2021; gap-reversal correlation is unstable, so overnight risk structure is mostly spanned.
  N17 (mutate, parent N4, round 2): Co-movement of trading activity (not returns) with market-wide flows, and the consistency of benchmark-relative performa | tried 3, accepted 0, best |IC| 0.0135
      notes: Volume-market co-movement correlations are unstable or just below the IC threshold; benchmark-relative information ratio has positive residual but raw IC flips long-side in 2020, so activity co-movement is not a reliable direction.
  N18 (crossover, parent N1, round 2): Limit events are informative differently depending on market state: limit-ups on weak-breadth days reflect idiosyncratic | tried 3, accepted 0, best |IC| 0.0126
      notes: Conditioning limit-ups on breadth adds nothing (residual near zero, near-identical to LIMITUP_FREQ60), and limit-downs on strong days are weak; market-state conditioning of limit events is exhausted.
  N19 (crossover, parent N7, round 2): Lottery-like extreme up days are overpriced mainly when accompanied by abnormal volume (retail frenzy); volume concentra | tried 3, accepted 0, best |IC| 0.0056
      notes: Volume-shocked max returns have the largest raw IC (-0.05) but residual is near zero, and extreme-day volume share is redundant; lottery+volume is fully spanned by Alpha158 volatility/volume.
  N20 (crossover, parent N2, round 2): Lottery demand in A-shares expresses itself in speculative opening gaps; extreme and skewed overnight returns are overpr | tried 3, accepted 0, best |IC| 0.0265
      notes: Maximum overnight gaps are short-only (no top-quintile excess) and overnight skew is unstable; speculative-gap lottery signals identify losers but not winners.
  N21 (explore, parent R, round 3): The recency of a stock's last attention shock (peak volume or peak return day) determines where it is in the post-attent | tried 3, accepted 0, best |IC| 0.0168
      notes: Attention-shock recency (argmax of volume/returns over 120d) has steady raw IC near -0.02 with positive long bp, but residual IC is ~0 and sign-mixed; peak-volume decay is short-only, so shock recency is spanned by Alpha158 volume features.
  N22 (explore, parent R, round 3): How consistently a stock ranks in the daily cross-section (frequency of being a top or bottom daily performer, rank stab | tried 3, accepted 0, best |IC| 0.0156
      notes: Cross-sectional rank dispersion has strong raw IC (-0.03 to -0.04) but zero residual (a volatility proxy); rank mean is unstable and tail balance is short-only, so daily-rank consistency adds nothing.
  N23 (explore, parent R, round 3): Investors anchor to their purchase price; the gap between the current price and the volume-weighted average cost of rece | tried 3, accepted 1, best |IC| 0.0066
      notes: Cost-basis gap (CGO120) has mixed residual and a negative 2020 long side; the volatility of the close-VWAP gap was accepted with residual IC in all years (weakest in 2021), so VWAP dispersion rather than anchoring carries information.
  N24 (explore, parent R, round 3): Price efficiency differs across stocks: variance ratios and return autocorrelation reveal persistent under- or over-reac | tried 3, accepted 0, best |IC| 0.0087
      notes: Variance ratio and return autocorrelation are weak (|IC| < 0.01); volatility clustering has raw IC but is redundant and its long side fails in 2021, so price-efficiency statistics are not a productive direction.
  N25 (mutate, parent N1, round 3): Instead of extreme limit events, the opposite end of price discreteness, frequent near-zero-return and very narrow-range | tried 3, accepted 0, best |IC| 0.0179
      notes: Zero-return and tight-range frequencies are spanned by volatility features or short-only; range compression has strong raw IC (-0.03 to -0.04) but residual flips sign, so price discreteness is already in Alpha158.
  N26 (mutate, parent N2, round 3): Information that arrives continuously in many small moves is underreacted to (frog-in-the-pan), whereas information arri | tried 3, accepted 0, best |IC| 0.0093
      notes: Frog-in-the-pan, up-day frequency and move concentration are all weak or sign-unstable; continuous-versus-discrete information arrival is not priced in CSI 1000 2019-2021.
  N27 (mutate, parent N4, round 3): A stock's position in the cross-sectional liquidity ranking and changes in that position capture shifts of investor atte | tried 3, accepted 0, best |IC| 0.0382
      notes: Dollar-volume rank shift has the largest raw IC (-0.046) but no long side in 2020; liquidity rank level and stability are redundant, so cross-sectional liquidity is mainly a short-side or spanned signal.
  N28 (crossover, parent N4, round 3): Volume split by market-relative performance (days the stock beats the market, days the market falls) reveals idiosyncrat | tried 3, accepted 0, best |IC| 0.0080
      notes: Market-relative volume splits are redundant with UP_VOL_SHARE40 and IDIO_SHARE60; market-down volume share is unstable, so splitting volume by market state adds nothing.
  N29 (crossover, parent N2, round 3): The overnight-versus-intraday clientele divergence is strongest in young listings, where retail overnight speculation do | tried 3, accepted 0, best |IC| 0.0041
      notes: Age-conditioning of the intraday-overnight spread and gap-up frequency gives good raw IC and long bp but residual near zero, being explained by INTRA_MINUS_OVERNIGHT60 and YOUNG_VOL_INTERACT; seasoned intraday drift is unstable.
  N30 (crossover, parent N2, round 3): Where volume concentrates relative to the overnight/intraday split (gap-up days, intraday-up days) shows whether overnig | tried 3, accepted 0, best |IC| 0.0109
      notes: Volume concentrated on intraday-up days and volume-weighted intraday returns are redundant with candle and up-volume factors; gap-up volume share is weak, so overnight/intraday volume splits are exhausted.
  N31 (explore, parent R, round 4): Trend quality measured as path efficiency (net move divided by total distance travelled) separates orderly information-d | tried 3, accepted 0, best |IC| 0.0118
      notes: Path efficiency is weak (|IC| ~0.012, fading to 0.004 in 2021) and its short-minus-long shift is sign-unstable; the volume-weighted direction version has IC ~0.02 but zero residual, so trend quality is spanned by Alpha158 momentum and volatility.
  N32 (explore, parent R, round 4): Returns have periodic seasonality at the weekly and monthly cycle (recurring flows such as weekday effects, monthly fund | tried 3, accepted 1, best |IC| 0.0070
      notes: Weekly seasonality (5-day lag cycle) was accepted with residual IC in all years and high turnover, which makes it different from the slow library factors; the monthly cycle is sign-unstable, and the intraday weekly variant was too deep, so only short-cycle return seasonality works.
  N33 (explore, parent R, round 4): Exposure to market-wide style swings, namely the large-versus-small spread (benchmark index minus equal-weighted pool) a | tried 3, accepted 0, best |IC| 0.0080
      notes: Exposure to the large-minus-small spread (correlation, beta) and the breadth-idiosyncratic correlation all change sign across years; style-swing exposure is regime-dependent and not a stable direction.
  N34 (explore, parent R, round 4): How much volume a stock trades on days it breaks to new 20-day highs or lows, and how it behaves on the day after a brea | tried 3, accepted 0, best |IC| 0.0149
      notes: Breakout volume share has IC ~-0.018 but zero residual, breakdown volume share is just below the threshold and follow-through is weak; 20-day breakout events are spanned by Alpha158 price-position and volume features.
  N35 (mutate, parent N1, round 4): Instead of attention shocks (limit events), the opposite state of neglect, namely volume troughs and dried-up liquidity  | tried 3, accepted 0, best |IC| 0.0064
      notes: Volume-trough frequency, days since the volume minimum and the dollar-volume floor ratio are all sign-unstable (they turn in 2021), so neglect or illiquidity states do not give a reliable signal.
  N36 (mutate, parent N2, round 4): Where the open lands relative to the previous day's high-low range (not the previous close) shows whether overnight orde | tried 3, accepted 0, best |IC| 0.0050
      notes: Where the open sits in the prior range, the balance of gaps through the range, and inside-day frequency all have |IC| < 0.01 and flip sign; open placement relative to the prior range carries no information.
  N37 (mutate, parent N4, round 4): Rather than co-movement with the market, the stock's own intraday noise structure (how much of the daily range turns int | tried 3, accepted 0, best |IC| 0.0137
      notes: Close-to-close vs Parkinson ratio is consistently negative but just below the threshold (0.0137); body/range and range-move correlation are weak or unstable, so intraday noise structure is close to useful only in the volatility-ratio form.
  N38 (crossover, parent N4, round 4): Failed intraday spikes are informative mainly when they are idiosyncratic (not explained by the market's move) or happen | tried 3, accepted 0, best |IC| 0.0024
      notes: Making spike rejection idiosyncratic or conditioning it on weak markets keeps raw IC (~-0.033) and long bp but leaves residual IC ~0 next to SPIKE_REJECT60; the spike family is saturated.
  N39 (crossover, parent N4, round 4): Volume split by market-relative outcomes shows accumulation when it occurs on large idiosyncratic moves or on defensive  | tried 3, accepted 0, best |IC| 0.0046
      notes: Defensive-accumulation and idiosyncratic volume-direction splits have strong raw IC (up to -0.042) and positive long bp but residuals of -0.002 to -0.006 that fall short, so they are explained by UP_VOL_SHARE40, IDIO_SHARE60 and Alpha158.
  N40 (crossover, parent N12, round 4): Young listings attract retail speculation, so failed intraday spikes and repeated retreats from the daily high are more  | tried 3, accepted 0, best |IC| 0.0053
      notes: Multiplying age into spike or high-retreat factors is either structurally identical to library factors or weak; the young max-drop interaction has IC -0.031 but a residual that flips in 2021, so age conditioning of intraday retreats is exhausted.
  N41 (explore, parent R, round 5): Returns earned on quiet (below-normal volume) days come from slow information diffusion and persist, whereas returns ear | tried 3, accepted 1, best |IC| 0.0141
  N42 (explore, parent R, round 5): A rise in trading activity over months that has not yet shown up in price (volume up over a 20/120 horizon while the 20- | tried 3, accepted 0, best |IC| 0.0328
  N43 (explore, parent R, round 5): Crash risk, meaning how much of a stock's volatility is on the downside and how fat its left tail is relative to its rig | tried 3, accepted 0, best |IC| 0.0049
  N44 (explore, parent R, round 5): Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far be | tried 3, accepted 1, best |IC| 0.0305
  N45 (mutate, parent N1, round 5): Instead of price-limit events, how concentrated a stock's trading is in time (a few huge days versus steady flow) shows  | tried 3, accepted 0, best |IC| 0.0042
  N46 (mutate, parent N2, round 5): Instead of splitting returns at the open, the position of VWAP between the open and the close shows when in the day volu | tried 3, accepted 0, best |IC| 0.0215
  N47 (mutate, parent N4, round 5): Instead of average co-movement, the asymmetric capture of the benchmark's extreme days (relative performance on the inde | tried 3, accepted 0, best |IC| 0.0084
  N48 (crossover, parent N7, round 5): Volume asymmetry around trading interruptions is informative: how much volume and return a stock posts in the days after | tried 3, accepted 0, best |IC| 0.0062
  N49 (crossover, parent N1, round 5): Large idiosyncratic shocks that are near limit size, and the market-relative drift after limit-up closes, separate stock | tried 3, accepted 0, best |IC| 0.0154
  N50 (crossover, parent N4, round 5): Newly listed stocks integrate into the market gradually; how fast their co-movement with the benchmark rises (seasoning) | tried 3, accepted 0, best |IC| 0.0073

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  (open / delay(close, 1))
  log((age + 1))
  log((open / delay(close, 1)))

== Ledger: 150 candidates: redundant 50, weak 37, unstable 33, short_only 15, accepted 10, unoriginal 3, too_complex 1, empty 1 ==

== Previous round (5) ==
  [N41] QUIET_DAY_RET60 = ts_sum(where((volume < ts_median(volume, 20)), returns, 0), 60)  -> weak (mean |Rank IC| 0.0107 < 0.015); Rank IC [0.0093, 0.0125, 0.0102]
  [N41] LOUD_MINUS_QUIET_RET60 = (ts_mean(where((volume > ts_mean(volume, 20)), returns, 0), 60) - ts_mean(where((volume < ts_mean(volume, 20)), returns, 0), 60))  -> accepted; Rank IC [-0.0305, -0.0247, -0.0273]; long bp [2.33, 0.88, 1.72]; turnover 0.015; residual IC [-0.0065, -0.0066, -0.0022]
  [N41] QUIET_IDIO_RET60 = ts_sum(where((volume < ts_median(volume, 20)), (returns - mkt_ret), 0), 60)  -> weak (mean |Rank IC| 0.0141 < 0.015); Rank IC [0.0143, 0.0193, 0.0086]
  [N42] VOL_PRICE_DIVERGE20_120 = (rank((ts_mean(volume, 20) / (ts_mean(volume, 120) + 1e-12))) - rank(ts_sum(returns, 20)))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0173, -0.0002, -0.006]
  [N42] DV_TREND_RESI120 = ts_resi(log((dollar_volume + 1)), 120)  -> short_only (top-quintile excess {'y2019': 4.74, 'y2020': -5.49, 'y2021': -3.72} bp/day: no long-side signal); Rank IC [-0.0523, -0.0252, -0.0209]; long bp [4.74, -5.49, -3.72]; turnover 0.225
  [N42] VOL_SLOPE_X_FLAT_PRICE = (rank(ts_slope(log((volume + 1)), 120)) * (1 - rank(abs(ts_sum(returns, 60)))))  -> redundant (residual IC [0.0095, -0.0007, -0.0031] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0111, -0.0185, -0.0246]; long bp [-1.26, 1.36, 2.84]; turnover 0.005
  [N43] DOWNSIDE_SHARE120 = (ts_std(min(returns, 0), 120) / (ts_std(returns, 120) + 1e-12))  -> redundant (residual IC [-0.0002, -0.0083, 0.0034] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0252, 0.0081, 0.0237]; long bp [1.93, -2.83, 2.7]; turnover 0.013
  [N43] TAIL_ASYM120 = (ts_quantile(returns, 120, 0.95) + ts_quantile(returns, 120, 0.05))  -> redundant (residual IC [0.0001, 0.0056, -0.0018] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0231, -0.0132, -0.0255]; long bp [1.69, -2.5, 3.66]; turnover 0.015
  [N43] MKT_DOWN_BETA120 = (ts_cov(returns, min(mkt_ret, 0), 120) / ((ts_std(min(mkt_ret, 0), 120) * ts_std(min(mkt_ret, 0), 120)) + 1e-12))  -> weak (mean |Rank IC| 0.0049 < 0.015); Rank IC [-0.0045, -0.0064, -0.0037]
  [N44] IDIO_REV_Z5_60 = (ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))  -> short_only (top-quintile excess {'y2019': -1.21, 'y2020': -1.13, 'y2021': 0.66} bp/day: no long-side signal); Rank IC [-0.036, -0.0308, -0.0246]; long bp [-1.21, -1.13, 0.66]; turnover 0.244
  [N44] IDIO_CUM_ZSCORE20_120 = ts_zscore(ts_sum((returns - mkt_ret), 20), 120)  -> accepted; Rank IC [-0.0483, -0.028, -0.0226]; long bp [4.45, -0.46, -1.92]; turnover 0.064; residual IC [-0.0075, -0.0136, -0.0029]
  [N44] IDIO_WORST_DAY20 = (ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))  -> weak (mean |Rank IC| 0.0058 < 0.015); Rank IC [0.001, 0.0084, 0.0079]
  [N45] VOL_PEAK_SHARE60 = (ts_max(volume, 60) / (ts_sum(volume, 60) + 1e-12))  -> redundant (residual IC [-0.0021, -0.0074, 0.0002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0196, -0.0232, -0.0047]; long bp [4.14, 7.67, 0.29]; turnover 0.024
  [N45] DV_Q90_MEDIAN120 = (ts_quantile(dollar_volume, 120, 0.9) / (ts_median(dollar_volume, 120) + 1e-12))  -> redundant (residual IC [-0.0054, -0.0091, 0.0007] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0203, -0.0281, -0.0092]; long bp [5.7, 8.41, 0.25]; turnover 0.005
  [N45] VOL_HHI20 = (ts_sum((volume * volume), 20) / ((ts_sum(volume, 20) * ts_sum(volume, 20)) + 1e-12))  -> redundant (residual IC [-0.0083, -0.0009, -0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0397, -0.0294, -0.0151]; long bp [5.33, 5.52, -0.11]; turnover 0.05
  [N46] VWAP_OPEN_DRIFT40 = ts_mean(((vwap / open) - 1), 40)  -> redundant (residual IC [0.0065, -0.0065, 0.0009] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.032, -0.0262, -0.0305]; long bp [1.68, 1.04, -0.08]; turnover 0.024
  [N46] LATE_MINUS_EARLY40 = ts_mean((((close / vwap) - 1) - ((vwap / open) - 1)), 40)  -> short_only (top-quintile excess {'y2019': -1.72, 'y2020': -0.62, 'y2021': -0.26} bp/day: no long-side signal); Rank IC [0.0201, 0.0203, 0.0242]; long bp [-1.72, -0.62, -0.26]; turnover 0.019
  [N46] VWAP_OPEN_STD60 = ts_std(((vwap / open) - 1), 60)  -> redundant (residual IC [0.0017, 0.0031, -0.001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0365, -0.0329, -0.0376]; long bp [-0.52, 0.72, 2.07]; turnover 0.004
  [N47] INDEX_CRASH_RESILIENCE120 = ts_sum(where((index_ret < -0.015), (returns - index_ret), 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0002, 0.0022, 0.0003]
  [N47] INDEX_RALLY_CAPTURE120 = ts_sum(where((index_ret > 0.015), (returns - index_ret), 0), 120)  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [-0.0062, -0.0106, -0.0085]
  [N47] BREADTH_EXTREME_CAPTURE120 = (ts_sum(where((mkt_breadth < 0.25), (returns - mkt_ret), 0), 120) - ts_sum(where((mkt_breadth > 0.75), (returns - mkt_ret), 0), 120))  -> weak (mean |Rank IC| 0.0055 < 0.015); Rank IC [0.0037, 0.01, 0.0029]
  [N48] POST_RESUME_VOL_SHARE120 = (ts_sum(where((delay(suspended, 1) > 0), volume, 0), 120) / (ts_sum(volume, 120) + 1e-12))  -> weak (mean |Rank IC| 0.0062 < 0.015); Rank IC [-0.0124, -0.0036, -0.0026]
  [N48] POST_RESUME_RET120 = ts_sum(where((delay(suspended, 1) > 0), returns, 0), 120)  -> empty (constant or mostly missing on the training period)
  [N48] YOUNG_DOWN_VOL_SHARE20 = ((ts_sum(where((returns < 0), volume, 0), 20) / (ts_sum(volume, 20) + 1e-12)) * (age < 500))  -> weak (mean |Rank IC| 0.0047 < 0.015); Rank IC [-0.0025, -0.0003, -0.0114]
  [N49] IDIO_SHOCK_FREQ120 = ts_mean((abs((returns - mkt_ret)) > 0.07), 120)  -> redundant (residual IC [-0.0082, -0.0049, 0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0416, -0.0369, -0.0322]; long bp [4.28, 3.24, 1.77]; turnover 0.003
  [N49] POST_LIMITUP_IDIO_DRIFT120 = ts_sum(where((delay(limit_up, 1) > 0), (returns - mkt_ret), 0), 120)  -> short_only (top-quintile excess {'y2019': -1.33, 'y2020': -2.83, 'y2021': 0.14} bp/day: no long-side signal); Rank IC [-0.0178, -0.0128, -0.0157]; long bp [-1.33, -2.83, 0.14]; turnover 0.014
  [N49] IDIO_UP_SHOCK_NET120 = (ts_mean(((returns - mkt_ret) > 0.06), 120) - ts_mean(((returns - mkt_ret) < -0.06), 120))  -> redundant (residual IC [-0.0048, -0.0027, -0.0015] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0333, -0.0231, -0.0274]; long bp [2.57, -0.44, 3.76]; turnover 0.009
  [N50] CORR_SEASONING20_120 = (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))  -> redundant (residual IC [0.0034, 0.0043, -0.0019] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0377, 0.0227, 0.0188]; long bp [5.53, 0.94, 5.91]; turnover 0.054
  [N50] YOUNG_INDEX_CORR60 = where((age < 500), ts_corr(returns, index_ret, 60), 0)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0013, 0.0002, -0.0096]
  [N50] AGE_X_IDIO_DRIFT120 = (rank(age) * rank(ts_mean((returns - mkt_ret), 120)))  -> weak (mean |Rank IC| 0.0073 < 0.015); Rank IC [-0.0073, -0.0122, -0.0025]

== Your task (round 6) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N2: Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their persistent divergence  | factors: ['ts_sum(log((open / delay(close, 1))), 20)', '(ts_mean(log((close / open)), 60) - ts_mean(log((open / delay(close, 1))), 60))', 'ts_mean(where((open > delay(close, 1)), (close < open), 0), 40)']
   - 1 x crossover N1 x N41: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Returns earned on quiet (below-normal volume) days come from slow information diffusion an]
   - 1 x crossover N44 x N41: [Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and ] x [Returns earned on quiet (below-normal volume) days come from slow information diffusion an]
   - 1 x crossover N2 x N7: [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv] x [How volume is distributed between up and down days, and how it co-moves with daily amplitu]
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
