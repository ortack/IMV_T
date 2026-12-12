import { describe, expect, it } from 'vitest'
import { VACIO, aPeticion, faltan, reducir } from './formulario'

describe('formulario de alta', () => {
  it('aplica solo campos conocidos (entrada comun para dedos, lector y voz)', () => {
    const e = reducir(VACIO, { tipo: 'aplicar', campos: { num_t: '125', triaje_ini: 'ROJO', inventado: 1 } })
    expect(e.num_t).toBe('125')
    expect(e.triaje_ini).toBe('ROJO')
    expect(e.inventado).toBeUndefined()
  })
  it('alterna actuaciones', () => {
    let e = reducir(VACIO, { tipo: 'alternarActuacion', codigo: 'GUEDEL' })
    expect(e.actuaciones).toEqual(['GUEDEL'])
    e = reducir(e, { tipo: 'alternarActuacion', codigo: 'GUEDEL' })
    expect(e.actuaciones).toEqual([])
  })
  it('reiniciar conserva la posicion GPS', () => {
    const e = reducir({ ...VACIO, num_t: 'X', latitud: 40, longitud: -3 }, { tipo: 'reiniciar' })
    expect([e.num_t, e.latitud]).toEqual(['', 40])
  })
  it('indica lo que falta y prepara la peticion', () => {
    expect(faltan(VACIO)).toEqual(['número de tarjeta', 'color', 'sexo'])
    const p = aPeticion({ ...VACIO, num_t: ' tassica-2-1 ', triaje_ini: 'VERDE', sexo: 'MUJER', edad: '34' }, 3)
    expect(p).toMatchObject({ evento: 3, num_t: 'TASSICA-2-1', edad: 34 })
  })
})
