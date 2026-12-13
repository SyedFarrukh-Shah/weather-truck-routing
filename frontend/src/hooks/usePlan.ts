import { useCallback, useEffect, useRef, useState } from 'react'
import { planTrip } from '../api/client'
import type { PlanRequest, PlanResponse } from '../api/types'

export type PlanState =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'success'; data: PlanResponse; request: PlanRequest }
  | { status: 'error'; message: string }

export function usePlan() {
  const [state, setState] = useState<PlanState>({ status: 'idle' })
  const controller = useRef<AbortController | null>(null)
  const lastRequest = useRef<PlanRequest | null>(null)

  const run = useCallback(async (request: PlanRequest) => {
    lastRequest.current = request
    controller.current?.abort()
    const ctrl = new AbortController()
    controller.current = ctrl
    setState({ status: 'loading' })
    try {
      const data = await planTrip(request, ctrl.signal)
      setState({ status: 'success', data, request })
    } catch (error) {
      if (ctrl.signal.aborted) return
      setState({ status: 'error', message: error instanceof Error ? error.message : 'Something went wrong.' })
    }
  }, [])

  useEffect(() => () => controller.current?.abort(), [])

  const retry = useCallback(() => {
    if (lastRequest.current) void run(lastRequest.current)
  }, [run])

  return { state, run, retry }
}
