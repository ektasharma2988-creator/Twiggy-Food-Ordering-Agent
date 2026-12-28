import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { distanceKm, useLiveLocation } from '../geo'

const OVERPASS_URL = 'https://overpass-api.de/api/interpreter'
// Search again only after moving this far, to go easy on the free OpenStreetMap server.
const REFETCH_KM = 0.25
const kinds = { restaurant: 'Restaurant', fast_food: 'Fast food', cafe: 'Cafe' }

async function fetchPlaces({ lat, lng }, radiusKm, signal) {
  const query = `[out:json][timeout:25];
    nwr(around:${radiusKm * 1000},${lat},${lng})["amenity"~"^(restaurant|fast_food|cafe)$"]["name"];
    out center 1000;`
  const response = await fetch(OVERPASS_URL, {
    method: 'POST',
    body: new URLSearchParams({ data: query }),
    signal,
  })
  if (!response.ok) throw new Error('The map server is busy. Wait a moment and try again.')
  const { elements = [] } = await response.json()
  return elements.map((item) => {
    const tags = item.tags
    return {
      id: `${item.type}-${item.id}`,
      name: tags['name:en'] || tags.name,
      kind: kinds[tags.amenity],
      cuisine: (tags.cuisine || '').replace(/_/g, ' ').replace(/;/g, ', '),
      address: [tags['addr:street'], tags['addr:suburb'], tags['addr:city']].filter(Boolean).join(', '),
      hours: tags.opening_hours || '',
      lat: item.lat ?? item.center.lat,
      lng: item.lon ?? item.center.lon,
    }
  })
}

// Real restaurants around the device, anywhere OpenStreetMap has data.
function NearbyRestaurants({ search }) {
  const { position, error: locationError } = useLiveLocation(true)
  const [radius, setRadius] = useState(3)
  const [origin, setOrigin] = useState(null)
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState({ key: '', places: [], error: '' })
  const box = useRef(null)
  const layers = useRef(null)

  if (position && (!origin || distanceKm(origin, position) > REFETCH_KM)) setOrigin(position)

  const key = origin ? `${origin.lat},${origin.lng},${radius},${attempt}` : ''
  const loading = Boolean(key) && result.key !== key

  useEffect(() => {
    if (!origin) return undefined
    const controller = new AbortController()
    const requestKey = `${origin.lat},${origin.lng},${radius},${attempt}`
    fetchPlaces(origin, radius, controller.signal)
      .then((places) => setResult({ key: requestKey, places, error: '' }))
      .catch((error) => {
        if (controller.signal.aborted) return
        const message = error instanceof TypeError ? 'Could not reach the map server. Check your connection.' : error.message
        setResult({ key: requestKey, places: [], error: message })
      })
    return () => controller.abort()
  }, [origin, radius, attempt])

  const term = search.trim().toLowerCase()
  const visible = position
    ? result.places
        .map((place) => ({ ...place, awayKm: distanceKm(position, place) }))
        .filter((place) => `${place.name} ${place.cuisine} ${place.kind}`.toLowerCase().includes(term))
        .sort((a, b) => a.awayKm - b.awayKm)
        .slice(0, 60)
    : []

  const hasPosition = Boolean(position)

  useEffect(() => {
    if (!hasPosition) return undefined
    const map = L.map(box.current, { scrollWheelZoom: false })
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map)
    layers.current = {
      map,
      pins: L.layerGroup().addTo(map),
      you: L.circleMarker([0, 0], { radius: 9, color: '#fff', weight: 3, fillColor: '#2563eb', fillOpacity: 1 }),
      centred: false,
    }
    return () => {
      map.remove()
      layers.current = null
    }
  }, [hasPosition])

  // Move the blue dot with the device. The view is centred once, so panning is not undone.
  useEffect(() => {
    const current = layers.current
    if (!current || !position) return
    current.you.setLatLng([position.lat, position.lng])
    if (!current.centred) {
      current.you.addTo(current.map)
      current.map.setView([position.lat, position.lng], 15)
      current.centred = true
    }
  }, [position])

  useEffect(() => {
    const current = layers.current
    if (!current) return
    current.pins.clearLayers()
    visible.forEach((place) => {
      const label = document.createElement('span')
      label.textContent = place.name // text only: names come from public map data
      L.circleMarker([place.lat, place.lng], { radius: 6, color: '#2b1b3d', weight: 2, fillColor: '#ea580c', fillOpacity: 1 })
        .bindPopup(label)
        .addTo(current.pins)
    })
    // Redraw only when the results or filter change, not on every GPS tick.
  }, [result, term, hasPosition]) // eslint-disable-line react-hooks/exhaustive-deps

  const recentre = () => layers.current?.map.setView([position.lat, position.lng], 15)

  if (!position) {
    return (
      <p className="card rounded-2xl bg-white p-10 text-center" role="status">
        {locationError || 'Finding your location... Allow location access when your browser asks.'}
      </p>
    )
  }

  return (
    <section className="pb-16">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <label className="font-semibold">
          Within{' '}
          <select value={radius} onChange={(event) => setRadius(Number(event.target.value))} className="rounded-xl border bg-white p-2">
            <option value={1}>1 km</option>
            <option value={3}>3 km</option>
            <option value={5}>5 km</option>
            <option value={10}>10 km</option>
          </select>
        </label>
        <button type="button" onClick={recentre} className="pop rounded-full bg-white px-4 py-2 text-sm font-bold">
          Centre on me
        </button>
      </div>

      <div ref={box} className="card relative z-0 h-80 w-full rounded-2xl" />

      <p className="my-4 text-sm font-semibold text-stone-600" role="status">
        {loading ? 'Searching around you...' : result.error || locationError || `Showing ${visible.length} places, nearest first.`}
        {!loading && result.error && (
          <button type="button" onClick={() => setAttempt((value) => value + 1)} className="ml-3 font-bold text-orange-700 underline">
            Try again
          </button>
        )}
      </p>

      {!loading && !result.error && visible.length === 0 && (
        <p className="card rounded-2xl bg-white p-8 text-center">
          No matching places found. Try a bigger distance or clear the search.
        </p>
      )}

      <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {visible.map((place) => (
          <li key={place.id} className="card flex flex-col rounded-2xl bg-white p-5">
            <h3 className="text-xl font-bold">{place.name}</h3>
            <p className="text-sm capitalize text-stone-500">{[place.kind, place.cuisine].filter(Boolean).join(', ')}</p>
            <p className="mt-2 font-bold text-orange-700">
              {place.awayKm < 1 ? `${Math.round(place.awayKm * 1000)} m` : `${place.awayKm.toFixed(1)} km`} away
            </p>
            {place.address && <p className="mt-2 text-xs text-stone-500">{place.address}</p>}
            {place.hours && <p className="mt-1 text-xs text-stone-500">Hours: {place.hours}</p>}
            <a
              href={`https://www.google.com/maps/dir/?api=1&destination=${place.lat},${place.lng}`}
              target="_blank"
              rel="noreferrer"
              className="pop mt-4 block rounded-full bg-orange-600 py-2 text-center font-bold text-white"
            >
              Get directions
            </a>
          </li>
        ))}
      </ul>

      <p className="mt-6 text-xs text-stone-500">
        Restaurant data from OpenStreetMap, so some places may be missing or out of date. Your location
        is sent to OpenStreetMap services to run this search. Distances are in a straight line.
      </p>
    </section>
  )
}

export default NearbyRestaurants
