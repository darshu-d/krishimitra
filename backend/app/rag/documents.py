"""Loading advisory documents (Markdown with front matter, plain text or PDF)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Document:
    doc_id: str
    title: str
    text: str
    source: str = ""  # publisher, e.g. "TNAU Agritech Portal"
    url: str = ""
    meta: dict[str, str] = field(default_factory=dict)


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    text: str
    source: str = ""
    url: str = ""
    section: str = ""

    def citation(self) -> dict[str, str]:
        return {
            "doc_id": self.doc_id,
            "title": self.title,
            "section": self.section,
            "source": self.source,
            "url": self.url,
        }


_FRONT_MATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)


def parse_markdown(path: Path) -> Document:
    raw = path.read_text(encoding="utf-8")
    meta: dict[str, str] = {}
    m = _FRONT_MATTER.match(raw)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"')
        raw = raw[m.end() :]
    title = meta.pop("title", "") or _first_heading(raw) or path.stem
    return Document(
        doc_id=meta.pop("id", path.stem),
        title=title,
        text=raw.strip(),
        source=meta.pop("source", ""),
        url=meta.pop("url", ""),
        meta=meta,
    )


def parse_pdf(path: Path) -> Document:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = [p.extract_text() or "" for p in reader.pages]
    text = "\n\n".join(pages)
    title = (reader.metadata.title if reader.metadata else None) or path.stem.replace("_", " ")
    return Document(doc_id=path.stem, title=title, text=text, source="PDF", url=path.name)


def load_documents(directory: Path) -> list[Document]:
    docs: list[Document] = []
    for path in sorted(directory.rglob("*")):
        if path.suffix.lower() in {".md", ".markdown", ".txt"}:
            docs.append(parse_markdown(path))
        elif path.suffix.lower() == ".pdf":
            docs.append(parse_pdf(path))
    return docs


def _first_heading(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("#"):
            return line.lstrip("#").strip()
    return ""
