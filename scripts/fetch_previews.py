#!/usr/bin/env python3
"""Step 2 - fetch legitimate 30s previews, artwork and duration (iTunes, keyless).

Nothing here downloads full-length commercial audio: the iTunes Search API
returns Apple's own official 30-second preview clips.

    python scripts/fetch_previews.py             # only songs missing audio
    python scripts/fetch_previews.py --force
    python scripts/fetch_previews.py --limit 20
"""
from __future__ import annotations

import argparse
import time

from _common import audio_file_for, banner, connect, load_catalogue, progress, settings

from app.services.previews import PreviewClient


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--language", choices=["hi", "mr"], help="only this language")
    ap.add_argument("--retry-missing", action="store_true",
                    help="retry songs that currently only have synthesised audio")
    ap.add_argument("--delay", type=float, default=0.25)
    args = ap.parse_args()

    banner("STEP 2/7  Fetch 30s previews + artwork (iTunes Search API)")
    settings.ensure_dirs()
    catalogue = load_catalogue()
    if args.language:
        catalogue = [c for c in catalogue if c.get("language") == args.language]
    if args.limit:
        catalogue = catalogue[:args.limit]
    print(f"  {len(catalogue)} song(s) in scope\n")

    conn = connect()
    found = missing = skipped = 0
    try:
        with PreviewClient() as client:
            for i, song in enumerate(catalogue, 1):
                existing = audio_file_for(song["id"])
                have_real = existing is not None and existing.suffix != ".wav"
                # --retry-missing revisits songs that only have synthesised audio
                if have_real and not args.force:
                    skipped += 1
                    continue
                result = client.search(song["title"], song["artist"], song.get("album"),
                                       language=song.get("language", "hi"))
                if not result.ok:
                    missing += 1
                    progress(i, len(catalogue), f"--  {song['title']}  (no preview)")
                    continue
                dest = settings.raw_audio_dir / f"{song['id']}.m4a"
                stale_wav = settings.raw_audio_dir / f"{song['id']}.wav"
                try:
                    client.download(result.preview_url, dest)
                except Exception as exc:
                    missing += 1
                    progress(i, len(catalogue), f"!!  {song['title']}  ({exc})")
                    continue
                if stale_wav.exists():
                    stale_wav.unlink()      # real preview replaces the demo tune
                conn.execute(
                    """UPDATE songs SET audio_path=?, artwork_url=?, duration_ms=?,
                           external_url=?, preview_kind='preview', has_audio=1,
                           data_source='analyzed'
                       WHERE id=?""",
                    (str(dest.relative_to(settings.project_root)), result.artwork_url,
                     result.duration_ms, result.external_url, song["id"]))
                conn.commit()
                found += 1
                progress(i, len(catalogue), f"OK  {song['title']}  ({result.score:.2f})")
                time.sleep(args.delay)
    finally:
        conn.close()

    print(f"\n  previews: {found} downloaded, {skipped} already present, {missing} unavailable")
    if missing:
        print("  Tip: run `python scripts/make_demo_audio.py` to synthesise the gaps.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
