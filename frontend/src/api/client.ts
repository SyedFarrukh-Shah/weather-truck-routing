import type { Corridor, HeatmapResponse, Place, PlanRequest, PlanResponse } from './types'

export class ApiError extends Error {
  status: number
  code: string

  constructor(message: string, status: number, code: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}

/** Turn the API's error bodies (our {error, code} or DRF's {field: [msg]}) into one sentence. */
function messageFrom(body: unknown, fallback: string): { message: string; code: string } {
  if (body && typeof body === 'object') {
    const record = body as Record<string, unknown>
    if (typeof record.error === 'string') {
      return { message: record.error, code: typeof record.code === 'string' ? record.code : 'error' }
    }
    const parts = Object.entries(record).map(([field, value]) => {
      const text = Array.isArray(value) ? value.join(' ') : String(value)
      return `${field.replace(/_/g, ' ')}: ${text}`
    })
    if (parts.length) return { message: parts.join(' '), code: 'validation_error' }
  }
  return { message: fallback, code: 'error' }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, init)
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new ApiError('Could not reach the server. Check your connection and try again.', 0, 'network')
  }
  const body: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const { message, code } = messageFrom(body, `The server returned an error (${response.status}).`)
    throw new ApiError(message, response.status, code)
  }
  return body as T
}

function postJson<T>(path: string, payload: unknown, signal?: AbortSignal): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
    signal,
  })
}

export function planTrip(payload: PlanRequest, signal?: AbortSignal): Promise<PlanResponse> {
  return postJson<PlanResponse>('/api/plan', payload, signal)
}

export function fetchHeatmap(corridor: Corridor, loadLbs: number, signal?: AbortSignal): Promise<HeatmapResponse> {
  return postJson<HeatmapResponse>('/api/heatmap', { corridor, load_lbs: loadLbs }, signal)
}

export async function searchPlaces(query: string, signal?: AbortSignal): Promise<Place[]> {
  const data = await request<{ results: Place[] }>(`/api/geocode?q=${encodeURIComponent(query)}`, { signal })
  return data.results
}
