"""Rescore the saved test comparison using one CSV of alternative articles.

python3 scripts/rescore_extra_gold.py runs/2026-12-11-extra-gold/extra-gold.csv NEW_OUTPUT_DIR
"""
import argparse
import csv
import json
from pathlib import Path

import tiktoken

from baseline import CORPUS, match_budget
from citations import citation_score
from paired import mcnemar

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "runs/2026-12-11-test-compare"
VERSIONS = ("A", "B", "A-v2")


def read_csv(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows):
    with path.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, rows[0])
        writer.writeheader()
        writer.writerows(rows)


def main(review, out):
    gold = {r["id"]: r["gold_article_ids"] for r in read_csv(ROOT / "data/2026-12-01/test.csv")}
    runs = {}
    candidates = {}
    misses = set()
    for version in VERSIONS:
        for repeat in range(1, 4):
            records = list(map(json.loads, (SOURCE / version / f"run{repeat}.jsonl").read_text().splitlines()))
            run = {r["id"]: r for r in records}
            if run.keys() != gold.keys() or len(records) != len(gold):
                raise ValueError("Incomplete or duplicate run cases")
            runs[version, repeat] = run
            for key, r in run.items():
                original = set(gold[key].split("|"))
                if r["gold"] != gold[key]:
                    raise ValueError(f"Frozen gold mismatch for {key}")
                candidates.setdefault(key, set()).update(set(r["selected"]) - original)
                if original.isdisjoint(r["selected"]):
                    misses.add(key)

    reviewed = read_csv(review)
    if {r["id"] for r in reviewed} != misses or len(reviewed) != len(misses):
        raise ValueError("Review must cover exactly the pooled misses")
    shared = gold.copy()
    for row in reviewed:
        key = row["id"]
        extra = set(filter(None, row["extra_gold"].split("|")))
        if (row["original_gold"] != gold[key] or set(row["reviewed_non_gold"].split("|")) != candidates[key]
                or not extra <= candidates[key]):
            raise ValueError(f"Review candidate mismatch for {key}")
        shared[key] = "|".join(sorted(set(gold[key].split("|")) | extra))

    rows, summaries = [], []
    for (version, repeat), run in runs.items():
        scored = []
        for key, r in run.items():
            scored.append(dict(version=version, run=repeat, id=key, gold=shared[key],
                               original_hit=int(not set(gold[key].split("|")).isdisjoint(r["selected"])),
                               revised_hit=int(not set(shared[key].split("|")).isdisjoint(r["selected"])),
                               original_citation=r["citation_score"],
                               revised_citation=citation_score(shared[key], r["citation"])))
        rows.extend(scored)
        summaries.append(dict(version=version, run=repeat, **{
            metric: sum(r[metric] for r in scored) for metric in
            ("original_hit", "revised_hit", "original_citation", "revised_citation")}))

    articles = {r["id"]: r for r in map(json.loads, CORPUS.read_text().splitlines())}
    encoding = tiktoken.get_encoding("o200k_base")
    paired = []
    for k in (1, 3, 5):
        hits = {v: set() for v in VERSIONS}
        for key in gold:
            plain = runs["A", 1][key]["ranked"]
            headed = runs["B", 1][key]["ranked"]
            av2 = match_budget(articles, plain, headed, k, encoding)["selected"]
            if k == 5 and av2 != runs["A-v2", 1][key]["selected"]:
                raise ValueError(f"A-v2 reconstruction mismatch for {key}")
            for version, selected in zip(VERSIONS, (plain[:k], headed[:k], av2)):
                if not set(shared[key].split("|")).isdisjoint(selected):
                    hits[version].add(key)
        b_only = hits["B"] - hits["A-v2"]
        av2_only = hits["A-v2"] - hits["B"]
        paired.append(dict(k=k, **{v:len(hits[v]) for v in VERSIONS},
                           only_B=" ".join(sorted(b_only)), only_Av2=" ".join(sorted(av2_only)),
                           exact_p=mcnemar(len(b_only), len(av2_only))))
    out.mkdir(parents=True, exist_ok=False)
    write_csv(out / "results.csv", rows)
    write_csv(out / "summary.csv", summaries)
    write_csv(out / "retrieval-paired.csv", paired)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("review", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.review, args.output)
