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

// Llegada al PSA: solo las victimas con el 1er triage hecho (aun no han entrado)
export const pendienteDePsa = (t) => t?.estado_traslado === 'TRIADO'

export function avisoPsa(t) {
  if (pendienteDePsa(t)) return null
  if (['EXITUS', 'ALTA_IN_SITU'].includes(t?.estado_traslado)) return 'Esta víctima no puede entrar en el PSA'
  return 'Esta víctima ya entró en el PSA'
}
