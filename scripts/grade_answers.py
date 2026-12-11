"""Grade answers with a model, after checking the model against our hand grades.

    python3 scripts/grade_answers.py check   grade the 51 hand-graded answers and compare with our grades
    python3 scripts/grade_answers.py test    grade the test answers of A, B and A-v2 (run 1)
    python3 scripts/grade_answers.py compare compare the versions again from the saved test grades, without API calls
    python3 scripts/grade_answers.py check --model gpt-4o-mini   the same with another grader model

The grader is gpt-6.2-sol unless --model names another one. Each grader model saves its
files in its own folder, runs/2026-12-11-answer-grades/<model>/.

The model reads the question, the gold article and the answer, and says whether the answer
reaches the right conclusion without a material error. Only answers that cite the gold article
are graded, because the citation score already counts the others as wrong.

check reads runs/2026-12-11-answer-grades/hand-grades.csv: the 43 answers of A's development run 1 that cite the gold article,
read by hand on 4 December, and the 8 Milestone 1 answers that cite it, read by hand for
Milestone 1. test runs only if the model agreed with at least 90% of the hand grades, as the
proposal requires. check and test write a .jsonl file with every request and response and a .csv
file with one row per answer, and refuse to overwrite them.

An answer is fully correct when it cites the gold article and the grader judges it correct.
After grading, test compares each pair of versions question by question: it counts the questions
where only one of the two is fully correct and applies the exact two-sided McNemar test to the two
counts, as paired.py does for citations. It saves the counts, the question IDs and the p-values
in paired.csv; compare writes the same file from test.csv.
"""
import argparse
import csv
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from answering import ROOT, model_env
from baseline import CORPUS, context
from citations import citation_score
from failures import answer_text
from paired import mcnemar

OUT = ROOT / "runs/2026-12-11-answer-grades"
TEST_RUNS = ROOT / "runs/2026-12-11-test-compare"
VERSIONS = ("A", "B", "A-v2")
THRESHOLD = 0.9
GRADER_MODEL = "gpt-6.2-sol"

GRADER = ("You check answers to Swiss law questions against the article that decides them. "
          "An answer is correct if it gives the right conclusion for the person's situation under this article "
          "and contains no material error, such as a reversed rule, a wrong condition or deadline, "
          "or an exception the article does not support. Ignore style and length, and do not mark an answer "
          "wrong only because it leaves out details the question does not raise. "
          'Return JSON with "correct" (true or false) and "reason" (one sentence).')


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def ask_model(prompt, env, model):
    payload = dict(model=model, temperature=0,
                   messages=[dict(role="user", content=prompt)], response_format={"type": "json_object"})
    request = Request(env["OPENAI_BASE_URL"].rstrip("/") + "/chat/completions", json.dumps(payload).encode(),
                      {"Content-Type": "application/json", "Authorization": "Bearer " + env["OPENAI_API_KEY"]})
    try:
        with urlopen(request, timeout=120) as stream:
            return payload, json.load(stream)
    except HTTPError as error:
        raise SystemExit(f"The server refused the request ({error.code}): {error.read().decode()[:500]}")


def grade(case, articles, ask, records):
    """Ask the model about one answer; the grade is '' when its reply cannot be read."""
    gold = context(articles, case["gold"].split("|"), "A")
    prompt = f"{GRADER}\n\nArticle {gold}\n\nQuestion: {case['question']}\n\nAnswer: {case['answer']}"
    payload, response = ask(prompt)
    try:
        reply = json.loads(response["choices"][0]["message"]["content"])
        if not isinstance(reply["correct"], bool):
            raise TypeError
        correct, reason = int(reply["correct"]), str(reply.get("reason", ""))
    except (ValueError, TypeError, KeyError, IndexError):
        correct, reason = "", "unreadable grader reply"
    print(json.dumps(dict(id=case["id"], request=payload, response=response), ensure_ascii=False),
          file=records, flush=True)
    return correct, reason, response.get("cost_usd", 0)


def write_csv(path, rows):
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, rows[0])
        writer.writeheader()
        writer.writerows(rows)


