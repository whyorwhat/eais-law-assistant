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


def answer_question(retriever, question, k, env):
    """Use the same retrieval, prompt and response checks for batch and peer questions."""
    start = time.monotonic()
    result, _ = retriever.retrieve(question, k)
    record = dict(question=question, **result)
    if not result["selected"]:
        record.update(request=None, response={}, usable=False, citation="", answer="",
                      skipped="first article exceeds budget", seconds=time.monotonic()-start)
        return record
    model = env.get("COURSE_MODEL", "gpt-4o-mini")
    articles = context(retriever.articles, result["selected"], retriever.version)
    prompt = f"{PROMPT} Use the supplied articles.\n\n{articles}\n\n{question}"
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
    except (ValueError, TypeError, KeyError, IndexError):
        usable = False
    citation = answer["article_id"] if usable else ""
    record.update(request=payload, response=response, usable=bool(usable), citation=citation,
                  answer=answer["answer"] if usable else "", seconds=time.monotonic()-start)
    return record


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
