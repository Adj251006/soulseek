interface Props {
  valence: number
  arousal: number
  size?: number
  compact?: boolean
}

/** Russell's valence–arousal circumplex with the query plotted on it. */
export function MoodPlane({ valence, arousal, size = 220, compact }: Props) {
  const v = Math.max(0, Math.min(1, valence))
  const a = Math.max(0, Math.min(1, arousal))
  const x = v * size
  const y = (1 - a) * size

  return (
    <div className="relative select-none" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="overflow-visible">
        <defs>
          <radialGradient id="mp-glow">
            <stop offset="0%" stopColor="#a78bfa" stopOpacity=".55" />
            <stop offset="100%" stopColor="#a78bfa" stopOpacity="0" />
          </radialGradient>
          <linearGradient id="mp-q1" x1="0" y1="1" x2="1" y2="0">
            <stop offset="0%" stopColor="#60a5fa" stopOpacity=".16" />
            <stop offset="100%" stopColor="#fbbf24" stopOpacity=".16" />
          </linearGradient>
        </defs>

        <rect width={size} height={size} rx={16} fill="url(#mp-q1)" />
        <rect width={size} height={size} rx={16} fill="none" stroke="rgba(255,255,255,.08)" />
        <line x1={size / 2} y1={0} x2={size / 2} y2={size} stroke="rgba(255,255,255,.08)" />
        <line x1={0} y1={size / 2} x2={size} y2={size / 2} stroke="rgba(255,255,255,.08)" />

        <circle cx={x} cy={y} r={size * 0.28} fill="url(#mp-glow)" />
        <circle cx={x} cy={y} r={7} fill="#fff" />
        <circle cx={x} cy={y} r={13} fill="none" stroke="#a78bfa" strokeWidth={1.5} opacity={0.8}>
          <animate attributeName="r" values="11;18;11" dur="2.8s" repeatCount="indefinite" />
          <animate attributeName="opacity" values=".85;.15;.85" dur="2.8s" repeatCount="indefinite" />
        </circle>
      </svg>

      {!compact && (
        <>
          <span className="absolute left-2 top-2 text-[10px] uppercase tracking-widest text-slate-500">Intense</span>
          <span className="absolute right-2 top-2 text-[10px] uppercase tracking-widest text-slate-500">Joyful</span>
          <span className="absolute bottom-2 left-2 text-[10px] uppercase tracking-widest text-slate-500">Low</span>
          <span className="absolute bottom-2 right-2 text-[10px] uppercase tracking-widest text-slate-500">Peaceful</span>
        </>
      )}
    </div>
  )
}
