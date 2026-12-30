import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

export const pinIcon = (emoji) =>
  L.divIcon({ html: emoji, className: 'text-3xl leading-none', iconSize: [30, 30], iconAnchor: [15, 28] })

export function addTiles(map) {
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
    maxZoom: 19,
  }).addTo(map)
}
