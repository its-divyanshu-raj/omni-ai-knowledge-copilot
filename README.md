# OMNI AI Knowledge Copilot — learn by building

Goal: a document-grounded assistant with cited answers, approved tool actions, and reliable evaluations.

## Build order
1. Tokens and context budget (this lesson)
2. Embeddings and vector database
3. RAG retrieval and citation
4. Structured JSON output
5. Tool calling
6. Agents and bounded orchestration
7. Evals and guardrails
8. Dashboard and end-to-end testing

## Lesson 1
Run `python3 lesson1.py`. Try `python3 lesson1.py --window 50 --reserve 15`.
The default counter estimates tokens using words and punctuation for learning, not actual model limits. For real BPE tokenization, install `tiktoken` and run `python3 lesson1.py --exact`. The specified o200k_base encoding is an example; use your chosen model's own tokenizer and reserve message/tool overhead in production.

Run `python3 -m unittest -v` for three budget tests.
The tiny window is for demonstration only. Sources are preordered here; later retrieval will rank them. No API calls, charges, or credentials are used.

## Lesson 2: embeddings
Run `python3 lesson2.py "reset password"` or `python3 lesson2.py "travel receipt"`.
A vector represents text as numbers. This practice uses TF-IDF vectors and cosine similarity
to retrieve documents; it is a local lexical baseline, not a neural embedding model.
For example, it cannot reliably recognize synonyms without shared words.
In a later stage we will connect a real semantic embedding model and vector database.
Run `python3 -m unittest -v` to test both lessons. No model APIs or charges.

## Lesson 3: vector database
Run `python3 lesson3.py --index "reset password"` to create a local database.
Then run `python3 lesson3.py "travel receipt"` in a new process to retrieve saved vectors.
SQLite stores passage IDs, text, numeric vectors, and the matching TF-IDF vocabulary.
The SQL query computes exact cosine scores and returns the top results; this is a small
persistent vector store, not a specialized approximate nearest-neighbor engine.
No external API or credentials are needed. The demo database contains fictional documents.

## Lessons 4–5: RAG and structured output
Run `python3 lesson4.py "reset password"` or `python3 lesson4.py "spaceship"`.
The pipeline retrieves stored vectors, budgets the sources, returns a JSON object,
and rejects malformed output or citations outside the supplied sources. The default
is an extractive baseline, not live LLM generation. With an already installed
local Ollama model, use `python3 lesson4.py "reset password" --model YOUR_LOCAL_MODEL`.
This sends only to localhost and passes a response schema. The optional model path
has not been tested against a live model on this environment. No model is downloaded.
Reference: https://docs.ollama.com/capabilities/structured-outputs
JSON validation checks structure and source IDs, not the truth of all claims.
The token-budget estimate is for learning, not an exact production guarantee.

## Lessons 6–7: tool calling and agents
Run `python3 lesson5.py "Why is ticket 105 blocked?"`. A deterministic planner
looks up a fictional ticket, then searches documents if the ticket is blocked.
The tool executor validates each request against a strict allowlist. Drafts are
only previews. The agent logs called tools and stops at a bounded call count.
With an installed local Ollama model that supports tools, add `--model YOUR_LOCAL_MODEL`
to use native model-selected tool calls. The model adapter was not live-tested here.
Reference: https://docs.ollama.com/capabilities/tool-calling

## Lesson 8: Evals
Run `python3 lesson6.py` for the scorecard. Eleven fixed fictional cases measure
expected retrieved IDs, abstention on an unknown topic, ticket statuses and tool
sequences, draft-only behavior, rejected invalid citations/tools, and loop bounds.
Pass rate = passed cases / total cases × 100. The default offline implementation
passes these cases; the suite also intentionally tests broken generators/planners.
This small regression benchmark does **not** measure general LLM accuracy,
semantic retrieval, or whether every factual claim is supported by a citation.
Extend with held-out real-world cases and actual model outputs before deployment.

## Build 03 — the integrated local web application

This version combines the ten concepts in one working application. No package
installation is required for the default mode (Python 3.10+).

### Run it on your Mac
1. Unzip the project and open Terminal in the extracted folder.
2. Run `python3 app.py`.
3. Open **http://127.0.0.1:8765** in Safari or Chrome.
4. Start with "Password reset", try a support ticket, then upload a plain-text
   .txt/.md/.csv/.json document and ask a question specific to your file.
5. Open Evaluation lab and select Run all evaluations. A separate fictional
   benchmark runs, so it never changes the uploaded workspace.

