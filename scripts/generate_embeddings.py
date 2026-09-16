#!/usr/bin/env python3
"""Step 6 - semantic embeddings for every song.

Document per song = lyrics when available, otherwise a metadata document
(title / artist / album / genre / tags / era). Songs without lyrics therefore
still participate in semantic search instead of dropping out, and the source is
recorded so the UI can say which one was used.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone

from _common import banner, connect, filter_to_database, load_catalogue, progress

from app.services.embeddings import get_embedding_service
from app.services.feature_store import vec_to_blob
from app.services.lyrics import read_local_lyrics


def document_for(song: dict, lyrics: str | None) -> tuple[str, str]:
    meta = (f"{song['title']} by {song['artist']}. "
            f"{song.get('album') or ''} {song.get('year') or ''}. "
            f"Hindi {song.get('genre') or ''} song. "
            f"Mood: {', '.join(song.get('tags') or [])}.")
    if lyrics and len(lyrics) > 80:
        return f"{meta}\n{lyrics[:4000]}", "lyrics+metadata"
    return meta, "metadata-only"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    banner("STEP 6/7  Semantic embeddings")
    svc = get_embedding_service()
    info = svc.info
    print(f"  backend: {info.backend}  dim={info.dimension}  "
          f"{'(real model)' if info.is_real_model else '(lexical fallback)'}\n")

    catalogue = filter_to_database(load_catalogue())
    conn = connect()
    try:
        existing = set()
        if not args.force:
            existing = {r["song_id"] for r in conn.execute(
                "SELECT song_id FROM embeddings WHERE lyrics_embedding IS NOT NULL "
                "AND lyrics_model = ?", (info.backend,))}

        todo = [s for s in catalogue if s["id"] not in existing]
        docs, sources = [], []
        for s in todo:
            doc, src = document_for(s, read_local_lyrics(s["id"]))
            docs.append(doc)
            sources.append(src)

        if docs:
            vecs = svc.encode(docs)
            now = datetime.now(timezone.utc).isoformat(timespec="seconds")
            for i, (song, vec, src) in enumerate(zip(todo, vecs, sources), 1):
                conn.execute(
                    """INSERT INTO embeddings (song_id,lyrics_embedding,lyrics_dim,lyrics_model,updated_at)
                       VALUES (?,?,?,?,?)
                       ON CONFLICT(song_id) DO UPDATE SET
                         lyrics_embedding=excluded.lyrics_embedding,
                         lyrics_dim=excluded.lyrics_dim,
                         lyrics_model=excluded.lyrics_model,
                         updated_at=excluded.updated_at""",
                    (song["id"], vec_to_blob(vec), int(vec.size), info.backend, now))
                if i % 20 == 0 or i == len(todo):
                    progress(i, len(todo), f"{song['title'][:30]}  [{src}]")
            conn.commit()
        print(f"\n  embedded {len(docs)} songs, {len(catalogue) - len(docs)} already current")
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
