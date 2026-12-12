// Alarma de las colas de trabajo (CCU, evacuacion, noria): avisa cuando entra algo nuevo

const CLAVE_SILENCIO = 'imv_alarma_silenciada'

// Ids que han aparecido respecto a la lista anterior (la primera carga no avisa)
export function nuevos(anteriores, actuales) {
  if (anteriores == null) return []
  const antes = new Set(anteriores)
  return actuales.filter((id) => !antes.has(id))
}

export const silenciada = () => localStorage.getItem(CLAVE_SILENCIO) === '1'
export const silenciar = (si) => localStorage.setItem(CLAVE_SILENCIO, si ? '1' : '0')

// Pitido corto con Web Audio (sin ficheros) y vibracion en el movil
export function sonar() {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext
    if (Ctx) {
      const ctx = new Ctx()
      for (const [inicio, freq] of [[0, 880], [0.25, 660], [0.5, 880]]) {
        const osc = ctx.createOscillator()
        const vol = ctx.createGain()
        osc.frequency.value = freq
        vol.gain.setValueAtTime(0.25, ctx.currentTime + inicio)
        vol.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + inicio + 0.2)
        osc.connect(vol).connect(ctx.destination)
        osc.start(ctx.currentTime + inicio)
        osc.stop(ctx.currentTime + inicio + 0.2)
      }
      setTimeout(() => ctx.close(), 1000)
    }
  } catch { /* sin audio */ }
  navigator.vibrate?.([200, 100, 200])
}
