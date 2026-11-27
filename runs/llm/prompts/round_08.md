You are a quantitative researcher mining formulaic alpha factors for China A-shares.

Setting (fixed; you cannot change it):
- Universe: CSI 300 index members on each day (point-in-time membership). Daily data.
- Target: the return from the close of day t+1 to the close of day t+2, i.e. factors computed after the
  close of day t predict the next day's return of a position opened at the next close.
- Model: LightGBM with fixed hyper-parameters, trained on all factors in the library at once. Each factor is
  robust-z-scored on the training period; missing values become 0.
- Portfolio: hold the 50 highest-scored stocks, replace at most 5 per day; 5 bp buy / 15 bp sell costs;
  stocks at the daily price limit or suspended cannot trade. Benchmark: CSI 300 index.
- Periods: train 2008-01-01 to 2014-12-31, validation 2015-01-01 to 2016-12-31. A later test period exists but is never shown to you.
- Results you receive are validation-period numbers: IC / Rank IC of the model's score against the target, and
  the portfolio's annualised excess return over the benchmark after costs (ARR), its information ratio (IR)
  and maximum drawdown (MDD).
- New factors are added to the library only if validation IC AND validation ARR both improve on the best so
  far. Factors with an average daily rank correlation of 0.99 or more with an existing factor are rejected as
  duplicates.


== Factor expression language ==
FIELDS (daily, per stock; prices and volume are split- and dividend-adjusted)
  open, high, low, close, volume, returns (close-to-close), vwap (proxy: (high+low+close)/3),
  dollar_volume (close * volume)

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

== Current factor library (26 factors) ==
  RESI5 = ts_resi(close,5)/close   (Alpha20)
  WVMA5 = ts_std(abs(close/delay(close,1)-1)*volume,5)/(ts_mean(abs(close/delay(close,1)-1)*volume,5)+1e-12)   (Alpha20)
  RSQR5 = ts_rsquare(close,5)   (Alpha20)
  KLEN = (high-low)/open   (Alpha20)
  RSQR10 = ts_rsquare(close,10)   (Alpha20)
  CORR5 = ts_corr(close,log(volume+1),5)   (Alpha20)
  CORD5 = ts_corr(close/delay(close,1),log(volume/delay(volume,1)+1),5)   (Alpha20)
  CORR10 = ts_corr(close,log(volume+1),10)   (Alpha20)
  ROC60 = delay(close,60)/close   (Alpha20)
  RESI10 = ts_resi(close,10)/close   (Alpha20)
  VSTD5 = ts_std(volume,5)/(volume+1e-12)   (Alpha20)
  RSQR60 = ts_rsquare(close,60)   (Alpha20)
  CORR60 = ts_corr(close,log(volume+1),60)   (Alpha20)
  WVMA60 = ts_std(abs(close/delay(close,1)-1)*volume,60)/(ts_mean(abs(close/delay(close,1)-1)*volume,60)+1e-12)   (Alpha20)
  STD5 = ts_std(close,5)/close   (Alpha20)
  RSQR20 = ts_rsquare(close,20)   (Alpha20)
  CORD60 = ts_corr(close/delay(close,1),log(volume/delay(volume,1)+1),60)   (Alpha20)
  CORD10 = ts_corr(close/delay(close,1),log(volume/delay(volume,1)+1),10)   (Alpha20)
  CORR20 = ts_corr(close,log(volume+1),20)   (Alpha20)
  KLOW = (min(open,close)-low)/open   (Alpha20)
  REV5 = -(ts_sum(returns, 5))   (round 1)
  MAXRET20 = -(ts_max(returns, 20))   (round 1)
  VREV5 = -(ts_sum(((returns * volume) / (ts_mean(volume, 20) + 1e-12)), 5))   (round 1)
  ABVOL5 = -(log(((ts_mean(volume, 5) + 1) / (ts_mean(volume, 60) + 1))))   (round 2)
  LOWVOL20 = -(ts_std(returns, 20))   (round 2)
  DVOLZ20 = -(ts_zscore(log((dollar_volume + 1)), 20))   (round 2)

Best validation result so far: IC 0.0507, ICIR 0.368, Rank IC 0.0501, ARR +19.64%, IR 1.56, MDD -13.93%
Starting point (Alpha20 library): IC 0.0401, ICIR 0.323, Rank IC 0.0392, ARR +14.87%, IR 1.16, MDD -12.56%

