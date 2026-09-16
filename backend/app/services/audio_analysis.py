"""Audio feature extraction with Librosa (preprocessing-time).

Runs on the ~30 second preview stored under data/raw/audio/.

Honesty note: Librosa does NOT give you Spotify's proprietary "valence" or
"danceability". What this module produces are clearly-named *derived estimates*
computed from real signal measurements:

  energy        <- RMS loudness + spectral flux + onset density
  brightness    <- spectral centroid, normalised against the Nyquist range
  danceability  <- beat strength / pulse clarity + tempo suitability
  acousticness  <- inverse of spectral flatness + high-frequency content
  valence(est)  <- Krumhansl-Schmuckler major/minor key estimate from chroma,
                   modulated by brightness and tempo
  arousal(est)  <- energy + tempo

Every stored column that is an estimate rather than a measurement is documented
as such in schema.sql and surfaced in the UI as "derived".
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import numpy as np

log = logging.getLogger(__name__)

SR = 22050
AUDIO_EMBEDDING_DIM = 64

# Krumhansl-Schmuckler key profiles
_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
_PITCHES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


class LibrosaUnavailable(RuntimeError):
    pass


def _librosa():
    try:
        import librosa  # noqa: WPS433
        return librosa
    except ImportError as exc:  # pragma: no cover
        raise LibrosaUnavailable(
            "librosa is not installed - run `pip install -r backend/requirements.txt`"
        ) from exc


def _norm(value: float, lo: float, hi: float) -> float:
    if hi <= lo:
        return 0.0
    return float(np.clip((value - lo) / (hi - lo), 0.0, 1.0))


@dataclass
class AudioFeatures:
    bpm: float
    tempo_confidence: float
    rms_energy: float
    energy: float
    valence: float
    danceability: float
    acousticness: float
    brightness: float
    arousal: float
    spectral_centroid: float
    spectral_bandwidth: float
    spectral_rolloff: float
    zero_crossing_rate: float
    onset_rate: float
    duration: float
    key: str
    mode: str
    mfcc: list[float]
    chroma: list[float]
    spectral_contrast: list[float]
    analysis_source: str = "librosa"

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)

    def embedding(self) -> np.ndarray:
        """Compact, L2-normalised timbre/rhythm descriptor (64-d)."""
        mfcc = np.asarray(self.mfcc, dtype=np.float32)          # 40 (20 mean + 20 std)
        chroma = np.asarray(self.chroma, dtype=np.float32)      # 12
        contrast = np.asarray(self.spectral_contrast, dtype=np.float32)  # 7
        scalars = np.array([
            self.energy, self.brightness, self.danceability,
            self.acousticness, _norm(self.bpm, 50, 190),
        ], dtype=np.float32)                                    # 5
        vec = np.concatenate([
            mfcc / (np.abs(mfcc).max() + 1e-6),
            chroma, contrast / (np.abs(contrast).max() + 1e-6), scalars,
        ])
        vec = np.resize(vec, AUDIO_EMBEDDING_DIM).astype(np.float32)
        n = np.linalg.norm(vec)
        return vec / n if n else vec

    def perceptual_vector(self) -> np.ndarray:
        """The 6 dimensions the mood model also predicts (see mood.target_audio_profile)."""
        return np.array([
            self.energy, self.valence, self.danceability,
            self.acousticness, self.brightness, _norm(self.bpm, 60, 180),
        ], dtype=np.float32)


def _estimate_key(chroma_mean: np.ndarray) -> tuple[str, str, float]:
    c = chroma_mean - chroma_mean.mean()
    best = ("C", "major", -2.0)
    for i in range(12):
        rolled = np.roll(c, -i)
        for name, profile in (("major", _MAJOR), ("minor", _MINOR)):
            p = profile - profile.mean()
            denom = np.linalg.norm(rolled) * np.linalg.norm(p)
            corr = float(np.dot(rolled, p) / denom) if denom else 0.0
            if corr > best[2]:
                best = (_PITCHES[i], name, corr)
    return best


def analyze_audio_file(path: str | Path, duration: float = 30.0) -> AudioFeatures:
    librosa = _librosa()
    path = Path(path)
    y, sr = librosa.load(str(path), sr=SR, mono=True, duration=duration)
    if y.size == 0:
        raise ValueError(f"empty audio: {path}")
    y, _ = librosa.effects.trim(y, top_db=40)
    if y.size < sr:  # pad very short clips
        y = np.pad(y, (0, sr - y.size))

    dur = float(len(y) / sr)

    # --- rhythm ----------------------------------------------------------
    onset_env = librosa.onset.onset_strength(y=y, sr=sr)
    tempo, beats = librosa.beat.beat_track(onset_envelope=onset_env, sr=sr)
    bpm = float(np.atleast_1d(tempo)[0])
    if bpm < 50:
        bpm *= 2
    elif bpm > 190:
        bpm /= 2
    onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr)
    onset_rate = float(len(onsets) / max(dur, 1e-6))

    # pulse clarity: how periodic the onset envelope is
    ac = librosa.autocorrelate(onset_env, max_size=min(len(onset_env), 400))
    pulse_clarity = float(np.clip(ac[1:].max() / (ac[0] + 1e-9), 0, 1)) if ac.size > 2 else 0.0

    # --- loudness / spectrum --------------------------------------------
    rms = float(np.mean(librosa.feature.rms(y=y)))
    centroid = float(np.mean(librosa.feature.spectral_centroid(y=y, sr=sr)))
    bandwidth = float(np.mean(librosa.feature.spectral_bandwidth(y=y, sr=sr)))
    rolloff = float(np.mean(librosa.feature.spectral_rolloff(y=y, sr=sr)))
    zcr = float(np.mean(librosa.feature.zero_crossing_rate(y)))
    flatness = float(np.mean(librosa.feature.spectral_flatness(y=y)))
    flux = float(np.mean(np.diff(onset_env, prepend=onset_env[:1])[1:] ** 2)) if onset_env.size > 2 else 0.0

    mfcc_m = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20)
    mfcc = np.concatenate([mfcc_m.mean(axis=1), mfcc_m.std(axis=1)])
    chroma_mean = librosa.feature.chroma_cqt(y=y, sr=sr).mean(axis=1)
    contrast = librosa.feature.spectral_contrast(y=y, sr=sr).mean(axis=1)

    key, mode, key_corr = _estimate_key(chroma_mean)

    # --- derived perceptual estimates ------------------------------------
    energy = float(np.clip(
        0.50 * _norm(rms, 0.01, 0.18)
        + 0.30 * _norm(centroid, 700, 3600)
        + 0.20 * _norm(onset_rate, 0.8, 6.0), 0, 1))
    brightness = _norm(centroid, 500, 4000)
    danceability = float(np.clip(
        0.45 * pulse_clarity
        + 0.35 * _norm(bpm, 70, 150)
        + 0.20 * _norm(onset_rate, 1.0, 5.5), 0, 1))
    acousticness = float(np.clip(
        0.5 * (1 - _norm(flatness, 0.001, 0.06))
        + 0.3 * (1 - _norm(zcr, 0.02, 0.18))
        + 0.2 * (1 - _norm(rolloff, 1500, 7000)), 0, 1))
    mode_term = 0.70 if mode == "major" else 0.30
    valence = float(np.clip(
        0.45 * mode_term
        + 0.25 * brightness
        + 0.20 * _norm(bpm, 60, 150)
        + 0.10 * (1 - _norm(np.abs(mfcc[1]), 0, 120)), 0, 1))
    arousal = float(np.clip(0.55 * energy + 0.30 * _norm(bpm, 60, 170) + 0.15 * _norm(flux, 0, 5), 0, 1))

    return AudioFeatures(
        bpm=round(bpm, 2),
        tempo_confidence=round(pulse_clarity, 4),
        rms_energy=round(rms, 5),
        energy=round(energy, 4),
        valence=round(valence, 4),
        danceability=round(danceability, 4),
        acousticness=round(acousticness, 4),
        brightness=round(brightness, 4),
        arousal=round(arousal, 4),
        spectral_centroid=round(centroid, 2),
        spectral_bandwidth=round(bandwidth, 2),
        spectral_rolloff=round(rolloff, 2),
        zero_crossing_rate=round(zcr, 5),
        onset_rate=round(onset_rate, 3),
        duration=round(dur, 2),
        key=key,
        mode=mode,
        mfcc=[round(float(v), 4) for v in mfcc],
        chroma=[round(float(v), 4) for v in chroma_mean],
        spectral_contrast=[round(float(v), 4) for v in contrast],
        analysis_source="librosa",
    )


def waveform_peaks(path: str | Path, buckets: int = 120, duration: float = 30.0) -> list[float]:
    """Downsampled |amplitude| envelope for the UI waveform."""
    librosa = _librosa()
    y, sr = librosa.load(str(path), sr=8000, mono=True, duration=duration)
    if y.size == 0:
        return []
    chunk = max(1, len(y) // buckets)
    peaks = [float(np.abs(y[i:i + chunk]).max()) for i in range(0, len(y), chunk)][:buckets]
    top = max(peaks) or 1.0
    return [round(p / top, 4) for p in peaks]
