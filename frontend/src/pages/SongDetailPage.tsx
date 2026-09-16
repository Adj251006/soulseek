import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, ExternalLink, Play } from 'lucide-react'
import { Artwork } from '@/components/ui/Artwork'
import { MoodPlane } from '@/components/ui/MoodPlane'
import { StatBar } from '@/components/ui/StatBar'
import { Waveform } from '@/components/ui/Waveform'
import { AddToPlaylistButton, FavoriteButton } from '@/components/SongActions'
import { EmptyState, ErrorState, RowSkeleton } from '@/components/ui/States'
import { useAsync } from '@/hooks/useAsync'
import { api } from '@/services/api'
import { usePlayer } from '@/store/player'
import { formatDuration, num } from '@/utils/format'
import { EMOTION_COLOR, EMOTION_LABEL, topEmotions } from '@/utils/mood'
import type { LyricsResponse, SongFeatures, WaveformResponse } from '@/types'

export function SongDetailPage() {
  const { id = '' } = useParams()
  const song = useAsync(() => api.song(id), [id])
  const [lyrics, setLyrics] = useState<LyricsResponse | null>(null)
  const [features, setFeatures] = useState<SongFeatures | null>(null)
  const [wave, setWave] = useState<WaveformResponse | null>(null)

  const playSong = usePlayer((s) => s.playSong)
  const current = usePlayer((s) => s.current)
  const position = usePlayer((s) => s.position)
  const duration = usePlayer((s) => s.duration)
  const seek = usePlayer((s) => s.seek)

  useEffect(() => {
    if (!id) return
    setLyrics(null); setFeatures(null); setWave(null)
    api.lyrics(id).then(setLyrics).catch(() => setLyrics({ available: false, lyrics: null }))
    api.songFeatures(id).then(setFeatures).catch(() => setFeatures({ available: false }))
    api.waveform(id).then(setWave).catch(() => setWave({ available: false, peaks: [] }))
  }, [id])

  if (song.loading) {
    return <div className="mx-auto max-w-[1200px] px-5 py-10 sm:px-8"><RowSkeleton count={5} /></div>
  }
  if (song.error || !song.data) {
    return (
      <div className="mx-auto max-w-2xl px-5 py-16">
        <ErrorState message={song.error ?? 'Song not found.'} onRetry={song.reload} />
      </div>
    )
  }

  const s = song.data
  const isCurrent = current?.id === s.id
  const progress = isCurrent && duration > 0 ? position / duration : 0
  const emotions = s.lyricsMood.wordCount ? topEmotions(s.lyricsMood.emotions, 6) : []

  return (
    <div className="mx-auto max-w-[1200px] px-5 pb-16 pt-6 sm:px-8">
      <Link to="/explore" className="mb-6 inline-flex items-center gap-2 text-sm text-slate-500 hover:text-white">
        <ArrowLeft className="h-4 w-4" /> Back
      </Link>

      {/* header */}
      <header className="flex flex-col gap-6 sm:flex-row sm:items-end">
        <Artwork song={s} className="h-44 w-44 shrink-0 shadow-glow sm:h-52 sm:w-52" rounded="rounded-2xl" />
        <div className="min-w-0 flex-1">
          <p className="label">{s.genre ?? 'Hindi'} · {s.era ?? ''}</p>
          <h1 className="mt-2 font-display text-3xl font-semibold leading-tight text-white sm:text-5xl">{s.title}</h1>
          <p className="mt-2 text-slate-400">{s.artist}</p>
          <p className="mt-1 text-sm text-slate-500">
            {[s.album, s.year, formatDuration(s.durationMs)].filter(Boolean).join(' · ')}
          </p>

          <div className="mt-5 flex flex-wrap items-center gap-2">
            <button className="btn-primary px-5 py-2.5 text-sm" disabled={!s.audioUrl} onClick={() => playSong(s)}>
              <Play className="h-4 w-4 fill-current" />
              {s.previewKind === 'synthetic' ? 'Play demo audio' : 'Play 30s preview'}
            </button>
            <FavoriteButton songId={s.id} className="h-10 w-10 border border-white/10" />
            <AddToPlaylistButton songId={s.id} className="h-10 w-10 border border-white/10" />
            {s.externalUrl && (
              <a href={s.externalUrl} target="_blank" rel="noreferrer" className="btn-ghost px-3.5 py-2.5 text-sm">
                <ExternalLink className="h-4 w-4" /> Full song
              </a>
            )}
          </div>
        </div>
      </header>

      {/* waveform */}
      {wave?.available && (
        <section className="card mt-8 p-5">
          <p className="label mb-3">Waveform · {s.previewKind === 'synthetic' ? 'synthesised demo clip' : '30 second preview'}</p>
          <Waveform peaks={wave.peaks} progress={progress} height={72}
            onSeek={(r) => isCurrent && seek(r * duration)} />
        </section>
      )}

      <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_380px]">
        <div className="space-y-6">
          {/* mood profile */}
          <section className="card p-6">
            <h2 className="font-display text-lg font-semibold text-white">Mood profile</h2>
            <p className="mt-0.5 text-xs text-slate-500">
              Measured from the audio; valence and danceability are derived estimates, not Spotify values.
            </p>
            <div className="mt-5 grid gap-6 sm:grid-cols-2">
              <div className="space-y-3">
                <StatBar label="Valence (est.)" value={s.audio.valence} color="#fbbf24" />
                <StatBar label="Arousal (est.)" value={s.audio.arousal} color="#5eead4" />
                <StatBar label="Energy" value={s.audio.energy} color="#fb923c" />
                <StatBar label="Danceability (est.)" value={s.audio.danceability} color="#f472b6" />
                <StatBar label="Acousticness (est.)" value={s.audio.acousticness} color="#a78bfa" />
                <StatBar label="Brightness" value={s.audio.brightness} color="#60a5fa" />
              </div>
              <div className="flex flex-col items-center justify-center">
                <MoodPlane
                  valence={s.audio.valence ?? 0.5}
                  arousal={s.audio.arousal ?? 0.5}
                  size={180}
                />
                <p className="mt-3 text-center text-[11px] text-slate-500">Where this song sits on the circumplex</p>
              </div>
            </div>
          </section>

          {/* lyrics */}
          <section className="card p-6">
            <h2 className="font-display text-lg font-semibold text-white">Lyrics</h2>
            {lyrics === null ? (
              <div className="mt-4 space-y-2">
                {Array.from({ length: 6 }).map((_, i) => <div key={i} className="skeleton h-3.5" style={{ width: `${60 + (i % 3) * 12}%` }} />)}
              </div>
            ) : lyrics.available && lyrics.lyrics ? (
              <>
                <p className="mt-0.5 text-xs text-slate-500">
                  {lyrics.wordCount} words · analysed with {lyrics.analysisSource}
                </p>
                <div className="mt-4 max-h-[420px] overflow-y-auto whitespace-pre-line rounded-xl bg-white/[.03] p-5 text-[15px] leading-[1.9] text-slate-300">
                  {lyrics.lyrics}
                </div>
              </>
            ) : (
              <div className="mt-4">
                <EmptyState
                  title="Lyrics not available yet"
                  description={lyrics.message ?? 'Run scripts/fetch_lyrics.py to pull them from LRCLIB.'}
                />
              </div>
            )}
          </section>
        </div>

        {/* right column */}
        <div className="space-y-6">
          <section className="card p-5">
            <h2 className="font-display text-base font-semibold text-white">AI mood analysis</h2>
            {s.lyricsMood.wordCount > 0 ? (
              <>
                <div className="mt-3 rounded-xl bg-white/[.04] p-4">
                  <p className="label">Primary emotion</p>
                  <p className="mt-1 font-display text-2xl font-semibold"
                    style={{ color: EMOTION_COLOR[s.lyricsMood.primaryEmotion ?? ''] ?? '#fff' }}>
                    {s.lyricsMood.primaryEmotionLabel ?? '—'}
                  </p>
                  {s.lyricsMood.secondaryEmotions.length > 0 && (
                    <>
                      <p className="label mt-3">Secondary</p>
                      <div className="mt-1.5 flex flex-wrap gap-1.5">
                        {s.lyricsMood.secondaryEmotions.map((e) => (
                          <span key={e} className="rounded-md bg-white/[.06] px-2 py-0.5 text-xs text-slate-300">
                            {EMOTION_LABEL[e] ?? e}
                          </span>
                        ))}
                      </div>
                    </>
                  )}
                </div>
                <div className="mt-4 space-y-2.5">
                  {emotions.map((e) => (
                    <StatBar key={e.key} label={EMOTION_LABEL[e.key] ?? e.key} value={e.value} color={EMOTION_COLOR[e.key]} />
                  ))}
                </div>
              </>
            ) : (
              <p className="mt-3 text-sm leading-relaxed text-slate-400">
                No lyrics have been analysed for this song, so SoulSeek scores it on audio,
                semantic and genre signals only — it doesn’t invent emotion values.
              </p>
            )}
          </section>

          <section className="card p-5">
            <h2 className="font-display text-base font-semibold text-white">Audio analysis</h2>
            <p className="mt-0.5 text-xs text-slate-500">Measured by Librosa from the local clip</p>
            {features?.available ? (
              <dl className="mt-4 grid grid-cols-2 gap-x-4 gap-y-3 text-sm">
                {[
                  ['Tempo', num(features.bpm, 1, ' bpm')],
                  ['Pulse clarity', num(features.tempo_confidence, 2)],
                  ['RMS energy', num(features.rms_energy, 4)],
                  ['Onset rate', num(features.onset_rate, 2, '/s')],
                  ['Spectral centroid', num(features.spectral_centroid, 0, ' Hz')],
                  ['Spectral bandwidth', num(features.spectral_bandwidth, 0, ' Hz')],
                  ['Spectral rolloff', num(features.spectral_rolloff, 0, ' Hz')],
                  ['Zero crossing rate', num(features.zero_crossing_rate, 4)],
                ].map(([k, v]) => (
                  <div key={k}>
                    <dt className="text-[11px] uppercase tracking-wider text-slate-500">{k}</dt>
                    <dd className="mt-0.5 font-mono tabular-nums text-slate-200">{v}</dd>
                  </div>
                ))}
                {features.mfcc && features.mfcc.length > 0 && (
                  <div className="col-span-2">
                    <dt className="text-[11px] uppercase tracking-wider text-slate-500">MFCC (first 12 means)</dt>
                    <dd className="mt-1.5 flex h-12 items-end gap-0.5">
                      {features.mfcc.slice(0, 12).map((v, i) => {
                        const h = Math.min(100, Math.abs(v) / 2)
                        return <span key={i} className="flex-1 rounded-sm bg-violet-400/60" style={{ height: `${Math.max(6, h)}%` }} />
                      })}
                    </dd>
                  </div>
                )}
                {features.chroma && features.chroma.length === 12 && (
                  <div className="col-span-2">
                    <dt className="text-[11px] uppercase tracking-wider text-slate-500">Chroma (pitch classes)</dt>
                    <dd className="mt-1.5 flex h-12 items-end gap-0.5">
                      {features.chroma.map((v, i) => (
                        <span key={i} className="flex-1 rounded-sm bg-teal-400/60" style={{ height: `${Math.max(6, v * 100)}%` }} />
                      ))}
                    </dd>
                  </div>
                )}
              </dl>
            ) : (
              <p className="mt-3 text-sm text-slate-400">
                {features?.reason ?? 'No audio analysis is stored for this song yet.'}
              </p>
            )}
          </section>

          {s.tags.length > 0 && (
            <section className="card p-5">
              <h2 className="font-display text-base font-semibold text-white">Catalogue tags</h2>
              <div className="mt-3 flex flex-wrap gap-1.5">
                {s.tags.map((t) => (
                  <span key={t} className="rounded-md bg-white/[.06] px-2 py-1 text-xs text-slate-300">{t}</span>
                ))}
              </div>
            </section>
          )}
        </div>
      </div>
    </div>
  )
}
