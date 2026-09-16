import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import clsx from 'clsx'
import {
  ChevronDown, Cpu, Languages, ListPlus, Music2, Play, RotateCcw, SlidersHorizontal, Tag,
} from 'lucide-react'
import { MoodInput } from '@/components/MoodInput'
import { SongCard } from '@/components/SongCard'
import { SongRow } from '@/components/SongRow'
import { useToast } from '@/components/Toast'
import { useLanguage } from '@/store/language'
import { SignalBreakdownPanel } from '@/components/SignalBreakdownPanel'
import { MoodPlane } from '@/components/ui/MoodPlane'
import { StatBar } from '@/components/ui/StatBar'
import { CardSkeleton, EmptyState, ErrorState, ThinkingState } from '@/components/ui/States'
import { api, ApiError } from '@/services/api'
import { usePlayer } from '@/store/player'
import { useLibrary } from '@/store/library'
import { EMOTION_COLOR, EMOTION_LABEL, topEmotions } from '@/utils/mood'
import type { RecommendResponse, Weights } from '@/types'

const DEFAULT_WEIGHTS: Weights = {
  lyricsWeight: 0.25, audioWeight: 0.25, semanticWeight: 0.2, clapWeight: 0.2, genreWeight: 0.1,
}

const WEIGHT_LABELS: Record<keyof Weights, string> = {
  lyricsWeight: 'Lyrics emotion',
  audioWeight: 'Audio mood',
  semanticWeight: 'Semantic',
  clapWeight: 'CLAP',
  genreWeight: 'Genre',
}

