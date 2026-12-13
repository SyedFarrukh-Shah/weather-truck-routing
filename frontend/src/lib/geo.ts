import type { PlanResponse, Route } from '../api/types'
import { ROUTE_COLORS } from './format'

interface Feature {
  type: 'Feature'
  geometry: { type: 'LineString'; coordinates: [number, number][] } | { type: 'Point'; coordinates: [number, number] }
  properties: Record<string, string | number>
}

export interface FeatureCollection {
  type: 'FeatureCollection'
  features: Feature[]
}

export function routesGeoJSON(routes: Route[]): FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: routes.map((route, index) => ({
      type: 'Feature',
      geometry: { type: 'LineString', coordinates: route.geometry },
      properties: { id: route.id, color: ROUTE_COLORS[index % ROUTE_COLORS.length] },
    })),
  }
}

export function checkpointsGeoJSON(routes: Route[]): FeatureCollection {
  return {
    type: 'FeatureCollection',
    features: routes.flatMap((route) =>
      route.checkpoints.map((cp, index) => ({
        type: 'Feature' as const,
        geometry: { type: 'Point' as const, coordinates: [cp.lon, cp.lat] as [number, number] },
        properties: { route: route.id, index, level: cp.level ?? 'unavailable' },
      })),
    ),
  }
}

export function planBounds(plan: PlanResponse): [[number, number], [number, number]] {
  let minLon = Infinity
  let minLat = Infinity
  let maxLon = -Infinity
  let maxLat = -Infinity
  for (const route of plan.routes) {
    for (const [lon, lat] of route.geometry) {
      minLon = Math.min(minLon, lon)
      maxLon = Math.max(maxLon, lon)
      minLat = Math.min(minLat, lat)
      maxLat = Math.max(maxLat, lat)
    }
  }
  return [
    [minLon, minLat],
    [maxLon, maxLat],
  ]
}
