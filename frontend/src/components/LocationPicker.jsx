import { useEffect, useState } from 'react'
import { apiRequest } from '../api'

// Choose where to browse from: device GPS, or search for any Indian place.
function LocationPicker({ location, onChange }) {
  const [text, setText] = useState('')
  const [result, setResult] = useState({ query: '', places: [], error: '' })
  const [status, setStatus] = useState('')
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

  async function choose(place) {
    setText('')
    onChange(place)
    try {
      await apiRequest('/api/me/location', { method: 'PUT', body: JSON.stringify(place) })
      setStatus('')
    } catch {
      setStatus('Location selected, but it could not be saved to your profile.')
    }
  }

  function locate() {
    if (!navigator.geolocation) {
      setStatus('GPS is not available. Search for your area instead.')
      return
    }
    setStatus('Finding your location...')
    navigator.geolocation.getCurrentPosition(
      async ({ coords }) => {
        try {
          choose(await apiRequest(`/api/locations/reverse?lat=${coords.latitude}&lng=${coords.longitude}`))
        } catch (error) {
          setStatus(error.message)
        }
      },
      () => setStatus('Could not get your location. Allow access, or search for your area instead.'),
      { enableHighAccuracy: true, timeout: 15000 },
    )
  }

  const current = query.length >= 3 && result.query === query

  return (
    <section className="card mb-6 rounded-2xl bg-white p-5">
      <p className="font-bold">{location ? `📍 ${location.label}` : 'Where should we look?'}</p>
      <div className="mt-3 flex flex-wrap gap-3">
        <button type="button" onClick={locate} className="pop rounded-full bg-orange-600 px-5 py-3 font-bold text-white">
          Use current location
        </button>
        <input
          type="search"
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder="Search city or locality, e.g. Niz"
          aria-label="Search city or locality"
          className="min-w-0 flex-1 rounded-full border-2 border-[#2b1b3d] px-5 py-3"
        />
        {location && (
          <button type="button" onClick={() => onChange(null)} className="text-sm font-bold text-orange-700 underline">
            Back to city list
          </button>
        )}
      </div>
      {query.length >= 3 && !current && <p className="mt-3 text-sm">Searching...</p>}
      {current && (
        <ul className="mt-3 divide-y">
          {result.places.map((place) => (
            <li key={place.label}>
              <button type="button" onClick={() => choose(place)} className="w-full py-3 text-left hover:bg-orange-50">
                {place.label}
              </button>
            </li>
          ))}
          {result.places.length === 0 && <li className="py-3 text-sm">{result.error || 'No matching Indian places.'}</li>}
        </ul>
      )}
      <p className="mt-2 text-sm text-red-700" role="status">{status}</p>
      <p className="text-xs text-stone-500">Place search uses OpenStreetMap data through Photon.</p>
    </section>
  )
}

export default LocationPicker
