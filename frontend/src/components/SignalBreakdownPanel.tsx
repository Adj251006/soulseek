import { Info } from 'lucide-react'
import type { SignalBreakdown } from '@/types'
import { SIGNAL_DESCRIPTION } from '@/utils/mood'
import { StatBar } from './ui/StatBar'

const COLORS: Record<string, string> = {
  lyrics: '#f472b6', audio: '#5eead4', semantic: '#a78bfa',
  clap: '#fbbf24', genre: '#60a5fa',
}

interface Props {
  signals: SignalBreakdown[]
  overall: number
  missing?: string[]
  compact?: boolean
}

export function SignalBreakdownPanel({ signals, overall, missing = [], compact }: Props) {
  return (
    <div className="space-y-3">
      {signals.map((s) => (
        <StatBar
          key={s.key}
          label={s.label}
          value={s.available ? s.score : null}
          color={COLORS[s.key]}
          muted={!s.available}
          hint={compact ? undefined : `${SIGNAL_DESCRIPTION[s.key]} Weight ${Math.round(s.weight * 100)}% · raw ${(s.raw * 100).toFixed(1)}%`}
        />
      ))}

      <div className="!mt-4 border-t border-white/[.07] pt-3">
        <StatBar label="Overall mood match" value={overall} color="#ffffff" />
      </div>

      {missing.length > 0 && (
        <p className="flex items-start gap-2 rounded-lg bg-amber-400/[.06] px-3 py-2 text-xs leading-relaxed text-amber-200/80">
          <Info className="mt-px h-3.5 w-3.5 shrink-0" />
          <span>
            {missing.join(' and ')} {missing.length > 1 ? 'were' : 'was'} unavailable for this song,
            so that weight was redistributed across the remaining signals rather than guessed.
          </span>
        </p>
      )}
    </div>
  )
}
