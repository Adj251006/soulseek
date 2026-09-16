from __future__ import annotations

from fastapi import APIRouter, Depends

from ..models.schemas import Song, SongIds
from .deps import SONG_SELECT, favorite_ids, get_db
from .serializers import songs_from_rows

router = APIRouter()


@router.get("/favorites", response_model=list[Song])
def list_favorites(conn=Depends(get_db)):
    rows = conn.execute(
        SONG_SELECT + " JOIN favorites f ON f.song_id = s.id ORDER BY f.created_at DESC").fetchall()
    return songs_from_rows(rows, favorite_ids(conn))


@router.post("/favorites")
def add_favorites(payload: SongIds, conn=Depends(get_db)) -> dict:
    for sid in payload.songIds:
        conn.execute("INSERT OR IGNORE INTO favorites (song_id) VALUES (?)", (sid,))
    conn.commit()
    return {"ok": True, "favorites": sorted(favorite_ids(conn))}


@router.delete("/favorites/{song_id}")
def remove_favorite(song_id: str, conn=Depends(get_db)) -> dict:
    conn.execute("DELETE FROM favorites WHERE song_id = ?", (song_id,))
    return {"ok": True}


@router.post("/favorites/{song_id}/toggle")
def toggle(song_id: str, conn=Depends(get_db)) -> dict:
    exists = conn.execute("SELECT 1 FROM favorites WHERE song_id = ?", (song_id,)).fetchone()
    if exists:
        conn.execute("DELETE FROM favorites WHERE song_id = ?", (song_id,))
        return {"ok": True, "isFavorite": False}
    conn.execute("INSERT OR IGNORE INTO favorites (song_id) VALUES (?)", (song_id,))
    return {"ok": True, "isFavorite": True}
