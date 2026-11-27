# v3 evaluation plan (written before any test-period result of the LLM library was computed)

Committed on 2026-11-27, while the LLM arm was at round 40 of 50. At this point the test, ext and clean windows had
been opened for the four comparison libraries (Alpha20, Alpha158, Random, GP) but not for the LLM library.

## Main comparison
- Combiner: **ridge** (penalty chosen on the 2021 validation year only), the same for every library.
  Chosen after seeing the comparison libraries' test results, so it is not a blind choice for those; it is fixed
  before the LLM library is evaluated, so the LLM-vs-control comparison is not tuned to the LLM library.
- Libraries: Alpha20, Alpha158, Random (50 rounds), GP (50 rounds), FAgent LLM (50 rounds), and
  Alpha158 + LLM-mined factors (the practical use case: adding new factors to an existing set), with
  Alpha158 + Random-mined and Alpha158 + GP-mined as the matching controls.
- Metrics: IC, Rank IC (2022-01-01 .. 2025-12-26, QuantaAlpha's test window), Rank IC by year, top-50 / drop-5
  annualised excess return after 5 / 15 bp costs, IR, max drawdown, turnover; ext (2025-12-29 .. 2026-06-30) and
  clean (2026-07-01 .. 2026-11-27) windows reported separately.

## Also reported, in full
- LightGBM with Qlib benchmark parameters (the setting QuantaAlpha reports; used for the paper comparison row).
- LightGBM tuned on 2021 only.
- Rolling trailing-IC linear combination (AlphaForge-style).
- Robustness: training period starting 2008 instead of 2016, every library and combiner.
- Diagnostic: one Alpha158 model trained through 2016, Rank IC by year 2017-2025 (factor decay).

## Known deviations
- 10 candidates (2 LLM, 8 GP) were re-screened after a disk-full cache corruption; none accepted (see ledgers).