export function ResultsPage() {
  const [params, setParams] = useSearchParams()
  const query = params.get('q') ?? ''

  const [input, setInput] = useState(query)
  const [data, setData] = useState<RecommendResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [step, setStep] = useState(0)
  const [weights, setWeights] = useState<Weights>(DEFAULT_WEIGHTS)
  const [showTuner, setShowTuner] = useState(false)
  const [showPipeline, setShowPipeline] = useState(false)
  const [expanded, setExpanded] = useState<string | null>(null)

  const playQueue = usePlayer((s) => s.playQueue)
  const refreshPlaylists = useLibrary((s) => s.refreshPlaylists)
  const language = useLanguage((s) => s.language)
  const pushToast = useToast((s) => s.push)
  const [saving, setSaving] = useState(false)

  useEffect(() => { setInput(query) }, [query])

  useEffect(() => {
    if (!loading) return
    const t = setInterval(() => setStep((s) => s + 1), 900)
    return () => clearInterval(t)
  }, [loading])

  useEffect(() => {
    if (!query.trim()) { setData(null); return }
    let alive = true
    setLoading(true); setError(null); setStep(0)
    api.recommend({ query, limit: 16, weights, language })
      .then((res) => alive && setData(res))
      .catch((err) => alive && setError(err instanceof ApiError ? err.message : 'Something went wrong.'))
      .finally(() => alive && setLoading(false))
    return () => { alive = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query, weights, language])

  const songs = useMemo(() => data?.results.map((r) => r.song) ?? [], [data])
  const mood = data?.mood
  const emotions = mood ? topEmotions(mood.emotions, 5) : []

  async function saveAsPlaylist() {
    if (!data || !mood || saving) return
    setSaving(true)
    try {
      const created = await api.createPlaylist({
        name: mood.label,
        description: `Generated from “${mood.query}”`,
        songIds: songs.map((s) => s.id),
      })
      void refreshPlaylists()
      pushToast({
        message: `Saved “${created.name}” · ${songs.length} songs`,
        linkTo: `/playlists/${created.id}`,
        linkLabel: 'Open',
      })
    } catch {
      pushToast({ message: 'Could not save that playlist. Please try again.', tone: 'error' })
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="mx-auto max-w-[1400px] px-5 pb-16 pt-8 sm:px-8">
      <div className="mx-auto max-w-3xl">
        <MoodInput
          value={input}
          onChange={setInput}
          onSubmit={(v) => setParams({ q: v })}
          loading={loading}
          size="compact"
          showChips={false}
        />
      </div>

      {loading && (
        <div className="mx-auto mt-8 max-w-3xl">
          <ThinkingState step={step} />
          <div className="mt-6"><CardSkeleton count={4} /></div>
        </div>
      )}

      {!loading && error && (
        <div className="mx-auto mt-8 max-w-2xl">
          <ErrorState message={error} onRetry={() => setParams({ q: query })} />
        </div>
      )}

      {!loading && !error && !query.trim() && (
        <div className="mx-auto mt-8 max-w-2xl">
          <EmptyState title="Describe how you’re feeling" description="Type a sentence above and SoulSeek will read the emotion in it." />
        </div>
      )}

      {!loading && !error && data && (data.languageSwitched || data.topicTerms.length > 0) && (
        <div className="mt-6 flex flex-wrap items-center gap-2 rounded-xl border border-violet-400/25 bg-violet-500/[.07] px-4 py-3 text-sm">
          {data.languageSwitched && (
            <span className="inline-flex items-center gap-1.5 text-violet-200">
              <Languages className="h-4 w-4" />
              Showing the <strong className="font-semibold">
                {data.language === 'mr' ? 'Marathi' : data.language === 'hi' ? 'Hindi' : 'full'}
              </strong> library — that’s where these songs are.
            </span>
          )}
          {data.topicTerms.length > 0 && (
            <span className="inline-flex flex-wrap items-center gap-1.5 text-slate-300">
              <Tag className="h-3.5 w-3.5 text-slate-500" />
              Matched on subject:
              {data.topicTerms.slice(0, 5).map((t) => (
                <span key={t} className="rounded-md bg-white/[.08] px-1.5 py-0.5 text-[11px] text-slate-200">{t}</span>
              ))}
            </span>
          )}
        </div>
      )}

      {!loading && !error && data && data.titleMatches.length > 0 && (
        <section className="card mt-6 animate-fade-up p-4">
          <div className="mb-2 flex items-center gap-2">
            <Music2 className="h-4 w-4 text-violet-300" />
            <h2 className="font-display text-sm font-semibold text-white">
              {data.looksLikeTitle ? 'Looks like you’re after this song' : 'Songs matching that name'}
            </h2>
            <span className="text-xs text-slate-500">
              {data.looksLikeTitle ? '— mood results are below' : ''}
            </span>
          </div>
          <div className="divide-y divide-white/[.04]">
            {data.titleMatches.map((m, i) => (
              <SongRow key={m.song.id} song={m.song} index={i}
                queue={data.titleMatches.map((x) => x.song)} />
            ))}
          </div>
        </section>
      )}

      {!loading && !error && data && mood && (
        <>
          {/* ---- mood summary ---- */}
          <section className="mt-8 grid animate-fade-up gap-5 lg:grid-cols-[minmax(0,1fr)_320px]">
            <div className="card p-6">
              <p className="label">Your mood</p>
              <h1 className="mt-2 font-display text-3xl font-semibold text-white sm:text-4xl">{mood.label}</h1>
              <p className="mt-1.5 text-sm text-slate-400">{mood.quadrant}</p>

              <div className="mt-6 grid gap-5 sm:grid-cols-2">
                <div className="space-y-3">
                  <StatBar label="Valence (negative → positive)" value={mood.valence} color="#fbbf24" />
                  <StatBar label="Arousal (calm → energetic)" value={mood.arousal} color="#5eead4" />
                  <StatBar label="Model confidence" value={mood.confidence} color="#a78bfa" />
                </div>
                <div className="space-y-2.5">
                  <p className="label">Detected emotions</p>
                  {emotions.map((e) => (
                    <div key={e.key} className="flex items-center gap-2.5">
                      <span className="h-2 w-2 shrink-0 rounded-full" style={{ background: EMOTION_COLOR[e.key] }} />
                      <span className="w-24 shrink-0 text-sm text-slate-300">{EMOTION_LABEL[e.key] ?? e.key}</span>
                      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-white/[.06]">
                        <div className="h-full rounded-full transition-[width] duration-700"
                          style={{ width: `${e.value * 100}%`, background: EMOTION_COLOR[e.key] }} />
                      </div>
                      <span className="w-9 text-right font-mono text-[11px] tabular-nums text-slate-500">
                        {Math.round(e.value * 100)}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {mood.matchedTerms.length > 0 && (
                <div className="mt-5 flex flex-wrap items-center gap-1.5 border-t border-white/[.06] pt-4">
                  <span className="text-[11px] text-slate-500">Recognised in your text:</span>
                  {mood.matchedTerms.slice(0, 8).map((t) => (
                    <span key={t} className="rounded-md bg-violet-400/10 px-1.5 py-0.5 text-[11px] text-violet-200">{t}</span>
                  ))}
                </div>
              )}
            </div>

            <div className="card flex flex-col items-center justify-center p-6">
              <p className="label mb-4 self-start">Valence · Arousal plane</p>
              <MoodPlane valence={mood.valence} arousal={mood.arousal} size={210} />
              <div className="mt-4 grid w-full grid-cols-2 gap-2 text-center">
                <div className="rounded-lg bg-white/[.04] py-2">
                  <p className="font-mono text-lg tabular-nums text-white">{mood.valence.toFixed(2)}</p>
                  <p className="text-[10px] uppercase tracking-widest text-slate-500">Valence</p>
                </div>
                <div className="rounded-lg bg-white/[.04] py-2">
                  <p className="font-mono text-lg tabular-nums text-white">{mood.arousal.toFixed(2)}</p>
                  <p className="text-[10px] uppercase tracking-widest text-slate-500">Arousal</p>
                </div>
              </div>
            </div>
          </section>

          {/* ---- controls ---- */}
          <div className="mt-6 flex flex-wrap items-center gap-2.5">
            <button className="btn-primary px-4 py-2 text-sm" onClick={() => playQueue(songs, 0)} disabled={!songs.length}>
              <Play className="h-4 w-4 fill-current" /> Play all
            </button>
            <button className="btn-ghost px-3.5 py-2 text-sm" disabled={saving}
              onClick={() => void saveAsPlaylist()}>
              <ListPlus className="h-4 w-4" /> {saving ? 'Saving…' : 'Save as playlist'}
            </button>
            <button className={clsx('btn-ghost px-3.5 py-2 text-sm', showTuner && 'border-accent/40 text-white')}
              onClick={() => setShowTuner((v) => !v)}>
              <SlidersHorizontal className="h-4 w-4" /> Tune weights
            </button>
            <button className={clsx('btn-ghost px-3.5 py-2 text-sm', showPipeline && 'border-accent/40 text-white')}
              onClick={() => setShowPipeline((v) => !v)}>
              <Cpu className="h-4 w-4" /> AI analysis
            </button>
            <span className="ml-auto text-xs text-slate-500">
              {data.total} songs · scored in {data.tookMs} ms
            </span>
          </div>

          {/* ---- weight tuner ---- */}
          {showTuner && (
            <section className="card mt-4 animate-fade-up p-5">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h3 className="font-display text-sm font-semibold text-white">Recommendation weights</h3>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Change the fusion weights and the ranking recomputes live. Nothing is hard-coded.
                  </p>
                </div>
                <button className="btn-ghost px-3 py-1.5 text-xs" onClick={() => setWeights(DEFAULT_WEIGHTS)}>
                  <RotateCcw className="h-3.5 w-3.5" /> Reset
                </button>
              </div>
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
                {(Object.keys(WEIGHT_LABELS) as (keyof Weights)[]).map((key) => (
                  <label key={key} className="block">
                    <span className="mb-1.5 flex items-baseline justify-between text-xs text-slate-400">
                      {WEIGHT_LABELS[key]}
                      <span className="font-mono tabular-nums text-slate-300">{weights[key].toFixed(2)}</span>
                    </span>
                    <input
                      type="range" min={0} max={0.6} step={0.05} value={weights[key]}
                      onChange={(e) => setWeights({ ...weights, [key]: Number(e.target.value) })}
                      className="h-1 w-full"
                    />
                  </label>
                ))}
              </div>
            </section>
          )}

          {/* ---- pipeline panel ---- */}
          {showPipeline && (
            <section className="card mt-4 animate-fade-up p-5">
              <h3 className="font-display text-sm font-semibold text-white">AI pipeline for this query</h3>
              <ol className="mt-4 grid gap-2.5 text-[13px] sm:grid-cols-2 lg:grid-cols-4">
                {[
                  ['1 · Mood understanding', `"${mood.query}" → ${mood.label}`],
                  ['2 · Valence / Arousal', `V ${mood.valence.toFixed(2)} · A ${mood.arousal.toFixed(2)}`],
                  ['3 · Target audio profile', Object.entries(mood.targetAudio).map(([k, v]) => `${k} ${v.toFixed(2)}`).join(' · ')],
                  ['4 · CLAP caption', data.pipeline.caption ?? 'n/a'],
                ].map(([t, d]) => (
                  <li key={t} className="rounded-xl border border-white/[.07] bg-white/[.03] p-3">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-violet-300/80">{t}</p>
                    <p className="mt-1.5 leading-relaxed text-slate-300">{d}</p>
                  </li>
                ))}
              </ol>

              <div className="mt-4 grid gap-3 border-t border-white/[.07] pt-4 text-xs sm:grid-cols-3">
                <div>
                  <p className="label mb-1">Embedding model</p>
                  <p className={clsx(data.pipeline.embeddingIsRealModel ? 'text-emerald-300' : 'text-amber-300/90')}>
                    {data.pipeline.embeddingBackend}
                  </p>
                </div>
                <div>
                  <p className="label mb-1">CLAP backend</p>
                  <p className={clsx(data.pipeline.clapIsRealModel ? 'text-emerald-300' : 'text-amber-300/90')}>
                    {data.pipeline.clapBackend}
                  </p>
                </div>
                <div>
                  <p className="label mb-1">Signal coverage</p>
                  <p className="text-slate-400">
                    {Object.entries(data.pipeline.signalCoverage).map(([k, v]) => `${k} ${v}`).join(' · ')}
                  </p>
                </div>
              </div>
              {!data.pipeline.embeddingIsRealModel && (
                <p className="mt-3 rounded-lg bg-amber-400/[.06] px-3 py-2 text-[11.5px] leading-relaxed text-amber-200/80">
                  Running in lightweight mode — real transformer and CLAP checkpoints aren’t loaded.
                  The scores below come from the fallback implementations, and the app says so rather
                  than pretending otherwise. See the README to switch the real models on.
                </p>
              )}
            </section>
          )}

          {/* ---- results ---- */}
          <section className="mt-8">
            <h2 className="font-display text-xl font-semibold text-white">
              Songs selected for your mood
              {language === 'mr' && <span className="ml-2 text-sm font-normal text-slate-500">Marathi</span>}
              {language === 'all' && <span className="ml-2 text-sm font-normal text-slate-500">all languages</span>}
            </h2>
            <p className="mt-0.5 text-sm text-slate-500">Ranked by the fused mood-compatibility score</p>

            {data.results.length === 0 ? (
              <div className="mt-5">
                <EmptyState
                  title="No songs matched"
                  description="Try describing the feeling a little differently, or widen the mood."
                />
              </div>
            ) : (
              <div className="mt-5 grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                {data.results.map((rec, i) => (
                  <div key={rec.song.id} className="animate-fade-up" style={{ animationDelay: `${Math.min(i, 10) * 45}ms` }}>
                    <SongCard song={rec.song} queue={songs} recommendation={rec} index={i} />
                    <button
                      onClick={() => setExpanded(expanded === rec.song.id ? null : rec.song.id)}
                      className="mt-1.5 flex w-full items-center justify-center gap-1.5 rounded-lg py-1.5 text-[11.5px] text-slate-500 transition hover:bg-white/[.04] hover:text-slate-300"
                    >
                      Why this song?
                      <ChevronDown className={clsx('h-3.5 w-3.5 transition-transform', expanded === rec.song.id && 'rotate-180')} />
                    </button>
                    {expanded === rec.song.id && (
                      <div className="card mt-1.5 animate-fade-up p-4">
                        <SignalBreakdownPanel signals={rec.signals} overall={rec.score} missing={rec.missing} compact />
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  )
}
