# SoulSeek

**AI-based mood-aware Hindi and Marathi music recommendation system.**

You describe how you feel, in a sentence — English, Hindi or Hinglish — and SoulSeek
ranks a curated Hindi and Marathi catalogue by how well each song matches that emotion, then shows
you exactly *why* each song was chosen.

```
"I'm feeling sad and lonely. Give me something peaceful."
        ↓
Mood understanding  →  Calm + Lonely   V 0.42   A 0.11
        ↓
Lyrics emotion · Audio profile · Semantic similarity · CLAP · Genre fit
        ↓
Ranked songs, each with its own score breakdown
```

No API keys. No paid services. Runs completely offline once the data has been prepared.

---

## 1 · Quick start

```bash
bash setup.sh            # installs everything and builds the database
source .venv/bin/activate
python backend/main.py   # → http://127.0.0.1:8000
```

`setup.sh --offline` does the same thing without touching the network (synthesised
demo audio instead of real previews) — useful if the college Wi-Fi is being the college Wi-Fi.

### Manual setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
cp .env.example .env

python scripts/test_coverage.py      # optional: check how many songs the APIs cover
python scripts/run_pipeline.py       # build the database

cd frontend && npm install && npm run build && cd ..
python backend/main.py               # serves API + UI on :8000
```

**Development mode** (hot reload) — two terminals:

```bash
python backend/main.py               # terminal 1 — API on :8000
cd frontend && npm run dev           # terminal 2 — UI on :5173, proxies /api
```

---

## 2 · Requirements

| | |
|---|---|
| Python | 3.10+ |
| Node | 18+ |
| Disk | ~250 MB (or ~4 GB with the real transformer models) |
| Internet | Only for the data-collection step. Never at runtime. |

---

## 3 · Environment variables

Copy `.env.example` → `.env`. **Every value is optional — the project needs no API keys.**
`.env` is git-ignored and is read only by the Python backend, never by the React frontend.

| Variable | Default | What it does |
|---|---|---|
| `LYRICS_PROVIDER` | `lrclib` | Lyrics source. LRCLIB is keyless and open. |
| `LRCLIB_BASE_URL` | `https://lrclib.net` | |
| `LYRICS_FALLBACK_PROVIDER` | `lyricsovh` | Secondary free source when LRCLIB misses. |
| `AUDIO_PREVIEW_PROVIDER` | `itunes` | 30-second previews + artwork + duration. Keyless. |
| `ITUNES_COUNTRY` | `IN` | Storefront to search. |
| `SOULSEEK_USE_REAL_MODELS` | `0` | `1` switches on the transformer / CLAP stack. |
| `SOULSEEK_W_LYRICS` … `_W_GENRE` | `.25 .25 .20 .20 .10` | Recommendation fusion weights. |
| `SOULSEEK_HOST` / `_PORT` | `127.0.0.1` / `8000` | |

---

## 4 · How the AI actually works

### Preprocessing (runs once, can use the internet)

```
songs.csv / bundled catalogue
        │
        ├─► iTunes Search API ──► 30s preview + artwork + duration
        │                              │
        ├─► LRCLIB (uses duration) ──► plain lyrics ──► data/raw/lyrics/
        │                              │
        ├─► Librosa ──────────────────► BPM, RMS, spectral*, MFCC, chroma,
        │                              contrast, onsets, key/mode
        ├─► Emotion model ────────────► 9-dimensional emotion distribution
        ├─► Sentence embeddings ──────► semantic vector per song
        └─► CLAP ─────────────────────► audio embedding per song
                    │
                    ▼
            data/database/soulseek.db
```

### Runtime (no internet, no model inference per song)

```
user text
   │
   ├─ lexical pass   (180-term multilingual mood lexicon, negation + intensifier aware)
   ├─ semantic pass  (cosine against per-emotion anchor sentences)
   └─ transformer pass (optional)
                    │
                    ▼
      9 emotion scores  →  valence / arousal  →  target audio profile
                    │
                    ▼
   one mat-vec product per signal against the in-memory feature store
                    │
                    ▼
   Final Score = w₁·Lyrics + w₂·Audio + w₃·Semantic + w₄·CLAP + w₅·Genre
```

Typical query time: **~10–20 ms** for the whole catalogue.

### The scoring detail that matters

A naive implementation computes a raw cosine between two sparse emotion vectors,
gets ~0.01 for every song, and displays "1% match" on every row. SoulSeek **calibrates
each signal across the candidate pool** before fusion — blending the absolute value
with its percentile rank — so the ranking is preserved *and* the score spreads out.
Both the calibrated and the raw value are returned by the API and shown in the UI.

