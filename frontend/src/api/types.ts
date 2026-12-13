// Types mirror the API contract served by backend/trips/api/views.py.

export type Level = 'low' | 'moderate' | 'high' | 'severe' | 'no_travel'

export const LEVELS: Level[] = ['low', 'moderate', 'high', 'severe', 'no_travel']

export interface Place {
  name: string
  lat: number
  lon: number
}

export interface PlanRequest {
  origin: Place | string
  destination: Place | string
  departure_time: string
  load_lbs: number
  interval_miles: 10 | 25 | 50
}

export interface Weather {
  wind_mph: number
  gust_mph: number
  rain_in_hr: number
  snow_in_hr: number
}

export interface Checkpoint {
  mile: number
  segment_miles: number
  lat: number
  lon: number
  eta: string
  weather: Weather | null
  levels: { wind: Level; rain: Level; snow: Level } | null
  load_adjusted: boolean
  level: Level | null
  forecast_available: boolean
}

export interface RouteSummary {
  miles_by_level: Record<Level, number>
  avg_risk: number
  unavailable_miles: number
  rank: number
  not_recommended: boolean
  reasons: string[]
}

export interface Route {
  id: string
  label: string
  synthesized: boolean
  geometry: [number, number][]
  distance_miles: number
  duration_s: number
  arrival_time: string
  summary: RouteSummary
  checkpoints: Checkpoint[]
}

export interface Corridor {
  /** Cell centres [lon, lat] of a square grid. */
  points: [number, number][]
  cell_deg: number
  start_time: string
}

export interface PlanResponse {
  origin: Place
  destination: Place
  recommended_route_id: string
  /** False when even the best route crosses No Travel weather. */
  travel_advised: boolean
  routing_weight_lbs: number
  routes: Route[]
  corridor: Corridor
}

export type HeatmapMetric = 'risk' | 'wind' | 'rain' | 'snow'

export interface HeatmapResponse {
  hours: number
  start_time: string
  points: [number, number][]
  /** Risk level 0-4 per point per hour, or null when beyond the forecast. */
  risk: (number | null)[][]
  wind: (number | null)[][]
  rain: (number | null)[][]
  snow: (number | null)[][]
  available_hours: boolean[]
}
