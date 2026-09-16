import type { ReactNode } from 'react'
import clsx from 'clsx'
import { AlertTriangle, RefreshCw, SearchX } from 'lucide-react'

export function EmptyState({
  icon, title, description, action,
}: { icon?: ReactNode; title: string; description?: string; action?: ReactNode }) {
  return (
    <div className="card flex flex-col items-center gap-3 px-6 py-14 text-center">
      <div className="grid h-14 w-14 place-items-center rounded-2xl bg-white/[.04] text-slate-400">
        {icon ?? <SearchX className="h-6 w-6" />}
      </div>
      <h3 className="font-display text-lg font-semibold text-white">{title}</h3>
      {description && <p className="max-w-md text-sm leading-relaxed text-slate-400">{description}</p>}
      {action}
    </div>
  )
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="card flex flex-col items-center gap-3 border-rose-500/20 px-6 py-12 text-center">
      <div className="grid h-14 w-14 place-items-center rounded-2xl bg-rose-500/10 text-rose-300">
        <AlertTriangle className="h-6 w-6" />
      </div>
      <h3 className="font-display text-lg font-semibold text-white">That didn’t work</h3>
      <p className="max-w-md text-sm leading-relaxed text-slate-400">{message}</p>
      {onRetry && (
        <button className="btn-ghost mt-1 px-4 py-2 text-sm" onClick={onRetry}>
          <RefreshCw className="h-4 w-4" /> Try again
        </button>
      )}
    </div>
  )
}

export function CardSkeleton({ count = 8, className }: { count?: number; className?: string }) {
  return (
    <div className={clsx('grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4', className)}>
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="card space-y-3 p-4">
          <div className="skeleton aspect-square w-full rounded-xl" />
          <div className="skeleton h-4 w-3/4" />
          <div className="skeleton h-3 w-1/2" />
          <div className="skeleton h-1.5 w-full" />
        </div>
      ))}
    </div>
  )
}

export function RowSkeleton({ count = 6 }: { count?: number }) {
  return (
    <div className="space-y-2">
      {Array.from({ length: count }).map((_, i) => (
        <div key={i} className="card flex items-center gap-4 p-3">
          <div className="skeleton h-12 w-12 rounded-lg" />
          <div className="flex-1 space-y-2">
            <div className="skeleton h-3.5 w-1/3" />
            <div className="skeleton h-3 w-1/5" />
          </div>
          <div className="skeleton h-8 w-12 rounded-lg" />
        </div>
      ))}
    </div>
  )
}

const THINKING = [
  'Understanding your mood…',
  'Reading the emotion in your words…',
  'Comparing lyrics, audio and meaning…',
  'Finding the perfect Hindi songs…',
]

export function ThinkingState({ step = 0 }: { step?: number }) {
  return (
    <div className="card flex flex-col items-center gap-5 px-6 py-16">
      <div className="flex h-12 items-end gap-1.5">
        {[0, 1, 2, 3, 4, 5, 6].map((i) => (
          <span
            key={i}
            className="w-1.5 origin-bottom rounded-full bg-gradient-to-t from-violet-500 to-fuchsia-400 animate-bar"
            style={{ height: '100%', animationDelay: `${i * 0.11}s` }}
          />
        ))}
      </div>
      <p className="font-display text-sm text-slate-300">{THINKING[step % THINKING.length]}</p>
      <div className="h-1 w-56 overflow-hidden rounded-full bg-white/[.06]">
        <div className="h-full w-1/3 animate-shimmer rounded-full bg-gradient-to-r from-transparent via-violet-400 to-transparent" />
      </div>
    </div>
  )
}
