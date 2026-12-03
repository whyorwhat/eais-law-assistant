import csv
import json
import os
import random
import re
import sys
from collections import defaultdict
from urllib.request import Request, urlopen

from pathlib import Path
from check_scorer import citation_score

ROOT = Path(__file__).resolve().parents[1]

DATA = ROOT / "data/2026-12-01"
PROMPT = ("Answer the Swiss law question briefly. Cite one CC or CO article, including its letter suffix if any. "
          'Return JSON with "answer" and "article_id" (code:number).')


def sample():
    groups = defaultdict(list)
    with (DATA / "dev.csv").open() as stream:
        for row in csv.DictReader(stream):
            groups[row["topic"]].append(row)
    rng = random.Random(20261201)
    return [row for i, group in enumerate(groups.values())
            for row in rng.sample(group, 4 if i < 2 else 3)]


def score(row, response):
    content = response["choices"][0]["message"]["content"].strip()
    match = re.search(r'"article_id"\s*:\s*"(CO|CC|OR|ZGB)[: ]+([0-9]+[a-z]*)"', content, re.I)
    article = ""

    if match:
        code, number = match.groups()
        code = {"OR": "CO", "ZGB": "CC"}.get(code.upper(), code.upper())
        article = f"{code}:{number.lower()}"

    return citation_score(row["gold_article_ids"], article)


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


def main():
    if sys.argv[1:] == ["--score-saved"]:
        rows = {r["id"]: r for r in sample()}
        records = [json.loads(line) for line in (DATA / "difficulty.jsonl").read_text().splitlines()]
        hits = sum(score(rows[r["id"]], r["response"]) for r in records)
        print(f"Correct article: {hits}/{len(records)}")
        return
    
    env = model_env()
    model = env.get("COURSE_MODEL", "gpt-4o-mini")
    output = DATA / "difficulty.jsonl"
    done = {json.loads(l)["id"] for l in output.read_text().splitlines()} if output.exists() else set()

    for row in sample():
        if row["id"] in done:
            continue

        prompt = PROMPT + "\n\n" + row["question"]
        payload = dict(model=model, messages=[dict(role="user", content=prompt)])
        req = Request(env["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions",
                      json.dumps(payload).encode(), {"Authorization": "Bearer " + env["OPENAI_API_KEY"],
                                                     "Content-Type": "application/json"})
        with urlopen(req, timeout=120) as stream:
            response = json.load(stream)
        result = dict(id=row["id"], topic=row["topic"], gold=row["gold_article_ids"],
                      request=payload, response=response, citation_score=score(row, response))
        
        with output.open("a") as stream:
            print(json.dumps(result, ensure_ascii=False), file=stream)

        print(row["id"], result["citation_score"], flush=True)


if __name__ == "__main__":
    main()
