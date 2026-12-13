import { setWorkerUrl } from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'
import { useEffect, useMemo, useRef, useState } from 'react'
import MapGL, { Layer, Marker, NavigationControl, Popup, Source } from 'react-map-gl/maplibre'
import type { MapLayerMouseEvent, MapRef } from 'react-map-gl/maplibre'
import 'maplibre-gl/dist/maplibre-gl.css'
import type { HeatmapMetric, PlanResponse } from '../api/types'
import type { HeatmapState } from '../hooks/useHeatmap'
import { LEVEL_COLORS, LEVEL_LABELS, UNAVAILABLE_COLOR, formatDateTime } from '../lib/format'
import { checkpointsGeoJSON, planBounds, routesGeoJSON } from '../lib/geo'
import { heatFrame } from '../lib/heatImage'
import { Legend } from './Legend'

// MapLibre 6 runs tile processing in a separate worker file that the bundler
// cannot discover on its own. `?worker&url` makes Vite bundle it (dev and build).
setWorkerUrl(workerUrl)

const DEFAULT_STYLE = 'https://tiles.openfreemap.org/styles/positron'
const MAP_STYLE: string = import.meta.env.VITE_MAP_STYLE ?? DEFAULT_STYLE

interface Props {
  plan: PlanResponse | null
  selectedRouteId: string
  onSelectRoute: (id: string) => void
  heatmap: HeatmapState
  hour: number
  metric: HeatmapMetric
}

interface PopupTarget {
  plan: PlanResponse
  routeId: string
  index: number
}

// MapLibre style expressions are loosely typed arrays; `as never` skips the strict spec typing.
const levelColorMatch = [
  'match',
  ['get', 'level'],
  ...Object.entries(LEVEL_COLORS).flat(),
  UNAVAILABLE_COLOR,
]

