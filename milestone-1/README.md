# Swiss law assistant · Milestone 1

The 1 December 2026 snapshot contains 150 English questions across six Swiss private-law topics. Questions and gold labels were mainly done by the team, with some exceptions where AI was used to draft some question and correct grammar. The split assigns 50 questions to development and 100 to the test set. 

The fixed inputs include the dated Fedlex English XML editions and the derived article corpus.

## Evaluation

From the extracted ZIP root, run these commands with Python 3.9.

```sh
python3 scripts/check_scorer.py
python3 scripts/difficulty.py --score-saved
```

The scorer accepts an exact article number and suffix in the correct code. Q022 scores 1 for CO:336c and 0 for CO:336. The difficulty check also recognises equivalent German code abbreviations and spacing.

We sampled 20 development questions with a fixed seed, four each from employment and renting and three from each remaining topic. Each went to the course API in one independent request containing only an instruction and the question. The model was gpt-4o-mini-2024-07-18. The JSONL file contains each request, raw response, gold ID and citation score.

Six of 20 responses cited the correct provision (30%). Checking those six answers against the pinned articles, four also answered the question correctly (Q027, Q061, Q110 and Q145). Q007 reversed the rule on extending probation after illness. Q010 missed the entitlement to a wage advance in an emergency. Thus four of 20 met both requirements (20%). This development run leaves room to improve through retrieval.

