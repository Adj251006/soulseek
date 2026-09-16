import { Link } from 'react-router-dom'
import clsx from 'clsx'
import { Pause, Play, X } from 'lucide-react'
import type { Song } from '@/types'
import { usePlayer } from '@/store/player'
import { formatDuration, num } from '@/utils/format'
import { Artwork } from './ui/Artwork'
import { AddToPlaylistButton, FavoriteButton } from './SongActions'

interface Props {
  song: Song
  queue?: Song[]
  index?: number
  onRemove?: (id: string) => void
}

export function SongRow({ song, queue, index, onRemove }: Props) {
  const current = usePlayer((s) => s.current)
  const isPlaying = usePlayer((s) => s.isPlaying)
  const playSong = usePlayer((s) => s.playSong)
  const toggle = usePlayer((s) => s.toggle)
  const isCurrent = current?.id === song.id

  return (
    <div
      className={clsx(
        'group grid grid-cols-[2rem_3rem_1fr_auto] items-center gap-3 rounded-xl px-2.5 py-2 transition-colors sm:grid-cols-[2rem_3rem_1fr_7rem_5rem_auto]',
        isCurrent ? 'bg-accent/[.10]' : 'hover:bg-white/[.045]',
      )}
    >
      <button
        onClick={() => (isCurrent ? toggle() : playSong(song, queue))}
        disabled={!song.audioUrl}
        aria-label={isCurrent && isPlaying ? 'Pause' : 'Play'}
        className="grid h-8 w-8 place-items-center rounded-lg text-slate-500 transition hover:bg-white/10 hover:text-white disabled:opacity-30"
      >
        {isCurrent && isPlaying ? (
          <Pause className="h-3.5 w-3.5 fill-current" />
        ) : (
          <>
            <span className="text-xs tabular-nums group-hover:hidden">
              {index != null ? index + 1 : ''}
            </span>
            <Play className="hidden h-3.5 w-3.5 fill-current group-hover:block" />
          </>
        )}
      </button>

      <Link to={`/song/${song.id}`}>
        <Artwork song={song} className="h-12 w-12" rounded="rounded-lg" />
      </Link>

      <Link to={`/song/${song.id}`} className="min-w-0">
        <p className={clsx('truncate text-sm font-medium', isCurrent ? 'text-violet-200' : 'text-white')}>
          {song.title}
        </p>
        <p className="truncate text-xs text-slate-400">
          {song.artist}
          {song.album ? <span className="text-slate-600"> · {song.album}</span> : null}
        </p>
      </Link>

      <span className="hidden truncate text-xs text-slate-500 sm:block">{song.genre ?? '—'}</span>
      <span className="hidden text-xs tabular-nums text-slate-500 sm:block">
        {song.audio.bpm != null ? `${num(song.audio.bpm, 0)} bpm` : formatDuration(song.durationMs)}
      </span>

      <div className="flex items-center justify-end">
        <FavoriteButton songId={song.id} />
        <AddToPlaylistButton songId={song.id} />
        {onRemove && (
          <button
            aria-label="Remove"
            onClick={() => onRemove(song.id)}
            className="grid h-9 w-9 place-items-center rounded-full text-slate-500 transition hover:bg-rose-500/10 hover:text-rose-300"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>
    </div>
  )
}
