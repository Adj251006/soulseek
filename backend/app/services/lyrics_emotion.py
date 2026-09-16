"""Lyrics emotion analysis (preprocessing-time).

Given the plain lyrics of a song, produce a 9-dimensional emotion distribution
plus a derived valence/arousal point. Two backends, same interface:

  * transformer  - chunked inference with the configured emotion classifier,
                   aggregated by chunk length (real models path)
  * lexicon      - multilingual lexicon term counting with sub-linear weighting

This runs ONCE per song during preprocessing; the results are stored in SQLite
so recommendation never re-runs inference.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from ..config import settings
from .embeddings import tokenize
from .lexicon import EMOTIONS, EMOTION_VA, MOOD_LEXICON
from .mood import _HF_EMOTION_MAP, _get_classifier, _normalise, resolve_term

log = logging.getLogger(__name__)

_LABELS = {
    "happy": "Happy", "sad": "Sad", "angry": "Angry", "romantic": "Romantic",
    "calm": "Calm", "lonely": "Lonely", "motivation": "Motivational",
    "nostalgic": "Nostalgic", "devotional": "Devotional",
}


@dataclass
class LyricsAnalysis:
    emotions: dict[str, float]
    valence: float
    arousal: float
    primary_emotion: str
    secondary_emotions: list[str]
    word_count: int
    source: str
    excerpt: str = ""
    matched_terms: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "emotions": {k: round(v, 4) for k, v in self.emotions.items()},
            "valence": round(self.valence, 4),
            "arousal": round(self.arousal, 4),
            "primaryEmotion": self.primary_emotion,
            "primaryEmotionLabel": _LABELS.get(self.primary_emotion, self.primary_emotion),
            "secondaryEmotions": self.secondary_emotions,
            "wordCount": self.word_count,
            "source": self.source,
        }

    def vector(self) -> np.ndarray:
        return np.array([self.emotions.get(e, 0.0) for e in EMOTIONS], dtype=np.float32)


def _chunks(text: str, size: int = 900) -> list[str]:
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    out, buf = [], ""
    for line in lines:
        if len(buf) + len(line) + 1 > size:
            if buf:
                out.append(buf)
            buf = line
        else:
            buf = f"{buf}\n{line}" if buf else line
    if buf:
        out.append(buf)
    return out or [text[:size]]


def _lexicon_scores(text: str) -> tuple[dict[str, float], list[str]]:
    scores = {e: 0.0 for e in EMOTIONS}
    matched: list[str] = []
    lowered = (text or "").lower()
    for phrase in (t for t in MOOD_LEXICON if " " in t):
        n = lowered.count(phrase)
        if n:
            matched.append(phrase)
            for emo, w in MOOD_LEXICON[phrase].items():
                if emo in scores:            # ignore non-emotion keys
                    scores[emo] += w * np.log1p(n)
    counts: dict[str, int] = {}
    for word in tokenize(lowered):
        resolved = resolve_term(word)
        if resolved is not None:
            counts[resolved] = counts.get(resolved, 0) + 1
    for word, n in counts.items():
        matched.append(word)
        for emo, w in MOOD_LEXICON[word].items():
            if emo in scores:
                scores[emo] += w * float(np.log1p(n))
    return scores, matched


def _transformer_scores(text: str) -> dict[str, float] | None:
    clf = _get_classifier()
    if clf is None:
        return None
    parts = _chunks(text)[:12]
    agg = {e: 0.0 for e in EMOTIONS}
    weight_total = 0.0
    try:
        results = clf(parts)
    except Exception as exc:  # pragma: no cover
        log.warning("Lyrics classifier failed: %s", exc)
        return None
    for part, raw in zip(parts, results):
        w = max(1, len(part))
        weight_total += w
        for item in raw:
            mapping = _HF_EMOTION_MAP.get(item["label"].lower())
            if not mapping:
                continue
            for emo, mw in mapping.items():
                agg[emo] += float(item["score"]) * mw * w
    if weight_total == 0:
        return None
    return {e: v / weight_total for e, v in agg.items()}


class LyricsEmotionAnalyzer:
    def analyze(self, lyrics: str) -> LyricsAnalysis:
        text = (lyrics or "").strip()
        words = tokenize(text)
        lex, matched = _lexicon_scores(text)
        trf = _transformer_scores(text) if (settings.use_real_models and text) else None

        if trf is not None:
            fused = {e: 0.55 * v + 0.45 * _normalise(lex)[e] for e, v in _normalise(trf).items()}
            source = f"transformer:{settings.emotion_model}"
        else:
            fused = _normalise(lex)
            source = "lexicon" if matched else "insufficient-text"

        fused = _normalise(fused)
        valence = sum(fused[e] * EMOTION_VA[e][0] for e in EMOTIONS)
        arousal = sum(fused[e] * EMOTION_VA[e][1] for e in EMOTIONS)
        ordered = sorted(fused.items(), key=lambda kv: kv[1], reverse=True)

        excerpt = "\n".join([l for l in text.splitlines() if l.strip()][:4])[:240]

        return LyricsAnalysis(
            emotions=fused,
            valence=float(np.clip(valence, 0, 1)),
            arousal=float(np.clip(arousal, 0, 1)),
            primary_emotion=ordered[0][0],
            secondary_emotions=[e for e, v in ordered[1:4] if v > 0.08],
            word_count=len(words),
            source=source,
            excerpt=excerpt,
            matched_terms=sorted(set(matched))[:20],
        )


_analyzer: LyricsEmotionAnalyzer | None = None


def get_lyrics_analyzer() -> LyricsEmotionAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = LyricsEmotionAnalyzer()
    return _analyzer
