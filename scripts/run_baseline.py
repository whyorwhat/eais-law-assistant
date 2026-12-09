"""Run A, B or A-v2 on the development split, writing one JSON object per case."""
import argparse
import csv
import json
from pathlib import Path

from answering import answer_question, model_env
from baseline import Retriever, retrieval_options
from citations import citation_score
from difficulty import DATA


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    retrieval_options(parser)
    args = parser.parse_args()
    env = model_env()
    model = env.get("COURSE_MODEL", "gpt-4o-mini")
    retriever = Retriever(args.version, model)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as out, (DATA / "dev.csv").open(newline="") as cases:
        for row in csv.DictReader(cases):
            record = answer_question(retriever, row["question"], args.k, env)
            gold = row["gold_article_ids"]
            record.update(id=row["id"], gold=gold, citation_score=citation_score(gold, record["citation"]))
            print(json.dumps(record, ensure_ascii=False), file=out, flush=True)


if __name__ == "__main__":
    main()
