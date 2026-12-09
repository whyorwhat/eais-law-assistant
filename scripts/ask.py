"""Ask one English question about the Swiss Civil Code or Code of Obligations."""
import argparse
import json

from baseline import Retriever, retrieval_options
from answering import answer_question, model_env
from citations import citation_score


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question", help="Put the whole question in quotes")
    retrieval_options(parser)
    parser.add_argument("--json", action="store_true", help="Print the full run including prompt and response")
    args = parser.parse_args()
    question = args.question.strip()
    if not question:
        parser.error("Enter a non-empty question.")
    env = model_env()
    if not all(env.get(key) for key in ("OPENAI_BASE_URL", "OPENAI_API_KEY")):
        parser.error("Set OPENAI_BASE_URL and OPENAI_API_KEY in the environment or project .env file.")
    retriever = Retriever(args.version, env.get("COURSE_MODEL", "gpt-4o-mini"))
    result = answer_question(retriever, question, args.k, env)

    selected = result["selected"]
    supported = bool(citation_score("|".join(selected), result["citation"])) if selected else False
    result["citation_in_context"] = supported
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        if result["usable"]:
            print("Answer:", result["answer"])
            print("Citation:", result["citation"])
            if not supported:
                print("Warning: the citation does not match any supplied article ID.")
        else:
            print("No usable answer.", result.get("skipped", "Check the model response."))
        print(f"Articles supplied ({args.version}):", ", ".join(selected) or "none")
        if "budget_tokens" in result:
            print(f"Article tokens: {result['context_tokens']} of {result['budget_tokens']}")
        usage = result["response"].get("usage") or {}
        if "total_tokens" in usage:
            print("Total model tokens:", usage["total_tokens"])
        print(f"Elapsed: {result['seconds']:.2f} s")
    if not result["usable"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
