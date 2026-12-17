"""Emotion taxonomy + a multilingual (English / romanised Hindi / Devanagari)
mood lexicon.

This lexicon is the *lightweight fallback* path and the tag->emotion bridge for
the genre-compatibility term. When SOULSEEK_USE_REAL_MODELS=1 the transformer
models take over emotion and semantic scoring; the lexicon still supplies the
valence/arousal anchor points, which are psychological constants rather than
learned parameters.
"""
from __future__ import annotations

# The 9 emotion dimensions SoulSeek reasons about.
EMOTIONS: list[str] = [
    "happy", "sad", "angry", "romantic",
    "calm", "lonely", "motivation", "nostalgic", "devotional",
]

# Russell's circumplex anchors for each emotion: (valence, arousal) in 0..1.
EMOTION_VA: dict[str, tuple[float, float]] = {
    "happy":      (0.88, 0.72),
    "sad":        (0.14, 0.28),
    "angry":      (0.18, 0.90),
    "romantic":   (0.74, 0.44),
    "calm":       (0.63, 0.14),
    "lonely":     (0.16, 0.22),
    "motivation": (0.80, 0.88),
    "nostalgic":  (0.46, 0.32),
    "devotional": (0.72, 0.30),
}

# Human-readable quadrant labels for the valence/arousal plane.
QUADRANTS = [
    ("Joyful & Energetic", 1, 1),
    ("Peaceful & Warm",    1, 0),
    ("Intense & Restless", 0, 1),
    ("Low & Reflective",   0, 0),
]

