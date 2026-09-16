from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from ..models.schemas import MoodAnalyzeRequest, MoodHistoryEntry, MoodResult
from ..services.lexicon import MOOD_PRESETS
from ..services.mood import get_mood_analyzer
from .deps import get_db
from .serializers import mood_to_dto

router = APIRouter()


@router.post("/mood/analyze", response_model=MoodResult)
def analyze(payload: MoodAnalyzeRequest) -> MoodResult:
    return mood_to_dto(get_mood_analyzer().analyze(payload.query))


@router.get("/mood/presets")
def presets() -> dict[str, str]:
    return MOOD_PRESETS


@router.get("/mood/history", response_model=list[MoodHistoryEntry])
def history(limit: int = Query(20, ge=1, le=100), conn=Depends(get_db)):
    rows = conn.execute(
        "SELECT id,query,label,valence,arousal,created_at FROM mood_history "
        "ORDER BY created_at DESC, id DESC LIMIT ?", (limit,)).fetchall()
    return [
        MoodHistoryEntry(id=r["id"], query=r["query"], label=r["label"],
                         valence=r["valence"], arousal=r["arousal"], createdAt=r["created_at"])
        for r in rows
    ]


@router.delete("/mood/history")
def clear_history(conn=Depends(get_db)) -> dict:
    conn.execute("DELETE FROM mood_history")
    return {"ok": True}


@router.delete("/mood/history/{entry_id}")
def delete_entry(entry_id: int, conn=Depends(get_db)) -> dict:
    conn.execute("DELETE FROM mood_history WHERE id = ?", (entry_id,))
    return {"ok": True}
