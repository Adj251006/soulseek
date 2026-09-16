#!/usr/bin/env python3
"""Step 5 - lyrics emotion analysis.

Transformer inference when SOULSEEK_USE_REAL_MODELS=1, multilingual lexicon
otherwise. Runs once per song; the recommendation engine only reads the result.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

from _common import banner, connect, filter_to_database, load_catalogue, progress

from app.services.lyrics import read_local_lyrics
from app.services.lyrics_emotion import get_lyrics_analyzer


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    banner("STEP 5/7  Lyrics emotion analysis")
    catalogue = filter_to_database(load_catalogue())
    analyzer = get_lyrics_analyzer()
    conn = connect()
    done = skipped = nolyrics = 0
    try:
        existing = {r["song_id"] for r in conn.execute(
            "SELECT song_id FROM lyrics_features WHERE word_count > 0")}
        for i, song in enumerate(catalogue, 1):
            if song["id"] in existing and not args.force:
                skipped += 1
                continue
            text = read_local_lyrics(song["id"])
            if not text:
                nolyrics += 1
                continue
            a = analyzer.analyze(text)
            conn.execute(
                """INSERT INTO lyrics_features
                   (song_id,lyrics,excerpt,word_count,happy,sad,angry,romantic,calm,
                    lonely,motivation,nostalgic,devotional,valence,arousal,
                    primary_emotion,secondary_emotions,analysis_source,analyzed_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(song_id) DO UPDATE SET
                     lyrics=excluded.lyrics, excerpt=excluded.excerpt,
                     word_count=excluded.word_count, happy=excluded.happy, sad=excluded.sad,
                     angry=excluded.angry, romantic=excluded.romantic, calm=excluded.calm,
                     lonely=excluded.lonely, motivation=excluded.motivation,
                     nostalgic=excluded.nostalgic, devotional=excluded.devotional,
                     valence=excluded.valence, arousal=excluded.arousal,
                     primary_emotion=excluded.primary_emotion,
                     secondary_emotions=excluded.secondary_emotions,
                     analysis_source=excluded.analysis_source,
                     analyzed_at=excluded.analyzed_at""",
                (song["id"], text, a.excerpt, a.word_count,
                 a.emotions["happy"], a.emotions["sad"], a.emotions["angry"],
                 a.emotions["romantic"], a.emotions["calm"], a.emotions["lonely"],
                 a.emotions["motivation"], a.emotions["nostalgic"], a.emotions["devotional"],
                 a.valence, a.arousal, a.primary_emotion,
                 json.dumps(a.secondary_emotions), a.source,
                 datetime.now(timezone.utc).isoformat(timespec="seconds")))
            conn.execute("UPDATE songs SET has_lyrics=1 WHERE id=?", (song["id"],))
            conn.commit()
            done += 1
            progress(i, len(catalogue),
                     f"OK  {song['title'][:30]:32s} {a.primary_emotion:11s} "
                     f"V={a.valence:.2f} A={a.arousal:.2f}")
    finally:
        conn.close()
    print(f"\n  analysed {done}, skipped {skipped}, no lyrics available {nolyrics}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
