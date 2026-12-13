import { useState } from 'react'
import { LEVELS } from '../api/types'
import { LEVEL_COLORS, LEVEL_LABELS, UNAVAILABLE_COLOR } from '../lib/format'

export function Legend() {
  // Starts closed on phones, where it would cover much of the map.
  const [startOpen] = useState(() => window.matchMedia('(min-width: 861px)').matches)

  return (
    <details className="legend" open={startOpen}>
      <summary>Risk level</summary>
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
    </details>
  )
}
