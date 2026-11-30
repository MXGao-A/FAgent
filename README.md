<h1 align="center">FAgent</h1>

<p align="center"><b>An LLM research agent that mines formulaic alpha factors for China A-shares, evaluated on a locked
2022–2025 test period against Alpha158, random search and genetic programming at equal budget.</b></p>

<p align="center">
  <a href="https://github.com/MXGao-A/FAgent/actions/workflows/tests.yml"><img src="https://github.com/MXGao-A/FAgent/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.12-blue" alt="python">
  <img src="https://img.shields.io/badge/data-A--share%20daily%202014--2026%2C%20CSI%20300%20%2F%20CSI%201000-informational" alt="data">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="license">
</p>

<p align="center"><img src="results/figures/headline.png" width="900" alt="Test-period excess return of Alpha158 and Alpha158 plus mined factors"></p>

FAgent is an LLM factor-mining loop in plain Python (NumPy, pandas, LightGBM, no Qlib at run time). Each round the
model plans research directions, writes factors in a small expression language that cannot look ahead, and gets
back screening results computed on 2019–2021 only. Accepted factors join a library; the library is then evaluated
once, with [QuantaAlpha](https://arxiv.org/abs/2602.07085)'s protocol, on a test period the agent never saw.

The question it answers: **do factors proposed by an LLM add information that cheaper search methods do not find,
and does that survive out of sample?** The answer below depends on the market, and the repository reports both
sides.

## At a glance

| | |
|---|---|
| Data | China A-share daily bars 2014–2026 ([chenditc/investment_data](https://github.com/chenditc/investment_data), Qlib binary format), point-in-time index membership |
| Universes | CSI 300 (large caps) and CSI 1000 (small caps) |
| Labels | **1-day:** close(t+2)/close(t+1) − 1, rebalance daily · **5-day:** close(t+5)/open(t+1) − 1, rebalance every 5 days |
| Search | LLM: 30 rounds × 30 candidates (900) per market and label · controls: random search and GP with 900 candidates on CSI 300, GP with 200 per generation (1,000 so far) on CSI 1000 · screening on 2019–2021 only |
| Evaluation | QuantaAlpha's protocol, re-implemented and checked: CSRankNorm features, LightGBM (Qlib benchmark parameters), train 2016–2020, valid 2021, **test 2022-01 to 2025-12** |
| Portfolio | TopkDropout top 50 (5 swaps per day, or 10 per 5-day rebalance), trade at the next open, 5 / 15 bp costs, no trade at the price limit, excess return over the index |
| Models | LightGBM (5 seeds), Ridge and Lasso (penalty chosen on 2021) on the same features |
| Audit trail | Every prompt and model reply in `runs/`; every number in `results/metrics.json` |

## Results

### 1. Replicating QuantaAlpha

QuantaAlpha (arXiv 2602.07085) reports, on CSI 300 with 2022–2025 as test, IC 0.047, Rank IC 0.046, 4.68% annual
excess return and IR 0.65 for its mined library. FAgent's library under the same protocol on local data:

| | IC (vs rank-normalised label) | Rank IC | Excess return / yr | IR |
|---|---:|---:|---:|---:|
| QuantaAlpha, as reported | 0.047 | 0.046 | 4.68% | 0.65 |
| FAgent: Alpha158 + LLM factors (5 seeds) | 0.051 | 0.049 | 5.9% | 0.80 |
| FAgent at QuantaAlpha's budget (11 rounds) | 0.046 | 0.044 | 5.2% | 0.76 |

QuantaAlpha's custom-factor path correlates predictions with the rank-normalised label, so that is the IC shown
here; the IC against the raw label is lower (0.020) and is also in `results/metrics.json`.

### 2. CSI 300: the LLM has the highest return in every setting, but the margin is not significant

Annual excess return over CSI 300 on the test period, after costs (LightGBM: mean of 5 seeds).

| Library | 1-day LightGBM | 1-day Ridge | 1-day Lasso | 5-day LightGBM | 5-day Ridge | 5-day Lasso |
|---|---:|---:|---:|---:|---:|---:|
| Alpha158 | 2.5% | 0.2% | −2.9% | 2.1% | 4.3% | 4.3% |
| LLM factors alone | 3.8% | 5.3% | 4.7% | 4.5% | 5.2% | 5.9% |
| Random search alone | 2.1% | | | 0.6% | | |
| Genetic programming alone | 0.1% | | | 0.7% | | |
| **Alpha158 + LLM factors** | **5.9%** | **5.7%** | **6.5%** | **5.3%** | **8.0%** | **7.8%** |
| Alpha158 + random-search factors | 4.3% | 4.0% | 4.2% | 2.4% | 6.8% | 7.5% |
| Alpha158 + GP factors | 1.7% | 2.5% | −4.5% | 1.8% | 2.6% | 4.9% |

Alpha158 + LLM factors is best in all six cells. Rank IC rises from 0.034 (Alpha158) to 0.049; random search reaches
0.036 and GP 0.033. With 900 candidates, GP finds almost nothing that survives the 2022–2025 period in large caps.

The return gaps are not statistically significant, though. Paired on daily excess returns (mean of 5 seeds,
Newey–West standard errors, `python -m fagent significance`), Alpha158 + LLM factors beats Alpha158 by +3.4% a year
(t = 1.37), Alpha158 + random-search factors by +1.6% (t = 0.73) and Alpha158 + GP factors by +4.2% (t = 1.65).
Four years of daily data cannot separate gaps of this size from noise; the consistent direction across six settings
is suggestive, not proof. On CSI 1000 the LLM-vs-GP gap is +0.4% (t = 0.19).

### 3. CSI 1000: much more alpha, and cheap search is about as good

| Library | 1-day LightGBM | 1-day Ridge | 1-day Lasso | 5-day LightGBM | 5-day Ridge | 5-day Lasso |
|---|---:|---:|---:|---:|---:|---:|
| QuantaAlpha's 20 seed factors | 10.9% | 3.8% | 3.3% | 10.9% | 3.9% | 7.5% |
| Alpha158 | 13.9% | 9.8% | 7.7% | 12.1% | 7.6% | 6.9% |
| LLM factors alone | 12.3% | 7.0% | 6.3% | 11.8% | 5.3% | 7.8% |
| GP factors alone (1,000 candidates) | 14.9% | 10.1% | 11.7% | 12.0% | 9.5% | 7.8% |
| Alpha158 + LLM factors | **15.3%** | 7.5% | 7.7% | 12.6% | 11.1% | 11.9% |
| Alpha158 + GP factors | 14.9% | **13.1%** | **12.1%** | **13.4%** | **11.2%** | **14.4%** |

- The LLM library has the highest Rank IC throughout (0.065 vs 0.062 for GP on the 1-day label, 0.072 vs 0.064 on
  the 5-day label), but this does not turn into more return: GP wins 5 of the 6 cells.
- On the 5-day label, libraries containing LLM factors have larger drawdowns (about −18% vs −12%), which suggests
  exposure to volatile small caps that the screening does not control.
- LightGBM beats the linear combiners by 3–6 points here; on CSI 300 the gap is small.

### 4. What this means

- **Where signals are scarce (large caps), the LLM's factors look most useful**: they raise Rank IC from 0.034 to 0.049
  and lead on return in every setting, although no single return gap is significant.
- **Where signals are plentiful (small caps), brute-force search is enough**, and the LLM's factors need risk
  control. A long-only CSI 1000 portfolio makes 12–15% a year over the index after costs here, not 20%.
- **Decile analysis explains why long-only returns lag the IC.** On CSI 1000 (1-day label) the lowest-scored 10% of
  stocks trail the index by about 40% a year, while the top 10% beat it by only 8–14%. Most of the predictive power
  is in avoiding losers, which a long-only portfolio cannot fully use.

### 5. Portfolio size: chosen on validation, it does not reliably beat the default

`python -m fagent portfolio` re-runs the backtest for top-k portfolios (k = 1 … 200) and score deciles on both the
2021 validation year and the test period, from saved predictions of every library and seed;
`python -m fagent select-k` ([output](results/portfolios/selection.md)) measures how well validation predicts test
and picks k from validation only, with a rule fixed in advance: seed-averaged validation IR, smoothed across
neighbouring k, minus 0.5 × its spread across seeds.

| Setting | Spearman of validation vs test IR (all cells) | same, within one k ≤ 30 | k chosen on validation (all libraries) | test excess / yr at that k | at k = 50 |
|---|---:|---:|---:|---:|---:|
| CSI 1000, 1-day | 0.38 | −0.28 … −0.01 | 30 | 14.7% (IR 1.48) | 14.2% (IR 1.53) |
| CSI 1000, 5-day | 0.34 | −0.18 … 0.09 | 200 | 10.6% (IR 1.29) | 12.4% (IR 1.23) |
| CSI 300, 1-day | 0.45 | −0.13 … 0.15 | 50 | 2.9% (IR 0.42) | 2.9% (IR 0.42) |
| CSI 300, 5-day | 0.15 | −0.10 … 0.30 | 100 | 3.2% (IR 0.57) | 2.5% (IR 0.33) |

Validation only says "do not hold very few stocks": among portfolios of the same size up to 30 names, a good 2021
says nothing about 2022–2025. Across the four settings the k it picks beats the default 50 once (CSI 300, 5-day), roughly ties twice and loses once (CSI 1000, 5-day), and the "about 20% with 20
holdings" seen when browsing the test period is not something validation would have chosen. FAgent therefore keeps
the fixed top-50 portfolio and does not tune k.

Compounding instead of summing the daily excess returns changes little: Alpha158 + LLM factors on CSI 1000 (1-day)
earns 16.0% a year compounded vs 15.3% summed, 82% over the four test years; the ranking of libraries is unchanged.

### 6. Marginal-value screening: a handful of LLM factors carries the gain

The library rule above judges each candidate alone (single-factor IC, correlation < 0.7 with every library factor).
A factor can pass it and still add little to a model that already has Alpha158, because its information is spread
over many Alpha158 features. `python -m fagent marginal` ([code](fagent/marginal.py)) replays the candidates that
passed the single-factor screen with a direct test of the increment, on 2019-2021 only: each candidate's daily rank
is regressed on Alpha158's principal components (90% of the cross-sectional variance, about 25 components) and on
the factors accepted so far; a candidate joins if the residual's correlation with the next return ("residual IC")
has its sign in all three years and averages at least 0.005 (**marginal**) or 0.01 (**strict**). No LLM is called.
The 0.01 threshold was set first; it accepts nothing from random search or GP on CSI 300, so 0.005 was added
from the 2019-2021 distribution. Neither looked at the test period, but reporting two variants is itself a
choice, which the significance tests below account for only partly.

| Setting | LLM: candidates → original rule / marginal / strict | GP | Random |
|---|---|---|---|
| CSI 300 (searched on 1-day) | 182 → 49 / 9 / 4 | 70 → 13 / 3 / 0 | 43 → 24 / 4 / 0 |
| CSI 1000, 1-day | 266 → 135 / 13 / 3 | 209 → 54 / 13 / 2 | – |
| CSI 1000, 5-day | 304 → 185 / 34 / 8 | 170 → 79 / 26 / 9 | – |

Most accepted factors are explained by Alpha158: the median residual IC is about 0.003 against a raw 0.02. The LLM's
advantage is in the tail: on CSI 300, 51 of its candidates have a residual IC above 0.005, against 10 for random
search and 6 for GP.

Test period, LightGBM, Alpha158 plus the accepted factors, annual excess return (mean ± std over 5 seeds):

| Library | CSI 300 1-day | CSI 300 5-day | CSI 1000 1-day | CSI 1000 5-day |
|---|---:|---:|---:|---:|
| Alpha158 | 2.5% ± 0.6% | 2.1% ± 0.7% | 13.9% ± 1.2% | 12.1% ± 0.8% |
| + LLM, original rule | 5.9% ± 0.7% | 5.3% ± 1.1% | 15.3% ± 0.7% | 12.6% ± 1.5% |
| + LLM, marginal | 5.2% ± 1.3% | 4.6% ± 0.4% | 15.1% ± 1.2% | 13.6% ± 2.1% |
| **+ LLM, strict** | 5.5% ± 0.9% | 2.1% ± 2.9% | **17.0% ± 0.9%** | **16.3% ± 0.8%** |
| + GP, original rule | 1.7% ± 0.9% | 1.8% ± 1.0% | 14.9% ± 0.9% | 13.4% ± 1.9% |
| + GP, marginal | 2.7% ± 1.2% | 1.1% ± 1.3% | 13.1% ± 1.0% | 13.2% ± 0.9% |
| + GP, strict | – | – | 13.7% ± 1.4% | 12.9% ± 1.1% |
| + random, marginal | 3.4% ± 1.2% | 2.8% ± 0.7% | – | – |

- On CSI 1000 the 3-8 strict LLM factors add 3-4 points over Alpha158 on both labels, more than the 135-185 factors
  of the original rule; GP's apparent edge on CSI 1000 disappears once only new information counts.
- The strict CSI 300 factors were screened on the 1-day label and fail on the 5-day label (seeds from −1.2% to
  7.4%): a strict threshold picks factors that fit the setting they were screened on.
- The CSI 1000 strict factors are classic anomalies, e.g. low idiosyncratic volatility, small overnight gaps, intraday
  minus overnight return, time spent far below the 60-day high.

Paired tests ([results/significance_marginal.md](results/significance_marginal.md), Newey-West, Holm over 32 tests):
the strict LLM library's Rank IC gain over Alpha158 is significant in all four settings (Holm p ≤ 0.004); its excess
return gains on CSI 1000 (+3.2 and +4.2 points a year, t 2.7 and 2.6) and over GP's strict library (t 2.4 and 2.0) are
significant one at a time but not after the correction for 32 tests.

Without Alpha158 (the 20 seed factors plus the accepted ones), the full LLM library has the highest Rank IC of every
method in all four settings (CSI 300 1-day: 0.049 vs 0.034 for Alpha158's 158 features), and on CSI 1000 5-day the
20 seeds plus the 8 strict factors earn 15.1% ± 0.5%, above Alpha158 alone. On CSI 300, small libraries' returns do
not follow their Rank IC (the 20 seeds alone earn 3.8-5.0%), so only Rank IC is informative there.

### 7. Robustness: walk-forward training and linear models

Walk-forward (`--model lgb_rolling`, `ridge_rolling`, `lasso_rolling`): one model per test year, trained on 2016 to
the end of year Y-2, early-stopped (or penalty chosen) on Y-1, embargo between blocks. Annual excess return, LightGBM
seed 42 only:

| Setting | Library | LightGBM one-shot / walk-forward | Ridge one-shot / walk-forward | Lasso one-shot / walk-forward |
|---|---|---|---|---|
| CSI 300 1d | Alpha158 | 1.7% / 3.1% | 0.2% / -1.2% | -2.9% / 1.5% |
| CSI 300 1d | Alpha158 + LLM | 6.1% / 5.8% | 5.7% / 6.0% | 6.5% / 4.6% |
| CSI 300 1d | Alpha158 + Random | 4.1% / 4.9% | 4.0% / 2.7% | 4.2% / 5.5% |
| CSI 300 1d | Alpha158 + GP | 0.1% / 3.8% | 2.5% / -0.1% | -4.5% / 3.2% |
| CSI 300 5d | Alpha158 | 3.0% / 4.9% | 4.3% / 3.7% | 4.3% / 3.0% |
| CSI 300 5d | Alpha158 + LLM | 4.8% / 5.1% | 8.0% / 7.4% | 7.8% / 8.6% |
| CSI 300 5d | Alpha158 + Random | 3.4% / 3.5% | 6.8% / 5.9% | 7.5% / 5.9% |
| CSI 300 5d | Alpha158 + GP | 0.9% / 1.9% | 2.6% / 5.2% | 4.9% / 4.4% |
| CSI 1000 1d | Alpha158 | 13.8% / 14.3% | 9.8% / 5.8% | 7.7% / 5.2% |
| CSI 1000 1d | Alpha158 + LLM | 15.6% / 15.5% | 7.5% / 5.6% | 7.7% / 9.8% |
| CSI 1000 1d | Alpha158 + GP | 15.9% / 14.3% | 13.1% / 8.5% | 12.1% / 10.3% |
| CSI 1000 5d | Alpha158 | 11.5% / 13.8% | 7.6% / 10.4% | 6.9% / 7.5% |
| CSI 1000 5d | Alpha158 + LLM | 11.0% / 12.4% | 11.1% / 10.3% | 11.9% / 11.0% |
| CSI 1000 5d | Alpha158 + GP | 10.8% / 13.1% | 11.2% / 4.8% | 14.4% / 11.5% |
Walk-forward training helps Alpha158, random search and GP by 1-3 points under LightGBM and leaves the LLM library
roughly unchanged, so part of the LLM's one-shot lead came from the other libraries decaying faster under a model
fitted once. With linear models the LLM library leads more clearly (e.g. CSI 300 5-day Ridge 7.4% vs 3.7%): a linear
model cannot build the non-linear combinations itself and depends more on the inputs. Linear models are far weaker
than LightGBM on CSI 1000. One seed per walk-forward cell: differences of 1-2 points are within noise.

## How it works

```
 round 1: diversified planning (10 directions)        later rounds: explore 4 · mutate 3 · crossover 3
          │                                                        │
          ▼                                                        ▼
 ┌──────────────────────┐   ┌──────────────────────────┐   ┌───────────────────────────────────────────────┐
 │ LLM: hypothesis +    │──▶│ parse in a whitelisted   │──▶│ screen on 2019-2021: |IC| ≥ 0.015, same sign  │
 │ 3 factors per        │   │ expression language      │   │ each year, top-quintile (long-side) excess > 0│
 │ direction            │   │ (no look-ahead possible) │   │ max |corr| with library < 0.7, family cap 4   │
 └──────────▲───────────┘   └──────────────────────────┘   └──────────────────────┬────────────────────────┘
            │       family table of the library + every number the screen used    │
            └──────────────────────────────────────────────────────────────────────┘
```

- **Expression language** ([`fagent/dsl.py`](fagent/dsl.py)): price-volume fields plus derived context fields
  (board-specific limit-up/limit-down flags, suspension, listing age, market return and breadth, index return),
  named time-series and cross-sectional operators, integer windows only. A test scrambles all data after day *t*
  and checks that nothing up to *t* changes.
- **Screening** ([`fagent/screening.py`](fagent/screening.py)) and **search** ([`fagent/search/`](fagent/search)),
  following QuantaAlpha's diversified planning and orthogonal mutation, with three additions that came from
  diagnosing earlier versions: factor *families* (|corr| ≥ 0.5 with a family's
  first member, at most 4 per family) so one template cannot flood the library; a *long-side* check, because a
  long-only top-50 portfolio needs factors that pick winners, not only losers; and a compact family table as memory.
- **Controls at equal budget**: random expressions from the same grammar, and genetic programming
  (tournament selection, subtree crossover and mutation, 200 candidates per generation, gplearn-sized), screened by
  the same rules.
- **Evaluation** ([`fagent/model.py`](fagent/model.py), [`fagent/evaluate.py`](fagent/evaluate.py)): QuantaAlpha's
  processors (Fillna → ProcessInf → CSRankNorm, labels re-ranked within each day on learn segments), LightGBM with
  their parameters and early stopping on 2021, and their TopkDropout backtest. Ridge and Lasso use the same features.
  `Workspace` refuses to return test-period data until the final evaluation unlocks it.
- **Settings** ([`fagent/config.py`](fagent/config.py)): every period, threshold and size in one file.

## Quick start

```bash
pip install -r requirements.txt
python -m pytest -q                 # tests, a few seconds
python -m fagent demo               # offline end-to-end run on synthetic data
jupyter notebook notebooks/walkthrough.ipynb   # the whole pipeline step by step (Chinese commentary)
```

With data in `~/.qlib/qlib_data/cn_data_recent` (download link in `fagent/data.py`):

```bash
# search (LLM arm: write the prompt, get a reply from any chat model, record it; or `auto` through an API)
python -m fagent mine init    --run runs/csi1000_1d/llm --pool csi1000 --horizon 1d --method llm
python -m fagent mine prompt  --run runs/csi1000_1d/llm
python -m fagent mine respond --run runs/csi1000_1d/llm --file reply.txt
python -m fagent mine init    --run runs/csi1000_1d/gp --pool csi1000 --horizon 1d --method gp \
    --per-round 200 --all-fields --screen-end 2021-12-31
python -m fagent mine gp      --run runs/csi1000_1d/gp --rounds 5

# final evaluation (unlocks the test period) and analyses
python -m fagent evaluate --pool csi1000 --horizon 1d                 # LightGBM, 5 seeds, every library
python -m fagent evaluate --pool csi1000 --horizon 1d --model ridge
python -m fagent summary
python -m fagent portfolio --pool csi1000 --horizon 1d
python -m fagent select-k
python -m fagent significance

# marginal-value screening (no LLM calls) and robustness checks
python -m fagent marginal --pool csi1000 --horizon 1d                      # threshold 0.005
python -m fagent marginal --pool csi1000 --horizon 1d --min-ic 0.01 --tag strict
python -m fagent evaluate --pool csi1000 --horizon 1d --libs "Alpha158 + LLM (marginal, strict)"
python -m fagent significance --marginal
python -m fagent evaluate --pool csi1000 --horizon 1d --model lgb_rolling --seeds 42   # walk-forward
python -m fagent evaluate --pool csi1000 --horizon 1d --model ridge_rolling
```

## Repository layout

```
fagent/
  config.py              every fixed setting: periods, targets, screening rules, search size
  data.py                reads the Qlib binary files; derived fields (price limits, suspension, market state)
  dsl.py                 expression language: parser, whitelist, operators (no look-ahead possible)
  factor_sets.py         Alpha158 and QuantaAlpha's 20 seed factors
  workspace.py           sample table, prediction target, time segments, test lock, IC
  screening.py           does one candidate qualify? (validity, stability, strength, long side)
  search/
    arm.py               an arm's library and ledger; one round: screen, correlation and family checks, accept
    llm.py               the prompt and how the model's reply becomes proposals
    generators.py        random-search and genetic-programming proposals
  marginal.py            marginal-value screening: replay candidates against Alpha158's principal components
  model.py               features, LightGBM, Ridge / Lasso (one-shot and walk-forward), test metrics
  backtest.py            TopkDropout portfolio with A-share frictions
  evaluate.py            library registry, final evaluation, stored predictions
  analysis/              summary tables, portfolio size and deciles, significance tests
  mine.py, demo.py, llm_client.py, __main__.py   command line, offline demo, optional LLM API client
notebooks/walkthrough.ipynb   step-by-step tour of the pipeline (Chinese)
runs/                    the searches (audit trail: state, ledger, every prompt and verbatim model reply)
  csi300_1d/{llm,random,gp}       CSI 300, 1-day label
  csi1000_1d/, csi1000_5d/        CSI 1000; random_unfinished/ was stopped early and never evaluated
results/
  metrics.json           every evaluation (key: data|universe|horizon|library|model|seed)
  portfolios/            top-k and decile analyses, selection.md
  significance.md, significance_marginal.md, figures/
docs/学习指南.md         study guide in Chinese
archive/                 earlier versions: code, searches, results, pre-registrations (archive/README.md)
```

## Status and limitations

- **One search per arm and market.** Seed variation covers the model, not the search. On CSI 1000 the GP library
  used here is cut at 1,000 candidates, matching the LLM's 900; GP was continued further but those larger libraries
  were not evaluated.
- **The test period has been used.** It was locked during every search, but these results have now been read many
  times, so any design change judged on them is no longer strictly out of sample. The current libraries have not been evaluated after 2025
  (an earlier version's libraries were, see `archive/`), so 2026 data remains available as a later check.
- **The validation year is short.** 2021 alone early-stops LightGBM and picks the linear penalty, and 2021 is also
  one of the three screening years. One year is too short to tune anything at the portfolio level, so the portfolio
  is fixed at 50 holdings.
- **Two marginal thresholds are reported.** 0.01 was set first and 0.005 added from the screening-period
  distribution; neither used the test period, but reporting both is a choice. The strict CSI 300 factors were
  screened on the 1-day label and fail on the 5-day label.
- **Walk-forward results use one LightGBM seed**; differences of 1-2 points between those cells are within noise.
- **Screening touches the first days of 2022.** The labels of the last 1-2 trading days of 2021 (4-5 for the 5-day
  label) use prices from early January 2022; the effect is in the third decimal of a yearly Rank IC (see
  `runs/README.md`). A gap of a few days between periods would remove it.
- **Training-data contamination cannot be ruled out**: the model's training data overlaps 2022–2025. No test data is
  ever shown, but general knowledge of what worked may leak in. This affects every LLM factor-mining study on
  historical data.
- **Backtest simplifications** (as in QuantaAlpha / Qlib): one ±9.5% price-limit rule for all boards, no slippage or
  market impact, excess return without hedging cost, annualised by summing daily excess returns × 238.
- **Data** is community-collected; `vwap` is approximated where missing.
- **How the model was called.** Replies came from stateless calls to Claude (Anthropic) made inside a Claude session,
  one per round, each seeing only that round's prompt. The code was written with Claude as a coding assistant.

## References

- QuantaAlpha, arXiv:2602.07085, <https://github.com/QuantaAlpha/QuantaAlpha> (protocol and seed factors re-implemented in `fagent/model.py` and `fagent/factor_sets.py`)
- Microsoft RD-Agent, <https://github.com/microsoft/RD-Agent>; R&D-Agent-Quant, arXiv:2505.15155 (2025)
- *AlphaAgent: LLM-Driven Alpha Mining with Regularized Exploration*, arXiv:2502.16789 (2025)
- Yang et al., *Qlib: An AI-oriented Quantitative Investment Platform*, arXiv:2009.11189 (2020)
- gplearn, <https://github.com/trevorstephens/gplearn>

## License

MIT © Mingxian Gao
