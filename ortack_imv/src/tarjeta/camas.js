// Ocupacion de PSA y hospitales (camas que declara cada uno frente a las victimas que tiene)

// "16/20 camas" o "16 víctimas" si el PSA no tiene camas definidas
export function ocupacionPsa(ocupadas, camas) {
  return camas ? `${ocupadas}/${camas} camas` : `${ocupadas} víctimas`
}

// Texto del hospital para elegir destino: camas y UVI que le quedan segun lo ya enviado
export function etiquetaHospital(d) {
  const partes = []
  if (d.camas != null) partes.push(`${Math.max(d.camas - (d.recibidos || 0), 0)}/${d.camas} camas`)
  if (d.camas_uvi != null) partes.push(`${Math.max(d.camas_uvi - (d.graves || 0), 0)}/${d.camas_uvi} UVI`)
  return partes.length ? `${d.lugar} · ${partes.join(' · ')} libres` : d.lugar
}

export const tieneGps = (x) => x?.latitud != null && x?.longitud != null

// Recalcula la ocupacion con las tarjetas que llegan en tiempo real (mismo criterio que el servidor)
export function ocupacion(psas, destinos, tarjetas) {
  const cuenta = (filtro) => tarjetas.reduce((m, t) => {
    const clave = filtro(t)
    if (clave != null) m[clave] = (m[clave] || 0) + 1
    return m
  }, {})
  const enPsa = cuenta((t) => (['EN_PSA', 'PENDIENTE_EVACUACION'].includes(t.estado_traslado) ? t.psa : null))
  const enviada = (t) => ['EVACUADO', 'EN_HOSPITAL'].includes(t.estado_traslado)
  const recibidos = cuenta((t) => (enviada(t) ? t.traslada_a : null))
  const graves = cuenta((t) => (enviada(t) && ['ROJO', 'AZUL'].includes(t.triaje) ? t.traslada_a : null))
  return {
    psas: psas.map((p) => ({ ...p, ocupadas: enPsa[p.id] || 0 })),
    destinos: destinos.map((d) => ({ ...d, recibidos: recibidos[d.id] || 0, graves: graves[d.id] || 0 })),
  }
}

// Propuesta al abrir "Asignar evacuación" (si no hay nada asignado):
// rojo o azul -> hospital con mas camas UVI libres y SVA; amarillo -> hospital con mas camas libres y SVB
export function evacuacionPorDefecto(triaje, destinos) {
  const grave = ['ROJO', 'AZUL'].includes(triaje)
  if (!grave && triaje !== 'AMARILLO') return {}
  const libres = (d) => (grave
    ? (d.camas_uvi == null ? null : d.camas_uvi - (d.graves || 0))
    : (d.camas == null ? null : d.camas - (d.recibidos || 0)))
  let mejor = null
  for (const d of destinos) {
    const n = libres(d)
    if (n != null && (mejor == null || n > mejor.n)) mejor = { id: d.id, n }
  }
  return { ...(mejor ? { traslada_a: mejor.id } : {}), tipo_recurso: grave ? 'SVA' : 'SVB' }
}
