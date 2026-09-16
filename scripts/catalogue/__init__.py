"""Song catalogues, split by language.

Each module exports SONGS: a list of
    (title, artist, album, year, genre, [tags])

Languages are kept in separate modules on purpose - SoulSeek presents Hindi and
Marathi as separate libraries rather than one mixed pool, so a Hindi mood search
never returns Marathi songs unless the user asks for them.
"""
from . import hindi, marathi

CATALOGUES = {
    "hi": hindi.SONGS,
    "mr": marathi.SONGS,
}

LANGUAGE_NAMES = {"hi": "Hindi", "mr": "Marathi"}


def all_songs() -> list[tuple]:
    out = []
    for lang, songs in CATALOGUES.items():
        for s in songs:
            out.append((*s, lang))
    return out
