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
- Accepted progression: Alpha20 IC 0.0401 / ARR +14.87%; round 1 (REV5, MAXRET20, VREV5) IC 0.0478 / ARR +17.82%; round 2 (ABVOL5, LOWVOL20, DVOLZ20) IC 0.0507 / ARR +19.64%, IR 1.56, MDD -13.93% (current best). Rounds 3-18 were all rejected.
- Reversal is saturated at every horizon tried (VREV5, CLV5, INTRAREV10, VSREV5, REV1, MABIAS20, REV20_5): these raise IC at most but cut ARR to +13-18.5%. Do not propose signed reversal variants.
- Volatility, dispersion and risk are saturated: IVOL20, RANKSTD20 and LOWBETA60 all cut ARR; each correlates 0.55-0.76 with LOWVOL20.
- Factors with train |Rank IC| below about 0.013 hurt ARR, even when added alone (RNGEXP5_60, AUTOCORR60, REV20_5, LOWBETA60, XEFF20). A validation-only IC is not enough.
- Activity/attention and liquidity/size families are saturated or harmful: LVSTD20, AVCORR20, UPVOLSH20, RNGEXP5_60, AMIHUD20, LOWDV60 all cut ARR.
- Dead ends (near-zero or wrong-sign IC): overnight-gap reversal, return skewness, 12-1 month momentum, abs-return/volume correlation, return autocorrelation, market beta, unsigned excess-return path efficiency (XEFF20). Upper shadow (KUP5) has negative IC.
- Market co-movement (MKTCORR20, train Rank IC +0.029), price anchors (RNGPOS60, HIGH252) and rank volume/intraday-return correlation (RVCORR6) improve MDD but miss the bar. RVCORR6 came closest (ARR +19.16%, but IC fell to 0.0486). Test one factor per round.
- Not yet tried: price delay, i.e. how a stock's return responds to the previous day's market return (slow information diffusion).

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

Round 8: A stock's position relative to its medium- and long-horizon price anchors (its 60-day range and its 252-day high) captures anchoring and under-reaction effects that 5-day reversal does not. These positions predict next-day returns beyond the current library.
  - RNGPOS60 = ((close - ts_min(low, 60)) / ((ts_max(high, 60) - ts_min(low, 60)) + 1e-12))  [ok]; single-factor Rank IC train -0.0197, valid -0.0444; max corr -0.74 with ROC60
  - HIGH252 = (close / (ts_max(high, 252) + 1e-12))  [ok]; single-factor Rank IC train -0.0039, valid -0.0275; max corr -0.58 with ROC60
  library + new factors: IC 0.0510, ICIR 0.387, Rank IC 0.0523, ARR +18.13%, IR 1.44, MDD -10.42% -> not accepted

Round 9: In the retail-dominated A-share market, buying pressure from retail traders concentrates in the trading session and on up days. Stocks whose recent gains came mostly intraday (open to close), and whose volume came mostly on up days, are temporarily overpriced and underperform the next day, beyond what close-to-close reversal captures.
  - INTRAREV10 = -(ts_mean(((close / open) - 1), 10))  [ok]; single-factor Rank IC train +0.0263, valid +0.0480; max corr +0.56 with REV5
  - UPVOLSH20 = -((ts_sum(where((returns > 0), volume, 0), 20) / (ts_sum(volume, 20) + 1e-12)))  [ok]; single-factor Rank IC train +0.0178, valid +0.0355; max corr +0.43 with INTRAREV10
  library + new factors: IC 0.0535, ICIR 0.396, Rank IC 0.0532, ARR +18.48%, IR 1.48, MDD -11.48% -> not accepted

