# Swiss law assistant implementation report

As of 11 December 2026, the repository contains the frozen Milestone 1 evaluation data and the three versions of the assistant: A (plain articles), B (articles with their heading paths) and A-v2 (more plain articles within B's tokens). All three were compared on the development set and the frozen test set, with three answer runs each. On the test set, B's headings did not improve retrieval over A. A-v2 retrieved significantly more gold articles than B at the same token budget (10 questions against 1, exact McNemar p = 0.012), and all three versions had 71 to 73 correct citations out of 100. Accepting the alternative articles reviewed on 11 December does not change these conclusions. A grader model, checked against our hand grades, judged 200 of the 218 test answers that cite the gold article correct, with no significant difference between the versions. The [README](README.md) contains the setup commands. Run results and costs are tracked in the [experiment log](EXPERIMENT_LOG.md).

## Implementation history

| Date | Change | Evidence |
|---|---|---|
| 24–27 Nov | Added the project proposal and course handout. Pinned the English Fedlex XML for the Civil Code (1 July edition) and Code of Obligations (1 October edition) so every run uses the same law text. | Commits `b565d6b`, `96ce5fe`, `d78a644` |
| 28 Nov | Revised the experiment to compare plain article bodies (A) with bodies prefixed by their heading paths (B). Added A-v2 to test whether giving the model more plain articles at a comparable token budget explains any gain. Kept the embedding model fixed and excluded BM25 from the comparison. | [Experiment design](project-proposal.md), commits `39c3a7a`, `f2702be`, `f31079d` |
| 29 Nov | Built the XML extractor and produced 2,757 article records. Each retains a citation ID, XML identifier, body and heading path. The extractor omits editorial footnotes and repeal-only placeholders and preserves scoped IDs for transitional provisions. Added a 150-row drafting sheet and filled the first 30 questions. | [Extractor](scripts/build_articles.py), commits `a70d74e`, `b01ee02`, `5a3fe9d` |
| 1 Dec | Implemented baseline A. Local Ollama embeds article bodies and questions with bge-m3. SQLite holds the vectors, and exact dot-product search ranks the articles. The evaluation command reports recall at 1, 3, 5, 10 and 20. The recorded smoke test ranked the draft gold article first for both Q001 and Q003. | [Retriever](scripts/baseline.py), [smoke-test record](README.md#baseline-retrieval), commit `a7e87c6` |
| 1 Dec | Completed 150 everyday-English questions across six topics, with 25 cases per topic. Saved the 50-question development set and 100-question frozen test set. Added the scorer check and the first plain-request difficulty measurement. The first saved run produced 6/20 correct citations and 4/20 answers passing both citation and content checks. | [Initial run](https://github.com/whyorwhat/eais-law-assistant/blob/5e94064/data/2026-12-01/difficulty.jsonl), commit `5e94064` |
| 1 Dec | Revised the prompt to request JSON with answer text and one article ID. The difficulty script extracts the citation, normalises equivalent code abbreviations, and uses the same exact-ID scorer as the scorer check. Replaced the saved run and documented the revised results below. Packaged the fixed inputs, scripts and results for Milestone 1, removed temporary review pages, and kept the retrieval baseline in the main repository. | [Difficulty script](scripts/difficulty.py), [Milestone 1 package](https://github.com/whyorwhat/eais-law-assistant/blob/52a1676/milestone-1/README.md), commit `52a1676` |
| 3 Dec | Connected baseline A to answer generation. The run script sends the question and the top five articles to gpt-4o-mini at temperature 0 and asks for JSON with an answer and one article ID. It saves each request, response, citation score and timing. Removed the milestone-1 folder and kept the submission ZIP. | [Run script](scripts/run_baseline.py), commits `5366cc1`, `141baf5` |
| 4 Dec | Added a script that turns any saved run into a failure sheet for grouping failures by hand. Each row lists the gold and cited articles with their search ranks, the model's answer, and a proposed group: unusable answer, retrieval miss, citation not in context, wrong article chosen or citation format. Rows with a correct citation get no group, so their answers can be read by hand. Given two runs, the script lists the questions whose citation differs as scored, whose cited article differs once paragraph numbers are ignored, and whose answer text differs. It never overwrites an existing sheet, so notes are kept. Checked on two synthetic six-question runs that cover every group, then used on the two development runs below. | [Failure sheet script](scripts/failures.py) |
| 4 Dec | Fixed the scorer to ignore a paragraph number after the article, so CO:323:4 now matches the gold article CO:323. The gold IDs name articles, and the proposal defines citation correctness at the article level. Letter suffixes still count: CO:336 and CO:336:2 both score 0 against CO:336c, and the scorer check now covers both cases. Milestone 1 stays at 8/20, because none of its citations has a paragraph number. The fix was made on the development set before any test-set run, and run 3 below confirms it. | [Scorer](scripts/check_scorer.py), [run 3](runs/2026-12-04-version-a-dev/run3.jsonl) |
| 4 Dec | Added a Milestone 2 README, kept separate from the main README. It lists what is handed in and explains how to set up, run and score the simple version and how to build failure sheets, so the course staff can rerun it. It also summarises the failure groups and counts. The main README links to it. The scorer check, the failure-sheet help, the retrieval evaluation and the refusal to overwrite a run were checked on the existing index. Indexing from a fresh checkout and a new model run were not repeated for this check. | [Milestone 2 README](milestone-2/README.md) |
| 4 Dec | Removed the drafting sheet `data/question_draft.csv` added on 29 Nov. It was byte-identical to the frozen `data/2026-12-01/questions.csv`, which every script uses instead, so it was a second copy that could drift. It stays in the git history. | [Frozen questions](data/2026-12-01/questions.csv) |

## Milestone 1 results

The difficulty script sampled 20 development questions with seed 20261201. It sent each question to gpt-4o-mini in a separate request without retrieval and saved each request, response, gold article and citation score. The 100 test questions were held out. [Saved calls](data/2026-12-01/difficulty.jsonl)

| Check | Result | How it was established |
|---|---|---|
| Exact citation scoring | Q022 scored 1 for CO:336c and 0 for CO:336 | Reproduced on 2 Dec with `python3 scripts/check_scorer.py`. The suffix changes which provision is cited. [Saved check](data/2026-12-01/scorer-check.txt) |
| Correct article | 8/20 (40%) | Reproduced from saved responses on 2 Dec with `python3 scripts/difficulty.py --score-saved`. |
| Correct article and answer | 4/20 (20%) | The review recorded in the milestone README accepted Q027, Q061, Q068 and Q110. The other four citation hits contained a material error. [Manual review](milestone-1/README.md) |

## Milestone 2 results so far

On 4 December the simple version ran twice on the 50 development questions, at commit `141baf5` with [run_baseline.py](scripts/run_baseline.py). It gives gpt-4o-mini the top five articles from baseline A and asks, at temperature 0, for a JSON answer citing one article. The runs cost 0.005373 and 0.005263 USD. [Run 1](runs/2026-12-04-version-a-dev/run1.jsonl), [run 2](runs/2026-12-04-version-a-dev/run2.jsonl)

| Check | Run 1 | Run 2 |
|---|---|---|
| Exact citation | 37/50 | 37/50 |
| Gold article ranked first by the search | 36/50 | 36/50 |
| Gold article outside the five given to the model | 6/50 | 6/50 |
| Proposed failure groups | 6 retrieval misses, 6 citation format, 1 wrong article chosen | 6 retrieval misses, 6 citation format, 1 wrong article chosen |

In every citation-format case the model cited the right article with a paragraph number, for example CO:323:4 for CO:323. The exact-ID scorer used in runs 1 and 2 counted these as wrong. This is now fixed: the scorer ignores paragraph numbers, as described in the 4 December entry above. [Run 1 failure sheet](runs/2026-12-04-version-a-dev/run1-failures.csv), [run 2 failure sheet](runs/2026-12-04-version-a-dev/run2-failures.csv)

The search results were identical in both runs, but the answers were not, even at temperature 0. Five questions changed citation. In four of them (Q007, Q035, Q070 and Q141) only the paragraph number was added or dropped, which flipped the exact-ID score both ways and left the total at 37. Q101 cited CC:458 in run 1 and CC:572 in run 2, and both are wrong. Ignoring paragraph numbers, only Q101 changed its cited article. The answer text differed for 16 questions. Reading them showed a changed conclusion in two, Q101 and Q135, described below. To reproduce these counts, run `python3 scripts/failures.py runs/2026-12-04-version-a-dev/run1.jsonl runs/2026-12-04-version-a-dev/run2.jsonl`.

**Run 3, after the scorer fix.** The simple version ran a third time with the fixed scorer. Nothing else in the code changed, and the run cost 0.005363 USD. The search results were again identical, and citations scored 43/50. Eight answers cited an article with a paragraph number: Q010, Q033, Q035, Q040, Q068, Q070, Q095 and Q141. All eight scored 1, and their answers repeat or restate answers already judged correct. The proposed groups were 6 retrieval misses and 1 wrong article chosen, with no citation-format cases. Run 3 was not labelled by hand, because its only purpose was to confirm the scorer fix. [Run 3](runs/2026-12-04-version-a-dev/run3.jsonl), [run 3 failure sheet](runs/2026-12-04-version-a-dev/run3-failures.csv), produced with `python3 scripts/failures.py runs/2026-12-04-version-a-dev/run3.jsonl`

### Failure groups after reading every answer

On 4 December every answer in both runs was read against the gold article's text. An answer with the right article passed only if it reached the correct conclusion without a material error, the same standard as in Milestone 1. Claude Code proposed a judgment for each answer. Simone checked each one against the article and decided the group and note recorded in the [run 1](runs/2026-12-04-version-a-dev/run1-failures.csv) and [run 2](runs/2026-12-04-version-a-dev/run2-failures.csv) failure sheets.

| Group | Run 1 | Run 2 | Meaning |
|---|---:|---:|---|
| Retrieval miss | 6 | 6 | The gold article was not among the five given to the model |
| Citation format | 6 | 6 | Right article and correct answer, cited with a paragraph number |
| Wrong article chosen | 1 | 1 | The gold article was given, but the model cited another one |
| Wrong answer | 1 | 0 | Right article, but the answer contains a material error |

Ignoring paragraph numbers, 42 answers in run 1 and 43 in run 2 cited the right article and gave a correct answer. The citation-format group is a scoring problem, not a system failure. That leaves 8 real failures in run 1 and 7 in run 2, and retrieval misses are the largest group in both.

- **Retrieval misses** (Q005, Q024, Q025, Q092, Q101, Q130). In Q005, Q092 and Q101 the model cited the article next to the gold one in the same section, for example CO:327b on motor vehicles instead of CO:327a on expenses in general. In Q024, Q025 and Q130, and in Q101 in run 1, the model still reached the right conclusion from a related article.
- **Wrong article chosen** (Q114, both runs). The gold article CC:483 was ranked first, but the model cited CC:484 and reversed the rule: a fraction of the estate makes the beneficiary an heir.
- **Wrong answer** (Q135, run 1 only). The model said an heir becomes owner only after registration, the opposite of CC:656(2). Run 2 stated the rule correctly.
- **Borderline answers counted as correct.** Q136 opens with "Yes" to "however deep I go", but it states the legitimate-interest limit. Q072 omits a condition of CO:222 that the question does not raise.

The group changed between the two runs for five questions. In four (Q007, Q035, Q070 and Q141) only the paragraph number changed. Q135 was wrong in run 1 and correct in run 2. Q101 stayed a retrieval miss but cited a different article, and its run 2 answer no longer stated how the estate is split.

**First change.** Retrieval misses are the largest group of system failures, so the first change targets retrieval. Version B prefixes each article with its heading path, as planned. The development review below identifies which misses headings might help. The comparison with A-v2 at the same token budget remains planned. [Run 1 failure sheet](runs/2026-12-04-version-a-dev/run1-failures.csv), [run 2 failure sheet](runs/2026-12-04-version-a-dev/run2-failures.csv)

### 7 December 2026 — Version A development miss review

I checked the saved rankings from [run 1](runs/2026-12-04-version-a-dev/run1.jsonl), [run 2](runs/2026-12-04-version-a-dev/run2.jsonl) and [run 3](runs/2026-12-04-version-a-dev/run3.jsonl). All three had the same six top-five misses on 50 development questions, with identical top-five articles and gold ranks for those misses. Each question counts once. The [review sheet](runs/2026-12-07-dev-review/misses.csv) records the rankings and reasoning against the [article bodies and headings](data/articles.jsonl).

| Likely cause | Count | Questions | Why the search may have missed the article |
|---|---:|---|---|
| Vocabulary | 2 | Q024, Q130 | The question uses everyday words. The article and its heading use legal terms. |
| Missing context | 2 | Q005, Q092 | Several articles cover the same topic. The headings help show which rule fits the question. |
| Both | 2 | Q025, Q101 | The question and the law use different words. The headings also help show which rule applies. |
| Other | 0 | — | Neither explanation fits. |

Headings may help with four of the six questions. We will check which of those four B and A-v2 find when both have the same token budget.

## Review and next milestone

The post-freeze review checked every question against its cited article and found no clear misassignment. It flagged optional wording refinements for Q043 (replacement tenant), Q110 (inheritance share) and Q134 (co-ownership). The review also confirmed that the local ZIP contains the same questions, splits and article corpus as the milestone folder.

On 2 December the live Milestone 1 section matched the saved handout. The upload receipt and timestamp are recorded separately in Gradescope. [Course handout](https://www.composablesystems.org/courses/engineering-ai-systems/fa2026/projects/project-3/#milestone-1)

The scorer now ignores paragraph numbers. The plan after Milestone 2 was to score A on the frozen test set and label its misses before implementing B. [Milestone 2 requirements](project_handout.html#milestone-2)

## Test set freeze

The 100-question Milestone 1 test set is frozen as submitted. On 2 December, the root CSV, the milestone folder CSV and the CSV inside the local submission ZIP matched byte for byte. Use the development set for iteration and score the first version before implementing the first experimental change. The final comparison uses the frozen test set from the submission.

## 7 December 2026 — Frozen retrieval baseline before B

At `d58039a`, A retrieved the original gold article for 54, 70, 77, 82 and 86 of 100 questions at ranks 1, 3, 5, 10 and 20 respectively. [Saved rankings](runs/2026-12-07-a-test/rankings.txt) and [23 top-five misses](runs/2026-12-07-a-test/misses.csv) preserve the comparison before any heading changes. This run measured retrieval only. The test CSV matched the submitted ZIP byte for byte. This checkout has no separate CSV under milestone-1. Review of alternative articles across all versions remains pending.

## 7 December 2026 — Version B with article headings

[Retrieval](scripts/baseline.py) and the [answer runner](scripts/run_baseline.py) now use the same article text. A remains the default and uses only the body. B joins the existing heading path with ` > `, including the printed article number, then adds a newline and the unchanged body. This gives the search model and the answer model the section context. The question, bge-m3 model, ranking method, top-five limit and generation settings stay the same.

Build the separate local index with `python3 scripts/baseline.py index --version B`. Use `python3 scripts/baseline.py search "Can I ask for written reasons for dismissal?" --version B` to inspect a ranking. For a development answer run, supply a fresh output path to `python3 scripts/run_baseline.py --version B runs/<new-folder>/answers.jsonl`. The index is generated locally and excluded from Git.

Both offline tests passed again on 8 December 2026 before the temporary test script was removed. They checked embedding inputs, answer prompts, the default A path and separate index selection. The answer check used a simulated API response. The token-matched A-v2 comparison and live B answer evaluation remain planned.

The index check confirmed that A and B cover the same 2,757 article IDs as the corpus. Each pair of vectors differed in value and had the same dimensions. On the 50 development questions, [B](runs/2026-12-07-b-dev/rankings.txt) found the gold article first on 34 questions and in the top five on 39. [A](runs/2026-12-04-version-a-dev/run1.jsonl) scored 36 and 44 respectively. At five results, B recovered Q025 and Q092 but lost seven questions that A found. The [paired ranks](runs/2026-12-07-b-dev/comparison.csv) show a net loss of five. This compares equal article counts. The equal-token comparison is still pending.

## 8 December 2026 — A-v2 at two token budgets

[A-v2](scripts/baseline.py) tests whether more plain articles help at the same token limit as B. It embeds each question once and searches both existing indexes. For each question it counts B’s first one or five articles, including IDs, headings, bodies and separators. It takes whole articles in A’s order until the next would exceed that limit. It never skips ahead or truncates text. The shared question and instructions are excluded. If the first article exceeds the limit, the [answer runner](scripts/run_baseline.py) skips generation and the [failure sheet](scripts/failures.py) records a retrieval miss.

| B budget | Mean plain articles | A-v2 hits | B hits |
|---|---:|---:|---:|
| [First article](runs/2026-12-08-av2-dev/top1.txt) | 1.38 | 37/50 | 34/50 |
| [First five articles](runs/2026-12-08-av2-dev/top5.txt) | 8.78 | 49/50 | 39/50 |

A-v2 found more original gold articles at both limits on development data. All selections matched the saved [A](runs/2026-12-04-version-a-dev/run1.jsonl) and [B](runs/2026-12-07-b-dev/rankings.txt) rankings. Independent token counts confirmed that each selection fit and the next article would exceed the budget. Every case fit at least one article. Temporary tests also checked a simulated empty selection and a mocked answer request. Live answer quality, statistical significance and frozen A-v2 results remain untested.

Install with `python3 -m pip install -r requirements.txt`. The first use downloads the tokenizer vocabulary. With both indexes built and Ollama running, use `python3 scripts/baseline.py evaluate data/2026-12-01/dev.csv --version A-v2 --k 1` and repeat with `--k 5`. Retrieval uses GPT-4o-mini’s o200k_base encoding. For development answers use `python3 scripts/run_baseline.py runs/<new-folder>/answers.jsonl --version A-v2 --k 5`. The answer runner uses the configured model’s tokenizer.

## 8 December 2026 — Milestone 3 peer-testing freeze

The [single-question command](scripts/ask.py) shares retrieval and answer generation with the development runner. Peers can supply new questions without an evaluation CSV. The [frozen ZIP](milestone-3.zip) includes the [setup guide](milestone-3/README.md), code, pinned dependency, corpus and both indexes. Credentials, experiment outputs and question sets are excluded. SHA-256 is `cd3a0837061c1f29f54fddd9fca1a7929d6aadf4552b797970189da767bb69f4`. The archive passed its integrity check. A clean Python 3.9.6 environment installed the dependency and loaded both indexes. All code and data matched the extracted files used for live checks. Only the guide’s Python version guidance changed afterward.

On a new fictional train-ticket question, [A](runs/2026-12-08-peer-check/A.txt), [B](runs/2026-12-08-peer-check/B.txt) and [A-v2](runs/2026-12-08-peer-check/A-v2.txt) all returned usable answers with citations from their supplied articles. None retrieved CO:327a, the general expenses article identified in the [development review](runs/2026-12-07-dev-review/misses.csv). A-v2 applied motor vehicle expenses to a train ticket. This check verified execution and exposed a citation problem. It does not establish legal accuracy. Submission and in-class peer testing are pending.

## 9 December 2026 — Rebuilt Milestone 3 peer package

Replaced the [Milestone 3 ZIP](milestone-3.zip) to remove development evaluation scripts from the peer package. The CLI and evaluation runner share answer generation and citation scoring through runtime modules. The peer CLI now surfaces service and configuration exceptions directly and still checks for missing credentials and unusable model responses. The corpus and both indexes came from the previous ZIP. The rebuilt archive passed its integrity check, and the extracted CLI ran for A, B and A-v2 with mocked services and a mock tokenizer for A-v2. The scorer check also passed. SHA-256 is `2e68442c693386fb97c90f1d087d298e152b3af7887f6623c3ff2bbdf3c6a075`.

## 9 December 2026 — Live Milestone 3 check

Ran the repository CLI at `2122de6` with local bge-m3, the course GPT-4o-mini endpoint and k=5. The four runtime scripts, article corpus and both indexes matched the ZIP byte for byte. Three new fictional questions covered residential lease termination, resignation in year six and age of majority. Reference articles were chosen from the corpus before execution. The frozen test set was unused.

[All nine calls](runs/2026-12-09-live/) returned usable answers consistent with the corpus on the main points. Each context included the expected article. The project scorer accepted 2/3 citations for A and 3/3 each for B and A-v2, including paragraph-qualified citations. [A’s lease answer](runs/2026-12-09-live/A-CO266c.json) cited CO:266a, which does not specify the three-month rule in CO:266c. The context check therefore passed despite the citation error. [Recorded API charges](EXPERIMENT_LOG.md) totaled USD 0.001095. This small smoke test verifies live execution and cannot establish a ranking.

## 11 December 2026 — Comparison runner

The new [comparison runner](scripts/compare.py) runs A, B and A-v2 on the development or test split, several times each, with the same five-article setting. The handout asks for repeated runs and a difference larger than the variation between them, so each version runs three times by default. The development split is the default, and the test split runs only with `--split test`. Each call writes a new folder with the settings and commit, the full record of every run, a `results.csv` with one row per question, and a `summary.csv` with each run's correct citations, gold-in-context count, tokens and cost, then each version's mean, minimum, maximum and standard deviation. Existing folders are never reused. The full records keep the format that the [failure sheet script](scripts/failures.py) reads.

Verification used real local retrieval and a simulated course API, so it cost nothing and is not an experiment. On Q001, Q005, Q024 and Q092, with two runs per version, every selection matched the saved [A](runs/2026-12-04-version-a-dev/run3.jsonl), [B](runs/2026-12-07-b-dev/rankings.txt) and [A-v2](runs/2026-12-08-av2-dev/top5.txt) results, including A-v2's token counts. Simulated unusable replies scored 0, and the failure sheet script read the saved records. Unknown IDs, zero repeats and an existing folder stopped the run before any call. Two test questions ran with `--split test`. The test CSV still matched the Milestone 1 ZIP byte for byte.

The B index was restored from the [Milestone 3 ZIP](milestone-3.zip). The local A index file differed from the packaged one, but all 2,757 vectors were identical. The pinned tiktoken 0.13.0 has no wheel for Python 3.15, so A-v2 was checked with Python 3.12. A and B also ran under Python 3.9.6. The repository now records Python 3.12 in [.python-version](.python-version), and [requirements.txt](requirements.txt) pins tiktoken's dependencies too. A fresh environment created by uv from these two files used Python 3.12.13 and loaded the GPT-4o-mini tokenizer. The [README](README.md#setup) now lists the setup steps and the single command that repeats the test comparison.

## 11 December 2026 — A, B and A-v2 on the development and test sets

Both runs used the [comparison runner](scripts/compare.py) with three runs per version, five articles for A and B, and for A-v2 the whole plain articles that fit in the tokens of B's first five. Answers came from gpt-4o-mini at temperature 0. The development run used commit `4315317` and the test run `b4d21ac`, with no uncommitted changes in scripts or data. The nine development runs cost 0.061630 USD and the nine test runs 0.121943 USD. The outputs are in [runs/2026-12-11-dev-compare](runs/2026-12-11-dev-compare) and [runs/2026-12-11-test-compare](runs/2026-12-11-test-compare), and each run has a line in the [experiment log](EXPERIMENT_LOG.md). The results are reported after the cause labels of A's test misses (see next section).

## 11 December 2026 — Cause labels for A's test misses

After the test run, we labelled each of A's 23 test misses with a cause, using only the question, the gold article and A's first five articles. We did not look neither at the results of B/A-v2 (to not be biased during the check), nor at which questions B or A-v2 got right while labelling. The causes and reasons are in the [review sheet](runs/2026-12-11-test-compare/A/misses-run1.csv).

| Cause | Misses |
|---|---|
| vocabulary | 17 |
| missing context | 2 |
| both | 1 |
| other | 3 |

Most misses are about vocabulary, so we expect B to fix few of them: the headings add new information only in Q063, Q093 and Q108. "Other" covers Q117, where another article found answers the question as well as the gold one, and Q011 and Q121, where the words are close and the headings add nothing new.

## 11 December 2026 — Results of A, B and A-v2

The [paired comparison script](scripts/paired.py) counts, for each pair of versions, the questions that only one of them gets right, and applies the exact McNemar test from the proposal.

| Version | Dev: gold article sent | Dev: correct citations, runs 1–3 | Test: gold article sent | Test: correct citations, runs 1–3 | Test: prompt tokens per run |
|---|---:|---:|---:|---:|---:|
| A | 44/50 | 43, 43, 43 | 77/100 | 73, 73, 73 | 49,572 |
| B | 39/50 | 38, 38, 38 | 73/100 | 72, 72, 72 | 86,489 |
| A-v2 | 49/50 | 45, 47, 45 | 82/100 | 73, 71, 72 | 80,175 |

Sources: development [summary](runs/2026-12-11-dev-compare/summary.csv) and [paired counts](runs/2026-12-11-dev-compare/paired.txt), test [summary](runs/2026-12-11-test-compare/summary.csv) and [paired counts](runs/2026-12-11-test-compare/paired.txt). Retrieval gave the same articles in all three runs, so each version has one "gold article sent" count.

**Headings did not help retrieval.** On the test set, A sent the gold article on 6 questions where B did not, and B on 2 where A did not (exact McNemar p = 0.29). On the development set the split was 7 against 2 (p = 0.18). B sent 74% more prompt tokens than A on the test set.

**Headings did not help at any number of retrieved articles.** B's retrieval on the test set was run again on its own on 11 December, and it ranked the same articles as B in the comparison runs. Against A's retrieval run of 7 December, B found fewer gold articles at k = 1, 3 and 5, the same at 10 and one more at 20. No difference was significant (all p ≥ 0.29). B's first k articles were 1.6 to 1.9 times as long as A's. At about the same length, A found more: 82 gold articles in its first 10, with 883 tokens, against 73 in B's first 5, with 792 tokens. This is the data for Graph 1 of the proposal.

| k | A | B | B − A | Only A | Only B | McNemar p | A tokens | B tokens |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 54 | 51 | −3 | 11 | 8 | 0.65 | 92 | 149 |
| 3 | 70 | 68 | −2 | 6 | 4 | 0.75 | 250 | 477 |
| 5 | 77 | 73 | −4 | 6 | 2 | 0.29 | 422 | 792 |
| 10 | 82 | 82 | 0 | 4 | 4 | 1.00 | 883 | 1,588 |
| 20 | 86 | 87 | +1 | 3 | 4 | 1.00 | 1,829 | 3,196 |

Recall is out of 100 test questions. Tokens are the mean length of the first k articles as the answer model receives them, counted with o200k_base as for A-v2. Sources: [A's rankings](runs/2026-12-07-a-test/rankings.txt), [B's rankings](runs/2026-12-11-b-test/rankings.txt) and the [comparison](runs/2026-12-11-b-test/recall-a-vs-b.csv), which lists the questions only A or only B finds at each k, produced by [recall_at_k.py](scripts/recall_at_k.py) without embedding or API calls. The script also checks that its counts match the recall printed in both ranking files.

![Graph 1: recall@k against tokens retrieved, one line for A and one for B](runs/2026-12-11-graphs/graph1-recall-vs-tokens.png)

Graph 1 shows the recall table above. Each point is one k (1, 3, 5, 10 and 20), placed at the tokens of the first k articles. B's points lie further right because the headings make its articles 1.6 to 1.9 times as long. Where the two lines overlap, A's is higher: for the same number of tokens, A retrieved the gold article more often.

The three graphs are drawn by [graphs.py](scripts/graphs.py) from the saved result files, without API calls. It uses matplotlib, now pinned in [requirements.txt](requirements.txt) with its dependencies.

**At the same token limit, more plain articles retrieved more gold articles than headings.** On the test set, A-v2 sent the gold article on 10 questions where B did not, and B on 1 where A-v2 did not (p = 0.012). On the development set the split was 10 against 0 (p = 0.002). The proposal uses this comparison to decide whether B helped, so B did not win.

We added the comparison at B's first article because five articles leave little room for headings to help: on development, A ranked the gold article in its top 8 for 47 of 50 questions but first for only 36. The same comparison at B's first one and first three articles, computed from the saved rankings, points the same way. Within the tokens of B's first three articles, A-v2 found 77 gold articles against B's 68 (10 against 1, p = 0.012). Within the tokens of B's first article, it found 56 against 51, which is not significant (12 against 7, p = 0.36); the development run of 8 December had given 37 against 34. At B's first five, the selections are identical to the A-v2 runs above.

| B's first k articles | B | A-v2 | Only B | Only A-v2 | McNemar p | A-v2 articles | A-v2 tokens | B tokens |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 51 | 56 | 7 | 12 | 0.36 | 1.68 | 105 | 149 |
| 3 | 68 | 77 | 1 | 10 | 0.012 | 5.43 | 416 | 477 |
| 5 | 73 | 82 | 1 | 10 | 0.012 | 9.04 | 728 | 792 |

Source: the [comparison](runs/2026-12-11-b-test/recall-a-vs-b.csv) from [recall_at_k.py](scripts/recall_at_k.py), which selects A-v2's articles with the same function as the runner. Larger k would need more than the 20 articles saved for each question in A's ranking.

**The extra articles did not produce more correct citations.** On the test set, A, B and A-v2 had 71 to 73 correct citations, and no pair differed significantly in any run (all p > 0.7). A-v2 sent the gold article but cited another article in 9, 11 and 10 test questions across the three runs, against 4 for A and 1 for B. A-v2 sent 9.04 articles per test question on average ([results](runs/2026-12-11-test-compare/results.csv)), and the model chose the wrong article among them more often.

![Graph 3: correct citations against prompt tokens per question for A, B and A-v2](runs/2026-12-11-graphs/graph3-citations-vs-tokens.png)

Graph 3 shows the correct citations of each version, the mean of three runs, against the prompt tokens per question. A used 496 tokens per question, A-v2 802 and B 865. All three had 72 or 73 correct citations, so the extra tokens did not help.

**Variation between runs was small.** A and B gave the same citation result on every question in all three runs. A-v2 changed on 2 questions in each split (Q114 and Q130 on development, Q046 and Q049 on test). Differences of one or two correct citations are within this variation.

**The test set was harder than the development set.** A's correct citations fell from 43/50 (86%) to 73/100 (73%). The drop came from retrieval: the gold article was sent for 88% of development questions and 77% of test questions. When it was sent, A cited it in 43 of 44 development cases and 73 of 77 test cases. The retrieval-only run of 7 December had already found the same 77/100. With 50 questions, the 95% Wilson interval for 43/50 is 74% to 93%, so the development figure was uncertain.

**B fixed 2 of A's 23 test misses, and neither was one where we expected the headings to help.** B sent the gold article for Q078 and Q098 and cited it in all three runs. Both were labelled vocabulary, and Q078 was a close call between vocabulary and missing context. B fixed none of the three misses where the headings add information the article text lacks (Q063, Q093, Q108). The prediction that B would fix few misses held, but not the prediction of which ones. With two fixes, the sample is too small to say more. B ranked the gold article higher than A in 10 of the 23 misses, but only these two reached the top five. Against them, B lost 6 questions where A had sent the gold article, which explains 73 against 77.

**A-v2 recovered the five near misses, whatever their cause.** A-v2 sent the gold article for Q078, Q093, Q117, Q121 and Q133, the five misses where A had ranked it 6th to 9th. Every other miss was ranked 14th or lower by A, beyond the 6 to 13 articles A-v2 sent for any of the misses. The model cited the gold article in every run only in Q121 and Q133. In Q078, Q093 and Q117 it cited another of the articles sent; in Q117 this was CC:603, the possible second valid article. So B and A-v2 each turned 2 of A's 23 misses into correct citations, B through the headings and A-v2 through the larger number of articles.

| Cause | Misses | B sends the gold article | B cites it in every run | A-v2 sends the gold article | A-v2 cites it in every run |
|---|---:|---:|---:|---:|---:|
| vocabulary | 17 | 2 | 2 | 2 | 1 |
| missing context | 2 | 0 | 0 | 1 | 0 |
| both | 1 | 0 | 0 | 0 | 0 |
| other | 3 | 0 | 0 | 2 | 1 |
| total | 23 | 2 | 2 | 5 | 2 |

Graph 2 below shows the first two columns of this table: A's misses by cause, and how many B fixed by sending the gold article. Per-miss results for [B](runs/2026-12-11-test-compare/B/did-b-solve-a-misses-run1.csv) and [A-v2](runs/2026-12-11-test-compare/A-v2/did-a-v2-solve-a-misses-run1.csv), produced by [did_it_solve.py](scripts/did_it_solve.py) without API calls. The script was checked first on synthetic runs covering every verdict.

![Graph 2: A's 23 test misses by cause, and how many B fixes by sending the gold article](runs/2026-12-11-graphs/graph2-misses-by-cause.png)

**Claim.** DAPR reports that putting the document title in front of each passage improved retrieval on 4 of 5 datasets, most on questions that need the document's context. Here, full heading paths did not improve retrieval of Swiss law articles over plain bodies. Spending the same tokens on more plain articles retrieved significantly more gold articles. B also did not fix the test misses where the headings add context that the article text lacks. These results do not support the claim in this setting.

### 11 December 2026 — Shared alternative-article review on the frozen test set

The review pooled the articles actually sent by A, B and A-v2 for the 29 distinct questions where at least one version missed the original gold at the five-article budget. We reviewed the misses of all three versions, not only A's: A-v2 retrieves every article A retrieves, so extra articles found only among A's misses would count for A-v2 more often than for B. It used the earlier cause notes for 23 questions and added the six outside A’s miss list. The assistant assessed the corpus text for each candidate. Acceptance required a rule that answers the question on the stated facts, including a direct implication of the text. These are post-hoc, AI-assessed labels. The [shared file](runs/2026-12-11-extra-gold/extra-gold.csv) records candidates, decisions, reasons and earlier team notes.

Seven alternative question–article pairs qualified across four questions. Q051 accepts CO 82 on simultaneous performance. Q077 accepts CC 102 because the ceremony requires each person’s present consent. Q117 accepts CC 603 on heirs’ liability, confirming the team’s note. Q119 accepts CC 571, 575, 588 and 593 for the narrow question of whether an heir can disclaim. Q121 asks for the deadline from official notice, so the same procedural articles do not qualify there.

| Version | Original → revised retrieval /100 at five-article budget | Original → revised correct citations /100, runs 1–3 |
|---|---|---|
| A | 77 → 79 | 73, 73, 73 → 76, 76, 76 |
| B | 73 → 76 | 72, 72, 72 → 73, 73, 73 |
| A-v2 | 82 → 84 | 73, 71, 72 → 76, 74, 75 |

The [offline rescorer](scripts/rescore_extra_gold.py) used the same shared file for all nine saved runs. All 900 original per-case retrieval and citation scores matched the prior results, and the frozen test CSV matched the Milestone 1 ZIP byte for byte. [Per-case results](runs/2026-12-11-extra-gold/scores/results.csv).

With B’s first article as the token budget, B retrieved an accepted article for 51 questions and A-v2 for 57 (7 B-only, 13 A-v2-only, exact two-sided McNemar p = 0.2632). At five articles the split was 1 B-only and 9 A-v2-only (p = 0.0215). The original conclusions hold under this shared alternative list. The review pool was defined at the five-article budget, so the top-one rescore does not imply a separate review of every top-one miss. At three articles B scored 71 and A-v2 scored 79 (1 B-only, 9 A-v2-only, p = 0.0215). The rescorer prints the totals and paired comparisons and saves one per-case CSV.

## 11 December 2026 — Answer quality on the test set

The citation score checks which article an answer cites, not what the answer says. To check the answers themselves, a model graded every run 1 test answer that cites the gold article, as planned in the proposal. The grader reads the question, the gold article and the answer, and says whether the answer reaches the right conclusion without a material error. Answers citing another article were not graded, because the citation score already counts them as wrong. [Grader script](scripts/grade_answers.py)

**Checking the grader against our hand grades.** Before grading the test, the grader graded 51 answers we had already graded by hand, without seeing our grades: the 43 answers of A's development run 1 that cite the gold article, read on 4 December, and the 8 Milestone 1 answers that cite it. Five of the 51 were wrong. The proposal trusts the grader only if it agrees with at least 90% of our grades. [Hand grades](runs/2026-12-11-answer-grades/hand-grades.csv)

| Grader | Agrees with our grades | Wrong answers found | Cost (USD) |
|---|---:|---:|---:|
| gpt-4o-mini | 48/51 (94%) | 2 of 5 | 0.003 |
| gpt-6.2-sol | 49/51 (96%) | 5 of 5 | 0.049 |

Only 5 of the 51 answers are wrong, so a grader that accepts every answer would also agree on 46/51 (90%). Finding the wrong answers therefore matters more than the agreement. gpt-4o-mini, the model that also wrote the answers, missed three of them (Q135, Q003 and Q145). gpt-6.2-sol found all five. It disagreed with us only on Q072 and Q136, which we had counted as correct but noted as borderline on 4 December. We therefore used gpt-6.2-sol for the test. [gpt-4o-mini check](runs/2026-12-11-answer-grades/gpt-4o-mini/check.csv), [gpt-6.2-sol check](runs/2026-12-11-answer-grades/gpt-6.2-sol/check.csv)

![Graph 5: share of our hand grades each grader agreed with, and share of the five answers we graded wrong that it found, for gpt-4o-mini and gpt-6.2-sol](runs/2026-12-11-graphs/graph5-grader-check.png)

Graph 5 shows this comparison. Both graders agree with most of our grades, because most answers are correct, but only gpt-6.2-sol finds the answers we graded wrong. It is drawn by [graphs.py](scripts/graphs.py) from the two check files.

**Test results.** Of the 218 test answers that cite the gold article, the grader judged 200 correct (92%).

| Version | Cites the gold article | And the answer is correct |
|---|---:|---:|
| A | 73 | 69 |
| B | 72 | 65 |
| A-v2 | 73 | 66 |

We count an answer as fully correct when it cites the gold article and the grader judges it correct. To compare two versions, we went through the 100 test questions of run 1 and counted the questions where only one of the two versions gave a fully correct answer. The p-value comes from the exact two-sided McNemar test on these two counts, the same test the proposal uses for retrieval and citations. No pair of versions differed significantly: B against A-v2 7 against 8 (p = 1.00), A against B 8 against 4 (p = 0.39), A against A-v2 5 against 2 (p = 0.45). The [paired comparison](runs/2026-12-11-answer-grades/gpt-6.2-sol/paired.csv) lists the questions behind each count. It is produced from the per-answer grades, without API calls, by `python3 scripts/grade_answers.py compare`.

The wrong answers come from 9 questions, and four of them (Q014, Q060, Q111 and Q120) were wrong in all three versions. When the model cites the right article, its answer is usually correct, and neither the headings nor the extra articles changed this. Only run 1 was graded, and the grader was checked on 51 answers with only five wrong ones. [Per-answer grades](runs/2026-12-11-answer-grades/gpt-6.2-sol/test.csv), [requests and responses](runs/2026-12-11-answer-grades/gpt-6.2-sol/test.jsonl)

![Graph 4: run 1 test answers of A, B and A-v2, split into right article and correct answer, right article but wrong answer, and another article cited](runs/2026-12-11-graphs/graph4-answer-reliability.png)

Graph 4 shows the 100 test answers of each version in three groups. The red part, answers that cite the right article but are wrong, is small in every version: when the system cites the right article, the answer is almost always correct. Most failures are citations of another article, shown in grey, which the citation score already counts. The graph is drawn by [graphs.py](scripts/graphs.py) from the [per-answer grades](runs/2026-12-11-answer-grades/gpt-6.2-sol/test.csv).
