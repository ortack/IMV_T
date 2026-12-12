// Flujo de evacuacion: otro equipo asigna hospital y recurso; el Responsable de
// Evacuacion solo confirma la salida de las victimas que ya lo tienen asignado.
export const ESTADO_PENDIENTE = 'PENDIENTE_EVACUACION'

export function pendienteDeSalida(t) {
  return t?.estado_traslado === ESTADO_PENDIENTE && Boolean(t.traslada_a) && Boolean(t.traslada_por)
}

// Motivo por el que no se puede confirmar la salida (null si se puede)
export function avisoSalida(t) {
  if (pendienteDeSalida(t)) return null
  if (['EVACUADO', 'EN_HOSPITAL'].includes(t?.estado_traslado)) return 'Esta tarjeta ya salió hacia el hospital'
  return 'Esta tarjeta no tiene evacuación asignada'
}

export const esEvacuacion = (rol) => rol?.codigo === 'RESPONSABLE_EVACUACION'
