"""Camera mood input: a face -> an emotion distribution -> recommendations.

This is a *second* way into the same recommendation engine, not a second
engine. The camera produces a mood distribution; from there the fusion,
calibration and context gating are byte-for-byte the text path's code.

Frames arrive as data: URLs, are decoded in memory and dropped. Nothing is
written to disk and no image leaves the machine.
"""
from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException

from ..config import DEFAULT_WEIGHTS
from ..models.schemas import (
    FaceMoodRequest, FaceMoodResponse, FaceRecommendRequest, PipelineInfo,
    RecommendResponse,
)
from ..services.clap import get_clap_service
from ..services.embeddings import get_embedding_service
from ..services.face_emotion import (
    EXPRESSIVE_FLOOR, NOT_FACE_DETECTABLE, expressions_to_mood, expressive_mass,
    get_face_service,
)
from ..services.mood import blend_emotions, get_mood_analyzer, profile_from_emotions
from ..services.recommendation import get_engine
from .deps import favorite_ids, get_db
from .serializers import mood_to_dto, scored_to_dto

router = APIRouter()

# A face reading is weaker evidence than a sentence, so when the user also
# types something, the words carry slightly more of the blend.
FACE_SHARE_WITH_TEXT = 0.45


def _mood_from_expressions(expressions: dict[str, float], extra_text: str = ""):
    """Face distribution, optionally blended with typed words."""
    face_emotions = expressions_to_mood(expressions)
    extra_text = (extra_text or "").strip()
    # A face with no expression on it is not a confident reading of "calm",
    # it is an absence of evidence - so don't report it as one.
    blank = expressive_mass(expressions) < EXPRESSIVE_FLOOR
    if not extra_text:
        return profile_from_emotions(
            face_emotions,
            query="",
            confidence=0.35 if blank else None,
            signals={"source": "camera", "expressions": {
                k: round(v, 4) for k, v in expressions.items()}},
        )

    typed = get_mood_analyzer().analyze(extra_text)
    fused = blend_emotions(face_emotions, typed.emotions, FACE_SHARE_WITH_TEXT)
    return profile_from_emotions(
        fused,
        query=extra_text,
        matched_terms=typed.matched_terms,
        signals={
            "source": "camera+text",
            "faceShare": FACE_SHARE_WITH_TEXT,
            "expressions": {k: round(v, 4) for k, v in expressions.items()},
            "face": {k: round(v, 4) for k, v in face_emotions.items()},
            "typed": {k: round(v, 4) for k, v in typed.emotions.items()},
        },
    )


@router.post("/mood/face", response_model=FaceMoodResponse)
def read_face(payload: FaceMoodRequest) -> FaceMoodResponse:
    service = get_face_service()
    info = service.info
    if not info.available:
        # Switched off rather than faked - see services/face_emotion.py.
        return FaceMoodResponse(
            available=False, backend=info.backend, model=info.model,
            detail=info.detail, framesSent=len(payload.frames),
            notDetectable=list(NOT_FACE_DETECTABLE),
        )

    if not payload.frames:
        raise HTTPException(status_code=400, detail="No frames were sent.")

    expressions, used, sent = service.read_frames(payload.frames)
    if used == 0:
        return FaceMoodResponse(
            available=True, backend=info.backend, model=info.model,
            detail="No face was found in any frame. Try better light, and keep "
                   "your whole face in view.",
            framesSent=sent, framesWithFace=0,
            notDetectable=list(NOT_FACE_DETECTABLE),
        )

    mood = _mood_from_expressions(expressions)
    mass = expressive_mass(expressions)
    return FaceMoodResponse(
        available=True, backend=info.backend, model=info.model,
        framesSent=sent, framesWithFace=used,
        expressions={k: round(v, 4) for k, v in expressions.items()},
        expressiveMass=round(mass, 4),
        noClearExpression=mass < EXPRESSIVE_FLOOR,
        mood=mood_to_dto(mood),
        notDetectable=list(NOT_FACE_DETECTABLE),
    )


@router.post("/recommend/face", response_model=RecommendResponse)
def recommend_from_face(payload: FaceRecommendRequest, conn=Depends(get_db)) -> RecommendResponse:
    started = time.perf_counter()
    if not payload.expressions:
        raise HTTPException(status_code=400, detail="Read an expression first.")

    mood = _mood_from_expressions(payload.expressions, payload.extraText)

    picks, meta = get_engine().recommend(
        mood,
        limit=payload.limit,
        weights=DEFAULT_WEIGHTS,
        max_per_artist=payload.maxPerArtist,
        language=payload.language,
        topic=None,
    )

    if payload.saveToHistory:
        label = f"Camera: {mood.label}"
        if payload.extraText.strip():
            label = f"Camera + “{payload.extraText.strip()}”"
        conn.execute(
            "INSERT INTO mood_history (query,label,valence,arousal,emotions) VALUES (?,?,?,?,?)",
            (label, mood.label, mood.valence, mood.arousal, "{}"))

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
            emotionBackend=get_face_service().info.backend,
            caption=meta.get("caption"),
            signalCoverage=meta.get("signalCoverage", {}),
            weights=meta.get("weights", {}),
        ),
        tookMs=int((time.perf_counter() - started) * 1000),
        total=len(picks),
        language=payload.language,
        languageSwitched=False,
        topicTerms=[],
        titleMatches=[],
        looksLikeTitle=False,
    )
