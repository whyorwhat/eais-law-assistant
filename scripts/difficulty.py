"""Run the dated development sample through the course chat API."""
import csv
import json
import os
import random
import re
import sys
from collections import defaultdict
from urllib.request import Request, urlopen

from baseline import ROOT, hit_at_k

DATA = ROOT / "data/2026-12-01"
RESULTS = DATA / "difficulty.jsonl"
PROMPT = ("Answer this Swiss private-law question in one or two sentences. "
          "Give the single most relevant Swiss Civil Code (CC) or Code of Obligations (CO) article. "
          'Return JSON with string fields "answer" and "article_id" (code:number including any letter suffix).')


def sample():
    groups = defaultdict(list)
    with (DATA / "dev.csv").open() as stream:
        for row in csv.DictReader(stream):
            groups[row["topic"]].append(row)
    rng = random.Random(20261201)
    selected = []
    for topic, rows in groups.items():
        count = 4 if topic in ("Employment", "Renting") else 3
        selected.extend(rng.sample(rows, count))
    return selected


def score(row, response):
    content = response["choices"][0]["message"]["content"].strip()
    # Some responses put the JSON in a Markdown code block after the answer.
    try:
        fields, _ = json.JSONDecoder().raw_decode(content[content.index("{"):])
        article = fields["article_id"].strip()
    except (ValueError, KeyError, TypeError, AttributeError):
        return 0
    match = re.fullmatch(r"(CO|CC|OR|ZGB)[: ]+([0-9]+[a-z]*)", article, re.I)
    if match:
        code, number = match.groups()
        code = {"OR": "CO", "ZGB": "CC"}.get(code.upper(), code.upper())
        article = f"{code}:{number.lower()}"
    return hit_at_k(set(row["gold_article_ids"].split("|")), [article], 1)


def main():
    rows = sample()
    records = []
    if RESULTS.exists():
        records = [json.loads(line) for line in RESULTS.read_text().splitlines()]
    done = {record["id"] for record in records}
    if sys.argv[1:] == ["--score-saved"]:
        by_id = {row["id"]: row for row in rows}
        if done != by_id.keys() or len(records) != len(rows):
            raise SystemExit("Expected one saved response per sampled question")
        hits = sum(score(by_id[r["id"]], r["response"]) for r in records)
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
    for row in rows:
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
        with RESULTS.open("a") as stream:
            print(json.dumps(result, ensure_ascii=False), file=stream)
        print(row["id"], result["citation_score"], flush=True)


if __name__ == "__main__":
    main()
