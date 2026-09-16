#!/usr/bin/env python3
"""Pre-flight check: how much of the catalogue do LRCLIB and iTunes actually cover?

Run this BEFORE the full pipeline. It downloads nothing - it just asks both
APIs whether a match exists, and prints the real numbers.

    python scripts/test_coverage.py            # all 102 songs (~60s)
    python scripts/test_coverage.py --limit 25 # quick sample
"""
from __future__ import annotations

import argparse
import time
from collections import Counter

from _common import banner, load_catalogue

from app.services.lyrics import LyricsClient
from app.services.previews import PreviewClient


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    banner("COVERAGE CHECK  -  LRCLIB lyrics + iTunes previews")
    catalogue = load_catalogue()
    if args.limit:
        catalogue = catalogue[::max(1, len(catalogue) // args.limit)][:args.limit]

    lyr_ok = prev_ok = 0
    no_lyrics, no_preview = [], []
    by_genre: Counter = Counter()
    genre_total: Counter = Counter()

    with LyricsClient() as lc, PreviewClient() as pc:
        for i, s in enumerate(catalogue, 1):
            genre_total[s["genre"]] += 1
            pr = pc.search(s["title"], s["artist"], s.get("album"))
            dur = int(pr.duration_ms / 1000) if pr.duration_ms else None
            lr = lc.fetch(s["id"], s["title"], s["artist"], s.get("album"), dur, use_local=False)
            lyr_ok += lr.ok
            prev_ok += pr.ok
            if lr.ok:
                by_genre[s["genre"]] += 1
            else:
                no_lyrics.append(s["title"])
            if not pr.ok:
                no_preview.append(s["title"])
            flag = f"{'L' if lr.ok else '-'}{'A' if pr.ok else '-'}"
            print(f"  [{i:3d}/{len(catalogue)}] {flag}  {s['title'][:40]:42s} {s['genre']}")
            time.sleep(0.2)

    n = len(catalogue)
    print(f"\n  LRCLIB lyrics   : {lyr_ok:3d}/{n}  ({lyr_ok / n * 100:.0f}%)")
    print(f"  iTunes previews : {prev_ok:3d}/{n}  ({prev_ok / n * 100:.0f}%)")
    print("\n  Lyrics coverage by genre:")
    for genre, total in genre_total.most_common():
        print(f"    {genre:14s} {by_genre[genre]:2d}/{total}")
    if no_lyrics:
        print(f"\n  Missing lyrics ({len(no_lyrics)}): " + ", ".join(no_lyrics[:15]))
    if no_preview:
        print(f"  Missing previews ({len(no_preview)}): " + ", ".join(no_preview[:15]))
    print("\n  Nothing was downloaded. Run scripts/run_pipeline.py to build for real.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
