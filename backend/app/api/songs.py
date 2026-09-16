from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from ..config import settings
from ..models.schemas import Song
from ..services.audio_analysis import LibrosaUnavailable, waveform_peaks
from .deps import SONG_SELECT, favorite_ids, get_db
from .serializers import song_from_row, songs_from_rows

router = APIRouter()

SORTS = {
    "title": "s.title COLLATE NOCASE ASC",
    "artist": "s.artist COLLATE NOCASE ASC",
    "year": "s.year DESC",
    "energy": "af.energy DESC",
    "tempo": "af.bpm DESC",
}


@router.get("/songs", response_model=list[Song])
def list_songs(
    limit: int = Query(60, ge=1, le=500),
    offset: int = Query(0, ge=0),
    genre: str | None = None,
    era: str | None = None,
    language: str = Query("hi", pattern="^(hi|mr|all)$"),
    sort: str = Query("title"),
    conn=Depends(get_db),
) -> list[Song]:
    where, params = [], []
    if language != "all":
        where.append("s.language = ?")
        params.append(language)
    if genre:
        where.append("s.genre = ?")
        params.append(genre)
    if era:
        where.append("s.era = ?")
        params.append(era)
    sql = SONG_SELECT
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += f" ORDER BY {SORTS.get(sort, SORTS['title'])} LIMIT ? OFFSET ?"
    rows = conn.execute(sql, (*params, limit, offset)).fetchall()
    return songs_from_rows(rows, favorite_ids(conn))


@router.get("/songs/genres", response_model=list[dict])
def genres(language: str = Query("hi", pattern="^(hi|mr|all)$"),
           conn=Depends(get_db)) -> list[dict]:
    if language == "all":
        rows = conn.execute(
            "SELECT genre, COUNT(*) AS n FROM songs WHERE genre IS NOT NULL "
            "GROUP BY genre ORDER BY n DESC").fetchall()
    else:
        rows = conn.execute(
            "SELECT genre, COUNT(*) AS n FROM songs WHERE genre IS NOT NULL "
            "AND language = ? GROUP BY genre ORDER BY n DESC", (language,)).fetchall()
    return [{"genre": r["genre"], "count": r["n"]} for r in rows]


@router.get("/songs/{song_id}", response_model=Song)
def get_song(song_id: str, conn=Depends(get_db)) -> Song:
    row = conn.execute(SONG_SELECT + " WHERE s.id = ?", (song_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Song not found")
    return song_from_row(dict(row), favorite_ids(conn))


@router.get("/songs/{song_id}/features")
def song_features(song_id: str, conn=Depends(get_db)) -> dict:
    """Full raw feature dump - what the AI Analysis panel shows."""
    row = conn.execute("SELECT * FROM audio_features WHERE song_id = ?", (song_id,)).fetchone()
    if row is None:
        return {"available": False, "reason": "No audio analysis for this song yet."}
    d = dict(row)
    for key in ("mfcc", "chroma", "spectral_contrast"):
        try:
            d[key] = json.loads(d.get(key) or "[]")
        except (TypeError, ValueError):
            d[key] = []
    d["available"] = True
    return d


@router.get("/songs/{song_id}/waveform")
def waveform(song_id: str, conn=Depends(get_db)) -> dict:
    row = conn.execute("SELECT audio_path FROM songs WHERE id = ?", (song_id,)).fetchone()
    if row is None or not row["audio_path"]:
        return {"available": False, "peaks": []}
    path = settings.project_root / row["audio_path"]
    if not path.exists():
        return {"available": False, "peaks": []}
    try:
        return {"available": True, "peaks": waveform_peaks(path)}
    except (LibrosaUnavailable, Exception):
        return {"available": False, "peaks": []}


@router.get("/lyrics/{song_id}")
def lyrics(song_id: str, conn=Depends(get_db)) -> dict:
    row = conn.execute(
        "SELECT lyrics, primary_emotion, analysis_source, word_count "
        "FROM lyrics_features WHERE song_id = ?", (song_id,)).fetchone()
    if row is None or not row["lyrics"]:
        return {
            "available": False,
            "lyrics": None,
            "message": "Lyrics aren't available for this song yet. "
                       "Run scripts/fetch_lyrics.py, or drop a text file in data/raw/lyrics/.",
        }
    return {
        "available": True,
        "lyrics": row["lyrics"],
        "primaryEmotion": row["primary_emotion"],
        "analysisSource": row["analysis_source"],
        "wordCount": row["word_count"],
    }


@router.get("/audio/{song_id}")
def audio(song_id: str, conn=Depends(get_db)):
    row = conn.execute("SELECT audio_path FROM songs WHERE id = ?", (song_id,)).fetchone()
    if row is None or not row["audio_path"]:
        raise HTTPException(404, "No local preview for this song")
    path = Path(settings.project_root / row["audio_path"])
    if not path.exists():
        raise HTTPException(404, "Preview file is missing on disk")
    media = {".m4a": "audio/mp4", ".mp3": "audio/mpeg", ".wav": "audio/wav",
             ".ogg": "audio/ogg", ".flac": "audio/flac"}.get(path.suffix, "application/octet-stream")
    return FileResponse(path, media_type=media, filename=path.name)
