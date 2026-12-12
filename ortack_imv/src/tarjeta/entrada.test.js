import { describe, expect, it } from 'vitest'
import { datosSesion, rutaInicial } from './entrada'

describe('rutaInicial', () => {
  it('registro y filiacion entra en el alta de tarjeta', () => {
    expect(rutaInicial({ codigo: 'REGISTRO_FILIACION' })).toBe('/alta')
  })
  it('mando de triage entra en el alta de tarjeta', () => {
    expect(rutaInicial({ codigo: 'MANDO_TRIAGE' })).toBe('/alta')
  })
  it('entrada al PSA entra en el buscador de llegada al PSA', () => {
    expect(rutaInicial({ codigo: 'ENTRADA_PSA' })).toBe('/buscar?accion=psa-in')
  })
  it('responsable de evacuacion entra en el buscador', () => {
    expect(rutaInicial({ codigo: 'RESPONSABLE_EVACUACION' })).toBe('/evacuacion')
    expect(rutaInicial({ codigo: 'EGI_SCU' })).toBe('/ccu')
    expect(rutaInicial({ codigo: 'RESPONSABLE_NORIA' })).toBe('/noria')
  })
  it('el resto de funciones y sin funcion van al inicio', () => {
    expect(rutaInicial({ codigo: 'JEFE_DISPOSITIVO' })).toBe('/')
    expect(rutaInicial(null)).toBe('/')
  })
})

describe('datosSesion', () => {
  it('toma evento y funcion de /api/me/', () => {
    const me = { username: 'r', evento: { id: 1, nombre: 'Sim' }, rol: { id: 5, codigo: 'X', nombre: 'X' } }
    expect(datosSesion(me)).toEqual({ evento: me.evento, rol: me.rol, psa: null, es_admin: false })
    expect(datosSesion({ ...me, es_admin: true }).es_admin).toBe(true)
    expect(datosSesion({ ...me, psa: { id: 2, nombre: 'PSA 1' } }).psa).toEqual({ id: 2, nombre: 'PSA 1' })
    expect(datosSesion({})).toEqual({ evento: null, rol: null, psa: null, es_admin: false })
  })
})
