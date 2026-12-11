"""Draw the three graphs of the proposal from saved test-set results.

    python3 scripts/graphs.py

Reads saved files only and makes no API calls. Inputs and outputs are fixed below,
and the images are overwritten on every run:

  graph1-recall-vs-tokens.png   recall@k against tokens retrieved, one line for A and one for B (k = 1, 3, 5, 10, 20)
  graph2-misses-by-cause.png    A's test misses by cause, and how many B fixes by sending the gold article
  graph3-citations-vs-tokens.png correct citations (mean of three runs) against prompt tokens per question, for A, B and A-v2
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
OUT = ROOT / "runs/2026-12-11-graphs"

# Each version keeps its colour in every graph (validated as a colour-blind-safe set).
COLOUR = {"A": "#257de0", "B": "#f47230", "A-v2": "#00b894"}
TEXT, MUTED, GRID = "#191919", "#666666", "#e5e5e5"
CAUSES = ("vocabulary", "missing context", "both", "other")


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


def main():
    OUT.mkdir(exist_ok=True)
    graph1()
    graph2()
    graph3()


if __name__ == "__main__":
    main()
