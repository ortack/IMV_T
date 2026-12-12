import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { colorDe } from '../tarjeta/constantes'

// Mapa del incidente: victimas por color y PSA. Las teselas necesitan internet;
// sin conexion se siguen viendo los puntos sobre fondo gris.
export default function Mapa({ centro, tarjetas, psas, onSeleccionar }) {
  const div = useRef(null)
  const mapa = useRef(null)
  const capa = useRef(null)

  useEffect(() => {
    if (!centro || mapa.current) return
    mapa.current = L.map(div.current).setView([centro.latitud, centro.longitud], 17)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '© OpenStreetMap', maxZoom: 20,
    }).addTo(mapa.current)
    capa.current = L.layerGroup().addTo(mapa.current)
    return () => { mapa.current?.remove(); mapa.current = null }
  }, [centro])

  useEffect(() => {
    if (!capa.current) return
    capa.current.clearLayers()
    for (const p of psas) {
      L.marker([p.latitud, p.longitud], {
        icon: L.divIcon({ className: 'icono-psa', html: 'PSA', iconSize: [40, 22] }),
      }).bindTooltip(p.nombre).addTo(capa.current)
    }
    for (const t of tarjetas) {
      if (t.latitud == null || t.longitud == null) continue
      const c = colorDe(t.triaje)
      L.circleMarker([t.latitud, t.longitud], { radius: 9, color: '#000', weight: 1, fillColor: c.fondo, fillOpacity: 0.95 })
        .bindTooltip(`${t.num_t} · ${c.nombre}`)
        .on('click', () => onSeleccionar?.(t))
        .addTo(capa.current)
    }
  }, [tarjetas, psas, onSeleccionar])

  return <div ref={div} className="mapa" />
}
