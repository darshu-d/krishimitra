from app.rag.bm25 import BM25
from app.rag.chunking import chunk_document, embedding_text
from app.rag.documents import Document
from app.rag.embeddings import HashEmbedder


def test_chunks_keep_sections_and_respect_size():
    text = "# Title\n\n## Symptoms\n" + ("Spots on leaves. " * 80) + "\n\n## Management\nSpray it."
    doc = Document(doc_id="d", title="Title", text=text)
    chunks = chunk_document(doc, size=300, overlap=50)
    assert len(chunks) > 2
    assert all(len(c.text) <= 360 for c in chunks)
    assert chunks[-1].section == "Management"
    assert embedding_text(chunks[-1]).startswith("Title - Management")


def test_hash_embedder_is_normalised_and_deterministic():
    e = HashEmbedder(dim=64)
    a, b = e.embed(["paddy blast", "paddy blast"])
    assert abs(float(a @ a) - 1) < 1e-5
    assert (a == b).all()


def test_bm25_ranks_matching_doc_first():
    bm = BM25(["tomato early blight mancozeb", "paddy blast tricyclazole", "drip irrigation"])
    scores = bm.scores("blast in paddy")
    assert scores.index(max(scores)) == 1


def test_hybrid_retrieval_finds_advisory(retriever):
    hits = retriever.search("spindle shaped spots on rice leaves, what to spray", k=4)
    assert hits[0].chunk.doc_id == "paddy-blast"
    assert hits[0].keyword_rank is not None and hits[0].vector_rank is not None


def test_tamil_and_hindi_queries_reach_english_advisories(retriever):
    assert retriever.search("மக்காச்சோளத்தில் படைப்புழு")[0].chunk.doc_id == "maize-fall-armyworm"
    assert retriever.search("गेहूं में पीला रतुआ")[0].chunk.doc_id == "wheat-yellow-rust"


def test_out_of_scope_returns_nothing(retriever):
    assert retriever.search("what is the stock price of reliance") == []
    assert retriever.search("how to treat foot and mouth disease in cows") == []
