"""Recommendation fusion.

    Final Score = w1 * Lyrics Emotion Similarity
                + w2 * Audio Mood Similarity
                + w3 * Semantic Similarity
                + w4 * CLAP Similarity
                + w5 * Genre Compatibility

Three things matter here and each is deliberate:

1. **Weights are configuration, not constants.** They come from
   `config/weights.py` (env-overridable) and can be overridden per request, so
   they can be tuned experimentally and demonstrated live.

2. **Every signal is calibrated across the candidate pool before fusion.**
   A raw cosine between two sparse emotion vectors is often ~0.01 for every
   song, which is how a naive implementation ends up showing "1% match" on
   every row. Each signal is therefore blended with its percentile rank inside
   the catalogue, which preserves ordering while producing a score that
   actually spreads out. The raw value is kept and reported too, so the
   AI-analysis panel can show both.

3. **Missing signals are excluded, not faked.** A song with no lyrics does not
   get a made-up lyrics score: its weight is redistributed over the signals
   that do exist, and the explanation says so.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Sequence

import numpy as np

from ..config import DEFAULT_WEIGHTS, RecommendationWeights
from .clap import caption_for_mood, get_clap_service
from .embeddings import get_embedding_service
from .feature_store import FeatureStore, load_feature_store
from .lexicon import EMOTIONS
from .mood import MoodProfile, target_audio_profile

log = logging.getLogger(__name__)

SIGNALS = ("lyrics", "audio", "semantic", "clap", "genre")
SIGNAL_LABELS = {
    "lyrics": "Lyrics emotion match",
    "audio": "Audio mood match",
    "semantic": "Semantic similarity",
    "clap": "CLAP audio-text match",
    "genre": "Genre compatibility",
}
_WEIGHT_KEY = {
    "lyrics": "lyricsWeight", "audio": "audioWeight", "semantic": "semanticWeight",
    "clap": "clapWeight", "genre": "genreWeight",
}

# Importance the audio-match term gives each perceptual dimension.
_AUDIO_DIM_WEIGHTS = np.array([0.28, 0.24, 0.16, 0.10, 0.10, 0.12], dtype=np.float32)

# Some genres name a *subject*, not a mood. A bhajan is not merely "a calm,
# cheerful song": nobody looking for music to laugh with friends to wants
# Aigiri Nandini however cheerful its tags are, and nobody asking for bhajans
# wants a film song that only happens to sound peaceful. Mood similarity alone
# cannot express that, because the emotion vectors genuinely do overlap - so
# these genres are gated on whether the query actually asked for them.
# "Sufi" is deliberately absent: it spans both devotional qawwali and ordinary
# love songs, so gating it would suppress the wrong half either way.
_CONTEXT_WORDS: dict[str, frozenset[str]] = {
    "devotional": frozenset({"devotional", "bhajan", "aarti", "bhakti", "spiritual"}),
    "patriotic": frozenset({"patriotic", "deshbhakti", "desh"}),
    "sufi": frozenset({"sufi", "qawwali"}),
}
# How hard a context genre is pushed down when the query did not ask for it.
_CONTEXT_PENALTY = {"devotional": 0.25, "patriotic": 0.60, "sufi": 0.55}
# Below this the query is not asking for devotional music at all.
_DEVOTIONAL_WANTED = 0.25
# Above this the query is asking for little else, so secular songs step back.
_DEVOTIONAL_DOMINANT = 0.45
_MOTIVATION_WANTED = 0.35


@dataclass
class ScoredSong:
    song: dict[str, Any]
    score: float
    signals: dict[str, float]
    raw_signals: dict[str, float]
    weights_used: dict[str, float]
    reasons: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)


def _percentile_rank(values: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """Rank each valid entry in 0..1. Invalid entries stay at 0."""
    out = np.zeros_like(values, dtype=np.float32)
    idx = np.flatnonzero(valid)
    if idx.size == 0:
        return out
    sub = values[idx]
    order = sub.argsort()
    ranks = np.empty(sub.size, dtype=np.float32)
    ranks[order] = np.arange(sub.size, dtype=np.float32)
    if sub.size > 1:
        ranks /= (sub.size - 1)
    else:
        ranks[:] = 1.0
    out[idx] = ranks
    return out


def _calibrate(raw: np.ndarray, valid: np.ndarray, absolute_weight: float = 0.35) -> np.ndarray:
    """Blend the absolute value with its percentile rank (see module docstring)."""
    rank = _percentile_rank(raw, valid)
    cal = absolute_weight * np.clip(raw, 0, 1) + (1 - absolute_weight) * rank
    cal[~valid] = 0.0
    return cal.astype(np.float32)


class RecommendationEngine:
    def __init__(self, store: FeatureStore | None = None) -> None:
        self._store = store

    @property
    def store(self) -> FeatureStore:
        if self._store is None:
            self._store = load_feature_store()
        return self._store

    # -- individual signals ------------------------------------------------

    def _lyrics_signal(self, mood: MoodProfile, store: FeatureStore) -> np.ndarray:
        mv = mood.vector()
        n = np.linalg.norm(mv)
        mv = mv / n if n else mv
        cos = store.lyrics_emotions @ mv                       # 0..1 (both non-negative)
        target = np.array([mood.valence, mood.arousal], dtype=np.float32)
        dist = np.linalg.norm(store.lyrics_va - target, axis=1) / np.sqrt(2.0)
        return np.clip(0.6 * cos + 0.4 * (1.0 - dist), 0, 1).astype(np.float32)

    def _audio_signal(self, mood: MoodProfile, store: FeatureStore) -> np.ndarray:
        target = np.array(list(target_audio_profile(mood).values()), dtype=np.float32)
        diff = np.abs(store.audio_perceptual - target)
        weighted = 1.0 - (diff * _AUDIO_DIM_WEIGHTS).sum(axis=1) / _AUDIO_DIM_WEIGHTS.sum()
        va_target = np.array([mood.valence, mood.arousal], dtype=np.float32)
        va_close = 1.0 - np.linalg.norm(store.audio_va - va_target, axis=1) / np.sqrt(2.0)
        return np.clip(0.65 * weighted + 0.35 * va_close, 0, 1).astype(np.float32)

    def _semantic_signal(self, mood: MoodProfile, store: FeatureStore) -> tuple[np.ndarray, np.ndarray]:
        if store.lyrics_embeddings is None:
            n = store.size
            return np.zeros(n, np.float32), np.zeros(n, bool)
        svc = get_embedding_service()
        q = svc.encode(mood.query or mood.label)
        if q.shape[0] != store.lyrics_embeddings.shape[1]:
            log.warning("Semantic dim mismatch (%d vs %d) - re-run generate_embeddings.py",
                        q.shape[0], store.lyrics_embeddings.shape[1])
            n = store.size
            return np.zeros(n, np.float32), np.zeros(n, bool)
        sims = store.lyrics_embeddings @ q
        valid = np.linalg.norm(store.lyrics_embeddings, axis=1) > 1e-6
        return np.clip((sims + 1.0) / 2.0, 0, 1).astype(np.float32), valid

    def _clap_signal(self, mood: MoodProfile, store: FeatureStore) -> tuple[np.ndarray, np.ndarray, str]:
        n = store.size
        if store.clap_embeddings is None:
            return np.zeros(n, np.float32), np.zeros(n, bool), "unavailable"
        clap = get_clap_service()
        caption = caption_for_mood(mood.valence, mood.arousal, mood.emotions)
        target = np.array(list(target_audio_profile(mood).values()), dtype=np.float32)
        try:
            q = clap.embed_mood(caption, target)
        except Exception as exc:  # pragma: no cover
            log.warning("CLAP query embedding failed: %s", exc)
            return np.zeros(n, np.float32), np.zeros(n, bool), "unavailable"
        if q.shape[0] != store.clap_embeddings.shape[1]:
            log.warning("CLAP dim mismatch (%d vs %d) - re-run generate_clap_embeddings.py",
                        q.shape[0], store.clap_embeddings.shape[1])
            return np.zeros(n, np.float32), np.zeros(n, bool), "stale"
        sims = store.clap_embeddings @ q
        return np.clip((sims + 1.0) / 2.0, 0, 1).astype(np.float32), store.has_clap.copy(), caption

    def _genre_signal(self, mood: MoodProfile, store: FeatureStore) -> np.ndarray:
        mv = mood.vector()
        n = np.linalg.norm(mv)
        mv = mv / n if n else mv
        return np.clip(store.catalogue_emotions @ mv, 0, 1).astype(np.float32)

    # -- context gating ----------------------------------------------------

    def _context_masks(self, store: FeatureStore) -> dict[str, np.ndarray]:
        """Which songs belong to a subject genre. Computed once per store."""
        cached = getattr(store, "_context_masks", None)
        if cached is not None:
            return cached
        bags = []
        for song in store.songs:
            bag = {(song.get("genre") or "").strip().lower()}
            bag.update((t or "").strip().lower() for t in (song.get("tags") or []))
            bags.append(bag)
        masks = {
            name: np.array([bool(bag & words) for bag in bags], dtype=bool)
            for name, words in _CONTEXT_WORDS.items()
        }
        try:
            store._context_masks = masks  # type: ignore[attr-defined]
        except Exception:  # pragma: no cover - frozen store
            pass
        return masks

    def _apply_context_gate(
        self,
        final: np.ndarray,
        mood: MoodProfile,
        store: FeatureStore,
        topic_ok: np.ndarray,
    ) -> tuple[np.ndarray, list[str]]:
        """Keep subject genres out of unrelated moods, and vice versa."""
        masks = self._context_masks(store)
        notes: list[str] = []
        want_dev = float(mood.emotions.get("devotional", 0.0))
        want_mot = float(mood.emotions.get("motivation", 0.0))

        dev = masks["devotional"]
        if dev.any() and want_dev < _DEVOTIONAL_WANTED:
            final = np.where(dev & ~topic_ok, final * _CONTEXT_PENALTY["devotional"], final)
            notes.append("devotional songs down-weighted: the query did not ask for them")

        pat = masks["patriotic"]
        if pat.any() and want_mot < _MOTIVATION_WANTED:
            final = np.where(pat & ~topic_ok, final * _CONTEXT_PENALTY["patriotic"], final)
            notes.append("patriotic songs down-weighted: no matching subject in the query")

        if want_dev >= _DEVOTIONAL_DOMINANT:
            keep = dev | topic_ok
            final = np.where(keep, final, final * 0.45)
            notes.append("secular songs down-weighted: the query is devotional")

            # Devotional music is not one tradition. A qawwali is devotional,
            # but it is not a bhajan - so when the query names a tradition
            # ("bhajan", "aarti", "chalisa") and a song belongs to a different
            # one, it steps back. Ask for sufi or qawwali and the subject
            # match flips this round the other way.
            sufi = masks["sufi"]
            if sufi.any():
                final = np.where(sufi & ~topic_ok, final * _CONTEXT_PENALTY["sufi"], final)
                notes.append("sufi/qawwali down-weighted: a different devotional tradition")

        return final.astype(np.float32), notes

    # -- fusion ------------------------------------------------------------

    def score_all(
        self,
        mood: MoodProfile,
        weights: RecommendationWeights | None = None,
    ) -> tuple[np.ndarray, dict[str, np.ndarray], dict[str, np.ndarray], dict[str, Any]]:
        store = self.store
        w = (weights or DEFAULT_WEIGHTS).normalised()
        n = store.size
        if n == 0:
            return np.zeros(0), {}, {}, {"caption": None}

        raw: dict[str, np.ndarray] = {}
        valid: dict[str, np.ndarray] = {}

        raw["lyrics"] = self._lyrics_signal(mood, store)
        valid["lyrics"] = store.has_lyrics.copy()

        raw["audio"] = self._audio_signal(mood, store)
        valid["audio"] = store.has_audio.copy()

        raw["semantic"], valid["semantic"] = self._semantic_signal(mood, store)
        raw["clap"], valid["clap"], caption = self._clap_signal(mood, store)

        raw["genre"] = self._genre_signal(mood, store)
        valid["genre"] = np.ones(n, bool)

        cal = {s: _calibrate(raw[s], valid[s]) for s in SIGNALS}

        wd = w.as_dict()
        weight_vec = {s: float(wd[_WEIGHT_KEY[s]]) for s in SIGNALS}

        # redistribute weight of missing signals, per song
        total_w = np.zeros(n, np.float32)
        acc = np.zeros(n, np.float32)
        for s in SIGNALS:
            mask = valid[s].astype(np.float32)
            total_w += weight_vec[s] * mask
            acc += weight_vec[s] * mask * cal[s]
        total_w[total_w == 0] = 1.0
        final = acc / total_w

        meta = {
            "caption": caption,
            "weights": wd,
            "signalCoverage": {s: int(valid[s].sum()) for s in SIGNALS},
            "embeddingBackend": get_embedding_service().info.backend,
            "clapBackend": get_clap_service().info.backend,
        }
        return final.astype(np.float32), cal, raw, {**meta, "valid": valid}

    # -- public ------------------------------------------------------------

    def recommend(
        self,
        mood: MoodProfile,
        limit: int = 12,
        weights: RecommendationWeights | None = None,
        max_per_artist: int = 2,
        genre_filter: str | None = None,
        exclude_ids: Sequence[str] = (),
        diversity: bool = True,
        language: str | None = None,
        topic: np.ndarray | None = None,
    ) -> tuple[list[ScoredSong], dict[str, Any]]:
        store = self.store
        final, cal, raw, meta = self.score_all(mood, weights)
        if store.size == 0:
            return [], meta
        valid = meta.pop("valid")

        lang_mask = store.language_mask(language)

        # Subject matching ("shivaji", "independence day", "ganpati").
        # When the query names a topic and the library actually has songs about
        # it, those songs are ranked first - still ordered by mood fit among
        # themselves, so "energetic shivaji songs" gives energetic Shivaji songs
        # rather than whatever is loudest in the catalogue.
        topic_used = False
        if topic is not None and topic.size == store.size:
            eligible = (topic > 0) & lang_mask
            n_eligible = int(eligible.sum())
            if n_eligible > 0:
                boost = (0.60 if n_eligible >= 3 else 0.35) * topic * eligible
                # blend into the headroom left below 1.0 so a topic match can
                # rank first without ever reporting an impossible score
                final = np.clip(final + boost * (1.0 - final), 0.0, 1.0)
                topic_used = True

        topic_ok = (
            (topic > 0) if (topic is not None and topic.size == store.size)
            else np.zeros(store.size, bool)
        )
        final, context_notes = self._apply_context_gate(final, mood, store, topic_ok)
        meta["contextNotes"] = context_notes

        order = np.argsort(-final)
        excluded = set(exclude_ids)
        picked: list[ScoredSong] = []
        artist_count: dict[str, int] = {}

        for pass_no in (1, 2):  # second pass relaxes the artist cap if needed
            for i in order:
                if len(picked) >= limit:
                    break
                if not lang_mask[i]:
                    continue
                song = store.songs[i]
                if song["id"] in excluded:
                    continue
                if genre_filter and (song.get("genre") or "").lower() != genre_filter.lower():
                    continue
                lead = (song.get("artist") or "").split(",")[0].strip()
                if diversity and pass_no == 1 and artist_count.get(lead, 0) >= max_per_artist:
                    continue
                excluded.add(song["id"])
                artist_count[lead] = artist_count.get(lead, 0) + 1
                picked.append(self._build(store, i, final, cal, raw, valid, meta["weights"]))
            if len(picked) >= limit:
                break
        meta["topicUsed"] = topic_used
        return picked, meta

    def _build(self, store, i, final, cal, raw, valid, weights) -> ScoredSong:
        signals = {s: float(cal[s][i]) for s in SIGNALS}
        raws = {s: float(raw[s][i]) for s in SIGNALS}
        missing = [SIGNAL_LABELS[s] for s in SIGNALS if not valid[s][i]]
        return ScoredSong(
            song=store.songs[i],
            score=float(final[i]),
            signals=signals,
            raw_signals=raws,
            weights_used=weights,
            reasons=self._reasons(store.songs[i], signals, valid, i),
            missing=missing,
        )

    @staticmethod
    def _reasons(song, signals, valid, i) -> list[str]:
        out: list[str] = []
        if valid["lyrics"][i] and signals["lyrics"] > 0.7:
            out.append("Strong lyrical match")
        elif valid["lyrics"][i] and signals["lyrics"] > 0.5:
            out.append("Lyrics lean the same way")
        if valid["audio"][i] and signals["audio"] > 0.7:
            out.append("Audio profile fits your energy")
        elif valid["audio"][i] and signals["audio"] > 0.5:
            out.append("Comparable audio mood")
        if valid["semantic"][i] and signals["semantic"] > 0.7:
            out.append("High semantic similarity")
        if valid["clap"][i] and signals["clap"] > 0.7:
            out.append("Sound matches your description")
        if signals["genre"] > 0.7:
            out.append(f"{song.get('genre') or 'Genre'} suits this mood")
        if not out:
            out.append("Balanced overall match")
        return out[:4]


_engine: RecommendationEngine | None = None


def get_engine() -> RecommendationEngine:
    global _engine
    if _engine is None:
        _engine = RecommendationEngine()
    return _engine


def reset_engine() -> None:
    global _engine
    _engine = None
