import { useCallback, useEffect, useState } from 'react'
import type { HeatmapMetric } from './api/types'
import { CheckpointTable } from './components/CheckpointTable'
import { ForecastSlider } from './components/ForecastSlider'
import { MapView } from './components/MapView'
import { RouteList } from './components/RouteList'
import { TripForm } from './components/TripForm'
import { useHeatmap } from './hooks/useHeatmap'
import { usePlan } from './hooks/usePlan'

export default function App() {
  const { state, run, retry } = usePlan()
  const plan = state.status === 'success' ? state.data : null
  const loadLbs = state.status === 'success' ? state.request.load_lbs : null

  // `null` means "follow the recommendation"; clicking a route card or the map overrides it.
  const [override, setOverride] = useState<string | null>(null)
  const [hour, setHour] = useState(0)
  const [metric, setMetric] = useState<HeatmapMetric>('risk')
  const { state: heatmap, retry: retryHeatmap } = useHeatmap(plan?.corridor ?? null, loadLbs)

  useEffect(() => {
    setOverride(null)
    setHour(0)
  }, [plan])

  const selectedId = override ?? plan?.recommended_route_id ?? ''
  const changeHour = useCallback((h: number) => setHour(h), [])
  const selectedRoute = plan?.routes.find((r) => r.id === selectedId)

  return (
    <div className="app">
      <aside className="sidebar">
        <header>
          <h1>Weather-Aware Truck Routing</h1>
          <p>Pick the safest of three routes for your load, using the forecast at the time you reach each stretch.</p>
        </header>
        <TripForm loading={state.status === 'loading'} onSubmit={run} />

        {state.status === 'error' && (
          <div className="alert" role="alert">
            {state.message}{' '}
            <button type="button" className="text-button" onClick={retry}>
              Try again
            </button>
          </div>
        )}
        {state.status === 'loading' && <p className="hint">Finding routes and checking the forecast… this can take up to a minute for long trips.</p>}
        {state.status === 'idle' && <p className="hint">Enter a trip to compare three truck routes by weather risk and travel time.</p>}

        {plan && (
          <section aria-label="Route options">
            <h2>
              {plan.origin.name} → {plan.destination.name}
            </h2>
            {!plan.travel_advised && (
              <div className="alert" role="alert">
                Travel not advised: every route crosses No Travel weather. Consider a later departure.
              </div>
            )}
            {plan.routes.length < 3 && (
              <p className="hint">Only {plan.routes.length} distinct truck route(s) could be found for this trip.</p>
            )}
            <RouteList
              travelAdvised={plan.travel_advised}
              routes={plan.routes}
              recommendedId={plan.recommended_route_id}
              selectedId={selectedId}
              onSelect={setOverride}
            />
            {selectedRoute && <CheckpointTable route={selectedRoute} />}
            {plan.routes.some((r) => r.summary.unavailable_miles > 0) && (
              <p className="hint">Grey stretches are beyond the forecast and are not counted as safe.</p>
            )}
          </section>
        )}
      </aside>

      <main className="map-area">
        <MapView plan={plan} selectedRouteId={selectedId} onSelectRoute={setOverride} heatmap={heatmap} hour={hour} metric={metric} />
        {plan && (
          <ForecastSlider
            hour={hour}
            onChange={changeHour}
            heatmap={heatmap}
            metric={metric}
            onMetricChange={setMetric}
            onRetry={retryHeatmap}
          />
        )}
      </main>
    </div>
  )
}
