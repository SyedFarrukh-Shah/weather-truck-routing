import { describe, expect, it } from 'vitest'
import type { PlanResponse, Route } from '../api/types'
import { checkpointsGeoJSON, planBounds, routesGeoJSON } from './geo'

const route = {
  id: 'r1',
  geometry: [
    [-105, 39.7],
    [-111.9, 40.8],
  ],
  checkpoints: [
    { lat: 39.7, lon: -105, level: 'severe' },
    { lat: 40.8, lon: -111.9, level: null },
  ],
} as unknown as Route

describe('map data', () => {
  it('draws one line per route', () => {
    const [feature] = routesGeoJSON([route]).features
    expect(feature.properties.id).toBe('r1')
    expect(feature.geometry.type).toBe('LineString')
  })

  it('labels checkpoints without a forecast as unavailable', () => {
    const found = checkpointsGeoJSON([route]).features.map((f) => f.properties.level)
    expect(found).toEqual(['severe', 'unavailable'])
  })

  it('fits the map around every route', () => {
    expect(planBounds({ routes: [route] } as unknown as PlanResponse)).toEqual([
      [-111.9, 39.7],
      [-105, 40.8],
    ])
  })
})
