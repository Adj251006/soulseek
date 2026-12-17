"""Mood understanding: free-text -> emotion profile + valence/arousal target.

Pipeline
    text
      -> lexical pass   (multilingual lexicon, negation + intensifier aware)
      -> semantic pass  (cosine vs. per-emotion anchor sentences)
      -> transformer pass (optional, when real models are enabled)
      -> blended emotion distribution
      -> valence / arousal via Russell circumplex anchors
      -> target audio profile (what a matching song should sound like)
"""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass, field, asdict
from difflib import get_close_matches
from functools import lru_cache
from typing import Any

import numpy as np

from ..config import settings
from .embeddings import get_embedding_service, tokenize
from .lexicon import (
    EMOTIONS, EMOTION_VA, INTENSIFIERS, LANGUAGE_HINTS, MOOD_LEXICON,
    NEGATIONS, QUADRANTS,
)

log = logging.getLogger(__name__)

# Natural-language anchors used for the zero-shot semantic pass.
EMOTION_ANCHORS: dict[str, list[str]] = {
    "happy": ["a cheerful upbeat joyful song that makes you smile",
              "feeling happy and full of positive energy", "khushi se bhara hua gaana"],
    "sad": ["a heartbreaking sad song about loss and tears",
            "feeling low, down and emotional", "udaas dil tuta hua gham bhara gaana"],
    "angry": ["an angry intense aggressive song full of rage",
              "feeling furious and frustrated", "gusse se bhara hua tez gaana"],
    "romantic": ["a beautiful romantic love song for someone special",
                 "feeling in love and affectionate", "pyaar mohabbat ishq ka gaana"],
    "calm": ["a calm peaceful soothing song to relax and unwind",
             "feeling stressed and wanting something quiet and gentle",
             "sukoon dene wala shaant dheema gaana"],
    "lonely": ["a lonely song about being alone and missing someone",
               "feeling isolated and empty", "tanhai akelapan ka gaana"],
    "motivation": ["a powerful motivating song for a workout that pumps you up",
                   "feeling determined, confident and ready to win",
                   "josh aur junoon se bhara hua gaana"],
    "nostalgic": ["a nostalgic old classic song full of memories from the past",
                  "remembering childhood and golden days", "purani yaadein bachpan ka gaana"],
    "devotional": ["a devotional spiritual bhajan praising god",
                   "feeling peaceful and spiritually connected", "bhakti bhajan aarti ka gaana"],
}


@dataclass
class MoodProfile:
    query: str
    emotions: dict[str, float]
    valence: float
    arousal: float
    label: str
    quadrant: str
    primary_emotion: str
    secondary_emotions: list[str]
    confidence: float
    matched_terms: list[str] = field(default_factory=list)
    signals: dict[str, Any] = field(default_factory=dict)

    def vector(self) -> np.ndarray:
        return np.array([self.emotions.get(e, 0.0) for e in EMOTIONS], dtype=np.float32)

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["emotions"] = {k: round(v, 4) for k, v in self.emotions.items()}
        d["valence"] = round(self.valence, 4)
        d["arousal"] = round(self.arousal, 4)
        d["confidence"] = round(self.confidence, 4)
        d["targetAudio"] = {k: round(v, 4) for k, v in target_audio_profile(self).items()}
        return d


# ---------------------------------------------------------------------------
# lexical pass
# ---------------------------------------------------------------------------

_MULTIWORD = sorted([t for t in MOOD_LEXICON if " " in t], key=len, reverse=True)
_SINGLE = [t for t in MOOD_LEXICON if " " not in t]

# Suffixes that change the surface form but not the emotion:
# motivational -> motivation, calming -> calm, energetic -> energy, ...
_SUFFIXES = ("ness", "ally", "ing", "ies", "ful", "est", "ers", "al", "ly",
             "ed", "es", "er", "s", "y")


