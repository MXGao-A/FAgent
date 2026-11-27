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
reference future data. Windows and constants must be literals.

== Current factor library (25 factors) ==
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
  REV5 = -(pct_change(close, 5))   (round 1)
  VRATIO20 = log(((ts_mean(volume, 5) + 1) / (ts_mean(volume, 20) + 1)))   (round 1)
  VWREV5 = -(ts_sum(((returns * volume) / (ts_mean(volume, 20) + 1)), 5))   (round 1)
  MAX20 = -(ts_max(returns, 20))   (round 2)
  IVOL20 = -(ts_std(demean(returns), 20))   (round 2)

Best validation result so far: IC 0.0505, ICIR 0.373, Rank IC 0.0518, ARR +20.95%, IR 1.73, MDD -12.09%
Starting point (Alpha20 library): IC 0.0407, ICIR 0.328, Rank IC 0.0393, ARR +12.15%, IR 0.98, MDD -13.27%

== Your research notes from the previous round ==
- Baseline Alpha20 library: validation IC 0.0407, Rank IC 0.0393, ARR +12.15%, IR 0.98, MDD -13.27%.
- Short-term reversal works: REV5 = -pct_change(close,5) has single-factor Rank IC about +0.053 in both train and validation.
- Volume-weighted reversal (VWREV5) is also strong (valid Rank IC +0.051) but correlated 0.83 with REV5.
- Abnormal volume (VRATIO20, 5d/20d mean volume) has a weak but stable negative Rank IC (about -0.012); high recent volume predicts lower returns.
- Adding REV5, VRATIO20 and VWREV5 together raised validation IC to 0.0466 and ARR to +17.90% (IR 1.38, MDD -12.00%); this is the current best.
- The library still lacks return-volatility, extreme-return (lottery), and overnight-vs-intraday return factors; these are candidate directions.

== Experiment history (oldest first) ==
Round 1: In CSI 300 stocks, short-term returns reverse, and the reversal is stronger when the move came on unusually high volume. Stocks with high recent volume relative to their own history also tend to underperform the next day.
  - REV5 = -(pct_change(close, 5))  [ok]; single-factor Rank IC train +0.0526, valid +0.0523; max corr -0.47 with CORD5
  - VRATIO20 = log(((ts_mean(volume, 5) + 1) / (ts_mean(volume, 20) + 1)))  [ok]; single-factor Rank IC train -0.0121, valid -0.0126; max corr -0.26 with REV5
  - VWREV5 = -(ts_sum(((returns * volume) / (ts_mean(volume, 20) + 1)), 5))  [ok]; single-factor Rank IC train +0.0439, valid +0.0507; max corr +0.83 with REV5
  library + new factors: IC 0.0466, ICIR 0.348, Rank IC 0.0446, ARR +17.90%, IR 1.38, MDD -12.00% -> ACCEPTED into the library

Round 2: CSI 300 stocks with lottery-like features, meaning a large recent maximum daily return and high idiosyncratic return volatility, underperform over the next day.
  - MAX20 = -(ts_max(returns, 20))  [ok]; single-factor Rank IC train +0.0100, valid +0.0335; max corr -0.40 with KLEN
  - IVOL20 = -(ts_std(demean(returns), 20))  [ok]; single-factor Rank IC train +0.0214, valid +0.0552; max corr +0.67 with MAX20
  library + new factors: IC 0.0505, ICIR 0.373, Rank IC 0.0518, ARR +20.95%, IR 1.73, MDD -12.09% -> ACCEPTED into the library

== Previous round (round 2) in detail ==
Hypothesis: CSI 300 stocks with lottery-like features, meaning a large recent maximum daily return and high idiosyncratic return volatility, underperform over the next day.
Reason: Retail-dominated A-share investors prefer stocks with lottery-like payoffs and overpay for them, so these stocks earn lower subsequent returns. The MAX and idiosyncratic-volatility anomalies are well documented in Chinese equities. The current library measures volatility of price levels (STD5) and intraday range (KLEN), but not the volatility or extremes of daily returns.
Best before it: IC 0.0466, ICIR 0.348, Rank IC 0.0446, ARR +17.90%, IR 1.38, MDD -12.00%
Result: IC 0.0505, ICIR 0.373, Rank IC 0.0518, ARR +20.95%, IR 1.73, MDD -12.09%
Decision: accepted

== This is round 3 ==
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
