import { useCallback, useEffect, useRef, useState } from 'react'
import clsx from 'clsx'
import { AlertTriangle, Camera, CameraOff, Loader2, RefreshCw, Sparkles } from 'lucide-react'
import { api, ApiError } from '@/services/api'
import { SongCard } from '@/components/SongCard'
import { useLanguage } from '@/store/language'
import { EMOTION_LABEL } from '@/utils/mood'
import type { FaceMoodResponse, RecommendResponse } from '@/types'

/** 10 frames over ~3s. One frame catches a blink; ten do not. */
const FRAME_COUNT = 10
const FRAME_GAP_MS = 300
const CAPTURE_W = 480
const CAPTURE_H = 360

const EXPRESSION_LABEL: Record<string, string> = {
  neutral: 'Neutral', happiness: 'Happy', surprise: 'Surprised', sadness: 'Sad',
  anger: 'Angry', disgust: 'Disgust', fear: 'Fear', contempt: 'Contempt',
}

type Phase = 'idle' | 'starting' | 'ready' | 'reading' | 'done' | 'denied'

export function CameraPage() {
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const streamRef = useRef<MediaStream | null>(null)

  const [phase, setPhase] = useState<Phase>('idle')
  const [error, setError] = useState<string | null>(null)
  const [progress, setProgress] = useState(0)
  const [reading, setReading] = useState<FaceMoodResponse | null>(null)
  const [extraText, setExtraText] = useState('')
  const [results, setResults] = useState<RecommendResponse | null>(null)
  const [searching, setSearching] = useState(false)
  const language = useLanguage((s) => s.language)

  const stopCamera = useCallback(() => {
    streamRef.current?.getTracks().forEach((t) => t.stop())
    streamRef.current = null
  }, [])

  useEffect(() => stopCamera, [stopCamera])

  const startCamera = useCallback(async () => {
    setError(null)
    setPhase('starting')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 960, height: 720, facingMode: 'user' }, audio: false,
      })
      streamRef.current = stream
      if (videoRef.current) {
        videoRef.current.srcObject = stream
        await videoRef.current.play()
      }
      setPhase('ready')
    } catch {
      setPhase('denied')
      setError('The browser would not give access to the camera. Allow it for this site and try again.')
    }
  }, [])

  const grabFrame = useCallback((): string | null => {
    const video = videoRef.current
    const canvas = canvasRef.current
    if (!video || !canvas || video.videoWidth === 0) return null
    canvas.width = CAPTURE_W
    canvas.height = CAPTURE_H
    const ctx = canvas.getContext('2d')
    if (!ctx) return null
    ctx.drawImage(video, 0, 0, CAPTURE_W, CAPTURE_H)
    return canvas.toDataURL('image/jpeg', 0.72)
  }, [])

  const read = useCallback(async () => {
    setPhase('reading')
    setError(null)
    setResults(null)
    setReading(null)
    setProgress(0)

    const frames: string[] = []
    for (let i = 0; i < FRAME_COUNT; i += 1) {
      const frame = grabFrame()
      if (frame) frames.push(frame)
      setProgress(Math.round(((i + 1) / FRAME_COUNT) * 100))
      await new Promise((r) => setTimeout(r, FRAME_GAP_MS))
    }

    try {
      const res = await api.readFace(frames)
      setReading(res)
      setPhase('done')
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'The expression model could not be reached.')
      setPhase('ready')
    }
  }, [grabFrame])

  const findSongs = useCallback(async () => {
    if (!reading?.expressions) return
    setSearching(true)
    setError(null)
    try {
      const res = await api.recommendFromFace({
        expressions: reading.expressions,
        extraText: extraText.trim(),
        language,
        limit: 16,
      })
      setResults(res)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not build a playlist.')
    } finally {
      setSearching(false)
    }
  }, [reading, extraText, language])

  const expressions = reading?.expressions ?? {}
  const rankedExpressions = Object.entries(expressions).sort((a, b) => b[1] - a[1])
  const moodEmotions = Object.entries(reading?.mood?.emotions ?? {})
    .filter(([, v]) => v > 0.02).sort((a, b) => b[1] - a[1])

  return (
    <div className="mx-auto max-w-6xl space-y-8 px-4 py-8 lg:px-8">
      <header className="space-y-2">
        <p className="label">Camera mood input</p>
        <h1 className="font-display text-3xl font-semibold tracking-tight text-white">
          Let the camera read your face
        </h1>
        <p className="max-w-2xl text-sm leading-relaxed text-slate-400">
          OpenCV finds your face, a FER+ convolutional network classifies the expression,
          and the result feeds the same five-signal engine the text search uses. Frames are
          decoded in memory and thrown away &mdash; nothing is saved, nothing leaves this machine.
        </p>
      </header>

      {/* honest limits, stated before anyone is surprised by them */}
      <div className="flex gap-3 rounded-2xl border border-amber-500/25 bg-amber-500/[.06] p-4">
        <AlertTriangle className="mt-0.5 h-4.5 w-4.5 shrink-0 text-amber-400" />
        <div className="space-y-1 text-sm leading-relaxed text-amber-100/80">
          <p className="font-medium text-amber-200">A face shows less than a sentence does.</p>
          <p>
            This reads <strong>happy, sad, angry, surprised, fearful, neutral</strong> and
            maps them onto four of the nine moods. <strong>Romantic</strong>,{' '}
            <strong>nostalgic</strong> and <strong>devotional</strong> have no facial
            signature at all &mdash; no camera can detect them. Add them in words below if you want them.
          </p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        {/* camera */}
        <section className="space-y-4 rounded-3xl border border-white/[.07] bg-white/[.03] p-5">
          <div className="relative aspect-[4/3] overflow-hidden rounded-2xl bg-ink-900">
            <video
              ref={videoRef} playsInline muted
              className={clsx('h-full w-full scale-x-[-1] object-cover transition-opacity',
                phase === 'idle' || phase === 'denied' ? 'opacity-0' : 'opacity-100')}
            />
            <canvas ref={canvasRef} className="hidden" />

            {(phase === 'idle' || phase === 'denied') && (
              <div className="absolute inset-0 grid place-items-center">
                <div className="space-y-3 text-center">
                  <CameraOff className="mx-auto h-8 w-8 text-slate-600" />
                  <p className="text-sm text-slate-500">Camera is off</p>
                </div>
              </div>
            )}

            {phase === 'reading' && (
              <div className="absolute inset-x-0 bottom-0 space-y-2 bg-gradient-to-t from-black/85 to-transparent p-4">
                <p className="text-xs font-medium text-white">
                  Hold your expression&hellip; {progress}%
                </p>
                <div className="h-1 overflow-hidden rounded-full bg-white/15">
                  <div className="h-full rounded-full bg-violet-400 transition-all duration-200"
                       style={{ width: `${progress}%` }} />
                </div>
              </div>
            )}
          </div>

          <div className="flex flex-wrap gap-2.5">
            {phase === 'idle' || phase === 'denied' ? (
              <button onClick={startCamera} className="btn-primary">
                <Camera className="h-4 w-4" /> Turn on camera
              </button>
            ) : (
              <>
                <button onClick={read} disabled={phase === 'reading' || phase === 'starting'}
                        className="btn-primary disabled:opacity-50">
                  {phase === 'reading'
                    ? <><Loader2 className="h-4 w-4 animate-spin" /> Reading&hellip;</>
                    : <><Sparkles className="h-4 w-4" /> Read my expression</>}
                </button>
                <button onClick={() => { stopCamera(); setPhase('idle') }} className="btn-ghost">
                  <CameraOff className="h-4 w-4" /> Stop camera
                </button>
              </>
            )}
          </div>

          {error && <p className="text-sm text-rose-300">{error}</p>}
        </section>

        {/* reading */}
        <section className="space-y-4 rounded-3xl border border-white/[.07] bg-white/[.03] p-5">
          {!reading && (
            <p className="py-12 text-center text-sm text-slate-500">
              Turn on the camera and read your expression. The result appears here
              before any songs are chosen, so you can correct it.
            </p>
          )}

          {reading && !reading.available && (
            <div className="space-y-3">
              <p className="font-medium text-amber-200">The expression model is not installed.</p>
              <p className="text-sm leading-relaxed text-slate-400">{reading.detail}</p>
              <p className="text-xs text-slate-500">
                This feature switches itself off rather than guessing from a smile detector.
              </p>
            </div>
          )}

          {reading?.available && reading.framesWithFace === 0 && (
            <div className="space-y-3">
              <p className="font-medium text-slate-200">No face found.</p>
              <p className="text-sm text-slate-400">{reading.detail}</p>
              <button onClick={read} className="btn-ghost"><RefreshCw className="h-4 w-4" /> Try again</button>
            </div>
          )}

          {reading?.mood && reading.framesWithFace > 0 && (
            <div className="space-y-5">
              <div>
                <p className="label mb-1">
                  {reading.noClearExpression ? 'No clear expression' : 'Detected mood'}
                </p>
                <h2 className="font-display text-3xl font-semibold text-white">
                  {EMOTION_LABEL[reading.mood.primaryEmotion] ?? reading.mood.label}
                </h2>
                <p className="mt-1 text-xs text-slate-500">
                  {reading.framesWithFace} of {reading.framesSent} frames had a face &middot;{' '}
                  {Math.round(reading.mood.confidence * 100)}% confidence &middot; {reading.backend}
                </p>
              </div>

              <div className="space-y-2">
                <p className="label">Facial expression</p>
                {rankedExpressions.slice(0, 4).map(([key, value]) => (
                  <div key={key} className="flex items-center gap-3">
                    <span className="w-20 shrink-0 text-xs text-slate-400">
                      {EXPRESSION_LABEL[key] ?? key}
                    </span>
                    <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-white/[.07]">
                      <div className="h-full rounded-full bg-violet-400"
                           style={{ width: `${Math.round(value * 100)}%` }} />
                    </div>
                    <span className="w-9 shrink-0 text-right text-xs tabular-nums text-slate-400">
                      {Math.round(value * 100)}%
                    </span>
                  </div>
                ))}
              </div>

              {reading.noClearExpression ? (
                <p className="rounded-xl border border-white/[.07] bg-white/[.03] p-3 text-[11px] leading-relaxed text-slate-400">
                  Your face came back {Math.round((1 - reading.expressiveMass) * 100)}% neutral,
                  so nothing was really read and it has defaulted to Calm. FER+ only knows the
                  six basic expressions &mdash; talking, pouting or pulling a face is not one of
                  them and lands on neutral. For a clearer read, hold one plain expression
                  (a wide smile, a frown) facing the light. Or just type what you want below.
                </p>
              ) : (
                <p className="text-[11px] leading-relaxed text-slate-500">
                  Neutral is treated as &ldquo;no expression&rdquo; rather than a mood &mdash; a
                  resting face reads mostly neutral even while you are smiling. It only
                  counts as Calm when there is nothing else on your face.
                </p>
              )}

              <div className="space-y-2">
                <p className="label">Full spread &mdash; what the ranking actually uses</p>
                <div className="flex flex-wrap gap-1.5">
                  {moodEmotions.slice(0, 5).map(([key, value]) => (
                    <span key={key} className="chip">
                      {EMOTION_LABEL[key] ?? key} {Math.round(value * 100)}%
                    </span>
                  ))}
                </div>
              </div>

              <div className="space-y-2 border-t border-white/[.06] pt-4">
                <label htmlFor="extra" className="label block">
                  Add anything the camera cannot see
                </label>
                <input
                  id="extra" value={extraText} onChange={(e) => setExtraText(e.target.value)}
                  onKeyDown={(e) => { if (e.key === 'Enter') void findSongs() }}
                  placeholder="e.g. nostalgic, romantic, marathi, something for the gym"
                  className="w-full rounded-xl border border-white/10 bg-ink-850/70 px-4 py-3 text-sm text-white placeholder:text-slate-500 backdrop-blur focus:border-accent/45 focus:outline-none"
                />
                <p className="text-[11px] text-slate-500">
                  Optional. When you type here the words carry 55% of the blend and your face 45%.
                </p>
              </div>

              <button onClick={findSongs} disabled={searching} className="btn-primary w-full disabled:opacity-50">
                {searching
                  ? <><Loader2 className="h-4 w-4 animate-spin" /> Building playlist&hellip;</>
                  : <><Sparkles className="h-4 w-4" /> Find songs for this mood</>}
              </button>
            </div>
          )}
        </section>
      </div>

      {results && (
        <section className="space-y-4">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <h2 className="font-display text-xl font-semibold text-white">
                Songs for your expression
              </h2>
              <p className="text-sm text-slate-500">
                Ranked by the same fused mood-compatibility score as the text search
              </p>
            </div>
            <p className="text-xs text-slate-500">
              {results.total} songs &middot; scored in {results.tookMs} ms
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {results.results.map((rec, i) => (
              <SongCard key={rec.song.id} song={rec.song} recommendation={rec} index={i}
                        queue={results.results.map((r) => r.song)} />
            ))}
          </div>
        </section>
      )}
    </div>
  )
}
