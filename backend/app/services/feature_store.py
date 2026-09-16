"""In-memory feature store.

Loaded ONCE at server start from SQLite and held as numpy matrices, so scoring
a query against the whole catalogue is a handful of mat-vec products - no model
inference, no per-song Python loops, no network.
"""
from __future__ import annotations

import json
import logging
import threading
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from ..database import connect
from .lexicon import EMOTIONS, GENRE_EMOTIONS, TAG_EMOTIONS

log = logging.getLogger(__name__)


def _blob_to_vec(blob: bytes | None, dim: int | None) -> np.ndarray | None:
    if not blob or not dim:
        return None
    arr = np.frombuffer(blob, dtype=np.float32)
    return arr if arr.size == dim else None


def vec_to_blob(vec: np.ndarray) -> bytes:
    return np.asarray(vec, dtype=np.float32).tobytes()


def _emotion_vec(mapping: dict[str, float]) -> np.ndarray:
    v = np.array([mapping.get(e, 0.0) for e in EMOTIONS], dtype=np.float32)
    n = np.linalg.norm(v)
    return v / n if n else v


def catalogue_emotion_vector(genre: str | None, tags: list[str]) -> np.ndarray:
    """Genre + tag emotion profile (feeds only the genre-compatibility term)."""
    agg = {e: 0.0 for e in EMOTIONS}
    for emo, w in GENRE_EMOTIONS.get(genre or "", {}).items():
        agg[emo] += w
    for tag in tags or []:
        for emo, w in TAG_EMOTIONS.get(tag, {}).items():
            agg[emo] += 0.7 * w
    return _emotion_vec(agg)


@dataclass
class FeatureStore:
    ids: list[str] = field(default_factory=list)
    index: dict[str, int] = field(default_factory=dict)
    songs: list[dict[str, Any]] = field(default_factory=list)

    lyrics_emotions: np.ndarray = field(default_factory=lambda: np.zeros((0, len(EMOTIONS)), np.float32))
    lyrics_va: np.ndarray = field(default_factory=lambda: np.zeros((0, 2), np.float32))
    has_lyrics: np.ndarray = field(default_factory=lambda: np.zeros((0,), bool))

    lyrics_embeddings: np.ndarray | None = None
    lyrics_embedding_dim: int = 0

    audio_perceptual: np.ndarray = field(default_factory=lambda: np.zeros((0, 6), np.float32))
    audio_va: np.ndarray = field(default_factory=lambda: np.zeros((0, 2), np.float32))
    has_audio: np.ndarray = field(default_factory=lambda: np.zeros((0,), bool))

    clap_embeddings: np.ndarray | None = None
    clap_dim: int = 0
    has_clap: np.ndarray = field(default_factory=lambda: np.zeros((0,), bool))

    catalogue_emotions: np.ndarray = field(default_factory=lambda: np.zeros((0, len(EMOTIONS)), np.float32))
    languages: np.ndarray = field(default_factory=lambda: np.zeros((0,), dtype=object))

    stats: dict[str, Any] = field(default_factory=dict)

    def language_mask(self, language: str | None) -> np.ndarray:
        """Boolean mask selecting one language ('hi', 'mr') or everything."""
        if not language or language == "all":
            return np.ones(self.size, bool)
        return np.asarray([lang == language for lang in self.languages], dtype=bool)

    @property
    def size(self) -> int:
        return len(self.ids)


_store: FeatureStore | None = None
_lock = threading.Lock()

_SONG_SQL = """
SELECT s.*,
       af.bpm, af.energy, af.valence AS a_valence, af.danceability, af.acousticness,
       af.brightness, af.arousal AS a_arousal, af.analysis_source AS audio_source,
       lf.valence AS l_valence, lf.arousal AS l_arousal, lf.primary_emotion,
       lf.secondary_emotions, lf.excerpt, lf.word_count,
       lf.happy, lf.sad, lf.angry, lf.romantic, lf.calm, lf.lonely,
       lf.motivation, lf.nostalgic, lf.devotional,
       lf.analysis_source AS lyrics_source,
       e.lyrics_embedding, e.lyrics_dim, e.lyrics_model,
       e.clap_embedding, e.clap_dim, e.clap_model
FROM songs s
LEFT JOIN audio_features  af ON af.song_id = s.id
LEFT JOIN lyrics_features lf ON lf.song_id = s.id
LEFT JOIN embeddings      e  ON e.song_id  = s.id
ORDER BY s.title COLLATE NOCASE
"""