@lru_cache(maxsize=4096)
def resolve_term(word: str) -> str | None:
    """Map a surface word onto a lexicon entry, tolerating inflections.

    Fixes the class of bug where `motivational`, `patriotic` or `calming` were
    silently ignored because only the exact stems were in the lexicon.
    """
    if word in MOOD_LEXICON:
        return word
    # strip a suffix and retry
    for suf in _SUFFIXES:
        if len(word) > len(suf) + 2 and word.endswith(suf):
            stem = word[: -len(suf)]
            if stem in MOOD_LEXICON:
                return stem
            if stem + "e" in MOOD_LEXICON:
                return stem + "e"
    # Typo tolerance. Prefix matching was not enough: "patroitic" shares only
    # "patr" with "patriotic" and was silently dropped. Edit-distance similarity
    # catches transpositions, which are the commonest typing mistake.
    if len(word) >= 5:
        candidates = get_close_matches(word, _SINGLE, n=1, cutoff=0.82)
        if candidates:
            return candidates[0]
    return None


def lexical_emotions(text: str) -> tuple[dict[str, float], list[str]]:
    lowered = (text or "").lower()
    # strip language names - "marathi songs" is a library choice, not a mood
    for hint in LANGUAGE_HINTS:
        lowered = lowered.replace(hint, " ")
    scores = {e: 0.0 for e in EMOTIONS}
    matched: list[str] = []

    # multi-word phrases first
    for phrase in _MULTIWORD:
        if phrase in lowered:
            matched.append(phrase)
            for emo, w in MOOD_LEXICON[phrase].items():
                if emo in scores:
                    scores[emo] += w
            lowered = lowered.replace(phrase, " ")

    words = tokenize(lowered)
    for i, word in enumerate(words):
        resolved = resolve_term(word)
        if resolved is None:
            continue
        entry = MOOD_LEXICON[resolved]
        window = words[max(0, i - 2):i]
        multiplier = 1.0
        for prev in window:
            multiplier *= INTENSIFIERS.get(prev, 1.0)
        negated = any(prev in NEGATIONS for prev in window)
        matched.append(word)
        for emo, w in entry.items():
            if emo in scores:
                scores[emo] += (-0.6 if negated else 1.0) * w * multiplier

    for emo in scores:
        scores[emo] = max(0.0, scores[emo])
    return scores, matched


# ---------------------------------------------------------------------------
# semantic pass
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _anchor_matrix() -> tuple[np.ndarray, tuple[str, ...]]:
    svc = get_embedding_service()
    labels: list[str] = []
    texts: list[str] = []
    for emo, sentences in EMOTION_ANCHORS.items():
        for s in sentences:
            labels.append(emo)
            texts.append(s)
    return svc.encode(texts), tuple(labels)


def semantic_emotions(text: str) -> dict[str, float]:
    svc = get_embedding_service()
    mat, labels = _anchor_matrix()
    q = svc.encode(text)
    sims = mat @ q
    scores = {e: 0.0 for e in EMOTIONS}
    for label, sim in zip(labels, sims):
        scores[label] = max(scores[label], float(sim))
    # shift into 0..1 and sharpen
    vals = np.array([scores[e] for e in EMOTIONS], dtype=np.float32)
    vals = np.clip(vals, 0.0, None)
    if vals.max() > 0:
        vals = vals / vals.max()
        vals = vals ** 2
    return {e: float(v) for e, v in zip(EMOTIONS, vals)}


# ---------------------------------------------------------------------------
# optional transformer pass
# ---------------------------------------------------------------------------

# j-hartmann/emotion-english-distilroberta-base label -> our taxonomy
_HF_EMOTION_MAP = {
    "joy": {"happy": 1.0},
    "sadness": {"sad": 1.0, "lonely": 0.4},
    "anger": {"angry": 1.0},
    "fear": {"sad": 0.5, "angry": 0.3},
    "surprise": {"happy": 0.4, "motivation": 0.3},
    "love": {"romantic": 1.0},
    "neutral": {"calm": 0.6},
    "disgust": {"angry": 0.7},
}

_classifier = None
_classifier_failed = False


def _get_classifier():
    global _classifier, _classifier_failed
    if _classifier is not None or _classifier_failed:
        return _classifier
    if not settings.use_real_models:
        return None
    try:
        from transformers import pipeline  # noqa: WPS433

        _classifier = pipeline(
            "text-classification", model=settings.emotion_model,
            top_k=None, truncation=True, max_length=512,
        )
        log.info("Emotion classifier loaded: %s", settings.emotion_model)
    except Exception as exc:  # pragma: no cover
        log.warning("Emotion classifier unavailable (%s) - using lexicon+semantic only", exc)
        _classifier_failed = True
    return _classifier


