"""CLAP (Contrastive Language-Audio Pretraining) service.

Real path
---------
`laion/clap-htsat-unfused` via transformers. Audio previews are embedded once
during preprocessing; the user's mood text is embedded at query time and
compared by cosine similarity.

Because the public CLAP checkpoints are trained on English captions, a Hindi or
Hinglish query is first normalised into an English *audio caption* describing
how the music should sound (see `caption_for_mood`). The user's experience stays
Hindi-friendly; only the CLAP-side text is normalised.

Fallback path
-------------
When CLAP is not installed, the service falls back to a **perceptual-space
alignment**: the song side is the 6-D perceptual vector actually measured by
Librosa (energy, valence-est, danceability, acousticness, brightness, tempo) and
the text side is the same 6 dimensions predicted from the query's valence/arousal.
Cosine similarity in that shared space is a genuine audio-text comparison - just
a much shallower one than CLAP. It reports itself as `perceptual-alignment` so
the UI never claims CLAP when CLAP isn't running.
"""
from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np

from ..config import settings

log = logging.getLogger(__name__)

PERCEPTUAL_DIM = 6
CLAP_SR = 48000


@dataclass(frozen=True)
class ClapInfo:
    backend: str
    dimension: int
    is_real_model: bool


def caption_for_mood(valence: float, arousal: float, emotions: dict[str, float]) -> str:
    """Turn a mood point into an English audio caption CLAP can reason about."""
    tempo = "fast, driving" if arousal > 0.68 else "mid-tempo" if arousal > 0.38 else "slow, gentle"
    energy = "high energy, loud" if arousal > 0.68 else "moderate energy" if arousal > 0.38 else "quiet, soft"
    tone = "bright and uplifting" if valence > 0.62 else "warm and tender" if valence > 0.45 else "dark and melancholic"
    top = sorted(emotions.items(), key=lambda kv: kv[1], reverse=True)[:2]
    colour = {
        "happy": "joyful celebratory music",
        "sad": "sorrowful emotional ballad",
        "angry": "aggressive intense music",
        "romantic": "romantic love song",
        "calm": "calm relaxing ambient music",
        "lonely": "lonely introspective song",
        "motivation": "powerful motivational anthem",
        "nostalgic": "nostalgic vintage sounding song",
        "devotional": "spiritual devotional chant",
    }
    desc = " and ".join(colour.get(e, "song") for e, _ in top)
    return (f"A {tempo}, {energy} Indian Hindi Bollywood {desc}, {tone}, "
            f"with vocals, tabla and strings.")


class PerceptualBackend:
    name = "perceptual-alignment"
    is_real_model = False
    dim = PERCEPTUAL_DIM

    def embed_audio_file(self, path: str | Path, perceptual: np.ndarray | None = None) -> np.ndarray:
        if perceptual is None:
            raise ValueError("perceptual fallback needs the Librosa feature vector")
        return _unit(np.asarray(perceptual, dtype=np.float32))

    def embed_text(self, texts: Sequence[str], targets: Sequence[np.ndarray] | None = None) -> np.ndarray:
        if targets is None:
            raise ValueError("perceptual fallback needs the predicted target profile")
        return np.vstack([_unit(np.asarray(t, dtype=np.float32)) for t in targets])


class ClapBackend:
    is_real_model = True

    def __init__(self, model_name: str) -> None:
        from transformers import ClapModel, ClapProcessor  # noqa: WPS433

        self.name = model_name
        self._model = ClapModel.from_pretrained(model_name).eval()
        self._processor = ClapProcessor.from_pretrained(model_name)
        self.dim = int(self._model.config.projection_dim)

    def embed_audio_file(self, path: str | Path, perceptual: np.ndarray | None = None) -> np.ndarray:
        import librosa  # noqa: WPS433
        import torch  # noqa: WPS433

        y, _ = librosa.load(str(path), sr=CLAP_SR, mono=True, duration=30.0)
        inputs = self._processor(audios=y, sampling_rate=CLAP_SR, return_tensors="pt")
        with torch.no_grad():
            vec = self._model.get_audio_features(**inputs)[0].cpu().numpy()
        return _unit(vec.astype(np.float32))

    def embed_text(self, texts: Sequence[str], targets: Sequence[np.ndarray] | None = None) -> np.ndarray:
        import torch  # noqa: WPS433

        inputs = self._processor(text=list(texts), return_tensors="pt", padding=True, truncation=True)
        with torch.no_grad():
            vecs = self._model.get_text_features(**inputs).cpu().numpy()
        return np.vstack([_unit(v.astype(np.float32)) for v in vecs])


def _unit(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v)
    return (v / n).astype(np.float32) if n else v.astype(np.float32)


class ClapService:
    _instance: "ClapService | None" = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        self._backend = None

    @classmethod
    def instance(cls) -> "ClapService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    @property
    def backend(self):
        if self._backend is None:
            with self._lock:
                if self._backend is None:
                    self._backend = self._build()
        return self._backend

    def _build(self):
        if settings.use_real_models:
            try:
                b = ClapBackend(settings.clap_model)
                log.info("CLAP: using %s (dim=%d)", b.name, b.dim)
                return b
            except Exception as exc:  # pragma: no cover
                log.warning("CLAP unavailable (%s) - using perceptual alignment fallback", exc)
        return PerceptualBackend()

    def embed_audio(self, path: str | Path, perceptual: np.ndarray | None = None) -> np.ndarray:
        return self.backend.embed_audio_file(path, perceptual)

    def embed_mood(self, caption: str, target_profile: np.ndarray) -> np.ndarray:
        return self.backend.embed_text([caption], [target_profile])[0]

    @property
    def info(self) -> ClapInfo:
        return ClapInfo(self.backend.name, self.backend.dim, self.backend.is_real_model)


def get_clap_service() -> ClapService:
    return ClapService.instance()
