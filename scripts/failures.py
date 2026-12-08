"""Pre-fill a failure sheet from a saved run, for grouping failures by hand.

    python3 scripts/failures.py RUN.jsonl [RUN2.jsonl ...] [--k 5]

For each run file, writes RUN-failures.csv next to it with one row per question.
The group column is proposed automatically where the saved data decides it.
It stays empty for correct citations: read those answers and fill in the group.
With exactly two runs, also lists the questions whose result differs between them.

From Python: build_failures(path) writes the sheet, unstable(path_a, path_b) compares runs.

Groups proposed automatically, checked in this order (the first that applies wins).
Use the saved selection when present. Older runs use the top k results.

  unusable answer           The reply is not JSON with a non-empty answer and article_id,
                            so there is nothing to score.
  (empty)                   The citation is correct. Read the answer: if it is right,
                            leave the group empty; if not, write a manual group below.
  citation format           The right article written in another form, e.g. "CO 329d"
                            instead of "CO:329d". The scorer counts it wrong, the model
                            did not.
  retrieval miss            No gold article is in the context, so the model could not
                            find it there. A search failure.
  citation not in context   The gold article is in the context, but the model cites an
                            article it was not given, from its own memory.
  wrong article chosen      The gold article is in the context, and the model cites
                            another article from the context.

Groups to write by hand after reading:

  wrong answer              Correct citation, wrong conclusion. Use a narrower name if
                            a pattern repeats, e.g. "rule reversed" or "invented exception".
  second valid article      The cited article also answers the question, so the gold
                            list is incomplete rather than the system wrong.
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = ROOT / "data/2026-12-01/questions.csv"
FIELDS = ["id", "topic", "question", "gold", "citation", "citation_score",
          "gold_rank", "citation_rank", "group", "answer", "note"]


def load(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def normalise(citation):
    """Read spellings such as 'CO 336c' or 'OR:336C' as CO:336c."""
    match = re.search(r"(CO|CC|OR|ZGB)[:\s]+(?:Art\.?\s*)?([0-9]+[a-z]*)", citation or "", re.I)
    if not match:
        return ""
    code, number = match.groups()
    code = {"OR": "CO", "ZGB": "CC"}.get(code.upper(), code.upper())
    return f"{code}:{number.lower()}"


def position(articles, ranked):
    """1-based rank of the first of the articles in the search results, or '' if absent."""
    ranks = [ranked.index(a) + 1 for a in articles if a in ranked]
    return min(ranks) if ranks else ""


def answer_text(record):
    if record.get("skipped"):
        return record["skipped"]
    content = record["response"]["choices"][0]["message"]["content"]
    if record["usable"]:
        return json.loads(content)["answer"]
    return content


def group(record, k):
    """Proposed failure group, or '' when the citation is correct and the answer needs reading."""
    if record.get("selected") == []:
        return "retrieval miss"
    if not record["usable"]:
        return "unusable answer"
    if record["citation_score"]:
        return ""
    gold = record["gold"].split("|")
    cited = normalise(record["citation"])
    context = record.get("selected", record["ranked"][:k])
    if cited in gold:
        return "citation format"
    if not set(gold) & set(context):
        return "retrieval miss"
    if cited not in context:
        return "citation not in context"
    return "wrong article chosen"


def build_failures(run, out=None, k=5):
    """Write the failure sheet for one run and return its rows. Never overwrites a sheet."""
    run = Path(run)
    out = Path(out) if out else run.with_name(run.stem + "-failures.csv")
    with QUESTIONS.open(newline="") as stream:
        topics = {row["id"]: row["topic"] for row in csv.DictReader(stream)}
    rows = []
    for record in load(run):
        rows.append(dict(
            id=record["id"], topic=topics.get(record["id"], ""), question=record["question"],
            gold=record["gold"], citation=record["citation"], citation_score=record["citation_score"],
            gold_rank=position(record["gold"].split("|"), record["ranked"]),
            citation_rank=position([normalise(record["citation"])], record["ranked"]),
            group=group(record, k), answer=answer_text(record), note=""))
    try:
        with out.open("x", newline="") as stream:
            writer = csv.DictWriter(stream, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    except FileExistsError:
        print(f"Kept {out}: it already exists and may hold your notes.", file=sys.stderr)
    return rows


def unstable(run_a, run_b):
    """IDs that differ between two runs, at three levels of detail.

    citation: the citation as written, or its usability, differs.
    article: the cited article differs once paragraph numbers are ignored.
    answer text: the reply text differs. Read these to see if the conclusion changed.
    """
    a = {r["id"]: r for r in load(run_a)}
    b = {r["id"]: r for r in load(run_b)}
    if a.keys() != b.keys():
        raise ValueError("The two runs do not cover the same questions")
    def differ(value):
        return [key for key in a if value(a[key]) != value(b[key])]
    return {
        "citation": differ(lambda r: (r["usable"], r["citation"])),
        "article": differ(lambda r: (r["usable"], normalise(r["citation"]))),
        "answer text": differ(answer_text),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", type=Path, help="run files written by run_baseline.py")
    parser.add_argument("--k", type=int, default=5, help="articles given to the model (default 5)")
    args = parser.parse_args()
    for run in args.runs:
        rows = build_failures(run, k=args.k)
        cost = sum(r["response"].get("cost_usd", 0) for r in load(run))
        counts = Counter(row["group"] or "correct citation, read the answer" for row in rows)
        print(f"{run}  {len(rows)} questions  cost {cost:.6f} USD  (proposed groups)")
        for name, count in counts.most_common():
            print(f"  {count:3d}  {name}")
    if len(args.runs) == 2:
        print("Questions that differ between the two runs:")
        for level, ids in unstable(*args.runs).items():
            print(f"  {len(ids):3d}  {level}:", *ids)


if __name__ == "__main__":
    main()
