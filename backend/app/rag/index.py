"""Build the retriever from settings, and the ingest CLI.

python -m app.rag.index                 # index data/advisories into the configured store
python -m app.rag.index --dir ./pdfs    # index a folder of PDFs / Markdown
"""

from __future__ import annotations

import argparse
import logging
from functools import lru_cache
from pathlib import Path

from ..config import Settings, get_settings
from .chunking import chunk_document
from .documents import load_documents
from .embeddings import make_embedder
from .rerank import LexicalReranker
from .retriever import HybridRetriever
from .store import ChunkStore, MemoryStore, PgVectorStore

log = logging.getLogger(__name__)


def build_store(settings: Settings) -> ChunkStore:
    embedder = make_embedder(settings.embedder, settings.fastembed_model)
    if settings.store == "postgres":
        return PgVectorStore(settings.database_url, embedder)
    return MemoryStore(embedder)


def ingest(store: ChunkStore, directory: Path, settings: Settings) -> int:
    docs = load_documents(directory)
    chunks = [
        c for d in docs for c in chunk_document(d, settings.chunk_size, settings.chunk_overlap)
    ]
    store.add(chunks)
    log.info("indexed %d chunks from %d documents in %s", len(chunks), len(docs), directory)
    return len(chunks)


@lru_cache
def get_retriever() -> HybridRetriever:
    settings = get_settings()
    store = build_store(settings)
    if store.count() == 0 and settings.advisories_dir.exists():
        ingest(store, settings.advisories_dir, settings)
    return HybridRetriever(store, store.embedder, LexicalReranker())  # type: ignore[attr-defined]


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = get_settings()
    p = argparse.ArgumentParser(description="Index advisory documents")
    p.add_argument("--dir", type=Path, default=settings.advisories_dir)
    p.add_argument("--reset", action="store_true", help="clear the Postgres table first")
    args = p.parse_args()
    store = build_store(settings)
    if args.reset and isinstance(store, PgVectorStore):
        store.clear()
    n = ingest(store, args.dir, settings)
    print(f"Indexed {n} chunks into {settings.store} store ({store.count()} total).")


if __name__ == "__main__":
    main()
