import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ListMusic, Plus, Sparkles } from 'lucide-react'
import { EmptyState, ErrorState } from '@/components/ui/States'
import { useAsync } from '@/hooks/useAsync'
import { api } from '@/services/api'
import { useLibrary } from '@/store/library'
import type { PlaylistSummary } from '@/types'

function Cover({ playlist }: { playlist: PlaylistSummary }) {
  const arts = playlist.artworkUrls.slice(0, 4)
  if (arts.length === 0) {
    return (
      <div className="grid aspect-square w-full place-items-center rounded-xl bg-gradient-to-br from-violet-600/40 to-fuchsia-600/30">
        <ListMusic className="h-8 w-8 text-white/70" />
      </div>
    )
  }
  return (
    <div className="grid aspect-square w-full grid-cols-2 gap-px overflow-hidden rounded-xl bg-ink-800">
      {Array.from({ length: 4 }).map((_, i) => (
        arts[i]
          ? <img key={i} src={arts[i]} alt="" loading="lazy" className="h-full w-full object-cover" />
          : <div key={i} className="bg-gradient-to-br from-violet-700/30 to-fuchsia-700/20" />
      ))}
    </div>
  )
}

export function PlaylistsPage() {
  const { data, loading, error, reload } = useAsync(() => api.playlists(), [])
  const refresh = useLibrary((s) => s.refreshPlaylists)
  const [creating, setCreating] = useState(false)
  const [name, setName] = useState('')

  async function create() {
    if (!name.trim()) return
    await api.createPlaylist({ name: name.trim() }).catch(() => {})
    setName(''); setCreating(false); reload(); void refresh()
  }

  const generated = data?.filter((p) => p.isGenerated) ?? []
  const mine = data?.filter((p) => !p.isGenerated) ?? []

  return (
    <div className="mx-auto max-w-[1400px] px-5 pb-16 pt-10 sm:px-8">
      <header className="mb-8 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-semibold text-white sm:text-4xl">Playlists</h1>
          <p className="mt-1.5 text-slate-400">Mood playlists SoulSeek built, plus your own.</p>
        </div>
        {creating ? (
          <div className="flex gap-2">
            <input
              autoFocus value={name} onChange={(e) => setName(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && void create()}
              placeholder="Playlist name"
              className="rounded-xl border border-white/10 bg-ink-850 px-3.5 py-2 text-sm text-white placeholder:text-slate-500 focus:border-accent/45 focus:outline-none"
            />
            <button className="btn-primary px-4 text-sm" onClick={() => void create()}>Create</button>
            <button className="btn-ghost px-3 text-sm" onClick={() => setCreating(false)}>Cancel</button>
          </div>
        ) : (
          <button className="btn-primary px-4 py-2 text-sm" onClick={() => setCreating(true)}>
            <Plus className="h-4 w-4" /> New playlist
          </button>
        )}
      </header>

      {loading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 8 }).map((_, i) => (
            <div key={i} className="card space-y-3 p-4">
              <div className="skeleton aspect-square w-full" />
              <div className="skeleton h-4 w-2/3" />
            </div>
          ))}
        </div>
      )}
      {error && <ErrorState message={error} onRetry={reload} />}

      {data && data.length === 0 && (
        <EmptyState
          icon={<ListMusic className="h-6 w-6" />}
          title="No playlists yet"
          description="Search a mood and hit “Save as playlist”, or create an empty one."
        />
      )}

      {generated.length > 0 && (
        <section className="mb-12">
          <h2 className="mb-4 flex items-center gap-2 font-display text-lg font-semibold text-white">
            <Sparkles className="h-4 w-4 text-violet-300" /> Generated for you
          </h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {generated.map((p) => <PlaylistTile key={p.id} playlist={p} />)}
          </div>
        </section>
      )}

      {mine.length > 0 && (
        <section>
          <h2 className="mb-4 font-display text-lg font-semibold text-white">Your playlists</h2>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {mine.map((p) => <PlaylistTile key={p.id} playlist={p} />)}
          </div>
        </section>
      )}
    </div>
  )
}

function PlaylistTile({ playlist }: { playlist: PlaylistSummary }) {
  return (
    <Link
      to={`/playlists/${playlist.id}`}
      className="card group p-3.5 transition-all duration-300 hover:-translate-y-1 hover:border-white/15 hover:shadow-glow"
    >
      <Cover playlist={playlist} />
      <h3 className="mt-3 truncate font-display text-[15px] font-semibold text-white group-hover:text-violet-200">
        {playlist.name}
      </h3>
      <p className="mt-0.5 truncate text-xs text-slate-500">
        {playlist.songCount} song{playlist.songCount === 1 ? '' : 's'}
        {playlist.description ? ` · ${playlist.description}` : ''}
      </p>
    </Link>
  )
}
