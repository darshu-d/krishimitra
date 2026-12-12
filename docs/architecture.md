# Architecture

## Request flow

1. A question arrives as text, a voice note or a photo, from the web app (`/api/chat`,
   `/api/chat/voice`, `/api/chat/photo`) or WhatsApp (`/webhooks/whatsapp`).
2. Voice notes are transcribed with faster-whisper, which also detects the language.
3. The LangGraph agent runs:

```mermaid
stateDiagram-v2
    [*] --> prepare
    prepare --> agent
    agent --> tools: tool calls and steps < max
    tools --> agent
    agent --> finalize: answer (or step cap)
    finalize --> [*]
```

   - **prepare** detects the language from the script and builds the first message, noting an
     attached photo or sensor readings.
   - **agent** sends the transcript and the five tool schemas to Claude.
   - **tools** runs every requested tool concurrently and returns all results in one message.
     Tool failures (no photo, API down, no key) go back to the model as error results so it can
     explain or try something else.
   - **finalize** keeps only the advisory passages the answer actually cites and marks the answer
     as grounded or not.

4. The response carries the answer, citations, tool calls with timings, token usage, estimated
   cost and latency. WhatsApp replies add a short numbered source list.

## Retrieval

```mermaid
flowchart LR
    Q[question] --> X[expand Tamil/Hindi terms]
    X --> K[keyword search<br/>BM25 or Postgres tsvector]
    X --> V[vector search<br/>pgvector HNSW]
    K --> RRF[Reciprocal Rank Fusion]
    V --> RRF
    RRF --> RR[rerank and drop weak matches]
    RR --> TOP[top 4 chunks, tagged S1..S4]
```

Postgres uses the `simple` text-search configuration (no English stemming or stop words) so
Tamil and Hindi tokens are kept, and ORs the query terms together because farmer questions are
long and conversational.

## Grounding and hallucination controls

- The system prompt requires every agronomic fact to come from a tool result, with a citation.
- Retrieval returns nothing when no chunk covers enough of the question, and the tool result
  then says so explicitly.
- `diagnose_leaf` reports a confidence and asks for a better photo below 50%.
- The evaluation counts any number in an answer that is not in a source, tool output or the
  question as a hallucination.

## Scaling notes

- The API is stateless; run several replicas behind a load balancer. The retriever and models
  load once per process.
- pgvector's HNSW index keeps vector search fast into the millions of chunks.
- Whisper is the heaviest component; on CPU use the `small` model with int8, or move it to a GPU
  worker.

## Design decisions

- **Chunking**: advisories are split on headings first, then packed into ~700-character chunks
  with 120 characters of overlap. The title and section are prepended before embedding, so a
  chunk that only says "spray 0.6 g per litre" still knows it is about paddy blast.
- **Why hybrid search**: farmers ask with exact names (tricyclazole, Co 51) where keyword search
  is strong, and with descriptions ("leaves drying in round patches") where embeddings are strong.
  The two ranked lists are merged with Reciprocal Rank Fusion, which needs no score calibration.
- **Reranking and "I don't know"**: candidates that cover too little of the question are dropped.
  If nothing survives, the tool tells the model there is no advisory, and the prompt forbids
  inventing doses or prices.
- **Multilingual**: language is detected from the script; Tamil and Hindi crop and pest terms are
  expanded to English before keyword search; Claude rewrites the query in English for the search
  tool and answers in the farmer's language. Use `KM_EMBEDDER=fastembed` for a multilingual
  embedding model in production.
- **Tool choice**: Claude sees all five tools with strict JSON schemas and may call several in one
  turn (they run concurrently). The loop is capped at `KM_MAX_AGENT_STEPS`.
- **Cost**: effort `low` keeps each answer short and cheap, and every response reports token
  usage and an estimated cost. Prompt caching is switched on; it only takes effect once the
  system prompt and tools exceed the model's minimum cacheable length.
