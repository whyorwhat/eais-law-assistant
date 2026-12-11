"""Check whether B fixed the test misses of A that were labelled in the review sheet.

    python3 scripts/did_b_solve.py

Reads the saved runs only and makes no API calls. Inputs and output are fixed below.
A miss is a question whose gold article was not among the five articles A sent.
The output file has one row per miss and is overwritten on every run:

  cause         the cause from the review sheet
  a_gold_rank   A's rank of the gold article among all articles, from the review sheet
  a_cited       the article A cited in the labelled run, and a_correct whether it was a gold article
  b_gold_rank   B's rank of the gold article, or >20 if it is not among B's first 20
  b_gold_sent   yes if B sent the gold article to the model, no if not, varies if the runs differ
  b_cited_runN  the article B cited in run N, and b_correct how many of B's runs cited a gold article
  solved        yes: B sent the gold article and cited it in every run
                found, cited k/3: B sent it but cited it in only k runs
                no: B did not send it (with "but cited k/3" if B cited it anyway)

It also prints how many misses B solved for each cause.
"""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs/2026-12-11-test-compare"
MISSES = RUN_DIR / "A/misses-run1.csv"
A_RUN = RUN_DIR / "A/run1.jsonl"
B_RUNS = [RUN_DIR / f"B/run{n}.jsonl" for n in (1, 2, 3)]
OUT = RUN_DIR / "B/did-b-solve-a-misses-run1.csv"

FIELDS = ["id", "topic", "cause", "gold", "a_gold_rank", "a_cited", "a_correct", "b_gold_rank", "b_gold_sent",
          *[f"b_cited_run{n}" for n in range(1, len(B_RUNS) + 1)], "b_correct", "solved", "question"]


def load_run(path):
    with path.open(encoding="utf-8") as stream:
        return {record["id"]: record for record in map(json.loads, stream)}


def gold_rank(gold, ranked):
    ranks = [ranked.index(article) + 1 for article in gold if article in ranked]
    return str(min(ranks)) if ranks else f">{len(ranked)}"


def verdict(sent, correct, runs):
    if sent == "yes":
        return "yes" if correct == runs else f"found, cited {correct}/{runs}"
    if sent == "varies":
        return f"found in some runs, cited {correct}/{runs}"
    return "no" if not correct else f"no, but cited {correct}/{runs}"


def build_rows(misses_path, a_path, b_paths):
    with misses_path.open(newline="", encoding="utf-8") as stream:
        misses = list(csv.DictReader(stream))
    a_run, b_runs = load_run(a_path), [load_run(path) for path in b_paths]
    rows = []
    for miss in misses:
        qid, a = miss["id"], a_run[miss["id"]]
        gold = set(a["gold"].split("|"))
        if a["gold"] != miss["gold"] or gold & set(a["selected"]):
            raise SystemExit(f"{qid}: the review sheet does not match {a_path.name}")
        bs = [run[qid] for run in b_runs]
        if any(b["gold"] != a["gold"] for b in bs):
            raise SystemExit(f"{qid}: the gold article differs between the A and B runs")
        sent = {bool(gold & set(b["selected"])) for b in bs}
        sent = "varies" if len(sent) > 1 else "yes" if sent.pop() else "no"
        ranks = {gold_rank(gold, b["ranked"]) for b in bs}
        correct = sum(b["citation_score"] for b in bs)
        rows.append(dict(
            id=qid, topic=miss["topic"], cause=miss["cause"],
            gold=a["gold"], a_gold_rank=miss["gold_rank"], a_cited=a["citation"], a_correct=a["citation_score"],
            b_gold_rank=ranks.pop() if len(ranks) == 1 else "varies", b_gold_sent=sent,
            **{f"b_cited_run{n}": b["citation"] for n, b in enumerate(bs, 1)},
            b_correct=f"{correct}/{len(bs)}", solved=verdict(sent, correct, len(bs)), question=miss["question"]))
    return rows


def summary(rows):
    """Misses per cause, how many B sent the gold article for, and how many it cited in every run."""
    lines = [f"{'cause':18}{'misses':>8}{'B sends gold':>14}{'B cites gold every run':>24}"]
    causes = Counter(row["cause"] for row in rows)
    for cause in [*sorted(causes), "total"]:
        group = [row for row in rows if cause in ("total", row["cause"])]
        sent = sum(row["b_gold_sent"] == "yes" for row in group)
        solved = sum(row["solved"] == "yes" for row in group)
        lines.append(f"{cause:18}{len(group):>8}{sent:>14}{solved:>24}")
    return "\n".join(lines)


def main():
    rows = build_rows(MISSES, A_RUN, B_RUNS)
    with OUT.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(summary(rows))
    print(f"\nWrote {len(rows)} rows to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
