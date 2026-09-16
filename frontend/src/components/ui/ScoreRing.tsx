import clsx from 'clsx'

interface Props {
  value: number        // 0..1
  size?: number
  label?: string
  className?: string
}

export function ScoreRing({ value, size = 56, label = 'match', className }: Props) {
  const pct = Math.max(0, Math.min(1, Number.isFinite(value) ? value : 0))
  const r = (size - 8) / 2
  const c = 2 * Math.PI * r
  const hue = 190 + pct * 90

  return (
    <div className={clsx('relative grid place-items-center', className)} style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" stroke="rgba(255,255,255,.08)" strokeWidth={4} />
        <circle
          cx={size / 2} cy={size / 2} r={r} fill="none"
          stroke={`hsl(${hue} 85% 65%)`} strokeWidth={4} strokeLinecap="round"
          strokeDasharray={c} strokeDashoffset={c * (1 - pct)}
          style={{ transition: 'stroke-dashoffset .8s cubic-bezier(.22,1,.36,1)' }}
        />
      </svg>
      <div className="absolute flex flex-col items-center justify-center leading-none">
        <span className="font-display font-semibold tabular-nums text-white"
              style={{ fontSize: size * (size < 52 ? 0.32 : 0.26) }}>
          {Math.round(pct * 100)}
        </span>
        {size >= 52 && (
          <span className="mt-0.5 text-[8px] uppercase tracking-widest text-slate-500">{label}</span>
        )}
      </div>
    </div>
  )
}
