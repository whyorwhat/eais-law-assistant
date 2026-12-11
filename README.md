# EAIS law assistant

This system answers legal questions about Swiss private law by retrieving articles of the Civil Code and the Code of Obligations and writing a short answer that cites them. The experiment is described in [project-proposal.md](project-proposal.md).

For the Milestone 2 submission, see [milestone-2/README.md](milestone-2/README.md). It covers the simple version, how to run it, and its failures grouped and counted.

## Setup

Use Python 3.12, as recorded in [.python-version](.python-version). The pinned tiktoken has no prebuilt package for Python 3.15. From the repository root:

```sh
python3.12 -m venv .venv          # or: uv venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
ollama pull bge-m3
```

Keep Ollama running, either the app or `ollama serve`. Create a file named `.env` in the repository root with your course credentials. Use the base URL without the final `/chat/completions`.

```text
OPENAI_BASE_URL=your_course_base_url
OPENAI_API_KEY=your_course_key
```

Build the two article indexes once. Git does not store them.

```sh
python3 scripts/baseline.py index --version A
python3 scripts/baseline.py index --version B
```

To repeat the comparison of A, B and A-v2 on the frozen test set, three runs each:

```sh
python3 scripts/compare.py --split test
```

The results are saved in `runs/<date>-test-compare/`: `summary.csv` has the scores per run and per version, and `results.csv` has every answer. Without `--split test` the same command runs on the development set. See `python3 scripts/compare.py --help` for the other options.

A grader model checks what the answers say:

```sh
python3 scripts/grade_answers.py check     # grade 51 hand-graded answers and compare with our grades
python3 scripts/grade_answers.py test      # grade the run 1 test answers of A, B and A-v2 that cite the gold article
python3 scripts/grade_answers.py compare   # compare the versions again from the saved grades, without API calls
```

`grade_answers.py` uses gpt-6.2-sol unless `--model` names another model, and saves its files in `runs/2026-12-11-answer-grades/<model>/`. `check` compares the model's grades with our hand grades in `runs/2026-12-11-answer-grades/hand-grades.csv`. `test` runs only if they agree on at least 90%, and writes the grades and a McNemar comparison of the versions. Neither command overwrites existing files.

Five more scripts read the saved results and make no API calls:

```sh
python3 scripts/paired.py runs/<date>-test-compare   # paired comparison and McNemar test
python3 scripts/did_it_solve.py                      # which of A's test misses B and A-v2 fix, by cause
python3 scripts/recall_at_k.py                       # recall at k for A and B, and for A-v2 at B's length, on the test set
python3 scripts/rescore_extra_gold.py runs/2026-12-11-extra-gold/extra-gold.csv <new folder>   # rescore with alternative articles
python3 scripts/graphs.py                            # the three graphs of the proposal and two on answer reliability
```

`paired.py` compares the versions question by question and writes `paired.txt` in the run folder, unless one is already there. `did_it_solve.py` reads the labelled misses of A in `runs/2026-12-11-test-compare/A/misses-run1.csv` and the three runs of B and A-v2 in the same folder. It writes `B/did-b-solve-a-misses-run1.csv` and `A-v2/did-a-v2-solve-a-misses-run1.csv` there and prints the counts by cause. `recall_at_k.py` reads the rankings that `baseline.py evaluate` saved for A in `runs/2026-12-07-a-test/` and for B in `runs/2026-12-11-b-test/`, and writes `recall-a-vs-b.csv` next to B's rankings. For k = 1, 3 and 5 it also selects A-v2's articles within the tokens of B's first k. `rescore_extra_gold.py` scores the nine saved test runs again, also accepting the alternative articles listed in `extra-gold.csv`. It writes `results.csv` in a new folder and prints the totals and paired comparisons. `graphs.py` reads the files written by the scripts above and the test `summary.csv`, and saves five graphs as PNG files in `runs/2026-12-11-graphs/`.

## Law versions

We use the English versions of both acts that were in force on 27 November 2026, as published on [Fedlex](https://www.fedlex.admin.ch). We downloaded them that day as Akoma Ntoso XML and never edit them.

| Act | SR | Language | Version (in force from) | File |
|---|---|---|---|---|
| Swiss Civil Code | 210 | English | 1 July 2026 | [data/laws/SR210_CC_en_20260701.xml](data/laws/SR210_CC_en_20260701.xml) |
| Code of Obligations | 220 | English | 1 October 2026 | [data/laws/SR220_CO_en_20261001.xml](data/laws/SR220_CO_en_20261001.xml) |

- English is not an official language of Switzerland. The English texts are translations for information and have no legal force. The binding versions are the German, French and Italian ones.
- Fedlex has already published newer versions in German, French and Italian only: the Civil Code as of 1 January 2027 and the Code of Obligations as of 1 July 2027. We don't use them, and our gold articles refer to the versions above.

To download the same files again:

```sh
curl -o data/laws/SR210_CC_en_20260701.xml https://fedlex.data.admin.ch/filestore/fedlex.data.admin.ch/eli/cc/24/233_245_233/20260701/en/xml/fedlex-data-admin-ch-eli-cc-24-233_245_233-20260701-en-xml.xml
curl -o data/laws/SR220_CO_en_20261001.xml https://fedlex.data.admin.ch/filestore/fedlex.data.admin.ch/eli/cc/27/317_321_377/20261001/en/xml/fedlex-data-admin-ch-eli-cc-27-317_321_377-20261001-en-xml.xml
shasum -a 256 data/laws/*.xml

```

## Article collection and question drafting

Run `python3 scripts/build_articles.py` from the repository root to rebuild
`data/articles.jsonl` from the pinned XML. Each line has an article ID, the
source XML identifier, the body for baseline retrieval, and an ordered heading
path for version B. Main article IDs use the printed citation because some XML
identifiers are duplicated or disagree with the printed article number.
Final and transitional provisions keep their scoped XML identifiers.
Editorial footnotes, empty provisions, and repeal-only placeholders are omitted.

In `data/question_draft.csv`, each author fills their assigned rows using
everyday English and records the source URL that inspired the scenario.
Enter the exact corpus IDs of all articles accepted as correct, separated by
a vertical bar if there are several. The other author checks the question and
IDs against the pinned law and sets review_status to reviewed or revise.
Resolve disagreements or replace the case before freezing the split.

## Baseline retrieval

Baseline A embeds each article body with bge-m3 through local Ollama and stores the vectors in SQLite. Each question uses the same model. We rank all articles by dot product, which gives cosine similarity for Ollama's unit-length embeddings. With this small corpus, exact search keeps the implementation simple.

With Ollama running, use the following commands from the repository root:

```sh
ollama pull bge-m3
python3 scripts/baseline.py index
python3 scripts/baseline.py search "Can my employer pay me instead of giving me time off?"
python3 scripts/baseline.py evaluate data/question_draft.csv --ids Q001 Q003
```

The last command is a draft smoke test. For the experiment, pass the reviewed development CSV without the ID filter. Recall at 1, 3, 5, 10 and 20 counts the fraction of questions with at least one exact gold article ID among the first k results.

The first run indexed 2,757 articles. Both smoke-test questions retrieved their draft gold article at rank 1 (Q001 and Q003).

Run `python3 scripts/check_scorer.py` to reproduce the Milestone 1 scorer check.
It uses fixed predictions and the baseline's article-ID scoring function.
The exact ID scores 1 and the near miss scores 0. The run output is saved in
`data/2026-12-01/scorer-check.txt`.
