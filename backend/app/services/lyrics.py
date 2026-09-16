"""Lyrics acquisition + local storage.

Source: LRCLIB (https://lrclib.net) - openly accessible, no API key, no
registration. We send track/artist/album/duration to `/api/get` because LRCLIB
matches far more accurately when the duration is within ~2 seconds; if that
misses we fall back to `/api/search`, then optionally to lyrics.ovh, then to any
`.txt` you have dropped into data/raw/lyrics/ yourself.

This module is used ONLY during the data-collection phase. At runtime the
recommendation engine reads lyrics from SQLite / the local files and never
touches the network.
"""
from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import httpx

from ..config import settings

log = logging.getLogger(__name__)

_BRACKETS = re.compile(r"\[[^\]]*\]")
_PAREN_NOISE = re.compile(r"\((?:from|feat\.?|official|lyrical|video|audio)[^)]*\)", re.I)


@dataclass
class LyricsResult:
    text: str | None
    source: str
    matched_title: str | None = None
    matched_artist: str | None = None
    synced: bool = False

    @property
    def ok(self) -> bool:
        return bool(self.text and self.text.strip())


def clean_lyrics(raw: str) -> str:
    """Strip LRC timestamps, section markers and blank-line runs."""
    lines = []
    for line in (raw or "").splitlines():
        line = re.sub(r"^\s*\[\d{2}:\d{2}[.:]\d{2,3}\]\s*", "", line)
        line = _BRACKETS.sub("", line).strip()
        if line.lower() in {"instrumental", "musik", "music"}:
            continue
        lines.append(line)
    out, blank = [], 0
    for line in lines:
        if not line:
            blank += 1
            if blank > 1:
                continue
        else:
            blank = 0
        out.append(line)
    return "\n".join(out).strip()


def normalise_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = _PAREN_NOISE.sub("", value)
    return re.sub(r"\s+", " ", value).strip()


def lyrics_path_for(song_id: str) -> Path:
    return settings.raw_lyrics_dir / f"{song_id}.txt"


def read_local_lyrics(song_id: str) -> str | None:
    path = lyrics_path_for(song_id)
    if path.exists():
        text = path.read_text(encoding="utf-8", errors="replace").strip()
        return text or None
    return None


def save_lyrics(song_id: str, text: str) -> Path:
    settings.raw_lyrics_dir.mkdir(parents=True, exist_ok=True)
    path = lyrics_path_for(song_id)
    path.write_text(text.strip() + "\n", encoding="utf-8")
    return path


class LyricsClient:
    """Keyless lyrics lookup with a source chain."""

    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client or httpx.Client(
            timeout=20.0,
            headers={"User-Agent": settings.user_agent, "Accept": "application/json"},
            follow_redirects=True,
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "LyricsClient":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    # -- LRCLIB ------------------------------------------------------------

    def _lrclib_get(self, title: str, artist: str, album: str | None,
                    duration: int | None) -> LyricsResult | None:
        params = {"track_name": title, "artist_name": artist}
        if album:
            params["album_name"] = album
        if duration:
            params["duration"] = int(duration)
        try:
            r = self._client.get(f"{settings.lrclib_base_url}/api/get", params=params)
        except httpx.HTTPError as exc:
            log.debug("LRCLIB /api/get failed: %s", exc)
            return None
        if r.status_code != 200:
            return None
        data = r.json()
        text = data.get("plainLyrics") or data.get("syncedLyrics")
        if not text:
            return None
        return LyricsResult(clean_lyrics(text), "lrclib:get", data.get("trackName"),
                            data.get("artistName"), bool(data.get("syncedLyrics")))

    def _lrclib_search(self, title: str, artist: str) -> LyricsResult | None:
        attempts = [
            {"track_name": title, "artist_name": artist},
            {"q": f"{title} {artist}"},
            {"q": title},
        ]
        for params in attempts:
            try:
                r = self._client.get(f"{settings.lrclib_base_url}/api/search", params=params)
            except httpx.HTTPError as exc:
                log.debug("LRCLIB /api/search failed: %s", exc)
                continue
            if r.status_code != 200:
                continue
            for item in r.json() or []:
                text = item.get("plainLyrics") or item.get("syncedLyrics")
                if text and len(text.strip()) > 40:
                    return LyricsResult(clean_lyrics(text), "lrclib:search",
                                        item.get("trackName"), item.get("artistName"),
                                        bool(item.get("syncedLyrics")))
        return None

    # -- lyrics.ovh (optional secondary, also keyless) ----------------------

    def _lyricsovh(self, title: str, artist: str) -> LyricsResult | None:
        if settings.lyrics_fallback_provider != "lyricsovh":
            return None
        try:
            r = self._client.get(
                f"https://api.lyrics.ovh/v1/{httpx.URL(path=artist).path.lstrip('/')}"
                f"/{httpx.URL(path=title).path.lstrip('/')}")
        except httpx.HTTPError:
            return None
        if r.status_code != 200:
            return None
        text = (r.json() or {}).get("lyrics")
        if not text or len(text.strip()) < 40:
            return None
        return LyricsResult(clean_lyrics(text), "lyrics.ovh", title, artist)

    # -- public ------------------------------------------------------------

    def fetch(self, song_id: str, title: str, artist: str, album: str | None = None,
              duration: int | None = None, use_local: bool = True) -> LyricsResult:
        if use_local:
            local = read_local_lyrics(song_id)
            if local:
                return LyricsResult(local, "local", title, artist)

        lead = normalise_name(artist.split(",")[0])
        clean_title = normalise_name(title)

        for attempt in (
            lambda: self._lrclib_get(clean_title, lead, normalise_name(album or "") or None, duration),
            lambda: self._lrclib_get(clean_title, lead, None, duration),
            lambda: self._lrclib_get(clean_title, lead, None, None),
            lambda: self._lrclib_search(clean_title, lead),
            lambda: self._lyricsovh(clean_title, lead),
        ):
            result = attempt()
            if result and result.ok:
                return result
        return LyricsResult(None, "not-found", clean_title, lead)
