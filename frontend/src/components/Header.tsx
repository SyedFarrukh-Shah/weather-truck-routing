function TruckIcon() {
  return (
    <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M2 6h11v10H2zM13 9h4.5l3.5 3.5V16h-8" />
      <circle cx="6" cy="17.5" r="1.8" />
      <circle cx="17" cy="17.5" r="1.8" />
    </svg>
  )
}

export function Header() {
  return (
    <header className="app-header">
      <span className="app-logo">
        <TruckIcon />
      </span>
      <div className="app-title">
        <h1>Weather-Aware Truck Routing</h1>
        <p>The safest of three routes, for the weather you will drive into.</p>
      </div>
      <a className="docs-link" href="/api/docs" target="_blank" rel="noopener noreferrer">
        API docs ↗
      </a>
    </header>
  )
}
