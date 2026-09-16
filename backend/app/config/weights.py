"""Recommendation fusion weights.

Deliberately *not* hard-coded at the call site: they live here, are overridable
from `.env`, and can be overridden per-request by the API so they can be tuned
experimentally (and demonstrated live during a viva).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class RecommendationWeights:
    lyricsWeight: float = 0.25
    audioWeight: float = 0.25
    semanticWeight: float = 0.20
    clapWeight: float = 0.20
    genreWeight: float = 0.10

    def normalised(self) -> "RecommendationWeights":
        total = (self.lyricsWeight + self.audioWeight + self.semanticWeight
                 + self.clapWeight + self.genreWeight)
        if total <= 0:
            return RecommendationWeights()
        return RecommendationWeights(
            lyricsWeight=self.lyricsWeight / total,
            audioWeight=self.audioWeight / total,
            semanticWeight=self.semanticWeight / total,
            clapWeight=self.clapWeight / total,
            genreWeight=self.genreWeight / total,
        )

    def as_dict(self) -> dict[str, float]:
        return asdict(self)


def _f(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, default))
    except (TypeError, ValueError):
        return default


def load_weights() -> RecommendationWeights:
    return RecommendationWeights(
        lyricsWeight=_f("SOULSEEK_W_LYRICS", 0.25),
        audioWeight=_f("SOULSEEK_W_AUDIO", 0.25),
        semanticWeight=_f("SOULSEEK_W_SEMANTIC", 0.20),
        clapWeight=_f("SOULSEEK_W_CLAP", 0.20),
        genreWeight=_f("SOULSEEK_W_GENRE", 0.10),
    )


DEFAULT_WEIGHTS = load_weights()
