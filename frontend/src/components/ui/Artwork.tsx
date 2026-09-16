import { useState } from 'react'
import clsx from 'clsx'
import { Music2 } from 'lucide-react'
import type { Song } from '@/types'
import { moodGradient } from '@/utils/mood'

interface Props {
  song: Pick<Song, 'id' | 'artworkUrl' | 'title' | 'audio'>
  className?: string
  rounded?: string
}

/** Stable 0..1 from the song id, so a song always gets the same fallback cover. */
function hash01(value: string): number {
  let h = 2166136261
  for (let i = 0; i < value.length; i++) {
    h ^= value.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return ((h >>> 0) % 1000) / 1000
}

/** Artwork with a deterministic mood-coloured fallback — never a broken image. */
export function Artwork({ song, className, rounded = 'rounded-xl' }: Props) {
  const [failed, setFailed] = useState(false)
  const v = song.audio?.valence ?? 0.5
  const a = song.audio?.arousal ?? 0.5

  if (!song.artworkUrl || failed) {
    return (
      <div
        className={clsx('relative grid place-items-center overflow-hidden', rounded, className)}
        style={{ background: moodGradient(v, a, hash01(song.id)) }}
      >
        <div className="absolute inset-0 bg-ink-950/45" />
        <Music2 className="relative h-1/3 w-1/3 text-white/70" strokeWidth={1.25} />
      </div>
    )
  }

  return (
    <img
      src={song.artworkUrl}
      alt=""
      loading="lazy"
      onError={() => setFailed(true)}
      className={clsx('object-cover bg-ink-800', rounded, className)}
    />
  )
}
