"""Pydantic request/response models.

The frontend's TypeScript types mirror these one-for-one, which is what stops
the `undefined / undefined files` class of bug: every field the UI reads is
declared here with a type and a default.
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class AudioProfile(BaseModel):
    bpm: float | None = None
    energy: float | None = None
    valence: float | None = None
    arousal: float | None = None
    danceability: float | None = None
    acousticness: float | None = None
    brightness: float | None = None
    analysisSource: str | None = None


class LyricsMood(BaseModel):
    primaryEmotion: str | None = None
    primaryEmotionLabel: str | None = None
    secondaryEmotions: list[str] = Field(default_factory=list)
    valence: float | None = None
    arousal: float | None = None
    emotions: dict[str, float] = Field(default_factory=dict)
    wordCount: int = 0
    excerpt: str | None = None
    analysisSource: str | None = None


class Song(BaseModel):
    id: str
    title: str
    artist: str
    album: str | None = None
    year: int | None = None
    genre: str | None = None
    tags: list[str] = Field(default_factory=list)
    era: str | None = None
    language: str = "hi"
    durationMs: int | None = None
    artworkUrl: str | None = None
    audioUrl: str | None = None
    externalUrl: str | None = None
    previewKind: Literal["none", "preview", "full", "synthetic"] = "none"
    hasLyrics: bool = False
    hasAudio: bool = False
    audio: AudioProfile = Field(default_factory=AudioProfile)
    lyricsMood: LyricsMood = Field(default_factory=LyricsMood)
    isFavorite: bool = False


class MoodResult(BaseModel):
    query: str
    label: str
    quadrant: str
    valence: float
    arousal: float
    confidence: float
    primaryEmotion: str
    secondaryEmotions: list[str] = Field(default_factory=list)
    emotions: dict[str, float] = Field(default_factory=dict)
    matchedTerms: list[str] = Field(default_factory=list)
    targetAudio: dict[str, float] = Field(default_factory=dict)
    signals: dict[str, Any] = Field(default_factory=dict)


class SignalBreakdown(BaseModel):
    key: str
    label: str
    score: float           # calibrated 0..1, what the ranking used
    raw: float             # the underlying similarity, uncalibrated
    weight: float
    available: bool = True


class Recommendation(BaseModel):
    song: Song
    score: float
    matchPercent: int
    signals: list[SignalBreakdown]
    reasons: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)


class Weights(BaseModel):
    lyricsWeight: float = 0.25
    audioWeight: float = 0.25
    semanticWeight: float = 0.20
    clapWeight: float = 0.20
    genreWeight: float = 0.10


class TitleMatch(BaseModel):
    song: Song
    score: float
    field: str


class RecommendRequest(BaseModel):
    query: str = Field(default="", max_length=600)
    language: str = Field(default="hi", pattern="^(hi|mr|all)$")
    limit: int = Field(default=12, ge=1, le=50)
    weights: Weights | None = None
    genre: str | None = None
    maxPerArtist: int = Field(default=2, ge=1, le=10)
    excludeIds: list[str] = Field(default_factory=list)
    saveToHistory: bool = True


class FaceMoodRequest(BaseModel):
    """Frames are data: URLs captured by the browser, never stored server-side."""
    frames: list[str] = Field(default_factory=list, max_length=30)


class FaceMoodResponse(BaseModel):
    available: bool
    backend: str
    model: str | None = None
    detail: str | None = None
    framesSent: int = 0
    framesWithFace: int = 0
    expressions: dict[str, float] = Field(default_factory=dict)
    expressiveMass: float = 0.0
    noClearExpression: bool = False
    mood: MoodResult | None = None
    notDetectable: list[str] = Field(default_factory=list)


class FaceRecommendRequest(BaseModel):
    expressions: dict[str, float] = Field(default_factory=dict)
    extraText: str = Field(default="", max_length=300)
    language: str = Field(default="hi", pattern="^(hi|mr|all)$")
    limit: int = Field(default=12, ge=1, le=50)
    maxPerArtist: int = Field(default=2, ge=1, le=10)
    saveToHistory: bool = True


class PipelineInfo(BaseModel):
    embeddingBackend: str
    embeddingIsRealModel: bool
    clapBackend: str
    clapIsRealModel: bool
    emotionBackend: str
    caption: str | None = None
    signalCoverage: dict[str, int] = Field(default_factory=dict)
    weights: dict[str, float] = Field(default_factory=dict)


class RecommendResponse(BaseModel):
    mood: MoodResult
    results: list[Recommendation]
    pipeline: PipelineInfo
    tookMs: int
    total: int
    language: str = "hi"
    # True when the query itself named a language ("marathi songs")
    languageSwitched: bool = False
    # Subject keywords the query was matched on ("shivaji", "watan", ...)
    topicTerms: list[str] = Field(default_factory=list)
    # Songs whose title/artist resembles the query - so typing a song name
    # surfaces the song instead of silently becoming a mood search.
    titleMatches: list[TitleMatch] = Field(default_factory=list)
    looksLikeTitle: bool = False


class MoodAnalyzeRequest(BaseModel):
    query: str = Field(default="", max_length=600)


class SearchResponse(BaseModel):
    query: str
    songs: list[Song]
    total: int
    interpretedAsMood: bool = False
    mood: MoodResult | None = None
    language: str = "hi"


class PlaylistSummary(BaseModel):
    id: int
    name: str
    description: str | None = None
    coverMood: str | None = None
    isGenerated: bool = False
    songCount: int = 0
    createdAt: str | None = None
    artworkUrls: list[str] = Field(default_factory=list)


class Playlist(PlaylistSummary):
    songs: list[Song] = Field(default_factory=list)


class PlaylistCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None
    songIds: list[str] = Field(default_factory=list)


class PlaylistRename(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None


class SongIds(BaseModel):
    songIds: list[str]


class MoodHistoryEntry(BaseModel):
    id: int
    query: str
    label: str | None = None
    valence: float | None = None
    arousal: float | None = None
    createdAt: str


class ExploreSection(BaseModel):
    key: str
    title: str
    subtitle: str | None = None
    songs: list[Song] = Field(default_factory=list)


class SystemInfo(BaseModel):
    ready: bool
    songs: int
    byLanguage: dict[str, int] = Field(default_factory=dict)
    withAudio: int
    withLyrics: int
    withSemantic: int
    withClap: int
    embeddingBackend: str
    embeddingIsRealModel: bool
    clapBackend: str
    clapIsRealModel: bool
    useRealModels: bool
    weights: dict[str, float]
    databasePath: str
    builtAt: str | None = None
