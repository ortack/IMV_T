// Flujo de evacuacion: otro equipo asigna hospital y recurso; el Responsable de
// Evacuacion solo confirma la salida de las victimas que ya lo tienen asignado.
export const ESTADO_PENDIENTE = 'PENDIENTE_EVACUACION'

// Fases del traslado mientras la victima sigue en el PSA
export const FASE = {
  SOLICITADO: 'Traslado solicitado',
  HOSPITAL_ASIGNADO: 'Hospital asignado',
  AMBULANCIA_ASIGNADA: 'Ambulancia asignada',
  AMBULANCIA_EN_CAMINO: 'Ambulancia en camino al PSA',
}
const FASES_SALIDA = ['', 'AMBULANCIA_ASIGNADA', 'AMBULANCIA_EN_CAMINO']

export function pendienteDeSalida(t) {
  return t?.estado_traslado === ESTADO_PENDIENTE && Boolean(t.traslada_a) && Boolean(t.traslada_por)
    && FASES_SALIDA.includes(t.fase_evacuacion || '')
}

// El Mando Asistencial puede pedir el traslado de una victima del PSA que aun no lo tiene en marcha
export const puedeSolicitarTraslado = (t) => ['EN_PSA', ESTADO_PENDIENTE].includes(t?.estado_traslado)
  && ['', 'SOLICITADO'].includes(t.fase_evacuacion || '') && !(t.traslada_a && t.traslada_por)

// Recurso que se propone al solicitar el traslado
export const recursoSugerido = (triaje) => (['ROJO', 'AZUL'].includes(triaje) ? 'SVA' : triaje === 'AMARILLO' ? 'SVB' : null)

// Motivo por el que no se puede confirmar la salida (null si se puede)
export function avisoSalida(t) {
  if (pendienteDeSalida(t)) return null
  if (['EVACUADO', 'EN_HOSPITAL'].includes(t?.estado_traslado)) return 'Esta tarjeta ya salió hacia el hospital'
  if (t?.fase_evacuacion === 'SOLICITADO') return 'Esta tarjeta aún no tiene hospital asignado'
  if (t?.fase_evacuacion === 'HOSPITAL_ASIGNADO') return 'Esta tarjeta aún no tiene ambulancia asignada'
  return 'Esta tarjeta no tiene evacuación asignada'
}

export const esEvacuacion = (rol) => rol?.codigo === 'RESPONSABLE_EVACUACION'
export const esCcu = (rol) => rol?.codigo === 'EGI_SCU'

// Llegada al PSA: solo las victimas con el 1er triage hecho (aun no han entrado)
export const pendienteDePsa = (t) => t?.estado_traslado === 'TRIADO'

export function avisoPsa(t) {
  if (pendienteDePsa(t)) return null
  if (['EXITUS', 'ALTA_IN_SITU'].includes(t?.estado_traslado)) return 'Esta víctima no puede entrar en el PSA'
  return 'Esta víctima ya entró en el PSA'
}
