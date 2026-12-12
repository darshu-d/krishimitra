# KrishiMitra: AI Farm Assistant

KrishiMitra is a chat assistant for farmers. You can ask it a question in Tamil, Hindi or English, by typing, sending a voice note or sending a photo of a leaf, on the web or on WhatsApp. It looks the answer up in crop advisories and tells you where the answer came from. If it doesn't know, it says so and suggests asking the local Krishi Vigyan Kendra (KVK).

It builds on my [IoT precision irrigation project](https://github.com/darshu-d/iot-precision-irrigation-disease-prediction): the leaf-disease model and the irrigation readings from that project become tools the assistant can use.

![Web app answering a Hindi question about wheat rust](docs/screenshot.png)

## What I did

- Built an agent with LangGraph and the Claude API that decides which tools a question needs. It can call several at once and runs them in parallel.
- Gave it five tools: a search over crop advisories, leaf-photo diagnosis with my MMNet TFLite model, weather from Open-Meteo, mandi prices from Agmarknet (data.gov.in), and irrigation advice from soil sensor readings.
- Built the search as hybrid retrieval: keyword search and vector search (PostgreSQL with pgvector), merged and then reranked. Every answer cites the passages it used, like [S1].
- Made it work in three languages. It detects the language from the script and expands Tamil and Hindi crop and pest words into English before searching.
- Added voice notes with Whisper, a WhatsApp Cloud API webhook and a React chat app.
- Wrote a 100-question test set (English, Tamil, Hindi, live-data and out-of-scope questions) and a script that scores the assistant on it.

## Results

Measured on the 100-question set in offline mode (without Claude, using a rule-based stand-in), on 12 December 2026:

- The right advisory was in the top 4 search results for 72 of 74 questions (97%): 100% for English, and 11 of 12 for both Tamil and Hindi.
- It picked the right tools for all 88 answerable questions.
- It declined all 12 out-of-scope questions (for example cattle disease or saffron farming) instead of making something up.
- 73 of 88 answers contained the key facts (83%). Most misses were questions that describe symptoms, which the offline mode can't turn into a disease name.

## Tools

Python, FastAPI, LangGraph, Claude API, PostgreSQL, pgvector, Whisper, TensorFlow Lite, React, TypeScript, WhatsApp Cloud API, Docker, GitHub Actions

## How to run

```
cp .env.example .env
docker compose up --build
```

Then open http://localhost:8080. To use Claude, put your `ANTHROPIC_API_KEY` in `.env` and set `KM_LLM_PROVIDER=anthropic`. Without a key it runs in offline mode.

To run the tests and the evaluation:

```
pip install -e "backend[dev]"
cd backend && python -m pytest
cd .. && python eval/run_eval.py
```

Setup without Docker, all the settings and the WhatsApp setup are in [docs/setup.md](docs/setup.md). How it works is explained in [docs/architecture.md](docs/architecture.md).

## Notes

- The advisory library is 25 short sample advisories I wrote from public TNAU Agritech and ICAR guidance. They aren't official documents. To use real advisories, put the PDFs in a folder and run `python -m app.rag.index --dir <folder>`.
- The results above come from offline mode, not Claude, and the library is small, so search is easier than it would be on a full collection of advisories.
- I added Tamil and Hindi words to the glossary while looking at the questions it got wrong, so the Tamil and Hindi scores are probably a bit optimistic.
- The MMNet model file isn't in the repo. Copy `mmnet.tflite` into `models/` to turn on leaf diagnosis.
- The screenshot was taken in offline mode, which answers in English. With Claude it answers in the farmer's language.
