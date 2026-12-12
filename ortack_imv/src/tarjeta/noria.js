// Noria de ambulancias. Una ambulancia puede llevar varios pacientes en el mismo viaje (hasta sus plazas);
// las plazas son un maximo: puede salir con menos.

export const ESTADO_AMBULANCIA = {
  EN_NORIA: 'En noria',
  ASIGNADA: 'Asignada: avisar',
  HACIA_PSA: 'Hacia el PSA',
  TRASLADANDO: 'Trasladando',
}

// Plazas por defecto al dar entrada (se pueden cambiar)
export const plazasPorTipo = (tipo) => (tipo === 'SVB' ? 2 : 1)

const ocupadas = (a) => a.pacientes?.length || 0
export const plazasLibres = (a) => (a.plazas || 1) - ocupadas(a)

// Ambulancias que se pueden elegir para una victima: del tipo pedido, que no hayan salido del PSA y con plaza
// (la que ya llevara a esta victima tambien vale). Primero las libres en noria, por orden de llegada.
export function ambulanciasElegibles(lista, tipo, actual = null) {
  const actualId = actual?.id ?? actual
  const vale = (a) => a.tipo_recurso === tipo && ['EN_NORIA', 'ASIGNADA', 'HACIA_PSA'].includes(a.estado)
    && (plazasLibres(a) > 0 || a.id === actualId)
  const elegibles = lista.filter(vale)
  const enNoria = elegibles.filter((a) => a.estado === 'EN_NORIA')
  const conPacientes = elegibles.filter((a) => a.estado !== 'EN_NORIA')
  const resultado = [...enNoria, ...conPacientes]
  if (actual?.id && actual.tipo_recurso === tipo && !resultado.some((a) => a.id === actual.id)) resultado.unshift(actual)
  return resultado
}

export function ambulanciaSugerida(lista, tipo, actual = null) {
  return ambulanciasElegibles(lista, tipo, actual)[0]?.id ?? null
}

export function etiquetaAmbulancia(a) {
  const n = ocupadas(a)
  const plazas = n ? `${n}/${a.plazas} plazas ocupadas` : `${a.plazas} ${a.plazas === 1 ? 'plaza' : 'plazas'}`
  return `${a.indicativo} · ${plazas}${a.estado === 'HACIA_PSA' ? ' · en camino' : ''}`
}

// Pacientes de la ambulancia que el Responsable de Noria aun tiene que comunicarle
export const porAvisar = (a) => (a.pacientes || []).filter((p) => p.fase_evacuacion === 'AMBULANCIA_ASIGNADA')

// Sustituye o anade la ambulancia recibida en tiempo real
export function fusionarAmbulancia(lista, a) {
  return lista.some((x) => x.id === a.id) ? lista.map((x) => (x.id === a.id ? a : x)) : [...lista, a]
}

export function contarAmbulancias(lista) {
  return Object.fromEntries(Object.keys(ESTADO_AMBULANCIA).map((e) => [e, lista.filter((a) => a.estado === e).length]))
}

// Al confirmar la salida: si a la ambulancia le quedan plazas, victimas del mismo PSA que esperan ambulancia
// con destino al mismo hospital, para proponer subirlas (como mucho tantas como plazas libres)
export function candidatosParaLlenar(tarjeta, ambulancia, esperando) {
  const libres = ambulancia ? Math.max(plazasLibres(ambulancia), 0) : 0
  const gravedad = (t) => ({ ROJO: 0, AZUL: 1, AMARILLO: 2 }[t.triaje] ?? 3)
  const candidatos = libres ? esperando.filter((t) => t.id !== tarjeta.id && t.traslada_a === tarjeta.traslada_a
    && t.psa === tarjeta.psa && t.fase_evacuacion === 'HOSPITAL_ASIGNADO')
    .sort((a, b) => gravedad(a) - gravedad(b) || a.id - b.id) : []  // primero los mas graves y los que mas esperan
  return { libres, candidatos }
}