### Honesty about derived features

Librosa does **not** give you Spotify's proprietary `valence` or `danceability`.
What SoulSeek stores are clearly-named estimates derived from real measurements:

| Stored column | Derived from |
|---|---|
| `energy` | RMS loudness + spectral flux + onset density |
| `brightness` | spectral centroid, normalised to the Nyquist range |
| `danceability` | beat/pulse clarity + tempo suitability + onset rate |
| `acousticness` | inverse spectral flatness + high-frequency content |
| `valence` (est.) | Krumhansl-Schmuckler major/minor key estimate, modulated by brightness and tempo |
| `arousal` (est.) | energy + tempo + spectral flux |

The UI labels every one of these as an estimate.

---

## 5 · Lightweight mode vs. real models

The project ships in **lightweight mode** so it starts instantly with no multi-gigabyte
download. Every AI service has two interchangeable backends behind one interface, and
the UI always states which one is running — it never claims transformer quality it
isn't delivering.

| Service | Real backend | Lightweight fallback |
|---|---|---|
| Embeddings | `paraphrase-multilingual-MiniLM-L12-v2` | signed-hashing char/word n-gram vectors |
| Lyrics emotion | `j-hartmann/emotion-english-distilroberta-base` | multilingual mood lexicon |
| CLAP | `laion/clap-htsat-unfused` | perceptual-space audio↔text alignment |
| Audio features | Librosa | *(Librosa either way — always real)* |

### Switching the real models on

```bash
pip install -r backend/requirements-ml.txt
python scripts/download_models.py
# set SOULSEEK_USE_REAL_MODELS=1 in .env
python scripts/run_pipeline.py --force
```

---

## 6 · Adding your own songs

**Option A — edit the bundled catalogue:** add rows to `scripts/_catalogue_source.py`
as `(title, artist, album, year, genre, [tags])`, then re-run the pipeline.

**Option B — import a CSV:**

```csv
title,artist,album,year,genre,tags
Tum Hi Ho,Arijit Singh,Aashiqui 2,2013,Romantic,romantic|sad
```

```bash
python scripts/import_songs.py --csv my_songs.csv
python scripts/run_pipeline.py
```

**Option C — your own audio files:** drop them in `data/raw/audio/<song_id>.mp3`
(the id is printed by `import_songs.py`) and run `python scripts/analyze_audio.py`.

**Missing lyrics:** put the text in `data/raw/lyrics/<song_id>.txt` and re-run
`python scripts/analyze_lyrics.py`.

---

## 7 · Pipeline scripts

| Script | What it does |
|---|---|
| `test_coverage.py` | Reports real LRCLIB / iTunes coverage. Downloads nothing. |
| `import_songs.py` | Catalogue → SQLite metadata |
| `fetch_previews.py` | iTunes 30s previews, artwork, duration |
| `fetch_lyrics.py` | LRCLIB lyrics (duration-matched) |
| `make_demo_audio.py` | Synthesises real 30s clips for songs with no preview |
| `analyze_audio.py` | Librosa feature extraction |
| `analyze_lyrics.py` | Lyrics emotion analysis |
| `generate_embeddings.py` | Semantic vectors |
| `generate_clap_embeddings.py` | CLAP audio vectors |
| `build_database.py` | Indexes, auto playlists, health report, smoke test |
| `run_pipeline.py` | All of the above, in order |
| `download_models.py` | Pre-download the real transformer/CLAP checkpoints |
| `verify.py` | End-to-end self-check (null features, BPM sanity, score spread) |

Every script is incremental — re-running it only does the work that's missing.
Add `--force` to redo everything.

---

## 8 · Project structure

