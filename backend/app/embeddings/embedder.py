"""Pluggable text-similarity backends.

Both expose `similarity(a, b) -> ndarray[len(a), len(b)]` of cosine scores.
MiniLM is used when available; TF-IDF is a dependency-light fallback.
`lo`/`hi` define the raw-cosine range mapped to 0-100% in the UI, because
the two backends produce very different cosine scales.
"""
import logging
from functools import lru_cache
from typing import Protocol

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

log = logging.getLogger(__name__)


class Embedder(Protocol):
    name: str
    lo: float
    hi: float

    def similarity(self, a: list[str], b: list[str]) -> np.ndarray: ...


class TfidfEmbedder:
    name = "tfidf"
    lo, hi = 0.02, 0.25

    def similarity(self, a: list[str], b: list[str]) -> np.ndarray:
        if not a or not b:
            return np.zeros((len(a), len(b)))
        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True,
                              token_pattern=r"(?u)\b[\w+#.]{2,}\b")
        try:
            m = vec.fit_transform(a + b)
        except ValueError:  # empty vocabulary
            return np.zeros((len(a), len(b)))
        return (m[: len(a)] @ m[len(a):].T).toarray()


class MiniLMEmbedder:
    name = "minilm"
    lo, hi = 0.20, 0.70

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer  # heavy import, kept lazy

        self._model = SentenceTransformer(model_name)

    def similarity(self, a: list[str], b: list[str]) -> np.ndarray:
        if not a or not b:
            return np.zeros((len(a), len(b)))
        ea = self._model.encode(a, normalize_embeddings=True, show_progress_bar=False)
        eb = self._model.encode(b, normalize_embeddings=True, show_progress_bar=False)
        return np.clip(ea @ eb.T, -1.0, 1.0)


@lru_cache(maxsize=4)
def get_embedder(backend: str = "auto", model_name: str = "sentence-transformers/all-MiniLM-L6-v2") -> Embedder:
    if backend in ("auto", "minilm"):
        try:
            emb = MiniLMEmbedder(model_name)
            log.info("embedding backend: minilm")
            return emb
        except Exception as exc:  # not installed, offline, etc.
            if backend == "minilm":
                raise
            log.warning("MiniLM unavailable (%s); falling back to TF-IDF", exc)
    return TfidfEmbedder()


def to_percent(sim: float, embedder: Embedder) -> float:
    """Map a raw cosine score to a 0-100 display scale for this backend."""
    return float(np.clip((sim - embedder.lo) / (embedder.hi - embedder.lo), 0.0, 1.0) * 100)
