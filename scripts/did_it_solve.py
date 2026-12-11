"""Check whether B and A-v2 fixed the test misses of A that were labelled in the review sheet.

    python3 scripts/did_it_solve.py

Reads the saved runs only and makes no API calls. Inputs and outputs are fixed below.
A miss is a question whose gold article was not among the five articles A sent.
For each version it writes one file with one row per miss, overwritten on every run:

  B/did-b-solve-a-misses-run1.csv        columns start with b_
  A-v2/did-a-v2-solve-a-misses-run1.csv  columns start with av2_

  cause            the cause from the review sheet
  a_gold_rank      A's rank of the gold article among all articles, from the review sheet
  a_cited          the article A cited in the labelled run, and a_correct whether it was a gold article
  b_articles       how many articles the version sent to the model (always 5 for B)
  b_gold_rank      the version's rank of the gold article, or >N if it is not among its first N
  b_gold_sent      yes if the version sent the gold article to the model, no if not, varies if the runs differ
  b_cited_runN     the article the version cited in run N, and b_correct how many runs cited a gold article
  solved           yes: the version sent the gold article and cited it in every run
                   found, cited k/3: it sent it but cited it in only k runs
                   no: it did not send it (with "but cited k/3" if it cited it anyway)

It also prints, for each version, how many misses it solved for each cause.
"""
import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN_DIR = ROOT / "runs/2026-12-11-test-compare"
MISSES = RUN_DIR / "A/misses-run1.csv"
A_RUN = RUN_DIR / "A/run1.jsonl"
RUNS = (1, 2, 3)
VERSIONS = {  # version: (column prefix, output file)
    "B": ("b_", RUN_DIR / "B/did-b-solve-a-misses-run1.csv"),
    "A-v2": ("av2_", RUN_DIR / "A-v2/did-a-v2-solve-a-misses-run1.csv"),
}


def fields(prefix):
    return ["id", "topic", "cause", "gold", "a_gold_rank", "a_cited", "a_correct",
            *[prefix + name for name in ("articles", "gold_rank", "gold_sent", *[f"cited_run{n}" for n in RUNS], "correct")],
            "solved", "question"]


def load_run(path):
    with path.open(encoding="utf-8") as stream:
        return {record["id"]: record for record in map(json.loads, stream)}


def gold_rank(gold, ranked):
    ranks = [ranked.index(article) + 1 for article in gold if article in ranked]
    return str(min(ranks)) if ranks else f">{len(ranked)}"


def single(values):
    return values.pop() if len(values) == 1 else "varies"


def verdict(sent, correct, runs):
    if sent == "yes":
        return "yes" if correct == runs else f"found, cited {correct}/{runs}"
    if sent == "varies":
        return f"found in some runs, cited {correct}/{runs}"
    return "no" if not correct else f"no, but cited {correct}/{runs}"


def build_rows(misses_path, a_path, version_paths, prefix):
    with misses_path.open(newline="", encoding="utf-8") as stream:
        misses = list(csv.DictReader(stream))
    a_run, runs = load_run(a_path), [load_run(path) for path in version_paths]
    rows = []
    for miss in misses:
        qid, a = miss["id"], a_run[miss["id"]]
        gold = set(a["gold"].split("|"))
        if a["gold"] != miss["gold"] or gold & set(a["selected"]):
            raise SystemExit(f"{qid}: the review sheet does not match {a_path.name}")
        records = [run[qid] for run in runs]
        if any(record["gold"] != a["gold"] for record in records):
            raise SystemExit(f"{qid}: the gold article differs between the A run and {version_paths[0].parent.name}")
        sent = single({"yes" if gold & set(record["selected"]) else "no" for record in records})
        correct = sum(record["citation_score"] for record in records)
        rows.append({
            "id": qid, "topic": miss["topic"], "cause": miss["cause"], "gold": a["gold"],
            "a_gold_rank": miss["gold_rank"], "a_cited": a["citation"], "a_correct": a["citation_score"],
            prefix + "articles": single({str(len(record["selected"])) for record in records}),
            prefix + "gold_rank": single({gold_rank(gold, record["ranked"]) for record in records}),
            prefix + "gold_sent": sent,
            **{f"{prefix}cited_run{n}": record["citation"] for n, record in zip(RUNS, records)},
            prefix + "correct": f"{correct}/{len(records)}",
            "solved": verdict(sent, correct, len(records)), "question": miss["question"]})
    return rows


def summary(version, rows, prefix):
    """Misses per cause, how many the version sent the gold article for, and how many it cited in every run."""
    lines = [f"{version}", f"{'cause':18}{'misses':>8}{'gold sent':>12}{'gold cited every run':>22}"]
    for cause in [*sorted(Counter(row["cause"] for row in rows)), "total"]:
        group = [row for row in rows if cause in ("total", row["cause"])]
        sent = sum(row[prefix + "gold_sent"] == "yes" for row in group)
        solved = sum(row["solved"] == "yes" for row in group)
        lines.append(f"{cause:18}{len(group):>8}{sent:>12}{solved:>22}")
    return "\n".join(lines)


def main():
    for version, (prefix, out) in VERSIONS.items():
        rows = build_rows(MISSES, A_RUN, [RUN_DIR / f"{version}/run{n}.jsonl" for n in RUNS], prefix)
        with out.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fields(prefix))
            writer.writeheader()
            writer.writerows(rows)
        print(summary(version, rows, prefix))
        print(f"Wrote {len(rows)} rows to {out.relative_to(ROOT)}\n")


if __name__ == "__main__":
    main()
