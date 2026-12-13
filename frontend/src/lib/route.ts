import { LEVELS } from '../api/types'
import type { Level, RouteSummary } from '../api/types'

/** The most serious level the route crosses, or null when none of it has a forecast. */
export function worstLevel(summary: RouteSummary): Level | null {
  return [...LEVELS].reverse().find((level) => summary.miles_by_level[level] > 0) ?? null
}

/** How the cargo weight changes the wind rules. Mirrors the load rules in backend/trips/domain/risk.py. */
export function loadNote(loadLbs: number): string {
  if (!(loadLbs > 0)) return ''
  if (loadLbs > 40_000) return 'At this weight, wind from 35 mph counts as Severe and from 45 mph as No Travel.'
  if (loadLbs > 30_000) return 'At this weight, wind from 45 mph counts as No Travel.'
  return 'At this weight, only wind from 55 mph counts as No Travel, as for any load.'
}
