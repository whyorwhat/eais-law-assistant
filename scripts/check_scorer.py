"""Check exact article-ID matching with two fixed predictions for Q022."""
from baseline import hit_at_k


def main():
    gold = {"CO:336c"}
    for prediction, expected in [("CO:336c", 1), ("CO:336", 0)]:
        actual = hit_at_k(gold, [prediction], 1)
        print(f"Q022  gold=CO:336c  prediction={prediction}  expected={expected}  score={actual}")
        if actual != expected:
            raise SystemExit("Scorer check failed")


if __name__ == "__main__":
    main()
