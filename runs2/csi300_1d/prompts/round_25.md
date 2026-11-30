You are a quantitative researcher. A LightGBM model already predicts China A-share returns from the 158
standard Alpha158 price-volume features (momentum, reversal, volatility, volume ratios, price position and
price-volume correlations over 5-60 days) plus the factors listed below. Your job is to find what the model is
MISSING: information that explains the returns it gets wrong.

Setting (fixed):
- Universe: CSI 300 members on each day (point-in-time), daily bars.
- Target: return from the close of day t+1 to the close of day t+2, from data known at the close of day t. The model ranks stocks every day; a long-only portfolio
  holds the top 50.
- Data used for the search: 2016-2019, called Y1..Y4. Later periods exist and are never shown to you or used to make
  any decision of the search.
- The unexplained return: for each year, the model is trained on the other three years and predicts that year; on
  each day, the part of the ranked return that its prediction does not explain is the unexplained return.
- A formula is ACCEPTED if its daily rank correlates with the unexplained return with the same sign in Y1, Y2, Y3 and
  Y4 and with mean magnitude >= 0.005 ("residual IC"), it has at most 40 nodes, depth 8, look-back
  <= 252 days, and its rank correlation with every factor accepted so far is < 0.7. Accepted formulas are taken
  strongest first, and each one is removed from the unexplained return before the next is tested; after the round
  the model is retrained with them, so the unexplained return of the next round is new.
- An accepted formula may afterwards be tuned (windows, smoothing operator, close/vwap, volume/traded value) if that
  clearly raises its residual IC; the hypothesis stays yours.

