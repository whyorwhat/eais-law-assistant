# Swiss law assistant · Peer testing · 9 December 2026

Unzip the archive and open a terminal in the folder containing this file. Use Python 3 and a running local Ollama server. We verified setup with Python 3.9.6. The archive includes both article indexes. No training or indexing is needed.

## Setup

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
ollama pull bge-m3
```

Start the Ollama app or run `ollama serve` in another terminal. Create a local file named `.env` beside this guide with your own course credentials. Use the course base URL without the final `/chat/completions`.

```text
OPENAI_BASE_URL=your_course_base_url
OPENAI_API_KEY=your_course_key
```

## Ask a question

```sh
python3 scripts/ask.py --version A-v2 "Can my employer make me pay for a required train trip?"
```

Use a new English question about the Swiss Civil Code or Code of Obligations. Use fictional details. The question and selected articles go to the course API for one paid answer call. The assistant is a course prototype. Check its citation and conclusion before relying on them.

- A (default) sends five plain articles.
- B sends five articles with their headings.
- A-v2 sends as many complete plain articles in A’s order as fit within B’s article token limit. The first use downloads the tokenizer vocabulary. Use `--k 1` for the smaller budget or `--k 5` for the default.

The output lists the answer, cited article, articles supplied, elapsed time and token usage when available. A citation warning means the returned ID did not match a supplied article. A matching ID alone does not establish correctness. If no article fits, A-v2 skips the answer call. Add `--json` for a full record including the question, prompt and response. Keep this output private.

If an index is missing, run `python3 scripts/baseline.py index --version A` or the same command with `--version B`. A-v2 needs both. For connection failures check `ollama list`, the course URL and your key.