== Your research notes from the previous round ==
- Accepted progression: Alpha20 IC 0.0401 / ARR +14.87%; round 1 (reversal/MAX) IC 0.0478 / ARR +17.82%; round 2 (activity/volatility) IC 0.0507 / ARR +19.64%, IR 1.56, MDD -13.93% (current best). Rounds 3-6 all rejected.
- Short-horizon reversal is the strongest family (REV5 Rank IC about +0.052 in train and validation). Further reversal variants (VREV5, CLV5) mostly restate it and can lower top-50 ARR even when IC rises.
- Abnormal activity relative to a stock's own history works modestly and stably: ABVOL5 (train +0.015, valid +0.030), DVOLZ20 (train +0.023, valid +0.026). Extending it with volume instability (LVSTD20, AVCORR20) cut ARR to +15.86%. The activity family looks saturated.
- Factors weak in train (Rank IC below about +0.013) but moderate in validation (MAXRET20, LOWVOL20, AMIHUD20, LOWDV60, LVSTD20) are not robust and usually hurt ARR when added. Liquidity/size levels cut ARR; do not pursue them.
- Dead ends with near-zero or wrong-sign IC: overnight-gap reversal (OVNREV20), return skewness (NSKEW20), 12-1 month momentum (MOM250_20), abs-return/volume correlation (AVCORR20). Do not pursue them.
- Upper shadow (KUP5) has negative IC (-0.015 train, -0.040 valid): large upper shadows come before higher returns.
- IC gains without ARR gains are common (rounds 3, 5 and 6). A new factor must change the top-50 selection usefully, not just add small IC; prefer dimensions not yet in the library over variants of existing families.
- Unexplored dimensions so far: co-movement with the market (returns minus demean(returns) gives the cross-sectional mean return), and the price's position within its recent range.

== Experiment history (oldest first) ==
Round 1: CSI 300 stocks show short-term overreaction: stocks with large recent cumulative gains or extreme single-day gains, especially on heavy volume, underperform over the next day, so short-horizon reversal and lottery-type (MAX) signals add predictive power beyond the current library.
  - REV5 = -(ts_sum(returns, 5))  [ok]; single-factor Rank IC train +0.0521, valid +0.0519; max corr -0.47 with CORD5
  - MAXRET20 = -(ts_max(returns, 20))  [ok]; single-factor Rank IC train +0.0102, valid +0.0343; max corr -0.43 with KLEN
  - VREV5 = -(ts_sum(((returns * volume) / (ts_mean(volume, 20) + 1e-12)), 5))  [ok]; single-factor Rank IC train +0.0438, valid +0.0515; max corr +0.93 with REV5
  library + new factors: IC 0.0478, ICIR 0.357, Rank IC 0.0466, ARR +17.82%, IR 1.41, MDD -11.69% -> ACCEPTED into the library

Round 2: In the retail-dominated A-share market, stocks attracting abnormally high trading activity and high recent volatility are overpriced by speculative demand and underperform the next day, so abnormal-turnover and low-volatility signals add predictive power beyond reversal and the existing price-volume factors.
  - ABVOL5 = -(log(((ts_mean(volume, 5) + 1) / (ts_mean(volume, 60) + 1))))  [ok]; single-factor Rank IC train +0.0152, valid +0.0299; max corr -0.30 with STD5
  - LOWVOL20 = -(ts_std(returns, 20))  [ok]; single-factor Rank IC train +0.0067, valid +0.0284; max corr +0.78 with MAXRET20
  - DVOLZ20 = -(ts_zscore(log((dollar_volume + 1)), 20))  [ok]; single-factor Rank IC train +0.0230, valid +0.0261; max corr +0.45 with ABVOL5
  library + new factors: IC 0.0507, ICIR 0.368, Rank IC 0.0501, ARR +19.64%, IR 1.56, MDD -13.93% -> ACCEPTED into the library

Round 3: In the A-share market, retail-driven buying pressure shows up in overnight gaps and in prices that close near the intraday high, and these moves partly reverse the next day, so overnight-return and intraday path-shape signals add predictive power beyond close-to-close reversal.
  - OVNREV20 = -(ts_mean(log((open / delay(close, 1))), 20))  [ok]; single-factor Rank IC train +0.0045, valid +0.0021; max corr -0.18 with LOWVOL20
  - CLV5 = -(ts_mean(((((2 * close) - high) - low) / ((high - low) + 1e-12)), 5))  [ok]; single-factor Rank IC train +0.0406, valid +0.0328; max corr +0.52 with REV5
  - KUP5 = ts_mean(((high - max(open, close)) / open), 5)  [ok]; single-factor Rank IC train -0.0145, valid -0.0397; max corr +0.46 with KLEN
  library + new factors: IC 0.0521, ICIR 0.372, Rank IC 0.0495, ARR +17.26%, IR 1.27, MDD -15.03% -> not accepted

Round 4: Within the CSI 300, less liquid and smaller-trading stocks earn a liquidity premium over the next day, so price-impact illiquidity and the level of average dollar volume add predictive power beyond the existing reversal, volatility and abnormal-activity factors.
  - AMIHUD20 = log((ts_mean((abs(returns) / (dollar_volume + 1)), 20) + 1e-12))  [ok]; single-factor Rank IC train +0.0063, valid +0.0247; max corr +0.13 with ROC60
  - LOWDV60 = -(log((ts_mean(dollar_volume, 60) + 1)))  [ok]; single-factor Rank IC train +0.0078, valid +0.0290; max corr +0.90 with AMIHUD20
  library + new factors: IC 0.0508, ICIR 0.364, Rank IC 0.0505, ARR +16.78%, IR 1.27, MDD -13.17% -> not accepted

