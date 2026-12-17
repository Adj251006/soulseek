/** Mirrors backend/app/models/schemas.py one-for-one. */

export interface AudioProfile {
  bpm: number | null
  energy: number | null
  valence: number | null
  arousal: number | null
  danceability: number | null
  acousticness: number | null
  brightness: number | null
  analysisSource: string | null
}

export interface LyricsMood {
  primaryEmotion: string | null
  primaryEmotionLabel: string | null
  secondaryEmotions: string[]
  valence: number | null
  arousal: number | null
  emotions: Record<string, number>
  wordCount: number
  excerpt: string | null
  analysisSource: string | null
}

export type PreviewKind = 'none' | 'preview' | 'full' | 'synthetic'

export interface Song {
  id: string
  title: string
  artist: string
  album: string | null
  year: number | null
  genre: string | null
  tags: string[]
  era: string | null
  language: string
  durationMs: number | null
  artworkUrl: string | null
  audioUrl: string | null
  externalUrl: string | null
  previewKind: PreviewKind
  hasLyrics: boolean
  hasAudio: boolean
  audio: AudioProfile
  lyricsMood: LyricsMood
  isFavorite: boolean
}

export interface MoodResult {
  query: string
  label: string
  quadrant: string
  valence: number
  arousal: number
  confidence: number
  primaryEmotion: string
  secondaryEmotions: string[]
  emotions: Record<string, number>
  matchedTerms: string[]
  targetAudio: Record<string, number>
  signals: Record<string, unknown>
}

export type SignalKey = 'lyrics' | 'audio' | 'semantic' | 'clap' | 'genre'

export interface SignalBreakdown {
  key: SignalKey
  label: string
  score: number
  raw: number
  weight: number
  available: boolean
}

export interface Recommendation {
  song: Song
  score: number
  matchPercent: number
  signals: SignalBreakdown[]
  reasons: string[]
  missing: string[]
}

export interface Weights {
  lyricsWeight: number
  audioWeight: number
  semanticWeight: number
  clapWeight: number
  genreWeight: number
}

export interface PipelineInfo {
  embeddingBackend: string
  embeddingIsRealModel: boolean
  clapBackend: string
  clapIsRealModel: boolean
  emotionBackend: string
  caption: string | null
  signalCoverage: Record<string, number>
  weights: Record<string, number>
}

export interface TitleMatch {
  song: Song
  score: number
  field: 'title' | 'artist'
}

export interface RecommendResponse {
  mood: MoodResult
  results: Recommendation[]
  pipeline: PipelineInfo
  tookMs: number
  total: number
  language: LanguageCode
  languageSwitched: boolean
  topicTerms: string[]
  titleMatches: TitleMatch[]
  looksLikeTitle: boolean
}

export interface FaceMoodResponse {
  available: boolean
  backend: string
  model: string | null
  detail: string | null
  framesSent: number
  framesWithFace: number
  expressions: Record<string, number>
  expressiveMass: number
  noClearExpression: boolean
  mood: MoodResult | null
  notDetectable: string[]
}

export type LanguageCode = 'hi' | 'mr' | 'all'

export interface SearchResponse {
  query: string
  songs: Song[]
  total: number
  interpretedAsMood: boolean
  mood: MoodResult | null
  language: LanguageCode
}

export interface PlaylistSummary {
  id: number
  name: string
  description: string | null
  coverMood: string | null
  isGenerated: boolean
  songCount: number
  createdAt: string | null
  artworkUrls: string[]
}

export interface Playlist extends PlaylistSummary {
  songs: Song[]
}

export interface MoodHistoryEntry {
  id: number
  query: string
  label: string | null
  valence: number | null
  arousal: number | null
  createdAt: string
}

export interface ExploreSection {
  key: string
  title: string
  subtitle: string | null
  songs: Song[]
}

export interface SystemInfo {
  ready: boolean
  songs: number
  byLanguage: Record<string, number>
  withAudio: number
  withLyrics: number
  withSemantic: number
  withClap: number
  embeddingBackend: string
  embeddingIsRealModel: boolean
  clapBackend: string
  clapIsRealModel: boolean
  useRealModels: boolean
  weights: Record<string, number>
  databasePath: string
  builtAt: string | null
}

export interface LyricsResponse {
  available: boolean
  lyrics: string | null
  message?: string
  primaryEmotion?: string | null
  analysisSource?: string | null
  wordCount?: number
}

export interface SongFeatures {
  available: boolean
  reason?: string
  bpm?: number
  tempo_confidence?: number
  rms_energy?: number
  energy?: number
  valence?: number
  danceability?: number
  acousticness?: number
  brightness?: number
  spectral_centroid?: number
  spectral_bandwidth?: number
  spectral_rolloff?: number
  zero_crossing_rate?: number
  onset_rate?: number
  arousal?: number
  analysis_source?: string
  mfcc?: number[]
  chroma?: number[]
  spectral_contrast?: number[]
}

export interface WaveformResponse {
  available: boolean
  peaks: number[]
}
