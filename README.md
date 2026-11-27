<h1 align="center">FAgent</h1>

<p align="center"><b>An LLM research agent that mines formulaic alpha factors for China A-shares, evaluated without look-ahead against Qlib's Alpha158 and a random-search control.</b></p>

<p align="center">
  <a href="https://github.com/MXGao-A/FAgent/actions/workflows/tests.yml"><img src="https://github.com/MXGao-A/FAgent/actions/workflows/tests.yml/badge.svg" alt="tests"></a>
  <img src="https://img.shields.io/badge/python-3.12-blue" alt="python">
  <img src="https://img.shields.io/badge/data-Qlib%20CN%20daily%2C%20CSI%20300-informational" alt="data">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="license">
</p>

<p align="center"><img src="results/figures/test_excess_return.png" width="760" alt="Cumulative test-period excess return of four factor libraries"></p>

FAgent runs the research loop of Microsoft's [RD-Agent](https://github.com/microsoft/RD-Agent) factor scenario
(hypothesis → factors → backtest → feedback → factor library). It uses the same data, universe, label, model and
portfolio settings, but has no framework underneath: about 1,500 lines of plain Python (NumPy, pandas, LightGBM).
From [FinCon](https://arxiv.org/abs/2407.06567) it keeps two ideas: the agent writes explicit feedback on its
previous experiment, and it carries a short list of *research notes* from round to round and revises them as
evidence comes in.

The question this repository answers honestly: **does an LLM proposing factors beat a random search of the same
size, and does the improvement survive a test period the agent never saw?**

## At a glance

| | |
|---|---|
| Data | Qlib's public China A-share daily dataset (the one RD-Agent downloads), read directly from its binary files |
| Universe | CSI 300 members on each day (point-in-time membership, no survivorship bias) |
| Label | close(t+2) / close(t+1) − 1: decide after the close of t, trade at the close of t+1 |
| Model | LightGBM with RD-Agent's / Qlib's fixed hyper-parameters, early stopping on validation |
| Portfolio | Top 50, at most 5 replaced per day; 5 bp buy / 15 bp sell, min 5 yuan; no trading when suspended or at the price limit |
| Periods | train 2008–2014 · validation 2015–2016 · **test 2017-01 to 2020-07 (locked during the search)** |
| Search | 20 rounds × up to 3 factors, LLM agent vs random expressions from the same grammar, same acceptance rule |
| LLM | Claude Opus 5.5, one stateless call per round; every prompt and reply saved in [`runs/llm/`](runs/llm) |
| Check against Qlib | 127 of 157 Alpha158 features match Qlib value-for-value; backtest daily returns correlate 0.9998 with Qlib's |

## Results

All numbers are on the **test period**: averages over 5 LightGBM seeds (± one standard deviation). ARR is the
annualised excess return over the CSI 300 index after costs, IR its information ratio, and MDD the maximum drawdown
of the excess return. Produced by `python -m fagent report`; raw numbers are in [`results/`](results).

| Factor library | # factors | IC | Rank IC | Rank ICIR | ARR | IR | MDD |
|---|---:|---:|---:|---:|---:|---:|---:|
| Alpha20 (starting library) | 20 | 0.0310 ± 0.0008 | 0.0324 | 0.267 | 3.3% ± 1.2% | 0.38 | −13.1% |
| Random search (+9 factors) | 29 | 0.0301 ± 0.0012 | 0.0315 | 0.258 | 3.6% ± 1.9% | 0.39 | −14.0% |
| **FAgent LLM agent (+6 factors)** | 26 | **0.0342 ± 0.0018** | **0.0374** | **0.310** | **4.8% ± 1.8%** | **0.54** | −16.1% |
| Alpha158 (Qlib, hand-designed) | 157 | 0.0485 ± 0.0016 | 0.0489 | 0.409 | 10.8% ± 2.3% | 1.24 | −9.6% |

What this shows:

- **The agent's factors are better than random ones, and the gap shows up on unseen data.** Out of 34 factors the
  LLM proposed, 85% kept the sign of their single-factor Rank IC from training to test, against 68% of 50 random
  expressions. 18% had a test |Rank IC| above 0.02, against 8%. Starting from the same Alpha20 library, the agent's
  library raised test IC from 0.031 to 0.034 and Rank ICIR from 0.27 to 0.31. The random library did not move.
- **The excess-return gain is small and not robust.** +1.5 pp a year over Alpha20 is about one seed standard
  deviation, and the 5-seed ensemble (figure above) ends level with random search.
- **It does not reach Alpha158.** 157 hand-designed features remain clearly better than 20 + 6. Mining on top of
  the full Alpha158, as RD-Agent's "Alpha158 Plus" setting does, is the obvious next experiment (see below).
- **Validation gains mostly did not carry over.** The agent's library made +20% a year on validation but +4.8% on
  test. Only 2 of 20 rounds were accepted, both in the first two rounds (short-term reversal / lottery-type, and
  abnormal volume / low volatility). Later rounds often raised validation IC but not validation return, so they were
  rejected. Selecting on a two-year validation window overfits, and the test lock is what makes this visible.

<p align="center"><img src="results/figures/search_progress.png" width="720" alt="Best validation IC and excess return by round"></p>

The accepted factors, all written by the agent in round 1 and 2:

| Factor | Expression | Rank IC train / valid / test |
|---|---|---|
| REV5 | `-ts_sum(returns, 5)` | 0.052 / 0.052 / 0.028 |
| VREV5 | `-ts_sum(returns * volume / (ts_mean(volume, 20) + 1e-12), 5)` | 0.044 / 0.052 / 0.027 |
| MAXRET20 | `-ts_max(returns, 20)` | 0.010 / 0.034 / 0.011 |
| DVOLZ20 | `-ts_zscore(log(dollar_volume + 1), 20)` | 0.023 / 0.026 / 0.017 |
| ABVOL5 | `-log((ts_mean(volume, 5) + 1) / (ts_mean(volume, 60) + 1))` | 0.015 / 0.030 / 0.013 |
| LOWVOL20 | `-ts_std(returns, 20)` | 0.007 / 0.028 / 0.010 |

Every factor proposed, with its status and single-factor ICs, is in
[`results/candidate_factors.csv`](results/candidate_factors.csv).

## How it works

```
             ┌──────────── prompt: setting, expression language, library, history, notes ───────────┐
             │                                                                                       ▼
  ┌──────────┴──────────┐   ┌────────────────────────┐   ┌───────────────────────┐   ┌──────────────────────┐
  │ factor library      │   │ LLM (one stateless     │   │ implement + check     │   │ evaluate (validation)│
  │ (Alpha20 at start)  │◀──│ call): feedback, notes,│──▶│ parse, no look-ahead, │──▶│ LightGBM × 4 seeds,  │
  │ + accepted factors  │   │ hypothesis, 1-3 factors│   │ dedup (corr ≥ 0.99)   │   │ top-50 backtest      │
  └─────────────────────┘   └────────────────────────┘   └───────────────────────┘   └──────────┬───────────┘
             ▲                     accept only if validation IC and ARR both improve            │
             └──────────────────────────────────────────────────────────────────────────────────┘
```

1. **Expression language** ([`fagent/dsl.py`](fagent/dsl.py)). Factors are formulas such as
   `rank(ts_mean(returns, 5)) - rank(ts_std(returns, 60))`. They are parsed with Python's `ast` against a whitelist:
   8 fields, 35 named operators plus arithmetic and comparisons, and windows that must be positive integer literals. A factor therefore cannot see the
   future, and a test checks this by scrambling all data after day *t* and confirming nothing up to *t* changes.
   Rolling windows skip suspended days, as Qlib's do. Cross-sectional operators only see index members.
2. **Evaluation** ([`fagent/experiment.py`](fagent/experiment.py)).
   - Each new factor gets its training and validation Rank IC and its correlation with the library.
   - Library plus new factors is retrained with 4 seeds and backtested on validation.
   - Acceptance needs validation IC **and** excess return to both improve. RD-Agent accepts any gain in annualised
     return, which is looser.
3. **Agent** ([`fagent/agent.py`](fagent/agent.py)). The prompt holds:
   - the fixed setting;
   - the language reference;
   - the library and the best result so far;
   - the agent's notes;
   - the full history: hypotheses, factors, statuses and metrics;
   - the previous round in detail.

   The reply is JSON: feedback, notes (at most 8), hypothesis, reason and factors. The random arm uses the same
   evaluation, with expressions sampled from the same grammar.
4. **Final report** ([`fagent/report.py`](fagent/report.py)) is the only code allowed to unlock the test period.
   `Workspace` raises an error if anything else asks for test data.

### Rigour notes

- **Same setting as RD-Agent, written from scratch.** [`scripts/qlib_reference_run.py`](scripts/qlib_reference_run.py)
  runs the same Alpha158 + LightGBM + TopkDropout setup inside Qlib, and
  [`scripts/crosscheck_qlib.py`](scripts/crosscheck_qlib.py) compares the two (results in
  [`results/qlib_crosscheck.json`](results/qlib_crosscheck.json)).
  - **Backtest:** fed Qlib's predictions, FAgent's simulator gives 8.37% excess return a year vs Qlib's 8.54%, with
    identical max drawdown and a 0.99984 correlation of daily returns.
  - **Features:** 127/157 Alpha158 features agree within 0.1% on at least 99% of samples. The other 30 (`CNT*`,
    `IMAX/IMIN/IMXD`) differ because Qlib treats a comparison with a missing value as `False`, and its `IdxMax` uses
    `np.argmax`, which returns the position of the first NaN. FAgent ignores missing values instead.
  - **Scope:** Qlib is needed only for this optional check, never by FAgent itself.
- **Stricter feedback than RD-Agent's default.** In RD-Agent's Qlib templates the IC and backtest shown to the LLM are
  computed on the 2017–2020 segment that is also reported as the result
  ([`conf_baseline.yaml`](https://github.com/microsoft/RD-Agent/blob/main/rdagent/scenarios/qlib/experiment/factor_template/conf_baseline.yaml):
  the backtest starts at `test_start`). Here the agent only ever sees 2008–2016. A unit test checks that the prompt
  contains no test-period year.
- **Audit trail.** `runs/llm/prompts/round_XX.md` and `runs/llm/responses/round_XX.txt` are the exact text sent to
  and returned by the model. `runs/*/state.json` holds every trial. The whole search can be replayed from these files
  without calling a model.

## Quick start

```bash
pip install -r requirements.txt
python -m pytest -q                 # 38 tests, a few seconds
python -m fagent demo               # offline end-to-end run on synthetic data (~5 s)
```

Real data and the full pipeline:

```bash
python -m fagent download           # ~200 MB Qlib CN dataset -> ~/.qlib/qlib_data/cn_data
python -m fagent baselines          # Alpha20 and Alpha158 on validation
python -m fagent random --run runs/random --rounds 20

# LLM agent, either fully automatic with an API key (ANTHROPIC_API_KEY or OPENAI_API_KEY; see fagent/llm.py) ...
python -m fagent auto --run runs/llm --rounds 20
# ... or by hand / with any chat model: write the prompt, paste the reply into a file, evaluate it
python -m fagent prompt  --run runs/llm
python -m fagent respond --run runs/llm --file reply.json

python -m fagent report --runs runs/llm runs/random   # unlocks the test period: run it once, at the end
```

A round takes 0.5–6 minutes on 2 CPU cores, mostly LightGBM. Factor columns are cached in `.cache/`.

## Repository layout

```
fagent/
  data.py        reader for the Qlib binary files + synthetic market for tests
  dsl.py         expression language: parser, whitelist, vectorised operators
  alpha158.py    Alpha158 / Alpha20 written in the expression language
  pipeline.py    sample table, robust z-score, LightGBM, IC, test-period lock
  backtest.py    top-k / dropout simulation with A-share frictions (re-implements Qlib's)
  experiment.py  one experiment: implement, dedup, evaluate, accept/reject
  agent.py       prompts, reply parsing, LLM and random-search rounds
  report.py      the single test-period evaluation, tables and figures
  llm.py         tiny HTTP client for `auto` (Anthropic or OpenAI-compatible)
runs/            the shipped search: state, prompts, verbatim model replies
results/         test metrics, candidate factors, Qlib cross-check, figures
scripts/         optional Qlib reference run and cross-check
tests/           look-ahead, operator, backtest and agent-protocol tests
```

## Status and limitations

- **One run of one model.** 20 rounds with Claude Opus 5.5, one random-search run, one data split. The difference
  between the LLM and random libraries on test return is within seed noise; the difference in factor quality is
  clearer but rests on 34 vs 50 factors.
- **How the model was called.** The shipped run came from stateless calls made inside a Claude session. Each call
  could read only that round's prompt file and was told not to browse. No API was used; `fagent/llm.py` is there
  for anyone who wants to rerun it through an API.
- **Training-data contamination cannot be ruled out.** The model's training data covers 2017–2020, so general
  knowledge of what worked in A-shares then may leak in, even though no test data is ever shown. This applies to
  every LLM factor-mining study on historical data, including RD-Agent's.
- **Data.** The public Qlib dataset ends in September 2020 and is community-collected. `vwap` is approximated by
  (high + low + close) / 3.
- **Not modelled:** slippage, market impact and borrow (the portfolio is long-only).
- **The test period has now been used once.** Any further design change judged on it would no longer be
  out-of-sample. A natural next step is to start the agent from the full Alpha158 library.
- **History.** Earlier versions of this repository held an unfinished, never-run FinCon reproduction that relied on
  licensed news, filings and audio data and used placeholder random text in their place. It was replaced by this
  project in November 2026 and remains in the git history. The rebuild was done with Claude (Anthropic) as a coding
  assistant.

## References

- Microsoft RD-Agent, <https://github.com/microsoft/RD-Agent>; *R&D-Agent-Quant: A Multi-Agent Framework for Data-Centric Factors and Model Joint Optimization*, arXiv:2505.15155 (2025)
- Yu et al., *FinCon: A Synthesized LLM Multi-Agent System with Conceptual Verbal Reinforcement*, NeurIPS 2024, arXiv:2407.06567
- *AlphaAgent: LLM-Driven Alpha Mining with Regularized Exploration*, arXiv:2502.16789 (2025)
- *Alpha-GPT: Human-AI Interactive Alpha Mining*, arXiv:2308.00016 (2023)
- Yang et al., *Qlib: An AI-oriented Quantitative Investment Platform*, arXiv:2009.11189 (2020); dataset via `qlib.run.get_data`

## License

MIT © Mingxian Gao
