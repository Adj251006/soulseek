import { useEffect, useState } from 'react'
import clsx from 'clsx'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, Check, Pencil, Play, Plus, Search, Shuffle, Trash2, X } from 'lucide-react'
import { SongRow } from '@/components/SongRow'
import { Artwork } from '@/components/ui/Artwork'
import { useToast } from '@/components/Toast'
import { useLanguage } from '@/store/language'
import type { Song } from '@/types'
import { EmptyState, ErrorState, RowSkeleton } from '@/components/ui/States'
import { useAsync } from '@/hooks/useAsync'
import { api } from '@/services/api'
import { usePlayer } from '@/store/player'
import { useLibrary } from '@/store/library'

export function PlaylistDetailPage() {
  const { id = '' } = useParams()
  const pid = Number(id)
  const navigate = useNavigate()
  const { data, loading, error, reload } = useAsync(() => api.playlist(pid), [pid])
  const playQueue = usePlayer((s) => s.playQueue)
  const toggleShuffle = usePlayer((s) => s.toggleShuffle)
  const shuffle = usePlayer((s) => s.shuffle)
  const refresh = useLibrary((s) => s.refreshPlaylists)

  const [editing, setEditing] = useState(false)
  const [name, setName] = useState('')

  // --- add-songs panel ---
  const [adding, setAdding] = useState(false)
  const [term, setTerm] = useState('')
  const [hits, setHits] = useState<Song[]>([])
  const [searching, setSearching] = useState(false)
  const language = useLanguage((s) => s.language)
  const pushToast = useToast((s) => s.push)

  useEffect(() => {
    if (!adding || term.trim().length < 2) { setHits([]); return }
    let alive = true
    setSearching(true)
    const t = setTimeout(() => {
      api.search(term.trim(), 'text', 12, language)
        .then((r) => alive && setHits(r.songs))
        .catch(() => alive && setHits([]))
        .finally(() => alive && setSearching(false))
    }, 220)
    return () => { alive = false; clearTimeout(t) }
  }, [term, adding, language])

  async function addSong(song: Song) {
    try {
      await api.addToPlaylist(pid, [song.id])
      pushToast({ message: `Added “${song.title}”` })
      reload(); void refresh()
    } catch {
      pushToast({ message: 'Could not add that song.', tone: 'error' })
    }
  }

  async function rename() {
    if (!name.trim()) { setEditing(false); return }
    await api.renamePlaylist(pid, name.trim()).catch(() => {})
    setEditing(false); reload(); void refresh()
  }

  async function remove() {
    await api.deletePlaylist(pid).catch(() => {})
    void refresh()
    navigate('/playlists')
  }

  if (loading) return <div className="mx-auto max-w-[1100px] px-5 py-10 sm:px-8"><RowSkeleton count={8} /></div>
  if (error || !data) {
    return (
      <div className="mx-auto max-w-2xl px-5 py-16">
        <ErrorState message={error ?? 'Playlist not found.'} onRetry={reload} />
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-[1100px] px-5 pb-16 pt-6 sm:px-8">
      <Link to="/playlists" className="mb-6 inline-flex items-center gap-2 text-sm text-slate-500 hover:text-white">
        <ArrowLeft className="h-4 w-4" /> All playlists
      </Link>

      <header className="mb-7 flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          {editing ? (
            <div className="flex items-center gap-2">
              <input
                autoFocus value={name} onChange={(e) => setName(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && void rename()}
                className="rounded-xl border border-white/10 bg-ink-850 px-3.5 py-2 font-display text-2xl text-white focus:border-accent/45 focus:outline-none"
              />
              <button className="btn-primary px-3 py-2" onClick={() => void rename()} aria-label="Save">
                <Check className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <h1 className="flex items-center gap-3 font-display text-3xl font-semibold text-white sm:text-4xl">
              {data.name}
              {!data.isGenerated && (
                <button
                  onClick={() => { setName(data.name); setEditing(true) }}
                  className="text-slate-600 transition hover:text-white" aria-label="Rename"
                >
                  <Pencil className="h-4 w-4" />
                </button>
              )}
            </h1>
          )}
          <p className="mt-1.5 text-slate-400">
            {data.songCount} song{data.songCount === 1 ? '' : 's'}
            {data.description ? ` · ${data.description}` : ''}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button className="btn-primary px-4 py-2 text-sm" disabled={!data.songs.length}
            onClick={() => playQueue(data.songs, 0)}>
            <Play className="h-4 w-4 fill-current" /> Play
          </button>
          <button className={clsx('btn-ghost px-3.5 py-2 text-sm', adding && 'border-accent/40 text-white')}
            onClick={() => setAdding((v) => !v)}>
            <Plus className="h-4 w-4" /> Add songs
          </button>
          <button className="btn-ghost px-3.5 py-2 text-sm" onClick={toggleShuffle}>
            <Shuffle className={shuffle ? 'h-4 w-4 text-violet-300' : 'h-4 w-4'} /> Shuffle
          </button>
          {!data.isGenerated && (
            <button className="btn-ghost px-3.5 py-2 text-sm hover:border-rose-400/40 hover:text-rose-300"
              onClick={() => void remove()}>
              <Trash2 className="h-4 w-4" /> Delete
            </button>
          )}
        </div>
      </header>

      {adding && (
        <section className="card mb-5 animate-fade-up p-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
            <input
              autoFocus value={term} onChange={(e) => setTerm(e.target.value)}
              placeholder="Search a song, artist or album to add…"
              className="w-full rounded-xl border border-white/10 bg-ink-850/70 py-2.5 pl-10 pr-10 text-sm text-white placeholder:text-slate-500 focus:border-accent/45 focus:outline-none"
            />
            <button onClick={() => { setAdding(false); setTerm('') }} aria-label="Close"
              className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-500 hover:text-white">
              <X className="h-4 w-4" />
            </button>
          </div>

          {searching && <p className="mt-3 text-xs text-slate-500">Searching…</p>}
          {!searching && term.trim().length >= 2 && hits.length === 0 && (
            <p className="mt-3 text-xs text-slate-500">Nothing matched “{term.trim()}”.</p>
          )}

          <div className="mt-3 max-h-72 space-y-1 overflow-y-auto">
            {hits.map((song) => {
              const already = data.songs.some((x) => x.id === song.id)
              return (
                <div key={song.id} className="flex items-center gap-3 rounded-lg px-2 py-1.5 hover:bg-white/[.04]">
                  <Artwork song={song} className="h-9 w-9" rounded="rounded-md" />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm text-white">{song.title}</p>
                    <p className="truncate text-xs text-slate-500">
                      {song.artist}{song.year ? ` · ${song.year}` : ''}
                    </p>
                  </div>
                  <button
                    disabled={already}
                    onClick={() => void addSong(song)}
                    className={clsx('btn px-3 py-1.5 text-xs',
                      already ? 'text-slate-600' : 'btn-ghost')}
                  >
                    {already ? 'Added' : <><Plus className="h-3.5 w-3.5" /> Add</>}
                  </button>
                </div>
              )
            })}
          </div>
        </section>
      )}

      {data.songs.length === 0 ? (
        <EmptyState
          title="This playlist is empty"
          description="Use “Add songs” above to search the catalogue, or the + button on any song card."
          action={<button className="btn-primary mt-2 px-5 py-2.5 text-sm" onClick={() => setAdding(true)}>
            <Plus className="h-4 w-4" /> Add songs
          </button>}
        />
      ) : (
        <div className="card divide-y divide-white/[.04] p-2">
          {data.songs.map((song, i) => (
            <SongRow
              key={song.id} song={song} queue={data.songs} index={i}
              onRemove={async (sid) => {
                await api.removeFromPlaylist(pid, sid).catch(() => {})
                reload(); void refresh()
              }}
            />
          ))}
        </div>
      )}
    </div>
  )
}
