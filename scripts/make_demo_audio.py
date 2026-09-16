#!/usr/bin/env python3
"""Generate REAL (synthesised) 30-second preview audio for demo mode.

Why this exists
---------------
SoulSeek's audio pipeline analyses actual waveforms. When you have not run
`fetch_previews.py` (no internet, or a song has no iTunes preview), there is
nothing for Librosa to analyse. Rather than inventing fake numbers, this script
*synthesises* a genuine 30s audio clip per song - chords, bass, percussion,
melody, reverb - whose musical character is driven by the song's catalogue tags.

Librosa then measures that audio for real. Every such song is marked
`preview_kind='synthetic'` in the database and the UI labels it clearly, so no
one mistakes it for the actual recording.

Usage:
    python scripts/make_demo_audio.py              # only songs with no audio
    python scripts/make_demo_audio.py --force      # regenerate everything
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings  # noqa: E402

SR = 22050
DURATION = 30.0

# tag -> (bpm, mode, brightness 0..1, percussion 0..1, density 0..1)
TAG_STYLE = {
    "party":        (128, "major", 0.85, 0.95, 0.9),
    "dance":        (122, "major", 0.80, 0.90, 0.85),
    "energetic":    (132, "major", 0.85, 0.90, 0.9),
    "motivational": (130, "major", 0.78, 0.88, 0.85),
    "happy":        (112, "major", 0.72, 0.70, 0.7),
    "folk":         (108, "major", 0.68, 0.75, 0.75),
    "patriotic":    (100, "major", 0.70, 0.70, 0.75),
    "romantic":     (92,  "major", 0.55, 0.45, 0.55),
    "nostalgic":    (86,  "minor", 0.45, 0.40, 0.5),
    "indie":        (90,  "minor", 0.50, 0.45, 0.45),
    "devotional":   (74,  "major", 0.42, 0.35, 0.45),
    "sufi":         (80,  "minor", 0.50, 0.50, 0.6),
    "calm":         (72,  "major", 0.35, 0.25, 0.35),
    "sad":          (70,  "minor", 0.32, 0.25, 0.35),
    "lonely":       (66,  "minor", 0.28, 0.20, 0.3),
    "breakup":      (74,  "minor", 0.38, 0.35, 0.4),
    "angry":        (140, "minor", 0.88, 0.95, 0.9),
}

MAJOR_SCALE = [0, 2, 4, 5, 7, 9, 11]
MINOR_SCALE = [0, 2, 3, 5, 7, 8, 10]
MAJOR_CHORDS = [[0, 4, 7], [5, 9, 12], [7, 11, 14], [2, 5, 9]]
MINOR_CHORDS = [[0, 3, 7], [5, 8, 12], [3, 7, 10], [8, 12, 15]]


def _style(tags: list[str]) -> tuple[float, str, float, float, float]:
    known = [TAG_STYLE[t] for t in tags if t in TAG_STYLE]
    if not known:
        known = [TAG_STYLE["calm"]]
    bpm = float(np.mean([k[0] for k in known]))
    modes = [k[1] for k in known]
    mode = max(set(modes), key=modes.count)
    bright = float(np.mean([k[2] for k in known]))
    perc = float(np.mean([k[3] for k in known]))
    dens = float(np.mean([k[4] for k in known]))
    return bpm, mode, bright, perc, dens


def _midi(note: int) -> float:
    return 440.0 * (2 ** ((note - 69) / 12))


def _tone(freq: float, dur: float, rng, brightness: float, harmonics: int = 6) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    wave = np.zeros(n, dtype=np.float32)
    for h in range(1, harmonics + 1):
        amp = (1.0 / h) * (brightness ** (h - 1) + 0.15)
        wave += amp * np.sin(2 * np.pi * freq * h * t + rng.uniform(0, 2 * np.pi))
    env = np.exp(-t * (1.6 + 2.5 * (1 - brightness)))
    attack = int(0.01 * SR)
    env[:attack] *= np.linspace(0, 1, attack)
    return (wave * env).astype(np.float32)


def _kick(dur: float) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 110 * np.exp(-t * 28) + 42
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 16)).astype(np.float32)


def _hat(dur: float, rng) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    return (rng.standard_normal(n) * np.exp(-t * 90) * 0.35).astype(np.float32)


def _reverb(x: np.ndarray, amount: float, rng) -> np.ndarray:
    n = int(0.35 * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / (0.10 * SR))
    wet = np.convolve(x, ir, mode="same")
    wet /= (np.abs(wet).max() + 1e-9)
    return ((1 - amount) * x + amount * wet).astype(np.float32)


def synthesize(song_id: str, tags: list[str]) -> np.ndarray:
    seed = int(hashlib.blake2b(song_id.encode(), digest_size=4).hexdigest(), 16)
    rng = np.random.default_rng(seed)
    bpm, mode, brightness, perc, density = _style(tags)
    bpm *= rng.uniform(0.96, 1.04)

    beat = 60.0 / bpm
    total = int(DURATION * SR)
    out = np.zeros(total + SR, dtype=np.float32)

    root = 48 + int(rng.integers(0, 12))
    scale = MAJOR_SCALE if mode == "major" else MINOR_SCALE
    chords = MAJOR_CHORDS if mode == "major" else MINOR_CHORDS

    n_beats = int(DURATION / beat)
    for b in range(n_beats):
        pos = int(b * beat * SR)
        bar = b // 4
        chord = chords[bar % len(chords)]

        # chord pad every bar
        if b % 4 == 0:
            for interval in chord:
                tone = _tone(_midi(root + 12 + interval), beat * 4, rng, brightness * 0.8, 5)
                end = min(len(out), pos + len(tone))
                out[pos:end] += 0.16 * tone[:end - pos]
            bass = _tone(_midi(root - 12 + chord[0]), beat * 2, rng, 0.25, 3)
            end = min(len(out), pos + len(bass))
            out[pos:end] += 0.30 * bass[:end - pos]

        # percussion
        if perc > 0.2:
            k = _kick(0.28)
            end = min(len(out), pos + len(k))
            out[pos:end] += (0.30 * perc) * k[:end - pos]
            if perc > 0.5:
                h = _hat(0.09, rng)
                half = pos + int(beat * SR / 2)
                end = min(len(out), half + len(h))
                if half < len(out):
                    out[half:end] += (0.5 * perc) * h[:end - half]

        # melody
        if rng.random() < density:
            step = scale[int(rng.integers(0, len(scale)))]
            octave = 12 * int(rng.integers(1, 3))
            note = _tone(_midi(root + octave + step), beat * rng.uniform(0.5, 1.4), rng, brightness)
            end = min(len(out), pos + len(note))
            out[pos:end] += 0.22 * note[:end - pos]

    out = out[:total]
    out = _reverb(out, 0.35 - 0.2 * perc, rng)
    peak = np.abs(out).max()
    if peak:
        out = out / peak * 0.85
    return out.astype(np.float32)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="regenerate even if audio exists")
    args = ap.parse_args()

    settings.ensure_dirs()
    catalogue = json.loads(settings.catalogue_path.read_text(encoding="utf-8"))
    made = skipped = 0
    for song in catalogue:
        target = settings.raw_audio_dir / f"{song['id']}.wav"
        real = list(settings.raw_audio_dir.glob(f"{song['id']}.m4a")) + \
               list(settings.raw_audio_dir.glob(f"{song['id']}.mp3"))
        if real and not args.force:
            skipped += 1
            continue
        if target.exists() and not args.force:
            skipped += 1
            continue
        audio = synthesize(song["id"], song.get("tags", []))
        sf.write(target, audio, SR)
        made += 1
        print(f"  synth {song['id']}  {song['title'][:34]:36s} -> {target.name}")
    print(f"\nSynthesised {made} preview(s), skipped {skipped}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
