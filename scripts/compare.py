"""Run A, B and A-v2 on the development or test split, several times each, and save the results.

    python3 scripts/compare.py                           all versions, dev split, 3 runs each
    python3 scripts/compare.py --split test              the comparison on the frozen test set
    python3 scripts/compare.py --version B --repeats 1   one version, one run
    python3 scripts/compare.py --ids Q001 Q003           a quick check on a few questions

Every version answers with five articles. A-v2 sends as many plain articles as fit in the
tokens of B's first five. Writes to runs/<date>-<split>-compare/ unless --out is given,
and never reuses an existing folder:

  config.json              settings, commit, and any scripts or data changed since that commit
  <version>/run<n>.jsonl   the full record of each question, readable by failures.py
  results.csv              one row per version, run and question
  summary.csv              one row per version and run, then each version's mean and spread
"""
import argparse
import csv
import json
import statistics
import subprocess
from datetime import date
from pathlib import Path

from answering import ROOT, answer_question, model_env
from baseline import Retriever
from citations import citation_score
from difficulty import DATA
from failures import answer_text

VERSIONS = ("A", "B", "A-v2")
K = 5
RESULT_FIELDS = ["version", "run", "id", "question", "gold", "citation", "citation_score",
                 "gold_in_context", "articles", "answer", "prompt_tokens", "completion_tokens", "cost_usd"]
SUMMARY_FIELDS = ["version", "run", "questions", "correct", "accuracy", "gold_in_context",
                  "prompt_tokens", "completion_tokens", "cost_usd", "min_correct", "max_correct", "sd_correct"]
AVERAGED = SUMMARY_FIELDS[3:9]


def load_cases(split, ids, articles):
    with (DATA / f"{split}.csv").open(newline="") as stream:
        cases = [row for row in csv.DictReader(stream) if not ids or row["id"] in ids]
    if not cases or (ids and set(ids) != {row["id"] for row in cases}):
        raise SystemExit(f"Check the question IDs against {split}.csv")
    for row in cases:
        if not row["question"].strip() or not set(row["gold_article_ids"].split("|")) <= articles.keys():
            raise SystemExit(f"Incomplete question or unknown gold article in {row['id']}")
    return cases


def git_state():
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    changed = git("status", "--porcelain", "--", "scripts", "data", "requirements.txt").splitlines()
    return dict(commit=git("rev-parse", "--short", "HEAD"), changed_since_commit=changed)


def result_row(version, run, record):
    usage = record["response"].get("usage") or {}
    return dict(version=version, run=run, id=record["id"], question=record["question"], gold=record["gold"],
                citation=record["citation"], citation_score=record["citation_score"],
                gold_in_context=int(bool(set(record["gold"].split("|")) & set(record["selected"]))),
                articles=len(record["selected"]), answer=answer_text(record),
                prompt_tokens=usage.get("prompt_tokens", 0), completion_tokens=usage.get("completion_tokens", 0),
                cost_usd=record["response"].get("cost_usd", 0))


def run_summary(version, run, rows):
    def total(key):
        return sum(row[key] for row in rows)
    correct = total("citation_score")
    return dict(version=version, run=run, questions=len(rows), correct=correct,
                accuracy=round(correct / len(rows), 3), gold_in_context=total("gold_in_context"),
                prompt_tokens=total("prompt_tokens"), completion_tokens=total("completion_tokens"),
                cost_usd=round(total("cost_usd"), 6))


