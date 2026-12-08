"""Run A, B or A-v2 on the development split, writing one JSON object per case."""
import argparse
import csv
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen

from baseline import Retriever, context, retrieval_options
from difficulty import DATA, PROMPT, model_env
from check_scorer import citation_score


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
            start = time.monotonic()
            result, _ = retriever.retrieve(row["question"], args.k)
            record = dict(id=row["id"], question=row["question"], gold=row["gold_article_ids"], **result)
            if not result["selected"]:
                record.update(request=None, response={}, usable=False, citation="", citation_score=0,
                              skipped="first article exceeds budget", seconds=time.monotonic()-start)
                print(json.dumps(record, ensure_ascii=False), file=out, flush=True)
                continue
            articles = context(retriever.articles, result["selected"], args.version)
            prompt = f"{PROMPT} Use the supplied articles.\n\n{articles}\n\n{row['question']}"
            payload = dict(model=model, temperature=0,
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
            record.update(request=payload, response=response, usable=bool(usable),
                          citation=citation, citation_score=citation_score(row["gold_article_ids"], citation),
                          seconds=time.monotonic()-start)
            print(json.dumps(record, ensure_ascii=False), file=out, flush=True)


if __name__ == "__main__":
    main()