== Factors accepted so far (in the model besides Alpha158) ==
  S2_01_01 = (ts_corr(returns, mkt_ret, 20) - ts_corr(returns, mkt_ret, 120))
      round 1, residual IC at acceptance (Y1..Y4) +0.0310 +0.0007 +0.0059 +0.0166
      mechanism: Stocks whose returns are mostly idiosyncratic are driven by retail noise and attention, while stocks that move with the market are priced by institutions. Downside co-movement in particular signals institutional ownership that the price-volume features do not capture.
  S2_01_02 = delay(ts_sum((returns - mkt_ret), 120), 20)
      round 1, residual IC at acceptance (Y1..Y4) +0.0017 +0.0308 +0.0241 +0.0098
      mechanism: Information that arrives gradually, as many small moves rather than a few jumps, receives limited attention from investors, so prices underreact and drift. The model sees raw momentum but not how continuously it was earned, nor its market-relative part.
  S2_01_03 = -(ts_sum(suspended, 250))
      round 1, residual IC at acceptance (Y1..Y4) +0.0178 +0.0089 +0.0199 +0.0121
      mechanism: Recently listed stocks and stocks resuming after long suspensions carry information and valuation uncertainty, which draws speculative retail demand and leaves them overpriced. As the stock matures and uncertainty resolves, prices drift down relative to established names.
  S2_01_04 = -(ts_mean(log((close / vwap)), 5))
      round 1, residual IC at acceptance (Y1..Y4) +0.0204 +0.0167 +0.0111 +0.0019
      mechanism: Closing above the day's VWAP reflects late-session buying by momentum and retail traders, which creates temporary price pressure. Closing below VWAP reflects late selling that reverts once the pressure stops.
  S2_01_05 = rank(log(age))
      round 1, residual IC at acceptance (Y1..Y4) +0.0142 +0.0143 +0.0075 +0.0016
      mechanism: Recently listed stocks and stocks resuming after long suspensions carry information and valuation uncertainty, which draws speculative retail demand and leaves them overpriced. As the stock matures and uncertainty resolves, prices drift down relative to established names.
  S2_01_06 = -(ts_corr(((open / delay(close, 1)) - 1), ((close / open) - 1), 20))
      round 1, residual IC at acceptance (Y1..Y4) -0.0161 -0.0072 -0.0107 -0.0097
      mechanism: Institutions trade on news overnight and at the open, while retail trading dominates the session and pushes intraday prices in the direction of the crowd. A stock whose overnight returns are positive and intraday returns negative is being accumulated by informed investors while retail sells.
  S2_01_07 = (-(ts_sum(limit_up, 250)) * ts_mean(mkt_breadth, 15))
      round 1, residual IC at acceptance (Y1..Y4) +0.0190 +0.0197 +0.0188 +0.0082
      mechanism: Hitting the price limit attracts retail attention, and limit-chasing traders overbid on the following days, especially in hot markets. Without that crowd the price reverts, and the overshoot grows with abnormal turnover.
  S2_01_08 = (rank((ts_max(high, 250) / close)) * rank(ts_corr(returns, mkt_ret, 60)))
      round 1, residual IC at acceptance (Y1..Y4) +0.0003 +0.0001 +0.0050 +0.0152
      mechanism: Institutionally held, market-sensitive stocks that sell off with broad deleveraging trade far below their annual high for non-fundamental reasons, and they recover as forced selling ends. Retail anchoring to the high makes the gap persist rather than close quickly.
  S2_02_09 = ((0.5 - rank(ts_median(log((high / low)), 40))) * ts_sum(mkt_ret, 20))
      round 2, residual IC at acceptance (Y1..Y4) +0.0348 +0.0231 +0.0154 +0.0181
      mechanism: Retail risk appetite rises after market gains, so retail demand for volatile, wide-range stocks overprices them in up-markets. After market declines, retail investors leave and volatile stocks are sold below value by de-risking investors, so they rebound. The sign of the volatility effect therefore depends on the market state, and an unconditional model averages it away.
  S2_02_10 = ((0.5 - rank(ts_std(returns, 20))) * sign(ts_sum(mkt_ret, 60)))
      round 2, residual IC at acceptance (Y1..Y4) +0.0065 +0.0021 +0.0095 +0.0063
      mechanism: Retail risk appetite rises after market gains, so retail demand for volatile, wide-range stocks overprices them in up-markets. After market declines, retail investors leave and volatile stocks are sold below value by de-risking investors, so they rebound. The sign of the volatility effect therefore depends on the market state, and an unconditional model averages it away.
  S2_02_11 = -(ts_std(log(dollar_volume), 40))
      round 2, residual IC at acceptance (Y1..Y4) +0.0141 +0.0221 +0.0066 +0.0251
      mechanism: Stocks whose trading activity swings erratically are dominated by episodic retail attention bursts. During the bursts retail traders overprice them, and the uncertain liquidity scares off institutions, so the bursty names underperform. Steady turnover marks institutional ownership.
  S2_03_12 = ((rank(ts_mean((abs(returns) / dollar_volume), 60)) - 0.5) * (0.5 - ts_mean(mkt_breadth, 10)))
      round 3, residual IC at acceptance (Y1..Y4) -0.0032 -0.0265 -0.0144 -0.0190
      mechanism: When a stock's liquidity suddenly dries up, holders who need to trade must accept price concessions, and the stock is temporarily depressed. Illiquid names are also sold first in market stress (flight to liquidity) and recover when stress eases. The model sees turnover levels but not price impact per unit traded relative to the stock's own history, or how it interacts with the market state.
  S2_03_13 = -((ts_sum((((high / delay(vwap, 1)) > 1.095) * (1 - limit_up)), 180) * ts_mean(mkt_breadth, 3)))
      round 3, residual IC at acceptance (Y1..Y4) +0.0151 +0.0095 +0.0227 +0.0065
      mechanism: A stock that trades up to its limit intraday but fails to close there (a 'broken' limit) shows that limit-chasing retail demand was met by large holders selling into it. The chasers who bought near the limit are left with losses, and the overhang of informed supply keeps pushing the price down for days. Unlike a sealed limit-up, the failed attempt is a clear sign of distribution that the model's features do not see.
  S2_03_14 = ((rank(delay(ts_sum((returns - mkt_ret), 90), 20)) - 0.5) * -(ts_sum(mkt_ret, 15)))
      round 3, residual IC at acceptance (Y1..Y4) +0.0021 +0.0089 +0.0057 +0.0174
      mechanism: After market declines, institutions keep their high-conviction winners and dump weak names, so relative winners continue. After market rallies, retail money rotates into beaten-down junk, which produces momentum crashes. The sign of intermediate momentum therefore depends on the recent market state, and the unconditional model averages it away.
  S2_04_15 = (rank(ts_mean(abs((returns - mkt_ret)), 20)) - rank((ts_mean(dollar_volume, 20) / ts_mean(volume, 250))))
      round 4, residual IC at acceptance (Y1..Y4) -0.0180 -0.0125 -0.0132 -0.0182
      mechanism: When trading volume rises together with large price moves, the volume carries information and prices adjust efficiently. When turnover is high with no matching price movement, it reflects disagreement and speculative churning among retail traders, which goes with overpricing under short-sale constraints. The model sees volume and volatility levels but not how tightly they are linked.
  S2_04_16 = -(ts_corr(sign((returns - mkt_ret)), (volume / ts_median(dollar_volume, 30)), 40))
      round 4, residual IC at acceptance (Y1..Y4) +0.0099 +0.0176 +0.0147 +0.0084
      mechanism: Retail investors buy on up days and chase strength, so a large share of a stock's turnover on up days marks crowded retail buying that pushes the price above value. Heavy trading on down days instead marks institutions absorbing retail selling. The model sees volume levels and price changes separately, not how volume splits between up and down days.
  S2_04_17 = -(ema(((vwap - low) / max((high - low), (0.001 * vwap))), 20))
      round 4, residual IC at acceptance (Y1..Y4) -0.0078 -0.0135 -0.0246 -0.0071
      mechanism: Where in the day's range the volume trades shows who is in control: volume concentrated near the high means buyers paid up chasing the move, typically retail, and that demand is exhausted. Volume concentrated near the low means patient buyers accumulated on dips. This is the location of the volume-weighted price inside the range, not the close versus VWAP.
  S2_04_18 = ((rank(ts_corr(returns, index_ret, 10)) - 0.5) * (ema(abs((mkt_breadth - 0.5)), 15) - 0.2))
      round 4, residual IC at acceptance (Y1..Y4) +0.0150 +0.0065 +0.0145 +0.0198
      mechanism: On herding days, when nearly all stocks move together, retail flows buy or dump stocks indiscriminately. Idiosyncratic retail names are hit hardest, and institutionally priced, market-linked names are pulled away from value less and recover first. As herding fades, the gap closes in favour of market-linked stocks, so the reward to market correlation depends on how one-sided recent breadth has been.
  S2_05_19 = -(ts_corr((dollar_volume / ema(dollar_volume, 15)), mkt_breadth, 60))
      round 5, residual IC at acceptance (Y1..Y4) -0.0178 -0.0210 -0.0091 -0.0269
      mechanism: Retail investors trade much more in rallies than in declines, so stocks whose turnover rises with the market are retail-attention names that get overbid in up-markets. Stocks whose turnover rises when the market falls have institutional holders and liquidity providers who absorb selling. The model sees volume levels, not how a stock's activity co-moves with the market.
  S2_05_20 = -((ts_median(limit_up, 60) * (1 - rank(ts_sum((returns - mkt_ret), 15)))))
      round 5, residual IC at acceptance (Y1..Y4) +0.0254 +0.0201 +0.0397 +0.0971
      mechanism: After a limit-up episode the chasers who bought near the top are trapped; once the price has given back part of the move they sell on every rebound to break even, and the informed holders who distributed into the spike do not return. A stock with past limit-ups that has already fallen is therefore not cheap but carries a supply overhang. The model sees recent returns and accepted limit counts, not the combination of a past spike with a giveback.
  S2_05_21 = (ts_sum(((vwap >= ts_max(close, 15)) * (dollar_volume > (2 * ts_mean(dollar_volume, 60)))), 60) - ts_sum(((close >= ts_max(close, 20)) * (dollar_volume < ts_mean(dollar_volume, 30))), 90))
      round 5, residual IC at acceptance (Y1..Y4) -0.0052 -0.0178 -0.0100 -0.0087
      mechanism: A stock that keeps making new highs on below-average turnover is being pushed up by a thin stream of retail buyers without new informed demand, and the move reverses once they stop. New highs on heavy turnover reflect information arriving and broad participation, and they persist. The model sees momentum and volume ratios separately, not the volume behind breakouts.
  S2_07_22 = ts_sum(where((volume < decay_linear(volume, 20)), (returns - mkt_ret), 0), 90)
      round 7, residual IC at acceptance (Y1..Y4) +0.0082 +0.0398 +0.0244 +0.0084
      mechanism: Relative gains made on heavy-turnover days come from retail attention bursts and speculative flows, which overshoot and later reverse. Gains made on quiet days come from gradual informed buying that the market underreacts to. Splitting medium-term relative returns by the turnover regime of the day separates momentum that continues from momentum that reverts.
  S2_07_23 = (decay_linear(abs(log((open / delay(vwap, 1)))), 20) / decay_linear(abs(log((close / open))), 10))
      round 7, residual IC at acceptance (Y1..Y4) -0.0084 -0.0161 -0.0178 -0.0010
      mechanism: News and institutional orders arrive mostly outside trading hours and are priced at the open, while variance during the session comes from retail day-trading and noise. A stock whose price variation comes mainly overnight is priced on information and watched by institutions. A stock whose variance is mostly intraday churn is a retail trading vehicle that tends to be overpriced.
  S2_07_24 = ((rank(ts_sum((returns - mkt_ret), 10)) - 0.5) * (rank(log((ts_max(high, 250) / vwap))) - 0.5))
      round 7, residual IC at acceptance (Y1..Y4) +0.0112 +0.0191 +0.0019 +0.0082
      mechanism: A short-term winner close to its annual high draws breakout-chasing retail buyers who anchor on the high, so it ends up overpriced. A short-term winner still far below its high is recovering from forced or panic selling, and holders who are underwater cap the speculative demand, so its rebound continues. Recent strength therefore means different things depending on where the stock sits in its annual range.
  S2_08_25 = (((0.5 - rank(ts_median(log((high / low)), 40))) * (1 - rank(ts_sum((returns - mkt_ret), 20)))) * max(ts_sum(mkt_ret, 15), 0))
      round 8, residual IC at acceptance (Y1..Y4) +0.0286 +0.0046 +0.0409 +0.0101
      mechanism: When the market has been rising, retail bottom-fishers rotate into beaten-down, volatile names because they look cheap and offer a lottery-like rebound. Their buying overprices exactly the volatile losers, and the excess fades once the rally cools. Accepted factors condition volatility on the market state or on the stock's own momentum, but not on both together.
  S2_09_26 = (((delay((returns - mkt_ret), 3) + delay((returns - mkt_ret), 3)) + delay((returns - mkt_ret), 13)) + delay((returns - mkt_ret), 120))
      round 9, residual IC at acceptance (Y1..Y4) -0.0310 -0.0197 -0.0151 -0.0205
      mechanism: Some flows recur on fixed weekly and monthly cycles: retail trading habits on particular weekdays, weekly margin settlement, monthly fund subscriptions and payroll inflows, and month-end window dressing. Stocks that drew these flows tend to draw them again at the same lag, so a stock's past relative return at multiples of a week or month predicts its return on the target day. Price-volume features over continuous windows average this periodicity away.
  S2_10_27 = (rank(log((decay_linear((abs(returns) / dollar_volume), 5) / ema((abs(returns) / dollar_volume), 120)))) * (1 - rank(ts_sum((returns - mkt_ret), 10))))
      round 10, residual IC at acceptance (Y1..Y4) +0.0261 +0.0149 +0.0107 +0.0093
      mechanism: When price impact per unit traded jumps above a stock's own norm, liquidity providers have withdrawn and any holder who needs to sell pushes the price below value. The concession is temporary and the price recovers when liquidity returns, especially after the stock has just fallen or when the market is under stress.
  S2_11_28 = ts_corr(log((dollar_volume / ema(volume, 10))), delay(log((volume / ema(dollar_volume, 20))), 1), 40)
      round 11, residual IC at acceptance (Y1..Y4) -0.0118 -0.0108 -0.0025 -0.0193
      mechanism: Institutions split large orders over many days, so their trading leaves persistent abnormal turnover and persistent order flow in one direction. Retail attention gives isolated spikes that do not carry over. Persistent directional flow means an informed buyer or seller is still working an order, so the price keeps adjusting in that direction, and the model's volume-level features do not see this persistence.
  S2_11_29 = ((delay((returns - mkt_ret), 60) + delay((returns - mkt_ret), 20)) + delay((returns - mkt_ret), 60))
      round 11, residual IC at acceptance (Y1..Y4) -0.0175 -0.0068 -0.0020 -0.0066
      mechanism: Monthly flows such as fund subscriptions, wealth-product rollovers, payroll-driven retail inflows and month-end rebalancing or window dressing hit the same stocks about every 20 trading days. The price pressure they create at a given phase of the month recurs and then reverses. Continuous-window features average this monthly periodicity away.
  S2_12_30 = -((ts_sum(((returns - mkt_ret) > 0.05), 40) * max(ts_sum(mkt_ret, 3), 0)))
      round 12, residual IC at acceptance (Y1..Y4) +0.0234 +0.0114 +0.0300 +0.0220
      mechanism: Near-limit surges (big up days that need not seal the limit) put a stock on retail hot lists. When such a stock has since fallen and the market rallies, retail bottom-fishers rebuy it as a lottery ticket expecting a repeat surge, which overprices it until the rally cools. S2_05_20 uses sealed limit-up closes only, and neither it nor S2_08_25 uses unsealed big up days conditioned on the market.
  S2_12_31 = ((0.5 - rank(decay_linear(log((high / low)), 30))) * (ema(mkt_breadth, 10) - ts_mean(mkt_breadth, 250)))
      round 12, residual IC at acceptance (Y1..Y4) +0.0337 +0.0090 +0.0213 +0.0201
      mechanism: What drives retail risk appetite is a change in breadth sentiment, not its level. When breadth improves relative to its recent norm, new retail money enters and buys volatile names. When breadth deteriorates, they leave and volatile names are dumped below value. Accepted factors condition on the level of breadth or market return, not on the change in breadth relative to its longer-run baseline.
  S2_12_32 = -(((age > 225) * (age < 265)))
      round 12, residual IC at acceptance (Y1..Y4) +0.0053 +0.0095 +0.0068 +0.0061
      mechanism: A-share IPO lockups for pre-IPO holders expire after 12 months, and those for controlling shareholders after 36 months. Around these dates, newly unlocked holders sell and the market anticipates the supply, which depresses prices relative to what price-volume features show. The pressure is largest when the stock has risen a lot since listing, because unlocked holders then have large gains to realize.
  S2_13_33 = (ts_sum((limit_up * (low > (1.05 * delay(close, 1)))), 20) - ts_sum((limit_up * (low < delay(close, 1))), 20))
      round 13, residual IC at acceptance (Y1..Y4) +0.0070 +0.0057 +0.0037 +0.0131
      mechanism: A limit-up sealed with a narrow range and little turnover (a 'one-word' board, or a gap to near the limit) means holders refuse to sell into hard news, so the move continues once the limit releases. A limit-up reached after a wide, heavily traded session means retail chasers met large holders distributing, and it reverses. The quality of the seal separates informed repricing from retail overbidding.
  S2_13_34 = -(log((ts_mean(log((high / low)), 20) / ts_std(returns, 20))))
      round 13, residual IC at acceptance (Y1..Y4) +0.0115 +0.0023 +0.0096 +0.0066
      mechanism: Under T+1, day-traders who already hold a stock push its price up and down within the session and reverse their own trades before the close, so the range is wide while the net close-to-close move stays small. A high ratio of intraday range to close-to-close volatility marks a retail churning vehicle whose speculative demand overprices it. Stocks whose ranges are about as large as their net moves are priced by directional, informed trading.
  S2_14_35 = ((0.5 - rank(ema(log((high / low)), 30))) * ema((index_ret - mkt_ret), 20))
      round 14, residual IC at acceptance (Y1..Y4) -0.0285 -0.0109 -0.0085 -0.0077
      mechanism: When the cap-weighted benchmark beats the equal-weighted pool, institutional and index money is flowing into blue chips and retail speculative capital is losing, so volatile retail names keep lagging as the crowd unwinds. When small caps lead, retail risk appetite is rewarded and volatile names keep getting bid. The style regime is a different state from market direction or breadth, which accepted factors use.
  S2_15_36 = -(ts_corr(log((high / low)), (returns - mkt_ret), 40))
      round 15, residual IC at acceptance (Y1..Y4) +0.0195 +0.0060 +0.0032 +0.0072
      mechanism: Whether a stock's wide-range days are up days or down days shows who is trading. Wide ranges on up days are retail euphoria and chasing, which overprices the stock. Wide ranges on down days are capitulation that patient buyers absorb, which leaves the stock underpriced. The model sees range and return levels separately, not how they are linked.
  S2_15_37 = ((rank(ts_sum(log((open / delay(close, 1))), 10)) - rank(ts_sum(log((close / open)), 10))) * (ema(mkt_breadth, 250) - ts_mean(mkt_breadth, 10)))
      round 15, residual IC at acceptance (Y1..Y4) +0.0062 +0.0067 +0.0135 +0.0088
      mechanism: In falling markets retail traders dump during the session while informed holders buy at the open and overnight, so an overnight-up, intraday-down split signals accumulation more reliably than in rising markets, where overnight gaps are often retail chasing in the call auction. The informational value of the overnight-versus-intraday split depends on the market direction.
  S2_15_38 = ((ts_sum(suspended, 30) > 5) * (ts_sum(mkt_ret, 30) - ts_sum(returns, 60)))
      round 15, residual IC at acceptance (Y1..Y4) -0.0062 -0.0115 -0.0186 -0.0005
      mechanism: A stock that resumes trading after a suspension has to reprice for the market moves it missed, but daily price limits and cautious holders spread that repricing over several sessions, so the catch-up continues in the same direction. The model sees the first few post-resumption returns as ordinary short-term moves and expects them to revert.
  S2_16_39 = -(((rank(ts_sum((returns - mkt_ret), 15)) * rank(ts_median(log((high / low)), 3))) * max((ts_mean(mkt_breadth, 20) - 0.5), 0)))
      round 16, residual IC at acceptance (Y1..Y4) +0.0274 +0.0115 +0.0227 +0.0118
      mechanism: When a recent relative winner starts trading in much wider daily ranges than its own norm, day-traders and momentum chasers have taken over the move from the informed buyers who started it. That speculative phase overprices the stock, and it reverts once the chasers leave, while winners whose ranges stay normal keep an orderly trend. Accepted factors condition volatility on losers or on the market state, not on range expansion within winners.
  S2_16_40 = ts_corr((returns - mkt_ret), (index_ret - mkt_ret), 250)
      round 16, residual IC at acceptance (Y1..Y4) +0.0034 +0.0293 +0.0158 +0.0075
      mechanism: The cap-weighted benchmark is driven by index funds, insurers, northbound money and the national team, while the equal-weighted pool is driven by small-cap retail flows. A stock that moves with the benchmark more than with the equal-weighted pool belongs to the institutional clientele and gets support flows, especially in weak markets, while a stock tied to the equal-weighted pool shares retail sentiment swings. Correlation with the pool alone does not separate these two kinds of comovement.
  S2_17_41 = -(((rank(ts_max((returns - mkt_ret), 40)) - 0.5) * max((ts_median(mkt_breadth, 15) - ts_mean(mkt_breadth, 90)), 0)))
      round 17, residual IC at acceptance (Y1..Y4) +0.0339 +0.0059 +0.0247 +0.0158
      mechanism: Retail lottery demand for stocks with an extreme recent up day concentrates in names liquid enough for large retail flows to enter and exit, and it is strongest when breadth sentiment is improving and new retail money arrives. These stocks are overbid after the spike and drift down as attention fades. Accepted factors count limit-ups or >5% days, but do not condition the single extreme day on liquidity or breadth change.
  S2_17_42 = -(ema(abs(log((close / vwap))), 40))
      round 17, residual IC at acceptance (Y1..Y4) +0.0057 +0.0043 +0.0199 +0.0023
      mechanism: In stocks where the close often deviates sharply from the day's VWAP in either direction, the closing auction is thin and moved by small retail orders or deliberate marking of the close. These stocks are retail trading vehicles whose prices carry more noise and speculative premium. S2_01_04 uses the signed mean of close versus VWAP, not the size of the deviations.
  S2_18_43 = ((rank(delay(ts_sum((returns - mkt_ret), 120), 20)) - 0.5) * (rank(ts_corr(returns, mkt_ret, 5)) - 0.5))
      round 18, residual IC at acceptance (Y1..Y4) -0.0106 -0.0289 -0.0070 -0.0206
      mechanism: Intermediate momentum in institutionally priced, market-linked stocks reflects funds building positions slowly over months, so it continues. Momentum in idiosyncratic, retail-driven stocks comes from speculation and attention and reverses. The model sees momentum and co-movement separately, and accepted factors condition momentum on the market state but not on the stock's clientele.
  S2_18_44 = ts_corr(delay((returns - mkt_ret), 1), mkt_ret, 120)
      round 18, residual IC at acceptance (Y1..Y4) +0.0063 +0.0023 +0.0093 +0.0162
      mechanism: Price discovery for market-wide news starts in the stocks that informed institutions trade first: bellwethers whose relative moves today show up in the whole pool's return tomorrow. These leaders have an active institutional clientele that supplies support and order flow. Stocks that only follow the market with a lag are neglected names that retail investors trade. Accepted factors measure contemporaneous co-movement, not who leads.
  S2_18_45 = (((rank(log((ts_max(high, 250) / vwap))) - 0.5) * (rank(ts_mean(volume, 250)) - 0.5)) * max(-(ts_sum(mkt_ret, 20)), 0))
      round 18, residual IC at acceptance (Y1..Y4) +0.0015 +0.0112 +0.0017 +0.0270
      mechanism: Liquid stocks are the first ones funds sell to meet redemptions and drawdown limits, because selling them is cheap. A liquid stock far below its annual high was often sold for portfolio reasons rather than fundamentals, and it recovers as the forced selling ends. In illiquid stocks the same gap more often reflects real deterioration. The effect is largest after market declines, when this kind of liquidation is most common.
  S2_18_46 = -(ts_corr(log((dollar_volume / ema(dollar_volume, 20))), delay((returns - mkt_ret), 1), 60))
      round 18, residual IC at acceptance (Y1..Y4) +0.0090 +0.0119 +0.0022 +0.0055
      mechanism: Retail investors are feedback traders: their buying rises the day after a stock outperforms, because they find it on gainers lists. A stock whose turnover reliably jumps after relative up days, and fades after down days, has a retail feedback clientele that keeps pushing it above value. Stocks whose turnover rises after relative down days have contrarian or institutional holders who absorb the selling. Accepted factors link volume to same-day returns or to the market, not to the stock's own previous-day move.
  S2_19_47 = (ts_corr((returns - mkt_ret), delay((index_ret - mkt_ret), 1), 240) * ts_sum((index_ret - mkt_ret), 3))
      round 19, residual IC at acceptance (Y1..Y4) +0.0137 +0.0041 +0.0086 +0.0036
      mechanism: Large-cap versus small-cap style rotations are set by institutional and index flows in benchmark heavyweights, and they reach the rest of the pool with a delay because the marginal traders of many members react to style news a couple of days later. For a stock that has historically followed the style return with a two-day lag, today's style move predicts its relative return on the target day. The model has no style-return input and cannot form this conditional forecast.
  S2_20_48 = -((rank(ts_std((returns - mkt_ret), 20)) * max((ema(mkt_breadth, 10) - ts_mean(mkt_breadth, 250)), 0)))
      round 20, residual IC at acceptance (Y1..Y4) +0.0335 +0.0001 +0.0311 +0.0176
      mechanism: Idiosyncratic swings that happen on market up days come from retail speculation, which joins rallies and chases stories, and under short-sale constraints these stocks are overpriced. Idiosyncratic swings on down days are liquidity shocks that patient holders are paid to absorb. The model sees total volatility, not on which kind of market day the idiosyncratic risk shows up.
  S2_20_49 = -((rank((ts_std(log((close / open)), 40) / ts_std(returns, 20))) * max(ts_sum(mkt_ret, 15), 0)))
      round 20, residual IC at acceptance (Y1..Y4) +0.0165 +0.0104 +0.0244 +0.0097
      mechanism: Under T+1, day-traders who already hold a stock churn it within the session, which widens its range relative to its net close-to-close moves. They are most active when new retail money comes in after breadth improves or the market rallies, and that is when their speculative demand overprices churning vehicles most. Accepted factors use the churning ratio unconditionally and condition range on market state, but they do not condition the churn ratio on sentiment.
  S2_20_50 = -((delay(log((close / vwap)), 3) + delay(log((close / vwap)), 8)))
      round 20, residual IC at acceptance (Y1..Y4) +0.0116 +0.0136 +0.0129 +0.0080
      mechanism: Weekly recurring flows, such as retail weekday habits, margin settlement and fund subscription days, hit the same stocks on the same weekday, and what recurs is the type of order, not only the return. The target day is five trading days after day t-3, so the abnormal-volume relative move, closing-auction pressure and opening-auction gap from one and two weeks earlier recur and then revert.
  S2_20_51 = -((ts_mean(where((mkt_breadth > 0.6), abs((returns - mkt_ret)), 0), 90) / ema(abs((returns - mkt_ret)), 120)))
      round 20, residual IC at acceptance (Y1..Y4) -0.0018 -0.0171 -0.0068 -0.0091
      mechanism: Idiosyncratic swings that happen on market up days come from retail speculation, which joins rallies and chases stories, and under short-sale constraints these stocks are overpriced. Idiosyncratic swings on down days are liquidity shocks that patient holders are paid to absorb. The model sees total volatility, not on which kind of market day the idiosyncratic risk shows up.
  S2_21_52 = -((delay(log((close / open)), 3) + delay(log((close / open)), 8)))
      round 21, residual IC at acceptance (Y1..Y4) +0.0208 +0.0222 +0.0041 +0.0061
      mechanism: Retail weekday habits and weekly margin and subscription cycles affect what happens during the continuous session: retail traders push the same stocks up or down intraday on the same weekday. That session pressure recurs five trading days later and reverts afterwards. The accepted weekly factors use close-to-close returns and closing-auction pressure, not the intraday session move or where the close lands in the range.
  S2_21_53 = -((delay(log((close / open)), 3) + delay(log((vwap / open)), 18)))
      round 21, residual IC at acceptance (Y1..Y4) +0.0040 +0.0077 +0.0124 +0.0081
      mechanism: Retail weekday habits and weekly margin and subscription cycles affect what happens during the continuous session: retail traders push the same stocks up or down intraday on the same weekday. That session pressure recurs five trading days later and reverts afterwards. The accepted weekly factors use close-to-close returns and closing-auction pressure, not the intraday session move or where the close lands in the range.
  S2_22_54 = -((delay(((returns - mkt_ret) * (dollar_volume > ema(dollar_volume, 20))), 3) + delay(((returns - mkt_ret) * (dollar_volume > ema(dollar_volume, 20))), 8)))
      round 22, residual IC at acceptance (Y1..Y4) +0.0220 +0.0188 +0.0085 +0.0071
      mechanism: Recurring weekly flows are large orders, so they show up as abnormal turnover on the day they hit. Relative moves made on normal-volume days are mostly noise that does not recur. Weighting the lagged relative returns by abnormal turnover isolates the recurring flow-driven pressure that later reverts.
  S2_22_55 = -(delay(ts_mean((returns - mkt_ret), 4), 17))
      round 22, residual IC at acceptance (Y1..Y4) +0.0081 +0.0028 +0.0115 +0.0086
      mechanism: Monthly flows such as payroll-driven retail inflows, fund subscriptions, wealth-product rollovers and month-end window dressing fall on calendar dates, so in trading days their spacing varies between about 19 and 23 days. A single fixed lag catches only part of the recurrence. Averaging over the band of lags that corresponds to the same calendar date last month captures the recurring pressure that then reverts.
  S2_23_56 = -((rank(ts_mean(abs(log((close / vwap))), 15)) * max(ts_sum(mkt_ret, 60), 0)))
      round 23, residual IC at acceptance (Y1..Y4) +0.0359 +0.0102 +0.0440 +0.0065
      mechanism: Stocks whose close or open often deviates sharply from the session VWAP have thin call auctions that small retail orders move, which marks them as retail trading vehicles. Their speculative premium builds when new retail money arrives after breadth improves or the market rallies, and it unwinds when sentiment sours. S2_17_42 uses the auction-noise marker unconditionally, so it averages over the regimes.
  S2_23_57 = -(delay(ts_mean((min((returns - mkt_ret), 0) * (dollar_volume > ema(dollar_volume, 30))), 10), 17))
      round 23, residual IC at acceptance (Y1..Y4) +0.0089 +0.0213 +0.0015 +0.0146
      mechanism: Recurring weekly selling, from margin settlement, redemption days and retail weekday profit-taking, demands liquidity that patient buyers supply only at a discount, so it reverts strongly. Recurring buying is partly absorbed by holders who are happy to sell, because short-sale constraints cap only the arbitrage of overpricing. The reversal of recurring flow pressure should therefore come mostly from the down moves made on abnormal turnover.
  S2_24_58 = ts_sum(where((log((high / low)) < ema(log((high / low)), 10)), (returns - mkt_ret), 0), 90)
      round 24, residual IC at acceptance (Y1..Y4) +0.0117 +0.0348 +0.0101 +0.0165
      mechanism: Relative gains made on narrow-range days come from patient informed buyers working orders quietly, and the market underreacts to them. Gains made on wide-range days come from day-traders and chasers, overshoot and revert. S2_07_22 splits relative returns by turnover. The intraday range splits them by how contested the price was, which is a different dimension.
  S2_24_59 = -((((age < 750) * rank(ts_std((returns - mkt_ret), 5))) * max(ts_sum(mkt_ret, 60), 0)))
      round 24, residual IC at acceptance (Y1..Y4) +0.0187 +0.0076 +0.0285 +0.0079
      mechanism: Young listings have short price histories, few analysts and a mostly retail shareholder base, so their volatility draws lottery demand that is not arbitraged before lockups expire. In mature names with institutional holders, the same volatility is priced closer to fair value. The volatility penalty should therefore concentrate in young stocks, especially when rallies bring in new retail money.
  S2_24_60 = -((delay((log((close / vwap)) * (dollar_volume > decay_linear(dollar_volume, 20))), 3) + delay((log((close / vwap)) * (dollar_volume > ts_mean(dollar_volume, 40))), 3)))
      round 24, residual IC at acceptance (Y1..Y4) +0.0026 +0.0185 +0.0150 +0.0092
      mechanism: Recurring weekly flows are large orders that create abnormal turnover on the day they hit. Their imprint on the closing auction and on the session move recurs at weekly lags and then reverts. On normal-volume days, closing-auction and session deviations are mostly noise that dilutes the signal. Gating the auction and session pressure by abnormal turnover should isolate the recurring part.

