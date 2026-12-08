"""Ask one English question about the Swiss Civil Code or Code of Obligations."""
import argparse
import json
from urllib.error import HTTPError, URLError

from baseline import Retriever, retrieval_options
from check_scorer import citation_score
from difficulty import model_env
from run_baseline import answer_question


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
    try:
        retriever = Retriever(args.version, env.get("COURSE_MODEL", "gpt-4o-mini"))
        result = answer_question(retriever, question, args.k, env)
    except HTTPError as exc:
        service = "Ollama (check bge-m3)" if "/api/embed" in exc.url else "Course API (check credentials and URL)"
        parser.exit(1, f"{service} returned HTTP {exc.code}.\n")
    except (URLError, TimeoutError):
        parser.exit(1, "Connection failed. Check local Ollama and the course API connection.\n")
    except (ImportError, KeyError):
        parser.exit(1, "Check the model configuration and install requirements.txt for A-v2.\n")
    except ValueError as exc:
        parser.exit(1, f"{exc}\n")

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
