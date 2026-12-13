import { useState } from 'react'
import type { Place, PlanRequest } from '../api/types'
import { defaultDeparture, toOffsetISO } from '../lib/format'
import { loadNote } from '../lib/route'
import { PlaceInput } from './PlaceInput'

interface Props {
  loading: boolean
  onSubmit: (request: PlanRequest) => void
}

interface PlaceField {
  text: string
  place: Place | null
}

const EXAMPLE_ORIGIN: Place = { name: 'Denver, CO', lat: 39.7392, lon: -104.9903 }
const EXAMPLE_DESTINATION: Place = { name: 'Salt Lake City, UT', lat: 40.7608, lon: -111.891 }

export function TripForm({ loading, onSubmit }: Props) {
  const [origin, setOrigin] = useState<PlaceField>({ text: '', place: null })
  const [destination, setDestination] = useState<PlaceField>({ text: '', place: null })
  const [departure, setDeparture] = useState(defaultDeparture)
  const [load, setLoad] = useState('40000')
  const [interval, setInterval] = useState<PlanRequest['interval_miles']>(25)
  const note = loadNote(Number(load))

  return (
    <form
      className="trip-form card"
      onSubmit={(e) => {
        e.preventDefault()
        onSubmit({
          origin: origin.place ?? origin.text.trim(),
          destination: destination.place ?? destination.text.trim(),
          departure_time: toOffsetISO(departure),
          load_lbs: Number(load),
          interval_miles: interval,
        })
      }}
    >
      <div className="form-head">
        <h2>Plan a trip</h2>
        <button
          type="button"
          className="chip"
          onClick={() => {
            setOrigin({ text: EXAMPLE_ORIGIN.name, place: EXAMPLE_ORIGIN })
            setDestination({ text: EXAMPLE_DESTINATION.name, place: EXAMPLE_DESTINATION })
            setLoad('42000')
            setInterval(25)
          }}
        >
          Try an example
        </button>
      </div>
      <div className="places">
        <PlaceInput label="Origin" text={origin.text} onChange={(text, place) => setOrigin({ text, place })} />
        <PlaceInput
          label="Destination"
          text={destination.text}
          onChange={(text, place) => setDestination({ text, place })}
        />
        <button
          type="button"
          className="swap"
          aria-label="Swap origin and destination"
          title="Swap origin and destination"
          onClick={() => {
            setOrigin(destination)
            setDestination(origin)
          }}
        >
          ⇅
        </button>
      </div>
      <label className="field">
        <span>Departure (your local time)</span>
        <input type="datetime-local" value={departure} required onChange={(e) => setDeparture(e.target.value)} />
      </label>
      <div className="row">
        <label className="field">
          <span>Cargo weight (lb)</span>
          <input
            type="number"
            min={1}
            max={80000}
            step={100}
            value={load}
            required
            onChange={(e) => setLoad(e.target.value)}
          />
        </label>
        <label className="field">
          <span>Weather check every</span>
          <select
            value={interval}
            onChange={(e) => setInterval(Number(e.target.value) as PlanRequest['interval_miles'])}
          >
            <option value={10}>10 miles</option>
            <option value={25}>25 miles</option>
            <option value={50}>50 miles</option>
          </select>
        </label>
      </div>
      {note && <p className="load-note">{note}</p>}
      <p className="hint">Routes also allow for an empty truck and trailer on top of the cargo.</p>
      <button type="submit" className="primary" disabled={loading}>
        {loading ? 'Planning…' : 'Find safest route'}
      </button>
    </form>
  )
}
