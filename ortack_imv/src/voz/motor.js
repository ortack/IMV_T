// Motor de reconocimiento de voz, por orden de preferencia:
// 1. App empaquetada con Capacitor: plugin nativo (@capacitor-community/speech-recognition),
//    que en Android usa el reconocedor del sistema y funciona sin red con el paquete de espanol.
// 2. Navegador con reconocimiento en el dispositivo (Web Speech API con processLocally:
//    Chrome / Edge recientes). El paquete de idioma se descarga una vez con red y luego va sin conexion.
// 3. Web Speech API en linea (necesita internet).
const IDIOMA = 'es-ES'

const nativo = () => globalThis.Capacitor?.isNativePlatform?.() && globalThis.Capacitor?.Plugins?.SpeechRecognition
const ClaseWeb = () => globalThis.SpeechRecognition || globalThis.webkitSpeechRecognition

/** 'nativo' | 'local' | 'local-descargable' | 'en-linea' | 'ninguno' */
export async function disponibilidad() {
  if (nativo()) return 'nativo'
  const SR = ClaseWeb()
  if (!SR) return 'ninguno'
  if (typeof SR.available === 'function') {
    try {
      const r = await SR.available({ langs: [IDIOMA], processLocally: true })
      if (r === 'available') return 'local'
      if (r === 'downloadable' || r === 'downloading') return 'local-descargable'
    } catch { /* navegador sin soporte local */ }
  }
  return 'en-linea'
}

/** Descarga el paquete de espanol para reconocer sin conexion (hace falta red esta vez). */
export async function instalarLocal() {
  const SR = ClaseWeb()
  if (!SR?.install) return false
  return SR.install({ langs: [IDIOMA], processLocally: true })
}

/**
 * Escucha una frase. Llama a onTexto(texto) con el resultado final.
 * Devuelve una funcion para cortar la escucha.
 */
export function escuchar({ modo, onTexto, onFin, onError }) {
  if (modo === 'nativo') {
    const plugin = nativo()
    let parado = false
    ;(async () => {
      try {
        await plugin.requestPermissions?.()
        const r = await plugin.start({ language: IDIOMA, maxResults: 1, partialResults: false, popup: false })
        if (!parado && r?.matches?.[0]) onTexto(r.matches[0])
      } catch (e) { onError?.(e.message || String(e)) } finally { onFin?.() }
    })()
    return () => { parado = true; plugin.stop?.() }
  }

  const SR = ClaseWeb()
  const rec = new SR()
  rec.lang = IDIOMA
  rec.interimResults = false
  rec.continuous = false
  rec.maxAlternatives = 1
  if (modo === 'local') rec.processLocally = true
  rec.onresult = (e) => onTexto(e.results[0][0].transcript)
  rec.onerror = (e) => onError?.(MENSAJES[e.error] || e.error)
  rec.onend = () => onFin?.()
  rec.start()
  return () => rec.stop()
}

const MENSAJES = {
  'no-speech': 'No se ha oído nada',
  'audio-capture': 'No hay micrófono',
  'not-allowed': 'Permiso de micrófono denegado',
  network: 'Sin conexión: este navegador necesita internet para el dictado',
  'service-not-allowed': 'Falta el paquete de voz en el dispositivo',
  'language-not-supported': 'Español no disponible en este navegador',
}
