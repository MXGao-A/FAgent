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

== Library: 28 factors in 16 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  N1 (explore, parent R, round 1): Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aft | tried 3, accepted 1, best |IC| 0.0298
      notes: Limit-up frequency over 60d is a stable negative predictor (|IC| 0.024-0.041) and survived the residual test, but long side is undefined in 2 of 3 years because most stocks have zero count; net limit balance is short-only, so limit events mainly identify losers to avoid.
  N2 (explore, parent R, round 1): Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their pe | tried 3, accepted 1, best |IC| 0.0148
      notes: Raw overnight momentum is weak, but the 60d intraday-minus-overnight spread is a steady negative signal with positive long bp and residual IC in all years; gap-fail frequency is close to threshold but fades in 2021.
  N3 (explore, parent R, round 1): Price impact per unit of traded value (Amihud illiquidity) and its change carry an illiquidity premium and liquidity-sho | tried 3, accepted 0, best |IC| 0.0222
      notes: Amihud level is unstable; its 20/120 trend has decent raw IC but mixed-sign residual and flat long side, so illiquidity changes are mostly spanned by Alpha158 volume features.
  N4 (explore, parent R, round 1): Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative strength predict returns via low- | tried 3, accepted 1, best |IC| 0.0143
      notes: Beta is unstable, while idiosyncratic share of risk is a robust negative factor with strong long bp and residual IC; index-relative medium-term strength is too weak, suggesting risk-composition rather than relative return carries information.
  N5 (explore, parent R, round 1): Long-horizon trend information (12-1 month momentum, 52-week-high anchoring, trend smoothness) is priced beyond the 5-60 | tried 3, accepted 0, best |IC| 0.0077
      notes: All long-horizon trend proxies (12-1 momentum, 52-week high, trend R2) are weak or sign-unstable in CSI 1000 over 2019-2021; drop long-horizon price momentum as a direction.
  N6 (explore, parent R, round 1): Lottery-like return distributions (extreme daily maxima, positive skew, asymmetric tails) are overpriced by retail inves | tried 3, accepted 0, best |IC| 0.0410
      notes: Lottery features have the largest raw IC (MAX_RET20 -0.04) but are short-only or fully explained by Alpha158 volatility/skew; they need conditioning on another dimension (volume, overnight) to add information.
  N7 (explore, parent R, round 1): How volume is distributed between up and down days, and how it co-moves with daily amplitude, reveals accumulation or di | tried 3, accepted 1, best |IC| 0.0138
      notes: Up-volume share over 40d passed with small but consistent residual IC; return-volume correlations are unstable or weak, so asymmetric volume splits work better than correlations.
  N8 (explore, parent R, round 1): Persistent intraday structure (closing above VWAP, closing location within the range, upper-shadow selling) over weeks t | tried 3, accepted 0, best |IC| 0.0109
      notes: Close-vs-VWAP and closing location are spanned by Alpha158 candle features; upper shadows carry nothing; intraday structure needs a different construction (path asymmetry, VWAP position) to be useful.
  N9 (explore, parent R, round 1): Volatility regimes (short-versus-long volatility term structure and volatility-of-volatility) predict returns as risk is | tried 3, accepted 0, best |IC| 0.0310
      notes: Volatility term-structure factors have solid negative IC but no long side (top quintile flat or negative); they are short-side signals and not useful for a long-only top-50 portfolio.
  N10 (explore, parent R, round 1): Stocks' behaviour conditional on market state (down days, breadth, asymmetric up/down co-movement) reveals defensive qua | tried 3, accepted 0, best |IC| 0.0110
      notes: Breadth correlation has strong raw IC and long bp but is redundant with Alpha158 + IDIO_SHARE60; down-market excess return and asymmetric correlation are weak or unstable.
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
  N32 (explore, parent R, round 4): Returns have periodic seasonality at the weekly and monthly cycle (recurring flows such as weekday effects, monthly fund | tried 3, accepted 1, best |IC| 0.0070
  N33 (explore, parent R, round 4): Exposure to market-wide style swings, namely the large-versus-small spread (benchmark index minus equal-weighted pool) a | tried 3, accepted 0, best |IC| 0.0080
  N34 (explore, parent R, round 4): How much volume a stock trades on days it breaks to new 20-day highs or lows, and how it behaves on the day after a brea | tried 3, accepted 0, best |IC| 0.0149
  N35 (mutate, parent N1, round 4): Instead of attention shocks (limit events), the opposite state of neglect, namely volume troughs and dried-up liquidity  | tried 3, accepted 0, best |IC| 0.0064
  N36 (mutate, parent N2, round 4): Where the open lands relative to the previous day's high-low range (not the previous close) shows whether overnight orde | tried 3, accepted 0, best |IC| 0.0050
  N37 (mutate, parent N4, round 4): Rather than co-movement with the market, the stock's own intraday noise structure (how much of the daily range turns int | tried 3, accepted 0, best |IC| 0.0137
  N38 (crossover, parent N4, round 4): Failed intraday spikes are informative mainly when they are idiosyncratic (not explained by the market's move) or happen | tried 3, accepted 0, best |IC| 0.0024
  N39 (crossover, parent N4, round 4): Volume split by market-relative outcomes shows accumulation when it occurs on large idiosyncratic moves or on defensive  | tried 3, accepted 0, best |IC| 0.0046
  N40 (crossover, parent N12, round 4): Young listings attract retail speculation, so failed intraday spikes and repeated retreats from the daily high are more  | tried 3, accepted 0, best |IC| 0.0053

== Over-used sub-formulas (rejected) ==
  ((high - low) + 1e-12)
  (open / delay(close, 1))
  log((age + 1))
  log((open / delay(close, 1)))

== Ledger: 120 candidates: redundant 39, unstable 30, weak 28, short_only 11, accepted 8, unoriginal 3, too_complex 1 ==

== Previous round (4) ==
  [N31] PATH_EFFICIENCY60 = (abs(delta(close, 60)) / (ts_sum(abs(delta(close, 1)), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0118 < 0.015); Rank IC [-0.0151, -0.0162, -0.004]
  [N31] EFFICIENCY_SHIFT10_60 = ((abs(delta(close, 10)) / (ts_sum(abs(delta(close, 1)), 10) + 1e-12)) - (abs(delta(close, 60)) / (ts_sum(abs(delta(close, 1)), 60) + 1e-12)))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0114, 0.0029, 0.0004]
  [N31] VW_DIRECTION_CONSISTENCY60 = (abs(ts_sum((returns * volume), 60)) / (ts_sum((abs(returns) * volume), 60) + 1e-12))  -> redundant (residual IC [-0.0, -0.0032, -0.0027] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0242, -0.0149, -0.0173]; long bp [2.65, -1.97, 0.01]; turnover 0.063
  [N32] WEEKLY_SEASON5 = (((((delay(returns, 3) + delay(returns, 8)) + delay(returns, 13)) + delay(returns, 18)) + delay(returns, 23)) / 5)  -> accepted; Rank IC [-0.0214, -0.012, -0.0218]; long bp [3.52, -1.22, 2.78]; turnover 1.021; residual IC [-0.0119, -0.0039, -0.0052]
  [N32] MONTHLY_SEASON5 = (((((delay(returns, 19) + delay(returns, 40)) + delay(returns, 61)) + delay(returns, 82)) + delay(returns, 103)) / 5)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0061, 0.0041, -0.005]
  [N32] WEEKLY_SEASON_INTRADAY5 = (((((delay(log((close / open)), 3) + delay(log((close / open)), 8)) + delay(log((close / open)), 13)) + delay(log((close / open)), 18)) + delay(log((close / open)), 23)) / 5)  -> too_complex (size 36 / depth 9)
  [N33] SIZE_SPREAD_CORR60 = ts_corr(returns, (index_ret - mkt_ret), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0028, 0.0122, -0.0]
  [N33] BREADTH_IDIO_CORR60 = ts_corr((returns - mkt_ret), mkt_breadth, 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0011, -0.0093, -0.0067]
  [N33] SIZE_SPREAD_BETA120 = (ts_cov((returns - mkt_ret), (index_ret - mkt_ret), 120) / ((ts_std((index_ret - mkt_ret), 120) * ts_std((index_ret - mkt_ret), 120)) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0134, 0.0115, -0.001]
  [N34] BREAKOUT_VOL_SHARE60 = (ts_sum(where((close > delay(ts_max(close, 20), 1)), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))  -> redundant (residual IC [0.0004, 0.0027, -0.0033] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0196, -0.0137, -0.0216]; long bp [2.9, -0.11, 3.85]; turnover 0.01
  [N34] BREAKDOWN_VOL_SHARE60 = (ts_sum(where((close < delay(ts_min(close, 20), 1)), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))  -> weak (mean |Rank IC| 0.0149 < 0.015); Rank IC [0.0167, 0.0107, 0.0173]
  [N34] BREAKOUT_FOLLOW_THROUGH60 = ts_mean(where((delay(close, 1) > delay(ts_max(close, 20), 2)), returns, 0), 60)  -> weak (mean |Rank IC| 0.0093 < 0.015); Rank IC [-0.0143, -0.0077, -0.0059]
  [N35] VOL_TROUGH_FREQ120 = ts_mean((volume < (0.5 * ts_mean(volume, 60))), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0035, -0.0063, 0.0135]
  [N35] DAYS_SINCE_VOLMIN120 = ts_argmin(volume, 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0, 0.0022, 0.0129]
  [N35] DV_FLOOR_RATIO20_120 = (ts_min(dollar_volume, 20) / (ts_mean(dollar_volume, 120) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0046, -0.006, -0.0177]
  [N36] OPEN_IN_PRIOR_RANGE40 = ts_mean(((open - delay(low, 1)) / ((delay(high, 1) - delay(low, 1)) + 1e-12)), 40)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.001, 0.008, 0.0006]
  [N36] RANGE_GAP_BALANCE60 = (ts_mean((open > delay(high, 1)), 60) - ts_mean((open < delay(low, 1)), 60))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0074, 0.0077, -0.0]
  [N36] INSIDE_DAY_FREQ60 = ts_mean(((high < delay(high, 1)) * (low > delay(low, 1))), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0, -0.0055, -0.0013]
  [N37] CC_PARK_RATIO60 = (ts_std(returns, 60) / (ts_mean(log((high / low)), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0137 < 0.015); Rank IC [-0.0143, -0.0145, -0.0124]
  [N37] BODY_RANGE_MEAN60 = ts_mean((abs((close - open)) / ((high - low) + 1e-12)), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [0.0019, -0.0116, -0.0089]
  [N37] RANGE_MOVE_CORR60 = ts_corr(log((high / low)), abs(returns), 60)  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [0.0153, 0.0033, 0.0074]
  [N38] IDIO_SPIKE_REJECT60 = ts_mean(where(((((high / delay(close, 1)) - 1) - mkt_ret) > 0.05), ((high - close) / ((high - low) + 1e-12)), 0), 60)  -> redundant (residual IC [0.0004, 0.0013, -0.0032] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0351, -0.0284, -0.0329]; long bp [2.02, 0.1, 3.01]; turnover 0.006
  [N38] WEAKMKT_SPIKE_REJECT60 = ts_mean(where((((high / delay(close, 1)) > 1.05) * (mkt_ret < 0)), ((high - close) / ((high - low) + 1e-12)), 0), 60)  -> redundant (residual IC [-0.002, -0.0014, -0.004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0337, -0.0306, -0.0315]; long bp [4.22, 2.46, 2.9]; turnover 0.011
  [N38] IDIO_X_HIGH_RETREAT20 = (rank((ts_std((returns - mkt_ret), 60) / (ts_std(returns, 60) + 1e-12))) * rank(ts_mean(((high - close) / ((high - low) + 1e-12)), 20)))  -> unoriginal (structural similarity 1.00 with IDIO_SHARE60)
  [N39] DEF_ACCUM_VOL60 = (ts_sum(where(((mkt_ret < 0) * (returns > 0)), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))  -> redundant (residual IC [-0.0014, -0.0038, -0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0351, -0.0241, -0.0274]; long bp [4.29, 1.74, 5.22]; turnover 0.022
  [N39] IDIO_BIG_VOL_NET60 = ((ts_sum(where(((returns - mkt_ret) > 0.02), volume, 0), 60) - ts_sum(where(((returns - mkt_ret) < -0.02), volume, 0), 60)) / (ts_sum(volume, 60) + 1e-12))  -> redundant (residual IC [0.0017, 0.0023, -0.0038] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0221, -0.013, -0.0199]; long bp [3.28, -1.82, 2.45]; turnover 0.027
  [N39] VW_IDIO_DIRECTION40 = (ts_sum(((returns - mkt_ret) * volume), 40) / (ts_sum((abs((returns - mkt_ret)) * volume), 40) + 1e-12))  -> redundant (residual IC [-0.006, -0.0041, -0.0036] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0421, -0.0258, -0.0311]; long bp [5.46, 1.52, 2.49]; turnover 0.039
  [N40] YOUNG_SPIKE_REJECT60 = (ts_mean(where(((high / delay(close, 1)) > 1.06), ((high - close) / ((high - low) + 1e-12)), 0), 60) * (1 - rank(log((age + 1)))))  -> unoriginal (structural similarity 1.00 with SPIKE_REJECT60)
  [N40] YOUNG_HIGH_RETREAT20 = (ts_mean(((high - close) / ((high - low) + 1e-12)), 20) * (1 - rank(log((age + 1)))))  -> weak (mean |Rank IC| 0.0053 < 0.015); Rank IC [-0.0007, -0.0027, -0.0125]
  [N40] YOUNG_MAX_DROP_FROM_HIGH20 = ((1 - rank(log((age + 1)))) * rank(ts_max(((high - close) / delay(close, 1)), 20)))  -> redundant (residual IC [-0.0051, -0.0044, 0.0007] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0307, -0.0306, -0.0309]; long bp [0.73, 0.15, 1.09]; turnover 0.034

== Your task (round 5) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N2: Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their persistent divergence  | factors: ['ts_sum(log((open / delay(close, 1))), 20)', '(ts_mean(log((close / open)), 60) - ts_mean(log((open / delay(close, 1))), 60))', 'ts_mean(where((open > delay(close, 1)), (close < open), 0), 40)']
   - 1 x mutate N4: Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative strength predict returns via low-beta and idiosyncrat | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', '(ts_std((returns - mkt_ret), 60) / (ts_std(returns, 60) + 1e-12))', '(ts_sum((returns - index_ret), 60) - ts_sum((returns - index_ret), 5))']
   - 1 x crossover N7 x N12: [How volume is distributed between up and down days, and how it co-moves with daily amplitu] x [Trading interruptions and listing age mark information and supply events: recently resumed]
   - 1 x crossover N1 x N4: [Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constra] x [Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative str]
   - 1 x crossover N4 x N12: [Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative str] x [Trading interruptions and listing age mark information and supply events: recently resumed]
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
