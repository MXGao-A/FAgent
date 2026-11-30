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
      notes: Quiet-day returns alone are weak (|IC| ~0.01-0.014, positive sign), but the loud-minus-quiet return spread was accepted with negative IC and residual in all years (weakest 2021), so the volume-conditioned split matters more than quiet-day drift itself.
  N42 (explore, parent R, round 5): A rise in trading activity over months that has not yet shown up in price (volume up over a 20/120 horizon while the 20- | tried 3, accepted 0, best |IC| 0.0328
      notes: Volume-price divergence flips sign; dollar-volume trend residual has strong raw IC (-0.052 in 2019) but no long side in 2020-2021; volume slope x flat price is redundant, so slow activity build-up is a short-side or spanned signal.
  N43 (explore, parent R, round 5): Crash risk, meaning how much of a stock's volatility is on the downside and how fat its left tail is relative to its rig | tried 3, accepted 0, best |IC| 0.0049
      notes: Downside share and tail asymmetry have raw IC ~0.02 but near-zero mixed residuals and a negative 2020 long side; downside market beta is weak, so crash-risk measures are spanned by Alpha158 volatility.
  N44 (explore, parent R, round 5): Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far be | tried 3, accepted 1, best |IC| 0.0305
      notes: The 20-day idiosyncratic cumulative return z-scored over 120 days was accepted (residual -0.003 to -0.014) despite weak long bp in 2020-2021; the 5-day scaled version is short-only and the worst-day ratio is weak, so slower idiosyncratic overshoot works better.
  N45 (mutate, parent N1, round 5): Instead of price-limit events, how concentrated a stock's trading is in time (a few huge days versus steady flow) shows  | tried 3, accepted 0, best |IC| 0.0042
      notes: Volume concentration measures (peak share, Q90/median, HHI) have raw IC -0.02 to -0.04 with good 2019-2020 long bp, but residuals are mixed and fade in 2021; concentration is spanned by Alpha158 volume-std features and VSTD5_RATIO.
  N46 (mutate, parent N2, round 5): Instead of splitting returns at the open, the position of VWAP between the open and the close shows when in the day volu | tried 3, accepted 0, best |IC| 0.0215
      notes: VWAP placement relative to the open has raw IC ~-0.03 but residual is mixed or zero; the late-minus-early spread is short-only, so intraday volume timing via VWAP is already captured by candle and VWAP_CLOSE_GAP_STD60.
  N47 (mutate, parent N4, round 5): Instead of average co-movement, the asymmetric capture of the benchmark's extreme days (relative performance on the inde | tried 3, accepted 0, best |IC| 0.0084
      notes: Relative performance on index crash or rally days and on breadth extremes is weak (|IC| < 0.01) or sign-unstable; asymmetric capture of extreme market days carries no stable information.
  N48 (crossover, parent N7, round 5): Volume asymmetry around trading interruptions is informative: how much volume and return a stock posts in the days after | tried 3, accepted 0, best |IC| 0.0062
      notes: Post-resumption volume share is weak, post-resumption return is empty (too few events), and young down-volume share is weak; suspension aftermath is too sparse in CSI 1000 to be a factor.
  N49 (crossover, parent N1, round 5): Large idiosyncratic shocks that are near limit size, and the market-relative drift after limit-up closes, separate stock | tried 3, accepted 0, best |IC| 0.0154
      notes: Large idiosyncratic shock frequency has strong raw IC (-0.04) and positive long bp but residual fades to zero in 2021; post-limit-up idiosyncratic drift is short-only, so near-limit shocks are spanned by LIMITUP_FREQ60 and volatility.
  N50 (crossover, parent N4, round 5): Newly listed stocks integrate into the market gradually; how fast their co-movement with the benchmark rises (seasoning) | tried 3, accepted 0, best |IC| 0.0073
      notes: Correlation seasoning (20 vs 120-day market correlation) has strong raw IC and long bp but mixed residual; young-listing index correlation and age x drift are unstable or weak, so co-movement seasoning is spanned by IDIO_SHARE60.
  N51 (explore, parent R, round 6): Price behaviour at horizons longer than Alpha158 covers (6-12 months) carries anchoring and intermediate-momentum inform | tried 3, accepted 0, best |IC| 0.0084
  N52 (explore, parent R, round 6): Volatility regimes, meaning recent volatility relative to its own long-run level and the instability of volatility itsel | tried 3, accepted 0, best |IC| 0.0335
  N53 (explore, parent R, round 6): Price impact per unit of traded value (Amihud illiquidity), its recent change and its asymmetry between up and down move | tried 3, accepted 0, best |IC| 0.0223
  N54 (explore, parent R, round 6): Return seasonality at short cycles extends beyond raw returns: the idiosyncratic and intraday components repeat on the s | tried 3, accepted 0, best |IC| 0.0069
  N55 (mutate, parent N44, round 6): Instead of the level of idiosyncratic moves, the shape and regime of idiosyncratic risk (skewness, short-versus-long idi | tried 3, accepted 0, best |IC| 0.0071
  N56 (mutate, parent N1, round 6): Instead of discrete limit events, the persistence of trading activity (volume autocorrelation and the long-run turnover  | tried 3, accepted 0, best |IC| 0.0385
  N57 (mutate, parent N2, round 6): Instead of the overnight/intraday split, the persistent shape of daily candles (lower shadows showing dip buying, upper- | tried 3, accepted 0, best |IC| 0.0276
  N58 (crossover, parent N1, round 6): Limit-up closes reached on below-normal volume (sealed boards with little selling) reflect strong information and locked | tried 3, accepted 0, best |IC| 0.0047
  N59 (crossover, parent N44, round 6): Idiosyncratic overshoots that happen on heavy-volume days are attention-driven and revert, whereas those on quiet days r | tried 3, accepted 0, best |IC| 0.0120
  N60 (crossover, parent N2, round 6): How volume couples with overnight versus intraday returns shows which clientele drives the trading: volume that accompan | tried 3, accepted 0, best |IC| 0.0037

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  (open / delay(close, 1))
  log((age + 1))
  log((open / delay(close, 1)))

== Ledger: 180 candidates: redundant 59, weak 45, unstable 38, short_only 20, accepted 10, unoriginal 5, too_complex 1, empty 1, repeat 1 ==

== Previous round (6) ==
  [N51] MOM_240_20 = (log(delay(close, 20)) - log(delay(close, 240)))  -> weak (mean |Rank IC| 0.0084 < 0.015); Rank IC [0.0076, 0.0152, 0.0024]
  [N51] DAYS_SINCE_HIGH250 = ts_argmax(close, 250)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0069, 0.0031, -0.0023]
  [N51] TREND_R2_SIGNED250 = (ts_rsquare(log(close), 250) * sign(ts_slope(log(close), 250)))  -> weak (mean |Rank IC| 0.0053 < 0.015); Rank IC [0.0003, 0.0141, 0.0014]
  [N52] RANGE_TERM10_120 = (ts_mean(((high - low) / close), 10) / (ts_mean(((high - low) / close), 120) + 1e-12))  -> short_only (top-quintile excess {'y2019': 0.23, 'y2020': -3.72, 'y2021': -0.61} bp/day: no long-side signal); Rank IC [-0.0393, -0.0306, -0.0305]; long bp [0.23, -3.72, -0.61]; turnover 0.029
  [N52] VOL_OF_VOL60 = (ts_std(ts_std(returns, 5), 60) / (ts_mean(ts_std(returns, 5), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0112 < 0.015); Rank IC [-0.0153, -0.0125, -0.0057]
  [N52] VOL_TERM20_250 = (ts_std(returns, 20) / (ts_std(returns, 250) + 1e-12))  -> short_only (top-quintile excess {'y2019': -0.75, 'y2020': -2.8, 'y2021': 0.77} bp/day: no long-side signal); Rank IC [-0.0288, -0.0247, -0.0297]; long bp [-0.75, -2.8, 0.77]; turnover 0.028
  [N53] AMIHUD60 = log((ts_mean((abs(returns) / (dollar_volume + 1)), 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0036, -0.0001, 0.0096]
  [N53] AMIHUD_CHANGE20_120 = log(((ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-12) / (ts_mean((abs(returns) / (dollar_volume + 1)), 120) + 1e-12)))  -> repeat (already tested in an earlier round); Rank IC [0.0167, 0.0263, 0.0239]; long bp [-0.45, -0.19, 1.38]; turnover 0.014
  [N53] AMIHUD_UP_DOWN60 = (ts_mean(where((returns > 0), (returns / (dollar_volume + 1)), 0), 60) / (ts_mean(where((returns < 0), (-(returns) / (dollar_volume + 1)), 0), 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0048, 0.0029, -0.0117]
  [N54] IDIO_WEEKLY_SEASON5 = ((((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 8)) + (delay((returns - mkt_ret), 13) + delay((returns - mkt_ret), 18))) + delay((returns - mkt_ret), 23)) / 5)  -> redundant (residual IC [0.0073, 0.0034, 0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0214, -0.012, -0.0218]; long bp [3.52, -1.22, 2.78]; turnover 1.021
  [N54] INTRA_WEEKLY_SEASON3 = (((delay(((close - open) / open), 3) + delay(((close - open) / open), 8)) + delay(((close - open) / open), 13)) / 3)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N54] BIWEEKLY_SEASON4 = (((delay(returns, 8) + delay(returns, 18)) + (delay(returns, 28) + delay(returns, 38))) / 4)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0094, 0.0037, -0.0151]
  [N55] IDIO_SKEW120 = ts_skew((returns - mkt_ret), 120)  -> weak (mean |Rank IC| 0.0071 < 0.015); Rank IC [-0.0072, -0.0057, -0.0084]
  [N55] IDIO_VOL_TERM20_120 = (ts_std((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))  -> redundant (residual IC [0.0013, -0.0004, 0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0375, -0.0264, -0.0288]; long bp [3.92, -1.51, 1.83]; turnover 0.031
  [N55] IDIO_VOLUME_CORR40 = ts_corr((returns - mkt_ret), (volume / ts_mean(volume, 20)), 40)  -> redundant (residual IC [-0.0068, -0.0005, -0.0006] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0295, -0.0157, -0.0155]; long bp [4.18, 1.81, 1.15]; turnover 0.039
  [N56] VOL_AUTOCORR60 = ts_corr(volume, delay(volume, 1), 60)  -> weak (mean |Rank IC| 0.0150 < 0.015); Rank IC [-0.0135, -0.0208, -0.0106]
  [N56] VOL_RATIO5_250 = (ts_mean(volume, 5) / (ts_mean(volume, 250) + 1e-12))  -> short_only (top-quintile excess {'y2019': 2.63, 'y2020': -4.46, 'y2021': -0.34} bp/day: no long-side signal); Rank IC [-0.0475, -0.0325, -0.0356]; long bp [2.63, -4.46, -0.34]; turnover 0.026
  [N56] VOL_LONG_AUTOCORR120 = ts_corr(log((volume + 1)), delay(log((volume + 1)), 5), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0007, -0.0108, -0.001]
  [N57] LOWER_SHADOW60 = ts_mean(((min(open, close) - low) / close), 60)  -> short_only (top-quintile excess {'y2019': -0.65, 'y2020': -0.96, 'y2021': 1.39} bp/day: no long-side signal); Rank IC [-0.0298, -0.0237, -0.0292]; long bp [-0.65, -0.96, 1.39]; turnover 0.002
  [N57] SHADOW_BALANCE60 = ts_mean((((high - max(open, close)) - (min(open, close) - low)) / close), 60)  -> short_only (top-quintile excess {'y2019': -0.95, 'y2020': 0.16, 'y2021': -1.83} bp/day: no long-side signal); Rank IC [-0.0158, -0.019, -0.018]; long bp [-0.95, 0.16, -1.83]; turnover 0.01
  [N57] CLOSE_LOC_STD60 = ts_std(((((2 * close) - high) - low) / close), 60)  -> redundant (residual IC [-0.0, 0.0005, -0.0033] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0373, -0.0374, -0.0357]; long bp [-0.14, 1.52, 1.61]; turnover 0.003
  [N58] QUIET_LIMITUP120 = ts_sum(where((volume < ts_mean(volume, 20)), limit_up, 0), 120)  -> redundant (residual IC [-0.0027, -0.0051, 0.0042] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0236, -0.0225, -0.0105]; long bp [nan, nan, nan]; turnover 0.008
  [N58] LOUD_MINUS_QUIET_LIMITUP120 = (ts_sum(where((volume > ts_mean(volume, 20)), limit_up, 0), 120) - ts_sum(where((volume < ts_mean(volume, 20)), limit_up, 0), 120))  -> redundant (residual IC [-0.0041, 0.0018, -0.001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0321, -0.0256, -0.0194]; long bp [-2.26, 2.31, 0.04]; turnover 0.008
  [N58] QUIET_LIMITDOWN120 = ts_sum(where((volume < ts_mean(volume, 20)), limit_down, 0), 120)  -> redundant (residual IC [-0.004, -0.0112, 0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0204, -0.0175, -0.0129]; long bp [nan, 0.46, nan]; turnover 0.009
  [N59] LOUD_IDIO_Z20_60 = (ts_sum(where((volume > ts_mean(volume, 20)), (returns - mkt_ret), 0), 20) / (ts_std((returns - mkt_ret), 60) + 1e-12))  -> redundant (residual IC [-0.0004, -0.001, 0.0002] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0519, -0.0309, -0.0277]; long bp [6.19, 0.94, 1.09]; turnover 0.061
  [N59] QUIET_IDIO_Z20_60 = (ts_sum(where((volume < ts_mean(volume, 20)), (returns - mkt_ret), 0), 20) / (ts_std((returns - mkt_ret), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0120 < 0.015); Rank IC [-0.0159, -0.0071, -0.0129]
  [N59] LOUD_IDIO_ZSCORE60_120 = ts_zscore(ts_sum(where((volume > ts_mean(volume, 20)), (returns - mkt_ret), 0), 60), 120)  -> redundant (residual IC [0.0051, -0.0017, -0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0295, -0.0253, -0.0273]; long bp [3.32, 2.55, 2.18]; turnover 0.026
  [N60] OVERNIGHT_VOL_CORR60 = ts_corr(((open - delay(close, 1)) / delay(close, 1)), (volume / ts_mean(volume, 20)), 60)  -> weak (mean |Rank IC| 0.0037 < 0.015); Rank IC [-0.0059, -0.0016, -0.0035]
  [N60] INTRA_VOL_CORR60 = ts_corr(((close - open) / open), (volume / ts_mean(volume, 20)), 60)  -> unoriginal (structural similarity 1.00 with ROC0)
  [N60] VW_OVERNIGHT40 = (ts_sum((((open - delay(close, 1)) / delay(close, 1)) * volume), 40) / (ts_sum(volume, 40) + 1e-12))  -> weak (mean |Rank IC| 0.0033 < 0.015); Rank IC [0.002, 0.0067, 0.0011]

== Your task (round 7) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N44: Short-term idiosyncratic moves scaled by the stock's own idiosyncratic risk overshoot and revert; a stock that is far below its usual market | factors: ['(ts_sum((returns - mkt_ret), 5) / (ts_std((returns - mkt_ret), 60) + 1e-12))', 'ts_zscore(ts_sum((returns - mkt_ret), 20), 120)', '(ts_min((returns - mkt_ret), 20) / (ts_std((returns - mkt_ret), 120) + 1e-12))']
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N2: Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their persistent divergence  | factors: ['ts_sum(log((open / delay(close, 1))), 20)', '(ts_mean(log((close / open)), 60) - ts_mean(log((open / delay(close, 1))), 60))', 'ts_mean(where((open > delay(close, 1)), (close < open), 0), 40)']
   - 1 x crossover N1 x N4: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative str]
   - 1 x crossover N2 x N41: [Overnight (close-to-open) and intraday (open-to-close) returns are driven by different inv] x [Returns earned on quiet (below-normal volume) days come from slow information diffusion an]
   - 1 x crossover N1 x N7: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [How volume is distributed between up and down days, and how it co-moves with daily amplitu]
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