def transformer_emotions(text: str) -> dict[str, float] | None:
    clf = _get_classifier()
    if clf is None or not text.strip():
        return None
    try:
        raw = clf(text[:2000])[0]
    except Exception as exc:  # pragma: no cover
        log.warning("Emotion classifier failed: %s", exc)
        return None
    scores = {e: 0.0 for e in EMOTIONS}
    for item in raw:
        mapping = _HF_EMOTION_MAP.get(item["label"].lower())
        if not mapping:
            continue
        for emo, w in mapping.items():
            scores[emo] += float(item["score"]) * w
    return scores


# ---------------------------------------------------------------------------
# fusion
# ---------------------------------------------------------------------------

def _normalise(scores: dict[str, float]) -> dict[str, float]:
    total = sum(scores.values())
    if total <= 0:
        return {e: 1.0 / len(EMOTIONS) for e in EMOTIONS}
    return {e: v / total for e, v in scores.items()}


def _quadrant(valence: float, arousal: float) -> str:
    v = 1 if valence >= 0.5 else 0
    a = 1 if arousal >= 0.5 else 0
    for name, qv, qa in QUADRANTS:
        if qv == v and qa == a:
            return name
    return "Balanced"


_LABELS = {
    "happy": "Happy", "sad": "Sad", "angry": "Intense", "romantic": "Romantic",
    "calm": "Calm", "lonely": "Lonely", "motivation": "Energetic",
    "nostalgic": "Nostalgic", "devotional": "Devotional",
}


def _label(sorted_emotions: list[tuple[str, float]]) -> str:
    top = [e for e, v in sorted_emotions[:2] if v > 0.12]
    if not top:
        return "Balanced"
    if len(top) == 1:
        return _LABELS[top[0]]
    strong, second = sorted_emotions[0], sorted_emotions[1]
    joiner = " + " if second[1] > strong[1] * 0.6 else " + slightly "
    return f"{_LABELS[strong[0]]}{joiner}{_LABELS[second[0]]}"


class MoodAnalyzer:
    """Converts a free-text mood description into a MoodProfile."""

    LEXICAL_W = 0.45
    SEMANTIC_W = 0.30
    TRANSFORMER_W = 0.25

    def analyze(self, query: str) -> MoodProfile:
        query = (query or "").strip()
        lex, matched = lexical_emotions(query)
        sem = semantic_emotions(query) if query else {e: 0.0 for e in EMOTIONS}
        trf = transformer_emotions(query) if query else None

        lex_n, sem_n = _normalise(lex), _normalise(sem)
        if trf is not None:
            trf_n = _normalise(trf)
            lw, sw, tw = self.LEXICAL_W, self.SEMANTIC_W, self.TRANSFORMER_W
        else:
            trf_n = {e: 0.0 for e in EMOTIONS}
            total = self.LEXICAL_W + self.SEMANTIC_W
            lw, sw, tw = self.LEXICAL_W / total, self.SEMANTIC_W / total, 0.0

        # when the lexicon found nothing at all, lean on the semantic pass
        if not matched:
            lw, sw = lw * 0.3, sw + lw * 0.7

        fused = {
            e: lw * lex_n[e] + sw * sem_n[e] + tw * trf_n[e]
            for e in EMOTIONS
        }
        fused = _normalise(fused)

        valence = sum(fused[e] * EMOTION_VA[e][0] for e in EMOTIONS)
        arousal = sum(fused[e] * EMOTION_VA[e][1] for e in EMOTIONS)

        # explicit energy cues nudge arousal directly
        low = query.lower()
        if any(w in low for w in ("workout", "gym", "party", "dance", "pump", "energetic", "loud")):
            arousal = min(1.0, arousal + 0.18)
        if any(w in low for w in ("sleep", "peaceful", "calm", "slow", "quiet", "relax", "sukoon")):
            arousal = max(0.0, arousal - 0.15)
        if "slowly make me feel better" in low or "cheer me up" in low or "feel better" in low:
            valence = min(1.0, valence + 0.12)

        ordered = sorted(fused.items(), key=lambda kv: kv[1], reverse=True)
        top_share = ordered[0][1]
        entropy = -sum(v * math.log(v + 1e-9) for v in fused.values()) / math.log(len(EMOTIONS))
        confidence = float(np.clip(
            0.25 + 0.9 * (top_share - 1.0 / len(EMOTIONS)) + 0.35 * (1 - entropy), 0.1, 0.97))
        if not query:
            confidence = 0.1

        return MoodProfile(
            query=query,
            emotions=fused,
            valence=float(np.clip(valence, 0, 1)),
            arousal=float(np.clip(arousal, 0, 1)),
            label=_label(ordered),
            quadrant=_quadrant(valence, arousal),
            primary_emotion=ordered[0][0],
            secondary_emotions=[e for e, v in ordered[1:4] if v > 0.08],
            confidence=confidence,
            matched_terms=sorted(set(matched))[:12],
            signals={
                "lexical": {e: round(v, 4) for e, v in lex_n.items()},
                "semantic": {e: round(v, 4) for e, v in sem_n.items()},
                "transformer": ({e: round(v, 4) for e, v in trf_n.items()} if trf is not None else None),
                "embeddingBackend": get_embedding_service().info.backend,
            },
        )


