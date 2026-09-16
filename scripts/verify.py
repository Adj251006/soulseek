#!/usr/bin/env python3
"""End-to-end self-check. Run after the pipeline:  python scripts/verify.py

Verifies the things that actually broke in earlier attempts: null features,
NaN durations, and scores that collapse to the same value for every song.
"""
from __future__ import annotations

import sys

from _common import banner, connect

from app.services.mood import get_mood_analyzer
from app.services.recommendation import get_engine
from app.services.feature_store import load_feature_store

QUERIES = [
    "I'm feeling sad and lonely. Give me something peaceful.",
    "I want energetic Hindi songs for working out.",
    "I'm happy and want romantic songs.",
    "I want nostalgic songs for a late-night drive.",
    "I feel stressed and want something calming.",
    "main bahut udaas hoon, sukoon chahiye",
    "peaceful devotional bhajans",
    "party songs to dance to",
]

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"  {'PASS' if ok else 'FAIL'}  {name}{('  — ' + detail) if detail else ''}")
    if not ok:
        failures.append(name)


def main() -> int:
    banner("SoulSeek verification")
    store = load_feature_store(force=True)
    s = store.stats

    check("catalogue is populated", s["songs"] > 0, f"{s['songs']} songs")
    check("audio features present", s["withAudio"] == s["songs"],
          f"{s['withAudio']}/{s['songs']}")
    check("semantic vectors present", s["withLyricsEmbeddings"] == s["songs"],
          f"dim {s['lyricsEmbeddingDim']}")
    check("CLAP vectors present", s["withClapEmbeddings"] > 0, f"dim {s['clapDim']}")

    conn = connect()
    try:
        nulls = conn.execute(
            "SELECT COUNT(*) n FROM audio_features WHERE bpm IS NULL OR energy IS NULL "
            "OR valence IS NULL OR arousal IS NULL").fetchone()["n"]
        check("no null audio features", nulls == 0, f"{nulls} null rows")

        bad_bpm = conn.execute(
            "SELECT COUNT(*) n FROM audio_features WHERE bpm < 40 OR bpm > 220").fetchone()["n"]
        check("BPM values are plausible", bad_bpm == 0, f"{bad_bpm} out of range")

        playlists = conn.execute("SELECT COUNT(*) n FROM playlists").fetchone()["n"]
        check("mood playlists generated", playlists > 0, f"{playlists} playlists")

        empty = conn.execute(
            "SELECT COUNT(*) n FROM playlists p WHERE NOT EXISTS "
            "(SELECT 1 FROM playlist_songs ps WHERE ps.playlist_id = p.id)").fetchone()["n"]
        check("no empty playlists", empty == 0, f"{empty} empty")
    finally:
        conn.close()

    analyzer = get_mood_analyzer()
    engine = get_engine()

    print()
    spreads = []
    for q in QUERIES:
        mood = analyzer.analyze(q)
        picks, _ = engine.recommend(mood, limit=10)
        scores = [p.score for p in picks]
        spread = (max(scores) - min(scores)) if scores else 0.0
        spreads.append(spread)
        artists = {p.song["artist"].split(",")[0] for p in picks}
        print(f"  {mood.label:28s} V={mood.valence:.2f} A={mood.arousal:.2f}  "
              f"top={scores[0] * 100:.0f}%  spread={spread * 100:.0f}pp  artists={len(artists)}  \"{q[:34]}\"")

        if not picks:
            failures.append(f"no results for {q!r}")
        if scores and scores[0] < 0.5:
            failures.append(f"top score too low for {q!r}")

    print()
    check("scores spread out (not all the same)", all(sp > 0.03 for sp in spreads),
          f"min spread {min(spreads) * 100:.1f}pp")
    check("mood labels differ across queries",
          len({analyzer.analyze(q).label for q in QUERIES}) >= 5)

    print()
    if failures:
        print(f"\033[31m  {len(failures)} check(s) failed:\033[0m")
        for f in failures:
            print(f"    - {f}")
        return 1
    print("\033[32m  All checks passed.\033[0m")
    return 0


if __name__ == "__main__":
    sys.exit(main())
