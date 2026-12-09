"""Answer questions using the course model and retrieved articles."""
import json
import os
import time
from pathlib import Path
from urllib.request import Request, urlopen

from baseline import context

ROOT = Path(__file__).resolve().parents[1]

PROMPT = ("Answer the Swiss law question briefly. Cite one CC or CO article, including its letter suffix if any. "
          'Return JSON with "answer" and "article_id" (code:number).')


def model_env():
    env = {}
    config = ROOT / ".env"

    if config.exists():
        for line in config.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                env[key.strip()] = value.strip().strip("\"'")

    env.update(os.environ)
    return env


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
