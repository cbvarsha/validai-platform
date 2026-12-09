import { useEffect, useState } from 'react'
import { ApiError } from '../lib/api'

/** Shared async-state helper: loading / error (incl. 403) / data. */
export function useAsync<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [forbidden, setForbidden] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    setForbidden(false)
    fn()
      .then((d) => {
        if (!cancelled) setData(d)
      })
      .catch((e) => {
        if (cancelled) return
        if (e instanceof ApiError && e.status === 403) {
          setForbidden(true)
          setError('You do not have permission for this action in your current role. Switch role or ask a QA Reviewer / Administrator.')
        } else {
          setError(e instanceof Error ? e.message : 'Request failed')
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, reloadKey])

  return { data, loading, error, forbidden, reload: () => setReloadKey((k) => k + 1) }
}

export function formatError(e: unknown): string {
  if (e instanceof ApiError && e.status === 403) {
    return 'Forbidden (403): your current role cannot perform this action. Switch to QA Reviewer or Administrator.'
  }
  return e instanceof Error ? e.message : 'Request failed'
}