# --------------------------------------------------------------------------
# term -> {emotion: weight}. Weights are intentionally coarse; they are
# normalised before use.
# --------------------------------------------------------------------------
MOOD_LEXICON: dict[str, dict[str, float]] = {
    # ---- happy / upbeat ----
    "happy": {"happy": 1.0}, "joy": {"happy": 1.0}, "joyful": {"happy": 1.0},
    "cheerful": {"happy": 0.9}, "good mood": {"happy": 0.9}, "great": {"happy": 0.6},
    "excited": {"happy": 0.8, "motivation": 0.5}, "fun": {"happy": 0.8},
    "celebrate": {"happy": 0.9, "motivation": 0.3}, "smile": {"happy": 0.7},
    "party": {"happy": 0.9, "motivation": 0.6}, "dance": {"happy": 0.8, "motivation": 0.6},
    "danceable": {"happy": 0.7, "motivation": 0.5}, "upbeat": {"happy": 0.9, "motivation": 0.5},
    "khush": {"happy": 1.0}, "khushi": {"happy": 1.0}, "masti": {"happy": 0.9},
    "nachna": {"happy": 0.7, "motivation": 0.5}, "jhoom": {"happy": 0.8},
    "खुश": {"happy": 1.0}, "खुशी": {"happy": 1.0}, "मस्ती": {"happy": 0.9},

    # ---- sad ----
    "sad": {"sad": 1.0}, "sadness": {"sad": 1.0}, "unhappy": {"sad": 0.9},
    "down": {"sad": 0.8}, "low": {"sad": 0.8}, "blue": {"sad": 0.6},
    "cry": {"sad": 0.9}, "crying": {"sad": 0.9}, "tears": {"sad": 0.9},
    "heartbreak": {"sad": 1.0, "lonely": 0.6}, "heartbroken": {"sad": 1.0, "lonely": 0.6},
    "breakup": {"sad": 1.0, "lonely": 0.7}, "broken": {"sad": 0.9},
    "hurt": {"sad": 0.8}, "pain": {"sad": 0.9}, "grief": {"sad": 1.0},
    "depressed": {"sad": 1.0, "lonely": 0.5}, "melancholy": {"sad": 0.9, "nostalgic": 0.4},
    "udaas": {"sad": 1.0}, "dukh": {"sad": 1.0}, "gham": {"sad": 1.0},
    "dard": {"sad": 0.9}, "judaai": {"sad": 1.0, "lonely": 0.7}, "bewafa": {"sad": 0.9, "angry": 0.3},
    "rona": {"sad": 0.9}, "aansu": {"sad": 0.9},
    "उदास": {"sad": 1.0}, "दुख": {"sad": 1.0}, "ग़म": {"sad": 1.0}, "दर्द": {"sad": 0.9},

    # ---- lonely ----
    "lonely": {"lonely": 1.0, "sad": 0.5}, "loneliness": {"lonely": 1.0, "sad": 0.5},
    "alone": {"lonely": 0.9}, "empty": {"lonely": 0.8, "sad": 0.5},
    "missing": {"lonely": 0.8, "nostalgic": 0.5}, "miss you": {"lonely": 0.9, "romantic": 0.4},
    "isolated": {"lonely": 0.9}, "tanha": {"lonely": 1.0}, "tanhai": {"lonely": 1.0},
    "akela": {"lonely": 1.0}, "तन्हा": {"lonely": 1.0}, "अकेला": {"lonely": 1.0},

    # ---- angry / intense ----
    "angry": {"angry": 1.0}, "anger": {"angry": 1.0}, "rage": {"angry": 1.0},
    "furious": {"angry": 1.0}, "frustrated": {"angry": 0.8},
    "aggressive": {"angry": 0.8, "motivation": 0.4}, "intense": {"angry": 0.6, "motivation": 0.5},
    "betrayed": {"angry": 0.7, "sad": 0.6}, "gussa": {"angry": 1.0}, "ग़ुस्सा": {"angry": 1.0},

    # ---- romantic ----
    "romantic": {"romantic": 1.0}, "romance": {"romantic": 1.0}, "love": {"romantic": 0.9},
    "in love": {"romantic": 1.0, "happy": 0.4}, "crush": {"romantic": 0.8, "happy": 0.4},
    "date": {"romantic": 0.7}, "valentine": {"romantic": 0.9},
    "cuddle": {"romantic": 0.7, "calm": 0.4}, "affection": {"romantic": 0.8},
    "pyaar": {"romantic": 1.0}, "pyar": {"romantic": 1.0}, "mohabbat": {"romantic": 1.0},
    "ishq": {"romantic": 1.0}, "dil": {"romantic": 0.22}, "sanam": {"romantic": 0.7},
    "प्यार": {"romantic": 1.0}, "मोहब्बत": {"romantic": 1.0}, "इश्क़": {"romantic": 1.0},

    # ---- calm ----
    "calm": {"calm": 1.0}, "calming": {"calm": 1.0}, "peaceful": {"calm": 1.0},
    "peace": {"calm": 1.0}, "relax": {"calm": 0.9}, "relaxing": {"calm": 0.9},
    "soothing": {"calm": 0.9}, "soft": {"calm": 0.7}, "slow": {"calm": 0.6},
    "gentle": {"calm": 0.8}, "quiet": {"calm": 0.7}, "mellow": {"calm": 0.8},
    "sleep": {"calm": 0.9}, "unwind": {"calm": 0.9}, "stressed": {"calm": 0.8, "sad": 0.4},
    "stress": {"calm": 0.8, "sad": 0.3}, "anxious": {"calm": 0.8, "sad": 0.4},
    "anxiety": {"calm": 0.8, "sad": 0.4}, "overwhelmed": {"calm": 0.8, "sad": 0.4},
    "tired": {"calm": 0.8, "sad": 0.3}, "rain": {"calm": 0.6, "nostalgic": 0.4},
    "late night": {"calm": 0.7, "nostalgic": 0.5}, "midnight": {"calm": 0.7, "nostalgic": 0.4},
    "sukoon": {"calm": 1.0}, "shaant": {"calm": 1.0}, "सुकून": {"calm": 1.0}, "शांत": {"calm": 1.0},

    # ---- motivation / energy ----
    "motivation": {"motivation": 1.0}, "motivated": {"motivation": 1.0},
    "motivating": {"motivation": 1.0}, "energetic": {"motivation": 0.9, "happy": 0.5},
    "energy": {"motivation": 0.9, "happy": 0.4}, "workout": {"motivation": 1.0},
    "gym": {"motivation": 1.0}, "running": {"motivation": 0.9}, "exercise": {"motivation": 0.9},
    "pump": {"motivation": 0.9}, "hype": {"motivation": 0.9, "happy": 0.5},
    "focus": {"calm": 0.75, "motivation": 0.3},
    "focused": {"calm": 0.75, "motivation": 0.3},
    "concentrate": {"calm": 0.75, "motivation": 0.3},
    "concentration": {"calm": 0.75, "motivation": 0.3},
    "studying": {"calm": 0.8, "motivation": 0.25},
    "reading": {"calm": 0.8},
    "homework": {"calm": 0.7, "motivation": 0.3},
    "assignment": {"calm": 0.7, "motivation": 0.3},
    # Activity words. Someone who says what they are doing is describing the
    # situation the music has to sit behind, not an emotion - these are the
    # "working on a project" / "late night coding" cases, which matched nothing
    # at all before and fell through to the semantic pass.
    "work": {"calm": 0.6, "motivation": 0.4},
    "working": {"calm": 0.6, "motivation": 0.4},
    "office": {"calm": 0.65, "motivation": 0.35},
    "project": {"calm": 0.6, "motivation": 0.4},
    "code": {"calm": 0.6, "motivation": 0.4},
    "programming": {"calm": 0.6, "motivation": 0.4},
    "writing": {"calm": 0.75, "motivation": 0.25},
    "deadline": {"motivation": 0.6, "calm": 0.4},
    "exams": {"calm": 0.6, "motivation": 0.4},
    "revision": {"calm": 0.7, "motivation": 0.3},
    "library": {"calm": 0.9},
    "background": {"calm": 0.85},
    "chill": {"calm": 0.85, "happy": 0.3},
    "confident": {"motivation": 0.8, "happy": 0.4}, "powerful": {"motivation": 0.9},
    "win": {"motivation": 0.9}, "fight": {"motivation": 0.8, "angry": 0.4},
    "josh": {"motivation": 1.0}, "junoon": {"motivation": 0.9},
    "जोश": {"motivation": 1.0}, "जुनून": {"motivation": 0.9},

    # ---- nostalgic ----
    "nostalgic": {"nostalgic": 1.0}, "nostalgia": {"nostalgic": 1.0},
    "memories": {"nostalgic": 1.0}, "memory": {"nostalgic": 0.8},
    "old": {"nostalgic": 0.8}, "retro": {"nostalgic": 0.9}, "classic": {"nostalgic": 0.8},
    "childhood": {"nostalgic": 1.0}, "throwback": {"nostalgic": 0.9},
    "90s": {"nostalgic": 0.9}, "80s": {"nostalgic": 0.9}, "golden era": {"nostalgic": 1.0},
    "yaadein": {"nostalgic": 1.0}, "purane": {"nostalgic": 0.9}, "bachpan": {"nostalgic": 1.0},
    "यादें": {"nostalgic": 1.0}, "पुराने": {"nostalgic": 0.9},

    # ---- devotional ----
    "devotional": {"devotional": 1.0}, "bhajan": {"devotional": 1.0},
    "prayer": {"devotional": 1.0}, "spiritual": {"devotional": 0.9, "calm": 0.5},
    "god": {"devotional": 0.9}, "temple": {"devotional": 0.8},
    "meditation": {"devotional": 0.6, "calm": 0.9}, "sufi": {"devotional": 0.7, "calm": 0.5},
    "qawwali": {"devotional": 0.8}, "bhakti": {"devotional": 1.0},
    "aarti": {"devotional": 1.0}, "mantra": {"devotional": 0.9, "calm": 0.5},
    "भक्ति": {"devotional": 1.0}, "भजन": {"devotional": 1.0},

    # ---- patriotic / desh bhakti ----
    "patriotism": {"motivation": 0.9, "devotional": 0.5},
    "independence": {"motivation": 0.9, "devotional": 0.4, "happy": 0.4},
    "independence day": {"motivation": 1.0, "devotional": 0.5, "happy": 0.4},
    "republic day": {"motivation": 1.0, "devotional": 0.5},
    "15 august": {"motivation": 1.0, "devotional": 0.4},
    "26 january": {"motivation": 1.0, "devotional": 0.4},
    "deshbhakti": {"motivation": 1.0, "devotional": 0.6},
    "army": {"motivation": 0.9, "sad": 0.2},
    "soldier": {"motivation": 0.9, "sad": 0.3},
    "jawan": {"motivation": 0.9, "sad": 0.3},
    "fauji": {"motivation": 0.9, "sad": 0.3},
    "shaheed": {"motivation": 0.8, "sad": 0.6, "devotional": 0.4},
    "martyr": {"motivation": 0.8, "sad": 0.6},
    "freedom": {"motivation": 0.9, "happy": 0.4},
    "swatantrata": {"motivation": 1.0, "devotional": 0.4},
    "vande mataram": {"motivation": 1.0, "devotional": 0.6},

    # ---- misc contextual ----
    "drive": {"nostalgic": 0.4, "calm": 0.4, "happy": 0.3},
    "road trip": {"happy": 0.7, "motivation": 0.4},
    "monsoon": {"calm": 0.6, "romantic": 0.4, "nostalgic": 0.3},
    "wedding": {"happy": 0.8, "romantic": 0.6},
    "patriotic": {"motivation": 0.8, "devotional": 0.4},
    "healing": {"calm": 0.8, "sad": 0.4, "motivation": 0.3},
    "better": {"calm": 0.5, "motivation": 0.5, "happy": 0.4},
    "heal": {"calm": 0.8, "motivation": 0.3},
    "breakup song": {"sad": 1.0, "lonely": 0.6},
    "heartbreak song": {"sad": 1.0, "lonely": 0.6},
    "cheer": {"happy": 0.8, "motivation": 0.4},
    "sunday": {"calm": 0.5, "happy": 0.3},
    "morning": {"calm": 0.5, "happy": 0.5},
    "evening": {"calm": 0.5, "nostalgic": 0.3},
    "travel": {"happy": 0.6, "motivation": 0.4},
    "friends": {"happy": 0.3},
    "friendship": {"happy": 0.35, "nostalgic": 0.3},
    "dosti": {"happy": 0.35, "nostalgic": 0.3},
    "study": {"calm": 0.8, "motivation": 0.25},
    "exam": {"calm": 0.7, "motivation": 0.35},
    "coding": {"calm": 0.6, "motivation": 0.5},
    "focus mode": {"calm": 0.7, "motivation": 0.4},
    "wedding song": {"happy": 0.9, "romantic": 0.6},
    "sangeet": {"happy": 0.9, "romantic": 0.4},
    "garba": {"happy": 0.8, "motivation": 0.4},
    "rainy": {"calm": 0.6, "nostalgic": 0.4, "romantic": 0.3},
    "barish": {"calm": 0.6, "romantic": 0.4, "nostalgic": 0.3},
    "sleepy": {"calm": 0.9},
    "insomnia": {"calm": 0.8, "lonely": 0.4},
    # Expressions of feeling. These are direct evidence of mood and outrank the
    # company words above, which only say who you are with.
    "laugh": {"happy": 1.0},
    "laughing": {"happy": 1.0},
    "laughter": {"happy": 1.0},
    "laughs": {"happy": 1.0},
    "smiling": {"happy": 0.85},
    "giggle": {"happy": 0.9},
    "giggling": {"happy": 0.9},
    "hasna": {"happy": 1.0},
    "hansna": {"happy": 1.0},
    "hasi": {"happy": 0.95},
    "muskurahat": {"happy": 0.85},
    "muskurana": {"happy": 0.85},
    "weeping": {"sad": 0.9},
    "sobbing": {"sad": 0.95},
    "missing someone": {"lonely": 0.9, "sad": 0.5, "romantic": 0.4},
    "long drive": {"calm": 0.5, "happy": 0.5, "nostalgic": 0.4},
    "highway": {"happy": 0.5, "motivation": 0.4},
}

