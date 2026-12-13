import type { HeatmapMetric, Level } from '../api/types'

export const LEVEL_COLORS: Record<Level, string> = {
  low: '#2e9e5b',
  moderate: '#e0b100',
  high: '#f08a24',
  severe: '#d6362b',
  no_travel: '#7a1fa2',
}

export const UNAVAILABLE_COLOR = '#9aa0a6'

export const LEVEL_LABELS: Record<Level, string> = {
  low: 'Low',
  moderate: 'Moderate',
  high: 'High',
  severe: 'Severe',
  no_travel: 'No Travel',
}

export const ROUTE_COLORS = ['#1d4ed8', '#0f766e', '#6b7280']

/** Formats an ISO timestamp in the browser's time zone, e.g. "Fri, Dec 11, 8:00 AM CST". */
export function formatDateTime(iso: string | Date): string {
  const date = typeof iso === 'string' ? new Date(iso) : iso
  return new Intl.DateTimeFormat(undefined, {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
    timeZoneName: 'short',
  }).format(date)
}

export function formatDuration(seconds: number): string {
  const minutes = Math.round(seconds / 60)
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  return h > 0 ? `${h} h ${m} min` : `${m} min`
}

export function formatMiles(miles: number): string {
  return `${miles.toLocaleString(undefined, { maximumFractionDigits: 1 })} mi`
}

/** "2026-12-11T08:00" from a datetime-local input -> ISO 8601 with the browser's UTC offset. */
export function toOffsetISO(localValue: string): string {
  const date = new Date(localValue)
  const offset = -date.getTimezoneOffset()
  const sign = offset >= 0 ? '+' : '-'
  const pad = (n: number) => String(Math.floor(Math.abs(n))).padStart(2, '0')
  return `${localValue}:00${sign}${pad(offset / 60)}:${pad(offset % 60)}`
}

/** Next full hour in local time, formatted for a datetime-local input. */
export function defaultDeparture(): string {
  const d = new Date()
  d.setMinutes(0, 0, 0)
  d.setHours(d.getHours() + 1)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:00`
}

/** Lower bounds of Moderate, High, Severe and No Travel for each heatmap layer. */
export const METRIC_STOPS: Record<HeatmapMetric, [number, number, number, number]> = {
  risk: [1, 2, 3, 4],
  wind: [25, 35, 45, 55],
  rain: [0.1, 0.25, 0.5, 1.001], // values have 3 decimals; No Travel is strictly above 1.00
  snow: [0.5, 1, 2, 3.001],
}

export const METRIC_LABELS: Record<HeatmapMetric, string> = {
  risk: 'Risk',
  wind: 'Wind',
  rain: 'Rain',
  snow: 'Snow',
}