Stop the server with Ctrl+C. The local SQLite database (`workspace.db`) persists the
document index; keep it private. Choose a separate database using `--db my_workspace.db`.
The server binds to localhost only; do not expose it directly to the internet.
It uses same-host/origin checks, text and size bounds, credential-pattern rejection,
strict tool arguments and allowlists, a tool-call cap, preview-only drafts,
and JSON/source-ID validation. These checks do not guarantee security or factual truth.

### Learn every concept
- Tokens and context window: inspect the estimated size and response reserve.
- Embeddings: TF-IDF word vectors, not semantic neural embeddings.
- Vector database: persistent SQLite with exact cosine search.
- RAG: ranked retrieval, budgeted sources and extractive answers.
- Structured output: a validated JSON result and citation IDs.
- Tool calling and agents: observe the bounded status → search trace.
- Evals: isolated 11-case regression benchmark.
- Guardrails: test invalid inputs, tool calls, citations and loops.

The default is a genuine offline search and deterministic agent, not a hosted
LLM. If you already have Ollama running with a locally installed model supporting
structured outputs and tool calls, opt in with `python3 app.py --local-model MODEL`.
The adapter has not been tested against a live model here. It only connects to
localhost and does not use AWS or paid APIs. Live model quality, neural embeddings,
PDF ingestion, authentication and production deployment remain future milestones.

### Verification
Run `python3 -m unittest discover -p 'test_*.py' -v` (31 tests).
The HTTP smoke test exercised actual assets and API calls: upload/query, agent,
evals and guardrail rejection. Optional browser test: install Playwright and its
Chromium browser, then `python3 browser_smoke.py` (or set CHROMIUM_PATH).
Browser verification in the build environment was blocked by unavailable Chromium
and an inaccessible cloud-browser localhost; visual/interaction verification on
your Mac remains outstanding.

## Build 04 — OpenAI Responses API (Step 1: connect the model)

This build adds a real, opt-in OpenAI API adapter for RAG answers. First inspect
the request without a network call:

```bash
python3 openai_adapter.py --model YOUR_MODEL_ID
```

Choose an actual model ID from your OpenAI API project that supports Structured
Outputs. Replace YOUR_MODEL_ID with that value. The dry run prints model,
instructions, input evidence, strict JSON schema and output token limit.
It requires no API key and incurs no cost.

To send ONE potentially billable test request with fictional content, explicitly
choose the live flag. Your terminal prompts for an API key without echoing it:

```bash
python3 openai_adapter.py --model YOUR_MODEL_ID --live
```

Obtain a project key at https://platform.openai.com/api-keys. Do not paste it into
chat, source, screenshots or GitHub. ChatGPT subscriptions and API billing are
separate. Review the model's pricing and available project quota first.
For the integrated app, explicitly opt into cloud usage:

```bash
python3 app.py --openai-model YOUR_MODEL_ID --allow-cloud-requests
```

The key stays in the local Python backend process (or OPENAI_API_KEY environment
variable). RAG requests in cloud mode send the question and selected passages to
OpenAI; use fictional/non-sensitive files. No call is made on startup or when
there is no retrieved evidence. The request uses store=false; see the provider's
data handling documentation for actual retention terms. The response is validated
for schema and source IDs, not automatically proven factual. Tool agents and evals
remain offline in this build. No live API request was made during development;
the 7 adapter tests use a mocked transport (38 tests total), plus the offline HTTP
smoke test. The deployed static browser edition remains offline and unchanged.
Official documentation: https://developers.openai.com/api/docs/guides/structured-outputs

## Build 05 — inspect before sending
On Mac, extract this ZIP, then double-click **Start OMNI.command** (or run
`bash "Start OMNI.command"` from the extracted folder). Offline mode is the default.
The local server opens the dashboard in your default browser. Keep Terminal open.
If the Mac blocks the launcher, run the bash command above manually.

Type a question, select **Preview API request**, and inspect the exact JSON shape:
model ID, instructions, retrieved evidence, output schema and token cap. No network
request or secret is needed. In cloud mode the server demands confirmation for each
RAG call, and the browser asks before sending it. The key is entered privately in
Terminal, neither printed nor stored in files. The server never returns it.
Live cloud results still need a real API key, available model access and sufficient
billing quota. No paid calls were made during this update.

