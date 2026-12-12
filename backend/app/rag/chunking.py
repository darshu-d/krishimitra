"""Structure-aware chunking.

Advisories are short and organised by headings (symptoms, management, dosage),
so we split on headings first, then pack paragraphs into chunks of about
``size`` characters with ``overlap`` characters carried over. Each chunk keeps
its document title and section heading, which is prepended when embedding so a
chunk like "Spray 0.6 g/l" still knows it is about paddy blast.
"""

from __future__ import annotations

import re

from .documents import Chunk, Document

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


def _sections(text: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    heading, buf = "", []
    for line in text.splitlines():
        m = _HEADING.match(line)
        if m:
            if "".join(buf).strip():
                sections.append((heading, "\n".join(buf).strip()))
            heading, buf = m.group(2).strip(), []
        else:
            buf.append(line)
    if "".join(buf).strip():
        sections.append((heading, "\n".join(buf).strip()))
    return sections


def _pack(paragraphs: list[str], size: int, overlap: int) -> list[str]:
    chunks: list[str] = []
    cur = ""
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        # Very long paragraphs (common in PDFs) are split on sentence boundaries.
        pieces = [para] if len(para) <= size else re.split(r"(?<=[.!?।])\s+", para)
        for piece in pieces:
            if cur and len(cur) + len(piece) + 1 > size:
                chunks.append(cur.strip())
                cur = cur[-overlap:] if overlap else ""
                # Start the carried-over tail at a word boundary.
                cur = cur[cur.find(" ") + 1 :] if " " in cur else cur
            cur = f"{cur}\n{piece}" if cur else piece
    if cur.strip():
        chunks.append(cur.strip())
    return chunks


def chunk_document(doc: Document, size: int = 700, overlap: int = 120) -> list[Chunk]:
    out: list[Chunk] = []
    for heading, body in _sections(doc.text) or [("", doc.text)]:
        paragraphs = re.split(r"\n\s*\n", body)
        for text in _pack(paragraphs, size, overlap):
            out.append(
                Chunk(
                    chunk_id=f"{doc.doc_id}#{len(out)}",
                    doc_id=doc.doc_id,
                    title=doc.title,
                    text=text,
                    source=doc.source,
                    url=doc.url,
                    section=heading if heading != doc.title else "",
                )
            )
    return out


def embedding_text(chunk: Chunk) -> str:
    """Text used for embedding and keyword indexing: title and section give context."""
    head = " - ".join(p for p in (chunk.title, chunk.section) if p)
    return f"{head}\n{chunk.text}" if head else chunk.text
