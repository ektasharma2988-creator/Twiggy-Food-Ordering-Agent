import { useEffect, useRef } from 'react'
import L from 'leaflet'
import { addTiles, pinIcon } from '../map'

// Fixed places only. No delivery partner position is shown because none is received.
function OrderMap({ restaurants, destination }) {
  const box = useRef(null)
  const points = JSON.stringify([
    ...restaurants.map((r) => [r.latitude, r.longitude, '🍽️', r.name]),
    ...(destination ? [[destination.latitude, destination.longitude, '🏠', 'Delivery address']] : []),
  ])

  useEffect(() => {
    const list = JSON.parse(points)
    if (!list.length) return undefined
    const map = L.map(box.current, { scrollWheelZoom: false })
    addTiles(map)
    list.forEach(([lat, lng, emoji, title]) => L.marker([lat, lng], { icon: pinIcon(emoji), title }).addTo(map))
    map.fitBounds(list.map(([lat, lng]) => [lat, lng]), { padding: [40, 40], maxZoom: 15 })
    return () => map.remove()
  }, [points])

  if (points === '[]') return <p className="text-sm text-stone-500">No map positions are available for this order.</p>
  return <div ref={box} className="relative z-0 h-72 w-full rounded-xl" />
}

export default OrderMap
