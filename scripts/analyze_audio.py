#!/usr/bin/env python3
"""Step 4 - Librosa audio analysis of every local preview.

Measured:   BPM, RMS energy, spectral centroid/bandwidth/rolloff, ZCR,
            spectral flatness/contrast, MFCC(20 mean + 20 std), chroma, onsets,
            musical key + mode (Krumhansl-Schmuckler).
Derived:    energy, brightness, danceability, acousticness, valence(est),
            arousal(est) - all documented as estimates, never presented as
            Spotify's proprietary values.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone

import numpy as np

from _common import audio_file_for, banner, connect, filter_to_database, load_catalogue, progress, settings

from app.services.audio_analysis import analyze_audio_file
from app.services.feature_store import vec_to_blob


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    banner("STEP 4/7  Audio analysis (Librosa)")
    catalogue = filter_to_database(load_catalogue())
    conn = connect()
    done = failed = skipped = 0
    try:
        existing = {r["song_id"] for r in conn.execute("SELECT song_id FROM audio_features")}
        for i, song in enumerate(catalogue, 1):
            if song["id"] in existing and not args.force:
                skipped += 1
                continue
            path = audio_file_for(song["id"])
            if path is None:
                continue
            try:
                f = analyze_audio_file(path)
            except Exception as exc:
                failed += 1
                progress(i, len(catalogue), f"!!  {song['title']}  ({exc})")
                continue
            conn.execute(
                """INSERT INTO audio_features
                   (song_id,bpm,tempo_confidence,rms_energy,energy,valence,danceability,
                    acousticness,brightness,spectral_centroid,spectral_bandwidth,
                    spectral_rolloff,zero_crossing_rate,onset_rate,mfcc,chroma,
                    spectral_contrast,arousal,analysis_source,analyzed_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(song_id) DO UPDATE SET
                     bpm=excluded.bpm, tempo_confidence=excluded.tempo_confidence,
                     rms_energy=excluded.rms_energy, energy=excluded.energy,
                     valence=excluded.valence, danceability=excluded.danceability,
                     acousticness=excluded.acousticness, brightness=excluded.brightness,
                     spectral_centroid=excluded.spectral_centroid,
                     spectral_bandwidth=excluded.spectral_bandwidth,
                     spectral_rolloff=excluded.spectral_rolloff,
                     zero_crossing_rate=excluded.zero_crossing_rate,
                     onset_rate=excluded.onset_rate, mfcc=excluded.mfcc,
                     chroma=excluded.chroma, spectral_contrast=excluded.spectral_contrast,
                     arousal=excluded.arousal, analysis_source=excluded.analysis_source,
                     analyzed_at=excluded.analyzed_at""",
                (song["id"], f.bpm, f.tempo_confidence, f.rms_energy, f.energy, f.valence,
                 f.danceability, f.acousticness, f.brightness, f.spectral_centroid,
                 f.spectral_bandwidth, f.spectral_rolloff, f.zero_crossing_rate,
                 f.onset_rate, json.dumps(f.mfcc), json.dumps(f.chroma),
                 json.dumps(f.spectral_contrast), f.arousal, f.analysis_source,
                 datetime.now(timezone.utc).isoformat(timespec="seconds")))
            kind = "synthetic" if path.suffix == ".wav" else "preview"
            conn.execute(
                "UPDATE songs SET has_audio=1, audio_path=?, preview_kind=? WHERE id=?",
                (str(path.relative_to(settings.project_root)), kind, song["id"]))
            # cache the compact audio descriptor for later use
            emb = f.embedding()
            conn.execute(
                """INSERT INTO embeddings (song_id,audio_embedding,audio_dim,updated_at)
                   VALUES (?,?,?,?)
                   ON CONFLICT(song_id) DO UPDATE SET
                     audio_embedding=excluded.audio_embedding,
                     audio_dim=excluded.audio_dim, updated_at=excluded.updated_at""",
                (song["id"], vec_to_blob(emb), int(emb.size),
                 datetime.now(timezone.utc).isoformat(timespec="seconds")))
            conn.commit()
            done += 1
            progress(i, len(catalogue),
                     f"OK  {song['title'][:28]:30s} {f.bpm:5.1f}bpm  E={f.energy:.2f} "
                     f"V={f.valence:.2f} {f.key}{'m' if f.mode == 'minor' else ''}")
    finally:
        conn.close()
    print(f"\n  analysed {done}, skipped {skipped}, failed {failed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
