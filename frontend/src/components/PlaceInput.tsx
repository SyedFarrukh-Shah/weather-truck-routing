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
  const [suggestions, setSuggestions] = useState<Place[]>([])
  const [open, setOpen] = useState(false)
  const debounced = useDebouncedValue(text, 300)

  useEffect(() => {
    if (!open || debounced.trim().length < 3) {
      setSuggestions([])
      return
    }
    const ctrl = new AbortController()
    searchPlaces(debounced.trim(), ctrl.signal)
      .then(setSuggestions)
      .catch(() => {
        if (!ctrl.signal.aborted) setSuggestions([])
      })
    return () => ctrl.abort()
  }, [debounced, open])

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
