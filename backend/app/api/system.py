from __future__ import annotations

from fastapi import APIRouter, Depends

from ..config import DEFAULT_WEIGHTS, settings
from ..models.schemas import SystemInfo
from ..services.clap import get_clap_service
from ..services.embeddings import get_embedding_service
from .deps import get_db, store

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/system/info", response_model=SystemInfo)
def system_info(conn=Depends(get_db)) -> SystemInfo:
    st = store()
    emb = get_embedding_service().info
    clap = get_clap_service().info
    built = conn.execute("SELECT value FROM meta WHERE key='built_at'").fetchone()
    s = st.stats or {}
    return SystemInfo(
        ready=st.size > 0,
        songs=s.get("songs", 0),
        byLanguage=s.get("byLanguage", {}),
        withAudio=s.get("withAudio", 0),
        withLyrics=s.get("withLyrics", 0),
        withSemantic=s.get("withLyricsEmbeddings", 0),
        withClap=s.get("withClapEmbeddings", 0),
        embeddingBackend=emb.backend,
        embeddingIsRealModel=emb.is_real_model,
        clapBackend=clap.backend,
        clapIsRealModel=clap.is_real_model,
        useRealModels=settings.use_real_models,
        weights=DEFAULT_WEIGHTS.as_dict(),
        databasePath=str(settings.database_path),
        builtAt=built["value"] if built else None,
    )
