<h1 align="center">FAgent</h1>

<p align="center"><b>An LLM research agent that mines formulaic alpha factors for China A-shares, evaluated on a locked
2022–2025 test period against Alpha158 and genetic programming at equal budget.</b></p>

<p align="center">
  <a href="https://github.com/MXGao-A/FAgent/actions/workflows/tests.yml"><img src="https://github.com/MXGao-A/FAgent/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.12-blue" alt="python">
  <img src="https://img.shields.io/badge/data-A--share%20daily%202014--2026%2C%20CSI%20300%20%2F%20CSI%201000-informational" alt="data">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="license">
</p>

FAgent is an LLM factor-mining loop in plain Python (NumPy, pandas, LightGBM, no Qlib at run time). Each round the
model plans research directions, writes factors in a small expression language that cannot look ahead, and gets
back screening results computed on 2019–2021 only. A factor joins the library only if it adds information beyond
Alpha158 and the factors already accepted; the library is then evaluated
once, with [QuantaAlpha](https://arxiv.org/abs/2602.07085)'s protocol, on a test period the agent never saw.

The question it answers: **do factors proposed by an LLM add information that cheaper search methods do not find,
and does that survive out of sample?** In this study, yes for predictive power: the LLM's factors raise test Rank IC
over Alpha158 in all four settings (significant in three after correction), while GP's do not. The return gains
(+0.5 to +2.8 points a year) point the same way but are not significant.

## At a glance

| | |
|---|---|
| Data | China A-share daily bars 2014–2026 ([chenditc/investment_data](https://github.com/chenditc/investment_data), Qlib binary format), point-in-time index membership |
| Universes | CSI 300 (large caps) and CSI 1000 (small caps) |
| Labels | **1-day:** close(t+2)/close(t+1) − 1, rebalance daily · **5-day:** close(t+5)/open(t+1) − 1, rebalance every 5 days |
| Search | LLM: 30 rounds × 30 candidates (900) per universe and label · control: GP with 900 candidates on CSI 300 and 1,000 on CSI 1000 · screening on 2019–2021 only, marginal-value rule against Alpha158 |
| Evaluation | QuantaAlpha's protocol, re-implemented and checked: CSRankNorm features, LightGBM (Qlib benchmark parameters), train 2016–2020, valid 2021, **test 2022-01 to 2025-12** |
| Portfolio | TopkDropout top 50 (5 swaps per day, or 10 per 5-day rebalance), trade at the next open, 5 / 15 bp costs, no trade at the price limit, excess return over the index |
| Models | LightGBM (5 seeds), Ridge and Lasso (penalty chosen on 2021) on the same features |
| Audit trail | Every prompt and model reply in `runs/`; every number in `results/metrics.json` |

## Study 3: six mining years, cluster-level redundancy, model-based stop (CSI 300, 1-day)

Studies 1 and 2 showed (on the test period, so this design is not an out-of-sample test of itself) that loose
acceptance gives LightGBM more to work with than strict gates, and that acceptance counts do not tell when the model
stops improving. Study 3 ([`fagent/study3`](fagent/study3)), thresholds fixed before round 1:

- **Mining 2016–2021** on data that end on 2021-12-31; no separate validation period; test 2022–2025 once.
- **Accept**: single-factor Rank IC with one sign in each of the six years and mean |IC| ≥ 0.015; |corr| < 0.7 with the
  first principal component of every cluster of Alpha158 + accepted factors (average-linkage clustering on
  1 − |corr|, cut at 0.5), which catches a factor that copies a *group* of features; at most 4 per family.
  Passing candidates join in order of residual IC against cross-fitted LightGBM; accepted factors are tuned towards
  higher residual IC under the same gates.
- **Stop**: the mean cross-fitted (by year) LightGBM Rank IC over the six years has not set a new best for 5 rounds;
  the final library is the best round's.
- **Final model**: rounds from early stopping on 2021 (trained on 2016–2020), then trained on 2016–2021; the same for
  Alpha158 alone; 5 seeds.

17 rounds, 510 candidates; stopped at round 17 and kept the 51 factors of round 12 (mining model IC 0.047 → 0.061).

| Test 2022–2025, 5 seeds | Factors | Rank IC | IC (ranked label) | Excess / yr | IR | Max drawdown |
|---|---:|---:|---:|---:|---:|---:|
| Alpha158 | 158 | 0.0344 | 0.0366 | 3.9% ± 0.9% | 0.61 | −11.8% |
| **Alpha158 + study 3** | 209 | **0.0450** | **0.0471** | **6.3% ± 0.9%** | **0.84** | −16.9% |

Paired Newey–West tests on the daily series: Rank IC +0.0106 (t 2.86, p 0.004), excess +2.4 points a year (t 0.91,
p 0.37). The Rank IC gain is significant; the return gain points the same way in every seed (lowest 4.7% against the
baseline's highest 5.0%) but is not significant over four years. The drawdown is larger.

## Study 2: a search guided by where the model is wrong (CSI 300, 1-day)

Study 1 measured a candidate's increment with a linear model, while the predictions come from LightGBM; the two
disagree. Study 2 measures it with the model itself ([`fagent/study2`](fagent/study2)):

1. **Split**: mining 2016–2019 (the mining workspace is built from data that end on 2019-12-31), validation
   2020–2021, test 2022–2025, with an embargo of `days + 1` trading days between blocks.
2. **Errors**: LightGBM on Alpha158 plus the accepted factors, cross-fitted by year inside 2016–2019; on each day the
   part of the ranked return that its out-of-sample prediction does not explain is the *unexplained return*.
3. **Clues**: the LLM sees where the model is weak (by liquidity, volatility, recent return, market state) and which
   simple descriptors correlate with the unexplained return, and proposes 10 mechanisms × 3 formulas per round.
4. **Accept**: correlation with the unexplained return of one sign in each of the four years, mean ≥ 0.005,
   correlation < 0.7 with accepted factors; strongest first, each acceptance removed before the next is tested; the
   model is refitted every round.
5. **Tune**: a short genetic search over each accepted factor's windows, smoothers and fields (same criterion; kept
   only if ≥ 10% better).
6. **Stop**: when the mean out-of-sample model Rank IC over the mining years has not set a new best for 5 rounds; the
   final library is the best round's. (This rule was added after round 18, when factors kept being accepted while the
   model stopped improving; it uses mining data only.)
7. **Check**: validation 2020–2021, then the test period once (the code refuses a second test run).

| | Factors | Mining 2016–19 (model IC, out of sample by year) | Validation 2020–21 Rank IC / excess | **Test 2022–25 Rank IC / excess / IR** |
|---|---:|---:|---:|---:|
| Alpha158 | 158 | 0.050 | 0.042 / 7.3% | 0.0353 / 2.9% / 0.45 |
| Alpha158 + study 2 | 209 | 0.067 | 0.048 / 8.5% | **0.0407 / 4.5% / 0.56** |

25 rounds, 750 candidates; the search stopped at round 25 and kept the 51 factors of round 20 (36 of them tuned).
LightGBM, 5 seeds, both libraries trained on 2016–2019 and early-stopped on 2020–2021. Paired Newey–West tests on the
test period: Rank IC +0.0054 (t 1.46, p 0.14), excess +1.6 points a year (t 0.59): the direction holds in validation
and test, but neither difference is significant on its own. The gain shrinks from mining (+0.017) to validation
(+0.006) and test (+0.005), the expected cost of selecting factors on the mining years. These numbers are not
directly comparable with study 1 or QuantaAlpha, whose models train on 2016–2020.

## Results (study 1)

The library rule is the **marginal-value rule**, applied live during every search: a candidate that passes the
single-factor screen joins only if it carries information that Alpha158 and the factors accepted before it do not
(details under *How it works*). Each universe and label has its own LLM and GP search; random search was dropped. The
earlier study with a correlation rule is archived (`archive/original_rule_runs`, `archive/original_rule_results`,
branch `original-rule`) and summarised at the end of this section.

### 1. What the searches found

| Setting | LLM: candidates → accepted | GP: candidates → accepted | last LLM acceptance |
|---|---|---|---|
| CSI 300, 1-day | 900 → 11 | 900 → 2 | round 24 |
| CSI 300, 5-day | 900 → 26 | 900 → 9 | round 30 |
| CSI 1000, 1-day | 900 → 18 | 1,000 → 10 | round 29 |
| CSI 1000, 5-day | 900 → 25 | 1,000 → 16 | round 24 |

LLM searches ran 30 rounds of 30 candidates; GP ran 30 generations of 30 on CSI 300 and 5 of 200 on CSI 1000. Accepted
factors are added to QuantaAlpha's 20 seed factors to form the searched library. The strongest accepted LLM factors
(residual IC on 2019–2021) are mostly classic anomalies written in new ways: on CSI 1000 5-day, idiosyncratic
volatility after a rolling market beta, the 250-to-60-day momentum gap, correlation with the index, and a count of
limit-up days over a year; on CSI 300 1-day, the 120-day mean of the daily return rank and correlation with market
breadth.

### 2. Test period: the LLM's factors add to Alpha158 in all four settings

<p align="center"><img src="results/figures/headline.png" width="900" alt="Test Rank IC and excess return of Alpha158, Alpha158 + LLM factors and Alpha158 + GP factors"></p>

LightGBM, mean ± std over 5 seeds, test 2022-01 to 2025-12, top-50 portfolio after costs.

| Setting | Library | Test Rank IC | Excess return / yr | IR | Max drawdown |
|---|---|---:|---:|---:|---:|
| CSI 300, 1-day | Alpha158 | 0.0337 | 2.5% ± 0.6% | 0.38 | −14.4% |
| | **Alpha158 + LLM** (+11) | **0.0413** | **3.0% ± 0.7%** | **0.43** | −15.6% |
| | Alpha158 + GP (+2) | 0.0338 | 2.2% ± 1.3% | 0.35 | −14.3% |
| CSI 300, 5-day | Alpha158 | 0.0251 | 2.1% ± 0.7% | 0.31 | −19.6% |
| | **Alpha158 + LLM** (+26) | **0.0459** | 3.2% ± 1.3% | 0.42 | −18.3% |
| | Alpha158 + LLM mined on 1-day (+11) | 0.0354 | **4.6% ± 1.4%** | **0.58** | −16.4% |
| | Alpha158 + GP (+9) | 0.0265 | 2.0% ± 1.5% | 0.32 | −11.8% |
| CSI 1000, 1-day | Alpha158 | 0.0593 | 13.9% ± 1.2% | 1.52 | −9.0% |
| | **Alpha158 + LLM** (+18) | **0.0627** | **14.5% ± 1.3%** | **1.76** | −9.7% |
| | Alpha158 + GP (+10) | 0.0611 | 14.5% ± 1.5% | 1.70 | −11.8% |
| CSI 1000, 5-day | Alpha158 | 0.0658 | 12.1% ± 0.8% | 1.23 | −10.7% |
| | **Alpha158 + LLM** (+25) | **0.0728** | **14.9% ± 1.2%** | **1.52** | −10.8% |
| | Alpha158 + GP (+16) | 0.0655 | 11.0% ± 1.2% | 1.14 | −10.6% |

- **Rank IC.** Adding the LLM's factors raises test Rank IC in every setting, by 0.003 to 0.021 (CSI 300 5-day:
  0.025 → 0.046). GP's factors change it by at most 0.002.
- **Return.** Alpha158 + LLM has the highest or equal-highest excess return and IR in every setting, by +0.5 to +2.8
  points a year over Alpha158; GP's factors add nothing on average (−1.1 to +0.7 points).
- **Small libraries.** Without Alpha158, the 31 factors of the CSI 300 1-day LLM library reach a Rank IC of 0.040,
  above Alpha158's 158 (0.034); the GP library (22 factors) reaches 0.019, the same as the 20 seeds alone.

### 3. What is significant

Paired tests on the daily series of the test period (mean of 5 seeds, Newey–West standard errors with 10 lags, Holm
correction over all 28 tests; [results/significance.md](results/significance.md)):

| Setting | LLM − Alpha158, Rank IC | LLM − Alpha158, excess / yr | LLM − GP, Rank IC | LLM − GP, excess / yr |
|---|---|---|---|---|
| CSI 300, 1-day | +0.0076 (t 3.50, Holm p 0.013) | +0.5% (t 0.24) | +0.0075 (t 3.47, Holm p 0.013) | +0.8% (t 0.40) |
| CSI 300, 5-day | +0.0208 (t 3.21, Holm p 0.033) | +1.1% (t 0.62) | +0.0194 (t 2.86, Holm p 0.098) | +1.2% (t 0.44) |
| CSI 1000, 1-day | +0.0034 (t 3.17, Holm p 0.036) | +0.7% (t 0.35) | +0.0016 (t 1.43) | 0.0% (t 0.00) |
| CSI 1000, 5-day | +0.0070 (t 2.81, Holm p 0.110) | +2.8% (t 1.48) | +0.0073 (t 3.59, Holm p 0.009) | +4.0% (t 2.17, p 0.030) |

- The Rank IC gain of the LLM's factors over Alpha158 is significant after correction in three of four settings
  (p before correction ≤ 0.005 in all four); none of GP's changes is.
- No excess-return difference survives the correction. Four years of daily returns cannot separate gaps of 1–3
  points a year from noise; the largest, LLM over GP on CSI 1000 5-day (+4.0 points), has p = 0.03 before correction.

### 4. Compared with the archived study (correlation rule)

The first study accepted any candidate that passed the single-factor screen and had correlation below 0.7 with every
library factor; marginal value was only checked afterwards, by replaying the candidates. Test excess return,
LightGBM, Alpha158 plus the mined factors:

| Library | CSI 300 1-day | CSI 300 5-day | CSI 1000 1-day | CSI 1000 5-day |
|---|---:|---:|---:|---:|
| Alpha158 | 2.5% | 2.1% | 13.9% | 12.1% |
| Archived: LLM, correlation rule (49–185 factors) | 5.9% | 5.3% | 15.3% | 12.6% |
| Archived: LLM, strict replay (3–8 factors) | 5.5% | 2.1% | 17.0% | 16.3% |
| Archived: GP, correlation rule | 1.7% | 1.8% | 14.9% | 13.4% |
| **This study: LLM, marginal rule live (11–26 factors)** | 3.0% | 3.2% (4.6%¹) | 14.5% | 14.9% |
| This study: GP, marginal rule live | 2.2% | 2.0% | 14.5% | 11.0% |

¹ factors mined on the 1-day label.

- **Rank IC is now consistently the LLM's**: it leads GP in all four settings, and the gain over Alpha158 is
  significant in more settings than before.
- **The archived headline returns were partly luck.** The correlation-rule library's CSI 300 lead (5.9% vs 2.5%) was
  not significant (t 1.37), and the strict replay's CSI 1000 numbers came from 3–8 factors picked after seeing 900
  candidates, one of two thresholds tried; this study fixed the rule before searching and reports what it gives.
- **GP's apparent CSI 1000 edge came from the correlation rule**, which let it add dozens of factors that Alpha158
  largely already contains; under the marginal rule it adds 10–16 factors and no return.

### 5. Earlier analyses (archived libraries)

These were run on the archived libraries and are kept because their conclusions are about the method, not the
libraries ([archive/original_rule_results](archive/original_rule_results)):

- **QuantaAlpha replication.** Under QuantaAlpha's protocol (CSI 300, 2022–2025 test) it reports Rank IC 0.046 and
  4.68% excess; the archived correlation-rule library reached 0.049 and 5.9%, and 0.044 / 5.2% at QuantaAlpha's 11-round
  budget. This study's 11-factor CSI 300 library reaches a similar Rank IC (0.041) with less return (3.0%).
- **Portfolio size.** Choosing k on the 2021 validation year does not reliably beat a fixed top-50 portfolio
  (`python -m fagent select-k`); FAgent keeps k = 50.
- **Walk-forward and linear models.** Re-training each test year helps Alpha158 and GP by 1–3 points under LightGBM
  and leaves the LLM library roughly unchanged; with Ridge or Lasso the LLM library leads more clearly, because a
  linear model cannot build non-linear combinations itself.
- **Deciles.** On CSI 1000 the lowest-scored decile trails the index by about 40% a year while the top decile beats
  it by 8–14%: most of the predictive power is in avoiding losers, which a long-only portfolio cannot fully use.

## How it works

```
 round 1: diversified planning (10 directions)        later rounds: explore 4 · mutate 3 · crossover 3
          │                                                        │
          ▼                                                        ▼
 ┌──────────────────────┐   ┌──────────────────────────┐   ┌───────────────────────────────────────────────┐
 │ LLM: hypothesis +    │──▶│ parse in a whitelisted   │──▶│ screen on 2019-2021: |IC| ≥ 0.015, same sign  │
 │ 3 factors per        │   │ expression language      │   │ each year, top-quintile (long-side) excess > 0│
 │ direction            │   │ (no look-ahead possible) │   │ residual IC vs Alpha158 PCs + library ≥ 0.005 │
 └──────────▲───────────┘   └──────────────────────────┘   └──────────────────────┬────────────────────────┘
            │       family table of the library + every number the screen used    │
            └──────────────────────────────────────────────────────────────────────┘
```

- **Expression language** ([`fagent/dsl.py`](fagent/dsl.py)): price-volume fields plus derived context fields
  (board-specific limit-up/limit-down flags, suspension, listing age, market return and breadth, index return),
  named time-series and cross-sectional operators, integer windows only. A test scrambles all data after day *t*
  and checks that nothing up to *t* changes.
- **Screening** ([`fagent/screening.py`](fagent/screening.py)) and **search** ([`fagent/search/`](fagent/search)),
  following QuantaAlpha's diversified planning and orthogonal mutation, with additions that came from diagnosing
  earlier versions: factor *families* (|corr| ≥ 0.5 with a family's first member, at most 4 per family) so one
  template cannot flood the library; a *long-side* check, because a long-only top-50 portfolio needs factors that pick
  winners, not only losers; and a compact family table, with each factor's residual IC, as memory.
- **Marginal-value rule** ([`fagent/marginal.py`](fagent/marginal.py), [`fagent/search/arm.py`](fagent/search/arm.py)):
  on each screening day, Alpha158's features are reduced to the principal components that explain 90% of their
  cross-sectional variance (about 25); a candidate's daily rank is regressed on them and on the factors accepted so
  far, and the residual is correlated with the next-period return. The candidate joins if this *residual IC* has the
  same sign in 2019, 2020 and 2021 and averages at least 0.005; candidates of a round are taken strongest first, and
  each acceptance enters the regression before the next is tested. The LLM sees the residual ICs in its feedback.
- **Control at equal budget**: genetic programming (tournament selection, subtree crossover and mutation,
  gplearn-sized), screened by the same rules, with |residual IC| as its fitness. Random search was dropped from this
  study; its archived results never beat the LLM.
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
python -m fagent mine init    --run runs/csi1000_1d/llm --pool csi1000 --horizon 1d --method llm \
    --screen-end 2021-12-31                       # marginal-value rule by default (--rule correlation: archived rule)
python -m fagent mine prompt  --run runs/csi1000_1d/llm
python -m fagent mine respond --run runs/csi1000_1d/llm --file reply.txt
python -m fagent mine init    --run runs/csi1000_1d/gp --pool csi1000 --horizon 1d --method gp \
    --per-round 200 --all-fields --screen-end 2021-12-31
python -m fagent mine gp      --run runs/csi1000_1d/gp --rounds 5

# final evaluation (unlocks the test period) and analyses
python -m fagent evaluate --pool csi1000 --horizon 1d --libs "Alpha158" "Alpha158 + LLM" "Alpha158 + GP"
python -m fagent portfolio --pool csi1000 --horizon 1d --topk 50     # daily series for the significance tests
python -m fagent significance
python -m fagent evaluate --pool csi1000 --horizon 1d --model ridge         # other combiners
python -m fagent evaluate --pool csi1000 --horizon 1d --model lgb_rolling --seeds 42   # walk-forward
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
    arm.py               an arm's library and ledger; one round: screen, family check, marginal-value acceptance
    llm.py               the prompt and how the model's reply becomes proposals
    generators.py        random-search and genetic-programming proposals
  marginal.py            marginal-value rule: residual IC against Alpha158's principal components
  model.py               features, LightGBM, Ridge / Lasso (one-shot and walk-forward), test metrics
  backtest.py            TopkDropout portfolio with A-share frictions
  evaluate.py            library registry, final evaluation, stored predictions
  analysis/              summary tables, portfolio size and deciles, significance tests
  mine.py, demo.py, llm_client.py, __main__.py   command line, offline demo, optional LLM API client
notebooks/walkthrough.ipynb   step-by-step tour of the pipeline (Chinese)
runs/                    the searches (audit trail: state, ledger, every prompt and verbatim model reply)
  csi300_1d/, csi300_5d/, csi1000_1d/, csi1000_5d/   {llm, gp} per universe and label
results/
  metrics.json           every evaluation (key: data|universe|horizon|library|model|seed)
  portfolios/            top-k and decile analyses, selection.md
  significance.md, figures/
docs/学习指南.md         study guide in Chinese
archive/                 earlier versions: original-rule searches and results, older code, pre-registrations
```

## Status and limitations

- **One search per method, universe and label.** Seed variation covers the model, not the search; a second LLM
  search would show how much the accepted set depends on the run.
- **The test period has been used.** It was locked during every search, but the archived study's results had been
  read before this study was designed (the marginal rule was chosen partly because of them), so this study is not a
  clean out-of-sample test of that choice. 2026 data has not been evaluated and remains available as a later check.
- **The validation year is short.** 2021 alone early-stops LightGBM, and it is also one of the three screening
  years. The portfolio is fixed at 50 holdings rather than tuned.
- **Screening touches the first days of 2022.** The labels of the last 1–2 trading days of 2021 (4–5 for the 5-day
  label) use prices from early January 2022; the effect is in the third decimal of a yearly Rank IC (see
  `runs/README.md`).
- **Training-data contamination cannot be ruled out**: the model's training data overlaps 2022–2025. No test data is
  ever shown, and each round's model sees only that round's prompt, but general knowledge of what worked may leak in.
  This affects every LLM factor-mining study on historical data.
- **Backtest simplifications** (as in QuantaAlpha / Qlib): one ±9.5% price-limit rule for all boards, no slippage or
  market impact, excess return without hedging cost, annualised by summing daily excess returns × 238.
- **Data** is community-collected; `vwap` is approximated where missing.
- **How the model was called.** Each round's reply came from a fresh Claude agent that could read only that round's
  prompt file and write only its reply; the code was written with Claude as a coding assistant.

## References

- QuantaAlpha, arXiv:2602.07085, <https://github.com/QuantaAlpha/QuantaAlpha> (protocol and seed factors re-implemented in `fagent/model.py` and `fagent/factor_sets.py`)
- Microsoft RD-Agent, <https://github.com/microsoft/RD-Agent>; R&D-Agent-Quant, arXiv:2505.15155 (2025)
- *AlphaAgent: LLM-Driven Alpha Mining with Regularized Exploration*, arXiv:2502.16789 (2025)
- Yang et al., *Qlib: An AI-oriented Quantitative Investment Platform*, arXiv:2009.11189 (2020)
- gplearn, <https://github.com/trevorstephens/gplearn>

## License

MIT © Mingxian Gao