== Diagnostics of the current model (2016-2019, out of sample by year) ==
(1) Out-of-sample Rank IC of the current model (higher = the model is better there)
    all stocks, by year Y1 +0.096, Y2 +0.059, Y3 +0.058, Y4 +0.049
    low liquidity                +0.059    high liquidity               +0.068
    low volatility               +0.050    high volatility              +0.058
    low recent return            +0.061    high recent return           +0.059
    after a rising market        +0.065    after a falling market       +0.066

(2) Correlation of simple descriptors with the UNEXPLAINED return (what the model gets wrong).
    Positive: stocks high on the descriptor do better than the model expects. |0.01| is already notable.
    descriptor                                                               Y1..Y4 | low liquidity | high liquidity | low volatility | high volatility | low recent return | high recent return | rising market | falling market
    1-day return                                        -0.006 -0.021 +0.012 +0.005 | +0.008 | -0.014 | +0.004 | -0.006 | -0.004 | -0.007 | -0.009 | +0.004
    5-day return                                        -0.017 -0.004 +0.003 +0.002 | +0.006 | -0.013 | +0.011 | -0.008 | -0.006 | -0.004 | -0.000 | -0.008
    20-day return                                       -0.018 +0.012 +0.010 -0.006 | -0.001 | +0.002 | +0.015 | -0.005 | +0.009 | -0.008 | +0.005 | -0.007
    return from 120 to 20 days ago                      -0.019 +0.025 +0.002 +0.004 | +0.001 | +0.003 | +0.011 | +0.008 | +0.004 | +0.009 | -0.002 | +0.008
    overnight gap, 20-day mean                          -0.007 +0.007 +0.011 +0.001 | +0.002 | +0.007 | +0.012 | -0.001 | +0.004 | +0.004 | -0.001 | +0.007
    intraday return, 20-day mean                        -0.013 +0.011 +0.002 -0.009 | -0.003 | -0.002 | +0.006 | -0.005 | -0.005 | -0.007 | +0.004 | -0.010
    daily range, 20-day mean                            -0.016 +0.005 -0.023 -0.000 | -0.006 | -0.013 | -0.019 | -0.007 | -0.001 | -0.018 | -0.011 | -0.005
    volatility, 20 days                                 -0.010 +0.006 -0.013 +0.003 | -0.003 | -0.008 | -0.007 | -0.006 | +0.003 | -0.012 | -0.005 | -0.002
    volatility relative to the pool, 20 days            -0.027 +0.008 -0.017 -0.005 | -0.014 | -0.010 | -0.012 | -0.013 | -0.006 | -0.015 | -0.012 | -0.008
    correlation with the pool, 60 days                  +0.025 -0.013 +0.006 +0.016 | +0.014 | +0.007 | +0.003 | +0.014 | +0.009 | +0.005 | +0.010 | +0.007
    volume / 60-day average volume                      -0.004 +0.004 +0.009 -0.016 | -0.011 | +0.004 | -0.003 | -0.000 | -0.003 | -0.004 | +0.001 | -0.005
    traded value, 20-day mean (size proxy)              -0.018 +0.012 -0.012 +0.011 | +0.002 | -0.003 | +0.010 | -0.001 | -0.002 | +0.000 | -0.001 | -0.002
    close location in the day's range, 10-day mean      -0.002 +0.002 +0.003 -0.000 | +0.007 | -0.005 | +0.011 | -0.007 | +0.003 | -0.003 | +0.001 | +0.001
    distance to the 250-day high                        -0.022 +0.030 +0.009 +0.004 | +0.002 | +0.006 | +0.016 | +0.004 | +0.005 | +0.012 | +0.007 | +0.003
    limit-up closes, 60 days                            -0.012 -0.005 -0.007 +0.001 | +0.002 | -0.005 | -0.005 | -0.008 | -0.003 | -0.011 | -0.011 | -0.001
    These are clues about where the model falls short, not factors to copy: the descriptors themselves are already in, or close to, the model's features.

