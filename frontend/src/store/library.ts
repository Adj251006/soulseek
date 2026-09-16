import { create } from 'zustand'
import { api } from '@/services/api'
import type { PlaylistSummary } from '@/types'

interface LibraryState {
  favorites: Set<string>
  playlists: PlaylistSummary[]
  loaded: boolean
  refresh: () => Promise<void>
  refreshPlaylists: () => Promise<void>
  isFavorite: (id: string) => boolean
  toggleFavorite: (id: string) => Promise<void>
}

export const useLibrary = create<LibraryState>((set, get) => ({
  favorites: new Set(),
  playlists: [],
  loaded: false,

  refresh: async () => {
    try {
      const [favs, lists] = await Promise.all([api.favorites(), api.playlists()])
      set({ favorites: new Set(favs.map((s) => s.id)), playlists: lists, loaded: true })
    } catch {
      set({ loaded: true })
    }
  },

  refreshPlaylists: async () => {
    try {
      set({ playlists: await api.playlists() })
    } catch { /* keep the previous list */ }
  },

  isFavorite: (id) => get().favorites.has(id),

  toggleFavorite: async (id) => {
    // optimistic
    const next = new Set(get().favorites)
    next.has(id) ? next.delete(id) : next.add(id)
    set({ favorites: next })
    try {
      const res = await api.toggleFavorite(id)
      const confirmed = new Set(get().favorites)
      res.isFavorite ? confirmed.add(id) : confirmed.delete(id)
      set({ favorites: confirmed })
    } catch {
      const revert = new Set(get().favorites)
      revert.has(id) ? revert.delete(id) : revert.add(id)
      set({ favorites: revert })
    }
  },
}))
