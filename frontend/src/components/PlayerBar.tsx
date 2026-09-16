import { Link } from 'react-router-dom'
import clsx from 'clsx'
import {
  Heart, Pause, Play, Repeat, Repeat1, Shuffle, SkipBack, SkipForward, Volume2, VolumeX,
} from 'lucide-react'
import { usePlayer } from '@/store/player'
import { useLibrary } from '@/store/library'
import { formatTime } from '@/utils/format'
import { Artwork } from './ui/Artwork'

export function PlayerBar() {
  const {
    current, isPlaying, position, duration, volume, muted, shuffle, repeat, error,
    toggle, next, previous, seek, setVolume, toggleMute, toggleShuffle, cycleRepeat,
  } = usePlayer()
  const isFav = useLibrary((s) => (current ? s.favorites.has(current.id) : false))
  const toggleFav = useLibrary((s) => s.toggleFavorite)

  if (!current) return null

  const total = duration || 30
  const progress = total > 0 ? Math.min(1, position / total) : 0

  return (
    <div className="fixed inset-x-0 bottom-0 z-40 border-t border-white/[.07] bg-ink-900/85 backdrop-blur-2xl">
      <div
        className="h-0.5 w-full bg-white/[.06]"
        role="progressbar"
        aria-valuenow={Math.round(progress * 100)}
      >
        <div
          className="h-full bg-gradient-to-r from-violet-500 to-fuchsia-400 transition-[width] duration-200"
          style={{ width: `${progress * 100}%` }}
        />
      </div>

      <div className="mx-auto flex max-w-[1600px] items-center gap-3 px-3 py-2.5 sm:gap-5 sm:px-5 sm:py-3">
        {/* now playing */}
        <div className="flex min-w-0 flex-1 items-center gap-3 sm:w-72 sm:flex-none">
          <Link to={`/song/${current.id}`} className="shrink-0">
            <Artwork song={current} className="h-12 w-12" rounded="rounded-lg" />
          </Link>
          <div className="min-w-0">
            <Link to={`/song/${current.id}`} className="block truncate text-sm font-medium text-white hover:text-violet-200">
              {current.title}
            </Link>
            <p className="truncate text-xs text-slate-400">{current.artist}</p>
            {error && <p className="truncate text-[11px] text-amber-300">{error}</p>}
          </div>
          <button
            onClick={() => void toggleFav(current.id)}
            aria-label="Favourite"
            className={clsx('hidden h-9 w-9 shrink-0 place-items-center rounded-full transition sm:grid',
              isFav ? 'text-rose-400' : 'text-slate-500 hover:text-white')}
          >
            <Heart className={clsx('h-4 w-4', isFav && 'fill-current')} />
          </button>
        </div>

        {/* transport */}
        <div className="flex flex-1 flex-col items-center gap-1.5">
          <div className="flex items-center gap-1 sm:gap-2">
            <button
              onClick={toggleShuffle} aria-label="Shuffle"
              className={clsx('hidden h-8 w-8 place-items-center rounded-full transition sm:grid',
                shuffle ? 'text-violet-300' : 'text-slate-500 hover:text-white')}
            >
              <Shuffle className="h-4 w-4" />
            </button>
            <button onClick={previous} aria-label="Previous"
              className="grid h-9 w-9 place-items-center rounded-full text-slate-300 transition hover:text-white">
              <SkipBack className="h-4.5 w-4.5 fill-current" />
            </button>
            <button
              onClick={toggle} aria-label={isPlaying ? 'Pause' : 'Play'}
              className="grid h-10 w-10 place-items-center rounded-full bg-white text-ink-950 transition hover:scale-105 active:scale-95"
            >
              {isPlaying ? <Pause className="h-4.5 w-4.5 fill-current" /> : <Play className="ml-0.5 h-4.5 w-4.5 fill-current" />}
            </button>
            <button onClick={() => next(false)} aria-label="Next"
              className="grid h-9 w-9 place-items-center rounded-full text-slate-300 transition hover:text-white">
              <SkipForward className="h-4.5 w-4.5 fill-current" />
            </button>
            <button
              onClick={cycleRepeat} aria-label="Repeat"
              className={clsx('hidden h-8 w-8 place-items-center rounded-full transition sm:grid',
                repeat !== 'off' ? 'text-violet-300' : 'text-slate-500 hover:text-white')}
            >
              {repeat === 'one' ? <Repeat1 className="h-4 w-4" /> : <Repeat className="h-4 w-4" />}
            </button>
          </div>

          <div className="hidden w-full max-w-xl items-center gap-2.5 sm:flex">
            <span className="w-9 text-right font-mono text-[11px] tabular-nums text-slate-500">
              {formatTime(position)}
            </span>
            <input
              type="range" min={0} max={total} step={0.1} value={position}
              onChange={(e) => seek(Number(e.target.value))}
              aria-label="Seek" className="h-1 flex-1"
            />
            <span className="w-9 font-mono text-[11px] tabular-nums text-slate-500">{formatTime(total)}</span>
          </div>
        </div>

        {/* right side */}
        <div className="hidden w-72 items-center justify-end gap-3 sm:flex">
          <span className="rounded-md bg-white/[.06] px-2 py-1 text-[10px] uppercase tracking-wider text-slate-400">
            {current.previewKind === 'synthetic' ? 'demo audio' : current.previewKind === 'full' ? 'full track' : '30s preview'}
          </span>
          <button onClick={toggleMute} aria-label="Mute"
            className="grid h-8 w-8 place-items-center rounded-full text-slate-400 transition hover:text-white">
            {muted || volume === 0 ? <VolumeX className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
          </button>
          <input
            type="range" min={0} max={1} step={0.01} value={muted ? 0 : volume}
            onChange={(e) => setVolume(Number(e.target.value))}
            aria-label="Volume" className="h-1 w-24"
          />
        </div>
      </div>
    </div>
  )
}
