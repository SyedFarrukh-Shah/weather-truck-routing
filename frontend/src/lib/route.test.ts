import { describe, expect, it } from 'vitest'
import type { RouteSummary } from '../api/types'
import { loadNote, worstLevel } from './route'

const summary = (miles: Partial<RouteSummary['miles_by_level']>): RouteSummary => ({
  miles_by_level: { low: 0, moderate: 0, high: 0, severe: 0, no_travel: 0, ...miles },
  avg_risk: 0,
  unavailable_miles: 0,
  rank: 1,
  not_recommended: false,
  reasons: [],
})

describe('worstLevel', () => {
  it('returns the most serious level with any miles', () => {
    expect(worstLevel(summary({ low: 400, severe: 0.1, moderate: 20 }))).toBe('severe')
  })

  it('returns null when no miles have a forecast', () => {
    expect(worstLevel(summary({}))).toBeNull()
  })
})

describe('loadNote', () => {
  it('changes only above each weight limit', () => {
    expect(loadNote(30_000)).toContain('55 mph')
    expect(loadNote(30_001)).toContain('45 mph')
    expect(loadNote(40_000)).not.toContain('Severe')
    expect(loadNote(40_001)).toContain('Severe')
  })

  it('is empty without a weight', () => {
    expect(loadNote(0)).toBe('')
  })
})
