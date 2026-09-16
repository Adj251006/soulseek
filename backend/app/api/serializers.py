"""Row -> DTO conversion. One place, so no route invents its own shape."""
from __future__ import annotations

import json
from typing import Any, Iterable

from ..models.schemas import (
    AudioProfile, LyricsMood, MoodResult, Recommendation, SignalBreakdown, Song,
)
from ..services.lexicon import EMOTIONS
from ..services.mood import MoodProfile
from ..services.recommendation import SIGNAL_LABELS, SIGNALS, ScoredSong

_EMOTION_LABELS = {
    "happy": "Happy", "sad": "Sad", "angry": "Angry", "romantic": "Romantic",
    "calm": "Calm", "lonely": "Lonely", "motivation": "Motivational",
    "nostalgic": "Nostalgic", "devotional": "Devotional",
}


def _loads(value: Any, default):
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value) if value else default
    except (TypeError, ValueError):
        return default


def song_from_row(row: dict[str, Any], favorites: set[str] | None = None) -> Song:
    emotions = {e: float(row.get(e) or 0.0) for e in EMOTIONS}
    has_lyrics = bool(row.get("word_count"))
    audio_url = f"/api/audio/{row['id']}" if row.get("audio_path") else None
    return Song(
        id=row["id"],
        title=row["title"],
        artist=row["artist"],
        album=row.get("album"),
        year=row.get("year"),
        genre=row.get("genre"),
        tags=_loads(row.get("tags"), []),
        era=row.get("era"),
        language=row.get("language") or "hi",
        durationMs=row.get("duration_ms"),
        artworkUrl=row.get("artwork_url"),
        audioUrl=audio_url,
        externalUrl=row.get("external_url"),
        previewKind=row.get("preview_kind") or "none",
        hasLyrics=has_lyrics,
        hasAudio=bool(row.get("energy") is not None or row.get("has_audio")),
        audio=AudioProfile(
            bpm=row.get("bpm"),
            energy=row.get("energy"),
            valence=row.get("a_valence") if "a_valence" in row else row.get("valence"),
            arousal=row.get("a_arousal") if "a_arousal" in row else row.get("arousal"),
            danceability=row.get("danceability"),
            acousticness=row.get("acousticness"),
            brightness=row.get("brightness"),
            analysisSource=row.get("audio_source") or row.get("analysis_source"),
        ),
        lyricsMood=LyricsMood(
            primaryEmotion=row.get("primary_emotion"),
            primaryEmotionLabel=_EMOTION_LABELS.get(row.get("primary_emotion") or ""),
            secondaryEmotions=_loads(row.get("secondary_emotions"), []),
            valence=row.get("l_valence"),
            arousal=row.get("l_arousal"),
            emotions=emotions if has_lyrics else {},
            wordCount=int(row.get("word_count") or 0),
            excerpt=row.get("excerpt"),
            analysisSource=row.get("lyrics_source"),
        ),
        isFavorite=bool(favorites and row["id"] in favorites),
    )


def songs_from_rows(rows: Iterable[dict], favorites: set[str] | None = None) -> list[Song]:
    return [song_from_row(dict(r), favorites) for r in rows]


def mood_to_dto(mood: MoodProfile) -> MoodResult:
    d = mood.as_dict()
    return MoodResult(
        query=mood.query,
        label=mood.label,
        quadrant=mood.quadrant,
        valence=d["valence"],
        arousal=d["arousal"],
        confidence=d["confidence"],
        primaryEmotion=mood.primary_emotion,
        secondaryEmotions=mood.secondary_emotions,
        emotions=d["emotions"],
        matchedTerms=mood.matched_terms,
        targetAudio=d["targetAudio"],
        signals=mood.signals,
    )


def scored_to_dto(scored: ScoredSong, favorites: set[str] | None = None) -> Recommendation:
    signals = [
        SignalBreakdown(
            key=s,
            label=SIGNAL_LABELS[s],
            score=round(scored.signals[s], 4),
            raw=round(scored.raw_signals[s], 4),
            weight=round(float(scored.weights_used[f"{s if s != 'lyrics' else 'lyrics'}Weight"]), 4),
            available=SIGNAL_LABELS[s] not in scored.missing,
        )
        for s in SIGNALS
    ]
    return Recommendation(
        song=song_from_row(scored.song, favorites),
        score=round(scored.score, 4),
        matchPercent=int(round(scored.score * 100)),
        signals=signals,
        reasons=scored.reasons,
        missing=scored.missing,
    )
