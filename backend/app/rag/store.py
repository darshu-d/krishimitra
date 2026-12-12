"""Chunk stores: in-memory (default) and PostgreSQL + pgvector.

Both expose the same two primitives, vector search and keyword search, so the
hybrid retriever does not care where chunks live.
"""

from __future__ import annotations

from typing import Protocol

import numpy as np

from .bm25 import BM25
from .chunking import embedding_text
from .documents import Chunk
from .embeddings import Embedder


class ChunkStore(Protocol):
    def add(self, chunks: list[Chunk]) -> None: ...
    def vector_search(self, qvec: np.ndarray, k: int) -> list[tuple[Chunk, float]]: ...
    def keyword_search(self, query: str, k: int) -> list[tuple[Chunk, float]]: ...
    def count(self) -> int: ...


class MemoryStore:
    def __init__(self, embedder: Embedder) -> None:
        self.embedder = embedder
        self.chunks: list[Chunk] = []
        self.vecs = np.zeros((0, embedder.dim), dtype=np.float32)
        self._bm25: BM25 | None = None

    def add(self, chunks: list[Chunk]) -> None:
        if not chunks:
            return
        texts = [embedding_text(c) for c in chunks]
        self.vecs = np.vstack([self.vecs, self.embedder.embed(texts)])
        self.chunks.extend(chunks)
        self._bm25 = BM25([embedding_text(c) for c in self.chunks])

    def vector_search(self, qvec: np.ndarray, k: int) -> list[tuple[Chunk, float]]:
        if not self.chunks:
            return []
        sims = self.vecs @ qvec
        idx = np.argsort(-sims)[:k]
        return [(self.chunks[i], float(sims[i])) for i in idx]

    def keyword_search(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        if not self._bm25:
            return []
        scores = self._bm25.scores(query)
        idx = sorted(range(len(scores)), key=lambda i: -scores[i])[:k]
        return [(self.chunks[i], scores[i]) for i in idx if scores[i] > 0]

    def count(self) -> int:
        return len(self.chunks)


SCHEMA = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS chunks (
    chunk_id   TEXT PRIMARY KEY,
    doc_id     TEXT NOT NULL,
    title      TEXT NOT NULL,
    section    TEXT NOT NULL DEFAULT '',
    source     TEXT NOT NULL DEFAULT '',
    url        TEXT NOT NULL DEFAULT '',
    text       TEXT NOT NULL,
    embedding  vector({dim}) NOT NULL,
    tsv        tsvector GENERATED ALWAYS AS (
                   to_tsvector('simple', title || ' ' || section || ' ' || text)) STORED
);
CREATE INDEX IF NOT EXISTS chunks_tsv_idx ON chunks USING GIN (tsv);
CREATE INDEX IF NOT EXISTS chunks_embedding_idx ON chunks
    USING hnsw (embedding vector_cosine_ops);
"""


class PgVectorStore:
    """PostgreSQL store: pgvector HNSW for vectors, a GIN tsvector index for keywords.

    The 'simple' text-search configuration is used on purpose: it lowercases and
    splits without English stemming or stop words, so Tamil and Hindi tokens
    survive.
    """

    def __init__(self, dsn: str, embedder: Embedder) -> None:
        import psycopg
        from pgvector.psycopg import register_vector

        self.embedder = embedder
        self.conn = psycopg.connect(dsn, autocommit=True)
        self.conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        register_vector(self.conn)
        self.conn.execute(SCHEMA.format(dim=embedder.dim))

    def add(self, chunks: list[Chunk]) -> None:
        if not chunks:
            return
        vecs = self.embedder.embed([embedding_text(c) for c in chunks])
        with self.conn.cursor() as cur:
            cur.executemany(
                """INSERT INTO chunks
                     (chunk_id, doc_id, title, section, source, url, text, embedding)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                   ON CONFLICT (chunk_id) DO UPDATE SET text = EXCLUDED.text,
                       embedding = EXCLUDED.embedding, title = EXCLUDED.title,
                       section = EXCLUDED.section, source = EXCLUDED.source, url = EXCLUDED.url""",
                [
                    (c.chunk_id, c.doc_id, c.title, c.section, c.source, c.url, c.text, v)
                    for c, v in zip(chunks, vecs, strict=True)
                ],
            )

    _COLS = "chunk_id, doc_id, title, section, source, url, text"

    @staticmethod
    def _row(r: tuple) -> Chunk:
        return Chunk(
            chunk_id=r[0], doc_id=r[1], title=r[2], section=r[3], source=r[4], url=r[5], text=r[6]
        )

    def vector_search(self, qvec: np.ndarray, k: int) -> list[tuple[Chunk, float]]:
        rows = self.conn.execute(
            f"SELECT {self._COLS}, 1 - (embedding <=> %s) AS score FROM chunks "
            "ORDER BY embedding <=> %s LIMIT %s",
            (qvec, qvec, k),
        ).fetchall()
        return [(self._row(r), float(r[7])) for r in rows]

    def keyword_search(self, query: str, k: int) -> list[tuple[Chunk, float]]:
        # OR the query terms together: farmer questions are long and conversational,
        # so requiring every word (plainto_tsquery) would almost never match.
        from .embeddings import tokenize

        terms = [t.replace("'", "") for t in tokenize(query)]
        if not terms:
            return []
        tsq = " | ".join(dict.fromkeys(terms))
        rows = self.conn.execute(
            f"SELECT {self._COLS}, ts_rank_cd(tsv, q) AS score "
            "FROM chunks, to_tsquery('simple', %s) q WHERE tsv @@ q "
            "ORDER BY score DESC LIMIT %s",
            (tsq, k),
        ).fetchall()
        return [(self._row(r), float(r[7])) for r in rows]

    def count(self) -> int:
        return self.conn.execute("SELECT count(*) FROM chunks").fetchone()[0]

    def clear(self) -> None:
        self.conn.execute("TRUNCATE chunks")
