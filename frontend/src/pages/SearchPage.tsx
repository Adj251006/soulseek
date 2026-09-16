import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Search, Sparkles } from 'lucide-react'
import { SongRow } from '@/components/SongRow'
import { EmptyState, ErrorState, RowSkeleton } from '@/components/ui/States'
import { api, ApiError } from '@/services/api'
import type { SearchResponse } from '@/types'
import { useLanguage } from '@/store/language'

export function SearchPage() {
  const [params, setParams] = useSearchParams()
  const q = params.get('q') ?? ''
  const [input, setInput] = useState(q)
  const [data, setData] = useState<SearchResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const language = useLanguage((s) => s.language)

  useEffect(() => { setInput(q) }, [q])

  useEffect(() => {
    if (!q.trim()) { setData(null); return }
    let alive = true
    setLoading(true); setError(null)
    api.search(q, 'auto', 40, language)
      .then((r) => alive && setData(r))
      .catch((e) => alive && setError(e instanceof ApiError ? e.message : 'Search failed.'))
      .finally(() => alive && setLoading(false))
    return () => { alive = false }
  }, [q, language])

  return (
    <div className="mx-auto max-w-[1100px] px-5 pb-16 pt-10 sm:px-8">
      <h1 className="font-display text-3xl font-semibold text-white sm:text-4xl">Search</h1>
      <p className="mt-1.5 text-slate-400">
        Song, artist, album, genre — or just describe a mood and SoulSeek will read it.
      </p>

      <form
        onSubmit={(e) => { e.preventDefault(); setParams(input.trim() ? { q: input.trim() } : {}) }}
        className="mt-6 flex gap-2"
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-4 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Arijit Singh · 90s · sad songs for a rainy evening"
            className="w-full rounded-xl border border-white/10 bg-ink-850/70 py-3 pl-11 pr-4 text-sm text-white placeholder:text-slate-500 backdrop-blur focus:border-accent/45 focus:outline-none"
          />
        </div>
        <button className="btn-primary px-5 text-sm" type="submit">Search</button>
      </form>

      <div className="mt-8">
        {loading && <RowSkeleton count={8} />}
        {error && <ErrorState message={error} />}
        {!loading && !error && !q.trim() && (
          <EmptyState title="Search the catalogue" description="Song, artist, album, genre — or a whole sentence about how you feel." />
        )}
        {!loading && !error && data && data.songs.length === 0 && (
          <EmptyState
            title={`No results for “${data.query}”`}
            description="Try a different spelling, an artist name, or describe the mood in a sentence."
          />
        )}
        {!loading && data && data.songs.length > 0 && (
          <>
            {data.interpretedAsMood && data.mood && (
              <div className="card mb-4 flex flex-wrap items-center gap-2 px-4 py-3 text-sm">
                <Sparkles className="h-4 w-4 text-violet-300" />
                <span className="text-slate-300">Read as a mood:</span>
                <span className="font-medium text-white">{data.mood.label}</span>
                <span className="text-xs text-slate-500">
                  V {data.mood.valence.toFixed(2)} · A {data.mood.arousal.toFixed(2)}
                </span>
              </div>
            )}
            <p className="mb-2 text-xs text-slate-500">{data.total} result{data.total === 1 ? '' : 's'}</p>
            <div className="card divide-y divide-white/[.04] p-2">
              {data.songs.map((song, i) => (
                <SongRow key={song.id} song={song} queue={data.songs} index={i} />
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
