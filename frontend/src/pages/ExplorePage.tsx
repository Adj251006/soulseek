import { Link } from 'react-router-dom'
import { ChevronRight } from 'lucide-react'
import { SongCard } from '@/components/SongCard'
import { CardSkeleton, EmptyState, ErrorState } from '@/components/ui/States'
import { useAsync } from '@/hooks/useAsync'
import { api } from '@/services/api'
import { useLanguage } from '@/store/language'

export function ExplorePage() {
  const language = useLanguage((s) => s.language)
  const { data, loading, error, reload } = useAsync(() => api.explore(language), [language])

  return (
    <div className="mx-auto max-w-[1400px] px-5 pb-16 pt-10 sm:px-8">
      <header className="mb-8">
        <h1 className="font-display text-3xl font-semibold text-white sm:text-4xl">Explore</h1>
        <p className="mt-1.5 text-slate-400">
          The whole {language === 'mr' ? 'Marathi' : language === 'all' ? '' : 'Hindi'} catalogue, sorted by feeling.
        </p>
      </header>

      {loading && <div className="space-y-10">{[0, 1].map((i) => <CardSkeleton key={i} count={4} />)}</div>}
      {error && <ErrorState message={error} onRetry={reload} />}
      {data && data.length === 0 && (
        <EmptyState title="Catalogue is empty" description="Run the preprocessing pipeline to populate it." />
      )}

      {data && (
        <div className="space-y-12">
          {data.map((section) => (
            <section key={section.key}>
              <div className="mb-4 flex items-end justify-between">
                <div>
                  <h2 className="font-display text-xl font-semibold text-white">{section.title}</h2>
                  {section.subtitle && <p className="mt-0.5 text-sm text-slate-500">{section.subtitle}</p>}
                </div>
                <Link
                  to={`/search?q=${encodeURIComponent(section.title)}`}
                  className="flex items-center gap-1 text-xs text-slate-500 hover:text-white"
                >
                  See all <ChevronRight className="h-3.5 w-3.5" />
                </Link>
              </div>
              <div className="flex gap-4 overflow-x-auto pb-3 no-scrollbar">
                {section.songs.map((song, i) => (
                  <div key={song.id} className="w-[210px] shrink-0">
                    <SongCard song={song} queue={section.songs} index={i} />
                  </div>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}
    </div>
  )
}
