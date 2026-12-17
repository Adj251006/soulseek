import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import clsx from 'clsx'
import {
  Camera, Clock, Compass, Heart, Home, ListMusic, Menu, Search, Sparkles, X,
} from 'lucide-react'
import { PlayerBar } from '@/components/PlayerBar'
import { LanguageSwitch } from '@/components/LanguageSwitch'
import { ToastHost } from '@/components/Toast'
import { useLibrary } from '@/store/library'
import { api } from '@/services/api'
import type { SystemInfo } from '@/types'

const NAV = [
  { to: '/', label: 'Home', icon: Home, end: true },
  { to: '/explore', label: 'Explore', icon: Compass },
  { to: '/search', label: 'Search', icon: Search },
  { to: '/camera', label: 'Mood camera', icon: Camera },
  { to: '/playlists', label: 'Playlists', icon: ListMusic },
  { to: '/favorites', label: 'Favourites', icon: Heart },
  { to: '/history', label: 'Mood history', icon: Clock },
]

export function AppLayout() {
  const [open, setOpen] = useState(false)
  const [info, setInfo] = useState<SystemInfo | null>(null)
  const refresh = useLibrary((s) => s.refresh)
  const location = useLocation()

  useEffect(() => { void refresh() }, [refresh])
  useEffect(() => { api.systemInfo().then(setInfo).catch(() => setInfo(null)) }, [])
  useEffect(() => { setOpen(false) }, [location.pathname])

  return (
    <div className="flex min-h-screen">
      {/* sidebar */}
      <aside
        className={clsx(
          'fixed inset-y-0 left-0 z-50 flex w-[248px] flex-col border-r border-white/[.06] bg-ink-900/90 backdrop-blur-2xl transition-transform duration-300 lg:translate-x-0',
          open ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="flex items-center justify-between px-5 py-5">
          <NavLink to="/" className="flex items-center gap-2.5">
            <span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-violet-500 to-fuchsia-500 shadow-glow">
              <Sparkles className="h-4.5 w-4.5 text-white" />
            </span>
            <span className="font-display text-lg font-semibold tracking-tight text-white">SoulSeek</span>
          </NavLink>
          <button onClick={() => setOpen(false)} className="lg:hidden" aria-label="Close menu">
            <X className="h-5 w-5 text-slate-400" />
          </button>
        </div>

        <nav className="flex-1 space-y-0.5 px-3">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to} to={to} end={end}
              className={({ isActive }) => clsx(
                'flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-all',
                isActive
                  ? 'bg-white/[.08] font-medium text-white shadow-[inset_0_0_0_1px_rgba(255,255,255,.06)]'
                  : 'text-slate-400 hover:bg-white/[.045] hover:text-white',
              )}
            >
              <Icon className="h-4.5 w-4.5" /> {label}
            </NavLink>
          ))}
        </nav>

        <div className="space-y-2.5 p-3">
          <LanguageSwitch info={info} />
          <div className="rounded-xl border border-white/[.07] bg-white/[.03] p-3">
            <p className="label mb-2">AI pipeline</p>
            {info ? (
              <ul className="space-y-1 text-[11px] leading-relaxed text-slate-400">
                <li className="flex justify-between gap-2">
                  <span>Songs</span><span className="tabular-nums text-slate-300">{info.songs}</span>
                </li>
                <li className="flex justify-between gap-2">
                  <span>Audio analysed</span><span className="tabular-nums text-slate-300">{info.withAudio}</span>
                </li>
                <li className="flex justify-between gap-2">
                  <span>Lyrics analysed</span><span className="tabular-nums text-slate-300">{info.withLyrics}</span>
                </li>
                <li className="mt-1.5 border-t border-white/[.06] pt-1.5">
                  <span className={clsx('inline-flex items-center gap-1.5',
                    info.useRealModels ? 'text-emerald-300' : 'text-amber-300/90')}>
                    <span className="h-1.5 w-1.5 rounded-full bg-current" />
                    {info.useRealModels ? 'Transformer models' : 'Lightweight mode'}
                  </span>
                </li>
              </ul>
            ) : (
              <p className="text-[11px] text-slate-500">Connecting to the engine…</p>
            )}
          </div>
          <p className="px-1 text-[10px] leading-relaxed text-slate-600">
            Hindi &amp; Marathi · mood-aware recommendations · runs offline
          </p>
        </div>
      </aside>

      {open && <div className="fixed inset-0 z-40 bg-black/60 lg:hidden" onClick={() => setOpen(false)} />}

      {/* content */}
      <div className="flex min-w-0 flex-1 flex-col lg:pl-[248px]">
        <header className="sticky top-0 z-30 flex items-center gap-3 border-b border-white/[.05] bg-ink-950/70 px-4 py-3 backdrop-blur-xl lg:hidden">
          <button onClick={() => setOpen(true)} aria-label="Open menu"
            className="grid h-9 w-9 place-items-center rounded-lg border border-white/10">
            <Menu className="h-4.5 w-4.5 text-slate-300" />
          </button>
          <span className="font-display font-semibold text-white">SoulSeek</span>
        </header>

        <main className="flex-1 pb-player">
          <Outlet />
        </main>
      </div>

      <ToastHost />
      <PlayerBar />
    </div>
  )
}
