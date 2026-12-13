import { useCallback, useEffect, useRef, useState } from 'react'
import type { HeatmapMetric, PlanResponse } from './api/types'
import { CheckpointTable } from './components/CheckpointTable'
import { ForecastSlider } from './components/ForecastSlider'
import { Header } from './components/Header'
import { MapView } from './components/MapView'
import { Intro, LoadingRoutes } from './components/Placeholders'
import { RecommendationCard } from './components/RecommendationCard'
import { RouteList } from './components/RouteList'
import { TripForm } from './components/TripForm'
import { useHeatmap } from './hooks/useHeatmap'
import { usePlan } from './hooks/usePlan'

export default function App() {
  const { state, run, retry } = usePlan()
  const plan = state.status === 'success' ? state.data : null
  const loadLbs = state.status === 'success' ? state.request.load_lbs : null

  // Selection and slider hour are stored with the plan they belong to, so a new plan starts fresh:
  // no selection means "follow the recommendation".
  const [selection, setSelection] = useState<{ plan: PlanResponse; id: string } | null>(null)
  const [slider, setSlider] = useState<{ plan: PlanResponse; hour: number } | null>(null)
  const hour = slider && slider.plan === plan ? slider.hour : 0
  const selectedId = (selection && selection.plan === plan ? selection.id : plan?.recommended_route_id) ?? ''

  const selectRoute = useCallback((id: string) => plan && setSelection({ plan, id }), [plan])
  const changeHour = useCallback((next: number) => plan && setSlider({ plan, hour: next }), [plan])

  const [metric, setMetric] = useState<HeatmapMetric>('risk')
  const { state: heatmap, retry: retryHeatmap } = useHeatmap(plan?.corridor ?? null, loadLbs)
  const selectedRoute = plan?.routes.find((r) => r.id === selectedId)
  const recommendedRoute = plan?.routes.find((r) => r.id === plan.recommended_route_id)

  // The results sit below the form, so bring them into view when a new plan arrives.
  const results = useRef<HTMLElement>(null)
  useEffect(() => {
    if (plan) results.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [plan])

  return (
    <div className="app">
      <aside className="sidebar">
        <Header />
        <div className="sidebar-body">
          <TripForm loading={state.status === 'loading'} onSubmit={run} />

          {state.status === 'error' && (
            <div className="alert" role="alert">
              {state.message}{' '}
              <button type="button" className="text-button" onClick={retry}>
                Try again
              </button>
            </div>
          )}
          {state.status === 'loading' && <LoadingRoutes />}
          {state.status === 'idle' && <Intro />}

          {plan && (
            <section ref={results} className="results" aria-label="Route options">
              <h2>
                {plan.origin.name} → {plan.destination.name}
              </h2>
              {recommendedRoute && (
                <RecommendationCard
                  route={recommendedRoute}
                  travelAdvised={plan.travel_advised}
                  selected={recommendedRoute.id === selectedId}
                  onSelect={selectRoute}
                />
              )}
              {plan.routes.length < 3 && (
                <p className="hint">Only {plan.routes.length} distinct truck route(s) could be found for this trip.</p>
              )}
              <RouteList
                travelAdvised={plan.travel_advised}
                routes={plan.routes}
                recommendedId={plan.recommended_route_id}
                selectedId={selectedId}
                onSelect={selectRoute}
              />
              {selectedRoute && (
                <div className="card">
                  <CheckpointTable route={selectedRoute} />
                </div>
              )}
              {plan.routes.some((r) => r.summary.unavailable_miles > 0) && (
                <p className="hint">Grey stretches are beyond the forecast and are not counted as safe.</p>
              )}
            </section>
          )}
        </div>
      </aside>

      <main className="map-area">
        <MapView plan={plan} selectedRouteId={selectedId} onSelectRoute={selectRoute} heatmap={heatmap} hour={hour} metric={metric} />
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
