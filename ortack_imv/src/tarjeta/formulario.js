// Estado del formulario de alta (1er triage).
// Toda modificacion pasa por 'aplicar', que recibe un objeto { campo: valor }.
// Asi el mismo formulario puede rellenarse con los dedos, con el lector de codigo
// de barras o por voz (paso 2b): cualquier fuente solo tiene que producir campos.
export const VACIO = {
  num_t: '',
  triaje_ini: '',
  paso_start: null,
  actuaciones: [],
  sexo: '',
  grupo_edad: '',
  gestante: false,
  edad: '',
  latitud: null,
  longitud: null,
}

const CAMPOS = new Set(Object.keys(VACIO))

export function reducir(estado, accion) {
  switch (accion.tipo) {
    case 'aplicar': {
      const nuevo = { ...estado }
      for (const [campo, valor] of Object.entries(accion.campos || {})) {
        if (CAMPOS.has(campo) && valor !== undefined) nuevo[campo] = valor
      }
      return nuevo
    }
    case 'alternarActuacion': {
      const set = new Set(estado.actuaciones)
      set.has(accion.codigo) ? set.delete(accion.codigo) : set.add(accion.codigo)
      return { ...estado, actuaciones: [...set] }
    }
    case 'reiniciar':
      return { ...VACIO, latitud: estado.latitud, longitud: estado.longitud }
    default:
      return estado
  }
}

export function faltan(estado) {
  const f = []
  if (!estado.num_t.trim()) f.push('número de tarjeta')
  if (!estado.triaje_ini) f.push('color')
  if (!estado.sexo) f.push('sexo')
  return f
}

export function aPeticion(estado, eventoId) {
  return {
    evento: eventoId,
    num_t: estado.num_t.trim().toUpperCase(),
    triaje_ini: estado.triaje_ini,
    paso_start: estado.paso_start,
    actuaciones: estado.actuaciones,
    sexo: estado.sexo,
    grupo_edad: estado.grupo_edad,
    gestante: estado.gestante,
    edad: estado.edad === '' ? null : Number(estado.edad),
    latitud: estado.latitud,
    longitud: estado.longitud,
  }
}
