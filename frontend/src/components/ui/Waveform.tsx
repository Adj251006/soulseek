import clsx from 'clsx'

interface Props {
  peaks: number[]
  progress?: number          // 0..1
  className?: string
  onSeek?: (ratio: number) => void
  height?: number
}

export function Waveform({ peaks, progress = 0, className, onSeek, height = 64 }: Props) {
  if (!peaks?.length) {
    return (
      <div className={clsx('flex items-end gap-[3px]', className)} style={{ height }}>
        {Array.from({ length: 64 }).map((_, i) => (
          <div key={i} className="flex-1 rounded-full bg-white/[.05]" style={{ height: `${20 + (i % 7) * 6}%` }} />
        ))}
      </div>
    )
  }

  return (
    <div
      className={clsx('flex items-center gap-[2px]', onSeek && 'cursor-pointer', className)}
      style={{ height }}
      onClick={(e) => {
        if (!onSeek) return
        const rect = e.currentTarget.getBoundingClientRect()
        onSeek(Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width)))
      }}
    >
      {peaks.map((p, i) => {
        const played = i / peaks.length <= progress
        return (
          <div
            key={i}
            className="flex-1 rounded-full transition-colors"
            style={{
              height: `${Math.max(6, p * 100)}%`,
              background: played ? '#a78bfa' : 'rgba(255,255,255,.14)',
            }}
          />
        )
      })}
    </div>
  )
}
