"""Integration test for the PostgreSQL + pgvector store.

Runs only when KM_TEST_DATABASE_URL points at a Postgres with the vector
extension, e.g. `docker compose up -d db` and
KM_TEST_DATABASE_URL=postgresql://krishimitra:krishimitra@localhost:5432/krishimitra
"""

import os

import pytest

from app.rag.chunking import chunk_document
from app.rag.documents import load_documents
from app.rag.embeddings import HashEmbedder
from app.rag.rerank import LexicalReranker
from app.rag.retriever import HybridRetriever

DSN = os.environ.get("KM_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DSN, reason="KM_TEST_DATABASE_URL not set")


@pytest.fixture(scope="module")
def pg_retriever(settings):
    from app.rag.store import PgVectorStore

    store = PgVectorStore(DSN, HashEmbedder())
    store.clear()
    docs = load_documents(settings.advisories_dir)
    store.add([c for d in docs for c in chunk_document(d)])
    return HybridRetriever(store, store.embedder, LexicalReranker())


def test_pg_hybrid_search(pg_retriever):
    hits = pg_retriever.search("pink bollworm pheromone traps in cotton")
    assert hits[0].chunk.doc_id == "cotton-pink-bollworm"
    assert hits[0].keyword_rank is not None and hits[0].vector_rank is not None


def test_pg_multilingual_and_out_of_scope(pg_retriever):
    assert pg_retriever.search("गेहूं में पीला रतुआ")[0].chunk.doc_id == "wheat-yellow-rust"
    assert pg_retriever.search("what is the stock price of reliance") == []


def test_pg_upsert_is_idempotent(pg_retriever, settings):
    before = pg_retriever.store.count()
    docs = load_documents(settings.advisories_dir)
    pg_retriever.store.add(chunk_document(docs[0]))
    assert pg_retriever.store.count() == before
