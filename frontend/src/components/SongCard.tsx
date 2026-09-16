import { Link } from 'react-router-dom'
import clsx from 'clsx'
import { Pause, Play } from 'lucide-react'
import type { Recommendation, Song } from '@/types'
import { usePlayer } from '@/store/player'
import { EMOTION_LABEL, topEmotions } from '@/utils/mood'
import { num } from '@/utils/format'
import { Artwork } from './ui/Artwork'
import { ScoreRing } from './ui/ScoreRing'
import { AddToPlaylistButton, FavoriteButton } from './SongActions'

interface Props {
  song: Song
  queue?: Song[]
  recommendation?: Recommendation
  index?: number
}

export function SongCard({ song, queue, recommendation, index }: Props) {
  const current = usePlayer((s) => s.current)
  const isPlaying = usePlayer((s) => s.isPlaying)
  const playSong = usePlayer((s) => s.playSong)
  const toggle = usePlayer((s) => s.toggle)
  const isCurrent = current?.id === song.id

  const rawMoods = song.lyricsMood.wordCount
    ? topEmotions(song.lyricsMood.emotions, 4)
    : (song.tags ?? []).slice(0, 4).map((t) => ({ key: t, value: 0, label: EMOTION_LABEL[t] ?? t }))

  // one label per concept: the genre chip already carries e.g. "Sad"
  const seen = new Set([(song.genre ?? '').toLowerCase()])
  const moods = rawMoods.filter((m) => {
    const key = m.label.toLowerCase()
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })

  return (
    <article
      className={clsx(
        'card group relative flex flex-col overflow-hidden p-3.5 transition-all duration-300',
        'hover:-translate-y-1 hover:border-white/15 hover:shadow-glow',
        isCurrent && 'border-accent/40',
      )}
      style={{ animationDelay: index != null ? `${Math.min(index, 12) * 35}ms` : undefined }}
    >
      <div className="relative mb-3.5">
        <Link to={`/song/${song.id}`} aria-label={song.title}>
          <Artwork song={song} className="aspect-square w-full" rounded="rounded-xl" />
        </Link>

        <button
          onClick={() => (isCurrent ? toggle() : playSong(song, queue))}
          disabled={!song.audioUrl}
          aria-label={isCurrent && isPlaying ? 'Pause' : 'Play preview'}
          className={clsx(
            'absolute bottom-2.5 right-2.5 grid h-11 w-11 place-items-center rounded-full',
            'bg-white text-ink-950 shadow-lg transition-all duration-300',
            'disabled:cursor-not-allowed disabled:bg-white/25 disabled:text-white/50',
            isCurrent
              ? 'translate-y-0 opacity-100'
              : 'translate-y-2 opacity-0 group-hover:translate-y-0 group-hover:opacity-100 focus-visible:translate-y-0 focus-visible:opacity-100',
          )}
        >
          {isCurrent && isPlaying ? <Pause className="h-5 w-5 fill-current" /> : <Play className="ml-0.5 h-5 w-5 fill-current" />}
        </button>

        {recommendation && (
          <div className="absolute left-2 top-2 rounded-full bg-ink-950/75 backdrop-blur">
            <ScoreRing value={recommendation.score} size={46} />
          </div>
        )}

        {song.previewKind === 'synthetic' && (
          <span className="absolute right-2 top-2 rounded-full bg-ink-950/80 px-2 py-0.5 text-[10px] font-medium text-amber-300 backdrop-blur">
            demo audio
          </span>
        )}
      </div>

      <Link to={`/song/${song.id}`} className="min-w-0">
        <h3 className="truncate font-display text-[15px] font-semibold text-white group-hover:text-violet-200">
          {song.title}
        </h3>
        <p className="mt-0.5 truncate text-[13px] text-slate-400">{song.artist}</p>
      </Link>

      <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
        {song.genre && (
          <span className="rounded-md bg-white/[.06] px-1.5 py-0.5 text-[11px] text-slate-400">{song.genre}</span>
        )}
        {moods.slice(0, 2).map((m) => (
          <span key={m.key} className="rounded-md bg-white/[.06] px-1.5 py-0.5 text-[11px] text-slate-400">
            {m.label}
          </span>
        ))}
        {song.audio.bpm != null && (
          <span className="rounded-md bg-white/[.06] px-1.5 py-0.5 text-[11px] tabular-nums text-slate-500">
            {num(song.audio.bpm, 0)} bpm
          </span>
        )}
      </div>

      {recommendation && recommendation.reasons.length > 0 && (
        <ul className="mt-2.5 space-y-0.5">
          {recommendation.reasons.slice(0, 2).map((r) => (
            <li key={r} className="flex items-center gap-1.5 text-[11.5px] text-slate-500">
              <span className="text-emerald-400">✓</span> {r}
            </li>
          ))}
        </ul>
      )}

      <div className="mt-3 flex items-center justify-between border-t border-white/[.06] pt-2">
        <span className="text-[11px] text-slate-600">{song.year ?? ''}</span>
        <div className="flex items-center">
          <FavoriteButton songId={song.id} />
          <AddToPlaylistButton songId={song.id} />
        </div>
      </div>
    </article>
  )
}
