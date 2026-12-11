"""Compare the versions question by question in a folder written by compare.py.

    python3 scripts/paired.py runs/2026-12-11-test-compare

Reads results.csv and writes paired.txt in the same folder, never overwriting it:
  - how often the gold article was among the articles sent, and for each pair of versions
    the questions where only one of them sent it, with an exact McNemar p-value;
  - the same comparison for correct citations, run by run;
  - how often the gold article was sent but the model cited another article;
  - the questions whose citation result changes between runs.
"""
import argparse
import csv
import json
from collections import defaultdict
from itertools import combinations
from math import comb
from pathlib import Path


def mcnemar(only_a, only_b):
    """Exact two-sided McNemar p-value from the two discordant counts."""
    n = only_a + only_b
    if not n:
        return 1.0
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(only_a, only_b) + 1)) / 2 ** n)


def compare_pair(name_a, name_b, a, b, label=""):
    """a and b map question IDs to 0 or 1."""
    only_a = sorted(key for key in a if a[key] and not b[key])
    only_b = sorted(key for key in a if b[key] and not a[key])
    return [f"  {name_a} vs {name_b}{label}: only {name_a} {len(only_a)}, only {name_b} {len(only_b)}, "
            f"exact McNemar p = {mcnemar(len(only_a), len(only_b)):.4f}",
            f"    only {name_a}: {' '.join(only_a) or '-'}",
            f"    only {name_b}: {' '.join(only_b) or '-'}"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    config = json.loads((args.folder / "config.json").read_text())
    with (args.folder / "results.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    versions = config["versions"]
    runs = sorted({int(row["run"]) for row in rows})
    sent, correct = defaultdict(dict), defaultdict(dict)
    for row in rows:
        sent[row["version"], int(row["run"])][row["id"]] = int(row["gold_in_context"])
        correct[row["version"], int(row["run"])][row["id"]] = int(row["citation_score"])
    questions = len(sent[versions[0], runs[0]])

    lines = [f"Folder: {args.folder} ({config['split']}, {questions} questions, {len(runs)} runs each, "
             f"commit {config['commit']})", ""]
    stable = all(sent[v, r] == sent[v, runs[0]] for v in versions for r in runs)
    lines += [f"Gold article among the articles sent (the same in every run: {'yes' if stable else 'no'}, "
              f"so run {runs[0]} is shown)"]
    lines += [f"  {v:6} {sum(sent[v, runs[0]].values())}/{questions}" for v in versions]
    for a, b in combinations(versions, 2):
        lines += compare_pair(a, b, sent[a, runs[0]], sent[b, runs[0]])

    lines += ["", "Correct citations"]
    lines += [f"  {v:6} " + ", ".join(str(sum(correct[v, r].values())) for r in runs) + f" (runs {runs[0]}-{runs[-1]})"
              for v in versions]
    for a, b in combinations(versions, 2):
        for r in runs:
            lines += compare_pair(a, b, correct[a, r], correct[b, r], f", run {r}")

    lines += ["", "Gold article sent but another article cited"]
    for v in versions:
        counts = [sum(sent[v, r][q] and not correct[v, r][q] for q in sent[v, r]) for r in runs]
        lines += [f"  {v:6} " + ", ".join(map(str, counts))]

    lines += ["", "Questions whose citation result changes between runs"]
    for v in versions:
        changed = sorted(q for q in correct[v, runs[0]] if len({correct[v, r][q] for r in runs}) > 1)
        lines += [f"  {v:6} {len(changed)}: {' '.join(changed) or '-'}"]

    with (args.folder / "paired.txt").open("x") as out:
        out.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