```
soulseek/
├── backend/
│   ├── main.py                      FastAPI app (also serves the built UI)
│   ├── requirements.txt             core deps
│   ├── requirements-ml.txt          optional transformer/CLAP stack
│   └── app/
│       ├── api/                     routes + serializers (thin)
│       ├── services/                all the logic
│       │   ├── lexicon.py           emotion taxonomy + multilingual lexicon
│       │   ├── mood.py              text → emotions → valence/arousal
│       │   ├── embeddings.py        semantic vectors (2 backends)
│       │   ├── lyrics_emotion.py    lyrics → emotion distribution
│       │   ├── audio_analysis.py    Librosa feature extraction
│       │   ├── clap.py              CLAP (2 backends)
│       │   ├── feature_store.py     numpy matrices, loaded once
│       │   ├── recommendation.py    fusion + calibration + explanations
│       │   ├── lyrics.py            LRCLIB client
│       │   └── previews.py          iTunes client
│       ├── models/schemas.py        pydantic contracts
│       ├── database/schema.sql      9 tables
│       └── config/                  settings + tunable weights
├── frontend/                        React + TypeScript + Vite + Tailwind
│   └── src/{components,pages,layouts,hooks,services,store,types,utils}
├── scripts/                         preprocessing pipeline
└── data/
    ├── catalogue/                   481 curated songs: 425 Hindi, 56 Marathi (metadata)
    ├── raw/{audio,lyrics}/          fetched during preprocessing
    ├── processed/                   intermediate features
    └── database/soulseek.db         the local database
```

---

## 9 · API

| Method | Endpoint | |
|---|---|---|
| GET | `/api/health` | |
| GET | `/api/system/info` | which models are live, pipeline coverage |
| GET | `/api/songs` | list, filter, sort |
| GET | `/api/songs/{id}` | one song with all features |
| GET | `/api/songs/{id}/features` | raw Librosa dump (MFCC, chroma, …) |
| GET | `/api/songs/{id}/waveform` | downsampled amplitude envelope |
| GET | `/api/lyrics/{id}` | stored lyrics |
| GET | `/api/audio/{id}` | the local preview file |
| GET | `/api/search` | FTS5 + natural-language mood search |
| POST | `/api/mood/analyze` | text → mood profile |
| POST | `/api/recommend` | the main endpoint (accepts custom weights) |
| GET | `/api/explore` | category rows |
| GET/POST/PATCH/DELETE | `/api/playlists…` | |
| GET/POST/DELETE | `/api/favorites…` | |
| GET/DELETE | `/api/mood/history…` | |

Interactive docs: **http://127.0.0.1:8000/docs**

---

## 10 · Demonstrating it (viva notes)

1. **Home** — type a sentence. Point out it isn't keyword matching: try
   `"main bahut udaas hoon, sukoon chahiye"` (Hinglish) and it still lands on Calm + Sad.
2. **Results** — the mood card shows the valence/arousal point on Russell's circumplex.
3. **"Why this song?"** — opens the five-signal breakdown per song, with the raw *and*
   calibrated values, and says plainly when a signal was unavailable.
4. **"Tune weights"** — move a slider, the ranking recomputes live. This proves the
   weights are configuration, not hard-coded.
5. **"AI analysis"** — the full pipeline trace for that query, including the English
   caption generated for CLAP and which backend is actually running.
6. **Song detail** — Librosa's real measurements, the waveform, and the lyrics emotion profile.
7. **Offline proof** — turn off Wi-Fi and do it all again. Nothing breaks.

---

## 11 · What's implemented

- 481-song curated catalogue (425 Hindi, 56 Marathi) spanning 14 genres and six decades
- SQLite schema with FTS5 search, 9 tables
- Librosa audio analysis
- Multilingual mood understanding (English / Hindi / Hinglish)
- Semantic embeddings with a real-model path and a working fallback
- CLAP integration with a working fallback
- Valence–arousal mood model
- Configurable, per-request-overridable 5-signal fusion with calibration
- Per-song explanations with signal availability
- Full React UI: home, results, song detail, explore, search, playlists,
  favourites, mood history, persistent player
- Auto-generated mood playlists
- Graceful degradation everywhere — missing lyrics, missing audio, missing models,
  backend down

## 12 · Future work

- Collaborative filtering once there is real usage data
- Learning the fusion weights from user feedback instead of setting them by hand
- A Hindi-native emotion classifier fine-tuned on Bollywood lyrics
- Fine-tuning CLAP on Indian instrumentation
- User accounts (everything is currently single-user and local)
- Lyrics-line-level emotion timelines synced to playback

---

## 13 · Licensing and fair use

- **Lyrics** come from [LRCLIB](https://lrclib.net), an openly accessible API that
  requires no key or registration. They are cached locally for offline analysis.
- **Audio** is limited to the official 30-second preview clips returned by the public
  iTunes Search API. No full-length commercial audio is downloaded, and no piracy
  source is used anywhere in this project.
- Songs with no available preview get a **synthesised** clip generated by
  `make_demo_audio.py`; those are labelled "demo audio" throughout the UI.
- This is an academic mini-project and is not intended for commercial use.
