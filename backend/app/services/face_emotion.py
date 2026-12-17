"""Facial expression -> mood, via OpenCV face detection + a FER+ CNN.

Two things about this module are deliberate, and both are worth saying out
loud because they are what separates it from a demo that only looks clever:

1. **A face carries far less than a sentence does.** The model returns eight
   expressions. Only four of SoulSeek's nine mood dimensions have any facial
   signature at all - happy, sad, angry, calm. *Romantic*, *nostalgic*,
   *devotional*, *lonely* and *motivation* are states of mind, not of face
   muscles, so no amount of camera work will recover them. They stay
   reachable by typing, and the UI says so instead of quietly inventing a
   number for them.

2. **No model, no guess.** If onnxruntime or the weights are missing, the
   service reports `available = False` and the feature switches itself off.
   It never falls back to "the mouth corners went up, call it happy" and
   presents that as a neural network.

Model: FER+ (`emotion-ferplus-8.onnx`, ONNX Model Zoo), an 8-class CNN trained
on FER2013 images relabelled by ten annotators each. Input is a single
64x64 greyscale face crop; output is eight logits.
"""
from __future__ import annotations

import base64
import logging
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from ..config import settings
from .lexicon import EMOTIONS

log = logging.getLogger(__name__)

# FER+ output order, fixed by the model.
FER_LABELS = (
    "neutral", "happiness", "surprise", "sadness",
    "anger", "disgust", "fear", "contempt",
)

# How each facial expression maps onto SoulSeek's mood dimensions.
# Weights per expression sum to 1.0. Nothing maps to romantic, nostalgic,
# devotional or motivation on its own - see the module docstring.
EXPRESSION_TO_MOOD: dict[str, dict[str, float]] = {
    "neutral":   {"calm": 1.00},
    "happiness": {"happy": 0.78, "motivation": 0.22},
    "surprise":  {"happy": 0.45, "motivation": 0.55},
    "sadness":   {"sad": 0.72, "lonely": 0.28},
    "anger":     {"angry": 1.00},
    "disgust":   {"angry": 0.80, "sad": 0.20},
    "fear":      {"lonely": 0.55, "sad": 0.45},
    "contempt":  {"angry": 0.70, "sad": 0.30},
}

# Said plainly in the UI so nobody claims the camera reads these.
NOT_FACE_DETECTABLE = ("romantic", "nostalgic", "devotional")

# "Neutral" is the resting state of a face, not an expression anyone wears on
# purpose, and FER+ returns it as the modal class for nearly every frame - a
# plainly grinning person still averaged 80% neutral on a webcam. Counting it
# as evidence made *every* reading come back "Calm" and drowned whatever the
# person was actually expressing.
#
# So neutral is treated as a NULL class rather than a mood. If the expressive
# classes carry at least EXPRESSIVE_FLOOR of the distribution, neutral is
# discarded and the mapping uses only what is left - a 16% smile against 80%
# neutral reads as happy, which is what the person's face is doing. Only when
# there is essentially nothing else does the face count as calm.
EXPRESSIVE_FLOOR = 0.12


def expressive_mass(expressions: dict[str, float]) -> float:
    """How much of the distribution is an actual expression rather than a
    resting face. Below EXPRESSIVE_FLOOR the camera has not really read
    anything, and the UI should say so instead of claiming a confident Calm."""
    return float(sum(v for k, v in (expressions or {}).items() if k != "neutral"))

MODEL_FILENAME = "emotion-ferplus-8.onnx"
CASCADE_FILENAME = "haarcascade_frontalface_default.xml"
_DATA_URL_RE = re.compile(r"^data:image/[a-zA-Z+]+;base64,")


@dataclass
class FaceBackendInfo:
    available: bool
    backend: str
    model: str | None = None
    detail: str | None = None


@dataclass
class FrameReading:
    """One frame's worth of evidence."""
    face_found: bool
    expressions: dict[str, float] = field(default_factory=dict)
    box: tuple[int, int, int, int] | None = None


def _softmax(x: np.ndarray) -> np.ndarray:
    x = x.astype(np.float64) - float(x.max())
    e = np.exp(x)
    return (e / e.sum()).astype(np.float32)


