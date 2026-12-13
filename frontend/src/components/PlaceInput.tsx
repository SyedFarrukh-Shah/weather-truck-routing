import { useEffect, useId, useState } from 'react'
import { searchPlaces } from '../api/client'
import type { Place } from '../api/types'
import { useDebouncedValue } from '../hooks/useDebouncedValue'

interface Props {
  label: string
  text: string
  onChange: (text: string, place: Place | null) => void
}

/** Text input with autocomplete. Picking a suggestion sends exact coordinates, so no re-geocoding. */
export function PlaceInput({ label, text, onChange }: Props) {
  const listId = useId()
  const [found, setFound] = useState<Place[]>([])
  const [open, setOpen] = useState(false)
  const debounced = useDebouncedValue(text, 300)

  const query = debounced.trim()
  const searching = open && query.length >= 3
  const suggestions = searching ? found : []

  useEffect(() => {
    if (!searching) return
    const ctrl = new AbortController()
    searchPlaces(query, ctrl.signal)
      .then(setFound)
      .catch(() => {
        if (!ctrl.signal.aborted) setFound([])
      })
    return () => ctrl.abort()
  }, [query, searching])

  return (
    <label className="field">
      <span>{label}</span>
      <div className="combo">
        <input
          type="text"
          value={text}
          required
          autoComplete="off"
          role="combobox"
          aria-expanded={open && suggestions.length > 0}
          aria-controls={listId}
          placeholder="City, address or place"
          onChange={(e) => {
            setOpen(true)
            onChange(e.target.value, null)
          }}
          onBlur={() => setTimeout(() => setOpen(false), 150)}
          onKeyDown={(e) => e.key === 'Escape' && setOpen(false)}
        />
        {open && suggestions.length > 0 && (
          <ul id={listId} className="suggestions" role="listbox">
            {suggestions.map((place) => (
              <li
                key={`${place.lat},${place.lon},${place.name}`}
                role="option"
                aria-selected={false}
                onMouseDown={(e) => {
                  e.preventDefault()
                  onChange(place.name, place)
                  setOpen(false)
                }}
              >
                {place.name}
              </li>
            ))}
          </ul>
        )}
      </div>
    </label>
  )
}
