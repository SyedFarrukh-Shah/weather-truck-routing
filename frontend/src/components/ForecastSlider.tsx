import { useEffect, useState } from 'react'
import type { HeatmapMetric } from '../api/types'
import type { HeatmapState } from '../hooks/useHeatmap'
import { METRIC_LABELS, formatDateTime } from '../lib/format'

interface Props {
  hour: number
  onChange: (hour: number) => void
  heatmap: HeatmapState
  metric: HeatmapMetric
  onMetricChange: (metric: HeatmapMetric) => void
  onRetry: () => void
}

const MAX_HOUR = 48
const PLAY_INTERVAL_MS = 500

export function ForecastSlider({ hour, onChange, heatmap, metric, onMetricChange, onRetry }: Props) {
  const [playRequested, setPlayRequested] = useState(false)
  const ready = heatmap.status === 'success'
  const playing = playRequested && ready

  useEffect(() => {
    if (!playing) return
    const id = setInterval(() => onChange(hour >= MAX_HOUR ? 0 : hour + 1), PLAY_INTERVAL_MS)
    return () => clearInterval(id)
  }, [playing, hour, onChange])

  let label = 'Loading weather heatmap…'
  let note = ''
  if (heatmap.status === 'error') {
    label = 'Heatmap unavailable'
    note = heatmap.message
  } else if (ready) {
    const when = new Date(new Date(heatmap.data.start_time).getTime() + hour * 3_600_000)
    label = `Departure + ${hour} h · ${formatDateTime(when)}`
    if (!heatmap.data.available_hours[hour]) note = 'Beyond the forecast window'
  }

  return (
    <div className="slider-panel">
      <div className="slider-top">
        <button type="button" className="play" disabled={!ready} onClick={() => setPlayRequested(!playing)} aria-label={playing ? 'Pause' : 'Play'}>
          {playing ? '❚❚' : '▶'}
        </button>
        <div className="slider-text">
          <span className="slider-label">{label}</span>
          {note && <span className="slider-note">{note}</span>}
        </div>
        {heatmap.status === 'error' && (
          <button type="button" className="text-button" onClick={onRetry}>
            Retry
          </button>
        )}
      </div>
      <div className="metric-switch" role="group" aria-label="Heatmap layer">
        {(Object.keys(METRIC_LABELS) as HeatmapMetric[]).map((key) => (
          <button key={key} type="button" aria-pressed={key === metric} onClick={() => onMetricChange(key)}>
            {METRIC_LABELS[key]}
          </button>
        ))}
        {metric === 'wind' && <span>Wind speed only; load rules apply in Risk.</span>}
      </div>
      <input
        type="range"
        min={0}
        max={MAX_HOUR}
        step={1}
        value={hour}
        disabled={!ready}
        onChange={(e) => onChange(Number(e.target.value))}
        aria-label="Forecast hour after departure"
      />
      <div className="slider-scale">
        <span>0 h</span>
        <span>12 h</span>
        <span>24 h</span>
        <span>36 h</span>
        <span>48 h</span>
      </div>
    </div>
  )
}
