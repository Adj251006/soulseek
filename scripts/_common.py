"""Shared bootstrap for every pipeline script."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings  # noqa: E402,F401
from app.database import connect, init_db  # noqa: E402,F401


def load_catalogue() -> list[dict]:
    if not settings.catalogue_path.exists():
        raise SystemExit(
            f"Catalogue not found at {settings.catalogue_path}\n"
            "Run:  python scripts/import_songs.py")
    return json.loads(settings.catalogue_path.read_text(encoding="utf-8"))


def load_excluded() -> set[str]:
    """Song ids permanently excluded by prune_unverified.py.

    Kept in a file rather than only in the database, because import_songs.py
    rebuilds the songs table from the catalogue and would otherwise resurrect
    every pruned song on the next run.
    """
    if not settings.excluded_path.exists():
        return set()
    try:
        data = json.loads(settings.excluded_path.read_text(encoding="utf-8"))
        return set(data.get("ids", []))
    except (ValueError, OSError):
        return set()


def save_excluded(ids: set[str]) -> None:
    settings.excluded_path.parent.mkdir(parents=True, exist_ok=True)
    settings.excluded_path.write_text(
        json.dumps({"ids": sorted(ids)}, indent=2), encoding="utf-8")


def filter_to_database(catalogue: list[dict]) -> list[dict]:
    """Keep only catalogue entries that still exist in the songs table.

    prune_unverified.py can delete rows, and every feature table has a foreign
    key to songs(id). Without this filter the analysis scripts tried to write
    features for deleted songs and failed with an IntegrityError.
    """
    conn = connect()
    try:
        alive = {r["id"] for r in conn.execute("SELECT id FROM songs")}
    finally:
        conn.close()
    kept = [s for s in catalogue if s["id"] in alive]
    dropped = len(catalogue) - len(kept)
    if dropped:
        print(f"  ({dropped} catalogue entr{'y' if dropped == 1 else 'ies'} "
              f"not in the database - skipping)")
    return kept


def audio_file_for(song_id: str) -> Path | None:
    for ext in (".m4a", ".mp3", ".wav", ".ogg", ".flac"):
        p = settings.raw_audio_dir / f"{song_id}{ext}"
        if p.exists():
            return p
    return None


def banner(title: str) -> None:
    print(f"\n\033[1m{'=' * 66}\n{title}\n{'=' * 66}\033[0m")


def progress(i: int, total: int, label: str) -> None:
    pct = (i / total) * 100 if total else 0
    print(f"  [{i:3d}/{total}] {pct:5.1f}%  {label[:78]}")
