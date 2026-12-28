import { useEffect, useState } from 'react'

// Further than this from a city centre counts as outside that city.
export const CITY_RADIUS_KM = 60

const options = { enableHighAccuracy: true, timeout: 15000, maximumAge: 10000 }

function toPosition({ coords }) {
  return { lat: coords.latitude, lng: coords.longitude }
}

function explain(error) {
  if (error.code === 1) return 'Location access is blocked. Allow it in your browser settings and try again.'
  return 'Your location could not be found. Please try again.'
}

export function getPosition() {
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error('This browser does not support location.'))
      return
    }
    navigator.geolocation.getCurrentPosition(
      (result) => resolve(toPosition(result)),
      (error) => reject(new Error(explain(error))),
      options,
    )
  })
}

// Follows the device while `enabled` is true.
export function useLiveLocation(enabled) {
  const [position, setPosition] = useState(null)
  const [error, setError] = useState(() =>
    navigator.geolocation ? '' : 'This browser does not support location.',
  )

  useEffect(() => {
    if (!enabled || !navigator.geolocation) return undefined
    const watch = navigator.geolocation.watchPosition(
      (result) => {
        setError('')
        setPosition(toPosition(result))
      },
      (problem) => setError(explain(problem)),
      options,
    )
    return () => navigator.geolocation.clearWatch(watch)
  }, [enabled])

  return { position: enabled ? position : null, error: enabled ? error : '' }
}

export function distanceKm(a, b) {
  const rad = (degrees) => (degrees * Math.PI) / 180
  const h =
    Math.sin(rad(b.lat - a.lat) / 2) ** 2 +
    Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(rad(b.lng - a.lng) / 2) ** 2
  return 12742 * Math.asin(Math.sqrt(h))
}

export function nearestCity(position, centres) {
  const ranked = Object.entries(centres)
    .map(([city, [lat, lng]]) => ({ city, km: distanceKm(position, { lat, lng }) }))
    .sort((a, b) => a.km - b.km)
  return ranked[0] && ranked[0].km <= CITY_RADIUS_KM ? ranked[0].city : null
}

// Sends the coordinates to OpenStreetMap to get a street address back.
export async function reverseGeocode({ lat, lng }) {
  const response = await fetch(
    `https://nominatim.openstreetmap.org/reverse?format=jsonv2&accept-language=en&lat=${lat}&lon=${lng}`,
  )
  if (!response.ok) throw new Error('Could not look up your address. Please type it in.')
  const { address = {} } = await response.json()
  return {
    street: [address.road, address.neighbourhood, address.suburb].filter(Boolean).join(', '),
    state: address.state || '',
    postalCode: (address.postcode || '').replace(/\D/g, '').slice(0, 6),
  }
}