Round 10: A sudden expansion of a stock's intraday high-low range relative to its own longer-run range signals a burst of speculative attention and price uncertainty, after which the stock underperforms the next day, beyond what close-to-close reversal and volume-based activity measures capture.
  - RNGEXP5_60 = -(log(((ts_mean(((high - low) / close), 5) + 1e-06) / (ts_mean(((high - low) / close), 60) + 1e-06))))  [ok]; single-factor Rank IC train +0.0003, valid +0.0182; max corr +0.62 with ABVOL5
  library + new factors: IC 0.0502, ICIR 0.373, Rank IC 0.0484, ARR +15.38%, IR 1.19, MDD -13.40% -> not accepted

Round 11: Stocks whose daily returns have recently been negatively autocorrelated are in a noisy, overreaction-driven trading regime in which the latest move tends to reverse. Stocks with positive autocorrelation trend instead. So the rolling first-order autocorrelation of daily returns tells the model when short-horizon reversal is strong, which adds predictive power beyond reversal itself.
  - AUTOCORR60 = ts_corr(returns, delay(returns, 1), 60)  [ok]; single-factor Rank IC train +0.0010, valid +0.0033; max corr -0.19 with LOWVOL20
  library + new factors: IC 0.0496, ICIR 0.367, Rank IC 0.0490, ARR +13.69%, IR 1.06, MDD -12.69% -> not accepted

Round 12: Short-horizon reversal is driven by overreaction measured relative to a stock's normal volatility. A 5-day move that is large compared with the stock's own recent return volatility reverses more reliably than the same raw move in a volatile stock. So volatility-scaled reversal, together with the most recent one-day reversal, adds predictive power beyond raw REV5.
  - VSREV5 = -((ts_sum(returns, 5) / (ts_std(returns, 20) + 0.0001)))  [ok]; single-factor Rank IC train +0.0433, valid +0.0472; max corr +0.94 with REV5
  - REV1 = -(returns)  [ok]; single-factor Rank IC train +0.0357, valid +0.0232; max corr -0.77 with RESI5
  library + new factors: IC 0.0560, ICIR 0.415, Rank IC 0.0537, ARR +16.23%, IR 1.26, MDD -12.32% -> not accepted

Round 13: A-share stocks also reverse at the one-month horizon. The cumulative 20-day return, excluding the most recent week, captures a slower overreaction that 5-day reversal and 60-day ROC miss, and it matches the low turnover of the top-50 portfolio.
  - REV20_5 = -(log((delay(close, 5) / delay(close, 20))))  [ok]; single-factor Rank IC train +0.0004, valid +0.0299; max corr +0.42 with ROC60
  - MABIAS20 = -(((close / (ts_mean(close, 20) + 1e-12)) - 1))  [ok]; single-factor Rank IC train +0.0350, valid +0.0559; max corr +0.69 with REV5
  library + new factors: IC 0.0513, ICIR 0.381, Rank IC 0.0498, ARR +12.93%, IR 1.07, MDD -12.57% -> not accepted

Round 14: In the retail-dominated A-share market, stocks with high idiosyncratic volatility (return variation not shared with the market on the same day) attract lottery-seeking demand and are overpriced, so low idiosyncratic volatility predicts higher next-day returns beyond total volatility and reversal.
  - IVOL20 = -(ts_std(demean(returns), 20))  [ok]; single-factor Rank IC train +0.0224, valid +0.0559; max corr +0.76 with LOWVOL20
  library + new factors: IC 0.0537, ICIR 0.393, Rank IC 0.0552, ARR +18.95%, IR 1.54, MDD -12.04% -> not accepted

Round 15: Stocks whose daily cross-sectional return rank swings widely, jumping between the top and bottom of the market each day, are dominated by speculative retail trading and are overpriced, so low variability of the daily return rank predicts higher next-day returns.
  - RANKSTD20 = -(ts_std(rank(returns), 20))  [ok]; single-factor Rank IC train +0.0193, valid +0.0454; max corr +0.66 with LOWVOL20
  library + new factors: IC 0.0536, ICIR 0.393, Rank IC 0.0572, ARR +18.13%, IR 1.36, MDD -14.09% -> not accepted

