import type { RouteSummary } from '../api/types'
import { LEVEL_COLORS, LEVEL_LABELS, UNAVAILABLE_COLOR } from '../lib/format'
import { worstLevel } from '../lib/route'

/** The worst weather on a route, and whether part of it is unknown. */
export function RiskPill({ summary }: { summary: RouteSummary }) {
  const worst = worstLevel(summary)
  return (
    <span className="risk-pill">
      <span className="dot" style={{ background: worst ? LEVEL_COLORS[worst] : UNAVAILABLE_COLOR }} />
      {worst ? `Worst: ${LEVEL_LABELS[worst]}` : 'No forecast'}
      {worst && summary.unavailable_miles > 0 && ', partly unknown'}
    </span>
  )
}
