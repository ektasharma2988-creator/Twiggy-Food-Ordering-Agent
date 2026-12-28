import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { CITY_RADIUS_KM, distanceKm, useLiveLocation } from '../geo'

const pin = (emoji) =>
  L.divIcon({ html: emoji, className: 'text-3xl leading-none', iconSize: [30, 30], iconAnchor: [15, 15] })

// The rider is simulated from the order time. There is no rider app to report a real position.
function TrackingMap({ order }) {
  const { restaurant } = order
  const [now, setNow] = useState(() => Date.now())
  const box = useRef(null)
  const layers = useRef(null)
  const { position, error } = useLiveLocation(true)

  const start = { lat: restaurant.latitude, lng: restaurant.longitude }
  const nearby = position && distanceKm(position, start) <= CITY_RADIUS_KM
  // Without a usable GPS fix, show a sample drop point about 2 km away.
  const home = nearby ? position : { lat: start.lat + 0.014, lng: start.lng + 0.012 }

  const minutes = (now - new Date(order.placed_at).getTime()) / 60000
  const progress = Math.min(Math.max((minutes - restaurant.prep_minutes) / restaurant.travel_minutes, 0), 1)
  const rider = {
    lat: start.lat + (home.lat - start.lat) * progress,
    lng: start.lng + (home.lng - start.lng) * progress,
  }
  const stage = progress === 0 ? 'Preparing your food' : progress < 1 ? 'Rider on the way' : 'Rider has arrived'
  const cancelled = order.status === 'CANCELLED'

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 2000)
    return () => window.clearInterval(timer)
  }, [])

  useEffect(() => {
    const map = L.map(box.current, { scrollWheelZoom: false }).setView([restaurant.latitude, restaurant.longitude], 14)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map)
    layers.current = {
      map,
      restaurant: L.marker([restaurant.latitude, restaurant.longitude], { icon: pin('🍽️'), title: restaurant.name }).addTo(map),
      home: L.marker([restaurant.latitude, restaurant.longitude], { icon: pin('🏠'), title: 'You' }).addTo(map),
      rider: L.marker([restaurant.latitude, restaurant.longitude], { icon: pin('🛵'), title: 'Rider', zIndexOffset: 1000 }).addTo(map),
      line: L.polyline([], { color: '#ea580c', dashArray: '6 8' }).addTo(map),
      fitted: '',
    }
    return () => map.remove()
  }, [restaurant.latitude, restaurant.longitude, restaurant.name])

  useEffect(() => {
    const current = layers.current
    current.home.setLatLng(home)
    current.rider.setLatLng(rider).setOpacity(cancelled ? 0 : 1)
    current.line.setLatLngs([start, home])
    // Refit only when the drop point changes source, so panning is not undone.
    const source = nearby ? 'gps' : 'sample'
    if (current.fitted !== source) {
      current.map.fitBounds([start, home], { padding: [40, 40] })
      current.fitted = source
    }
  })

  return (
    <div className="mt-4">
      <p className="font-bold">{cancelled ? 'Order cancelled' : stage}</p>
      <div ref={box} className="relative z-0 mt-2 h-72 w-full rounded-xl" />
      <p className="mt-2 text-xs text-stone-500">
        {nearby
          ? '🏠 is your live location. '
          : `${error || (position ? `You are not near ${restaurant.city}.` : 'Waiting for your location.')} 🏠 is a sample point. `}
        The rider is simulated, and the restaurant position is sample data.
      </p>
    </div>
  )
}

export default TrackingMap
