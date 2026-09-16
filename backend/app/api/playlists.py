from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from ..models.schemas import Playlist, PlaylistCreate, PlaylistRename, PlaylistSummary, SongIds
from .deps import SONG_SELECT, favorite_ids, get_db
from .serializers import songs_from_rows

router = APIRouter()


def _summary(conn, row) -> PlaylistSummary:
    count = conn.execute(
        "SELECT COUNT(*) AS n FROM playlist_songs WHERE playlist_id = ?", (row["id"],)).fetchone()["n"]
    arts = conn.execute(
        "SELECT s.artwork_url FROM playlist_songs ps JOIN songs s ON s.id = ps.song_id "
        "WHERE ps.playlist_id = ? AND s.artwork_url IS NOT NULL ORDER BY ps.position LIMIT 4",
        (row["id"],)).fetchall()
    return PlaylistSummary(
        id=row["id"], name=row["name"], description=row["description"],
        coverMood=row["cover_mood"], isGenerated=bool(row["is_generated"]),
        songCount=count, createdAt=row["created_at"],
        artworkUrls=[a["artwork_url"] for a in arts],
    )


@router.get("/playlists", response_model=list[PlaylistSummary])
def list_playlists(conn=Depends(get_db)):
    rows = conn.execute(
        "SELECT * FROM playlists ORDER BY is_generated DESC, created_at DESC").fetchall()
    return [_summary(conn, r) for r in rows]


@router.post("/playlists", response_model=PlaylistSummary, status_code=201)
def create_playlist(payload: PlaylistCreate, conn=Depends(get_db)):
    cur = conn.execute(
        "INSERT INTO playlists (name,description,is_generated) VALUES (?,?,0)",
        (payload.name.strip(), payload.description))
    pid = cur.lastrowid
    for i, sid in enumerate(payload.songIds):
        conn.execute(
            "INSERT OR IGNORE INTO playlist_songs (playlist_id,song_id,position) VALUES (?,?,?)",
            (pid, sid, i))
    conn.commit()
    row = conn.execute("SELECT * FROM playlists WHERE id = ?", (pid,)).fetchone()
    return _summary(conn, row)


@router.get("/playlists/{playlist_id}", response_model=Playlist)
def get_playlist(playlist_id: int, conn=Depends(get_db)):
    row = conn.execute("SELECT * FROM playlists WHERE id = ?", (playlist_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Playlist not found")
    songs = conn.execute(
        SONG_SELECT + " JOIN playlist_songs ps ON ps.song_id = s.id "
        "WHERE ps.playlist_id = ? ORDER BY ps.position", (playlist_id,)).fetchall()
    base = _summary(conn, row)
    return Playlist(**base.model_dump(), songs=songs_from_rows(songs, favorite_ids(conn)))


@router.patch("/playlists/{playlist_id}", response_model=PlaylistSummary)
def rename_playlist(playlist_id: int, payload: PlaylistRename, conn=Depends(get_db)):
    row = conn.execute("SELECT * FROM playlists WHERE id = ?", (playlist_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Playlist not found")
    conn.execute("UPDATE playlists SET name = ?, description = COALESCE(?, description) WHERE id = ?",
                 (payload.name.strip(), payload.description, playlist_id))
    conn.commit()
    return _summary(conn, conn.execute("SELECT * FROM playlists WHERE id = ?", (playlist_id,)).fetchone())


@router.delete("/playlists/{playlist_id}")
def delete_playlist(playlist_id: int, conn=Depends(get_db)) -> dict:
    conn.execute("DELETE FROM playlists WHERE id = ?", (playlist_id,))
    return {"ok": True}


@router.post("/playlists/{playlist_id}/songs")
def add_songs(playlist_id: int, payload: SongIds, conn=Depends(get_db)) -> dict:
    row = conn.execute("SELECT id FROM playlists WHERE id = ?", (playlist_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Playlist not found")
    start = conn.execute(
        "SELECT COALESCE(MAX(position), -1) + 1 AS n FROM playlist_songs WHERE playlist_id = ?",
        (playlist_id,)).fetchone()["n"]
    added = 0
    for i, sid in enumerate(payload.songIds):
        cur = conn.execute(
            "INSERT OR IGNORE INTO playlist_songs (playlist_id,song_id,position) VALUES (?,?,?)",
            (playlist_id, sid, start + i))
        added += cur.rowcount
    conn.commit()
    return {"ok": True, "added": added}


@router.delete("/playlists/{playlist_id}/songs/{song_id}")
def remove_song(playlist_id: int, song_id: str, conn=Depends(get_db)) -> dict:
    conn.execute("DELETE FROM playlist_songs WHERE playlist_id = ? AND song_id = ?",
                 (playlist_id, song_id))
    return {"ok": True}