# Negation / intensity handling for the fallback analyser.
NEGATIONS = {"not", "no", "never", "dont", "don't", "isn't", "nahi", "नहीं"}
INTENSIFIERS = {"very": 1.5, "really": 1.4, "so": 1.3, "extremely": 1.7, "super": 1.4,
                "bahut": 1.5, "bohot": 1.5, "thoda": 0.6, "slightly": 0.6, "little": 0.6,
                "kinda": 0.7, "somewhat": 0.7, "बहुत": 1.5, "थोड़ा": 0.6}

# --------------------------------------------------------------------------
# Catalogue tag -> emotion profile. Used ONLY for the genre-compatibility term
# of the final score (w5), never as a substitute for the analysed signals.
# --------------------------------------------------------------------------
TAG_EMOTIONS: dict[str, dict[str, float]] = {
    "romantic":   {"romantic": 1.0, "calm": 0.3},
    "sad":        {"sad": 1.0, "lonely": 0.4},
    "breakup":    {"sad": 1.0, "lonely": 0.8, "angry": 0.3},
    "lonely":     {"lonely": 1.0, "sad": 0.6},
    "happy":      {"happy": 1.0},
    "party":      {"happy": 0.9, "motivation": 0.6},
    "dance":      {"happy": 0.8, "motivation": 0.6},
    "energetic":  {"motivation": 0.9, "happy": 0.5},
    "motivational": {"motivation": 1.0},
    "calm":       {"calm": 1.0},
    "nostalgic":  {"nostalgic": 1.0},
    "devotional": {"devotional": 1.0, "calm": 0.5},
    "sufi":       {"devotional": 0.7, "calm": 0.6, "romantic": 0.3},
    "folk":       {"happy": 0.6, "nostalgic": 0.5},
    "patriotic":  {"motivation": 0.8, "devotional": 0.4},
    "indie":      {"calm": 0.6, "nostalgic": 0.4, "romantic": 0.3},
    "angry":      {"angry": 1.0},
}

