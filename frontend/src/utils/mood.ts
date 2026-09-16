export const EMOTION_ORDER = [
  'happy', 'sad', 'angry', 'romantic', 'calm', 'lonely', 'motivation', 'nostalgic', 'devotional',
] as const

export type Emotion = (typeof EMOTION_ORDER)[number]

export const EMOTION_LABEL: Record<string, string> = {
  happy: 'Happy', sad: 'Sad', angry: 'Intense', romantic: 'Romantic', calm: 'Calm',
  lonely: 'Lonely', motivation: 'Energetic', nostalgic: 'Nostalgic', devotional: 'Devotional',
}

export const EMOTION_COLOR: Record<string, string> = {
  happy: '#fbbf24', sad: '#60a5fa', angry: '#fb7185', romantic: '#f472b6', calm: '#5eead4',
  lonely: '#818cf8', motivation: '#fb923c', nostalgic: '#c084fc', devotional: '#facc15',
}

export const EMOTION_EMOJI: Record<string, string> = {
  happy: '😊', sad: '💙', angry: '🔥', romantic: '❤️', calm: '🌙',
  lonely: '🌧', motivation: '⚡️', nostalgic: '🕰', devotional: '🕉',
}

export const MOOD_CHIPS = [
  { key: 'happy', label: 'Happy', emoji: '😊' },
  { key: 'sad', label: 'Sad', emoji: '💙' },
  { key: 'romantic', label: 'Romantic', emoji: '❤️' },
  { key: 'energetic', label: 'Energetic', emoji: '🔥' },
  { key: 'calm', label: 'Calm', emoji: '🌙' },
  { key: 'nostalgic', label: 'Nostalgic', emoji: '🕰' },
  { key: 'devotional', label: 'Devotional', emoji: '🕉' },
  { key: 'party', label: 'Party', emoji: '🎉' },
] as const

export function moodGradient(valence: number, arousal: number, seed = 0.5): string {
  const jitter = (seed - 0.5) * 60
  const angle = 110 + Math.round(seed * 140)
  const warm = `hsl(${Math.round(285 - valence * 235 + jitter)}, ${72 + Math.round(seed * 16)}%, ${56 + Math.round(arousal * 12)}%)`
  const cool = `hsl(${Math.round(205 + arousal * 125 + jitter)}, 74%, ${44 + Math.round(seed * 16)}%)`
  return `linear-gradient(${angle}deg, ${warm}, ${cool})`
}

export function topEmotions(emotions: Record<string, number>, n = 3) {
  return Object.entries(emotions || {})
    .filter(([, v]) => Number.isFinite(v) && v > 0.02)
    .sort((a, b) => b[1] - a[1])
    .slice(0, n)
    .map(([key, value]) => ({ key, value, label: EMOTION_LABEL[key] ?? key }))
}

export const SIGNAL_DESCRIPTION: Record<string, string> = {
  lyrics: 'How closely the emotion detected in the song’s lyrics matches your mood.',
  audio: 'How closely the measured audio profile (energy, tempo, timbre) matches your mood.',
  semantic: 'Embedding similarity between what you typed and the song’s text.',
  clap: 'Contrastive audio↔text similarity between your description and the waveform.',
  genre: 'How well the song’s genre and catalogue tags suit this mood.',
}