== Previous round ==
Round 24: 3 accepted of 30.
  H1: Recurring weekly orders from margin settlement, subscription days and weekday retail habits are often placed before the open and filled in the call auction. When they are large, they show up as an opening gap on a day of
     inconsistent -((delay((log((open / delay(close, 1))) * (dollar_volume > ema(dollar_volume, 20))), 3) + delay((log((open / delay(close, 1))) * (dollar_volume > ema(dollar_volume, 20))), 8)))
                  residual IC -0.0005 +0.0000 -0.0062 +0.0011
     inconsistent -((delay(log((open / delay(vwap, 1))), 3) + delay(log((open / delay(vwap, 1))), 8)))
                  residual IC +0.0162 -0.0113 -0.0093 +0.0054
     inconsistent -(delay(ts_mean(log((open / delay(close, 1))), 4), 17))
                  residual IC -0.0016 +0.0053 -0.0020 +0.0088
  H2: When breadth deteriorates relative to its long-run baseline, retail money leaves and stops supporting idiosyncratic story names, while market-linked names held by institutions get support flows. Institutions also re-ente
     inconsistent ((rank(ts_corr(returns, mkt_ret, 60)) - 0.5) * (ts_mean(mkt_breadth, 250) - ema(mkt_breadth, 10)))
                  residual IC +0.0197 -0.0213 +0.0020 -0.0101
     inconsistent ((rank(ts_corr(returns, mkt_ret, 20)) - 0.5) * max(-(ts_sum(mkt_ret, 20)), 0))
                  residual IC +0.0203 +0.0026 +0.0232 -0.0037
     inconsistent ((rank(ts_corr(returns, index_ret, 60)) - 0.5) * (ts_mean(mkt_breadth, 120) - ema(mkt_breadth, 5)))
                  residual IC +0.0018 -0.0151 +0.0024 -0.0127
  H3: Stocks far below their annual high are recovery candidates only when someone is buying them. When the cap-weighted benchmark leads the equal-weighted pool, institutional and index money is active and buys back liquid nam
     inconsistent ((rank(log((ts_max(high, 250) / close))) - 0.5) * ema((index_ret - mkt_ret), 20))
                  residual IC +0.0151 -0.0111 -0.0043 -0.0033
     inconsistent (((rank(log((ts_max(high, 250) / vwap))) - 0.5) * rank(ts_mean(dollar_volume, 60))) * ts_sum((index_ret - mkt_ret), 20))
                  residual IC +0.0039 +0.0006 -0.0047 -0.0092
     inconsistent ((rank((ts_max(high, 120) / close)) - 0.5) * ema((index_ret - mkt_ret), 60))
                  residual IC +0.0232 -0.0140 +0.0045 -0.0177
  H4: A volatile stock trading near its annual high is a retail euphoria vehicle, and under short-sale constraints its price holds the optimists' valuation, so it underperforms. A volatile stock far below its high has been thr
     absorbed     -(((rank(ts_std((returns - mkt_ret), 20)) - 0.5) * (0.5 - rank(log((ts_max(high, 250) / close))))))
                  residual IC +0.0057 +0.0173 +0.0238 +0.0039
     inconsistent -((rank(ts_mean(log((high / low)), 20)) * rank((close / ts_max(high, 250)))))
                  residual IC +0.0134 -0.0073 +0.0049 -0.0041
     inconsistent -((rank(ts_std((returns - mkt_ret), 20)) * rank(ts_rank(close, 250))))
                  residual IC +0.0105 -0.0103 -0.0020 -0.0027
  H5: Recurring weekly flows are large orders that create abnormal turnover on the day they hit. Their imprint on the closing auction and on the session move recurs at weekly lags and then reverts. On normal-volume days, closi
     accepted     -((delay((log((close / vwap)) * (dollar_volume > ema(dollar_volume, 20))), 3) + delay((log((close / vwap)) * (dollar_volume > ema(dollar_volume, 20))), 8)))
                  residual IC +0.0091 +0.0090 +0.0177 +0.0017  (tuned to -((delay((log((close / vwap)) * (dollar_volume > decay_linear(dollar_volume, 20))), 3) + delay((log((close / vwap)) * (dollar_volume > ts_mean(dollar_volume, 40))), 3))))
     absorbed     -((delay((log((close / open)) * (dollar_volume > ema(dollar_volume, 20))), 3) + delay((log((close / open)) * (dollar_volume > ema(dollar_volume, 20))), 8)))
                  residual IC +0.0029 +0.0133 +0.0117 +0.0005
     inconsistent -((delay(log((close / vwap)), 13) + delay(log((close / open)), 13)))
                  residual IC -0.0232 +0.0092 -0.0180 +0.0001
  H6: Relative gains made on narrow-range days come from patient informed buyers working orders quietly, and the market underreacts to them. Gains made on wide-range days come from day-traders and chasers, overshoot and revert
     accepted     ts_sum(where((log((high / low)) < ts_median(log((high / low)), 20)), (returns - mkt_ret), 0), 60)
                  residual IC +0.0136 +0.0297 +0.0115 +0.0115  (tuned to ts_sum(where((log((high / low)) < ema(log((high / low)), 10)), (returns - mkt_ret), 0), 90))
     inconsistent -(ts_sum(where((log((high / low)) > ts_median(log((high / low)), 20)), (returns - mkt_ret), 0), 20))
                  residual IC +0.0242 -0.0037 -0.0025 +0.0096
     absorbed     ts_sum(where((log((high / low)) < ema(log((high / low)), 20)), (returns - mkt_ret), -((returns - mkt_ret))), 40)
                  residual IC +0.0262 +0.0062 +0.0088 +0.0114
  H7: When breadth deteriorates or the market falls, leveraged retail holders and risk-controlled funds dump the names that just crashed, and brokers raise their margin haircuts. The selling is forced, not informed, so a stock
     inconsistent -(((rank(ts_min((returns - mkt_ret), 40)) - 0.5) * max((ts_mean(mkt_breadth, 90) - ts_median(mkt_breadth, 15)), 0)))
                  residual IC -0.0082 -0.0108 -0.0152 +0.0021
     inconsistent -(((rank(ts_min((returns - mkt_ret), 20)) - 0.5) * max(-(ts_sum(mkt_ret, 15)), 0)))
                  residual IC +0.0028 +0.0046 -0.0053 -0.0044
     inconsistent -(((rank(ts_min((returns - mkt_ret), 40)) - 0.5) * max((ts_median(mkt_breadth, 15) - ts_mean(mkt_breadth, 90)), 0)))
                  residual IC +0.0110 +0.0339 -0.0028 -0.0157
  H8: Short-term relative moves in retail churning vehicles, which have thin closing auctions, wide ranges relative to their net moves and mostly intraday variance, are temporary order imbalances that revert. In stocks priced 
     too_complex  -(((rank(ts_sum((returns - mkt_ret), 5)) - 0.5) * rank(log((ts_mean(log((high / low)), 20) / ts_std(returns, 20))))))
                  residual IC -  [size 22 / depth 9]
     inconsistent -(((rank(ts_sum((returns - mkt_ret), 5)) - 0.5) * rank(ts_mean(abs(log((close / vwap))), 20))))
                  residual IC -0.0022 +0.0001 -0.0153 -0.0015
     inconsistent -(((rank(ts_sum((returns - mkt_ret), 5)) - 0.5) * rank((ts_std(log((close / open)), 20) / ts_std(returns, 20)))))
                  residual IC +0.0020 -0.0053 -0.0043 -0.0088
  H9: Young listings have short price histories, few analysts and a mostly retail shareholder base, so their volatility draws lottery demand that is not arbitraged before lockups expire. In mature names with institutional hold
     unoriginal   -(((1 - rank(log(age))) * rank(ts_std((returns - mkt_ret), 20))))
                  residual IC -  [structural similarity 1.00 with S2_01_05]
     accepted     -((((age < 750) * rank(ts_std((returns - mkt_ret), 20))) * max(ts_sum(mkt_ret, 20), 0)))
                  residual IC +0.0193 +0.0036 +0.0122 +0.0074  (tuned to -((((age < 750) * rank(ts_std((returns - mkt_ret), 5))) * max(ts_sum(mkt_ret, 60), 0))))
     unoriginal   -(((1 - rank(log(age))) * rank(ts_mean(log((high / low)), 20))))
                  residual IC -  [structural similarity 1.00 with S2_01_05]
  H10: Quarterly flows recur on the calendar: fund window dressing before disclosure, quarterly insurer and wealth-product rebalancing, and quarterly report-season positioning. They hit the same stocks as large orders on days o
     inconsistent -(delay(ts_mean(((returns - mkt_ret) * (dollar_volume > ema(dollar_volume, 20))), 5), 58))
                  residual IC +0.0077 -0.0010 +0.0081 -0.0094
     inconsistent -((delay(ts_mean((returns - mkt_ret), 5), 58) + delay(ts_mean((returns - mkt_ret), 5), 38)))
                  residual IC +0.0135 -0.0069 -0.0082 -0.0062
     inconsistent -(delay(ts_mean(log((close / vwap)), 5), 58))
                  residual IC +0.0033 -0.0107 +0.0044 -0.0017

