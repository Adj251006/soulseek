"""Semantic embedding service.

Two interchangeable backends behind one interface:

  * ``SentenceTransformerBackend`` - a real multilingual sentence-transformer
    (default: paraphrase-multilingual-MiniLM-L12-v2, which handles Hindi in both
    Devanagari and romanised form). Used when SOULSEEK_USE_REAL_MODELS=1.

  * ``HashingBackend`` - a deterministic character n-gram + word n-gram hashing
    vectoriser with signed hashing and sub-linear term frequency. This is a real
    (if shallow) lexical vector space, NOT a stub that returns constants: two
    texts that share vocabulary or morphology get a genuinely higher cosine
    similarity. It is honestly reported as ``lexical-hashing`` in the API so the
    UI never claims transformer quality it isn't delivering.

Both return L2-normalised float32 vectors, so cosine similarity is a dot product.
"""
from __future__ import annotations

import hashlib
import logging
import re
import threading
from dataclasses import dataclass
from typing import Iterable, Sequence

import numpy as np

from ..config import settings

log = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[\wऀ-ॿ']+", re.UNICODE)


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall((text or "").lower())


# ---------------------------------------------------------------------------


class HashingBackend:
    """Deterministic lexical embedding: signed hashing of word and char n-grams."""

    name = "lexical-hashing"
    is_real_model = False

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    @staticmethod
    def _h(token: str) -> int:
        return int.from_bytes(hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest(), "big")

    def _features(self, text: str) -> Iterable[tuple[str, float]]:
        words = tokenize(text)
        for w in words:
            yield f"w:{w}", 1.0
        for a, b in zip(words, words[1:]):
            yield f"b:{a}_{b}", 0.7
        compact = " ".join(words)
        for n in (3, 4, 5):
            weight = 0.5 if n == 3 else 0.6
            for i in range(len(compact) - n + 1):
                gram = compact[i:i + n]
                if gram.strip():
                    yield f"c{n}:{gram}", weight

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            counts: dict[int, float] = {}
            for feat, weight in self._features(text or ""):
                hv = self._h(feat)
                idx = hv % self.dim
                sign = 1.0 if (hv >> 61) & 1 else -1.0
                counts[idx] = counts.get(idx, 0.0) + sign * weight
            for idx, val in counts.items():
                # sub-linear scaling keeps very repetitive lyrics from dominating
                out[row, idx] = np.sign(val) * np.log1p(abs(val))
        return _l2(out)


class SentenceTransformerBackend:
    """Real multilingual sentence-transformer."""

    is_real_model = True

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer  # noqa: WPS433

        self.name = model_name
        self._model = SentenceTransformer(model_name)
        self.dim = int(self._model.get_sentence_embedding_dimension())

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        vecs = self._model.encode(
            list(texts), batch_size=16, convert_to_numpy=True,
            normalize_embeddings=True, show_progress_bar=False,
        )
        return np.asarray(vecs, dtype=np.float32)


# ---------------------------------------------------------------------------


def _l2(mat: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (mat / norms).astype(np.float32)


@dataclass(frozen=True)
class EmbeddingInfo:
    backend: str
    dimension: int
    is_real_model: bool


class EmbeddingService:
    """Lazily-loaded singleton wrapper with automatic fallback."""

    _instance: "EmbeddingService | None" = None
    _lock = threading.Lock()

    def __init__(self, force_fallback: bool = False) -> None:
        self._backend = None
        self._force_fallback = force_fallback

    @classmethod
    def instance(cls) -> "EmbeddingService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    @property
    def backend(self):
        if self._backend is None:
            with self._lock:
                if self._backend is None:
                    self._backend = self._build()
        return self._backend

    def _build(self):
        if settings.use_real_models and not self._force_fallback:
            try:
                backend = SentenceTransformerBackend(settings.embedding_model)
                log.info("Embeddings: using %s (dim=%d)", backend.name, backend.dim)
                return backend
            except Exception as exc:  # pragma: no cover - depends on local install
                log.warning("Embeddings: falling back to lexical hashing (%s)", exc)
        return HashingBackend()

    # -- public API --------------------------------------------------------
    def encode(self, texts: str | Sequence[str]) -> np.ndarray:
        single = isinstance(texts, str)
        batch = [texts] if single else list(texts)
        if not batch:
            return np.zeros((0, self.backend.dim), dtype=np.float32)
        vecs = self.backend.encode(batch)
        return vecs[0] if single else vecs

    def similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        return float(np.clip(np.dot(a, b), -1.0, 1.0))

    @property
    def info(self) -> EmbeddingInfo:
        return EmbeddingInfo(self.backend.name, self.backend.dim, self.backend.is_real_model)


def get_embedding_service() -> EmbeddingService:
    return EmbeddingService.instance()