## Build 06 — semantic-vector upgrade
Install Qwen3 and Nomic locally: `ollama pull qwen3:1.7b` and
`ollama pull nomic-embed-text`. Extract Build 06 as a separate folder next to
Build 05 on Desktop. Stop Build 05 (Ctrl+C), then double-click **Start Local AI.command**.
If Build 05's workspace.db exists, the launcher makes a SQLite backup copy in Build 06,
leaving the original untouched. For terminal use: `python3 app.py --local-model qwen3:1.7b --semantic --open-browser`.
All source text is sent only to localhost; no cloud model or API key is used for this mode.
The neural model produces dense vectors with search_document/search_query prefixes.
SQLite persists the normalized vectors and ranks by cosine similarity; the 0.45
threshold is an initial heuristic, not a probability or verified quality guarantee.
The inspector displays the dimensions and first 12 real numeric values.
The offline test suite still evaluates the lexical baseline; the semantic tests
mock Ollama with known vectors, not live model accuracy. Test the actual retrieval
with a paraphrased question on your Mac, and inspect the retrieved document.

## Build 07 — PDF ingestion
Extract next to Build 06, stop the previous local server, and launch
**Start Local AI.command**. Approve the free pypdf dependency installation if
prompted. The launcher creates a private copy of the old SQLite DB. Open
Add document, upload samples/sample-travel-policy.pdf, and ask:
"When are travel reimbursements due?" Expect a citation to page 2 and 14 days.
Supports text-based, unencrypted PDFs up to 2 MB / 30 pages and the existing
24,000-character per-document text budget. Scans without extractable text need
OCR, not included yet. PDF text is parsed locally with a timeout and validated
before indexing. The page numbers are actual PDF file page indices (starting at 1).
No API charges. Do not upload secrets or confidential records without permission.

## Build 08 — live evals
Extract next to Build 07; stop the previous server and launch Start Local AI.command.
Evaluation lab has separate "Run offline checks" and "Run live local model checks"
buttons. The latter calls the *installed local* Nomic and Qwen models on five
isolated fictional fixtures, not your actual uploaded data, and displays measured
elapsed time, retrieved IDs, citation/answer checks, abstentions and failures.
Download the JSON evidence report after the run. These are limited deterministic
checks (regex and citation IDs), not a statistically meaningful accuracy measure,
human-judged factuality, or security certification. The code tests mock model
responses and do not claim live results. The local model may pass or fail.

## Build 09 — reliable local JSON generation
After the first live test returned 4/5 (one invalid or empty JSON result),
Qwen3 now requests thinking disabled, uses a larger generation budget, and
retries invalid structured output once without changing the question or
retrieved evidence. Every successful response still validates schema and
citations. Persistent invalid responses remain explicit evaluation failures.
The actual cause of the original error is not confirmed; the live test must
be rerun. Extract beside Build 08 to preserve your existing database and
start the new local launcher.

## Build 10 — adaptive local generation
Build 09 passed the original failed paraphrase but regressed two other cases.
The fast first attempt is unchanged. For invalid output, the second attempt
enables Qwen3 reasoning with a larger token budget and clarifies the schema
for answering and abstaining. Citation validation remains strict and a
persistent failure stays a failure. The JSON report now identifies its build.
Extract next to Build 09, stop the old server, launch Start Local AI.command,
and rerun the exact same five live cases.

## Portfolio showcase (Build 10)

- Public browser version: https://its-divyanshu-raj.github.io/omni-ai-knowledge-copilot/
- The public page contains a working **lexical TF-IDF retrieval demonstration** and recorded local model evidence; it does not run hosted Qwen3 or accept PDF uploads.
- The full Python application uses local Ollama Qwen3, Nomic neural embeddings, SQLite cosine retrieval, text/PDF ingestion, schema-validated answers, and bounded tool-agent workflows.
- Real Build 10 evaluation: 5 of 5 fixed live cases passed on December 29, 2026; [report](docs/evaluation.json). Automated code tests: 58. These are finite tests, not a production accuracy metric or security certification.
- Developed with AI-assisted coding, and tested through hands-on setup, document queries, evaluation reports and iterative regression fixes.

### Run locally

Install Python 3.10+ and Ollama, then run:

```bash
ollama pull qwen3:1.7b
ollama pull nomic-embed-text
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-pdf.txt
.venv/bin/python app.py --local-model qwen3:1.7b --semantic --open-browser
```

If port 8765 is used by another instance, add `--port 8766`. Local SQLite workspace data and credentials are excluded from the repository. On Mac, `Start Local AI.command` is available; if necessary run it with Bash.
