import { useEffect, useRef, useState } from 'react'
import clsx from 'clsx'
import { Sparkles } from 'lucide-react'
import { MOOD_CHIPS } from '@/utils/mood'

const PLACEHOLDERS = [
  "I'm feeling a little low today. I want peaceful Hindi songs that make me feel better.",
  'I want energetic Hindi songs for my workout.',
  'Nostalgic songs for a late-night drive.',
  'main bahut udaas hoon, kuch sukoon wala chahiye',
  'I feel stressed — something calming, please.',
]

interface Props {
  value: string
  onChange: (v: string) => void
  onSubmit: (v: string) => void
  loading?: boolean
  size?: 'hero' | 'compact'
  showChips?: boolean
  autoFocus?: boolean
}

export function MoodInput({
  value, onChange, onSubmit, loading, size = 'hero', showChips = true, autoFocus,
}: Props) {
  const [placeholder, setPlaceholder] = useState(0)
  const ref = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    if (value) return
    const t = setInterval(() => setPlaceholder((p) => (p + 1) % PLACEHOLDERS.length), 5200)
    return () => clearInterval(t)
  }, [value])

  useEffect(() => {
    const el = ref.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 190)}px`
  }, [value])

  const submit = () => {
    const v = value.trim()
    if (v && !loading) onSubmit(v)
  }

  return (
    <div className="w-full">
      <div
        className={clsx(
          'group relative rounded-2xl border border-white/10 bg-ink-850/70 backdrop-blur-xl transition-all',
          'focus-within:border-accent/45 focus-within:shadow-glow',
        )}
      >
        <textarea
          ref={ref}
          rows={size === 'hero' ? 2 : 1}
          autoFocus={autoFocus}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); submit() }
          }}
          placeholder={PLACEHOLDERS[placeholder]}
          maxLength={600}
          className={clsx(
            'w-full resize-none bg-transparent pr-4 text-white placeholder:text-slate-500 focus:outline-none',
            size === 'hero'
              ? 'px-5 pb-16 pt-5 text-base sm:text-[17px] sm:leading-relaxed'
              : 'px-4 py-3.5 pb-14 text-sm',
          )}
        />

        <div className="absolute inset-x-3 bottom-3 flex items-center justify-between gap-3">
          <span className="hidden text-[11px] text-slate-600 sm:block">
            Press <kbd className="rounded bg-white/[.07] px-1.5 py-0.5 font-sans text-[10px]">Enter</kbd> to search
          </span>
          <button
            onClick={submit}
            disabled={!value.trim() || loading}
            className={clsx('btn-primary ml-auto', size === 'hero' ? 'px-5 py-2.5 text-sm' : 'px-4 py-2 text-sm')}
          >
            <Sparkles className={clsx('h-4 w-4', loading && 'animate-spin')} />
            {loading ? 'Reading your mood…' : 'Find My Mood'}
          </button>
        </div>
      </div>

      {showChips && (
        <div className="mt-4 flex flex-wrap justify-center gap-2">
          {MOOD_CHIPS.map((chip) => (
            <button key={chip.key} className="chip" onClick={() => !loading && onSubmit(`__preset__${chip.key}`)}>
              <span aria-hidden>{chip.emoji}</span> {chip.label}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
