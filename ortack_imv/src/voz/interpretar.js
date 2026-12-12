// Interpreta una frase dictada y la convierte en campos del formulario de alta.
// Vocabulario corto y fijo, por ejemplo:
//   "tarjeta 125, rojo, hombre, 40 años, hemorragia"
//   "tarjeta ciento veinticinco no camina respira más de treinta varón"
import { palabrasACifras, PALABRAS_NUMERO } from './numeros'

export const PREFIJO_POR_DEFECTO = 'TASSICA-2-'

export function normalizar(texto) {
  return texto
    .toLowerCase()
    .normalize('NFD').replace(/[̀-ͯ]/g, '')
    .replace(/[.,;:!?¿¡]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

const COLORES = [
  [/\b(exitus|fallecid[oa]|negro|negra)\b/, 'NEGRO'],
  [/\b(azul|prioridad 0)\b/, 'AZUL'],
  [/\b(rojo|roja|prioridad 1)\b/, 'ROJO'],
  [/\b(amarill[oa]|prioridad 2)\b/, 'AMARILLO'],
  [/\b(verde|prioridad 3)\b/, 'VERDE'],
]

// Criterios START por orden de la tarjeta: el primero que aparece decide
const START = [
  [/\bno respira\b/, 2, 'NEGRO'],
  [/\b(lesiones incompatibles|incompatible con la vida)\b/, 3, 'AZUL'],
  [/\b(respira (a )?mas de 30|taquipnea|frecuencia (respiratoria )?(alta|mayor de 30))\b/, 4, 'ROJO'],
  [/\b(sin pulso( radial)?|no (tiene )?pulso( radial)?|relleno (capilar )?(lento|mayor de 2))\b/, 5, 'ROJO'],
  [/\b(no obedece( ordenes)?|inconsciente)\b/, 6, 'ROJO'],
]
const NO_CAMINA = /\b(no camina|no anda|no puede (caminar|andar))\b/
const CAMINA = /\b(camina|anda|puede (caminar|andar))\b/

const ACTUACIONES = [
  [/\b(hemorragias?|torniquete|sangrado)\b/, 'CONTROL_HEMORRAGIAS'],
  [/\b(via aerea|apertura)\b/, 'APERTURA_VIA_AEREA'],
  [/\binsuflaciones\b/, 'INSUFLACIONES_NINO'],
  [/\bguedel\b/, 'GUEDEL'],
  [/\banalgesia\b/, 'ANALGESIA'],
]

export function grupoPorEdad(edad) {
  if (edad < 2) return 'BEBE'
  if (edad < 14) return 'NINO'
  if (edad >= 65) return 'ANCIANO'
  return 'ADULTO'
}

/**
 * Devuelve { campos, actuaciones, entendido } donde
 * - campos: se pasa tal cual a aplicar() del formulario
 * - actuaciones: codigos a marcar (se anaden, no se quitan)
 * - entendido: lista legible de lo reconocido, para mostrarla al usuario
 */
export function interpretar(textoOriginal, { prefijo = PREFIJO_POR_DEFECTO } = {}) {
  const t = palabrasACifras(normalizar(textoOriginal))
  const campos = {}
  const actuaciones = []
  const entendido = []

  // Numero de tarjeta: "tarjeta 125", "numero 125", "tarjeta tassica 2 0125"
  const mNum = t.match(/\b(?:tarjeta|numero)(?: (?:tassica|tasica))?(?: 2)? (\d{1,6})\b/)
  if (mNum) {
    campos.num_t = prefijo + mNum[1].padStart(4, '0')
    entendido.push(`Tarjeta ${campos.num_t}`)
  }

  // Color explicito o deducido del START
  const color = COLORES.find(([re]) => re.test(t))
  let start = START.find(([re]) => re.test(t))
  if (!start && CAMINA.test(t) && !NO_CAMINA.test(t)) start = [null, 1, 'VERDE']
  if (!start && NO_CAMINA.test(t)) start = [null, 7, 'AMARILLO']
  if (color) {
    campos.triaje_ini = color[1]
    campos.paso_start = start && start[2] === color[1] ? start[1] : null
    entendido.push(`Color ${color[1].toLowerCase()}`)
  } else if (start) {
    campos.triaje_ini = start[2]
    campos.paso_start = start[1]
    entendido.push(`START paso ${start[1]}: ${start[2].toLowerCase()}`)
  }

  // Sexo y gestacion
  // "varon" suena igual que "baron": el reconocedor a veces lo escribe con b
  if (/\b(hombres?|varon(es)?|baron(es)?|masculino|chico|senor)\b/.test(t)) { campos.sexo = 'HOMBRE'; entendido.push('Hombre') }
  if (/\b(mujer(es)?|hembra|femenino|chica|senora|embarazada|gestante)\b/.test(t)) { campos.sexo = 'MUJER'; entendido.push('Mujer') }
  if (/\b(embarazada|gestante)\b/.test(t)) { campos.gestante = true; entendido.push('Gestante') }

  // Edad y grupo
  const mEdad = t.match(/\b(\d{1,3}) (?:anos|ano)\b/)
  if (mEdad && Number(mEdad[1]) <= 120) {
    campos.edad = String(Number(mEdad[1]))
    campos.grupo_edad = grupoPorEdad(Number(mEdad[1]))
    entendido.push(`${campos.edad} años`)
  }
  const grupos = [[/\b(bebe|lactante)\b/, 'BEBE'], [/\b(nino|nina)\b/, 'NINO'], [/\badulto\b/, 'ADULTO'], [/\b(anciano|anciana)\b/, 'ANCIANO']]
  const g = grupos.find(([re]) => re.test(t))
  if (g) { campos.grupo_edad = g[1]; entendido.push(g[1].toLowerCase()) }

  for (const [re, codigo] of ACTUACIONES) {
    if (re.test(t)) { actuaciones.push(codigo); entendido.push(codigo.toLowerCase().replaceAll('_', ' ')) }
  }

  return { campos, actuaciones, entendido, texto: t }
}

// Palabras que el motor debe esperar (sirve para limitar el vocabulario donde se pueda)
export const VOCABULARIO = [
  'tarjeta', 'numero', 'rojo', 'roja', 'amarillo', 'verde', 'azul', 'negro', 'exitus', 'prioridad',
  'camina', 'no', 'anda', 'respira', 'mas', 'de', 'pulso', 'radial', 'relleno', 'capilar', 'obedece', 'ordenes',
  'inconsciente', 'hombre', 'varon', 'mujer', 'hembra', 'embarazada', 'gestante', 'anos', 'bebe', 'nino', 'nina',
  'adulto', 'anciano', 'anciana', 'hemorragia', 'torniquete', 'via', 'aerea', 'guedel', 'insuflaciones',
  'analgesia', ...PALABRAS_NUMERO,
]
