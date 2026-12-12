"""Hybrid retrieval: keyword + vector search, fused with Reciprocal Rank Fusion,
then reranked.

Why hybrid: farmers ask with exact product names, doses and local crop names
("tricyclazole", "Co 51", "நெல்") where keyword search shines, and with
descriptions ("leaves turning yellow from the tip") where embeddings shine.
RRF merges the two ranked lists without having to calibrate their scores.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..lang import expand_query
from .documents import Chunk
from .embeddings import Embedder, tokenize
from .rerank import Reranker
from .store import ChunkStore

RRF_K = 60


@dataclass
class Hit:
    chunk: Chunk
    score: float
    keyword_rank: int | None = None
    vector_rank: int | None = None

    def to_dict(self) -> dict:
        return {
            **self.chunk.citation(),
            "chunk_id": self.chunk.chunk_id,
            "text": self.chunk.text,
            "score": round(self.score, 4),
        }


class HybridRetriever:
    def __init__(
        self, store: ChunkStore, embedder: Embedder, reranker: Reranker, candidates: int = 20
    ) -> None:
        self.store, self.embedder, self.reranker = store, embedder, reranker
        self.candidates = candidates

    def search(self, query: str, k: int = 4) -> list[Hit]:
        q = expand_query(query)
        if not tokenize(q):
            return []
        qvec = self.embedder.embed([q])[0]
        kw = self.store.keyword_search(q, self.candidates)
        vec = self.store.vector_search(qvec, self.candidates)

        fused: dict[str, Hit] = {}
        for rank, (chunk, _) in enumerate(kw, start=1):
            h = fused.setdefault(chunk.chunk_id, Hit(chunk, 0.0))
            h.score += 1 / (RRF_K + rank)
            h.keyword_rank = rank
        for rank, (chunk, _) in enumerate(vec, start=1):
            h = fused.setdefault(chunk.chunk_id, Hit(chunk, 0.0))
            h.score += 1 / (RRF_K + rank)
            h.vector_rank = rank

        ranked = sorted(fused.values(), key=lambda h: -h.score)
        return self.reranker.rerank(q, ranked)[:k]
