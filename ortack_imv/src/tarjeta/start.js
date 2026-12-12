// 1er triage START tal y como esta impreso en la tarjeta (pasos 1 a 7).
// Se pregunta en orden y el primer "si" decide el color.
export const PREGUNTAS_START = [
  { paso: 1, pregunta: '¿Puede caminar?', color: 'VERDE' },
  { paso: 2, pregunta: '¿No respira tras abrir la vía aérea?', color: 'NEGRO' },
  { paso: 3, pregunta: '¿Lesiones incompatibles con la supervivencia?', color: 'AZUL', soloMedico: true },
  { paso: 4, pregunta: '¿Frecuencia respiratoria > 30 rpm? (niños < 15 o > 45)', color: 'ROJO' },
  { paso: 5, pregunta: '¿Sin pulso radial o relleno capilar > 2 s?', color: 'ROJO' },
  { paso: 6, pregunta: '¿No obedece órdenes simples?', color: 'ROJO' },
]
// Si ninguna de las anteriores: paso 7, no puede caminar -> AMARILLO
export const PASO_FINAL = { paso: 7, color: 'AMARILLO' }

/**
 * respuestas: { [paso]: true|false }. esMedico: si no, el paso 3 se salta.
 * Devuelve { paso, color } cuando ya hay resultado, o { siguiente } con la pregunta pendiente.
 */
export function evaluarStart(respuestas, esMedico = false) {
  for (const p of PREGUNTAS_START) {
    if (p.soloMedico && !esMedico) continue
    const r = respuestas[p.paso]
    if (r === undefined) return { siguiente: p }
    if (r === true) return { paso: p.paso, color: p.color }
  }
  return { ...PASO_FINAL }
}
