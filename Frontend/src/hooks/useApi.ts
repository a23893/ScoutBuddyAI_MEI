import { useCallback, useEffect, useState } from 'react'

interface ApiState<T> {
  data: T | null
  loading: boolean
  error: string | null
  reload: () => void
}

/**
 * Runs `fetcher` when the component appears and whenever `deps` change.
 * Pass null as fetcher to wait (nothing is requested). `reload` runs the request again.
 */
export function useApi<T>(fetcher: (() => Promise<T>) | null, deps: unknown[]): ApiState<T> {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(fetcher !== null)
  const [error, setError] = useState<string | null>(null)
  const [reloads, setReloads] = useState(0)

  useEffect(() => {
    if (!fetcher) {
      setData(null)
      setLoading(false)
      return
    }
    let outdated = false // ignore the answer if the request was replaced by a newer one
    setLoading(true)
    setError(null)
    fetcher()
      .then((result) => !outdated && setData(result))
      .catch((err: Error) => {
        if (outdated) return
        setData(null)
        setError(err.message)
      })
      .finally(() => !outdated && setLoading(false))
    return () => {
      outdated = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, reloads])

  const reload = useCallback(() => setReloads((count) => count + 1), [])
  return { data, loading, error, reload }
}