def profile_from_emotions(
    emotions: dict[str, float],
    *,
    query: str = "",
    matched_terms: list[str] | None = None,
    signals: dict[str, Any] | None = None,
    confidence: float | None = None,
) -> MoodProfile:
    """Build a MoodProfile from a distribution that did not come from text.

    The camera path (services/face_emotion.py) produces an emotion
    distribution directly, so it has no lexical, semantic or transformer pass
    to fuse - but it must still land in exactly the shape the recommendation
    engine consumes, or the two input routes would drift apart.
    """
    fused = _normalise({e: max(0.0, float(emotions.get(e, 0.0))) for e in EMOTIONS})
    valence = sum(fused[e] * EMOTION_VA[e][0] for e in EMOTIONS)
    arousal = sum(fused[e] * EMOTION_VA[e][1] for e in EMOTIONS)
    ordered = sorted(fused.items(), key=lambda kv: kv[1], reverse=True)

    if confidence is None:
        top_share = ordered[0][1]
        entropy = -sum(v * math.log(v + 1e-9) for v in fused.values()) / math.log(len(EMOTIONS))
        confidence = float(np.clip(
            0.25 + 0.9 * (top_share - 1.0 / len(EMOTIONS)) + 0.35 * (1 - entropy), 0.1, 0.97))

    return MoodProfile(
        query=query,
        emotions=fused,
        valence=float(np.clip(valence, 0, 1)),
        arousal=float(np.clip(arousal, 0, 1)),
        label=_label(ordered),
        quadrant=_quadrant(valence, arousal),
        primary_emotion=ordered[0][0],
        secondary_emotions=[e for e, v in ordered[1:4] if v > 0.08],
        confidence=float(np.clip(confidence, 0.1, 0.97)),
        matched_terms=list(matched_terms or []),
        signals=signals or {},
    )


def blend_emotions(
    a: dict[str, float], b: dict[str, float], weight_a: float = 0.5,
) -> dict[str, float]:
    """Mix two emotion distributions, e.g. a face reading and typed words."""
    wa = float(np.clip(weight_a, 0.0, 1.0))
    an, bn = _normalise(dict(a)), _normalise(dict(b))
    return _normalise({e: wa * an.get(e, 0.0) + (1 - wa) * bn.get(e, 0.0) for e in EMOTIONS})


def target_audio_profile(mood: MoodProfile) -> dict[str, float]:
    """What a song matching this mood should *sound* like.

    Derived from the mood's valence/arousal rather than hand-written per-mood
    constants, so it stays consistent with the circumplex model.
    """
    v, a = mood.valence, mood.arousal
    return {
        "energy": float(np.clip(0.15 + 0.8 * a, 0, 1)),
        "valence": float(np.clip(v, 0, 1)),
        "danceability": float(np.clip(0.2 + 0.55 * a + 0.25 * v, 0, 1)),
        "acousticness": float(np.clip(0.9 - 0.7 * a, 0, 1)),
        "brightness": float(np.clip(0.2 + 0.6 * a + 0.2 * v, 0, 1)),
        "tempo": float(np.clip(0.2 + 0.75 * a, 0, 1)),  # normalised 60-180 bpm
    }


_analyzer: MoodAnalyzer | None = None


def get_mood_analyzer() -> MoodAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = MoodAnalyzer()
    return _analyzer
