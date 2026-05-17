// frontend/src/hooks/usePolling.js
/**
 * Generic polling hook.
 *
 * Usage:
 *   const { data, loading, error, refresh } = usePolling(fetchLiveStats, 30_000)
 *
 * @param {Function} fetchFn   - async function that returns an axios response
 * @param {number}   interval  - poll interval in ms (default 30 s)
 * @param {boolean}  enabled   - set false to pause polling
 */

import { useState, useEffect, useCallback, useRef } from 'react'

export function usePolling(fetchFn, interval = 30_000, enabled = true) {
  const [data,    setData]    = useState(null)
  const [loading, setLoading] = useState(true)
  const [error,   setError]   = useState(null)
  const timerRef = useRef(null)

  const fetch = useCallback(async () => {
    try {
      const res = await fetchFn()
      setData(res.data)
      setError(null)
    } catch (err) {
      setError(err?.response?.data?.detail || err.message || 'Network error')
    } finally {
      setLoading(false)
    }
  }, [fetchFn])

  useEffect(() => {
    if (!enabled) return
    fetch()                                     // immediate first call
    timerRef.current = setInterval(fetch, interval)
    return () => clearInterval(timerRef.current)
  }, [fetch, interval, enabled])

  return { data, loading, error, refresh: fetch }
}
