#!/usr/bin/env python3
"""Step 7 - CLAP audio embeddings.

With the real model this embeds each 30s preview with laion/clap-htsat-unfused.
Without it, the perceptual-alignment fallback stores the 6-D Librosa perceptual
vector instead, and reports itself honestly as `perceptual-alignment`.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

import numpy as np

from _common import audio_file_for, banner, connect, filter_to_database, load_catalogue, progress

from app.services.clap import get_clap_service
from app.services.feature_store import vec_to_blob


def _perceptual_from_db(row) -> np.ndarray | None:
    if row is None or row["energy"] is None:
        return None
    bpm = row["bpm"] or 100.0
    return np.array([
        row["energy"], row["valence"], row["danceability"], row["acousticness"],
        row["brightness"], float(np.clip((bpm - 60) / 120.0, 0, 1)),
    ], dtype=np.float32)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    banner("STEP 7/7  CLAP audio embeddings")
    clap = get_clap_service()
    info = clap.info
    print(f"  backend: {info.backend}  dim={info.dimension}  "
          f"{'(real CLAP)' if info.is_real_model else '(perceptual fallback)'}\n")

    catalogue = filter_to_database(load_catalogue())
    conn = connect()
    done = skipped = missing = 0
    try:
        existing = set()
        if not args.force:
            existing = {r["song_id"] for r in conn.execute(
                "SELECT song_id FROM embeddings WHERE clap_embedding IS NOT NULL "
                "AND clap_model = ?", (info.backend,))}
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for i, song in enumerate(catalogue, 1):
            if song["id"] in existing:
                skipped += 1
                continue
            path = audio_file_for(song["id"])
            if path is None:
                missing += 1
                continue
            row = conn.execute(
                "SELECT bpm,energy,valence,danceability,acousticness,brightness "
                "FROM audio_features WHERE song_id=?", (song["id"],)).fetchone()
            perceptual = _perceptual_from_db(row)
            if perceptual is None and not info.is_real_model:
                missing += 1
                continue
            try:
                vec = clap.embed_audio(path, perceptual)
            except Exception as exc:
                missing += 1
                progress(i, len(catalogue), f"!!  {song['title']}  ({exc})")
                continue
            conn.execute(
                """INSERT INTO embeddings (song_id,clap_embedding,clap_dim,clap_model,updated_at)
                   VALUES (?,?,?,?,?)
                   ON CONFLICT(song_id) DO UPDATE SET
                     clap_embedding=excluded.clap_embedding, clap_dim=excluded.clap_dim,
                     clap_model=excluded.clap_model, updated_at=excluded.updated_at""",
                (song["id"], vec_to_blob(vec), int(vec.size), info.backend, now))
            done += 1
            if done % 20 == 0:
                progress(i, len(catalogue), song["title"][:34])
        conn.commit()
    finally:
        conn.close()
    print(f"\n  embedded {done}, skipped {skipped}, unavailable {missing}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
