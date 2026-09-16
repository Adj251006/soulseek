import { Link, useNavigate } from 'react-router-dom'
import { Clock, Trash2 } from 'lucide-react'
import { EmptyState, ErrorState, RowSkeleton } from '@/components/ui/States'
import { MoodPlane } from '@/components/ui/MoodPlane'
import { useAsync } from '@/hooks/useAsync'
import { api } from '@/services/api'
import { relativeDate } from '@/utils/format'

export function HistoryPage() {
  const { data, loading, error, reload } = useAsync(() => api.moodHistory(50), [])
  const navigate = useNavigate()

  return (
    <div className="mx-auto max-w-[900px] px-5 pb-16 pt-10 sm:px-8">
      <header className="mb-7 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-semibold text-white sm:text-4xl">Your recent moods</h1>
          <p className="mt-1.5 text-slate-400">Every mood you’ve searched, stored locally.</p>
        </div>
        {!!data?.length && (
          <button
            className="btn-ghost px-3.5 py-2 text-sm"
            onClick={async () => { await api.clearMoodHistory().catch(() => {}); reload() }}
          >
            <Trash2 className="h-4 w-4" /> Clear all
          </button>
        )}
      </header>

      {loading && <RowSkeleton count={5} />}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.length === 0 && (
        <EmptyState
          icon={<Clock className="h-6 w-6" />}
          title="No mood searches yet"
          description="Describe how you’re feeling on the home page and it’ll be remembered here."
          action={<Link to="/" className="btn-primary mt-2 px-5 py-2.5 text-sm">Find my mood</Link>}
        />
      )}

      {data && data.length > 0 && (
        <ul className="space-y-2.5">
          {data.map((h) => (
            <li key={h.id}>
              <div className="card group flex items-center gap-4 p-4 transition hover:border-white/15">
                <button
                  className="flex min-w-0 flex-1 items-center gap-4 text-left"
                  onClick={() => navigate(`/results?q=${encodeURIComponent(h.query)}`)}
                >
                  <MoodPlane valence={h.valence ?? 0.5} arousal={h.arousal ?? 0.5} size={54} compact />
                  <div className="min-w-0">
                    <p className="truncate text-sm text-slate-200 group-hover:text-white">“{h.query}”</p>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {h.label ?? '—'} · V {h.valence?.toFixed(2) ?? '—'} · A {h.arousal?.toFixed(2) ?? '—'} · {relativeDate(h.createdAt)}
                    </p>
                  </div>
                </button>
                <button
                  aria-label="Delete"
                  className="grid h-9 w-9 shrink-0 place-items-center rounded-full text-slate-500 transition hover:bg-rose-500/10 hover:text-rose-300"
                  onClick={async () => { await api.deleteMoodEntry(h.id).catch(() => {}); reload() }}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
