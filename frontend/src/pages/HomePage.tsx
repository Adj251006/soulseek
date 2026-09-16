import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowRight, Clock, Waves } from 'lucide-react'
import { MoodInput } from '@/components/MoodInput'
import { SongCard } from '@/components/SongCard'
import { CardSkeleton } from '@/components/ui/States'
import { useAsync } from '@/hooks/useAsync'
import { api } from '@/services/api'
import { relativeDate } from '@/utils/format'
import type { MoodHistoryEntry, Song } from '@/types'
import { useLanguage } from '@/store/language'

export function HomePage() {
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const [presets, setPresets] = useState<Record<string, string>>({})
  const [history, setHistory] = useState<MoodHistoryEntry[]>([])

  const language = useLanguage((s) => s.language)
  const picks = useAsync<Song[]>(() => api.songs({ limit: 8, sort: 'year', language }), [language])

  useEffect(() => {
    api.moodPresets().then(setPresets).catch(() => setPresets({}))
    api.moodHistory(4).then(setHistory).catch(() => setHistory([]))
  }, [])

  function submit(raw: string) {
    const q = raw.startsWith('__preset__')
      ? presets[raw.replace('__preset__', '')] ?? raw.replace('__preset__', '')
      : raw
    navigate(`/results?q=${encodeURIComponent(q)}`)
  }

  return (
    <div className="mx-auto max-w-[1400px] px-5 pb-16 pt-10 sm:px-8 sm:pt-16">
      {/* hero */}
      <section className="animate-fade-up text-center">
        <span className="inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/[.04] px-3.5 py-1.5 text-xs text-slate-400">
          <Waves className="h-3.5 w-3.5 text-violet-300" />
          AI-based mood recommendation · Hindi music
        </span>

        <h1 className="mx-auto mt-6 max-w-4xl font-display text-4xl font-semibold leading-[1.1] tracking-tight text-gradient sm:text-6xl">
          Music that understands<br className="hidden sm:block" /> how you feel.
        </h1>

        <p className="mx-auto mt-5 max-w-2xl text-[15px] leading-relaxed text-slate-400 sm:text-base">
          Tell SoulSeek what’s on your mind. Our AI looks beyond genres to understand
          the emotion in your words, lyrics, and sound.
        </p>

        <div className="mx-auto mt-9 max-w-3xl">
          <MoodInput value={query} onChange={setQuery} onSubmit={submit} autoFocus />
        </div>
      </section>

      {/* recent moods */}
      {history.length > 0 && (
        <section className="mt-12 animate-fade-up">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="flex items-center gap-2 font-display text-sm font-semibold text-slate-300">
              <Clock className="h-4 w-4 text-slate-500" /> Pick up where you left off
            </h2>
            <Link to="/history" className="text-xs text-slate-500 hover:text-white">All history</Link>
          </div>
          <div className="flex gap-2.5 overflow-x-auto pb-2 no-scrollbar">
            {history.map((h) => (
              <button
                key={h.id}
                onClick={() => submit(h.query)}
                className="card group shrink-0 max-w-[280px] px-4 py-3 text-left transition hover:border-white/15"
              >
                <p className="truncate text-sm text-slate-200 group-hover:text-white">“{h.query}”</p>
                <p className="mt-1 text-[11px] text-slate-500">
                  {h.label} · {relativeDate(h.createdAt)}
                </p>
              </button>
            ))}
          </div>
        </section>
      )}

      {/* how it works */}
      <section className="mt-14 grid gap-4 sm:grid-cols-3">
        {[
          { n: '01', t: 'You describe the feeling', d: 'Plain English, Hindi or Hinglish — a sentence, not a genre.' },
          { n: '02', t: 'Five signals are compared', d: 'Lyrics emotion, audio profile, semantic meaning, CLAP and genre fit.' },
          { n: '03', t: 'You see why', d: 'Every recommendation opens up to show the exact score behind it.' },
        ].map((s, i) => (
          <div key={s.n} className="card animate-fade-up p-5" style={{ animationDelay: `${i * 80}ms` }}>
            <span className="font-mono text-xs text-violet-400/80">{s.n}</span>
            <h3 className="mt-2 font-display text-[15px] font-semibold text-white">{s.t}</h3>
            <p className="mt-1.5 text-[13px] leading-relaxed text-slate-400">{s.d}</p>
          </div>
        ))}
      </section>

      {/* fresh from the catalogue */}
      <section className="mt-14">
        <div className="mb-4 flex items-end justify-between">
          <div>
            <h2 className="font-display text-xl font-semibold text-white">Fresh in the catalogue</h2>
            <p className="mt-0.5 text-sm text-slate-500">Recent Hindi tracks, fully analysed</p>
          </div>
          <Link to="/explore" className="btn-ghost px-3.5 py-2 text-xs">
            Explore all <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>

        {picks.loading && <CardSkeleton count={8} />}
        {picks.data && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {picks.data.map((song, i) => (
              <div key={song.id} className="animate-fade-up" style={{ animationDelay: `${i * 40}ms` }}>
                <SongCard song={song} queue={picks.data!} index={i} />
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
