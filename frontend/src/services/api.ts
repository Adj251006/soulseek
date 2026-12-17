import type {
  ExploreSection, LanguageCode, LyricsResponse, MoodHistoryEntry, MoodResult,
  Playlist, PlaylistSummary, RecommendResponse, SearchResponse, Song,
  SongFeatures, SystemInfo, Weights, WaveformResponse, FaceMoodResponse,
} from '@/types'

const BASE = '/api'

/** A user-facing error. Raw fetch/network failures never reach the UI. */
export class ApiError extends Error {
  constructor(message: string, readonly status = 0) {
    super(message)
    this.name = 'ApiError'
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(`${BASE}${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...init,
    })
  } catch {
    throw new ApiError(
      "Can't reach the SoulSeek engine. Make sure the backend is running on port 8000.",
    )
  }
  if (!res.ok) {
    let detail = `Request failed (${res.status})`
    try {
      const body = await res.json()
      if (typeof body?.detail === 'string') detail = body.detail
    } catch { /* keep the generic message */ }
    throw new ApiError(detail, res.status)
  }
  if (res.status === 204) return undefined as T
  return (await res.json()) as T
}

export const api = {
  systemInfo: () => request<SystemInfo>('/system/info'),

  songs: (params: {
    limit?: number; offset?: number; genre?: string; sort?: string
    language?: LanguageCode
  } = {}) => {
    const q = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => v !== undefined && q.set(k, String(v)))
    return request<Song[]>(`/songs?${q}`)
  },
  song: (id: string) => request<Song>(`/songs/${id}`),
  songFeatures: (id: string) => request<SongFeatures>(`/songs/${id}/features`),
  waveform: (id: string) => request<WaveformResponse>(`/songs/${id}/waveform`),
  lyrics: (id: string) => request<LyricsResponse>(`/lyrics/${id}`),
  genres: (language: LanguageCode = 'hi') =>
    request<{ genre: string; count: number }[]>(`/songs/genres?language=${language}`),

  analyzeMood: (query: string) =>
    request<MoodResult>('/mood/analyze', { method: 'POST', body: JSON.stringify({ query }) }),
  moodPresets: () => request<Record<string, string>>('/mood/presets'),
  moodHistory: (limit = 20) => request<MoodHistoryEntry[]>(`/mood/history?limit=${limit}`),
  clearMoodHistory: () => request<{ ok: boolean }>('/mood/history', { method: 'DELETE' }),
  deleteMoodEntry: (id: number) =>
    request<{ ok: boolean }>(`/mood/history/${id}`, { method: 'DELETE' }),

  recommend: (body: {
    query: string; limit?: number; weights?: Weights; genre?: string
    maxPerArtist?: number; excludeIds?: string[]; saveToHistory?: boolean
    language?: LanguageCode
  }) => request<RecommendResponse>('/recommend', { method: 'POST', body: JSON.stringify(body) }),

  /** Camera mood input. Frames are data: URLs; the server keeps none of them. */
  readFace: (frames: string[]) =>
    request<FaceMoodResponse>('/mood/face', {
      method: 'POST', body: JSON.stringify({ frames }),
    }),
  recommendFromFace: (body: {
    expressions: Record<string, number>; extraText?: string
    language?: LanguageCode; limit?: number; maxPerArtist?: number
  }) => request<RecommendResponse>('/recommend/face', {
    method: 'POST', body: JSON.stringify(body),
  }),

  search: (q: string, mode: 'auto' | 'text' | 'mood' = 'auto', limit = 30,
           language: LanguageCode = 'hi') =>
    request<SearchResponse>(
      `/search?q=${encodeURIComponent(q)}&mode=${mode}&limit=${limit}&language=${language}`),

  explore: (language: LanguageCode = 'hi') =>
    request<ExploreSection[]>(`/explore?language=${language}`),

  playlists: () => request<PlaylistSummary[]>('/playlists'),
  playlist: (id: number) => request<Playlist>(`/playlists/${id}`),
  createPlaylist: (body: { name: string; description?: string; songIds?: string[] }) =>
    request<PlaylistSummary>('/playlists', { method: 'POST', body: JSON.stringify(body) }),
  renamePlaylist: (id: number, name: string, description?: string) =>
    request<PlaylistSummary>(`/playlists/${id}`, {
      method: 'PATCH', body: JSON.stringify({ name, description }),
    }),
  deletePlaylist: (id: number) =>
    request<{ ok: boolean }>(`/playlists/${id}`, { method: 'DELETE' }),
  addToPlaylist: (id: number, songIds: string[]) =>
    request<{ ok: boolean; added: number }>(`/playlists/${id}/songs`, {
      method: 'POST', body: JSON.stringify({ songIds }),
    }),
  removeFromPlaylist: (id: number, songId: string) =>
    request<{ ok: boolean }>(`/playlists/${id}/songs/${songId}`, { method: 'DELETE' }),

  favorites: () => request<Song[]>('/favorites'),
  toggleFavorite: (songId: string) =>
    request<{ ok: boolean; isFavorite: boolean }>(`/favorites/${songId}/toggle`, { method: 'POST' }),
}
