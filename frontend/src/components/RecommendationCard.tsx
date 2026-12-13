import type { Route } from '../api/types'
import { formatDateTime, formatDuration, formatMiles } from '../lib/format'
import { RiskPill } from './RiskPill'

interface Props {
  route: Route
  travelAdvised: boolean
  selected: boolean
  onSelect: (id: string) => void
}

export function RecommendationCard({ route, travelAdvised, selected, onSelect }: Props) {
  return (
    <div className={`summary-card${travelAdvised ? '' : ' warning'}`}>
      <p className="eyebrow">{travelAdvised ? 'Recommended route' : 'Least exposed route'}</p>
      {!travelAdvised && (
        <div className="alert" role="alert">
          Travel not advised: every route crosses No Travel weather. Consider a later departure.
        </div>
      )}
      <div className="summary-title">
        <strong>{route.label}</strong>
        <RiskPill summary={route.summary} />
      </div>
      <dl className="facts">
        <div>
          <dt>Travel time</dt>
          <dd>{formatDuration(route.duration_s)}</dd>
        </div>
        <div>
          <dt>Distance</dt>
          <dd>{formatMiles(route.distance_miles)}</dd>
        </div>
        <div className="wide">
          <dt>Estimated arrival</dt>
          <dd>{formatDateTime(route.arrival_time)}</dd>
        </div>
      </dl>
      {route.summary.reasons.length > 0 && (
        <ul className="reasons">
          {route.summary.reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      )}
      {!selected && (
        <button type="button" className="text-button" onClick={() => onSelect(route.id)}>
          Show this route on the map
        </button>
      )}
    </div>
  )
}
