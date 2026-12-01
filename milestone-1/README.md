# Swiss law assistant · Milestone 1

The dated snapshot contains 150 questions across six topics, with 50 development questions and 100 frozen test questions. The team wrote mainly by hand the quetions, with a few exceptions for complex article where LLM was used for a short draft question, to understan better the topic of the article.

We sampled 20 development questions with a fixed seed and sent each to the course API in a separate request without retrieval. The model was gpt-4o-mini. Each JSONL record includes the exact prompt, raw response, gold article and citation score.

Eight of 20 responses cited the correct article (40%). For answer correctness we checked the requested JSON answer against the gold provision, requiring the correct conclusion without a material error. Four of 20 passed both checks (Q027, Q061, Q068 and Q110). Q005 and Q007 reversed the rule, Q003 suggested an unsupported exception for an ongoing job, and Q145 described compensation as optional.

From the extracted folder, run these checks:

```sh
python3 scripts/check_scorer.py
python3 scripts/difficulty.py --score-saved
```

The scorer gives 1 for CO:336c and 0 for the near miss CO:336 on Q022. The second command recomputes citation accuracy on the saved responses.