export function MapView({ plan, selectedRouteId, onSelectRoute, heatmap, hour, metric }: Props) {
  const mapRef = useRef<MapRef>(null)
  const [ready, setReady] = useState(false)
  const [popup, setPopup] = useState<PopupTarget | null>(null)
  const [cursor, setCursor] = useState('')

  const routes = useMemo(() => (plan ? routesGeoJSON(plan.routes) : null), [plan])
  const checkpoints = useMemo(() => (plan ? checkpointsGeoJSON(plan.routes) : null), [plan])
  const cellDeg = plan?.corridor.cell_deg
  const heat = heatmap.status === 'success' && cellDeg ? heatFrame(heatmap.data, cellDeg, metric, hour) : null

  useEffect(() => {
    if (!plan || !ready) return
    mapRef.current?.fitBounds(planBounds(plan), {
      padding: { top: 50, bottom: 190, left: 50, right: 50 }, // bottom clears the slider panel
      duration: 800,
    })
  }, [plan, ready])

  const handleClick = (event: MapLayerMouseEvent) => {
    const feature = event.features?.[0]
    if (!feature) {
      setPopup(null)
      return
    }
    const props = feature.properties as Record<string, string | number>
    if (feature.layer.id === 'checkpoints') {
      if (plan) setPopup({ plan, routeId: String(props.route), index: Number(props.index) })
      onSelectRoute(String(props.route))
    } else if (feature.layer.id === 'routes') {
      onSelectRoute(String(props.id))
    }
  }

  // A popup opened on an earlier plan is simply not shown.
  const openPopup = popup && popup.plan === plan ? popup : null
  const popupRoute = openPopup && plan?.routes.find((r) => r.id === openPopup.routeId)
  const popupCheckpoint = popupRoute && openPopup ? popupRoute.checkpoints[openPopup.index] : null

  return (
    <div className="map-wrap">
      <MapGL
        ref={mapRef}
        mapStyle={MAP_STYLE}
        initialViewState={{ longitude: -96, latitude: 38.5, zoom: 3.4 }}
        interactiveLayerIds={['routes', 'checkpoints']}
        cursor={cursor}
        onLoad={() => setReady(true)}
        onClick={handleClick}
        onMouseMove={(e) => setCursor(e.features?.length ? 'pointer' : '')}
        dragRotate={false}
      >
        <NavigationControl showCompass={false} position="top-right" />

        {heat && routes && (
          // The slider only swaps this image: no new request and no new data.
          <Source id="heat" type="image" url={heat.url} coordinates={heat.coordinates}>
            <Layer
              id="heat"
              type="raster"
              beforeId="routes-casing" // keep routes and checkpoints on top of the weather
              paint={{ 'raster-opacity': 0.45, 'raster-fade-duration': 0, 'raster-resampling': 'linear' }}
            />
          </Source>
        )}

        {routes && (
          <Source id="routes" type="geojson" data={routes as never}>
            <Layer
              id="routes-casing"
              type="line"
              layout={{ 'line-cap': 'round', 'line-join': 'round' }}
              paint={{ 'line-color': '#ffffff', 'line-width': ['case', ['==', ['get', 'id'], selectedRouteId], 9, 6] } as never}
            />
            <Layer
              id="routes"
              type="line"
              layout={{ 'line-cap': 'round', 'line-join': 'round' }}
              paint={
                {
                  'line-color': ['get', 'color'],
                  'line-width': ['case', ['==', ['get', 'id'], selectedRouteId], 6, 3.5],
                  'line-opacity': ['case', ['==', ['get', 'id'], selectedRouteId], 1, 0.65],
                } as never
              }
            />
          </Source>
        )}

        {checkpoints && (
          <Source id="checkpoints" type="geojson" data={checkpoints as never}>
            <Layer
              id="checkpoints"
              type="circle"
              paint={
                {
                  'circle-color': levelColorMatch,
                  'circle-radius': ['case', ['==', ['get', 'route'], selectedRouteId], 6, 3],
                  'circle-opacity': ['case', ['==', ['get', 'route'], selectedRouteId], 1, 0.55],
                  'circle-stroke-color': '#ffffff',
                  'circle-stroke-width': ['case', ['==', ['get', 'route'], selectedRouteId], 1.5, 0.5],
                } as never
              }
            />
          </Source>
        )}

        {plan && (
          <>
            <Marker longitude={plan.origin.lon} latitude={plan.origin.lat} anchor="center">
              <div className="pin pin-start" title={plan.origin.name}>A</div>
            </Marker>
            <Marker longitude={plan.destination.lon} latitude={plan.destination.lat} anchor="center">
              <div className="pin pin-end" title={plan.destination.name}>B</div>
            </Marker>
          </>
        )}

        {popupRoute && popupCheckpoint && (
          <Popup
            longitude={popupCheckpoint.lon}
            latitude={popupCheckpoint.lat}
            closeOnClick={false}
            onClose={() => setPopup(null)}
            maxWidth="280px"
          >
            <div className="popup">
              <strong>
                {popupRoute.label} · mile {popupCheckpoint.mile}
              </strong>
              <div>ETA {formatDateTime(popupCheckpoint.eta)}</div>
              {popupCheckpoint.forecast_available && popupCheckpoint.weather && popupCheckpoint.levels && popupCheckpoint.level ? (
                <>
                  <div className="popup-level" style={{ color: LEVEL_COLORS[popupCheckpoint.level] }}>
                    {LEVEL_LABELS[popupCheckpoint.level]}
                  </div>
                  <table>
                    <tbody>
                      <tr>
                        <td>Wind</td>
                        <td>
                          {popupCheckpoint.weather.wind_mph} mph (gusts {popupCheckpoint.weather.gust_mph})
                        </td>
                        <td>{LEVEL_LABELS[popupCheckpoint.levels.wind]}</td>
                      </tr>
                      <tr>
                        <td>Rain</td>
                        <td>{popupCheckpoint.weather.rain_in_hr} in/hr</td>
                        <td>{LEVEL_LABELS[popupCheckpoint.levels.rain]}</td>
                      </tr>
                      <tr>
                        <td>Snow</td>
                        <td>{popupCheckpoint.weather.snow_in_hr} in/hr</td>
                        <td>{LEVEL_LABELS[popupCheckpoint.levels.snow]}</td>
                      </tr>
                    </tbody>
                  </table>
                  {popupCheckpoint.load_adjusted && <div className="popup-note">Wind level raised for your load weight.</div>}
                </>
              ) : (
                <div className="popup-note">No forecast available for this time.</div>
              )}
            </div>
          </Popup>
        )}
      </MapGL>
      <Legend />
    </div>
  )
}
