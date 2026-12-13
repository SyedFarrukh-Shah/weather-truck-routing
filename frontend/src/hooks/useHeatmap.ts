import { useCallback, useEffect, useState } from 'react'
import { fetchHeatmap } from '../api/client'
import type { Corridor, HeatmapResponse } from '../api/types'

export type HeatmapState =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'success'; data: HeatmapResponse }
  | { status: 'error'; message: string }

interface Result {
  corridor: Corridor
  loadLbs: number
  attempt: number
  state: HeatmapState
}

/** Loads the whole 0-48 h grid once per plan. The slider never calls the API again. */
export function useHeatmap(corridor: Corridor | null, loadLbs: number | null) {
  const [result, setResult] = useState<Result | null>(null)
  const [attempt, setAttempt] = useState(0)
  const retry = useCallback(() => setAttempt((n) => n + 1), [])

  useEffect(() => {
    if (!corridor || loadLbs === null) return
    const ctrl = new AbortController()
    const finish = (state: HeatmapState) => setResult({ corridor, loadLbs, attempt, state })
    fetchHeatmap(corridor, loadLbs, ctrl.signal)
      .then((data) => finish({ status: 'success', data }))
      .catch((error: unknown) => {
        if (ctrl.signal.aborted) return
        finish({ status: 'error', message: error instanceof Error ? error.message : 'Heatmap failed to load.' })
      })
    return () => ctrl.abort()
  }, [corridor, loadLbs, attempt])

  // A result for an older plan or attempt is not shown: the current one is still loading.
  let state: HeatmapState = { status: 'idle' }
  if (corridor && loadLbs !== null) {
    const current = result?.corridor === corridor && result.loadLbs === loadLbs && result.attempt === attempt
    state = current ? result.state : { status: 'loading' }
  }

  return { state, retry }
}
