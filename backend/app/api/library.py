"""Search + Explore."""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends, Query

from ..models.schemas import ExploreSection, SearchResponse
from ..services.mood import get_mood_analyzer
from ..services.recommendation import get_engine
from .deps import SONG_SELECT, favorite_ids, get_db
from .serializers import mood_to_dto, song_from_row, songs_from_rows

router = APIRouter()

# A query is treated as a mood description when it reads like a sentence or
# contains mood vocabulary, rather than looking like a title/artist lookup.
_MOOD_HINT = re.compile(
    r"\b(sad|happy|calm|peace|peaceful|romantic|love|energetic|workout|gym|party|"
    r"dance|nostalgic|old|lonely|alone|breakup|devotional|bhajan|sufi|motivat\w*|"
    r"relax\w*|chill|stress\w*|night|drive|feel\w*|mood|vibe|udaas|sukoon|pyaar|"
    r"tanha|khush|yaad\w*|josh)\b", re.I)


def _looks_like_mood(q: str) -> bool:
    return bool(_MOOD_HINT.search(q)) or len(q.split()) >= 4


@router.get("/search", response_model=SearchResponse)
def search(
    q: str = Query("", max_length=200),
    limit: int = Query(30, ge=1, le=100),
    mode: str = Query("auto", pattern="^(auto|text|mood)$"),
    language: str = Query("hi", pattern="^(hi|mr|all)$"),
    conn=Depends(get_db),
) -> SearchResponse:
    query = q.strip()
    favs = favorite_ids(conn)
    if not query:
        return SearchResponse(query=query, songs=[], total=0, language=language)

    use_mood = mode == "mood" or (mode == "auto" and _looks_like_mood(query))

    rows = []
    if mode != "mood":
        fts = " OR ".join(f'"{t}"*' for t in re.findall(r"\w+", query) if len(t) > 1)
        if fts:
            try:
                ids = [r["id"] for r in conn.execute(
                    "SELECT id FROM songs_fts WHERE songs_fts MATCH ? "
                    "ORDER BY rank LIMIT ?", (fts, limit)).fetchall()]
            except Exception:
                ids = []
            if ids:
                placeholders = ",".join("?" * len(ids))
                sql = SONG_SELECT + f" WHERE s.id IN ({placeholders})"
                params = list(ids)
                if language != "all":
                    sql += " AND s.language = ?"
                    params.append(language)
                rows = conn.execute(sql, params).fetchall()
                order = {sid: i for i, sid in enumerate(ids)}
                rows = sorted(rows, key=lambda r: order.get(r["id"], 999))

    if rows and not (use_mood and len(rows) < 3):
        return SearchResponse(query=query, songs=songs_from_rows(rows, favs),
                              total=len(rows), language=language)

    if use_mood:
        mood = get_mood_analyzer().analyze(query)
        picks, _ = get_engine().recommend(mood, limit=limit, language=language)
        return SearchResponse(
            query=query,
            songs=[song_from_row(p.song, favs) for p in picks],
            total=len(picks),
            interpretedAsMood=True,
            mood=mood_to_dto(mood),
            language=language,
        )

    return SearchResponse(query=query, songs=songs_from_rows(rows, favs),
                          total=len(rows), language=language)


EXPLORE = [
    ("made-for-you", "Made For You", "Balanced picks across the catalogue", None, None),
    ("romantic", "Romantic Hindi", "Love, in every decade", "Romantic", None),
    ("sad", "Sad & Healing", "For the heavy evenings", "Sad", None),
    ("party", "Party", "Loud, fast, no skips", "Party", None),
    ("workout", "Workout", "High tempo, high energy", "Motivational", None),
    ("peaceful", "Peaceful", "Slow and soft", "Calm", None),
    ("90s", "90s Classics", "Cassette era", "90s", None),
    ("old", "Old Hindi Gems", "Before the 80s", "Old Classic", None),
    ("devotional", "Devotional", "Bhajans and prayer", "Devotional", None),
    ("sufi", "Sufi", "Qawwali and beyond", "Sufi", None),
    ("indie", "Indie", "Outside the film industry", "Indie", None),
    ("folk", "Folk", "Regional colour", "Folk", None),
]


@router.get("/explore", response_model=list[ExploreSection])
def explore(per_section: int = Query(12, ge=4, le=24),
            language: str = Query("hi", pattern="^(hi|mr|all)$"),
            conn=Depends(get_db)):
    favs = favorite_ids(conn)
    lang_sql = "" if language == "all" else " AND s.language = ?"
    lang_args: tuple = () if language == "all" else (language,)
    out: list[ExploreSection] = []
    for key, title, subtitle, genre, _ in EXPLORE:
        if genre:
            rows = conn.execute(
                SONG_SELECT + f" WHERE s.genre = ?{lang_sql} ORDER BY s.year DESC LIMIT ?",
                (genre, *lang_args, per_section)).fetchall()
        else:
            where = "WHERE 1=1" + lang_sql
            rows = conn.execute(
                SONG_SELECT + f" {where} ORDER BY RANDOM() LIMIT ?",
                (*lang_args, per_section)).fetchall()
        if rows:
            out.append(ExploreSection(key=key, title=title, subtitle=subtitle,
                                      songs=songs_from_rows(rows, favs)))
    return out


@router.get("/explore/trending-moods")
def trending_moods(conn=Depends(get_db)) -> list[dict]:
    rows = conn.execute(
        "SELECT label, COUNT(*) AS n FROM mood_history WHERE label IS NOT NULL "
        "GROUP BY label ORDER BY n DESC LIMIT 8").fetchall()
    return [{"label": r["label"], "count": r["n"]} for r in rows]
