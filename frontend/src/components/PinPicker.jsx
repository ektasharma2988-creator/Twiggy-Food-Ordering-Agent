import { useEffect, useRef } from 'react'
import L from 'leaflet'
import { addTiles, pinIcon } from '../map'

const INDIA = [22.6, 79.0]

// Click or drag to set the delivery point.
function PinPicker({ pin, fallback, onChange }) {
  const box = useRef(null)
  const layers = useRef(null)
  const change = useRef(onChange)

  useEffect(() => {
    change.current = onChange
  })

  useEffect(() => {
    const map = L.map(box.current, { scrollWheelZoom: false }).setView(INDIA, 4)
    addTiles(map)
    const marker = L.marker(INDIA, { icon: pinIcon('📍'), draggable: true })
    const pick = ({ lat, lng }) => change.current({ latitude: lat, longitude: lng })
    map.on('click', (event) => pick(event.latlng))
    marker.on('dragend', () => pick(marker.getLatLng()))
    layers.current = { map, marker, centred: false }
    return () => map.remove()
  }, [])

  const target = pin || fallback
  const lat = target?.latitude
  const lng = target?.longitude
  const placed = Boolean(pin)

  useEffect(() => {
    const current = layers.current
    if (lat === undefined) return
    if (placed) current.marker.setLatLng([lat, lng]).addTo(current.map)
    else current.marker.remove()
    if (!current.centred || !current.map.getBounds().contains([lat, lng])) {
      current.map.setView([lat, lng], 15)
      current.centred = true
    }
  }, [lat, lng, placed])

  return <div ref={box} className="relative z-0 h-48 w-full rounded-lg border" />
}

export default PinPicker
