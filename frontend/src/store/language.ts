import { create } from 'zustand'
import type { LanguageCode } from '@/types'

const KEY = 'soulseek.language'

export const LANGUAGES: { code: LanguageCode; label: string; short: string }[] = [
  { code: 'hi', label: 'Hindi', short: 'हि' },
  { code: 'mr', label: 'Marathi', short: 'म' },
  { code: 'all', label: 'All', short: '∞' },
]

function read(): LanguageCode {
  try {
    const v = localStorage.getItem(KEY)
    if (v === 'hi' || v === 'mr' || v === 'all') return v
  } catch { /* private mode / blocked storage */ }
  return 'hi'
}

interface LanguageState {
  language: LanguageCode
  setLanguage: (l: LanguageCode) => void
}

/** Hindi and Marathi are separate libraries — never mixed unless "All". */
export const useLanguage = create<LanguageState>((set) => ({
  language: read(),
  setLanguage: (language) => {
    try { localStorage.setItem(KEY, language) } catch { /* ignore */ }
    set({ language })
  },
}))
