"""Rerankers.

``LexicalReranker`` (default, no downloads) re-scores the fused candidates by how
much of the question's content words each chunk covers, weighting the title
and section more, and drops candidates that cover almost nothing. Dropping
weak candidates is the first defence against hallucination: if nothing
relevant comes back, the agent is told so and says "I don't know" instead of
improvising.

``CrossEncoderReranker`` uses a cross-encoder through fastembed for production.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from .chunking import embedding_text
from .embeddings import tokenize

if TYPE_CHECKING:
    from .retriever import Hit

STOPWORDS = set(
    """a an the and or of to in on for with is are was were be been my me i we our you your
    it its this that these those what which how when where why who do does did can could should
    would will shall may might about from at by as into than then there their them they any some
    much many more most very also just not no yes please tell give get need want use using my
    crop crops farm farmer field plant plants grow growing treat treatment control manage
    management best good problem help know disease diseases""".split()
)


def content_terms(text: str) -> set[str]:
    return {t for t in tokenize(text) if t not in STOPWORDS and len(t) > 1}


class Reranker(Protocol):
    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]: ...


class LexicalReranker:
    def __init__(self, min_coverage: float = 0.34, weight: float = 0.05) -> None:
        self.min_coverage = min_coverage
        self.weight = weight

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        q = content_terms(query)
        if not q:
            return hits
        out = []
        for h in hits:
            body = content_terms(embedding_text(h.chunk))
            head = content_terms(f"{h.chunk.title} {h.chunk.section}")
            # Native-script words the library doesn't contain were already expanded into
            # English by the glossary, so they only count when they match.
            matched = q & body
            denom = len({t for t in q if t.isascii()} | matched) or 1
            coverage = len(matched) / denom
            if coverage < self.min_coverage:
                continue
            title_bonus = len(q & head) / denom
            h.score = h.score + self.weight * (coverage + 0.5 * title_bonus)
            out.append(h)
        return sorted(out, key=lambda h: -h.score)


class CrossEncoderReranker:
    def __init__(
        self, model_name: str = "Xenova/ms-marco-MiniLM-L-6-v2", min_score: float = -4.0
    ) -> None:
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        self.model = TextCrossEncoder(model_name=model_name)
        self.min_score = min_score

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        if not hits:
            return hits
        scores = list(self.model.rerank(query, [embedding_text(h.chunk) for h in hits]))
        for h, s in zip(hits, scores, strict=True):
            h.score = float(s)
        return sorted((h for h in hits if h.score >= self.min_score), key=lambda h: -h.score)
