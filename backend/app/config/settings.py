"""Central configuration for SoulSeek.

Everything is read from the environment (loaded from the project-root `.env`).
No secret ever leaves this process: the React frontend talks only to our own
FastAPI endpoints, which proxy the third-party APIs during data collection.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# <repo>/backend/app/config/settings.py -> <repo>
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = PROJECT_ROOT / "data"

load_dotenv(PROJECT_ROOT / ".env")


def _bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _list(name: str, default: str) -> list[str]:
    return [p.strip() for p in os.getenv(name, default).split(",") if p.strip()]


@dataclass(frozen=True)
class Settings:
    # --- paths -------------------------------------------------------------
    project_root: Path = PROJECT_ROOT
    data_dir: Path = DATA_DIR
    raw_audio_dir: Path = DATA_DIR / "raw" / "audio"
    raw_lyrics_dir: Path = DATA_DIR / "raw" / "lyrics"
    artwork_dir: Path = DATA_DIR / "raw" / "artwork"
    processed_dir: Path = DATA_DIR / "processed"
    embeddings_dir: Path = DATA_DIR / "processed" / "embeddings"
    clap_dir: Path = DATA_DIR / "processed" / "clap"
    audio_features_dir: Path = DATA_DIR / "processed" / "audio_features"
    lyrics_features_dir: Path = DATA_DIR / "processed" / "lyrics_features"
    database_path: Path = DATA_DIR / "database" / "soulseek.db"
    catalogue_path: Path = DATA_DIR / "catalogue" / "catalogue.json"
    excluded_path: Path = DATA_DIR / "catalogue" / "excluded.json"

    # --- data-collection sources (keyless, free) ---------------------------
    lyrics_provider: str = field(default_factory=lambda: os.getenv("LYRICS_PROVIDER", "lrclib"))
    lrclib_base_url: str = field(default_factory=lambda: os.getenv("LRCLIB_BASE_URL", "https://lrclib.net").rstrip("/"))
    lyrics_fallback_provider: str = field(default_factory=lambda: os.getenv("LYRICS_FALLBACK_PROVIDER", "lyricsovh"))
    lyrics_request_delay: float = field(default_factory=lambda: float(os.getenv("LYRICS_REQUEST_DELAY", "0.3")))
    user_agent: str = field(default_factory=lambda: os.getenv("SOULSEEK_USER_AGENT", "SoulSeek/1.0 (college mini-project)"))
    audio_preview_provider: str = field(default_factory=lambda: os.getenv("AUDIO_PREVIEW_PROVIDER", "itunes"))
    itunes_country: str = field(default_factory=lambda: os.getenv("ITUNES_COUNTRY", "IN"))

    # --- models ------------------------------------------------------------
    use_real_models: bool = field(default_factory=lambda: _bool("SOULSEEK_USE_REAL_MODELS", False))
    embedding_model: str = field(default_factory=lambda: os.getenv(
        "SOULSEEK_EMBEDDING_MODEL",
        "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"))
    emotion_model: str = field(default_factory=lambda: os.getenv(
        "SOULSEEK_EMOTION_MODEL", "j-hartmann/emotion-english-distilroberta-base"))
    clap_model: str = field(default_factory=lambda: os.getenv(
        "SOULSEEK_CLAP_MODEL", "laion/clap-htsat-unfused"))

    # --- server ------------------------------------------------------------
    host: str = field(default_factory=lambda: os.getenv("SOULSEEK_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("SOULSEEK_PORT", "8000")))
    cors_origins: list[str] = field(default_factory=lambda: _list(
        "SOULSEEK_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"))

    def ensure_dirs(self) -> None:
        for p in (self.raw_audio_dir, self.raw_lyrics_dir, self.artwork_dir,
                  self.embeddings_dir, self.clap_dir, self.audio_features_dir,
                  self.lyrics_features_dir, self.database_path.parent,
                  self.catalogue_path.parent):
            p.mkdir(parents=True, exist_ok=True)


settings = Settings()
