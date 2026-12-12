// Noria de ambulancias

export const ESTADO_AMBULANCIA = {
  EN_NORIA: 'En noria',
  ASIGNADA: 'Asignada: avisar',
  HACIA_PSA: 'Hacia el PSA',
  TRASLADANDO: 'Trasladando',
}

// Ambulancias que se pueden elegir al asignar la evacuacion: las libres en la noria del tipo pedido
// (la que ya llevara asignada esta victima tambien vale). La primera es la que mas tiempo lleva esperando.
export function ambulanciasElegibles(enNoria, tipo, actual = null) {
  const libres = enNoria.filter((a) => a.tipo_recurso === tipo)
  return actual && actual.tipo_recurso === tipo && !libres.some((a) => a.id === actual.id) ? [actual, ...libres] : libres
}

export function ambulanciaSugerida(enNoria, tipo, actual = null) {
  return ambulanciasElegibles(enNoria, tipo, actual)[0]?.id ?? null
}

// Sustituye o anade la ambulancia recibida en tiempo real
export function fusionarAmbulancia(lista, a) {
  return lista.some((x) => x.id === a.id) ? lista.map((x) => (x.id === a.id ? a : x)) : [...lista, a]
}

export function contarAmbulancias(lista) {
  return Object.fromEntries(Object.keys(ESTADO_AMBULANCIA).map((e) => [e, lista.filter((a) => a.estado === e).length]))
}
