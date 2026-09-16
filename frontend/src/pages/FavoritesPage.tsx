import { Heart, Play } from 'lucide-react'
import { SongRow } from '@/components/SongRow'
import { EmptyState, ErrorState, RowSkeleton } from '@/components/ui/States'
import { useAsync } from '@/hooks/useAsync'
import { api } from '@/services/api'
import { usePlayer } from '@/store/player'
import { useLibrary } from '@/store/library'

export function FavoritesPage() {
  const favIds = useLibrary((s) => s.favorites)
  const { data, loading, error, reload } = useAsync(() => api.favorites(), [favIds.size])
  const playQueue = usePlayer((s) => s.playQueue)

  return (
    <div className="mx-auto max-w-[1100px] px-5 pb-16 pt-10 sm:px-8">
      <header className="mb-7 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-semibold text-white sm:text-4xl">Favourites</h1>
          <p className="mt-1.5 text-slate-400">{data?.length ?? 0} songs you’ve saved.</p>
        </div>
        {!!data?.length && (
          <button className="btn-primary px-4 py-2 text-sm" onClick={() => playQueue(data, 0)}>
            <Play className="h-4 w-4 fill-current" /> Play all
          </button>
        )}
      </header>

      {loading && <RowSkeleton count={6} />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.length === 0 && (
        <EmptyState
          icon={<Heart className="h-6 w-6" />}
          title="No favourites yet"
          description="Tap the heart on any song and it’ll show up here."
        />
      )}
      {data && data.length > 0 && (
        <div className="card divide-y divide-white/[.04] p-2">
          {data.map((song, i) => <SongRow key={song.id} song={song} queue={data} index={i} />)}
        </div>
      )}
    </div>
  )
}
