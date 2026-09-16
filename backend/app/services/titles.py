"""Fuzzy title / artist lookup.

Fixes the "I typed a song name and got a mood" bug: `batameez dil` was scored
as a mood (the lexicon saw `dil` -> romantic) instead of being recognised as a
misspelling of the song *Badtameez Dil*, which is in the catalogue.

Runs against the in-memory feature store, so it costs a few hundred string
comparisons and no database round-trip.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher

import numpy as np

from .feature_store import FeatureStore, load_feature_store

_NOISE = re.compile(r"\b(song|songs|gaana|gane|full|video|audio|lyrics|track|hindi|marathi|mp3)\b")
_NON_WORD = re.compile(r"[^\w\sऀ-ॿ]+")


def normalise(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = _NON_WORD.sub(" ", text)
    text = _NOISE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def _ratio(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()


@dataclass
class TitleMatch:
    song: dict
    score: float
    field: str          # "title" | "artist"


def find_title_matches(
    query: str,
    limit: int = 4,
    threshold: float = 0.62,
    store: FeatureStore | None = None,
    language: str | None = None,
) -> list[TitleMatch]:
    """Songs whose title (or artist) closely resembles the query."""
    q = normalise(query)
    if len(q) < 3:
        return []
    q_tokens = set(q.split())
    store = store or load_feature_store()
    out: list[TitleMatch] = []

    for song in store.songs:
        if language and language != "all" and song.get("language") != language:
            continue

        title = normalise(song["title"])
        score = _ratio(q, title)

        # containment: "badtameez dil ka gaana" contains the whole title
        if title and (title in q or q in title):
            score = max(score, 0.90)

        # token overlap catches word-order differences
        t_tokens = set(title.split())
        if t_tokens:
            overlap = len(q_tokens & t_tokens) / max(len(q_tokens), len(t_tokens))
            score = max(score, overlap * 0.95)

        field = "title"
        artist = normalise(song["artist"])
        a_score = _ratio(q, artist)
        if artist and q and (q in artist or (len(q) > 4 and artist.startswith(q))):
            a_score = max(a_score, 0.88)
        if a_score > score:
            score, field = a_score, "artist"

        if score >= threshold:
            out.append(TitleMatch(song=song, score=round(score, 4), field=field))

    out.sort(key=lambda m: -m.score)
    return out[:limit]


def looks_like_a_title(query: str, matches: list[TitleMatch]) -> bool:
    """Is the query better explained as a song lookup than as a mood?

    Short queries with a strong match are almost certainly a title; long
    sentences are almost certainly a mood even if they share a word or two.
    """
    if not matches:
        return False
    words = len(normalise(query).split())
    best = matches[0].score
    if words <= 4 and best >= 0.72:
        return True
    return best >= 0.90


# ---------------------------------------------------------------------------
# Topic matching and language detection
# ---------------------------------------------------------------------------

from .lexicon import LANGUAGE_HINTS, TOPIC_TERMS  # noqa: E402


def detect_language(query: str) -> str | None:
    """'marathi songs' asks for a library, not a mood. Returns 'hi'/'mr'/None."""
    raw = _NON_WORD.sub(" ", (query or "").lower())
    low = " " + " ".join(raw.split()) + " "
    for hint, code in LANGUAGE_HINTS.items():
        if f" {hint} " in low:
            return code
    return None


def topic_keywords(query: str) -> list[str]:
    """Subject keywords implied by the query (shivaji -> shivba, maratha, ...)."""
    tokens = normalise(query).split()
    out: list[str] = []
    for tok in tokens:
        for subject, words in TOPIC_TERMS.items():
            if tok == subject or (len(subject) >= 5 and len(tok) >= 5
                                  and tok.startswith(subject[:5])):
                out.extend(words)
    # de-duplicate, keep order
    seen, uniq = set(), []
    for w in out:
        if w not in seen:
            seen.add(w)
            uniq.append(w)
    return uniq


def topic_scores(query: str, store: FeatureStore | None = None) -> tuple[np.ndarray, list[str]]:
    """Per-song 0..1 relevance to the query's subject matter.

    Matched against title + album + genre + tags, NOT against mood. This is what
    makes "energetic shivaji maharaj songs" return Shivaji songs instead of
    generic high-energy party tracks.
    """
    store = store or load_feature_store()
    words = topic_keywords(query)
    scores = np.zeros(store.size, dtype=np.float32)
    if not words:
        return scores, []

    for i, song in enumerate(store.songs):
        haystack = normalise(
            f"{song['title']} {song.get('album') or ''} {song.get('genre') or ''} "
            f"{' '.join(song.get('tags') or [])}"
        )
        hits = sum(1 for w in words if w in haystack)
        if hits:
            scores[i] = min(1.0, 0.55 + 0.25 * hits)
    return scores, words


def best_language_for_topic(
    topic: np.ndarray,
    current: str,
    store: FeatureStore | None = None,
) -> str | None:
    """Which library actually has songs about this subject?

    "shivaji maharaj" has no matches in the Hindi catalogue but plenty in the
    Marathi one. Rather than silently returning unrelated high-energy songs,
    SoulSeek switches to the library that can answer the question and says so.
    """
    store = store or load_feature_store()
    if topic is None or topic.size != store.size or not topic.any():
        return None

    counts: dict[str, int] = {}
    for i, score in enumerate(topic):
        if score > 0:
            lang = store.languages[i]
            counts[lang] = counts.get(lang, 0) + 1

    if current != "all" and counts.get(current, 0) >= 2:
        return None                     # current library can answer it
    if not counts:
        return None
    best, n = max(counts.items(), key=lambda kv: kv[1])
    return best if n >= 2 and best != current else None
