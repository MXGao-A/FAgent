# Archive: FAgent v1–v3

Earlier versions of the project, kept for the record:

- `code/`: the modules as they were before the package was reorganised (`agent.py`, `experiment.py`, `report.py`
  for v1; `v2.py`, `v3.py` and their reports; `v4.py`, `qa.py`, `report_qa.py` etc. for the current study before it
  was split into `fagent/screening.py`, `fagent/search/`, `fagent/model.py` and `fagent/evaluate.py`). They are not
  importable from here; to run them, check out the branch `pre-cleanup-2026-11-29`.
- `v1/`, `v2/`, `v3/`: their searches, results and pre-registrations; `scripts/`: the optional Qlib cross-check of v1.
- `key_mapping_old_to_new.json`: result keys before and after the reorganisation. The current study was called v4
  (CSI 300) and v5 (CSI 1000) in the old keys, e.g. `ours|Alpha158 + v5 LLM close1|open|csi1000|close1|every1|drop5`
  is now `local|csi1000|1d|Alpha158 + LLM|lgb|seed42`. The values are unchanged.

| Version | What it did | Result | Why it was replaced |
|---|---|---|---|
| **v1** (`v1/`) | RD-Agent-style loop (hypothesis → factors → backtest → feedback) on the public Qlib CSI 300 dataset; Alpha20 start library; test 2017-01 to 2020-07 locked during the search; random-search control | LLM factors kept their train-to-test IC sign 85% of the time vs 68% for random ones, but the library (26 factors) stayed far below Alpha158; most validation gains did not carry over. FAgent's backtest matched Qlib's to a 0.9998 daily-return correlation | Old data (ends 2020), tiny library, acceptance rule that required IC and return to improve together |
| **v2** (`v2/`) | Moved to 2008–2026 community data; LLM, random and genetic-programming arms on CSI 300 with 1- and 5-day labels; pre-registered evaluation (`v2/PREREGISTRATION.md`) with gate 2022, test 2023-01 to 2026-06 and clean 2026-07 to 2026-11 windows | 1-day, ridge, test: Rank IC 0.023 for Alpha158 + LLM vs 0.020 for Alpha158, 0.021 + random, 0.022 + GP; excess return 4.0% vs 6.3% for + random. No meaningful difference between arms | Only a handful of mined factors entered each library (5 for the LLM arm), so the arms had little room to differ; v3 moved to a library-building loop |
| **v3** (`v3/`) | Library loop with single-factor screening on 2019–2021, 50 rounds per arm, pre-registered evaluation (`v3/PREREGISTRATION_V3.md`) | Diagnosis: one template ("conditional move minus its long-run median") filled the library, and many accepted factors had signal only on the short side, which a long-only top-50 portfolio cannot use | Led to the current design: factor families with a cap, a long-side check, orthogonal mutation, QuantaAlpha's seeds and evaluation |

The current study is described in the main README; its searches are in `../runs/` and its results in
`../results/`. Rows of v3's libraries evaluated with the current protocol are in `v3/results/qa_protocol_rows.json`.
