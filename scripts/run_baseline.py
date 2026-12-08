"""Run A or B on the development split, writing one JSON object per case."""
import argparse
import csv
import json
import sqlite3
import time
from array import array
from pathlib import Path
from urllib.request import Request, urlopen

from baseline import CORPUS, INDEXES, article_text, rank
from difficulty import DATA, PROMPT, model_env
from check_scorer import citation_score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--version", choices=INDEXES, default="A")
    args = parser.parse_args()
    env = model_env()
    articles = {a["id"]: article_text(a, args.version) for a in map(json.loads, CORPUS.read_text().splitlines())}
    with sqlite3.connect(f"file:{INDEXES[args.version]}?mode=ro", uri=True) as db:
        index = [(key, array("f", blob)) for key, blob in db.execute("SELECT * FROM articles")]
    if dict(index).keys() != articles.keys():
        raise ValueError("Rebuild the incomplete article index")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as out, (DATA / "dev.csv").open(newline="") as cases:
        for row in csv.DictReader(cases):
            start = time.monotonic()
            ranked = [key for key, _ in rank(index, row["question"])]
            context = "\n\n".join(f"{key}\n{articles[key]}" for key in ranked[:5])
            prompt = f"{PROMPT} Use the supplied articles.\n\n{context}\n\n{row['question']}"
            payload = dict(model=env.get("COURSE_MODEL", "gpt-4o-mini"), temperature=0,
                           messages=[dict(role="user", content=prompt)], response_format={"type": "json_object"})
            request = Request(env["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
                              json.dumps(payload).encode(), {"Content-Type": "application/json",
                              "Authorization": "Bearer " + env["OPENAI_API_KEY"]})
            with urlopen(request, timeout=120) as stream:
                response = json.load(stream)
            try:
                answer = json.loads(response["choices"][0]["message"]["content"])
                usable = isinstance(answer, dict) and all(isinstance(answer.get(k), str) and
                    answer[k].strip() for k in ("answer", "article_id"))
            except (ValueError, TypeError):
                usable = False
            citation = answer["article_id"] if usable else ""
            record = dict(version=args.version, id=row["id"], question=row["question"], gold=row["gold_article_ids"],
                          ranked=ranked, request=payload, response=response, usable=bool(usable),
                          citation=citation, citation_score=citation_score(row["gold_article_ids"], citation),
                          seconds=time.monotonic()-start)
            print(json.dumps(record, ensure_ascii=False), file=out, flush=True)


if __name__ == "__main__":
    main()
