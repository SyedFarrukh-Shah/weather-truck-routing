/**
 * Draws one forecast hour of the corridor grid as a smooth image.
 *
 * Colours blend between neighbouring cell centres (bilinear), so each cell keeps
 * exactly its own value at its centre: a lone severe cell is not averaged away,
 * and overlapping points can never add up into a risk that no cell has.
 */
import type { HeatmapMetric, HeatmapResponse } from '../api/types'
import { LEVEL_COLORS, METRIC_STOPS, UNAVAILABLE_COLOR } from './format'

const PX_PER_CELL = 12
const MAX_GAP_CELLS = 2 // holes this far from data on both sides are estimated
const UNAVAILABLE = -1

export interface HeatImage {
  url: string
  /** Corners in the order MapLibre expects: NW, NE, SE, SW. */
  coordinates: [[number, number], [number, number], [number, number], [number, number]]
}

type Rgb = [number, number, number]

const toRgb = (hex: string): Rgb => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as Rgb

const LEVEL_RGB: Rgb[] = [
  LEVEL_COLORS.low,
  LEVEL_COLORS.moderate,
  LEVEL_COLORS.high,
  LEVEL_COLORS.severe,
  LEVEL_COLORS.no_travel,
].map(toRgb)

const UNAVAILABLE_RGB = toRgb(UNAVAILABLE_COLOR)

const key = (row: number, col: number) => `${row},${col}`

const mercatorY = (lat: number) => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360))
const latFromMercatorY = (y: number) => (360 / Math.PI) * Math.atan(Math.exp(y)) - 90

const smoothstep = (t: number) => t * t * (3 - 2 * t)

/** Risk level 0-4 of every cell for one hour and metric. */
export function cellLevels(data: HeatmapResponse, cellDeg: number, metric: HeatmapMetric, hour: number) {
  const stops = METRIC_STOPS[metric]
  const cells = new Map<string, number>()
  data.points.forEach(([lon, lat], i) => {
    const value = data[metric][i][hour]
    const level = value === null ? UNAVAILABLE : stops.filter((stop) => value >= stop).length
    cells.set(key(Math.round(lat / cellDeg), Math.round(lon / cellDeg)), level)
  })
  return cells
}

/** Estimate small holes between routes from the cells on opposite sides of them. */
export function fillGaps(cells: Map<string, number>, rows: number[], cols: number[]): Map<string, number> {
  const filled = new Map(cells)
  const find = (row: number, col: number, dr: number, dc: number) => {
    for (let step = 1; step <= MAX_GAP_CELLS; step++) {
      const level = cells.get(key(row + dr * step, col + dc * step))
      if (level !== undefined) return level
    }
    return undefined
  }
  for (let row = rows[0]; row <= rows[1]; row++) {
    for (let col = cols[0]; col <= cols[1]; col++) {
      if (cells.has(key(row, col))) continue
      for (const [dr, dc] of [
        [1, 0],
        [0, 1],
      ]) {
        const a = find(row, col, dr, dc)
        const b = find(row, col, -dr, -dc)
        if (a === undefined || b === undefined) continue
        filled.set(key(row, col), a === UNAVAILABLE || b === UNAVAILABLE ? UNAVAILABLE : (a + b) / 2)
        break
      }
    }
  }
  return filled
}

function levelColor(level: number): Rgb {
  const low = Math.floor(level)
  const high = Math.min(low + 1, LEVEL_RGB.length - 1)
  const t = level - low
  return [0, 1, 2].map((c) => LEVEL_RGB[low][c] + (LEVEL_RGB[high][c] - LEVEL_RGB[low][c]) * t) as Rgb
}

export function renderHeatImage(
  data: HeatmapResponse,
  cellDeg: number,
  metric: HeatmapMetric,
  hour: number,
): HeatImage | null {
  if (!data.points.length) return null
  const rowIndexes = data.points.map(([, lat]) => Math.round(lat / cellDeg))
  const colIndexes = data.points.map(([lon]) => Math.round(lon / cellDeg))
  const rows = [Math.min(...rowIndexes), Math.max(...rowIndexes)]
  const cols = [Math.min(...colIndexes), Math.max(...colIndexes)]
  const cells = fillGaps(cellLevels(data, cellDeg, metric, hour), rows, cols)

  // One cell of margin on every side lets the edges fade out.
  const west = (cols[0] - 1) * cellDeg
  const east = (cols[1] + 1) * cellDeg
  const south = (rows[0] - 1) * cellDeg
  const north = (rows[1] + 1) * cellDeg

  // Pixel rows are spaced evenly in Web Mercator so the image lines up with the basemap.
  const top = mercatorY(north)
  const bottom = mercatorY(south)
  const width = (cols[1] - cols[0] + 2) * PX_PER_CELL
  const height = Math.max(1, Math.round((width * (top - bottom)) / (((east - west) * Math.PI) / 180)))

  const canvas = document.createElement('canvas')
  canvas.width = width
  canvas.height = height
  const context = canvas.getContext('2d')
  if (!context) return null
  const image = context.createImageData(width, height)

  for (let y = 0; y < height; y++) {
    const gy = latFromMercatorY(top - ((y + 0.5) / height) * (top - bottom)) / cellDeg
    const row = Math.floor(gy)
    const ty = smoothstep(gy - row)
    for (let x = 0; x < width; x++) {
      const gx = (west + ((x + 0.5) / width) * (east - west)) / cellDeg
      const col = Math.floor(gx)
      const tx = smoothstep(gx - col)

      let levelSum = 0
      let weight = 0
      let missingWeight = 0
      for (let dr = 0; dr <= 1; dr++) {
        for (let dc = 0; dc <= 1; dc++) {
          const level = cells.get(key(row + dr, col + dc))
          if (level === undefined) continue
          const w = (dr ? ty : 1 - ty) * (dc ? tx : 1 - tx)
          if (level === UNAVAILABLE) missingWeight += w
          else {
            levelSum += level * w
            weight += w
          }
        }
      }

      const coverage = weight + missingWeight
      if (coverage <= 0) continue
      const [r, g, b] = missingWeight > weight ? UNAVAILABLE_RGB : levelColor(levelSum / weight)
      const offset = (y * width + x) * 4
      image.data[offset] = r
      image.data[offset + 1] = g
      image.data[offset + 2] = b
      image.data[offset + 3] = 255 * Math.min(1, coverage * 1.6)
    }
  }

  context.putImageData(image, 0, 0)
  return {
    url: canvas.toDataURL(),
    coordinates: [
      [west, north],
      [east, north],
      [east, south],
      [west, south],
    ],
  }
}

const frameCache = new WeakMap<HeatmapResponse, Map<string, HeatImage | null>>()

/** Frames are drawn on first use and kept, so replaying the 48 hours is instant. */
export function heatFrame(data: HeatmapResponse, cellDeg: number, metric: HeatmapMetric, hour: number): HeatImage | null {
  let frames = frameCache.get(data)
  if (!frames) {
    frames = new Map()
    frameCache.set(data, frames)
  }
  const frameKey = `${metric}:${hour}`
  let frame = frames.get(frameKey)
  if (frame === undefined) {
    frame = renderHeatImage(data, cellDeg, metric, hour)
    frames.set(frameKey, frame)
  }
  return frame
}
