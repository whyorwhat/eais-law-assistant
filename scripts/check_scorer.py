"""Check article citation scoring."""
from citations import citation_score


def main():
    gold = "CO:336c"
    cases = [("CO:336c", 1), ("CO:336", 0), ("CO:336c:2", 1), ("CO:336:2", 0)]
    for prediction, expected in cases:
        actual = citation_score(gold, prediction)
        print(f"Q022  gold=CO:336c  prediction={prediction}  expected={expected}  score={actual}")
        if actual != expected:
            raise SystemExit("Scorer check failed")


if __name__ == "__main__":
    main()
