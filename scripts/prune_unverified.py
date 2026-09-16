#!/usr/bin/env python3
"""Remove songs that could not be verified against any external source.

A song with neither an iTunes preview nor LRCLIB lyrics is one of:
  * a typo or wrong credit in the catalogue,
  * a track too obscure for both services,
  * an entry that should not be there at all.

Either way it can only ever show demo audio and a placeholder cover, so it
weakens the demo. This removes those rows from the database (the catalogue
file is left untouched, so nothing is lost permanently).

    python scripts/prune_unverified.py            # show what would go
    python scripts/prune_unverified.py --apply    # actually remove them
"""
from __future__ import annotations

import argparse

from _common import banner, connect, load_excluded, save_excluded

SQL = """
SELECT id, title, artist, language, preview_kind, has_lyrics
FROM songs
WHERE preview_kind != 'preview' AND has_lyrics = 0
ORDER BY language, title
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="delete them for real")
    ap.add_argument("--force", action="store_true",
                    help="allow pruning even if it would remove most of the catalogue")
    ap.add_argument("--reset", action="store_true",
                    help="clear the exclusion list so pruned songs come back")
    args = ap.parse_args()

    if args.reset:
        save_excluded(set())
        banner("Exclusion list cleared")
        print("  Pruned songs will return on the next import_songs.py run.")
        return 0

    banner("Unverified songs (no preview AND no lyrics)")
    conn = connect()
    try:
        rows = conn.execute(SQL).fetchall()
        total = conn.execute("SELECT COUNT(*) n FROM songs").fetchone()["n"]
        if not rows:
            print("  Nothing to prune - every song has a preview or lyrics.")
            return 0

        for r in rows:
            print(f"    [{r['language']}] {r['title'][:40]:42s} {r['artist'][:28]}")
        print(f"\n  {len(rows)} of {total} songs are unverified.")

        share = len(rows) / total if total else 0
        if args.apply and share > 0.4 and not args.force:
            print(f"\n  \033[31mRefusing to prune {share:.0%} of the catalogue.\033[0m")
            print("  That usually means the fetch steps have not run yet, not that")
            print("  the songs are bad. Run the pipeline first:")
            print("    python scripts/fetch_previews.py")
            print("    python scripts/fetch_lyrics.py")
            print("  If you really meant it, add --force.")
            return 1

        if not args.apply:
            print("\n  Nothing changed. To remove them:")
            print("    python scripts/prune_unverified.py --apply")
            print("    python scripts/build_database.py")
            return 0

        ids = [r["id"] for r in rows]
        conn.executemany("DELETE FROM songs WHERE id = ?", [(i,) for i in ids])
        conn.execute("DELETE FROM songs_fts WHERE id NOT IN (SELECT id FROM songs)")
        conn.commit()

        # Remember them, so import_songs.py does not add them back next time.
        save_excluded(load_excluded() | set(ids))

        left = conn.execute("SELECT COUNT(*) n FROM songs").fetchone()["n"]
        print(f"\n  Removed {len(ids)}. {left} songs remain.")
        print(f"  Recorded in data/catalogue/excluded.json so they stay out.")
        print("\n  Now run:")
        print("    python scripts/generate_embeddings.py")
        print("    python scripts/generate_clap_embeddings.py")
        print("    python scripts/build_database.py")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
