# Experiment log

Append one row per run, including repeats and failed runs. Save each run's configuration, per-question outputs, scores, failures, and recorded costs under a distinct path. Link reported results to those artifacts. Preserve the Milestone 2 entries in order at the beginning of the final log and append later runs below them. Historical commit IDs below identify the repository snapshots where the results were recorded. [Course handout](project_handout.html#save-every-run)

| Date | Commit | Version or change | Dataset | Cost (USD) | Result and evidence |
|---|---|---|---|---:|---|
| 2026-12-01 | `a7e87c6` | Baseline A retrieval smoke test with local bge-m3 | Draft Q001 and Q003 | 0 in API charges | Both gold articles ranked first. [README record](README.md#baseline-retrieval) |
| 2026-12-01 | `5e94064` | Initial Milestone 1 difficulty check with plain requests | 20 development cases | 0.001205 | 6/20 correct citations and 4/20 passed both checks. [Saved responses](https://github.com/whyorwhat/eais-law-assistant/blob/5e94064/data/2026-12-01/difficulty.jsonl) |
| 2026-12-01 | `52a1676` | Revised Milestone 1 difficulty check with structured JSON answers | Same 20 development cases | 0.001363 | 8/20 correct citations and 4/20 passed both checks. [Saved responses](data/2026-12-01/difficulty.jsonl) |
