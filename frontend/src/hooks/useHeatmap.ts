import { useCallback, useEffect, useState } from 'react'
import { fetchHeatmap } from '../api/client'
import type { Corridor, HeatmapResponse } from '../api/types'

export type HeatmapState =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'success'; data: HeatmapResponse }
  | { status: 'error'; message: string }

/** Loads the whole 0-48 h grid once per plan. The slider never calls the API again. */
export function useHeatmap(corridor: Corridor | null, loadLbs: number | null) {
  const [state, setState] = useState<HeatmapState>({ status: 'idle' })
  const [attempt, setAttempt] = useState(0)
  const retry = useCallback(() => setAttempt((n) => n + 1), [])

  useEffect(() => {
    if (!corridor || loadLbs === null) {
      setState({ status: 'idle' })
      return
    }
    const ctrl = new AbortController()
    setState({ status: 'loading' })
    fetchHeatmap(corridor, loadLbs, ctrl.signal)
      .then((data) => setState({ status: 'success', data }))
      .catch((error: unknown) => {
        if (ctrl.signal.aborted) return
        setState({ status: 'error', message: error instanceof Error ? error.message : 'Heatmap failed to load.' })
      })
    return () => ctrl.abort()
  }, [corridor, loadLbs, attempt])

  return { state, retry }
}
