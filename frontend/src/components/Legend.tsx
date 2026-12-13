import { LEVELS } from '../api/types'
import { LEVEL_COLORS, LEVEL_LABELS, UNAVAILABLE_COLOR } from '../lib/format'

export function Legend() {
  return (
    <div className="legend" aria-label="Legend">
      <strong>Risk level</strong>
      <ul>
        {LEVELS.map((level) => (
          <li key={level}>
            <span className="dot" style={{ background: LEVEL_COLORS[level] }} />
            {LEVEL_LABELS[level]}
          </li>
        ))}
        <li>
          <span className="dot" style={{ background: UNAVAILABLE_COLOR }} />
          No forecast
        </li>
      </ul>
    </div>
  )
}
