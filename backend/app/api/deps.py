from __future__ import annotations

from typing import Iterator

from ..database import connect
from ..services.feature_store import load_feature_store


def get_db() -> Iterator:
    conn = connect()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def favorite_ids(conn) -> set[str]:
    return {r["song_id"] for r in conn.execute("SELECT song_id FROM favorites")}


SONG_SELECT = """
SELECT s.*,
       af.bpm, af.energy, af.valence AS a_valence, af.arousal AS a_arousal,
       af.danceability, af.acousticness, af.brightness,
       af.analysis_source AS audio_source,
       lf.valence AS l_valence, lf.arousal AS l_arousal, lf.primary_emotion,
       lf.secondary_emotions, lf.excerpt, lf.word_count,
       lf.happy, lf.sad, lf.angry, lf.romantic, lf.calm, lf.lonely,
       lf.motivation, lf.nostalgic, lf.devotional,
       lf.analysis_source AS lyrics_source
FROM songs s
LEFT JOIN audio_features  af ON af.song_id = s.id
LEFT JOIN lyrics_features lf ON lf.song_id = s.id
"""


def store():
    return load_feature_store()
