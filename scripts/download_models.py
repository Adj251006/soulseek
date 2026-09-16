#!/usr/bin/env python3
"""Pre-download the real AI models so the first request isn't slow.

    pip install -r backend/requirements-ml.txt
    python scripts/download_models.py
    # then set SOULSEEK_USE_REAL_MODELS=1 in .env and re-run the pipeline
"""
from __future__ import annotations

from _common import banner, settings


def main() -> int:
    banner("Downloading real models (this takes a while and needs ~3-5 GB)")
    ok = True

    try:
        from sentence_transformers import SentenceTransformer
        print(f"  embeddings  {settings.embedding_model}")
        SentenceTransformer(settings.embedding_model)
        print("              done")
    except Exception as exc:
        ok = False
        print(f"              FAILED: {exc}")

    try:
        from transformers import pipeline
        print(f"  emotion     {settings.emotion_model}")
        pipeline("text-classification", model=settings.emotion_model, top_k=None)
        print("              done")
    except Exception as exc:
        ok = False
        print(f"              FAILED: {exc}")

    try:
        from transformers import ClapModel, ClapProcessor
        print(f"  CLAP        {settings.clap_model}")
        ClapModel.from_pretrained(settings.clap_model)
        ClapProcessor.from_pretrained(settings.clap_model)
        print("              done")
    except Exception as exc:
        ok = False
        print(f"              FAILED: {exc}")

    print("\n  Next:  set SOULSEEK_USE_REAL_MODELS=1 in .env")
    print("         python scripts/run_pipeline.py --force")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
