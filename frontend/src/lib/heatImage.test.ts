import { describe, expect, it } from 'vitest'
import type { HeatmapResponse } from '../api/types'
import { cellLevels, fillGaps } from './heatImage'

function grid(wind: (number | null)[], rain: number[] = wind.map(() => 0)): HeatmapResponse {
  const points = wind.map((_, i): [number, number] => [-100 + i * 0.25, 40])
  return {
    hours: 1,
    start_time: '2026-12-14T00:00:00Z',
    points,
    risk: wind.map(() => [0]),
    wind: wind.map((value) => [value]),
    rain: rain.map((value) => [value]),
    snow: wind.map(() => [0]),
    available_hours: [true],
  }
}

const levels = (data: HeatmapResponse, metric: 'wind' | 'rain') => [...cellLevels(data, 0.25, metric, 0).values()]

describe('cellLevels', () => {
  it('puts a wind value on a boundary in the higher level', () => {
    expect(levels(grid([24.9, 25, 35, 45, 55]), 'wind')).toEqual([0, 1, 2, 3, 4])
  })

  it('keeps 1.00 in/hr of rain Severe and treats more as No Travel', () => {
    expect(levels(grid([0, 0], [1.0, 1.001]), 'rain')).toEqual([3, 4])
  })

  it('marks missing forecasts instead of treating them as low', () => {
    expect(levels(grid([null]), 'wind')).toEqual([-1])
  })
})

describe('fillGaps', () => {
  it('estimates a hole from the cells on both sides', () => {
    const cells = new Map([
      ['0,0', 0],
      ['0,2', 2],
    ])
    expect(fillGaps(cells, [0, 0], [0, 2]).get('0,1')).toBe(1)
  })

  it('leaves cells with data on one side only empty', () => {
    const filled = fillGaps(new Map([['0,0', 3]]), [0, 0], [0, 2])
    expect(filled.has('0,1')).toBe(false)
  })

  it('never invents a value next to a missing forecast', () => {
    const cells = new Map([
      ['0,0', -1],
      ['0,2', 0],
    ])
    expect(fillGaps(cells, [0, 0], [0, 2]).get('0,1')).toBe(-1)
  })
})
