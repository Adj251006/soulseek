#!/usr/bin/env python3
"""Final step - rebuild derived tables, generate mood playlists, verify integrity.

This is what makes the database 'ready to serve': it refreshes the FTS index,
regenerates the auto mood playlists from the analysed features, and prints a
health report so you can see exactly which signals are populated.
"""
from __future__ import annotations

import json

import numpy as np

from _common import banner, connect, settings

from app.services.feature_store import load_feature_store
from app.services.mood import get_mood_analyzer
from app.services.recommendation import RecommendationEngine

GENERATED_PLAYLISTS = [
    ("Midnight Calm", "Quiet Hindi songs for late nights", "calm",
     "peaceful calm slow Hindi songs for a quiet late night", 12),
    ("Healing Hindi", "Songs that sit with you and slowly lift you", "sad",
     "sad songs that gently heal and make me feel better", 15),
    ("Main Character Energy", "Walk out of the house like this", "motivation",
     "confident powerful energetic Hindi songs that pump me up", 12),
    ("90s Nostalgia", "Cassette-era Hindi", "nostalgic",
     "nostalgic old classic Hindi songs full of memories", 15),
    ("Dil Se", "Hindi love, all of it", "romantic",
     "beautiful romantic Hindi love songs", 15),
    ("Sunday Bhakti", "Devotional and Sufi calm", "devotional",
     "peaceful devotional spiritual bhajan and sufi Hindi music", 10),
    ("Shaadi Floor", "Hindi party, no skips", "party",
     "high energy Hindi party dance songs", 14),
    ("Rainy Window", "Soft, slow and a little sad", "calm",
     "soft slow rainy day Hindi songs, a little sad and very calm", 12),
]


def main() -> int:
    banner("FINAL  Rebuild indexes, generate mood playlists, health check")
    conn = connect()
    try:
        # --- FTS refresh --------------------------------------------------
        conn.execute("DELETE FROM songs_fts")
        conn.executemany(
            "INSERT INTO songs_fts (id,title,artist,album,genre,tags) VALUES (?,?,?,?,?,?)",
            [(r["id"], r["title"], r["artist"], r["album"] or "", r["genre"] or "",
              " ".join(json.loads(r["tags"] or "[]")))
             for r in conn.execute("SELECT id,title,artist,album,genre,tags FROM songs")])

        # --- flags stay truthful -----------------------------------------
        conn.execute("""UPDATE songs SET has_lyrics =
            (SELECT COUNT(*) > 0 FROM lyrics_features lf
             WHERE lf.song_id = songs.id AND lf.word_count > 0)""")
        conn.execute("""UPDATE songs SET has_audio =
            (SELECT COUNT(*) > 0 FROM audio_features af WHERE af.song_id = songs.id)""")
        conn.commit()
    finally:
        conn.close()

    store = load_feature_store(force=True)
    engine = RecommendationEngine(store)
    analyzer = get_mood_analyzer()

    conn = connect()
    try:
        conn.execute("DELETE FROM playlist_songs WHERE playlist_id IN "
                     "(SELECT id FROM playlists WHERE is_generated = 1)")
        conn.execute("DELETE FROM playlists WHERE is_generated = 1")
        for name, desc, mood_key, query, size in GENERATED_PLAYLISTS:
            mood = analyzer.analyze(query)
            picks, _ = engine.recommend(mood, limit=size, max_per_artist=2)
            if not picks:
                continue
            cur = conn.execute(
                "INSERT INTO playlists (name,description,cover_mood,is_generated) VALUES (?,?,?,1)",
                (name, desc, mood_key))
            pid = cur.lastrowid
            conn.executemany(
                "INSERT INTO playlist_songs (playlist_id,song_id,position) VALUES (?,?,?)",
                [(pid, p.song["id"], i) for i, p in enumerate(picks)])
            print(f"  playlist  {name:24s} {len(picks):2d} songs")
        conn.execute("INSERT INTO meta (key,value) VALUES ('built_at', datetime('now')) "
                     "ON CONFLICT(key) DO UPDATE SET value=excluded.value")
        conn.commit()
    finally:
        conn.close()

    s = store.stats
    print(f"\n  \033[1mHealth report\033[0m")
    print(f"    songs in catalogue      {s['songs']}")
    print(f"    with audio features     {s['withAudio']}")
    print(f"    with lyrics analysed    {s['withLyrics']}")
    print(f"    with semantic vectors   {s['withLyricsEmbeddings']}  (dim {s['lyricsEmbeddingDim']})")
    print(f"    with CLAP vectors       {s['withClapEmbeddings']}  (dim {s['clapDim']})")

    # --- smoke test: does scoring actually spread out? --------------------
    mood = analyzer.analyze("I'm feeling sad and lonely, I want something peaceful")
    picks, meta = engine.recommend(mood, limit=5)
    scores = [p.score for p in picks]
    print(f"\n  Smoke test  \"{mood.query}\"")
    print(f"    mood -> {mood.label}  V={mood.valence:.2f} A={mood.arousal:.2f}")
    for p in picks:
        print(f"    {p.score * 100:5.1f}%  {p.song['title'][:32]:34s} {p.song['artist'][:24]}")
    if scores and max(scores) - min(scores) < 0.02:
        print("    \033[31mWARNING: scores are not spreading - check the pipeline\033[0m")
        return 1
    print("\n  Database is ready. Start the API with:  python backend/main.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
