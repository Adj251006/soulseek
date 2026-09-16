#!/usr/bin/env python3
"""Step 3 - fetch lyrics from LRCLIB (keyless, no registration).

Duration (from step 2) is passed through because LRCLIB matches much more
accurately with it. Falls back to /api/search, then lyrics.ovh, then any .txt
you have already placed in data/raw/lyrics/.

    python scripts/fetch_lyrics.py
    python scripts/fetch_lyrics.py --force
"""
from __future__ import annotations

import argparse
import time

from _common import banner, connect, load_catalogue, progress, settings

from app.services.lyrics import LyricsClient, lyrics_path_for, save_lyrics


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    banner("STEP 3/7  Fetch lyrics (LRCLIB - no API key required)")
    settings.ensure_dirs()
    catalogue = load_catalogue()
    if args.limit:
        catalogue = catalogue[:args.limit]

    conn = connect()
    durations = {r["id"]: r["duration_ms"] for r in conn.execute("SELECT id,duration_ms FROM songs")}
    found = missing = skipped = 0
    try:
        with LyricsClient() as client:
            for i, song in enumerate(catalogue, 1):
                if lyrics_path_for(song["id"]).exists() and not args.force:
                    skipped += 1
                    continue
                ms = durations.get(song["id"])
                result = client.fetch(
                    song["id"], song["title"], song["artist"], song.get("album"),
                    int(ms / 1000) if ms else None, use_local=not args.force)
                if not result.ok:
                    missing += 1
                    progress(i, len(catalogue), f"--  {song['title']}  (no lyrics)")
                    continue
                path = save_lyrics(song["id"], result.text)
                conn.execute(
                    "UPDATE songs SET lyrics_path=?, has_lyrics=1 WHERE id=?",
                    (str(path.relative_to(settings.project_root)), song["id"]))
                conn.commit()
                found += 1
                progress(i, len(catalogue), f"OK  {song['title']}  [{result.source}]")
                time.sleep(settings.lyrics_request_delay)
    finally:
        conn.close()

    total = len(catalogue)
    print(f"\n  lyrics: {found} fetched, {skipped} already local, {missing} not found")
    print(f"  coverage: {(found + skipped) / total * 100:.0f}%")
    if missing:
        print("  Gaps are fine - those songs simply score on audio + genre signals.")
        print("  To fill one manually, drop the text at data/raw/lyrics/<song_id>.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
