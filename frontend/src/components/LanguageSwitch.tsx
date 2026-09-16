import clsx from 'clsx'
import { Languages } from 'lucide-react'
import { LANGUAGES, useLanguage } from '@/store/language'
import type { SystemInfo } from '@/types'

/** Hindi / Marathi / All. The two catalogues stay separate by default. */
export function LanguageSwitch({ info, compact }: { info?: SystemInfo | null; compact?: boolean }) {
  const language = useLanguage((s) => s.language)
  const setLanguage = useLanguage((s) => s.setLanguage)

  const count = (code: string) => {
    if (!info) return null
    if (code === 'all') return info.songs
    return info.byLanguage?.[code] ?? null
  }

  return (
    <div>
      {!compact && (
        <p className="label mb-2 flex items-center gap-1.5">
          <Languages className="h-3 w-3" /> Library
        </p>
      )}
      <div className="flex gap-1 rounded-xl border border-white/[.07] bg-white/[.03] p-1">
        {LANGUAGES.map((l) => {
          const active = language === l.code
          const n = count(l.code)
          return (
            <button
              key={l.code}
              onClick={() => setLanguage(l.code)}
              aria-pressed={active}
              className={clsx(
                'flex-1 rounded-lg px-2 py-1.5 text-xs font-medium transition-all',
                active
                  ? 'bg-gradient-to-r from-violet-600/90 to-fuchsia-600/90 text-white shadow'
                  : 'text-slate-400 hover:bg-white/[.06] hover:text-white',
              )}
            >
              {l.label}
              {n != null && (
                <span className={clsx('ml-1 tabular-nums', active ? 'text-white/70' : 'text-slate-600')}>
                  {n}
                </span>
              )}
            </button>
          )
        })}
      </div>
    </div>
  )
}
