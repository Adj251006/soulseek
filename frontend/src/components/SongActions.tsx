import { useEffect, useRef, useState } from 'react'
import clsx from 'clsx'
import { Check, Heart, ListPlus, Plus } from 'lucide-react'
import { api } from '@/services/api'
import { useLibrary } from '@/store/library'

export function FavoriteButton({ songId, className }: { songId: string; className?: string }) {
  const isFav = useLibrary((s) => s.favorites.has(songId))
  const toggle = useLibrary((s) => s.toggleFavorite)
  return (
    <button
      type="button"
      aria-label={isFav ? 'Remove from favourites' : 'Add to favourites'}
      onClick={(e) => { e.stopPropagation(); e.preventDefault(); void toggle(songId) }}
      className={clsx(
        'grid h-9 w-9 place-items-center rounded-full transition-all active:scale-90',
        isFav ? 'text-rose-400 hover:bg-rose-400/10' : 'text-slate-400 hover:bg-white/10 hover:text-white',
        className,
      )}
    >
      <Heart className={clsx('h-4 w-4 transition-transform', isFav && 'fill-current scale-110')} />
    </button>
  )
}

export function AddToPlaylistButton({ songId, className }: { songId: string; className?: string }) {
  const [open, setOpen] = useState(false)
  const [added, setAdded] = useState<number | null>(null)
  const [creating, setCreating] = useState(false)
  const [name, setName] = useState('')
  const playlists = useLibrary((s) => s.playlists)
  const refresh = useLibrary((s) => s.refreshPlaylists)
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const onDoc = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false)
    }
    document.addEventListener('mousedown', onDoc)
    return () => document.removeEventListener('mousedown', onDoc)
  }, [open])

  async function add(id: number) {
    try {
      await api.addToPlaylist(id, [songId])
      setAdded(id)
      void refresh()
      setTimeout(() => { setAdded(null); setOpen(false) }, 900)
    } catch { setOpen(false) }
  }

  async function create() {
    if (!name.trim()) return
    try {
      const pl = await api.createPlaylist({ name: name.trim(), songIds: [songId] })
      setName(''); setCreating(false); setAdded(pl.id)
      void refresh()
      setTimeout(() => { setAdded(null); setOpen(false) }, 900)
    } catch { setCreating(false) }
  }

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        aria-label="Add to playlist"
        onClick={(e) => { e.stopPropagation(); e.preventDefault(); setOpen((o) => !o) }}
        className={clsx(
          'grid h-9 w-9 place-items-center rounded-full text-slate-400 transition-all',
          'hover:bg-white/10 hover:text-white active:scale-90', className,
        )}
      >
        <ListPlus className="h-4 w-4" />
      </button>

      {open && (
        <div
          onClick={(e) => { e.stopPropagation(); e.preventDefault() }}
          className="absolute bottom-full right-0 z-40 mb-2 w-60 overflow-hidden rounded-xl border border-white/10 bg-ink-850/95 p-1.5 shadow-glow backdrop-blur-xl"
        >
          <p className="px-2.5 py-1.5 text-[11px] font-semibold uppercase tracking-widest text-slate-500">
            Add to playlist
          </p>
          <div className="max-h-56 overflow-y-auto">
            {playlists.length === 0 && (
              <p className="px-2.5 py-3 text-xs text-slate-500">No playlists yet.</p>
            )}
            {playlists.map((p) => (
              <button
                key={p.id}
                onClick={() => void add(p.id)}
                className="flex w-full items-center justify-between gap-2 rounded-lg px-2.5 py-2 text-left text-sm text-slate-300 hover:bg-white/[.07] hover:text-white"
              >
                <span className="truncate">{p.name}</span>
                {added === p.id
                  ? <Check className="h-4 w-4 shrink-0 text-emerald-400" />
                  : <span className="shrink-0 text-xs text-slate-500">{p.songCount}</span>}
              </button>
            ))}
          </div>
          <div className="mt-1 border-t border-white/[.07] pt-1.5">
            {creating ? (
              <div className="flex gap-1.5 px-1">
                <input
                  autoFocus value={name} onChange={(e) => setName(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && void create()}
                  placeholder="Playlist name"
                  className="min-w-0 flex-1 rounded-lg bg-white/[.06] px-2.5 py-1.5 text-sm text-white placeholder:text-slate-500 focus:outline-none"
                />
                <button onClick={() => void create()} className="btn-primary px-2.5 text-xs">Add</button>
              </div>
            ) : (
              <button
                onClick={() => setCreating(true)}
                className="flex w-full items-center gap-2 rounded-lg px-2.5 py-2 text-sm text-slate-300 hover:bg-white/[.07] hover:text-white"
              >
                <Plus className="h-4 w-4" /> New playlist
              </button>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