def check(out, articles, ask):
    cases = read_csv(OUT / "hand-grades.csv")
    rows, cost = [], 0
    with (out / "check.jsonl").open("x", encoding="utf-8") as records:
        for number, case in enumerate(cases, 1):
            correct, reason, spent = grade(case, articles, ask, records)
            cost += spent
            rows.append(dict(source=case["source"], id=case["id"], hand_correct=int(case["hand_correct"]),
                             model_correct=correct, agree=int(correct == int(case["hand_correct"])),
                             model_reason=reason, hand_note=case["hand_note"]))
            print(f"  {number}/{len(cases)}  {case['id']}  hand {case['hand_correct']}  model {correct}", flush=True)
    write_csv(out / "check.csv", rows)
    agree = sum(row["agree"] for row in rows)
    wrong = [row for row in rows if not row["hand_correct"]]
    print(f"\nThe model agreed with our grades on {agree}/{len(rows)} answers ({agree / len(rows):.1%}); "
          f"the proposal requires {THRESHOLD:.0%}.")
    print(f"It found {sum(row['model_correct'] == 0 for row in wrong)} of the {len(wrong)} answers we graded wrong. "
          f"Saying 'correct' every time would agree on {len(rows) - len(wrong)}/{len(rows)}.")
    for row in rows:
        if not row["agree"]:
            print(f"  disagree {row['id']} ({row['source']}): hand {row['hand_correct']}, "
                  f"model {row['model_correct']}: {row['model_reason']}")
    print(f"Cost {cost:.6f} USD. Saved {out / 'check.csv'}")


def test(out, articles, ask):
    checked = read_csv(out / "check.csv")
    agreement = sum(int(row["agree"]) for row in checked) / len(checked)
    if agreement < THRESHOLD:
        raise SystemExit(f"The model agreed with {agreement:.1%} of our grades, below {THRESHOLD:.0%}: "
                         "it cannot be trusted to grade the test answers.")
    rows, cost = [], 0
    with (out / "test.jsonl").open("x", encoding="utf-8") as records:
        for version in VERSIONS:
            with (TEST_RUNS / version / "run1.jsonl").open(encoding="utf-8") as stream:
                for line in stream:
                    record = json.loads(line)
                    row = dict(version=version, id=record["id"], gold=record["gold"], citation=record["citation"],
                               citation_score=citation_score(record["gold"], record["citation"]),
                               model_correct="", model_reason="")
                    if row["citation_score"]:
                        case = dict(id=record["id"], question=record["question"], gold=record["gold"],
                                    answer=answer_text(record))
                        row["model_correct"], row["model_reason"], spent = grade(case, articles, ask, records)
                        cost += spent
                    row["fully_correct"] = int(row["model_correct"] == 1)
                    rows.append(row)
            print(f"  graded {version}", flush=True)
    write_csv(out / "test.csv", rows)
    print(f"Cost {cost:.6f} USD. Saved {out / 'test.csv'}")
    compare(out)


def compare(out):
    """Compare the versions on fully correct answers, from the saved test grades."""
    rows = read_csv(out / "test.csv")
    full = {v: {row["id"] for row in rows if row["version"] == v and row["fully_correct"] == "1"} for v in VERSIONS}
    print(f"\n{'version':8}{'cites gold':>12}{'and answer correct':>20}")
    for version in VERSIONS:
        cited = sum(row["citation_score"] == "1" for row in rows if row["version"] == version)
        print(f"{version:8}{cited:>12}{len(full[version]):>20}")
    paired = []
    for first, second in (("B", "A-v2"), ("A", "B"), ("A", "A-v2")):
        only_first, only_second = sorted(full[first] - full[second]), sorted(full[second] - full[first])
        paired.append(dict(first=first, second=second, first_fully_correct=len(full[first]),
                           second_fully_correct=len(full[second]), only_first=len(only_first),
                           only_second=len(only_second), exact_mcnemar_p=round(mcnemar(len(only_first), len(only_second)), 4),
                           only_first_ids=" ".join(only_first), only_second_ids=" ".join(only_second)))
        print(f"{first} against {second}: only {first} {len(only_first)}, only {second} {len(only_second)}, "
              f"exact McNemar p = {paired[-1]['exact_mcnemar_p']}")
    write_csv(out / "paired.csv", paired)
    print(f"Saved {out / 'paired.csv'}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("check", "test", "compare"))
    parser.add_argument("--model", default=GRADER_MODEL, help=f"grader model (default {GRADER_MODEL})")
    args = parser.parse_args()
    if args.command == "compare":
        try:
            return compare(OUT / args.model)
        except FileExistsError as error:
            raise SystemExit(f"{error.filename} already exists. Move it away to compare again.")
    env = model_env()
    model = args.model
    if not all(env.get(key) for key in ("OPENAI_BASE_URL", "OPENAI_API_KEY")):
        parser.error("Set OPENAI_BASE_URL and OPENAI_API_KEY in the environment or project .env file.")
    articles = {a["id"]: a for a in map(json.loads, CORPUS.read_text(encoding="utf-8").splitlines())}
    command = check if args.command == "check" else test
    out = OUT / model
    if command is test and not (out / "check.csv").exists():
        parser.error(f"Run check with {model} first.")
    out.mkdir(exist_ok=True)
    try:
        command(out, articles, lambda prompt: ask_model(prompt, env, model))
    except FileExistsError as error:
        raise SystemExit(f"{error.filename} already exists. Move it away to grade again.")


if __name__ == "__main__":
    main()
