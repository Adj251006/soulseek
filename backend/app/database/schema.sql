-- ---------------------------------------------------------------------------
-- SoulSeek local database
-- Everything the recommendation engine needs at runtime lives here, so the
-- engine never touches the network once preprocessing has run.
-- ---------------------------------------------------------------------------
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS songs (
    id            TEXT PRIMARY KEY,
    title         TEXT NOT NULL,
    artist        TEXT NOT NULL,
    album         TEXT,
    year          INTEGER,
    genre         TEXT,
    tags          TEXT    NOT NULL DEFAULT '[]',   -- JSON array of catalogue tags
    language      TEXT    NOT NULL DEFAULT 'hi',
    era           TEXT,                            -- 60s/70s/.../2020s
    duration_ms   INTEGER,
    audio_path    TEXT,                            -- local 30s preview
    lyrics_path   TEXT,
    artwork_path  TEXT,
    artwork_url   TEXT,
    external_url  TEXT,                            -- optional playback link
    preview_kind  TEXT NOT NULL DEFAULT 'none',    -- none | preview | full | synthetic
    has_lyrics    INTEGER NOT NULL DEFAULT 0,
    has_audio     INTEGER NOT NULL DEFAULT 0,
    data_source   TEXT NOT NULL DEFAULT 'demo',    -- demo | analyzed
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_songs_genre  ON songs(genre);
CREATE INDEX IF NOT EXISTS idx_songs_artist ON songs(artist);
CREATE INDEX IF NOT EXISTS idx_songs_year   ON songs(year);

-- Full text search over the catalogue (title/artist/album/genre/tags)
CREATE VIRTUAL TABLE IF NOT EXISTS songs_fts USING fts5(
    id UNINDEXED, title, artist, album, genre, tags, tokenize='unicode61'
);

-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS audio_features (
    song_id            TEXT PRIMARY KEY REFERENCES songs(id) ON DELETE CASCADE,
    bpm                REAL,
    tempo_confidence   REAL,
    rms_energy         REAL,
    energy             REAL,   -- normalised 0..1
    valence            REAL,   -- DERIVED estimate, see services/audio_analysis.py
    danceability       REAL,   -- DERIVED rhythm-intensity estimate
    acousticness       REAL,   -- DERIVED
    brightness         REAL,   -- normalised spectral centroid
    spectral_centroid  REAL,
    spectral_bandwidth REAL,
    spectral_rolloff   REAL,
    zero_crossing_rate REAL,
    onset_rate         REAL,
    mfcc               TEXT,   -- JSON array (20 means + 20 stds)
    chroma             TEXT,   -- JSON array (12)
    spectral_contrast  TEXT,   -- JSON array (7)
    arousal            REAL,   -- derived arousal 0..1
    analysis_source    TEXT NOT NULL DEFAULT 'demo',  -- librosa | demo
    analyzed_at        TEXT
);

-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS lyrics_features (
    song_id     TEXT PRIMARY KEY REFERENCES songs(id) ON DELETE CASCADE,
    lyrics      TEXT,
    excerpt     TEXT,
    word_count  INTEGER,
    happy       REAL DEFAULT 0,
    sad         REAL DEFAULT 0,
    angry       REAL DEFAULT 0,
    romantic    REAL DEFAULT 0,
    calm        REAL DEFAULT 0,
    lonely      REAL DEFAULT 0,
    motivation  REAL DEFAULT 0,
    nostalgic   REAL DEFAULT 0,
    devotional  REAL DEFAULT 0,
    valence     REAL DEFAULT 0.5,
    arousal     REAL DEFAULT 0.5,
    primary_emotion   TEXT,
    secondary_emotions TEXT DEFAULT '[]',   -- JSON array
    analysis_source   TEXT NOT NULL DEFAULT 'demo',  -- transformer | lexicon | demo
    analyzed_at TEXT
);

-- --------------------------------------------------------------------------
-- Embeddings are stored as raw float32 BLOBs: compact, and loaded once into a
-- numpy matrix at server start so scoring is a single mat-vec product.
CREATE TABLE IF NOT EXISTS embeddings (
    song_id          TEXT PRIMARY KEY REFERENCES songs(id) ON DELETE CASCADE,
    lyrics_embedding BLOB,
    lyrics_dim       INTEGER,
    lyrics_model     TEXT,
    audio_embedding  BLOB,
    audio_dim        INTEGER,
    clap_embedding   BLOB,
    clap_dim         INTEGER,
    clap_model       TEXT,
    updated_at       TEXT
);

-- --------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS playlists (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    description TEXT,
    cover_mood  TEXT,
    is_generated INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS playlist_songs (
    playlist_id INTEGER NOT NULL REFERENCES playlists(id) ON DELETE CASCADE,
    song_id     TEXT    NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
    position    INTEGER NOT NULL DEFAULT 0,
    added_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (playlist_id, song_id)
);

CREATE TABLE IF NOT EXISTS favorites (
    song_id    TEXT PRIMARY KEY REFERENCES songs(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS mood_history (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    query      TEXT NOT NULL,
    label      TEXT,
    valence    REAL,
    arousal    REAL,
    emotions   TEXT DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_mood_history_created ON mood_history(created_at DESC);

CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);
