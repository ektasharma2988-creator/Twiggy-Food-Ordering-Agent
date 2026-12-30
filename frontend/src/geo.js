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

export function distanceKm(a, b) {
  const rad = (degrees) => (degrees * Math.PI) / 180
  const h =
    Math.sin(rad(b.lat - a.lat) / 2) ** 2 +
    Math.cos(rad(a.lat)) * Math.cos(rad(b.lat)) * Math.sin(rad(b.lng - a.lng) / 2) ** 2
  return 12742 * Math.asin(Math.sqrt(h))
}
