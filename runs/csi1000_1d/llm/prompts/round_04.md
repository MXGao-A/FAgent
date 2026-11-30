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

== Library: 27 factors in 15 families (family size, representative, stats) ==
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

== Hypothesis tree (most recent 40 nodes) ==
  R (root, parent None, round 0): Alpha158(20) seed library (root) | tried 0, accepted 0, best |IC| 0.0000
      notes: Seed library holds only short-horizon (1-20d) price momentum/reversal, volume ratio, volatility and candle-shape factors; no event flags, gaps, liquidity, market-relative, long-horizon or regime factors yet, so round 1 explores those gaps.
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
  N22 (explore, parent R, round 3): How consistently a stock ranks in the daily cross-section (frequency of being a top or bottom daily performer, rank stab | tried 3, accepted 0, best |IC| 0.0156
  N23 (explore, parent R, round 3): Investors anchor to their purchase price; the gap between the current price and the volume-weighted average cost of rece | tried 3, accepted 1, best |IC| 0.0066
  N24 (explore, parent R, round 3): Price efficiency differs across stocks: variance ratios and return autocorrelation reveal persistent under- or over-reac | tried 3, accepted 0, best |IC| 0.0087
  N25 (mutate, parent N1, round 3): Instead of extreme limit events, the opposite end of price discreteness, frequent near-zero-return and very narrow-range | tried 3, accepted 0, best |IC| 0.0179
  N26 (mutate, parent N2, round 3): Information that arrives continuously in many small moves is underreacted to (frog-in-the-pan), whereas information arri | tried 3, accepted 0, best |IC| 0.0093
  N27 (mutate, parent N4, round 3): A stock's position in the cross-sectional liquidity ranking and changes in that position capture shifts of investor atte | tried 3, accepted 0, best |IC| 0.0382
  N28 (crossover, parent N4, round 3): Volume split by market-relative performance (days the stock beats the market, days the market falls) reveals idiosyncrat | tried 3, accepted 0, best |IC| 0.0080
  N29 (crossover, parent N2, round 3): The overnight-versus-intraday clientele divergence is strongest in young listings, where retail overnight speculation do | tried 3, accepted 0, best |IC| 0.0041
  N30 (crossover, parent N2, round 3): Where volume concentrates relative to the overnight/intraday split (gap-up days, intraday-up days) shows whether overnig | tried 3, accepted 0, best |IC| 0.0109

== Over-used sub-formulas (rejected) ==
  (open / delay(close, 1))
  log((open / delay(close, 1)))

== Ledger: 90 candidates: redundant 31, weak 22, unstable 18, short_only 11, accepted 7, unoriginal 1 ==

== Previous round (3) ==
  [N21] DAYS_SINCE_VOLMAX120 = ts_argmax(volume, 120)  -> redundant (residual IC [0.0032, -0.0013, -0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0232, -0.0211, -0.0229]; long bp [2.16, 3.51, 3.9]; turnover 0.036
  [N21] DAYS_SINCE_RETMAX120 = ts_argmax(returns, 120)  -> redundant (residual IC [0.0036, -0.0021, -0.0015] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.017, -0.0162, -0.0175]; long bp [-0.01, 1.68, 3.12]; turnover 0.034
  [N21] VOLPEAK_DECAY120 = (ts_max(volume, 120) / (ts_mean(volume, 20) + 1e-12))  -> short_only (top-quintile excess {'y2019': -0.55, 'y2020': -2.43, 'y2021': 1.35} bp/day: no long-side signal); Rank IC [0.0153, 0.0082, 0.027]; long bp [-0.55, -2.43, 1.35]; turnover 0.008
  [N22] XS_RANK_MEAN60 = ts_mean(rank(returns), 60)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0031, 0.0042, -0.0084]
  [N22] XS_RANK_STD60 = ts_std(rank(returns), 60)  -> redundant (residual IC [-0.0019, 0.0023, -0.0011] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0387, -0.0312, -0.0367]; long bp [1.6, 0.75, 2.77]; turnover 0.004
  [N22] XS_TAIL_BALANCE60 = (ts_mean((rank(returns) > 0.9), 60) - ts_mean((rank(returns) < 0.1), 60))  -> short_only (top-quintile excess {'y2019': 1.07, 'y2020': -3.37, 'y2021': 0.83} bp/day: no long-side signal); Rank IC [-0.0156, -0.0083, -0.023]; long bp [1.07, -3.37, 0.83]; turnover 0.017
  [N23] CGO120 = ((close / (ts_sum(dollar_volume, 120) / (ts_sum(volume, 120) + 1e-12))) - 1)  -> redundant (residual IC [0.0062, 0.0141, -0.0006] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0303, -0.0114, -0.023]; long bp [2.47, -3.96, 3.09]; turnover 0.018
  [N23] COST_BASIS_SHIFT20_250 = (((ts_sum(dollar_volume, 20) / (ts_sum(volume, 20) + 1e-12)) / (ts_sum(dollar_volume, 250) / (ts_sum(volume, 250) + 1e-12))) - 1)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0097, 0.0081, -0.0073]
  [N23] VWAP_CLOSE_GAP_STD60 = ts_std(((close / vwap) - 1), 60)  -> accepted; Rank IC [-0.0363, -0.0383, -0.0332]; long bp [0.86, 2.1, 1.54]; turnover 0.003; residual IC [-0.0057, -0.0124, -0.0018]
  [N24] VAR_RATIO5_60 = ((ts_std(pct_change(close, 5), 60) * ts_std(pct_change(close, 5), 60)) / (((5 * ts_std(returns, 60)) * ts_std(returns, 60)) + 1e-12))  -> weak (mean |Rank IC| 0.0041 < 0.015); Rank IC [-0.0054, -0.0019, -0.0049]
  [N24] AUTOCORR1_60 = ts_corr(returns, delay(returns, 1), 60)  -> weak (mean |Rank IC| 0.0087 < 0.015); Rank IC [-0.0141, -0.0054, -0.0067]
  [N24] VOL_CLUSTER60 = ts_corr(abs(returns), delay(abs(returns), 1), 60)  -> redundant (residual IC [-0.0068, -0.0016, 0.0029] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0229, -0.0188, -0.0061]; long bp [4.68, 3.22, -0.43]; turnover 0.021
  [N25] ZERO_RET_FREQ60 = ts_mean((abs(returns) < 0.003), 60)  -> redundant (residual IC [-0.001, 0.0007, -0.0007] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [0.0171, 0.0202, 0.0245]; long bp [0.07, -0.14, 0.36]; turnover 0.009
  [N25] TIGHT_RANGE_FREQ60 = ts_mean((((high - low) / (close + 1e-12)) < 0.02), 60)  -> short_only (top-quintile excess {'y2019': -4.03, 'y2020': -2.1, 'y2021': -0.88} bp/day: no long-side signal); Rank IC [0.0155, 0.0112, 0.027]; long bp [-4.03, -2.1, -0.88]; turnover 0.002
  [N25] RANGE_COMPRESS5_120 = (ts_mean((high - low), 5) / (ts_mean((high - low), 120) + 1e-12))  -> redundant (residual IC [0.0057, -0.0028, -0.0038] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0429, -0.0301, -0.0346]; long bp [1.97, -3.33, 1.62]; turnover 0.052
  [N26] FROG_PAN60 = (sign(ts_sum(returns, 60)) * (ts_mean((returns < 0), 60) - ts_mean((returns > 0), 60)))  -> weak (mean |Rank IC| 0.0080 < 0.015); Rank IC [0.0114, 0.012, 0.0005]
  [N26] UPDAY_FREQ120 = ts_mean((returns > 0), 120)  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0009, 0.0049, -0.0057]
  [N26] MOVE_CONCENTRATION60 = (ts_max(abs(returns), 60) / (ts_sum(abs(returns), 60) + 1e-12))  -> weak (mean |Rank IC| 0.0093 < 0.015); Rank IC [0.0119, 0.0126, 0.0035]
  [N27] DV_RANK_SHIFT5_120 = (ts_mean(rank(dollar_volume), 5) - ts_mean(rank(dollar_volume), 120))  -> short_only (top-quintile excess {'y2019': 2.03, 'y2020': -4.2, 'y2021': 0.87} bp/day: no long-side signal); Rank IC [-0.0462, -0.0328, -0.0356]; long bp [2.03, -4.2, 0.87]; turnover 0.023
  [N27] DV_RANK_STD60 = ts_std(rank(dollar_volume), 60)  -> redundant (residual IC [-0.001, -0.008, -0.0014] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0263, -0.0293, -0.0125]; long bp [2.68, 2.04, 0.2]; turnover 0.004
  [N27] LOG_DV120 = log((ts_mean(dollar_volume, 120) + 1))  -> redundant (residual IC [-0.0071, 0.0004, -0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0237, -0.0155, -0.0192]; long bp [2.86, 1.59, 0.02]; turnover 0.0
  [N28] REL_UP_VOL_SHARE40 = (ts_sum(where((returns > mkt_ret), volume, 0), 40) / (ts_sum(volume, 40) + 1e-12))  -> redundant (residual IC [-0.0037, -0.0022, 0.0008] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0324, -0.0195, -0.0265]; long bp [3.46, -1.28, 2.09]; turnover 0.033
  [N28] MKTDOWN_VOL_SHARE60 = (ts_sum(where((mkt_ret < 0), volume, 0), 60) / (ts_sum(volume, 60) + 1e-12))  -> unstable (Rank IC changes sign across validation years); Rank IC [-0.0108, -0.015, 0.0018]
  [N28] IDIO_RET_VOL_CORR60 = ts_corr((returns - mkt_ret), (volume / (ts_mean(volume, 20) + 1e-12)), 60)  -> redundant (residual IC [-0.0099, -0.0004, -0.0017] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0267, -0.0092, -0.0132]; long bp [4.09, 0.4, 1.69]; turnover 0.025
  [N29] YOUNG_INTRA_OVN60 = (rank((ts_mean(log((close / open)), 60) - ts_mean((log(open) - log(delay(close, 1))), 60))) * (1 - rank(log((age + 1)))))  -> redundant (residual IC [0.0008, -0.0056, 0.0032] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0329, -0.0211, -0.0241]; long bp [4.27, 2.48, 2.28]; turnover 0.018
  [N29] YOUNG_GAPUP_FREQ40 = (ts_mean((open > (delay(close, 1) * 1.02)), 40) * (1 - rank(log((age + 1)))))  -> redundant (residual IC [-0.0066, -0.0004, -0.004] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0307, -0.0228, -0.0278]; long bp [3.5, 6.68, 8.37]; turnover 0.018
  [N29] SEASONED_INTRADAY60 = (ts_mean(log((close / open)), 60) * rank(log((age + 1))))  -> unstable (Rank IC changes sign across validation years); Rank IC [0.01, -0.0043, -0.0002]
  [N30] GAPUP_VOL_SHARE40 = (ts_sum(where((open > delay(close, 1)), volume, 0), 40) / (ts_sum(volume, 40) + 1e-12))  -> weak (mean |Rank IC| 0.0109 < 0.015); Rank IC [0.0151, 0.0138, 0.0037]
  [N30] INTRA_UP_VOL_SHARE40 = (ts_sum(where((close > open), volume, 0), 40) / (ts_sum(volume, 40) + 1e-12))  -> redundant (residual IC [0.0001, -0.0024, -0.001] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0245, -0.0179, -0.0241]; long bp [1.3, 0.47, 0.39]; turnover 0.034
  [N30] VW_INTRADAY_RET40 = (ts_sum((log((close / open)) * volume), 40) / (ts_sum(volume, 40) + 1e-12))  -> redundant (residual IC [-0.003, -0.0021, -0.0006] vs Alpha158 + library (need one sign and mean >= 0.005)); Rank IC [-0.0377, -0.0272, -0.0313]; long bp [2.47, 1.45, 0.76]; turnover 0.034

== Your task (round 4) ==
1. Notes: for each tree node expanded in the previous round, write one short evidence-based note.
2. Produce exactly 10 expansions, 3 factors each, filling these slots:
   - 4 x explore
   - 1 x mutate N1: Price-limit events (limit-up / limit-down closes) mark retail attention shocks and constrained price discovery whose aftermath is predictabl | factors: ['ts_sum(limit_up, 60)', '(ts_sum(limit_down, 20) - ts_sum(limit_up, 20))', '(ts_sum(limit_up, 20) * ((close / ts_max(high, 20)) - 1))']
   - 1 x mutate N2: Overnight (close-to-open) and intraday (open-to-close) returns are driven by different investor clienteles, and their persistent divergence  | factors: ['ts_sum(log((open / delay(close, 1))), 20)', '(ts_mean(log((close / open)), 60) - ts_mean(log((open / delay(close, 1))), 60))', 'ts_mean(where((open > delay(close, 1)), (close < open), 0), 40)']
   - 1 x mutate N4: Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative strength predict returns via low-beta and idiosyncrat | factors: ['(ts_cov(returns, mkt_ret, 60) / ((ts_std(mkt_ret, 60) * ts_std(mkt_ret, 60)) + 1e-12))', '(ts_std((returns - mkt_ret), 60) / (ts_std(returns, 60) + 1e-12))', '(ts_sum((returns - index_ret), 60) - ts_sum((returns - index_ret), 5))']
   - 1 x crossover N4 x N15: [Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative str] x [Near-limit intraday extremes that fail to hold (broken limit-ups, deep intraday panics tha]
   - 1 x crossover N4 x N7: [Co-movement with the market (beta, idiosyncratic share of risk) and benchmark-relative str] x [How volume is distributed between up and down days, and how it co-moves with daily amplitu]
   - 1 x crossover N12 x N15: [Trading interruptions and listing age mark information and supply events: recently resumed] x [Near-limit intraday extremes that fail to hold (broken limit-ups, deep intraday panics tha]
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
