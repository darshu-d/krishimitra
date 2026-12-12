# Setup and configuration

## Quick start

### Docker (everything)

```bash
cp .env.example .env          # add ANTHROPIC_API_KEY and set KM_LLM_PROVIDER=anthropic
docker compose up --build
```

Open http://localhost:8080. The API is on http://localhost:8000 (docs at `/docs`). Postgres
with pgvector runs in the `db` service and the advisories are indexed on first start.

### Local development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e "backend[dev]"            # add ,voice,leaf,postgres,embeddings as needed
cd backend && uvicorn app.main:app --reload --port 8000

# in another terminal
cd frontend && npm install && npm run dev   # http://localhost:5173
```

Without an API key the backend runs in **offline mode**: a deterministic, rule-based planner
calls the same tools and builds an extractive answer from them. It exists so the full pipeline
(graph, tools, retrieval, citations, channels) runs in tests, CI and demos without a key.

To use Claude:

```bash
ant auth login        # or: export ANTHROPIC_API_KEY=...
export KM_LLM_PROVIDER=anthropic
```

### Configuration

All settings are environment variables prefixed `KM_` (see [.env.example](../.env.example) and
[backend/app/config.py](../backend/app/config.py)). The main ones:

| Variable | Default | Notes |
|---|---|---|
| `KM_LLM_PROVIDER` | `offline` | `anthropic` to use Claude |
| `KM_ANTHROPIC_MODEL` | `claude-opus-5-5` | any Claude model id |
| `KM_ANTHROPIC_EFFORT` | `low` | `low` keeps chat answers quick and cheap |
| `KM_STORE` | `memory` | `postgres` for pgvector |
| `KM_EMBEDDER` | `hash` | `fastembed` for multilingual sentence embeddings |
| `KM_DATA_GOV_API_KEY` | | free key from data.gov.in, needed for mandi prices |
| `KM_LEAF_MODEL_PATH` | `models/mmnet.tflite` | see [models/README.md](../models/README.md) |
| `KM_WHATSAPP_*` | | token, phone number id, verify token, app secret |

## Knowledge base

`data/advisories/` holds 25 short **sample** advisories (paddy, tomato, banana, cotton,
groundnut, maize, wheat, chilli, onion, irrigation, soil, schemes, safety), written for
development from public TNAU Agritech Portal and ICAR guidance. They are not official documents.
For real use, download the official advisory PDFs from TNAU, ICAR institutes and state
agriculture departments and index them:

```bash
cd backend
python -m app.rag.index --dir /path/to/pdfs            # PDFs, Markdown or text
KM_STORE=postgres python -m app.rag.index --dir /path/to/pdfs --reset
```

## WhatsApp

1. In Meta for Developers, create an app with the WhatsApp product and use the free test number.
2. Put the access token, phone number id, app secret and a verify token of your choice in `.env`.
3. Expose the API (for example `ngrok http 8000`) and set the webhook URL to
   `https://<host>/webhooks/whatsapp` with the same verify token. Subscribe to `messages`.

Text, voice notes (Ogg/Opus, transcribed with Whisper) and leaf photos are supported. The webhook
checks the `X-Hub-Signature-256` signature, acknowledges at once and replies in the background.

## Evaluation

`eval/questions.jsonl` has **100 questions**: 74 advisory questions (50 English, 12 Tamil,
12 Hindi), 14 live-data questions (weather, mandi prices, irrigation) and 12 out-of-scope
questions whose right answer is "I don't know". `eval/run_eval.py` scores:

- **Retrieval hit@k / MRR**: is the expected advisory in the top-k chunks?
- **Tool routing**: did the agent call the tools the question needs?
- **Answer correctness**: does the answer contain the key facts (product, dose, practice)?
- **Citation accuracy**: does the answer cite the right advisory?
- **Abstention**: on out-of-scope questions, does it decline instead of answering?
- **Hallucination rate**: answers with a number that appears in no source, tool output or the
  question, plus out-of-scope questions answered anyway.

```bash
python eval/run_eval.py                                   # offline, mocked weather/mandi APIs
KM_LLM_PROVIDER=anthropic python eval/run_eval.py         # with Claude
```

### Results (offline mode, measured 12 Dec 2026)

Offline LLM, hashing embedder, in-memory store, mocked weather and mandi APIs. The Postgres +
pgvector store gives the same retrieval numbers.

| Metric | Value |
|---|---|
| Retrieval hit@4 | 97.3% (72/74) |
| Retrieval hit@1 | 95.9% (71/74) |
| Retrieval MRR | 0.966 |
| Retrieval hit@4, English / Tamil / Hindi | 100% / 91.7% / 91.7% |
| Tool routing accuracy | 100% (88/88) |
| Answer correctness | 83.0% (73/88) |
| Citation accuracy | 97.3% (72/74) |
| Abstention on out-of-scope questions | 100% (12/12) |
| Hallucination rate | 0% (0/100) |
| Latency p50 (offline, excludes LLM) | 6 ms |

How to read these honestly:

- The library is small (25 documents, 59 chunks), so retrieval is easy. Expect lower numbers on
  a real corpus of hundreds of PDFs.
- The Tamil/Hindi glossary (`backend/app/lang.py`) was extended while looking at eval
  failures, so the Tamil and Hindi retrieval numbers are optimistic. A held-out set would be fairer.
- Answer correctness and hallucination here measure the offline extractive answerer, which can
  only copy sentences, so it cannot hallucinate numbers. **The Claude numbers are not filled in
  yet**: run the eval with `KM_LLM_PROVIDER=anthropic` and put the table here. Each run also
  reports latency and estimated cost per query from token usage.

## Tests

```bash
cd backend && pytest -q                 # 48 tests; pgvector tests run when KM_TEST_DATABASE_URL is set
cd frontend && npm test
```

CI (GitHub Actions) runs lint, the backend tests against a real pgvector Postgres, the offline
evaluation (results go to the job summary), the frontend tests and build, and a Docker build.
