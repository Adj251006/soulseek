#!/usr/bin/env python3
"""Fetch the FER+ expression model used by the camera mood input.

    python scripts/download_face_model.py

One file, ~34 MB, saved to data/models/. After this the camera feature works
with no network at all - which matters, because a demo should not depend on
the hall's wifi.
"""
from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "data" / "models"

FILES = [
    {
        "name": "emotion-ferplus-8.onnx",
        # ONNX Model Zoo, validated/vision/body_analysis/emotion_ferplus
        "url": "https://media.githubusercontent.com/media/onnx/models/main/validated/"
               "vision/body_analysis/emotion_ferplus/model/emotion-ferplus-8.onnx",
        "sha256": "a2a2ba6a335a3b29c21acb6272f962bd3d47f84952aaffa03b60986e04efa61c",
        "size": 35_040_571,
    },
    {
        # Most OpenCV wheels ship this, but the headless ones do not - keeping a
        # copy here means the camera works whichever variant is installed.
        "name": "haarcascade_frontalface_default.xml",
        "url": "https://raw.githubusercontent.com/opencv/opencv/4.x/data/"
               "haarcascades/haarcascade_frontalface_default.xml",
        "sha256": None,
        "size": 930_127,
    },
]


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(spec: dict) -> bool:
    dest = MODELS / spec["name"]
    if dest.exists() and (spec["sha256"] is None or digest(dest) == spec["sha256"]):
        print(f"Already present: {dest.name}")
        return True

    MODELS.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {spec['name']} ({spec['size'] / 1e6:.1f} MB) ...")
    tmp = dest.with_suffix(dest.suffix + ".part")
    try:
        with urllib.request.urlopen(spec["url"], timeout=180) as resp, tmp.open("wb") as out:
            done = 0
            while chunk := resp.read(1 << 20):
                out.write(chunk)
                done += len(chunk)
                print(f"\r  {done / 1e6:6.1f} MB", end="", flush=True)
        print()
    except Exception as exc:
        tmp.unlink(missing_ok=True)
        print(f"\n  failed: {exc}")
        print(f"  Fetch it by hand from:\n    {spec['url']}\n  and save it as {dest}")
        return False

    if spec["sha256"] and digest(tmp) != spec["sha256"]:
        tmp.unlink(missing_ok=True)
        print(f"  checksum mismatch for {spec['name']}")
        return False

    tmp.replace(dest)
    print(f"  saved: {dest}")
    return True


def main() -> int:
    ok = all([fetch(spec) for spec in FILES])
    print("\nCamera mood input is ready." if ok else "\nSomething is missing - see above.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