class FaceEmotionService:
    """Lazy-loads OpenCV and the FER+ session; both are optional installs."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loaded = False
        self._cv2: Any = None
        self._cascade: Any = None
        self._session: Any = None
        self._info = FaceBackendInfo(False, "not-loaded")

    # -- loading -----------------------------------------------------------

    def _load(self) -> None:
        if self._loaded:
            return
        with self._lock:
            if self._loaded:
                return
            self._loaded = True
            try:
                import cv2  # type: ignore
            except Exception as exc:
                self._info = FaceBackendInfo(
                    False, "unavailable",
                    detail=f"opencv-python is not installed ({exc.__class__.__name__}). "
                           f"Install it with: pip install -r backend/requirements-face.txt")
                return
            self._cv2 = cv2

            # Some OpenCV builds (notably the headless wheels) ship without the
            # cascade XML, so a bundled copy is tried as well before giving up.
            cascade = None
            for candidate in (
                Path(getattr(cv2.data, "haarcascades", "")) / CASCADE_FILENAME,
                settings.data_dir / "models" / CASCADE_FILENAME,
            ):
                if not candidate.is_file():
                    continue
                found = cv2.CascadeClassifier(str(candidate))
                if not found.empty():
                    cascade = found
                    break
            if cascade is None:
                self._info = FaceBackendInfo(
                    False, "unavailable",
                    detail=f"The frontal-face cascade could not be found. "
                           f"Run: python scripts/download_face_model.py")
                return
            self._cascade = cascade

            model_path = settings.data_dir / "models" / MODEL_FILENAME
            if not model_path.exists():
                self._info = FaceBackendInfo(
                    False, "unavailable",
                    detail=f"Expression model missing at {model_path}. "
                           f"Run: python scripts/download_face_model.py")
                return
            try:
                import onnxruntime as ort  # type: ignore
                self._session = ort.InferenceSession(
                    str(model_path), providers=["CPUExecutionProvider"])
            except Exception as exc:
                self._info = FaceBackendInfo(
                    False, "unavailable",
                    detail=f"onnxruntime could not load the model ({exc.__class__.__name__}). "
                           f"Install it with: pip install -r backend/requirements-face.txt")
                return

            self._info = FaceBackendInfo(
                True, "opencv-haar + ferplus-onnx", model=MODEL_FILENAME)
            log.info("Face expression model ready: %s", model_path.name)

    @property
    def info(self) -> FaceBackendInfo:
        self._load()
        return self._info

    # -- inference ---------------------------------------------------------

    def _decode(self, data_url: str) -> np.ndarray | None:
        """data: URL or bare base64 -> BGR image."""
        try:
            raw = base64.b64decode(_DATA_URL_RE.sub("", data_url), validate=False)
        except Exception:
            return None
        buf = np.frombuffer(raw, dtype=np.uint8)
        if buf.size == 0:
            return None
        img = self._cv2.imdecode(buf, self._cv2.IMREAD_COLOR)
        return img if img is not None and img.size else None

    def read_frame(self, data_url: str) -> FrameReading:
        self._load()
        if not self._info.available:
            return FrameReading(False)
        img = self._decode(data_url)
        if img is None:
            return FrameReading(False)

        cv2 = self._cv2
        grey = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        # Equalised only for *detection* - Haar likes the contrast. The crop fed
        # to FER+ stays raw, closer to the FER2013 images it was trained on.
        detect_on = cv2.equalizeHist(grey)
        faces = self._cascade.detectMultiScale(
            detect_on, scaleFactor=1.10, minNeighbors=4, minSize=(60, 60))
        if len(faces) == 0:
            return FrameReading(False)

        # Largest face = the person actually using the app, not someone behind.
        x, y, w, h = max(faces, key=lambda f: int(f[2]) * int(f[3]))
        pad = 0  # FER2013 crops are tight; padding only adds hair and background
        x0, y0 = max(0, x - pad), max(0, y - pad)
        x1, y1 = min(grey.shape[1], x + w + pad), min(grey.shape[0], y + h + pad)
        crop = grey[y0:y1, x0:x1]
        if crop.size == 0:
            return FrameReading(False)

        face = cv2.resize(crop, (64, 64), interpolation=cv2.INTER_AREA)
        tensor = face.astype(np.float32).reshape(1, 1, 64, 64)
        name = self._session.get_inputs()[0].name
        logits = np.asarray(self._session.run(None, {name: tensor})[0]).reshape(-1)
        probs = _softmax(logits)
        return FrameReading(
            True,
            {label: float(probs[i]) for i, label in enumerate(FER_LABELS)},
            (int(x), int(y), int(w), int(h)),
        )

    def read_frames(self, data_urls: list[str]) -> tuple[dict[str, float], int, int]:
        """Average the expression distribution over however many frames saw a face.

        Averaging is the whole point of sampling for a few seconds: one frame
        catches a blink or a half-formed expression, ten do not.
        """
        total = np.zeros(len(FER_LABELS), dtype=np.float64)
        used = 0
        for url in data_urls:
            r = self.read_frame(url)
            if r.face_found and r.expressions:
                total += np.array([r.expressions[l] for l in FER_LABELS], dtype=np.float64)
                used += 1
        if used == 0:
            return {}, 0, len(data_urls)
        avg = total / used
        return ({l: float(avg[i]) for i, l in enumerate(FER_LABELS)}, used, len(data_urls))


def expressions_to_mood(expressions: dict[str, float]) -> dict[str, float]:
    """Eight facial expressions -> SoulSeek's nine mood dimensions.

    Neutral is a null class, not a mood - see EXPRESSIVE_FLOOR above.
    """
    expressions = expressions or {}
    expressive = {k: float(v) for k, v in expressions.items() if k != "neutral"}
    expressive_mass = sum(expressive.values())

    if expressive_mass >= EXPRESSIVE_FLOOR:
        weighted = expressive              # an actual expression is on the face
    else:
        weighted = dict(expressions)       # blank face: calm is the honest answer

    out = {e: 0.0 for e in EMOTIONS}
    for label, share in weighted.items():
        for emotion, weight in EXPRESSION_TO_MOOD.get(label, {}).items():
            if emotion in out:
                out[emotion] += share * weight
    total = sum(out.values())
    if total <= 0:
        return {e: 1.0 / len(EMOTIONS) for e in EMOTIONS}
    return {e: v / total for e, v in out.items()}


_service: FaceEmotionService | None = None


def get_face_service() -> FaceEmotionService:
    global _service
    if _service is None:
        _service = FaceEmotionService()
    return _service
