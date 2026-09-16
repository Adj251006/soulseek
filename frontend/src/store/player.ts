import { create } from 'zustand'
import type { Song } from '@/types'

type RepeatMode = 'off' | 'all' | 'one'

interface PlayerState {
  queue: Song[]
  index: number
  current: Song | null
  isPlaying: boolean
  position: number
  duration: number
  volume: number
  muted: boolean
  shuffle: boolean
  repeat: RepeatMode
  error: string | null

  playQueue: (songs: Song[], startIndex?: number) => void
  playSong: (song: Song, queue?: Song[]) => void
  toggle: () => void
  pause: () => void
  next: (auto?: boolean) => void
  previous: () => void
  seek: (seconds: number) => void
  setVolume: (v: number) => void
  toggleMute: () => void
  toggleShuffle: () => void
  cycleRepeat: () => void
  _sync: (patch: Partial<PlayerState>) => void
}

let audio: HTMLAudioElement | null = null
let order: number[] = []

function ensureAudio(): HTMLAudioElement {
  if (audio) return audio
  audio = new Audio()
  audio.preload = 'metadata'
  const s = () => usePlayer.getState()
  audio.addEventListener('timeupdate', () => s()._sync({ position: audio!.currentTime }))
  audio.addEventListener('loadedmetadata', () =>
    s()._sync({ duration: Number.isFinite(audio!.duration) ? audio!.duration : 0 }))
  audio.addEventListener('ended', () => s().next(true))
  audio.addEventListener('play', () => s()._sync({ isPlaying: true }))
  audio.addEventListener('pause', () => s()._sync({ isPlaying: false }))
  audio.addEventListener('error', () =>
    s()._sync({ isPlaying: false, error: 'This preview could not be played.' }))
  return audio
}

function shuffled(n: number, keepFirst: number): number[] {
  const rest = Array.from({ length: n }, (_, i) => i).filter((i) => i !== keepFirst)
  for (let i = rest.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[rest[i], rest[j]] = [rest[j], rest[i]]
  }
  return [keepFirst, ...rest]
}

function load(song: Song | null, autoplay: boolean) {
  const el = ensureAudio()
  if (!song?.audioUrl) {
    el.pause()
    el.removeAttribute('src')
    usePlayer.setState({
      isPlaying: false, position: 0, duration: 0,
      error: song ? 'No local preview is available for this song yet.' : null,
    })
    return
  }
  el.src = song.audioUrl
  el.volume = usePlayer.getState().muted ? 0 : usePlayer.getState().volume
  usePlayer.setState({ position: 0, duration: 0, error: null })
  if (autoplay) void el.play().catch(() => usePlayer.setState({ isPlaying: false }))
}

export const usePlayer = create<PlayerState>((set, get) => ({
  queue: [],
  index: -1,
  current: null,
  isPlaying: false,
  position: 0,
  duration: 0,
  volume: 0.8,
  muted: false,
  shuffle: false,
  repeat: 'off',
  error: null,

  _sync: (patch) => set(patch as PlayerState),

  playQueue: (songs, startIndex = 0) => {
    if (!songs.length) return
    const i = Math.max(0, Math.min(startIndex, songs.length - 1))
    order = get().shuffle ? shuffled(songs.length, i) : songs.map((_, k) => k)
    set({ queue: songs, index: i, current: songs[i] })
    load(songs[i], true)
  },

  playSong: (song, queue) => {
    const list = queue?.length ? queue : [song]
    const i = Math.max(0, list.findIndex((s) => s.id === song.id))
    get().playQueue(list, i)
  },

  toggle: () => {
    const el = ensureAudio()
    if (!get().current) return
    if (get().isPlaying) el.pause()
    else void el.play().catch(() => set({ isPlaying: false }))
  },

  pause: () => ensureAudio().pause(),

  next: (auto = false) => {
    const { queue, index, repeat, shuffle } = get()
    if (!queue.length) return
    if (auto && repeat === 'one') { load(queue[index], true); return }
    const seq = shuffle && order.length === queue.length ? order : queue.map((_, k) => k)
    const pos = seq.indexOf(index)
    const nextPos = pos + 1
    if (nextPos >= seq.length) {
      if (repeat === 'all') {
        const first = seq[0]
        set({ index: first, current: queue[first] })
        load(queue[first], true)
      } else {
        ensureAudio().pause()
        set({ isPlaying: false })
      }
      return
    }
    const i = seq[nextPos]
    set({ index: i, current: queue[i] })
    load(queue[i], true)
  },

  previous: () => {
    const { queue, index, position } = get()
    if (!queue.length) return
    if (position > 3) { ensureAudio().currentTime = 0; return }
    const i = index > 0 ? index - 1 : queue.length - 1
    set({ index: i, current: queue[i] })
    load(queue[i], true)
  },

  seek: (seconds) => {
    const el = ensureAudio()
    if (Number.isFinite(seconds) && Number.isFinite(el.duration)) {
      el.currentTime = Math.max(0, Math.min(seconds, el.duration))
      set({ position: el.currentTime })
    }
  },

  setVolume: (v) => {
    const vol = Math.max(0, Math.min(1, v))
    ensureAudio().volume = vol
    set({ volume: vol, muted: vol === 0 })
  },

  toggleMute: () => {
    const next = !get().muted
    ensureAudio().volume = next ? 0 : get().volume
    set({ muted: next })
  },

  toggleShuffle: () => {
    const next = !get().shuffle
    const { queue, index } = get()
    order = next && queue.length ? shuffled(queue.length, index) : []
    set({ shuffle: next })
  },

  cycleRepeat: () =>
    set({ repeat: get().repeat === 'off' ? 'all' : get().repeat === 'all' ? 'one' : 'off' }),
}))
