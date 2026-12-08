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
    if version != "B":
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


def rank(index, query):
    scores = [(article, sum(x * y for x, y in zip(query, vector)))
              for article, vector in index]
    return sorted(scores, key=lambda pair: (-pair[1], pair[0]))


def context(articles, keys, version):
    return "\n\n".join(f"{key}\n{article_text(articles[key], version)}" for key in keys)


def match_budget(articles, plain, headed, k, encoding):
    """Keep the longest complete prefix of A that fits B's context."""
    reference = headed[:k]
    budget = len(encoding.encode_ordinary(context(articles, reference, "B")))
    selected = []
    used = 0
    for key in plain:
        size = len(encoding.encode_ordinary(context(articles, selected + [key], "A")))
        if size > budget:
            break
        selected.append(key)
        used = size
    return dict(selected=selected, reference=reference, budget_tokens=budget,
                context_tokens=used, encoding=encoding.name)


class Retriever:
    def __init__(self, version, model="gpt-4o-mini"):
        self.version = version
        self.articles = {a["id"]: a for a in map(json.loads, CORPUS.read_text().splitlines())}
        self.indexes = {}
        for name in (("A", "B") if version == "A-v2" else (version,)):
            path = INDEXES[name]
            if not path.exists():
                raise ValueError(f"Run index --version {name} first")
            with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as db:
                index = [(key, array("f", blob)) for key, blob in db.execute("SELECT * FROM articles")]
            if dict(index).keys() != self.articles.keys():
                raise ValueError(f"Rebuild the incomplete {name} index")
            self.indexes[name] = index
        if version == "A-v2":
            import tiktoken
            self.encoding = tiktoken.encoding_for_model(model)

    def retrieve(self, question, k):
        query, = embed([question])
        rankings = {name: rank(index, query) for name, index in self.indexes.items()}
        scores = rankings["A" if self.version == "A-v2" else self.version]
        ids = [key for key, _ in scores]
        if self.version == "A-v2":
            headed = [key for key, _ in rankings["B"][:k]]
            result = match_budget(self.articles, ids, headed, k, self.encoding)
        else:
            result = dict(selected=ids[:k])
        result.update(version=self.version, k=k, ranked=ids[:max(20, len(result["selected"]))])
        return result, scores[:20]


def evaluate(retriever, path, ids, k):
    with path.open(newline="") as stream:
        rows = [r for r in csv.DictReader(stream) if not ids or r["id"] in ids]
    if not rows or (ids and set(ids) != {r["id"] for r in rows}):
        raise ValueError("Check the selected question IDs and CSV")
    known = retriever.articles.keys()
    matched = retriever.version == "A-v2"
    hits = dict.fromkeys([k] if matched else CUTOFFS, 0)
    for row in rows:
        gold = set(row["gold_article_ids"].split("|"))
        if not row["question"].strip() or not gold <= known:
            raise ValueError(f"Incomplete question or unknown gold article in {row['id']}")
        result, _ = retriever.retrieve(row["question"], k)
        if matched:
            hit = bool(gold.intersection(result["selected"]))
            hits[k] += hit
            print(json.dumps(dict(id=row["id"], hit=hit, **result)))
        else:
            print(row["id"], *result["ranked"])
            for cutoff in hits:
                hits[cutoff] += bool(gold.intersection(result["ranked"][:cutoff]))
    for cutoff, count in hits.items():
        label = f"Recall at B top-{cutoff} budget" if matched else f"Recall@{cutoff}"
        print(f"{label} {count}/{len(rows)} = {count / len(rows):.3f}")


def retrieval_options(parser):
    parser.add_argument("--version", choices=("A", "B", "A-v2"), default="A")
    parser.add_argument("--k", type=int, choices=(1, 5), default=5,
                        help="Number of articles for answers or B's cutoff for A-v2")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("index")
    commands.add_parser("search").add_argument("question")
    evaluation = commands.add_parser("evaluate")
    evaluation.add_argument("csv", type=Path)
    evaluation.add_argument("--ids", nargs="+")
    commands.choices["index"].add_argument("--version", choices=INDEXES, default="A")
    for command in (commands.choices["search"], evaluation):
        retrieval_options(command)
    args = parser.parse_args()
    if args.command == "index":
        articles = [json.loads(line) for line in CORPUS.read_bytes().splitlines()]
        with sqlite3.connect(INDEXES[args.version]) as db:
            build(db, articles, args.version)
        print(f"Indexed {len(articles)} articles")
        return
    retriever = Retriever(args.version)
    if args.command == "search":
        result, scores = retriever.retrieve(args.question, args.k)
        if args.version == "A-v2":
            print(json.dumps(result))
        else:
            for article, score in scores:
                print(article, f"{score:.5f}")
    else:
        evaluate(retriever, args.csv, args.ids, args.k)


if __name__ == "__main__":
    main()
