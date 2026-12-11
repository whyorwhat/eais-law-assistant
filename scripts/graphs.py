"""Draw the three graphs of the proposal, and two on answer reliability, from saved results.

    python3 scripts/graphs.py

Reads saved files only and makes no API calls. Inputs and outputs are fixed below,
and the images are overwritten on every run:

  graph1-recall-vs-tokens.png   recall@k against tokens retrieved, one line for A and one for B (k = 1, 3, 5, 10, 20)
  graph2-misses-by-cause.png    A's test misses by cause, and how many B fixes by sending the gold article
  graph3-citations-vs-tokens.png correct citations (mean of three runs) against prompt tokens per question, for A, B and A-v2
  graph4-answer-reliability.png  run 1 test answers of each version: right article and correct answer, right article
                                 but wrong answer (graded by gpt-6.2-sol), or another article cited
  graph5-grader-check.png        how often each grader model agreed with our hand grades on 51 answers, and how many
                                 of the 5 answers we graded wrong it found
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RECALL = ROOT / "runs/2026-12-11-b-test/recall-a-vs-b.csv"
FIXES = {"B": ROOT / "runs/2026-12-11-test-compare/B/did-b-solve-a-misses-run1.csv",
         "A-v2": ROOT / "runs/2026-12-11-test-compare/A-v2/did-a-v2-solve-a-misses-run1.csv"}
SUMMARY = ROOT / "runs/2026-12-11-test-compare/summary.csv"
GRADES = ROOT / "runs/2026-12-11-answer-grades/gpt-6.2-sol/test.csv"
CHECKS = {model: ROOT / f"runs/2026-12-11-answer-grades/{model}/check.csv" for model in ("gpt-4o-mini", "gpt-6.2-sol")}
OUT = ROOT / "runs/2026-12-11-graphs"

# Each version keeps its colour in every graph (validated as a colour-blind-safe set).
COLOUR = {"A": "#257de0", "B": "#f47230", "A-v2": "#00b894"}
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"
CAUSES = ("vocabulary", "missing context", "both", "other")
# Answer outcomes in graph 4 use colours no version uses (violet and red pass the colour-blind check).
OUTCOMES = (("Right article, correct answer", "#6a4ce2", "white"), ("Right article, wrong answer", "#ec4647", "white"),
            ("Another article cited", "#d4d4d4", TEXT))
# Grader models in graph 5, again in colours no version uses (validated as a colour-blind-safe pair).
GRADER_COLOUR = {"gpt-4o-mini": "#f2a600", "gpt-6.2-sol": "#008a17"}


def read(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def axes(title):
    figure, ax = plt.subplots(figsize=(7, 4.4), dpi=200)
    figure.subplots_adjust(left=0.1, right=0.95, top=0.86, bottom=0.14)
    figure.text(0.1, 0.93, title, fontsize=12, color=TEXT, weight="bold")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#cccccc")
    ax.tick_params(colors=MUTED, labelsize=9, length=0)
    ax.grid(color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    return figure, ax


def save(figure, name):
    figure.savefig(OUT / name, facecolor="white")
    plt.close(figure)
    print(f"Wrote {(OUT / name).relative_to(ROOT)}")


def graph1():
    rows = read(RECALL)
    figure, ax = axes("Recall@k against tokens retrieved, test set")
    for version, key in (("A", "a"), ("B", "b")):
        ax.plot([int(r[f"{key}_tokens"]) for r in rows], [int(r[f"{key}_recall"]) for r in rows], color=COLOUR[version],
                linewidth=1.6, marker="o", markersize=6, markeredgecolor="white", markeredgewidth=1.5, label=version)
    ax.set_xlim(0, 3400)
    ax.set_xlabel("Tokens retrieved per question (mean)", color=MUTED, fontsize=9)
    ax.set_ylim(40, 100)
    ax.set_ylabel("Recall@k (questions of 100)", color=MUTED, fontsize=9)
    ax.legend(frameon=False, fontsize=10, labelcolor=TEXT, loc="lower right")
    save(figure, "graph1-recall-vs-tokens.png")


def graph2():
    rows = read(FIXES["B"])
    misses = {c: sum(r["cause"] == c for r in rows) for c in CAUSES}
    fixed = {c: sum(r["cause"] == c and r["b_gold_sent"] == "yes" for r in rows) for c in CAUSES}
    figure, ax = axes(f"A's {len(rows)} test misses by cause, and how many B fixes")
    width = 0.34
    for n, (label, version, values) in enumerate((("A's misses", "A", misses), ("Fixed by B", "B", fixed))):
        positions = [i + (n - 0.5) * (width + 0.02) for i in range(len(CAUSES))]
        bars = ax.bar(positions, [values[c] for c in CAUSES], width, color=COLOUR[version], label=label)
        for bar, cause in zip(bars, CAUSES):
            ax.annotate(str(values[cause]), (bar.get_x() + bar.get_width() / 2, values[cause]), xytext=(0, 3),
                        textcoords="offset points", ha="center", fontsize=9, color=TEXT)
    ax.set_xticks(range(len(CAUSES)))
    ax.set_xticklabels([c.capitalize() for c in CAUSES], color=TEXT, fontsize=10)
    ax.set_xlabel("Cause of A's miss", color=MUTED, fontsize=9)
    ax.set_ylim(0, 19)
    ax.set_yticks([0, 5, 10, 15])
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Questions", color=MUTED, fontsize=9)
    ax.legend(frameon=False, fontsize=9, labelcolor=TEXT, loc="upper right")
    save(figure, "graph2-misses-by-cause.png")


def graph3():
    means = {r["version"]: r for r in read(SUMMARY) if r["run"] == "mean"}
    figure, ax = axes("Correct citations against prompt tokens, test set")
    for version, row in means.items():
        tokens, correct = int(row["prompt_tokens"]) / int(row["questions"]), float(row["correct"])
        ax.plot(tokens, correct, "o", color=COLOUR[version], markersize=9, markeredgecolor="white", markeredgewidth=1.5)
        ax.annotate(version, (tokens, correct), xytext=(0, 9), textcoords="offset points", ha="center",
                    fontsize=10, color=TEXT)
    ax.set_xlim(0, 1000)
    ax.set_xlabel("Prompt tokens per question (mean)", color=MUTED, fontsize=9)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Correct citations (of 100, mean of 3 runs)", color=MUTED, fontsize=9)
    save(figure, "graph3-citations-vs-tokens.png")


def graph4():
    rows = read(GRADES)
    versions = ("A", "B", "A-v2")
    counts = {v: [sum(r["version"] == v and r["citation_score"] == "1" and r["model_correct"] == "1" for r in rows),
                  sum(r["version"] == v and r["citation_score"] == "1" and r["model_correct"] == "0" for r in rows),
                  sum(r["version"] == v and r["citation_score"] == "0" for r in rows)] for v in versions}
    figure, ax = axes("Test answers by cited article and grader verdict, run 1")
    for n, (label, colour, ink) in enumerate(OUTCOMES):
        left = [sum(counts[v][:n]) for v in versions]
        values = [counts[v][n] for v in versions]
        bars = ax.barh(versions, values, 0.55, left=left, color=colour, edgecolor="white", linewidth=2, label=label)
        for bar, value in zip(bars, values):
            ax.annotate(str(value), (bar.get_x() + bar.get_width() / 2, bar.get_y() + bar.get_height() / 2),
                        ha="center", va="center", fontsize=10, color=ink, weight="bold")
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Test questions (of 100)", color=MUTED, fontsize=9)
    ax.tick_params(axis="y", labelsize=11, labelcolor=TEXT)
    ax.grid(axis="y", visible=False)
    ax.legend(frameon=False, fontsize=9, labelcolor=TEXT, ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0),
              handlelength=1.2, columnspacing=1.2)
    save(figure, "graph4-answer-reliability.png")


def graph5():
    figure, ax = axes("Grader verdicts against our hand grades, 51 answers")
    groups = ("Agrees with our grades", "Finds the answers we graded wrong")
    width = 0.34
    for n, (model, path) in enumerate(CHECKS.items()):
        rows = read(path)
        wrong = [r for r in rows if r["hand_correct"] == "0"]
        counts = ((sum(r["agree"] == "1" for r in rows), len(rows)),
                  (sum(r["model_correct"] == "0" for r in wrong), len(wrong)))
        positions = [i + (n - 0.5) * (width + 0.02) for i in range(len(groups))]
        bars = ax.bar(positions, [100 * k / total for k, total in counts], width, color=GRADER_COLOUR[model], label=model)
        for bar, (k, total) in zip(bars, counts):
            ax.annotate(f"{k} of {total}", (bar.get_x() + bar.get_width() / 2, bar.get_height()), xytext=(0, 3),
                        textcoords="offset points", ha="center", fontsize=9, color=TEXT)
    ax.set_xticks(range(len(groups)))
    ax.set_xticklabels(groups, color=TEXT, fontsize=10)
    ax.set_ylim(0, 110)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("Share (%)", color=MUTED, fontsize=9)
    ax.grid(axis="x", visible=False)
    ax.legend(frameon=False, fontsize=9, labelcolor=TEXT, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0))
    save(figure, "graph5-grader-check.png")


def main():
    OUT.mkdir(exist_ok=True)
    graph1()
    graph2()
    graph3()
    graph4()
    graph5()


if __name__ == "__main__":
    main()
