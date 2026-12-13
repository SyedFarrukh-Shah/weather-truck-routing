import { describe, expect, it } from 'vitest'
import { METRIC_STOPS, defaultDeparture, formatDuration, formatMiles, toOffsetISO } from './format'

describe('formatDuration', () => {
  it('shows hours and minutes', () => {
    expect(formatDuration(27_300)).toBe('7 h 35 min')
  })

  it('omits hours below one hour and rounds to the minute', () => {
    expect(formatDuration(89)).toBe('1 min')
  })
})

describe('formatMiles', () => {
  it('keeps at most one decimal', () => {
    expect(formatMiles(525.55)).toMatch(/^525[.,][56] mi$/)
  })
})

describe('toOffsetISO', () => {
  it('adds the local UTC offset without moving the instant', () => {
    const iso = toOffsetISO('2026-12-14T08:00')
    expect(iso).toMatch(/^2026-12-14T08:00:00[+-]\d{2}:\d{2}$/)
    expect(new Date(iso).getTime()).toBe(new Date('2026-12-14T08:00').getTime())
  })
})

describe('defaultDeparture', () => {
  it('is the next full hour, within the hour from now', () => {
    const value = defaultDeparture()
    expect(value).toMatch(/:00$/)
    const ahead = new Date(value).getTime() - Date.now()
    expect(ahead).toBeGreaterThan(0)
    expect(ahead).toBeLessThanOrEqual(3_600_000)
  })
})

describe('METRIC_STOPS', () => {
  it('matches the thresholds of the risk rules', () => {
    expect(METRIC_STOPS.wind).toEqual([25, 35, 45, 55])
    expect(METRIC_STOPS.rain.slice(0, 3)).toEqual([0.1, 0.25, 0.5])
    expect(METRIC_STOPS.snow.slice(0, 3)).toEqual([0.5, 1, 2])
  })
})
