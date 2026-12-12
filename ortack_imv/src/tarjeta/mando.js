// Calculos del puesto de mando a partir de la lista de tarjetas (sin pedir nada al servidor).
export const ORDEN_TRIAJE = { ROJO: 0, AMARILLO: 1, AZUL: 2, VERDE: 3, NEGRO: 4 }
export const FINALES = ['EVACUADO', 'EN_HOSPITAL', 'ALTA_IN_SITU', 'EXITUS']

export function contar(tarjetas, campo) {
  return tarjetas.reduce((acc, t) => ({ ...acc, [t[campo]]: (acc[t[campo]] || 0) + 1 }), {})
}

/** Victimas aun en el lugar, por prioridad y luego por antiguedad. */
export function pendientes(tarjetas) {
  return tarjetas
    .filter((t) => !FINALES.includes(t.estado_traslado))
    .sort((a, b) => (ORDEN_TRIAJE[a.triaje] - ORDEN_TRIAJE[b.triaje]) || (new Date(a.hora_ini) - new Date(b.hora_ini)))
}

/** Reparto de evacuados por hospital: [{ hospital, total, porTriaje }] */
export function porHospital(tarjetas) {
  const m = new Map()
  for (const t of tarjetas) {
    if (!t.traslada_a_nombre || !['EVACUADO', 'EN_HOSPITAL'].includes(t.estado_traslado)) continue
    const h = m.get(t.traslada_a_nombre) || { hospital: t.traslada_a_nombre, total: 0, porTriaje: {} }
    h.total++
    h.porTriaje[t.triaje] = (h.porTriaje[t.triaje] || 0) + 1
    m.set(t.traslada_a_nombre, h)
  }
  return [...m.values()].sort((a, b) => b.total - a.total)
}

/** Sustituye o anade una tarjeta recibida por WebSocket. */
export function fusionar(tarjetas, nueva) {
  const i = tarjetas.findIndex((t) => t.id === nueva.id)
  if (i === -1) return [nueva, ...tarjetas]
  const copia = tarjetas.slice()
  copia[i] = nueva
  return copia
}

export function minutosDesde(iso, ahora = Date.now()) {
  return iso ? Math.max(0, Math.round((ahora - new Date(iso)) / 60000)) : null
}