Round 5: In the A-share market, investors overpay for lottery-like stocks with positively skewed recent returns, so return skewness predicts lower next-day returns. Separately, 12-month price trend that skips the most recent month carries slow information that short-horizon reversal and activity factors do not capture.
  - NSKEW20 = -(ts_skew(returns, 20))  [ok]; single-factor Rank IC train +0.0031, valid +0.0031; max corr +0.44 with MAXRET20
  - MOM250_20 = log((delay(close, 20) / delay(close, 250)))  [ok]; single-factor Rank IC train +0.0063, valid -0.0158; max corr -0.27 with ROC60
  library + new factors: IC 0.0518, ICIR 0.381, Rank IC 0.0504, ARR +18.21%, IR 1.49, MDD -10.34% -> not accepted

Round 6: Stocks whose trading volume is erratic, with bursts of speculative trading, are overpriced by retail attention and underperform the next day. Volume instability, and how tightly volume spikes go with large absolute price moves, adds predictive power beyond the level of abnormal activity.
  - LVSTD20 = -(ts_std(log((volume + 1)), 20))  [ok]; single-factor Rank IC train +0.0126, valid +0.0299; max corr -0.32 with CORR20
  - AVCORR20 = -(ts_corr(abs(returns), log((volume + 1)), 20))  [ok]; single-factor Rank IC train +0.0014, valid +0.0131; max corr +0.22 with MAXRET20
  library + new factors: IC 0.0502, ICIR 0.373, Rank IC 0.0496, ARR +15.86%, IR 1.25, MDD -12.81% -> not accepted

Round 7: In the retail-dominated A-share market, stocks whose daily returns move weakly with the market are driven by idiosyncratic, speculative trading and underperform the next day, while stocks that move closely with the market are priced more by systematic, institutional flows. So the rolling correlation of a stock's return with the cross-sectional mean return adds predictive power beyond reversal, volatility and activity.
  - MKTCORR20 = ts_corr(returns, (returns - demean(returns)), 20)  [ok]; single-factor Rank IC train +0.0290, valid +0.0533; max corr +0.28 with ROC60
  - MKTCORR60 = ts_corr(returns, (returns - demean(returns)), 60)  [ok]; single-factor Rank IC train +0.0194, valid +0.0334; max corr +0.71 with MKTCORR20
  library + new factors: IC 0.0538, ICIR 0.401, Rank IC 0.0573, ARR +18.64%, IR 1.48, MDD -10.83% -> not accepted

== Previous round (round 7) in detail ==
Hypothesis: In the retail-dominated A-share market, stocks whose daily returns move weakly with the market are driven by idiosyncratic, speculative trading and underperform the next day, while stocks that move closely with the market are priced more by systematic, institutional flows. So the rolling correlation of a stock's return with the cross-sectional mean return adds predictive power beyond reversal, volatility and activity.
Reason: Price synchronicity is a documented characteristic of Chinese stocks, and low co-movement there is linked to firm-specific speculation and noise rather than information. The expression returns - demean(returns) gives the equal-weighted market return each day, so ts_corr with it measures co-movement without needing an index series. A correlation is scale-free and is not a level of volatility, volume or past return, so it should overlap little with REV5, LOWVOL20, ABVOL5 and the CORR/CORD price-volume correlations, and could change the top-50 selection rather than restate existing signals.
Best before it: IC 0.0507, ICIR 0.368, Rank IC 0.0501, ARR +19.64%, IR 1.56, MDD -13.93%
Result: IC 0.0538, ICIR 0.401, Rank IC 0.0573, ARR +18.64%, IR 1.48, MDD -10.83%
Decision: not accepted

== This is round 8 ==
Your task this round:
1. If there is a previous round, write feedback on it: what the numbers show, whether they support the
   hypothesis, and what follows.
2. Update your research notes: at most 8 short, concrete statements you believe are supported by the
   evidence so far (what works, what does not, what to try). They are shown to you again next round; you
   may keep, edit, merge or delete notes. Do not record things you have not seen evidence for.
3. Propose ONE hypothesis and 1-3 factors that test it. Prefer simple, economically motivated factors
   first; increase complexity only when the evidence suggests it. Do not re-propose factors that are already
   in the library or were already rejected, and switch direction after repeated failures.

Write every factor as one expression in the factor expression language above. Give each a short UPPER_CASE name.

Reply with a single JSON object and nothing else:
{
  "feedback": "feedback on the previous round (empty string in round 1)",
  "notes": ["note 1", "note 2"],
  "hypothesis": "one or two sentences",
  "reason": "why you expect this to work, two or three sentences",
  "factors": [{"name": "NAME", "description": "what it measures", "expression": "..."}]
}
