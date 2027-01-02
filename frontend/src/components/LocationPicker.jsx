import { lazy, Suspense, useEffect, useState } from 'react'
import { apiRequest } from '../api'
import { getPosition } from '../geo'

const PinPicker = lazy(() => import('./PinPicker'))

// Choose a place: device GPS, or search for any Indian city or locality.
// Used on the login page only. Saving is up to the caller.
function LocationPicker({ onChoose }) {
  const [text, setText] = useState('')
  const [result, setResult] = useState({ query: '', places: [], error: '' })
  const [status, setStatus] = useState('')
  const [locating, setLocating] = useState(false)
  const [showMap, setShowMap] = useState(false)
  const [pin, setPin] = useState(null)
  const query = text.trim()

  useEffect(() => {
    if (query.length < 3) return undefined
    let cancelled = false
    const timer = setTimeout(() => {
      apiRequest(`/api/locations/search?q=${encodeURIComponent(query)}`)
        .then(({ places }) => !cancelled && setResult({ query, places, error: '' }))
        .catch((error) => !cancelled && setResult({ query, places: [], error: error.message }))
    }, 400)
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [query])

  async function pickOnMap(point) {
    setPin(point)
    setStatus('Looking up that point...')
    try {
      onChoose(await apiRequest(`/api/locations/reverse?lat=${point.latitude}&lng=${point.longitude}`))
      setStatus('')
    } catch (error) {
      setStatus(error.message)
    }
  }

  async function locate() {
    setLocating(true)
    setStatus('Finding your location...')
    try {
      const { lat, lng } = await getPosition()
      onChoose(await apiRequest(`/api/locations/reverse?lat=${lat}&lng=${lng}`))
      setStatus('')
    } catch (error) {
      setStatus(`${error.message} You can also search for your area below.`)
    } finally {
      setLocating(false)
    }
  }

  const current = query.length >= 3 && result.query === query

  return (
    <div>
      <button type="button" onClick={locate} disabled={locating} className="pop w-full rounded-full bg-orange-600 px-5 py-3 font-bold text-white disabled:opacity-50">
        📍 Use Current Location (GPS)
      </button>
      <input
        type="search"
        value={text}
        onChange={(event) => setText(event.target.value)}
        // Enter must not submit the login form around this picker.
        onKeyDown={(event) => event.key === 'Enter' && event.preventDefault()}
        placeholder="City, locality or PIN, e.g. Niz"
        aria-label="Search city or locality"
        className="mt-3 w-full rounded-xl border p-3 outline-none focus:border-orange-500"
      />
      {query.length >= 3 && !current && <p className="mt-2 text-sm">Searching...</p>}
      {current && (
        <ul className="mt-2 divide-y">
          {result.places.map((place) => (
            <li key={place.label}>
              <button
                type="button"
                onClick={() => {
                  setText('')
                  setStatus('')
                  onChoose(place)
                }}
                className="w-full py-3 text-left hover:bg-orange-50"
              >
                {place.label}
              </button>
            </li>
          ))}
          {result.places.length === 0 && <li className="py-3 text-sm">{result.error || 'No matching Indian places.'}</li>}
        </ul>
      )}
      <button type="button" onClick={() => setShowMap((value) => !value)} className="mt-3 text-sm font-bold text-orange-700 underline">
        {showMap ? 'Hide map' : 'Choose on a map'}
      </button>
      {showMap && (
        <div className="mt-2">
          <p className="mb-1 text-xs text-stone-600">Zoom in and tap your area.</p>
          <Suspense fallback={<p className="text-sm">Loading map...</p>}>
            <PinPicker pin={pin} onChange={pickOnMap} />
          </Suspense>
        </div>
      )}
      {status && <p className="mt-2 text-sm text-red-700" role="status">{status}</p>}
      <p className="mt-2 text-xs text-stone-500">Place search uses OpenStreetMap data through Photon.</p>
    </div>
  )
}

export default LocationPicker
