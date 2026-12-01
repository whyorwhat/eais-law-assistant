# Swiss law assistant implementation report

As of 2 December 2026, the repository contains the frozen Milestone 1 evaluation data, a reproducible difficulty measurement, and a working article retriever. The end-to-end assistant and the comparison of retrieval configurations are still planned. The [README](README.md) contains the setup commands. Run results and costs are tracked in the [experiment log](EXPERIMENT_LOG.md).

## Implementation history

| Date | Change | Evidence |
|---|---|---|
| 24–27 Nov | Added the project proposal and course handout. Pinned the English Fedlex XML for the Civil Code (1 July edition) and Code of Obligations (1 October edition) so every run uses the same law text. | Commits `b565d6b`, `96ce5fe`, `d78a644` |
| 28 Nov | Revised the experiment to compare plain article bodies (A) with bodies prefixed by their heading paths (B). Added A-v2 to test whether giving the model more plain articles at a comparable token budget explains any gain. Kept the embedding model fixed and excluded BM25 from the comparison. | [Experiment design](project-proposal.md), commits `39c3a7a`, `f2702be`, `f31079d` |
| 29 Nov | Built the XML extractor and produced 2,757 article records. Each retains a citation ID, XML identifier, body and heading path. The extractor omits editorial footnotes and repeal-only placeholders and preserves scoped IDs for transitional provisions. Added a 150-row drafting sheet and filled the first 30 questions. | [Extractor](scripts/build_articles.py), commits `a70d74e`, `b01ee02`, `5a3fe9d` |
| 1 Dec | Implemented baseline A. Local Ollama embeds article bodies and questions with bge-m3. SQLite holds the vectors, and exact dot-product search ranks the articles. The evaluation command reports recall at 1, 3, 5, 10 and 20. The recorded smoke test ranked the draft gold article first for both Q001 and Q003. | [Retriever](scripts/baseline.py), [smoke-test record](README.md#baseline-retrieval), commit `a7e87c6` |
| 1 Dec | Completed 150 everyday-English questions across six topics, with 25 cases per topic. Saved the 50-question development set and 100-question frozen test set. Added the scorer check and the first plain-request difficulty measurement. The first saved run produced 6/20 correct citations and 4/20 answers passing both citation and content checks. | [Initial run](https://github.com/whyorwhat/eais-law-assistant/blob/5e94064/data/2026-12-01/difficulty.jsonl), commit `5e94064` |
| 1 Dec | Revised the prompt to request JSON with answer text and one article ID. The difficulty script extracts the citation, normalises equivalent code abbreviations, and uses the same exact-ID scorer as the scorer check. Replaced the saved run and documented the revised results below. Packaged the fixed inputs, scripts and results for Milestone 1, removed temporary review pages, and kept the retrieval baseline in the main repository. | [Difficulty script](scripts/difficulty.py), [Milestone 1 package](milestone-1/README.md), commit `52a1676` |

## Milestone 1 results

The difficulty script sampled 20 development questions with seed 20261201. It sent each question to gpt-4o-mini in a separate request without retrieval and saved each request, response, gold article and citation score. The 100 test questions were held out. [Saved calls](data/2026-12-01/difficulty.jsonl)

| Check | Result | How it was established |
|---|---|---|
| Exact citation scoring | Q022 scored 1 for CO:336c and 0 for CO:336 | Reproduced on 2 Dec with `python3 scripts/check_scorer.py`. The suffix changes which provision is cited. [Saved check](data/2026-12-01/scorer-check.txt) |
| Correct article | 8/20 (40%) | Reproduced from saved responses on 2 Dec with `python3 scripts/difficulty.py --score-saved`. |
| Correct article and answer | 4/20 (20%) | The review recorded in the milestone README accepted Q027, Q061, Q068 and Q110. The other four citation hits contained a material error. [Manual review](milestone-1/README.md) |

## Review and next milestone

The post-freeze review checked every question against its cited article and found no clear misassignment. It flagged optional wording refinements for Q043 (replacement tenant), Q110 (inheritance share) and Q134 (co-ownership). The review also confirmed that the local ZIP contains the same questions, splits and article corpus as the milestone folder.

On 2 December the live Milestone 1 section matched the saved handout. The upload receipt and timestamp are recorded separately in Gradescope. [Course handout](https://www.composablesystems.org/courses/engineering-ai-systems/fa2026/projects/project-3/#milestone-1)

For Milestone 2, the remaining work includes connecting retrieval to answer generation, running the simple system on the development set, grouping and counting its failures, and recording the experiment results. The two-question retrieval smoke test and the 20-question difficulty measurement are the results available so far for their respective tasks. [Milestone 2 requirements](project_handout.html#milestone-2)

## Test set freeze

The 100-question Milestone 1 test set is frozen as submitted. On 2 December, the root CSV, the milestone folder CSV and the CSV inside the local submission ZIP matched byte for byte. Use the development set for iteration and score the first version before implementing the first experimental change. The final comparison uses the frozen test set from the submission.
