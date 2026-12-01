import csv
import json
import os
import random
import re
import sys
from collections import defaultdict
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from baseline import ROOT, hit_at_k

DATA = ROOT / "data/2026-12-01"
PROMPT = ("Answer this Swiss private-law question in one or two sentences. "
          "Give the single most relevant Swiss Civil Code (CC) or Code of Obligations (CO) article from the available data. "
          'Return JSON with string fields "answer" and "article_id" (code:number including any letter suffix).')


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
    if "```json" in content:
        content = content.split("```json", 1)[1].split("```", 1)[0].strip()
    elif content.startswith("```"):
        content = "\n".join(content.splitlines()[1:-1])
    try:
        article = json.loads(content)["article_id"].strip()
    except (ValueError, KeyError, TypeError, AttributeError):
        article = ""
    match = re.fullmatch(r"(CO|CC|OR|ZGB)[: ]+([0-9]+[a-z]*)", article, re.I)
    if match:
        code, number = match.groups()
        code = {"OR": "CO", "ZGB": "CC"}.get(code.upper(), code.upper())
        article = f"{code}:{number.lower()}"
    return hit_at_k(set(row["gold_article_ids"].split("|")), [article], 1)


def main():
    if sys.argv[1:] == ["--score-saved"]:
        rows = {r["id"]: r for r in sample()}
        records = [json.loads(line) for line in (DATA / "difficulty.jsonl").read_text().splitlines()]
        assert len(records) == len(rows) and {r["id"] for r in records} == set(rows)
        hits = sum(score(rows[r["id"]], r["response"]) for r in records)
        print(f"Correct article: {hits}/{len(records)}")
        return
    env = {}
    config = ROOT / ".env"
    if config.exists():
        for line in config.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                env[key.strip()] = value.strip().strip("\"'")
    env.update(os.environ)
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
        try:
            with urlopen(req, timeout=120) as stream:
                response = json.load(stream)
        except HTTPError as error:
            raise SystemExit(f"Course API {error.code}: {error.read().decode()[:500]}") from None
        result = dict(id=row["id"], topic=row["topic"], gold=row["gold_article_ids"],
                      request=payload, response=response, citation_score=score(row, response))
        with output.open("a") as stream:
            print(json.dumps(result, ensure_ascii=False), file=stream)
        print(row["id"], result["citation_score"], flush=True)


if __name__ == "__main__":
    main()
