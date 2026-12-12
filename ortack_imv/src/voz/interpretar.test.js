import { describe, expect, it } from 'vitest'
import { interpretar } from './interpretar'
import { palabrasACifras } from './numeros'

describe('numeros en palabras', () => {
  it.each([
    ['ciento veinticinco', '125'], ['cuarenta y dos', '42'], ['dos mil trece', '2013'], ['siete', '7'],
    ['tarjeta trescientos uno rojo', 'tarjeta 301 rojo'], ['ochenta anos', '80 anos'],
  ])('%s -> %s', (a, b) => expect(palabrasACifras(a)).toBe(b))
})

describe('interpretar dictado', () => {
  it('frase completa con color explicito', () => {
    const r = interpretar('Tarjeta 125, rojo, varón, 40 años, hemorragia')
    expect(r.campos).toMatchObject({ num_t: 'TASSICA-2-0125', triaje_ini: 'ROJO', sexo: 'HOMBRE', edad: '40', grupo_edad: 'ADULTO' })
    expect(r.actuaciones).toEqual(['CONTROL_HEMORRAGIAS'])
  })
  it('numeros en palabras (motor local)', () => {
    const r = interpretar('tarjeta ciento veinticinco amarillo mujer ochenta años')
    expect(r.campos).toMatchObject({ num_t: 'TASSICA-2-0125', triaje_ini: 'AMARILLO', sexo: 'MUJER', grupo_edad: 'ANCIANO' })
  })
  it('deduce el color con los criterios START', () => {
    expect(interpretar('no camina respira más de treinta').campos).toMatchObject({ triaje_ini: 'ROJO', paso_start: 4 })
    expect(interpretar('no camina sin pulso radial').campos).toMatchObject({ triaje_ini: 'ROJO', paso_start: 5 })
    expect(interpretar('no camina no obedece órdenes').campos).toMatchObject({ triaje_ini: 'ROJO', paso_start: 6 })
    expect(interpretar('no respira').campos).toMatchObject({ triaje_ini: 'NEGRO', paso_start: 2 })
    expect(interpretar('camina').campos).toMatchObject({ triaje_ini: 'VERDE', paso_start: 1 })
    expect(interpretar('no camina').campos).toMatchObject({ triaje_ini: 'AMARILLO', paso_start: 7 })
  })
  it('prioridad por numero', () => {
    expect(interpretar('prioridad cero').campos.triaje_ini).toBe('AZUL')
    expect(interpretar('prioridad uno').campos.triaje_ini).toBe('ROJO')
  })
  it('varon equivale a hombre, con o sin tilde y aunque se transcriba con b', () => {
    expect(interpretar('varón de 45 años').campos).toMatchObject({ sexo: 'HOMBRE', edad: '45', grupo_edad: 'ADULTO' })
    for (const f of ['varon', 'Varón, rojo', 'barón amarillo', 'hombre', 'masculino']) {
      expect(interpretar(f).campos.sexo).toBe('HOMBRE')
    }
  })

  it('mujer, hembra, señora y femenino son mujer', () => {
    for (const f of ['mujer', 'hembra', 'señora', 'femenino']) expect(interpretar(f).campos.sexo).toBe('MUJER')
  })

  it('gestante implica mujer', () => {
    expect(interpretar('embarazada amarillo').campos).toMatchObject({ sexo: 'MUJER', gestante: true })
  })
  it('niño y actuaciones', () => {
    const r = interpretar('niña rojo guedel insuflaciones')
    expect(r.campos.grupo_edad).toBe('NINO')
    expect(r.actuaciones).toEqual(['INSUFLACIONES_NINO', 'GUEDEL'])
  })
  it('no inventa nada si no entiende', () => {
    const r = interpretar('hola qué tal')
    expect(r.campos).toEqual({})
    expect(r.entendido).toEqual([])
  })
})
