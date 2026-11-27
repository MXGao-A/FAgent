# FAgent v2 — pre-registered evaluation plan

Written and committed **before** any data from 2022 onward (gate, test, clean windows) was looked at for any
search arm. The search (LLM, random, GP; 1-day and 5-day labels; CSI 300) used only 2008–2021.

## What is evaluated

For each label horizon h ∈ {1 day, 5 days}, these factor libraries, frozen as they stand in `runs_v2/*/state.json`:

| Library | Contents |
|---|---|
| Alpha158 | the 158 Alpha158 factors (baseline) |
| + LLM | Alpha158 + factors accepted by the LLM arm |
| + Random | Alpha158 + factors accepted by the random-search arm |
| + GP | Alpha158 + factors accepted by the genetic-programming arm |
| LLM only | the LLM arm's mined factors alone (for comparison with papers that combine mined factors only) |

## How

- Combiners: (1) **ridge** — the model used for every decision during the search, λ as chosen on validation at
  initialisation; (2) **LightGBM**, Qlib/RD-Agent parameters but learning rate 0.05, 5 seeds averaged. Both are fitted
  on 2008–2018 (every training day) and early-stopped / tuned on 2019–2021 exactly as during the search. No refit
  on later data.
- Windows: **gate** 2022 (hidden from the search), **test** 2023-01-01 – 2026-06-30 (main result),
  **clean** 2026-07-01 – 2026-11-27 (after the LLM's knowledge cutoff; IC only is the headline there, since ~100 days
  is too short for portfolio statistics).
- Signal metrics: daily IC, Rank IC, ICIR, Rank ICIR; Rank IC by calendar year; size-neutral Rank IC (score
  residualised each day on the rank of log 20-day average traded value).
- Portfolio (CSI 300 members, benchmark CSI 300 index, 5 bp buy / 15 bp sell, no trading when suspended or at the
  ±limit): h = 1 → daily top-50 / drop-5; h = 5 → rebalance every 5 trading days, top-50 / drop-10. Reported:
  annualised excess return after costs (ARR), information ratio, maximum drawdown, turnover.
- Transfer: the CSI 300-mined libraries evaluated unchanged on CSI 500 (benchmark SH000905) and CSI 1000
  (SH000852) with the ridge combiner (refitted on that universe's 2008–2018 data, λ unchanged).

## Primary hypothesis and success criteria (decided now)

- **H1 (primary):** for h = 1 and the ridge combiner, + LLM has higher test Rank IC than Alpha158. Tested with a
  paired t-test on daily Rank IC differences, Newey–West standard errors (10 lags), one-sided α = 0.05.
- **H2:** + LLM beats + Random and + GP on test Rank IC (same test).
- Secondary: the same comparisons for h = 5, for LightGBM, for ARR, for the clean window and for transfer.
- Multiple testing: Holm correction across all reported paired Rank IC comparisons; the number of comparisons is
  reported with the results. Deflated Sharpe ratio for the + LLM portfolios, with the number of configurations
  evaluated as the trial count.
- Everything is reported whatever the outcome; nothing is re-run on the test windows with changed settings.
