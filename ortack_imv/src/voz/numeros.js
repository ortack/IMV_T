// Convierte numeros dichos en castellano a cifras ("ciento veinticinco" -> 125).
// Los motores en linea suelen devolver cifras; los locales a veces devuelven palabras.
const UNIDADES = {
  cero: 0, un: 1, uno: 1, una: 1, dos: 2, tres: 3, cuatro: 4, cinco: 5, seis: 6, siete: 7, ocho: 8, nueve: 9,
  diez: 10, once: 11, doce: 12, trece: 13, catorce: 14, quince: 15, dieciseis: 16, diecisiete: 17,
  dieciocho: 18, diecinueve: 19, veinte: 20, veintiun: 21, veintiuno: 21, veintiuna: 21, veintidos: 22,
  veintitres: 23, veinticuatro: 24, veinticinco: 25, veintiseis: 26, veintisiete: 27, veintiocho: 28,
  veintinueve: 29,
}
const DECENAS = { treinta: 30, cuarenta: 40, cincuenta: 50, sesenta: 60, setenta: 70, ochenta: 80, noventa: 90 }
const CENTENAS = {
  cien: 100, ciento: 100, doscientos: 200, doscientas: 200, trescientos: 300, trescientas: 300,
  cuatrocientos: 400, cuatrocientas: 400, quinientos: 500, quinientas: 500, seiscientos: 600, seiscientas: 600,
  setecientos: 700, setecientas: 700, ochocientos: 800, ochocientas: 800, novecientos: 900, novecientas: 900,
}

export const PALABRAS_NUMERO = [...Object.keys(UNIDADES), ...Object.keys(DECENAS), ...Object.keys(CENTENAS), 'mil', 'y']

const esPalabraNumero = (p) => p in UNIDADES || p in DECENAS || p in CENTENAS || p === 'mil'

/** Sustituye cada secuencia de palabras numericas por su valor en cifras. */
export function palabrasACifras(texto) {
  const palabras = texto.split(/\s+/).filter(Boolean)
  const salida = []
  let i = 0
  while (i < palabras.length) {
    if (!esPalabraNumero(palabras[i])) { salida.push(palabras[i]); i++; continue }
    let total = 0
    let actual = 0
    while (i < palabras.length) {
      const p = palabras[i]
      if (p === 'y' && i + 1 < palabras.length && (palabras[i + 1] in UNIDADES) && actual % 10 === 0 && actual >= 30) { i++; continue }
      if (p in UNIDADES) actual += UNIDADES[p]
      else if (p in DECENAS) actual += DECENAS[p]
      else if (p in CENTENAS) actual += CENTENAS[p]
      else if (p === 'mil') { total += (actual || 1) * 1000; actual = 0 }
      else break
      i++
    }
    salida.push(String(total + actual))
  }
  return salida.join(' ')
}
