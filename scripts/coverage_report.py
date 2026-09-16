#!/usr/bin/env python3
"""Which songs actually have real data? Per-language breakdown.

    python scripts/coverage_report.py

Tells you exactly which songs are still on synthesised "demo audio" and how to
retry them.
"""
from __future__ import annotations

from _common import banner, connect

ROWS = [
    ("real 30s preview", "preview_kind = 'preview'"),
    ("demo (synthesised)", "preview_kind = 'synthetic'"),
    ("album artwork", "artwork_url IS NOT NULL"),
    ("lyrics analysed", "has_lyrics = 1"),
    ("audio analysed", "has_audio = 1"),
]
NAMES = {"hi": "Hindi", "mr": "Marathi"}


def main() -> int:
    banner("Coverage report")
    conn = connect()
    try:
        langs = [r["language"] for r in conn.execute(
            "SELECT DISTINCT language FROM songs ORDER BY language")]
        totals = {l: conn.execute("SELECT COUNT(*) n FROM songs WHERE language=?",
                                  (l,)).fetchone()["n"] for l in langs}
        grand = sum(totals.values())

        print("  " + "".ljust(22) + "".join(f"{NAMES.get(l, l):>16}" for l in langs)
              + f"{'All':>16}")
        print("  " + "-" * (22 + 16 * (len(langs) + 1)))
        print("  " + "songs".ljust(22)
              + "".join(f"{totals[l]:>16}" for l in langs) + f"{grand:>16}")

        for label, where in ROWS:
            cells = []
            for l in langs:
                n = conn.execute(
                    f"SELECT COUNT(*) n FROM songs WHERE {where} AND language=?",
                    (l,)).fetchone()["n"]
                pct = (n / totals[l] * 100) if totals[l] else 0
                cells.append(f"{n:>4} ({pct:3.0f}%)")
            n_all = conn.execute(f"SELECT COUNT(*) n FROM songs WHERE {where}").fetchone()["n"]
            print("  " + label.ljust(22) + "".join(f"{c:>16}" for c in cells)
                  + f"{n_all:>4} ({n_all / grand * 100:3.0f}%)")

        missing = conn.execute(
            "SELECT title, artist, language FROM songs "
            "WHERE preview_kind != 'preview' ORDER BY language, title").fetchall()
        if missing:
            print(f"\n  {len(missing)} song(s) still on demo audio:")
            for r in missing[:30]:
                print(f"    [{r['language']}] {r['title'][:38]:40s} {r['artist'][:26]}")
            if len(missing) > 30:
                print(f"    ... and {len(missing) - 30} more")
            print("\n  Retry them (only touches songs without a real preview):")
            print("    python scripts/fetch_previews.py --retry-missing")
            print("    python scripts/analyze_audio.py --force")
            print("    python scripts/build_database.py")
        else:
            print("\n  Every song has a real 30s preview.")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
