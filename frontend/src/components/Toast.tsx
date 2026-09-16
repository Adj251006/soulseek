import { useEffect } from 'react'
import { create } from 'zustand'
import clsx from 'clsx'
import { CheckCircle2, X } from 'lucide-react'
import { Link } from 'react-router-dom'

interface ToastItem {
  id: number
  message: string
  linkTo?: string
  linkLabel?: string
  tone?: 'success' | 'error'
}

interface ToastState {
  toasts: ToastItem[]
  push: (t: Omit<ToastItem, 'id'>) => void
  dismiss: (id: number) => void
}

let nextId = 1

export const useToast = create<ToastState>((set) => ({
  toasts: [],
  push: (t) => {
    const id = nextId++
    set((s) => ({ toasts: [...s.toasts, { ...t, id }] }))
    setTimeout(() => set((s) => ({ toasts: s.toasts.filter((x) => x.id !== id) })), 5200)
  },
  dismiss: (id) => set((s) => ({ toasts: s.toasts.filter((x) => x.id !== id) })),
}))

export function ToastHost() {
  const toasts = useToast((s) => s.toasts)
  const dismiss = useToast((s) => s.dismiss)

  useEffect(() => { /* keeps the host subscribed */ }, [toasts.length])

  if (!toasts.length) return null

  return (
    <div className="pointer-events-none fixed bottom-28 left-1/2 z-50 flex w-[min(92vw,420px)] -translate-x-1/2 flex-col gap-2">
      {toasts.map((t) => (
        <div
          key={t.id}
          className={clsx(
            'pointer-events-auto flex animate-fade-up items-center gap-3 rounded-xl border px-4 py-3 shadow-glow backdrop-blur-xl',
            t.tone === 'error'
              ? 'border-rose-400/30 bg-rose-500/10 text-rose-100'
              : 'border-emerald-400/25 bg-ink-850/95 text-slate-200',
          )}
        >
          <CheckCircle2 className={clsx('h-4 w-4 shrink-0',
            t.tone === 'error' ? 'text-rose-300' : 'text-emerald-400')} />
          <span className="flex-1 text-sm">{t.message}</span>
          {t.linkTo && (
            <Link to={t.linkTo} onClick={() => dismiss(t.id)}
              className="shrink-0 text-sm font-medium text-violet-300 hover:text-violet-200">
              {t.linkLabel ?? 'Open'}
            </Link>
          )}
          <button onClick={() => dismiss(t.id)} aria-label="Dismiss"
            className="shrink-0 text-slate-500 hover:text-white">
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      ))}
    </div>
  )
}
