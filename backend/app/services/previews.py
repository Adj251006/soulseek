"""Legitimate 30-second audio previews + artwork + duration.

Source: the public iTunes Search API - keyless, and the previews it returns are
Apple's own official 30s clips served for exactly this purpose. No full-length
commercial audio is ever downloaded.

Data-collection phase only. The downloaded clip lives in data/raw/audio/ and is
what Librosa and CLAP analyse locally afterwards.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

import httpx

from ..config import settings

log = logging.getLogger(__name__)

ITUNES_SEARCH = "https://itunes.apple.com/search"


@dataclass
class PreviewResult:
    preview_url: str | None
    artwork_url: str | None
    duration_ms: int | None
    track_name: str | None
    artist_name: str | None
    collection_name: str | None
    external_url: str | None
    score: float = 0.0

    @property
    def ok(self) -> bool:
        return bool(self.preview_url)


# Our catalogue disambiguates with suffixes Apple does not use:
# "Chak De India Title", "Agar Tum Saath Ho Reprise", "Khoya Khoya Chand (Indie)".
# Searching those verbatim never matches, so the song was stuck on demo audio.
_SUFFIX_NOISE = re.compile(
    r"\s*(\(|\[)?\b(title|title track|reprise|remix|female|male|version|"
    r"unplugged|brass|indie|lofi|lo-fi|cover|instrumental|extended|"
    r"marathi|hindi)\b(\)|\])?\s*$", re.I)
_PARENS = re.compile(r"\s*[\(\[][^\)\]]*[\)\]]\s*")


def clean_title(title: str) -> str:
    """Strip our own disambiguation suffixes before querying iTunes."""
    out = _PARENS.sub(" ", title or "")
    prev = None
    while prev != out:                      # "Ae Watan Female Version" -> "Ae Watan"
        prev = out
        out = _SUFFIX_NOISE.sub("", out).strip()
    return " ".join(out.split()) or (title or "").strip()


def _tokens(value: str) -> set[str]:
    return {t for t in re.split(r"\W+", (value or "").lower()) if len(t) > 2}


def _match_score(query_title: str, query_artist: str, item: dict) -> float:
    t_q, t_i = _tokens(query_title), _tokens(item.get("trackName", ""))
    a_q, a_i = _tokens(query_artist), _tokens(item.get("artistName", ""))
    title_overlap = len(t_q & t_i) / max(1, len(t_q))
    artist_overlap = len(a_q & a_i) / max(1, len(a_q))
    genre = (item.get("primaryGenreName") or "").lower()
    bonus = 0.10 if any(g in genre for g in ("hindi", "indian", "marathi", "bollywood")) else 0.0
    bonus += 0.10 if item.get("country") == "IND" else 0.0

    score = 0.6 * title_overlap + 0.4 * artist_overlap + bonus

    # Regional credits differ between our catalogue and Apple's
    # ("Ajay Gogavale, Atul Gogavale" vs "Ajay-Atul"), which was rejecting
    # correct Marathi matches outright. A near-exact title is enough on its own.
    if title_overlap >= 0.85:
        score = max(score, 0.75)
    elif title_overlap >= 0.66:
        score = max(score, 0.55)
    return score


class PreviewClient:
    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client or httpx.Client(
            timeout=30.0, follow_redirects=True,
            headers={"User-Agent": settings.user_agent},
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "PreviewClient":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def search(self, title: str, artist: str, album: str | None = None,
               language: str = "hi") -> PreviewResult:
        lead = (artist or "").split(",")[0].strip()
        bare = clean_title(title)
        hint = "marathi" if language == "mr" else None
        queries = [
            f"{title} {lead}",
            f"{bare} {lead}" if bare != title else None,
            f"{bare} {album}" if album else None,
            f"{bare} {hint}" if hint else None,
            bare,
        ]
        # A regional track is sometimes only on one storefront.
        countries = [settings.itunes_country]
        if settings.itunes_country != "US":
            countries.append("US")

        best: tuple[float, dict] | None = None
        for country in countries:
            for term in [q for q in queries if q]:
                params = {"term": term, "media": "music", "entity": "song",
                          "limit": 15, "country": country}
                try:
                    r = self._client.get(ITUNES_SEARCH, params=params)
                    r.raise_for_status()
                except httpx.HTTPError as exc:
                    log.debug("iTunes search failed for %s: %s", term, exc)
                    continue
                for item in (r.json() or {}).get("results", []):
                    if not item.get("previewUrl"):
                        continue
                    score = max(_match_score(title, lead, item),
                                _match_score(bare, lead, item))
                    if best is None or score > best[0]:
                        best = (score, item)
                if best and best[0] >= 0.8:
                    break
            if best and best[0] >= 0.55:
                break

        if not best or best[0] < 0.32:
            return PreviewResult(None, None, None, None, None, None, None, best[0] if best else 0.0)

        score, item = best
        artwork = (item.get("artworkUrl100") or "").replace("100x100", "600x600") or None
        return PreviewResult(
            preview_url=item.get("previewUrl"),
            artwork_url=artwork,
            duration_ms=item.get("trackTimeMillis"),
            track_name=item.get("trackName"),
            artist_name=item.get("artistName"),
            collection_name=item.get("collectionName"),
            external_url=item.get("trackViewUrl"),
            score=score,
        )

    def download(self, url: str, destination: Path) -> Path:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with self._client.stream("GET", url) as r:
            r.raise_for_status()
            with destination.open("wb") as fh:
                for chunk in r.iter_bytes(64 * 1024):
                    fh.write(chunk)
        return destination