def _norm_bpm(bpm: float | None) -> float:
    if not bpm:
        return 0.4
    return float(np.clip((bpm - 60) / 120.0, 0.0, 1.0))


def load_feature_store(force: bool = False) -> FeatureStore:
    global _store
    if _store is not None and not force:
        return _store
    with _lock:
        if _store is not None and not force:
            return _store
        _store = _load()
        return _store


def invalidate() -> None:
    global _store
    with _lock:
        _store = None


def _load() -> FeatureStore:
    store = FeatureStore()
    conn = connect()
    try:
        rows = conn.execute(_SONG_SQL).fetchall()
    finally:
        conn.close()

    n = len(rows)
    store.lyrics_emotions = np.zeros((n, len(EMOTIONS)), np.float32)
    store.lyrics_va = np.zeros((n, 2), np.float32)
    store.has_lyrics = np.zeros(n, bool)
    store.audio_perceptual = np.zeros((n, 6), np.float32)
    store.audio_va = np.zeros((n, 2), np.float32)
    store.has_audio = np.zeros(n, bool)
    store.has_clap = np.zeros(n, bool)
    store.catalogue_emotions = np.zeros((n, len(EMOTIONS)), np.float32)
    store.languages = np.empty(n, dtype=object)

    lyr_vecs: list[np.ndarray | None] = []
    clap_vecs: list[np.ndarray | None] = []

    for i, row in enumerate(rows):
        r = dict(row)
        tags = json.loads(r.get("tags") or "[]")
        r["tags"] = tags
        r["secondary_emotions"] = json.loads(r.get("secondary_emotions") or "[]")
        store.ids.append(r["id"])
        store.index[r["id"]] = i
        store.songs.append(r)

        if r.get("word_count"):
            store.has_lyrics[i] = True
            vec = np.array([float(r.get(e) or 0.0) for e in EMOTIONS], dtype=np.float32)
            norm = np.linalg.norm(vec)
            store.lyrics_emotions[i] = vec / norm if norm else vec
            store.lyrics_va[i] = [r.get("l_valence") or 0.5, r.get("l_arousal") or 0.5]

        if r.get("energy") is not None:
            store.has_audio[i] = True
            store.audio_perceptual[i] = [
                r.get("energy") or 0.0, r.get("a_valence") or 0.5,
                r.get("danceability") or 0.0, r.get("acousticness") or 0.5,
                r.get("brightness") or 0.5, _norm_bpm(r.get("bpm")),
            ]
            store.audio_va[i] = [r.get("a_valence") or 0.5, r.get("a_arousal") or 0.5]

        store.catalogue_emotions[i] = catalogue_emotion_vector(r.get("genre"), tags)
        store.languages[i] = r.get("language") or "hi"
        lyr_vecs.append(_blob_to_vec(r.pop("lyrics_embedding", None), r.get("lyrics_dim")))
        cv = _blob_to_vec(r.pop("clap_embedding", None), r.get("clap_dim"))
        clap_vecs.append(cv)
        store.has_clap[i] = cv is not None

    dims = {v.size for v in lyr_vecs if v is not None}
    if len(dims) == 1:
        d = dims.pop()
        store.lyrics_embedding_dim = d
        store.lyrics_embeddings = np.vstack(
            [v if v is not None else np.zeros(d, np.float32) for v in lyr_vecs])
    cdims = {v.size for v in clap_vecs if v is not None}
    if len(cdims) == 1:
        d = cdims.pop()
        store.clap_dim = d
        store.clap_embeddings = np.vstack(
            [v if v is not None else np.zeros(d, np.float32) for v in clap_vecs])

    from collections import Counter
    store.stats = {
        "songs": n,
        "byLanguage": dict(Counter(store.languages.tolist())),
        "withLyrics": int(store.has_lyrics.sum()),
        "withAudio": int(store.has_audio.sum()),
        "withLyricsEmbeddings": int(sum(v is not None for v in lyr_vecs)),
        "withClapEmbeddings": int(store.has_clap.sum()),
        "lyricsEmbeddingDim": store.lyrics_embedding_dim,
        "clapDim": store.clap_dim,
    }
    log.info("Feature store loaded: %s", store.stats)
    return store
