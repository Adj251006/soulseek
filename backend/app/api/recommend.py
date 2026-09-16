from __future__ import annotations

import time

from fastapi import APIRouter, Depends

from ..config import DEFAULT_WEIGHTS, RecommendationWeights
from ..models.schemas import (
    PipelineInfo, RecommendRequest, RecommendResponse, TitleMatch,
)
from ..services.clap import get_clap_service
from ..services.embeddings import get_embedding_service
from ..services.mood import get_mood_analyzer
from ..services.recommendation import get_engine
from ..services.titles import (
    best_language_for_topic, detect_language, find_title_matches,
    looks_like_a_title, topic_scores,
)
from .deps import favorite_ids, get_db
from .serializers import mood_to_dto, scored_to_dto, song_from_row

router = APIRouter()


@router.post("/recommend", response_model=RecommendResponse)
def recommend(payload: RecommendRequest, conn=Depends(get_db)) -> RecommendResponse:
    started = time.perf_counter()
    mood = get_mood_analyzer().analyze(payload.query)

    weights = DEFAULT_WEIGHTS
    if payload.weights is not None:
        weights = RecommendationWeights(**payload.weights.model_dump())

    engine = get_engine()

    # "marathi songs" names a library, not a mood - honour it over the sidebar.
    requested = detect_language(payload.query)
    language = requested or payload.language
    topic, topic_words = topic_scores(payload.query)

    # If the subject only exists in the other library, go there rather than
    # returning unrelated songs ("shivaji" is Marathi, not Hindi).
    if requested is None:
        better = best_language_for_topic(topic, language)
        if better:
            language = better

    picks, meta = engine.recommend(
        mood,
        limit=payload.limit,
        weights=weights,
        max_per_artist=payload.maxPerArtist,
        genre_filter=payload.genre,
        exclude_ids=payload.excludeIds,
        language=language,
        topic=topic,
    )

    # Did they actually type a song name? (see services/titles.py)
    matches = find_title_matches(payload.query, limit=4, language=language)

    if payload.saveToHistory and payload.query.strip():
        conn.execute(
            "INSERT INTO mood_history (query,label,valence,arousal,emotions) VALUES (?,?,?,?,?)",
            (payload.query.strip(), mood.label, mood.valence, mood.arousal, "{}"))

    favs = favorite_ids(conn)
    emb, clap = get_embedding_service().info, get_clap_service().info
    return RecommendResponse(
        mood=mood_to_dto(mood),
        results=[scored_to_dto(p, favs) for p in picks],
        pipeline=PipelineInfo(
            embeddingBackend=emb.backend,
            embeddingIsRealModel=emb.is_real_model,
            clapBackend=clap.backend,
            clapIsRealModel=clap.is_real_model,
            emotionBackend=mood.signals.get("transformer") is not None and "transformer" or "lexicon+semantic",
            caption=meta.get("caption"),
            signalCoverage=meta.get("signalCoverage", {}),
            weights=meta.get("weights", {}),
        ),
        tookMs=int((time.perf_counter() - started) * 1000),
        total=len(picks),
        language=language,
        languageSwitched=bool(requested and requested != payload.language),
        topicTerms=topic_words[:6],
        titleMatches=[
            TitleMatch(song=song_from_row(m.song, favs), score=m.score, field=m.field)
            for m in matches
        ],
        looksLikeTitle=looks_like_a_title(payload.query, matches),
    )
