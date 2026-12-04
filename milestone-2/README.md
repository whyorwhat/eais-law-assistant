# Swiss law assistant · Milestone 2: the simple version

The simple version answers each question with one model call. It retrieves the top five articles with baseline A, which embeds them with bge-m3 through local Ollama. It then sends their text and the question to gpt-4o-mini at temperature 0 and asks for JSON with an answer and one article ID. The [main README](../README.md) describes the law texts and the question data, and the [proposal](../project-proposal.md) describes the experiment.

## What we hand in

| Requirement | Where |
|---|---|
| Code of the simple version | [scripts/run_baseline.py](../scripts/run_baseline.py), with retrieval in [scripts/baseline.py](../scripts/baseline.py) |
| Evaluation loop | Each run scores every citation with [scripts/check_scorer.py](../scripts/check_scorer.py) and saves usability, cost and time. [scripts/failures.py](../scripts/failures.py) builds the failure sheets and counts the groups. `baseline.py evaluate` measures retrieval recall. |
| Failures, grouped and counted | The two hand-labelled failure sheets and the summary [below](#failures-grouped-and-counted) |
| Experiment log | [EXPERIMENT_LOG.md](../EXPERIMENT_LOG.md), one line per run |
| Saved runs | [runs/2026-12-04-version-a-dev/](../runs/2026-12-04-version-a-dev/) |

## How to run it

You need Python 3 and [Ollama](https://ollama.com) running locally. There are no Python packages to install, and the scripts were tested with Python 3.15. Run every command from the repository root.

Download the embedding model and index the articles once. Indexing embeds all 2,757 articles into `data/baseline.sqlite3`.

```sh
ollama pull bge-m3
python3 scripts/baseline.py index
```

Create a `.env` file in the repository root with the course API settings. Git ignores this file. Variables set in the environment override it.

```sh
OPENAI_BASE_URL=<course API base URL, without /chat/completions>
OPENAI_API_KEY=<your key>
# Optional. The default is gpt-4o-mini
COURSE_MODEL=gpt-4o-mini
```

Run the simple version on the 50 development questions:

```sh
python3 scripts/run_baseline.py runs/<new-folder>/run1.jsonl
```

The script writes one JSON line per question with:

- the question and its gold article;
- the 20 retrieved article IDs;
- the request and the raw response, including its cost;
- whether the answer was usable, the cited article and its citation score.

It prints nothing while it runs. A run takes about a minute and a half and costs about 0.005 USD. The output file must not exist yet: the script stops rather than overwrite an earlier run.

Count the results and build a failure sheet:

```sh
python3 scripts/failures.py runs/<new-folder>/run1.jsonl
```

The script prints the cost and the number of questions in each failure group. It writes `run1-failures.csv` next to the run, with one row per question and a proposed group. Given two runs, it also lists the questions whose result differs between them. It never overwrites an existing sheet. `python3 scripts/failures.py --help` describes the groups.

A citation scores 1 if it names a gold article. A paragraph number after the article is ignored, so CO:323:4 matches CO:323. A letter suffix is not ignored, so CO:336 does not match CO:336c. `python3 scripts/check_scorer.py` checks both cases. To evaluate retrieval alone, without model calls, run `python3 scripts/baseline.py evaluate data/2026-12-01/dev.csv`.

## Failures, grouped and counted

On 4 December the simple version ran twice on the development set at commit `141baf5`. The runs cost 0.005373 and 0.005263 USD. Every answer was read against the gold article's text. An answer passed only if it cited the right article and reached the correct conclusion without a material error. The group and a note for each failure are in the [run 1 failure sheet](../runs/2026-12-04-version-a-dev/run1-failures.csv) and the [run 2 failure sheet](../runs/2026-12-04-version-a-dev/run2-failures.csv).

| Group | Run 1 | Run 2 | Meaning |
|---|---:|---:|---|
| Retrieval miss | 6 | 6 | The gold article was not among the five given to the model |
| Citation format | 6 | 6 | Right article and correct answer, cited with a paragraph number |
| Wrong article chosen | 1 | 1 | The gold article was given, but the model cited another one |
| Wrong answer | 1 | 0 | Right article, but the answer contains a material error |

- **Citation format was a scoring problem.** The scorer used in these runs counted CO:323:4 as wrong against CO:323. We fixed the scorer to ignore paragraph numbers before any test-set run. A third run confirmed the fix: 43/50 citations and no citation-format cases. [Run 3](../runs/2026-12-04-version-a-dev/run3.jsonl), [run 3 failure sheet](../runs/2026-12-04-version-a-dev/run3-failures.csv)
- **Real failures:** 8 in run 1 and 7 in run 2. Retrieval misses are the largest group in both runs: Q005, Q024, Q025, Q092, Q101 and Q130. Q114 reversed the rule although its gold article was ranked first. Q135 misstated the rule in run 1 only.
- **Differences between the two runs:** the group changed for five questions. In four of them (Q007, Q035, Q070 and Q141) only the paragraph number changed. Q135 was wrong in run 1 and correct in run 2. Q101 stayed a retrieval miss but cited a different article.
- **First change:** version B prefixes each article with its heading path, to target the retrieval misses. Most misses confused neighbouring articles that the headings tell apart, such as "Expenses › In general" and "Expenses › Motor vehicle". We will compare B with A-v2 at the same token budget.

The [report](../PROJECT_REPORT.md#milestone-2-results-so-far) gives the details for each group.
