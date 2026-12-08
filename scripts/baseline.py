import argparse
import csv
import json
import sqlite3
from array import array
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data/articles.jsonl"
INDEXES = {"A": ROOT / "data/baseline.sqlite3", "B": ROOT / "data/headings.sqlite3"}
MODEL = "bge-m3"
CUTOFFS = (1, 3, 5, 10, 20)


def embed(texts):
    payload = json.dumps(dict(model=MODEL, input=texts, truncate=False)).encode()
    request = Request("http://127.0.0.1:11434/api/embed", payload,
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=300) as response:
        vectors = json.load(response)["embeddings"]
    if len(vectors) != len(texts) or any(not vector for vector in vectors):
        raise ValueError("Incomplete embedding response")
    return vectors


def article_text(article, version):
    if version == "A":
        return article["body"]
    # The final path element is the printed article number.
    return " > ".join(article["heading_path"]) + "\n" + article["body"]


def build(db, articles, version):
    db.execute("CREATE TABLE IF NOT EXISTS articles (id TEXT PRIMARY KEY, vector BLOB)")
    db.execute("DELETE FROM articles")
    for start in range(0, len(articles), 16):
        batch = articles[start:start + 16]
        vectors = embed([article_text(article, version) for article in batch])
        db.executemany("INSERT INTO articles VALUES (?, ?)",
                       [(a["id"], array("f", v).tobytes()) for a, v in zip(batch, vectors)])


def rank(index, question):
    query, = embed([question])
    scores = [(article, sum(x * y for x, y in zip(query, vector)))
              for article, vector in index]
    return sorted(scores, key=lambda pair: (-pair[1], pair[0]))[:20]


def evaluate(index, path, ids):
    with path.open(newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if not ids or r["id"] in ids]
    if not rows or (ids and set(ids) != {r["id"] for r in rows}):
        raise ValueError("Check the selected question IDs and CSV")
    known = dict(index).keys()
    hits = dict.fromkeys(CUTOFFS, 0)
    for row in rows:
        gold = set(row["gold_article_ids"].split("|"))
        if not row["question"].strip() or not gold <= known:
            raise ValueError(f"Incomplete question or unknown gold article in {row['id']}")
        ranked = [article for article, _ in rank(index, row["question"])]
        print(row["id"], *ranked)
        for k in hits:
            hits[k] += bool(gold.intersection(ranked[:k]))
    for k, count in hits.items():
        print(f"Recall@{k} {count}/{len(rows)} = {count / len(rows):.3f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("index")
    commands.add_parser("search").add_argument("question")
    evaluation = commands.add_parser("evaluate")
    evaluation.add_argument("csv", type=Path)
    evaluation.add_argument("--ids", nargs="+")
    for command in commands.choices.values():
        command.add_argument("--version", choices=INDEXES, default="A")
    args = parser.parse_args()
    path = INDEXES[args.version]
    if args.command != "index" and not path.exists():
        parser.error(f"Run index --version {args.version} first")
    with sqlite3.connect(path) as db:
        if args.command == "index":
            articles = [json.loads(line) for line in CORPUS.read_bytes().splitlines()]
            build(db, articles, args.version)
            print(f"Indexed {len(articles)} articles")
            return
        index = [(key, array("f", blob)) for key, blob in db.execute("SELECT * FROM articles")]
    if args.command == "search":
        for article, score in rank(index, args.question):
            print(article, f"{score:.5f}")
    else:
        evaluate(index, args.csv, args.ids)


if __name__ == "__main__":
    main()
