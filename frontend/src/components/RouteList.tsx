import type { CSSProperties } from 'react'
import { LEVELS } from '../api/types'
import type { Route } from '../api/types'
import { LEVEL_COLORS, LEVEL_LABELS, ROUTE_COLORS, UNAVAILABLE_COLOR, formatDateTime, formatDuration, formatMiles } from '../lib/format'
import { RiskPill } from './RiskPill'

interface Props {
  routes: Route[]
  recommendedId: string
  selectedId: string
  travelAdvised: boolean
  onSelect: (id: string) => void
}

function RiskBar({ route }: { route: Route }) {
  const total = route.distance_miles || 1
  const { miles_by_level: byLevel, unavailable_miles: unavailable } = route.summary
  return (
    <div className="risk-bar" role="img" aria-label="Miles by risk level">
      {LEVELS.map((level) =>
        byLevel[level] > 0 ? (
          <span
            key={level}
            style={{ width: `${(byLevel[level] / total) * 100}%`, background: LEVEL_COLORS[level] }}
            title={`${LEVEL_LABELS[level]}: ${byLevel[level]} mi`}
          />
        ) : null,
      )}
      {unavailable > 0 && (
        <span
          style={{ width: `${(unavailable / total) * 100}%`, background: UNAVAILABLE_COLOR }}
          title={`No forecast: ${unavailable} mi`}
        />
      )}
    </div>
  )
}

export function RouteList({ routes, recommendedId, selectedId, travelAdvised, onSelect }: Props) {
  return (
    <ul className="route-list">
      {routes.map((route, index) => {
        const recommended = route.id === recommendedId
        const byLevel = route.summary.miles_by_level
        return (
          <li key={route.id}>
            <button
              type="button"
              className={`route-card${route.id === selectedId ? ' selected' : ''}`}
              style={{ '--route-color': ROUTE_COLORS[index % ROUTE_COLORS.length] } as CSSProperties}
              onClick={() => onSelect(route.id)}
              aria-pressed={route.id === selectedId}
            >
              <div className="route-head">
                <strong>{route.label}</strong>
                {recommended && travelAdvised && <span className="badge good">Recommended</span>}
                {recommended && !travelAdvised && <span className="badge warn">Least exposed</span>}
                {!recommended && route.summary.not_recommended && <span className="badge bad">Not recommended</span>}
                {route.synthesized && <span className="badge muted" title="Built through an offset waypoint because the routing API returned fewer than 3 routes">Constructed</span>}
              </div>
              <div className="route-figures">
                <strong>{formatDuration(route.duration_s)}</strong>
                <span className="route-meta">{formatMiles(route.distance_miles)}</span>
                <RiskPill summary={route.summary} />
              </div>
              <div className="route-meta">Arrive {formatDateTime(route.arrival_time)}</div>
              <RiskBar route={route} />
              <div className="route-stats">
                {byLevel.no_travel > 0 && <span>No Travel {byLevel.no_travel} mi</span>}
                <span>Severe {byLevel.severe} mi</span>
                <span>High {byLevel.high} mi</span>
                <span>Avg risk {route.summary.avg_risk.toFixed(2)} / 4</span>
                {route.summary.unavailable_miles > 0 && <span>No forecast {route.summary.unavailable_miles} mi</span>}
              </div>
              {/* The recommended route's reasons are in the summary card above the list. */}
              {!recommended && route.summary.reasons.length > 0 && (
                <ul className="reasons">
                  {route.summary.reasons.map((reason) => (
                    <li key={reason}>{reason}</li>
                  ))}
                </ul>
              )}
            </button>
          </li>
        )
      })}
    </ul>
  )
}