def version_summary(runs):
    """Mean of every column over the runs, with the spread of the correct citations."""
    correct = [run["correct"] for run in runs]
    summary = dict(version=runs[0]["version"], run="mean", questions=runs[0]["questions"],
                   min_correct=min(correct), max_correct=max(correct),
                   sd_correct=round(statistics.stdev(correct), 3) if len(runs) > 1 else "")
    summary.update({key: round(statistics.mean(run[key] for run in runs), 6 if key == "cost_usd" else 3)
                    for key in AVERAGED})
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--split", choices=("dev", "test"), default="dev")
    parser.add_argument("--version", choices=VERSIONS + ("all",), default="all")
    parser.add_argument("--repeats", type=int, default=3, help="runs per version (default 3)")
    parser.add_argument("--ids", nargs="+", help="only these question IDs")
    parser.add_argument("--out", type=Path, help="output folder, which must not exist yet")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    versions = VERSIONS if args.version == "all" else (args.version,)
    out = args.out or ROOT / "runs" / f"{date.today()}-{args.split}-compare"
    env = model_env()
    if not all(env.get(key) for key in ("OPENAI_BASE_URL", "OPENAI_API_KEY")):
        parser.error("Set OPENAI_BASE_URL and OPENAI_API_KEY in the environment or project .env file.")
    model = env.get("COURSE_MODEL", "gpt-4o-mini")
    # Load every index and the tokenizer before the first paid call.
    retrievers = {version: Retriever(version, model) for version in versions}
    cases = load_cases(args.split, args.ids, retrievers[versions[0]].articles)
    state = git_state()
    if state["changed_since_commit"]:
        print(f"Warning: scripts or data differ from commit {state['commit']}:",
              *state["changed_since_commit"], sep="\n  ")
    try:
        out.mkdir(parents=True)
    except FileExistsError:
        parser.error(f"{out} already exists. Choose another folder with --out.")
    config = dict(date=str(date.today()), split=args.split, versions=list(versions), repeats=args.repeats,
                  k=K, model=model, questions=[row["id"] for row in cases], **state)
    (out / "config.json").write_text(json.dumps(config, indent=1) + "\n")
    print(f"Running {', '.join(versions)} on {len(cases)} {args.split} questions, "
          f"{args.repeats} run(s) each. Saving in {out}", flush=True)

    summaries = []
    with (out / "results.csv").open("x", newline="") as stream:
        results = csv.DictWriter(stream, RESULT_FIELDS)
        results.writeheader()
        for version, retriever in retrievers.items():
            (out / version).mkdir()
            runs = []
            for run in range(1, args.repeats + 1):
                rows = []
                with (out / version / f"run{run}.jsonl").open("x") as records:
                    for number, case in enumerate(cases, 1):
                        record = answer_question(retriever, case["question"], K, env)
                        gold = case["gold_article_ids"]
                        record.update(id=case["id"], gold=gold, citation_score=citation_score(gold, record["citation"]))
                        print(json.dumps(record, ensure_ascii=False), file=records, flush=True)
                        rows.append(result_row(version, run, record))
                        results.writerow(rows[-1])
                        stream.flush()
                        status = "correct" if record["citation_score"] else "wrong" if record["usable"] else "no answer"
                        print(f"  {version} run {run}/{args.repeats}  {number}/{len(cases)}  {case['id']}  "
                              f"{status}  {record['seconds']:.1f} s", flush=True)
                runs.append(run_summary(version, run, rows))
                print(f"{version} run {run}: {runs[-1]['correct']}/{len(rows)} correct citations, "
                      f"gold in context {runs[-1]['gold_in_context']}/{len(rows)}, cost {runs[-1]['cost_usd']:.6f} USD")
            summaries += runs + [version_summary(runs)]

    with (out / "summary.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, SUMMARY_FIELDS)
        writer.writeheader()
        writer.writerows(summaries)
    print(f"\n{'version':8}{'mean correct':>14}{'min-max':>10}{'gold in context':>17}")
    for summary in summaries:
        if summary["run"] == "mean":
            print(f"{summary['version']:8}{summary['correct']:>14}"
                  f"{summary['min_correct']:>6}-{summary['max_correct']:<3}{summary['gold_in_context']:>17}")
    print(f"Total cost {sum(s['cost_usd'] for s in summaries if s['run'] != 'mean'):.6f} USD. Saved in {out}")


if __name__ == "__main__":
    main()
