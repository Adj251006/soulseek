import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError } from '@/services/api'

interface State<T> {
  data: T | null
  loading: boolean
  error: string | null
}

/** Small async hook so every page gets identical loading/error handling. */
export function useAsync<T>(fn: () => Promise<T>, deps: unknown[] = []): State<T> & {
  reload: () => void
} {
  const [state, setState] = useState<State<T>>({ data: null, loading: true, error: null })
  const [tick, setTick] = useState(0)
  const alive = useRef(true)
  const fnRef = useRef(fn)
  fnRef.current = fn

  useEffect(() => {
    alive.current = true
    setState((s) => ({ ...s, loading: true, error: null }))
    fnRef.current()
      .then((data) => alive.current && setState({ data, loading: false, error: null }))
      .catch((err: unknown) =>
        alive.current &&
        setState({
          data: null,
          loading: false,
          error: err instanceof ApiError ? err.message : 'Something went wrong. Please try again.',
        }))
    return () => { alive.current = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick])

  const reload = useCallback(() => setTick((t) => t + 1), [])
  return { ...state, reload }
}
