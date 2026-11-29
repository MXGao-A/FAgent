# Searches (audit trail)

One folder per universe and target, one sub-folder per search arm. Nothing here is edited after a run: `state.json`
is the library and statistics, `ledger.jsonl` every candidate with every number the screen computed, `prompts/` and
`responses/` the exact text sent to and returned by the model.

| Folder | Universe, target | Arms | Candidates per arm |
|---|---|---|---|
| `csi300_1d/` | CSI 300, 1-day label | llm, random, gp | 900 (30 rounds x 30) |
| `csi1000_1d/` | CSI 1000, 1-day label | llm, gp | LLM 900; GP 2,600 run, first 1,000 (5 rounds x 200) evaluated |
| `csi1000_5d/` | CSI 1000, 5-day label | llm, gp | as above |

Notes, found when replaying the ledgers with the reorganised code (every replayed decision matches the ledger):

- `random_unfinished/` (CSI 1000) was stopped early and never evaluated.
- In the CSI 300 random and GP arms `state.json` says `"method": "llm"`; the arm is given by the folder name.
- The CSI 1000 GP arms record `"screen_end": "2021-12-31"`, but their decisions were made on the full data: replaying
  GP round 1 on data cut at 2021-12-31 changes 2021 Rank ICs in the third decimal (the labels of the last days of
  2021 are dropped), while replaying it on the full data reproduces all 200 decisions exactly.
- On the full data, the labels of the last 1-2 trading days of 2021 (4-5 days for the 5-day label) use prices from
  the first days of January 2022, inside the test period. This applies to every arm. Its effect on screening is in
  the third decimal of a yearly Rank IC.
