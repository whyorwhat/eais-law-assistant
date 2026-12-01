def citation_score(gold_ids, prediction):
    return int(prediction in gold_ids.split("|"))


def main():
    gold = "CO:336c"
    for prediction, expected in [("CO:336c", 1), ("CO:336", 0)]:
        actual = citation_score(gold, prediction)
        print(f"Q022  gold=CO:336c  prediction={prediction}  expected={expected}  score={actual}")
        if actual != expected:
            raise SystemExit("Scorer check failed")


if __name__ == "__main__":
    main()
