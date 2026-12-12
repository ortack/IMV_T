// Cliente de la API Django. En la PWA servida por Django la URL base es la misma;
// empaquetada con Capacitor se define VITE_API_URL (p. ej. https://imv.ortack.com).
const BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
const CLAVE_SESION = 'imv_sesion'
const CLAVE_COLA = 'imv_cola_altas'

export const sesion = {
  leer: () => JSON.parse(localStorage.getItem(CLAVE_SESION) || 'null'),
  guardar: (s) => localStorage.setItem(CLAVE_SESION, JSON.stringify(s)),
  borrar: () => localStorage.removeItem(CLAVE_SESION),
}

export class ErrorApi extends Error {
  constructor(status, datos) {
    super(mensajeDeError(datos) || `Error ${status}`)
    this.status = status
    this.datos = datos
  }
}

function mensajeDeError(datos) {
  if (!datos || typeof datos !== 'object') return typeof datos === 'string' ? datos : ''
  if (datos.detail) return datos.detail
  return Object.entries(datos)
    .map(([campo, errores]) => `${campo === 'non_field_errors' ? '' : campo + ': '}${[].concat(errores).join(' ')}`)
    .join('\n')
}

export async function api(ruta, { metodo = 'GET', datos, token } = {}) {
  const t = token ?? sesion.leer()?.token
  const resp = await fetch(`${BASE}/api/${ruta}`, {
    method: metodo,
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      ...(t ? { Authorization: `Token ${t}` } : {}),
    },
    body: datos === undefined ? undefined : JSON.stringify(datos),
  })
  const texto = await resp.text()
  let cuerpo = null
  try { cuerpo = texto ? JSON.parse(texto) : null } catch { cuerpo = texto }
  if (!resp.ok) throw new ErrorApi(resp.status, cuerpo)
  return cuerpo
}

export function urlWebSocket(eventoId) {
  const t = sesion.leer()?.token
  const base = BASE || window.location.origin
  return `${base.replace(/^http/, 'ws')}/ws/eventos/${eventoId}/?token=${t}`
}

// --- Cola de altas sin conexion ---------------------------------------------
// Si no hay red, el alta se guarda en el dispositivo y se envia al volver.
export const cola = {
  leer: () => JSON.parse(localStorage.getItem(CLAVE_COLA) || '[]'),
  guardar: (c) => localStorage.setItem(CLAVE_COLA, JSON.stringify(c)),
  anadir(peticion) {
    this.guardar([...this.leer(), { ...peticion, _encolada: new Date().toISOString() }])
  },
}

export const esErrorDeRed = (e) => !(e instanceof ErrorApi)

let enviando = null

// Una sola sincronizacion a la vez (la lanzan el evento 'online', un temporizador y cada alta)
export function enviarCola() {
  if (!enviando) enviando = enviarColaUnaVez().finally(() => { enviando = null })
  return enviando
}

async function enviarColaUnaVez() {
  const pendientes = cola.leer()
  const quedan = []
  const errores = []
  let enviadas = 0
  for (const p of pendientes) {
    const { _encolada, ...datos } = p
    try {
      await api('tarjetas/', { metodo: 'POST', datos })
      enviadas++
    } catch (e) {
      if (esErrorDeRed(e)) quedan.push(p)
      else errores.push({ num_t: p.num_t, error: e.message })
    }
  }
  // Conserva lo que se haya encolado mientras se enviaba
  const nuevas = cola.leer().filter((p) => !pendientes.some((q) => q._encolada === p._encolada && q.num_t === p.num_t))
  cola.guardar([...quedan, ...nuevas])
  return { enviadas, pendientes: quedan.length, errores }
}
