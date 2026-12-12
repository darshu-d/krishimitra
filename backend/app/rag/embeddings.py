"""Embedding backends.

* ``HashEmbedder`` needs no downloads: it hashes word unigrams/bigrams and
  character trigrams into a fixed-size vector (the "hashing trick"). It is
  deterministic and fast, so tests, CI and the offline demo use it. It captures
  lexical overlap, not meaning.
* ``FastEmbedEmbedder`` runs a multilingual sentence-transformer through ONNX
  (``pip install .[embeddings]``). Use it in production: it maps Tamil, Hindi
  and English text into one space, so a Tamil question can match an English
  advisory.
"""

from __future__ import annotations

import hashlib
import re
from typing import Protocol

import numpy as np

_TOKEN = re.compile(r"[\w஀-௿ऀ-ॿ]+", re.UNICODE)


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in _TOKEN.findall(text)]


class Embedder(Protocol):
    dim: int

    def embed(self, texts: list[str]) -> np.ndarray: ...


class HashEmbedder:
    def __init__(self, dim: int = 512) -> None:
        self.dim = dim

    def _bucket(self, feature: str) -> tuple[int, float]:
        h = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        n = int.from_bytes(h, "little")
        return n % self.dim, 1.0 if (n >> 63) & 1 else -1.0

    def embed(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for i, text in enumerate(texts):
            toks = tokenize(text)
            feats = toks + [f"{a} {b}" for a, b in zip(toks, toks[1:], strict=False)]
            for tok in toks:
                padded = f" {tok} "
                feats += [padded[j : j + 3] for j in range(len(padded) - 2)]
            for f in feats:
                idx, sign = self._bucket(f)
                out[i, idx] += sign
            norm = np.linalg.norm(out[i])
            if norm:
                out[i] /= norm
        return out


class FastEmbedEmbedder:
    def __init__(self, model_name: str) -> None:
        from fastembed import TextEmbedding  # optional dependency

        self._model = TextEmbedding(model_name=model_name)
        self.dim = len(next(iter(self._model.embed(["probe"]))))

    def embed(self, texts: list[str]) -> np.ndarray:
        vecs = np.array(list(self._model.embed(texts)), dtype=np.float32)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        norms[norms == 0] = 1
        return vecs / norms


def make_embedder(kind: str, model_name: str = "") -> Embedder:
    if kind == "fastembed":
        return FastEmbedEmbedder(model_name)
    return HashEmbedder()
