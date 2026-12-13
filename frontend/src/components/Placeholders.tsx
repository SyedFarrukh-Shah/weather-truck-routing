const STEPS = [
  { title: 'Enter your trip', text: 'Origin, destination, departure time and cargo weight.' },
  { title: 'Compare routes', text: 'Each one is checked against the forecast for when you will be there.' },
  { title: 'Watch the weather move', text: 'Play the 48 hour heatmap over the route corridor.' },
]

/** Shown before the first trip. */
export function Intro() {
  return (
    <section className="card" aria-label="How it works">
      <ol className="steps">
        {STEPS.map((step, index) => (
          <li key={step.title}>
            <span className="step-number">{index + 1}</span>
            <span>
              <strong>{step.title}</strong>
              {step.text}
            </span>
          </li>
        ))}
      </ol>
    </section>
  )
}

/** Stands in for the route cards while a trip is being planned. */
export function LoadingRoutes() {
  return (
    <div className="skeletons" role="status">
      <p className="hint">Finding routes and checking the forecast… long trips can take up to a minute.</p>
      {[0, 1, 2].map((key) => (
        <div key={key} className="card skeleton" aria-hidden="true">
          <span />
          <span />
          <span />
        </div>
      ))}
    </div>
  )
}