GENRE_EMOTIONS: dict[str, dict[str, float]] = {
    "Romantic":    {"romantic": 1.0, "calm": 0.3},
    "Sad":         {"sad": 1.0, "lonely": 0.5},
    "Happy":       {"happy": 1.0},
    "Party":       {"happy": 0.9, "motivation": 0.6},
    "Motivational": {"motivation": 1.0},
    "Calm":        {"calm": 1.0},
    "Sufi":        {"devotional": 0.7, "calm": 0.6},
    "Devotional":  {"devotional": 1.0, "calm": 0.5},
    "Folk":        {"happy": 0.6, "nostalgic": 0.5},
    "Patriotic":   {"motivation": 0.8, "devotional": 0.4},
    "Indie":       {"calm": 0.6, "nostalgic": 0.4},
    "Old Classic": {"nostalgic": 1.0, "calm": 0.4},
    "90s":         {"nostalgic": 0.9, "romantic": 0.4},
    "2000s":       {"nostalgic": 0.7, "romantic": 0.3},
}

MOOD_PRESETS: dict[str, str] = {
    "happy":      "I'm feeling happy and cheerful, give me upbeat Hindi songs",
    "sad":        "I'm feeling sad and low, I want emotional Hindi songs",
    "romantic":   "I'm in a romantic mood, I want beautiful Hindi love songs",
    "energetic":  "I want high energy Hindi songs to pump me up for a workout",
    "calm":       "I feel stressed, I want calm and peaceful Hindi songs to relax",
    "nostalgic":  "I'm feeling nostalgic, I want old Hindi songs full of memories",
    "devotional": "I want peaceful devotional Hindi bhajans and spiritual music",
    "party":      "I want Hindi party songs to dance to with friends",
}