Round 16: In the A-share market, retail investors who cannot use leverage bid up high-beta stocks to get market exposure, so stocks with low market beta earn higher risk-adjusted next-day returns. This low-beta effect adds predictive power beyond total volatility and correlation with the market.
  - LOWBETA60 = -((ts_cov(returns, (returns - demean(returns)), 60) / ((ts_std((returns - demean(returns)), 60) * ts_std((returns - demean(returns)), 60)) + 1e-08)))  [ok]; single-factor Rank IC train -0.0031, valid -0.0047; max corr +0.55 with LOWVOL20
  library + new factors: IC 0.0525, ICIR 0.361, Rank IC 0.0518, ARR +18.21%, IR 1.29, MDD -14.70% -> not accepted

Round 17: When a stock's daily volume changes move together with its intraday (open-to-close) return relative to other stocks, retail trading is chasing intraday moves, and the stock underperforms the next day. So the negative rolling correlation between the cross-sectional rank of volume change and the cross-sectional rank of intraday return predicts next-day returns.
  - RVCORR6 = -(ts_corr(rank(delta(log((volume + 1)), 1)), rank(((close - open) / open)), 6))  [ok]; single-factor Rank IC train +0.0248, valid +0.0201; max corr -0.50 with CORD5
  library + new factors: IC 0.0486, ICIR 0.362, Rank IC 0.0473, ARR +19.16%, IR 1.54, MDD -11.11% -> not accepted

Round 18: Stocks whose market-relative price path over the last month is choppy, with large gross excess moves but little net drift, are dominated by noise trading. Stocks whose excess moves add up efficiently in one direction carry informed flow. So the unsigned path efficiency of excess returns predicts next-day returns beyond signed reversal and volatility.
  - XEFF20 = (abs(ts_sum(demean(returns), 20)) / (ts_sum(abs(demean(returns)), 20) + 0.0001))  [ok]; single-factor Rank IC train -0.0032, valid -0.0125; max corr +0.23 with RSQR20
  library + new factors: IC 0.0479, ICIR 0.358, Rank IC 0.0472, ARR +17.58%, IR 1.35, MDD -12.01% -> not accepted

Round 19: Stocks whose returns follow the previous day's market return absorb market-wide information slowly. This price delay is a separate dimension from same-day market co-movement, so the rolling correlation of a stock's return with the lagged market return predicts next-day returns beyond the current library.
  - MKTLAG60 = ts_corr(returns, delay((returns - demean(returns)), 1), 60)  [ok]; single-factor Rank IC train -0.0028, valid -0.0003; max corr -0.18 with LOWVOL20
  library + new factors: IC 0.0506, ICIR 0.365, Rank IC 0.0495, ARR +16.12%, IR 1.26, MDD -13.06% -> not accepted

== Previous round (round 19) in detail ==
Hypothesis: Stocks whose returns follow the previous day's market return absorb market-wide information slowly. This price delay is a separate dimension from same-day market co-movement, so the rolling correlation of a stock's return with the lagged market return predicts next-day returns beyond the current library.
Reason: Same-day market correlation (MKTCORR20) had the strongest train IC of any rejected factor, which suggests that how a stock relates to the market carries information. The lead-lag response (the Hou-Moskowitz price delay) is a different, slow-moving property. Delayed stocks are less efficiently priced, and they let the trees condition reversal on how fast information reaches the stock. It is unsigned with respect to the stock's own past returns, so it should correlate weakly with REV5, LOWVOL20 and the volume factors, and a 60-day window keeps it stable for a low-turnover top-50 portfolio.
Best before it: IC 0.0507, ICIR 0.368, Rank IC 0.0501, ARR +19.64%, IR 1.56, MDD -13.93%
Result: IC 0.0506, ICIR 0.365, Rank IC 0.0495, ARR +16.12%, IR 1.26, MDD -13.06%
Decision: not accepted

== This is round 20 ==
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
