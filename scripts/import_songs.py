#!/usr/bin/env python3
"""Step 1 - build the song catalogue JSON and load metadata into SQLite.

Source of truth is scripts/_catalogue_source.py (102 curated Hindi tracks).
You can instead point this at your own CSV:

    python scripts/import_songs.py --csv my_songs.csv

CSV columns: title,artist,album,year,genre,tags,language
             (tags = |-separated, language = hi | mr, default hi)
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json

from _common import ROOT, banner, init_db, connect, load_excluded, settings


def make_id(title: str, artist: str) -> str:
    key = f"{title.lower().strip()}|{artist.lower().strip()}"
    return hashlib.blake2b(key.encode(), digest_size=6).hexdigest()


def era_for(year: int | None) -> str:
    if not year:
        return "unknown"
    return f"{(year // 10) * 10}s"


def from_source() -> list[dict]:
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from catalogue import all_songs

    return [
        {"title": t, "artist": a, "album": al, "year": y, "genre": g,
         "tags": list(tg), "language": lang}
        for t, a, al, y, g, tg, lang in all_songs()
    ]


def from_csv(path: str) -> list[dict]:
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows.append({
                "title": row["title"].strip(),
                "artist": row["artist"].strip(),
                "album": (row.get("album") or "").strip() or None,
                "year": int(row["year"]) if row.get("year") else None,
                "genre": (row.get("genre") or "").strip() or None,
                "tags": [t.strip() for t in (row.get("tags") or "").split("|") if t.strip()],
                "language": (row.get("language") or "hi").strip() or "hi",
            })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", help="import from a CSV instead of the bundled catalogue")
    args = ap.parse_args()

    banner("STEP 1/7  Import songs -> catalogue + SQLite")
    settings.ensure_dirs()
    init_db()

    raw = from_csv(args.csv) if args.csv else from_source()
    excluded = load_excluded()
    catalogue = []
    for item in raw:
        sid = make_id(item["title"], item["artist"])
        if sid in excluded:
            continue          # permanently pruned - do not resurrect
        catalogue.append({**item, "id": sid, "era": era_for(item["year"]),
                          "language": item.get("language", "hi")})

    settings.catalogue_path.write_text(
        json.dumps(catalogue, ensure_ascii=False, indent=2), encoding="utf-8")

    conn = connect()
    try:
        for s in catalogue:
            conn.execute(
                """INSERT INTO songs (id,title,artist,album,year,genre,tags,language,era)
                   VALUES (?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET
                     title=excluded.title, artist=excluded.artist, album=excluded.album,
                     year=excluded.year, genre=excluded.genre, tags=excluded.tags,
                     era=excluded.era, language=excluded.language""",
                (s["id"], s["title"], s["artist"], s["album"], s["year"], s["genre"],
                 json.dumps(s["tags"]), s["language"], s["era"]))
        # Songs removed from the catalogue must leave the database too.
        # Without this, deleted/renamed entries lingered forever and kept
        # showing up as "demo audio" rows that no longer had a source.
        keep = {s["id"] for s in catalogue}
        stale = [r["id"] for r in conn.execute("SELECT id FROM songs")
                 if r["id"] not in keep]
        if stale:
            titles = conn.execute(
                "SELECT title FROM songs WHERE id IN (%s)"
                % ",".join("?" * len(stale)), stale).fetchall()
            conn.executemany("DELETE FROM songs WHERE id = ?", [(i,) for i in stale])
            print(f"\n  Removed {len(stale)} song(s) no longer in the catalogue:")
            for t in titles[:12]:
                print(f"    - {t['title']}")
            if len(titles) > 12:
                print(f"    ... and {len(titles) - 12} more")

        conn.execute("DELETE FROM songs_fts")
        conn.executemany(
            "INSERT INTO songs_fts (id,title,artist,album,genre,tags) VALUES (?,?,?,?,?,?)",
            [(s["id"], s["title"], s["artist"], s["album"] or "", s["genre"] or "",
              " ".join(s["tags"])) for s in catalogue])
        conn.commit()
    finally:
        conn.close()

    from collections import Counter
    by_lang = Counter(s["language"] for s in catalogue)
    if excluded:
        print(f"\n  Skipped {len(excluded)} permanently excluded song(s) "
              f"(see data/catalogue/excluded.json)")
    print(f"\n  Imported {len(catalogue)} songs -> {settings.catalogue_path.relative_to(ROOT)}")
    for lang, n in by_lang.most_common():
        print(f"    {lang}: {n}")
    print(f"  Database: {settings.database_path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
