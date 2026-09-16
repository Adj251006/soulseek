import clsx from 'clsx'

interface Props {
  label: string
  value: number | null | undefined   // 0..1
  hint?: string
  color?: string
  showValue?: boolean
  muted?: boolean
}

export function StatBar({ label, value, hint, color = '#a78bfa', showValue = true, muted }: Props) {
  const ok = value != null && Number.isFinite(value)
  const pct = ok ? Math.max(0, Math.min(1, value)) : 0

  return (
    <div className="group">
      <div className="mb-1.5 flex items-baseline justify-between gap-3">
        <span className={clsx('text-sm', muted ? 'text-slate-500' : 'text-slate-300')}>{label}</span>
        {showValue && (
          <span className="font-mono text-xs tabular-nums text-slate-400">
            {ok ? `${Math.round(pct * 100)}%` : 'n/a'}
          </span>
        )}
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-white/[.06]">
        <div
          className="h-full rounded-full transition-[width] duration-700 ease-out"
          style={{
            width: `${pct * 100}%`,
            background: ok ? `linear-gradient(90deg, ${color}66, ${color})` : 'transparent',
          }}
        />
      </div>
      {hint && (
        <p className="mt-1 text-xs leading-relaxed text-slate-500 opacity-0 transition-opacity group-hover:opacity-100">
          {hint}
        </p>
      )}
    </div>
  )
}