== Earlier hypotheses (round: accepted / formulas, mechanism) ==
  R1.H1: 0/3  Retail investors, who dominate A-share turnover, buy lottery-like stocks with large idiosyncratic swings, especially when a rising market ra
  R1.H2: 1/3  Information that arrives gradually, as many small moves rather than a few jumps, receives limited attention from investors, so prices underr
  R1.H3: 1/3  Institutionally held, market-sensitive stocks that sell off with broad deleveraging trade far below their annual high for non-fundamental re
  R1.H4: 1/3  Stocks whose returns are mostly idiosyncratic are driven by retail noise and attention, while stocks that move with the market are priced by
  R1.H5: 1/3  Hitting the price limit attracts retail attention, and limit-chasing traders overbid on the following days, especially in hot markets. Witho
  R1.H6: 0/3  A wide intraday range with little net close-to-close progress indicates speculative churning by day-traders. After a run-up such churning si
  R1.H7: 1/3  Institutions trade on news overnight and at the open, while retail trading dominates the session and pushes intraday prices in the direction
  R1.H8: 0/3  Market-relative price moves on low volume are liquidity shocks that reverse, while moves on high volume carry information and persist. Short
  R1.H9: 1/3  Closing above the day's VWAP reflects late-session buying by momentum and retail traders, which creates temporary price pressure. Closing be
  R1.H10: 2/3  Recently listed stocks and stocks resuming after long suspensions carry information and valuation uncertainty, which draws speculative retai
  R2.H1: 2/3  Retail risk appetite rises after market gains, so retail demand for volatile, wide-range stocks overprices them in up-markets. After market 
  R2.H2: 0/3  In illiquid stocks information is incorporated slowly, so recent market-relative moves and strong closes continue. In liquid stocks short-te
  R2.H3: 0/3  Large, liquid stocks are traded by institutions that build positions over weeks to limit price impact, so their relative trends persist. Ill
  R2.H4: 0/3  The benchmark is cap-weighted while the pool return is equal-weighted, so index_ret minus mkt_ret is a large-cap versus small-cap style retu
  R2.H5: 0/3  Stocks that hold up on the market's worst days have committed holders, usually institutions with long horizons, who supply liquidity when ot
  R2.H6: 1/3  Stocks whose trading activity swings erratically are dominated by episodic retail attention bursts. During the bursts retail traders overpri
  R2.H7: 0/3  Closing at the down limit reflects forced selling (margin calls, fund redemptions, risk-control rules) that the limit spreads over several d
  R2.H8: 0/3  A sudden rise in a stock's idiosyncratic volatility relative to its own history signals a new story that draws retail attention. Retail buye
  R2.H9: 0/3  Neglected stocks with little analyst and institutional coverage incorporate market-wide news with a delay of a few days. Their returns then 
  R2.H10: 0/3  Short-term reversal is the compensation earned by liquidity providers. When the market is volatile, liquidity providers withdraw and demand 
  R3.H1: 1/3  A stock that trades up to its limit intraday but fails to close there (a 'broken' limit) shows that limit-chasing retail demand was met by l
  R3.H2: 0/3  A long upper shadow means retail buyers pushed the price up during the session and informed holders sold into the rally, so supply sits just
  R3.H3: 0/3  After a stock falls, retail bottom-fishers treat a volatile loser as a cheap lottery ticket and buy it, while short-sale constraints stop ar
  R3.H4: 0/3  Institutional investors with drawdown limits dislike stocks that fall hard when the market falls but do not keep up when it rises, and deman
  R3.H5: 1/3  After market declines, institutions keep their high-conviction winners and dump weak names, so relative winners continue. After market ralli
  R3.H6: 1/3  When a stock's liquidity suddenly dries up, holders who need to trade must accept price concessions, and the stock is temporarily depressed.
  R3.H7: 0/3  In liquid, institutionally held stocks, overnight and call-auction returns carry orders from informed institutions, while intraday moves ref
  R3.H8: 0/3  Relative winners that rose on quiet, normal turnover are neglected names where information diffuses slowly, so they keep drifting up. Winner
  R3.H9: 0/3  Some stocks incorporate their own news gradually, so their idiosyncratic returns are positively autocorrelated, while in others short moves 
  R3.H10: 0/3  Earnings releases and corporate news show up as days with abnormal volume or large opening gaps, and investors with limited attention underr
  R4.H1: 1/3  Retail investors buy on up days and chase strength, so a large share of a stock's turnover on up days marks crowded retail buying that pushe
  R4.H2: 1/3  Where in the day's range the volume trades shows who is in control: volume concentrated near the high means buyers paid up chasing the move,
  R4.H3: 0/3  Stocks that are both highly volatile and weakly tied to the market are stories traded mainly by retail investors with divergent opinions. Un
  R4.H4: 0/3  Retail investors with prospect-theory preferences pay up for positively skewed, lottery-like payoffs, and this demand rises when recent mark
  R4.H5: 1/3  On herding days, when nearly all stocks move together, retail flows buy or dump stocks indiscriminately. Idiosyncratic retail names are hit 
  R4.H6: 0/3  Investors with limited attention underreact to information that arrives as a smooth, steady stream of small relative gains, while trends mad
  R4.H7: 0/3  Stocks whose daily range or move size swings between calm and violent days are subject to episodic jump risk and news bursts that draw retai
  R4.H8: 0/3  Limit-chasing overbidding is concentrated in the weeks right after a limit-up, while retail attention is fresh and turnover is elevated. As 
  R4.H9: 1/3  When trading volume rises together with large price moves, the volume carries information and prices adjust efficiently. When turnover is hi
  R4.H10: 0/3  Stocks that often have nearly flat, quiet days are neglected by both retail and institutions. Few investors watch them, so they carry a negl
  R5.H1: 0/3  In calm, institution-held stocks, short-term relative moves come from institutions splitting large orders over many days, so the move contin
  R5.H2: 0/3  In thinly traded stocks a strong close reflects a patient informed buyer still accumulating, and the price keeps adjusting over the next day
  R5.H3: 1/3  After a limit-up episode the chasers who bought near the top are trapped; once the price has given back part of the move they sell on every 
  R5.H4: 1/3  Retail investors trade much more in rallies than in declines, so stocks whose turnover rises with the market are retail-attention names that
  R5.H5: 0/3  Large liquid stocks are normally priced by institutions and move in narrow ranges; when one trades with wide ranges it has become a retail t
  R5.H6: 0/3  In falling markets retail investors buy the dip during the session while institutions sell at the open and overnight. The intraday strength 
  R5.H7: 0/3  On days with violent market moves retail attention spikes and flows go to the most talked-about names, so stocks that outperform or move mos
  R5.H8: 0/3  Fund managers sell large liquid losers for window dressing and drawdown control, and because these stocks are easy to sell they are sold fir
  R5.H9: 1/3  A stock that keeps making new highs on below-average turnover is being pushed up by a thin stream of retail buyers without new informed dema
  R5.H10: 0/3  On one-sided herding days retail flows buy or dump stocks indiscriminately, so idiosyncratic moves made on those days reflect flow pressure 
  R6.H1: 0/3  Retail investors show a strong disposition effect: they sell winners to lock in gains and hold losers to avoid realizing losses. A stock tra
  R6.H2: 0/3  On one-sided days retail flows lift or sink nearly every stock, so a stock that falls on a broad up day or rises on a broad down day is movi
  R6.H3: 0/3  Institutions that hold conviction winners use short-term pullbacks to add to positions, so a dip in a long-term relative winner is bought an
  R6.H4: 0/3  Retail attention is a fixed budget spread across stocks, so what matters is how a stock's share of total trading changes, not its own volume
  R6.H5: 0/3  When a stock plunges intraday toward its down limit but closes well off the low, deep-pocketed informed buyers, often institutions or the co
  R6.H6: 0/3  In sharp market selloffs, margin calls and fund redemptions force the sale of high-beta holdings first, pushing them below value; in sharp r
  R6.H7: 0/3  Index heavyweights that track the cap-weighted benchmark receive support flows when the index falls: state-backed funds, index-futures arbit
  R6.H8: 0/3  A-share stocks face flows that recur on the same calendar each year: annual and semi-annual report seasons, dividend and placement cycles, i
  R6.H9: 0/3  A sharp fresh drop from a recent high triggers mechanical drawdown controls, stop-losses and margin calls among institutions and leveraged r
  R6.H10: 0/3  When a stock's daily range and turnover widen on days the whole market is volatile or herding, its activity reflects market-wide information
  R7.H1: 0/3  Retail investors chase overnight gap-ups in the opening call auction, and large holders use that liquidity to sell into the open, so the gap
  R7.H2: 1/3  A short-term winner close to its annual high draws breakout-chasing retail buyers who anchor on the high, so it ends up overpriced. A short-
  R7.H3: 1/3  News and institutional orders arrive mostly outside trading hours and are priced at the open, while variance during the session comes from r
  R7.H4: 0/3  In stocks where little traded value moves the price up a lot but large volume is needed to push it down, buying comes from thin retail flows
  R7.H5: 0/3  A sharp idiosyncratic one-day crash usually reflects bad news. With short selling restricted, pessimists cannot trade on it, and retail hold
  R7.H6: 0/3  A new multi-month low on extreme turnover is capitulation: margin-called and stop-loss sellers dump their shares and patient buyers absorb t
  R7.H7: 0/3  On market down days retail investors sell into the close in panic, so a stock that still closes near its high or above VWAP on such days has
  R7.H8: 1/3  Relative gains made on heavy-turnover days come from retail attention bursts and speculative flows, which overshoot and later reverse. Gains
  R7.H9: 0/3  After a sharp market selloff, state-backed funds and long-horizon institutions buy the names they like best first, while retail investors st
  R7.H10: 0/3  A recent winner that moves in wide daily ranges is being chased by retail day-traders, and its gains are fragile and overpriced. A winner th
  R8.H1: 1/3  When the market has been rising, retail bottom-fishers rotate into beaten-down, volatile names because they look cheap and offer a lottery-l
  R8.H2: 0/3  Bad overnight news or market fear makes retail investors dump stocks in the opening call auction, so the stock gaps down. If informed invest
  R8.H3: 0/3  A single-day turnover spike is an attention event (news, hot lists, broker reports). Retail investors who discover the stock that day buy it
  R8.H4: 0/3  In market sell-offs, fund redemptions and ETF outflows are met by selling the most liquid stocks first, because they are cheapest to sell. T
  R8.H5: 0/3  On days when the cap-weighted benchmark beats the equal-weighted pool, institutional and state-backed money is flowing into the stocks it fa
  R8.H6: 0/3  A price trend achieved with little turnover relative to the stock's norm means holders refuse to sell and a few informed buyers are moving t
  R8.H7: 0/3  How far a stock sits below its annual high means different things depending on how long ago the high was set. If the peak was recent, many b
  R8.H8: 0/3  The gap between the session VWAP and the open shows whether buyers kept paying up after the opening auction. Persistent VWAP above the open 
  R8.H9: 0/3  After a stock falls and drops off retail screens, its turnover collapses relative to its own history. Neglected losers have no marginal buye
  R8.H10: 0/3  Retail investors extrapolate streaks: a stock that beats the market day after day is noticed and bought for its consistency, whatever the si
  R9.H1: 0/3  In thinly traded names, short-term relative moves come from temporary retail order imbalances that nobody arbitrages quickly, so they oversh
  R9.H2: 0/3  Among small, thinly traded stocks, the ones that move with the market are held and priced by index and institutional money, while the idiosy
  R9.H3: 0/3  Market breadth measures how many stocks rise, which tracks broad retail sentiment, while the equal-weighted return is driven by the size of 
  R9.H4: 0/3  Institutional flows rotate between large-cap blue chips and small caps in waves that last weeks to months (for example the 2017 'white horse
  R9.H5: 0/3  When a stock keeps making new lows while turnover shrinks, the forced and panic sellers are gone and the remaining holders refuse to sell at
  R9.H6: 0/3  In weak markets retail investors sell during the session, and only informed holders keep buying at the open and overnight, so a split of pos
  R9.H7: 0/3  Retail investors extrapolate long, persistent trends over the past year and overreact to them, so stocks that were big relative winners 6-12
  R9.H8: 1/3  Some flows recur on fixed weekly and monthly cycles: retail trading habits on particular weekdays, weekly margin settlement, monthly fund su
  R9.H9: 0/3  In liquid stocks, a strong close reflects institutional buying in the late session and closing auction that continues the next day. In illiq
  R9.H10: 0/3  Stocks trading just above their annual low have completed a long decline: stop-loss and margin-call sellers are done, and fund managers who 
  R10.H1: 0/3  Technical retail traders buy when a stock trades above its recent high, and large holders who wanted to sell use that liquidity to distribut
  R10.H2: 0/3  A relative winner whose gains were earned overnight and with strong closes is being bought by institutions that trade on news at the open an
  R10.H3: 0/3  After a decline, retail bottom-fishers treat losers that recently showed one extreme up day as lottery tickets and keep a bid under them, wh
  R10.H4: 0/3  In calm, institutionally held stocks, intermediate relative trends reflect institutions building or unwinding positions slowly over months t
  R10.H5: 0/3  A structural rise in a stock's traded value over the past year means it has entered retail attention through stories, hot sectors or social 
  R10.H6: 0/3  Recurring weekly flows such as retail weekday habits, margin settlement and fund subscription days hit the same stocks at the same lags. If 
  R10.H7: 1/3  When price impact per unit traded jumps above a stock's own norm, liquidity providers have withdrawn and any holder who needs to sell pushes
  R10.H8: 0/3  Retail investors like stocks that jump when the market is turbulent, in either direction, because they offer lottery-like payoffs in excitin
  R10.H9: 0/3  Over a few days, relative moves made on below-normal volume come from patient informed traders working orders without drawing attention, and
  R10.H10: 0/3  A big up day that stops just short of the limit puts the stock on retail screens and hot lists, and chasers pile in over the next day expect
  R11.H1: 0/3  After market rallies, retail risk appetite is high and traders chase the previous days' relative winners, which pushes them above value for 
  R11.H2: 0/3  Under the T+1 rule, retail day-traders who buy a strong, heavily traded, liquid name today can only sell from the next session, and they cro
  R11.H3: 0/3  When retail pushes a stock up or down during the session, informed traders correct the move in the next opening auction if it was noise. Whe
  R11.H4: 0/3  In attention-driven stocks, turnover jumps on the day after a big move because retail investors find them on movers lists and hot boards and
  R11.H5: 1/3  Monthly flows such as fund subscriptions, wealth-product rollovers, payroll-driven retail inflows and month-end rebalancing or window dressi
  R11.H6: 0/3  When market volatility jumps, margin-financed retail investors and leveraged products hit risk limits and de-risk out of volatile names firs
  R11.H7: 0/3  Investors who bought heavily in recent weeks anchor on their purchase price. When the stock trades below that turnover-weighted cost basis t
  R11.H8: 0/3  A retail attention burst peaks with one extreme turnover day. After the peak the crowd leaves, and the price, held up by their demand, drift
  R11.H9: 0/3  In institutionally priced stocks volatility rises after losses (the usual leverage effect). In speculative A-share names volatility rises af
  R11.H10: 1/3  Institutions split large orders over many days, so their trading leaves persistent abnormal turnover and persistent order flow in one direct
  R12.H1: 0/3  When a stock's daily ranges contract far below its own norm, holders are refusing to sell and supply is thin. Patient informed buyers accumu
  R12.H2: 0/3  Large opening gaps mark days when news arrived and was priced in the call auction. Stocks that often gap are news-rich, and institutions and
  R12.H3: 0/3  Margin financing in A-shares is allowed only on an eligible list of larger, liquid stocks. In rallies, leveraged retail investors concentrat
  R12.H4: 0/3  In calm, thinly traded stocks, short-term relative strength comes from a patient buyer working an order that nobody front-runs, so it contin
  R12.H5: 1/3  Near-limit surges (big up days that need not seal the limit) put a stock on retail hot lists. When such a stock has since fallen and the mar
  R12.H6: 0/3  Investors judge a move by its size relative to what is normal for the stock. A 3-sigma idiosyncratic move in a normally quiet stock signals 
  R12.H7: 0/3  Retail weekday habits, biweekly fund subscription windows and annual events such as report seasons and dividend or placement calendars hit t
  R12.H8: 1/3  A-share IPO lockups for pre-IPO holders expire after 12 months, and those for controlling shareholders after 36 months. Around these dates, 
  R12.H9: 1/3  What drives retail risk appetite is a change in breadth sentiment, not its level. When breadth improves relative to its recent norm, new ret
  R12.H10: 0/3  A true gap, where the whole session trades above the prior day's high, shows that buyers kept supporting the new price level after the open.
  R13.H1: 1/3  Under T+1, day-traders who already hold a stock push its price up and down within the session and reverse their own trades before the close,
  R13.H2: 0/3  Retail investors pay for upside volatility (lottery-like spikes) and do not mind downside volatility much, while institutions with drawdown 
  R13.H3: 0/3  Different clienteles trade in different parts of the day: institutions and informed traders act at the open and in the call auction, while r
  R13.H4: 0/3  Calm, institutionally held stocks that trade far below their annual high were sold for portfolio reasons such as drawdown control, redemptio
  R13.H5: 0/3  From 2016 to 2019, index funds, insurers and northbound Stock Connect money flowed into the stocks that drive the cap-weighted benchmark, wh
  R13.H6: 0/3  When breadth deteriorates relative to its long-run norm, retail money leaves and institutions keep their high-conviction relative winners wh
  R13.H7: 0/3  Large, steadily traded, calm stocks are the core holdings of mutual funds, insurers and northbound investors, whose steady allocation inflow
  R13.H8: 0/3  After a market sell-off, brokers raise margin haircuts and risk controls on stocks that recently crashed, and panicking leveraged retail hol
  R13.H9: 1/3  A limit-up sealed with a narrow range and little turnover (a 'one-word' board, or a gap to near the limit) means holders refuse to sell into
  R13.H10: 0/3  When breadth sentiment deteriorates relative to its long-run baseline, retail investors withdraw from small, thinly traded names and money c
  R14.H1: 0/3  Market-wide turnover is the most direct gauge of retail participation in A-shares: when aggregate traded value surges above its norm, new re
  R14.H2: 0/3  Short-term reversal is the payment to liquidity providers for absorbing temporary order imbalances. When cross-sectional dispersion of retur
  R14.H3: 0/3  Institutions trade on overnight macro and market news in the opening call auction, so a stock whose opening gaps move with the market's aggr
  R14.H4: 0/3  On days when aggregate market turnover jumps, fresh retail money arrives and buys its favourite names, so stocks whose relative returns rise
  R14.H5: 0/3  Salience theory: retail investors with limited attention compare a stock's daily payoff with the rest of the market and overweight days when
  R14.H6: 1/3  When the cap-weighted benchmark beats the equal-weighted pool, institutional and index money is flowing into blue chips and retail speculati
  R14.H7: 0/3  Young listings have no long price history, little analyst coverage and high valuation uncertainty, so retail traders overreact to their news
  R14.H8: 0/3  Controlling shareholders and strategic investors of A-share IPOs are locked for 36 months. When the lock expires they can reduce holdings, a
  R14.H9: 0/3  When cross-sectional dispersion rises above its norm, the market is driven by stock-specific stories, retail attention concentrates on idios
  R14.H10: 0/3  The share of pool members closing at the up limit measures speculative heat: the more limit-ups, the more retail money is chasing lottery pa
  R15.H1: 0/3  In small, thinly traded CSI 300 names, idiosyncratic swings come from retail attention, and arbitrage is costly because of price impact and 
  R15.H2: 0/3  Speculative demand for young listings comes from retail money, which arrives when sentiment improves and leaves when it sours. Young stocks 
  R15.H3: 0/3  Names that recently hit or neared the limit are held by limit-chasing retail money. When the cap-weighted benchmark leads the equal-weighted
  R15.H4: 1/3  A stock that resumes trading after a suspension has to reprice for the market moves it missed, but daily price limits and cautious holders s
  R15.H5: 1/3  Whether a stock's wide-range days are up days or down days shows who is trading. Wide ranges on up days are retail euphoria and chasing, whi
  R15.H6: 0/3  Late-session buying above VWAP is retail momentum pressure, and in hot or one-sided markets it is larger and reverts more strongly. In weak 
  R15.H7: 0/3  Bursty turnover marks retail attention names. Their overpricing builds when new retail money enters, after breadth improves or the market ra
  R15.H8: 1/3  In falling markets retail traders dump during the session while informed holders buy at the open and overnight, so an overnight-up, intraday
  R15.H9: 0/3  When the cap-weighted benchmark leads, institutional and index money concentrates on its high-conviction relative winners, so intermediate m
  R15.H10: 0/3  When index and institutional money rotates into blue chips, illiquid names lose their marginal buyers and flight to liquidity widens their d
  R16.H1: 0/3  Mutual funds cannot use leverage and retail margin is capped, so investors who want more market exposure tilt toward high-beta stocks instea
  R16.H2: 1/3  The cap-weighted benchmark is driven by index funds, insurers, northbound money and the national team, while the equal-weighted pool is driv
  R16.H3: 0/3  When the market rallies, retail bottom-fishers buy the names that recently crashed or closed limit-down, betting on a sharp rebound. They ov
  R16.H4: 0/3  In calm stocks, closing near the day's high comes from index funds, insurers and rebalancing flows trading in the late session and closing a
  R16.H5: 1/3  When a recent relative winner starts trading in much wider daily ranges than its own norm, day-traders and momentum chasers have taken over 
  R16.H6: 0/3  Institutions working large orders often trade in the opening auction day after day, so their overnight gaps keep the same sign and the price
  R16.H7: 0/3  Fund managers and allocators screen stocks on risk-adjusted relative performance, which resembles an information ratio, and they build posit
  R16.H8: 0/3  ETF creations and redemptions and index-futures arbitrage buy and sell the benchmark's high-beta members together when the index moves, push
  R16.H9: 0/3  In stocks with informed trading, abnormal turnover comes before the price move, because informed traders build positions before the news is 
  R16.H10: 0/3  Fund managers are judged against the benchmark and cut positions whose relative performance has fallen well below its recent peak, for drawd
  R17.H1: 0/3  High idiosyncratic volatility means different things depending on whether it comes with a surge in the stock's own trading activity. Idiosyn
  R17.H2: 0/3  In stocks where a unit of trading moves the price a lot, few liquidity providers are active and informed orders are worked slowly, so short-
  R17.H3: 0/3  In calm stocks the overnight gap and opening auction carry orders from institutions reacting to news, and those orders are split over days, 
  R17.H4: 0/3  Market breadth tracks broad retail sentiment: on days when most stocks rise, retail money lifts its favourite names more than the average. A
  R17.H5: 0/3  Stories that keep retail attention produce clusters of large idiosyncratic moves day after day, as hot-list exposure and social media keep t
  R17.H6: 0/3  Relative gains concentrated in a few extreme days draw retail attention through movers lists, and lottery-seeking buyers overpay, so these g
  R17.H7: 0/3  Some CSI 300 members are followed by fewer institutions and react to market-wide and style news a day late, because their marginal traders r
  R17.H8: 0/3  Institutionally held stocks have a stable relation to the market because their holders and risk exposures change slowly. A stock whose marke
  R17.H9: 1/3  In stocks where the close often deviates sharply from the day's VWAP in either direction, the closing auction is thin and moved by small ret
  R17.H10: 1/3  Retail lottery demand for stocks with an extreme recent up day concentrates in names liquid enough for large retail flows to enter and exit,
  R18.H1: 1/3  Price discovery for market-wide news starts in the stocks that informed institutions trade first: bellwethers whose relative moves today sho
  R18.H2: 0/3  Retail speculators trade most when the market rallies, so stocks whose daily ranges widen on market up days are vehicles for retail speculat
  R18.H3: 0/3  Following Llorente et al., relative moves on heavy volume continue in stocks where informed traders are active and reverse in stocks where v
  R18.H4: 1/3  Liquid stocks are the first ones funds sell to meet redemptions and drawdown limits, because selling them is cheap. A liquid stock far below
  R18.H5: 1/3  Intermediate momentum in institutionally priced, market-linked stocks reflects funds building positions slowly over months, so it continues.
  R18.H6: 0/3  Mutual funds disclose holdings quarterly and window-dress at quarter-ends, insurers and wealth products rebalance quarterly, and report seas
  R18.H7: 0/3  Retail day-traders watch intraday charts and are drawn to stocks that sometimes spike sharply during the session, which offer a lottery-like
  R18.H8: 0/3  When a rally's heaviest trading day comes well before its price peak, informed buyers acted early and the later highs are carried by a thinn
  R18.H9: 1/3  Retail investors are feedback traders: their buying rises the day after a stock outperforms, because they find it on gainers lists. A stock 
  R18.H10: 0/3  In thinly traded names, a small group of speculators or promoters can push up a stock's price with volatile, idiosyncratic moves at little c
  R19.H1: 0/3  Idiosyncratic swings in illiquid names are partly a compensation for liquidity risk that institutions demand, so they are not overpriced. In
  R19.H2: 0/3  A-share retail investors prefer low-priced shares because they look cheap and a fixed sum buys more shares and more lottery-like percentage 
  R19.H3: 1/3  Large-cap versus small-cap style rotations are set by institutional and index flows in benchmark heavyweights, and they reach the rest of th
  R19.H4: 0/3  Market-linked, institutionally priced stocks are rewarded when institutional money is winning, but when the style regime is extreme the rewa
  R19.H5: 0/3  Retail investors are feedback traders on the market as a whole: after an up day for the market they open their apps and trade more, concentr
  R19.H6: 0/3  Turnover that is high relative to the stock's own history without matching price moves is speculative churning among investors who disagree.
  R19.H7: 0/3  Brokers' and funds' risk-control rules blacklist or cap stocks that recently closed limit-down or crashed intraday, and leveraged holders ar
  R19.H8: 0/3  When breadth improves and new retail money arrives, retail buyers push stocks up during the session and large holders sell into the move, le
  R19.H9: 0/3  In liquid stocks the opening auction is where institutions trade on overnight news, so overnight gains and an overnight share of price varia
  R19.H10: 0/3  Short-term relative moves in idiosyncratic, retail-driven stocks are temporary order imbalances that liquidity providers are paid to absorb,
  R20.H1: 0/3  In thinly traded, neglected CSI 300 names a volume spike usually means a retail attention shock from news feeds, hot lists or rumours, not i
  R20.H2: 0/3  Through the disposition effect, holders who are in gains sell too early and holders who are in losses refuse to sell. So stocks trading abov
  R20.H3: 1/3  Under T+1, day-traders who already hold a stock churn it within the session, which widens its range relative to its net close-to-close moves
  R20.H4: 0/3  Turnover concentrated on a stock's relative up days marks retail feedback buying. That buying overprices a stock most when fresh retail mone
  R20.H5: 0/3  In some stocks information diffuses slowly, so weekly returns vary more than five times the daily variance (variance ratio above one) and pa
  R20.H6: 0/3  Bellwether stocks whose relative moves lead the pool are traded first by informed institutions and state-backed funds. In market sell-offs t
  R20.H7: 2/3  Idiosyncratic swings that happen on market up days come from retail speculation, which joins rallies and chases stories, and under short-sal
  R20.H8: 1/3  Weekly recurring flows, such as retail weekday habits, margin settlement and fund subscription days, hit the same stocks on the same weekday
  R20.H9: 0/3  On narrow days, when most stocks fall, or when breadth disagrees with the sign of the equal-weighted return, the move is carried by a few na
  R20.H10: 0/3  When the cap-weighted benchmark beats the equal-weighted pool, index funds, insurers and northbound money are active. A stock whose trading 
  R21.H1: 0/3  Monthly flows such as fund subscriptions, wealth-product rollovers, payroll-driven retail inflows and month-end window dressing are executed
  R21.H2: 2/3  Retail weekday habits and weekly margin and subscription cycles affect what happens during the continuous session: retail traders push the s
  R21.H3: 0/3  Retail attention to particular stocks recurs on the same weekday and the same phase of the month, because of recurring newsletters, broker r
  R21.H4: 0/3  When the market rallies, limit-chasing retail money returns to the stocks that recently sealed limit-ups and are still winning, expecting an
  R21.H5: 0/3  A relative winner with large idiosyncratic swings is a story stock that retail traders chase, and under short-sale constraints its price ris
  R21.H6: 0/3  After the opening auction, where institutions trade, retail day-traders drive intraday spikes. A stock that often trades far above its open 
  R21.H7: 0/3  The continuous session is where retail order flow dominates. When most of a stock's traded value comes on days the price rises from open to 
  R21.H8: 0/3  In stocks where turnover jumps on exactly the days with large idiosyncratic moves, volume reflects information arriving, and prices adjust e
  R21.H9: 0/3  Breadth counts how many stocks rise, which tracks broad retail sentiment, while the equal-weighted return measures how far they move. A stoc
  R21.H10: 0/3  In retail-driven names much of the daily comovement with the market is herding noise: the crowd buys or dumps everything on the same day and
  R22.H1: 0/3  Weekly recurring orders such as retail weekday habits, margin settlement and fund subscription days are often placed before the open and exe
  R22.H2: 0/3  Market-wide flows such as weekly margin settlement, ETF creation cycles and weekly fund subscriptions hit some stocks again one week after a
  R22.H3: 1/3  Recurring weekly flows are large orders, so they show up as abnormal turnover on the day they hit. Relative moves made on normal-volume days
  R22.H4: 0/3  In liquid, heavily traded names, retail feedback traders pile into yesterday's relative winners and dump losers, especially after rallies wh
  R22.H5: 0/3  Retail attention spikes such as newsletters, broker morning notes and app pushes recur on the same weekday and produce intraday spikes that 
  R22.H6: 0/3  Only some stocks have a clientele with weekly habits, such as retail day-trading groups, margin accounts that settle weekly, or products tha
  R22.H7: 0/3  When the cap-weighted benchmark beats the equal-weighted pool, institutional and index money is winning and retail speculative capital is un
  R22.H8: 0/3  Under T+1, retail traders who buy late in the session can sell only the next morning, so in their stocks late-day strength is reliably follo
  R22.H9: 0/3  Members followed mostly by slow retail investors react to swings in broad sentiment a day or two late, because their marginal traders read t
  R22.H10: 1/3  Monthly flows such as payroll-driven retail inflows, fund subscriptions, wealth-product rollovers and month-end window dressing fall on cale
  R23.H1: 0/3  Weekly recurring flows such as weekday retail habits, margin settlement and fund subscription days are about the same size across stocks. In
  R23.H2: 0/3  Monthly flows tied to calendar dates (payroll inflows, fund subscriptions, wealth-product rollovers, month-end dressing) arrive as large ord
  R23.H3: 0/3  Under T+1, day-traders who bottom-fish liquid losers can enter and exit them cheaply, and their churning shows up as wide daily ranges after
  R23.H4: 0/3  Idiosyncratic moves made on below-normal turnover are not driven by information. A thin book lets small retail orders or promoters push the 
  R23.H5: 0/3  In young listings, the holders are mostly retail and the valuation anchors are weak, so a multi-month relative run reflects speculative extr
  R23.H6: 1/3  Recurring weekly selling, from margin settlement, redemption days and retail weekday profit-taking, demands liquidity that patient buyers su
  R23.H7: 0/3  Retail attention to particular stocks recurs on the same weekday and the same calendar phase of the month, through newsletters, broker notes
  R23.H8: 0/3  When breadth sentiment deteriorates relative to its long-run baseline, leveraged retail and drawdown-constrained funds de-risk and sell what
  R23.H9: 1/3  Stocks whose close or open often deviates sharply from the session VWAP have thin call auctions that small retail orders move, which marks t
  R23.H10: 0/3  Any sharp short-term run-up, sealed limit or not, that is then given back leaves buyers trapped near the peak. They sell into every rebound 

== Expression language ==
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

== Your task (round 25) ==
Use the diagnostics: they show for which stocks, on which days and along which characteristics the model is wrong.
Propose exactly 10 hypotheses, each a market MECHANISM (who trades, what constraint or behaviour, why prices deviate
and then correct) that would explain part of the unexplained return, and 3 formulas that test it in different ways.
- Say which diagnostic pattern the hypothesis addresses, or "new" if it does not follow from them.
- Do not resubmit a rejected hypothesis with new windows; a formula that the model's features already contain will
  not pass, however good it looks alone. Interactions, conditions (a signal that only matters in some stocks or
  states), event flags, market-relative behaviour and different time scales are where new information usually is.
- Mechanisms of accepted factors can be extended, but a new formula must carry information beyond them.

Reply with a single JSON object and nothing else:
{
  "hypotheses": [
    {"id": "H1", "addresses": "which diagnostic pattern, or new", "mechanism": "two or three sentences",
      "direction": "which stocks should do better than the model expects",
      "factors": [{"name": "UPPER_CASE", "expression": "...", "how": "one sentence: how the formula tests it"}]}
  ]
}