# ---------------------------------------------------------------------------
# SUBJECTS, not emotions.
#
# "shivaji", "ganpati", "marathi" describe *what a song is about* or *what
# language it is in*. Treating them as moods was a real bug: it turned
# "energetic shivaji maharaj songs" into a generic high-arousal query that
# returned party songs. These are matched against song text instead, and never
# contribute to the valence/arousal estimate.
# ---------------------------------------------------------------------------

TOPIC_TERMS: dict[str, list[str]] = {
    # subject -> words to look for in a song's title / album / tags
    "shivaji":     ["shivaji", "shivba", "maratha", "farzand", "veer daudale", "powada"],
    "maharaj":     ["maharaj", "shivba", "shivaji"],
    "maratha":     ["maratha", "shivaji", "shivba"],
    "powada":      ["powada", "shivaji", "shivba"],
    "ganpati":     ["ganpati", "ganesh", "morya", "ganaraya", "bappa"],
    "ganesh":      ["ganesh", "ganpati", "morya", "ganaraya", "bappa"],
    "bappa":       ["bappa", "morya", "ganpati"],
    "vitthal":     ["vitthal", "pandhari", "abhang", "mauli"],
    "krishna":     ["krishna", "keshavam", "govind", "murari", "achyutam"],
    "ram":         ["ram", "raghupati", "ramayan", "shri ram"],
    "hanuman":     ["hanuman", "chalisa"],
    "durga":       ["durga", "aigiri", "nandini", "mahishasura"],
    "shiv":        ["shiv", "tandav", "malhar", "khandoba"],
    "holi":        ["holi", "rang barse", "balam pichkari", "rang de"],
    "diwali":      ["diwali", "deepavali"],
    "navratri":    ["navratri", "garba", "dandiya"],
    "wedding":     ["shaadi", "mehndi", "sangeet", "baraat", "dulhania"],
    "shaadi":      ["shaadi", "mehndi", "sangeet", "baraat", "dulhania"],
    "independence": ["watan", "desh", "vande mataram", "tiranga", "bharat",
                     "hindustan", "saare jahan", "mitti", "azadi"],
    "republic":    ["watan", "desh", "vande mataram", "bharat", "jana gana"],
    "army":        ["watan", "border", "sandese", "kargil", "fauji", "mitti"],
    "soldier":     ["watan", "border", "sandese", "kargil", "fauji", "mitti"],
    "desh":        ["desh", "watan", "bharat", "hindustan", "vande mataram"],
    "bharat":      ["bharat", "desh", "watan", "hindustan", "vande mataram"],
    "hindustan":   ["hindustan", "bharat", "desh", "watan"],
    "india":       ["india", "bharat", "hindustan", "desh", "watan"],
    "tiranga":     ["tiranga", "watan", "desh", "vande mataram"],
    "sufi":        ["sufi", "qawwali", "khwaja", "maula", "allah", "bulleya"],
    "qawwali":     ["qawwali", "sufi", "khwaja", "dama dam"],
    "lavani":      ["lavani", "apsara", "vajle", "pinga", "kombdi"],
    "abhang":      ["abhang", "vitthal", "pandhari", "tukaram"],
    "bhajan":      ["bhajan", "aarti", "chalisa", "stotram"],
    "gym":         [],   # a mood, not a subject - listed so it is never a topic
}

# Words that name a LANGUAGE rather than a feeling. These switch the library.
LANGUAGE_HINTS: dict[str, str] = {
    "hindi": "hi", "bollywood": "hi", "हिंदी": "hi",
    "marathi": "mr", "मराठी": "mr", "maharashtrian": "mr",
}
