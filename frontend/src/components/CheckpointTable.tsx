import type { Route } from '../api/types'
import { LEVEL_COLORS, LEVEL_LABELS, UNAVAILABLE_COLOR, formatDateTime } from '../lib/format'

export function CheckpointTable({ route }: { route: Route }) {
  return (
    <details className="checkpoints">
      <summary>
        {route.label} checkpoints ({route.checkpoints.length})
      </summary>
      <table>
        <thead>
          <tr>
            <th>Mile</th>
            <th>ETA</th>
            <th>Wind / rain / snow</th>
            <th>Risk</th>
          </tr>
        </thead>
        <tbody>
          {route.checkpoints.map((cp) => (
            <tr key={cp.mile}>
              <td>{cp.mile}</td>
              <td>{formatDateTime(cp.eta)}</td>
              <td>
                {cp.weather ? `${cp.weather.wind_mph} mph / ${cp.weather.rain_in_hr} / ${cp.weather.snow_in_hr} in/hr` : '—'}
              </td>
              <td>
                <span className="dot" style={{ background: cp.level ? LEVEL_COLORS[cp.level] : UNAVAILABLE_COLOR }} />{' '}
                {cp.level ? LEVEL_LABELS[cp.level] : 'No forecast'}
                {cp.load_adjusted && ' (load)'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  )
}
