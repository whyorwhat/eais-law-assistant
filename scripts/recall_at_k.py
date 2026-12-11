"""Compare A's and B's retrieval on the frozen test set at k = 1, 3, 5, 10 and 20, and B with A-v2.

    python3 scripts/recall_at_k.py

Reads the saved rankings of A (7 December) and B (11 December), written by
`baseline.py evaluate`, and makes no embedding or API calls. Inputs and output are fixed below.
Writes one row per k to the output file, overwritten on every run:

  a_recall, b_recall   questions with a gold article among the first k articles
  difference           b_recall minus a_recall
  only_a, only_b       the questions only A or only B retrieves at k, with an exact McNemar p-value
  a_tokens, b_tokens   mean tokens of the first k articles as the answer model receives them
                       (o200k_base, the encoding A-v2 uses), the x-axis of Graph 1

For k = 1, 3 and 5, A-v2 takes whole articles in A's order within the tokens of B's first k,
with the same function as baseline.py. Larger k would need more than A's saved first 20.

  av2_recall           questions with a gold article among A-v2's articles
  av2_articles         mean number of articles A-v2 takes, and av2_tokens their mean tokens
  b_only_vs_av2, av2_only_vs_b
                       the questions only B or only A-v2 retrieves, with an exact McNemar p-value
"""
import csv
import json
from pathlib import Path

import tiktoken

from baseline import CORPUS, CUTOFFS, context, match_budget
from paired import mcnemar

ROOT = Path(__file__).resolve().parents[1]
TEST = ROOT / "data/2026-12-01/test.csv"
RANKINGS = {"A": ROOT / "runs/2026-12-07-a-test/rankings.txt", "B": ROOT / "runs/2026-12-11-b-test/rankings.txt"}
OUT = ROOT / "runs/2026-12-11-b-test/recall-a-vs-b.csv"
AV2_CUTOFFS = (1, 3, 5)
FIELDS = ["k", "a_recall", "b_recall", "difference", "only_a", "only_b", "mcnemar_p", "a_tokens", "b_tokens",
          "av2_recall", "av2_articles", "av2_tokens", "b_only_vs_av2", "av2_only_vs_b", "av2_mcnemar_p"]


def load_rankings(path):
    """Question rankings, and the recall lines baseline.py printed, for a cross-check."""
    rankings, printed = {}, {}
    for line in path.read_text().splitlines():
        if line.startswith("Q"):
            qid, *ranked = line.split()
            rankings[qid] = ranked
        elif line.startswith("Recall@"):
            cutoff, count = line.removeprefix("Recall@").split()[:2]
            printed[int(cutoff)] = int(count.split("/")[0])
    return rankings, printed


def a_v2(k, gold, rankings, articles, encoding, b_hit):
    """A-v2 within the tokens of B's first k, compared with B at k."""
    chosen = {}
    for q in gold:
        selection = match_budget(articles, rankings["A"][q], rankings["B"][q], k, encoding)
        if len(selection["selected"]) == len(rankings["A"][q]):
            raise SystemExit(f"{q}: A's saved ranking is too short for B's first {k}")
        chosen[q] = selection
    hit = {q: bool(gold[q] & set(chosen[q]["selected"])) for q in gold}
    only_b = sorted(q for q in gold if b_hit[q] and not hit[q])
    only_av2 = sorted(q for q in gold if hit[q] and not b_hit[q])
    return dict(av2_recall=sum(hit.values()),
                av2_articles=round(sum(len(c["selected"]) for c in chosen.values()) / len(gold), 2),
                av2_tokens=round(sum(c["context_tokens"] for c in chosen.values()) / len(gold)),
                b_only_vs_av2=" ".join(only_b), av2_only_vs_b=" ".join(only_av2),
                av2_mcnemar_p=f"{mcnemar(len(only_b), len(only_av2)):.4f}")


def main():
    with TEST.open(newline="", encoding="utf-8") as stream:
        gold = {row["id"]: set(row["gold_article_ids"].split("|")) for row in csv.DictReader(stream)}
    articles = {a["id"]: a for a in map(json.loads, CORPUS.read_text(encoding="utf-8").splitlines())}
    encoding = tiktoken.get_encoding("o200k_base")
    rankings = {}
    for version, path in RANKINGS.items():
        rankings[version], printed = load_rankings(path)
        if rankings[version].keys() != gold.keys():
            raise SystemExit(f"{path} does not rank exactly the test questions")
        for k, count in printed.items():
            if count != sum(bool(gold[q] & set(rankings[version][q][:k])) for q in gold):
                raise SystemExit(f"Recall@{k} in {path} differs from the rankings in the same file")

    rows = []
    for k in CUTOFFS:
        hit = {v: {q: bool(gold[q] & set(rankings[v][q][:k])) for q in gold} for v in RANKINGS}
        tokens = {v: sum(len(encoding.encode_ordinary(context(articles, rankings[v][q][:k], v))) for q in gold) / len(gold)
                  for v in RANKINGS}
        only_a = sorted(q for q in gold if hit["A"][q] and not hit["B"][q])
        only_b = sorted(q for q in gold if hit["B"][q] and not hit["A"][q])
        a, b = sum(hit["A"].values()), sum(hit["B"].values())
        rows.append(dict(k=k, a_recall=a, b_recall=b, difference=b - a, only_a=" ".join(only_a), only_b=" ".join(only_b),
                         mcnemar_p=f"{mcnemar(len(only_a), len(only_b)):.4f}",
                         a_tokens=round(tokens["A"]), b_tokens=round(tokens["B"])))
        if k in AV2_CUTOFFS:
            rows[-1].update(a_v2(k, gold, rankings, articles, encoding, hit["B"]))

    with OUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{'k':>3}{'A':>6}{'B':>6}{'B-A':>6}{'only A':>8}{'only B':>8}{'p':>8}{'A tokens':>10}{'B tokens':>10}")
    for row in rows:
        print(f"{row['k']:>3}{row['a_recall']:>6}{row['b_recall']:>6}{row['difference']:>+6}"
              f"{len(row['only_a'].split()):>8}{len(row['only_b'].split()):>8}{row['mcnemar_p']:>8}"
              f"{row['a_tokens']:>10}{row['b_tokens']:>10}")
    print(f"\n{'k':>3}{'B':>6}{'A-v2':>6}{'only B':>8}{'only A-v2':>11}{'p':>8}{'A-v2 articles':>15}{'A-v2 tokens':>13}")
    for row in rows:
        if "av2_recall" in row:
            print(f"{row['k']:>3}{row['b_recall']:>6}{row['av2_recall']:>6}{len(row['b_only_vs_av2'].split()):>8}"
                  f"{len(row['av2_only_vs_b'].split()):>11}{row['av2_mcnemar_p']:>8}{row['av2_articles']:>15}{row['av2_tokens']:>13}")
    print(f"\nRecall is out of {len(gold)} test questions. Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
