import { describe, expect, it } from 'vitest'
import vectores from '../../../radio/vectores_codec.json'
import {
  aHex, claveIdempotencia, codificar, decodificar, deHex, ErrorCodec, MAX_CARGA, metrosAPosicion, posicionAMetros,
} from './codec'

// Los mismos vectores se comprueban en radio/tests.py: Python y JS deben dar los mismos bytes
describe('vectores comunes con Python', () => {
  for (const v of vectores.validos) {
    it(`codifica: ${v.nombre}`, () => expect(aHex(codificar(v.mensaje))).toBe(v.hex))
    it(`decodifica: ${v.nombre}`, () => expect(decodificar(deHex(v.hex))).toEqual(v.decodificado))
    it(`ida y vuelta: ${v.nombre}`, () => expect(aHex(codificar(v.decodificado))).toBe(v.hex))
  }
  for (const v of vectores.invalidos) {
    it(`rechaza: ${v.nombre}`, () => expect(() => decodificar(deHex(v.hex))).toThrow(ErrorCodec))
  }
})

describe('validacion', () => {
  const base = { evento: 1, seq: 1, ts: 0 }
  it.each([
    { tipo: 'NADA', ...base },
    { tipo: 'ALTA', ref: '1', color: 'MORADO', ...base },
    { tipo: 'ALTA', ref: '', color: 'VERDE', ...base },
    { tipo: 'ALTA', ref: 'Ñ-1', color: 'VERDE', ...base },
    { tipo: 'ALTA', ref: 'X'.repeat(33), color: 'VERDE', ...base },
    { tipo: 'ALTA', ref: '1', color: 'VERDE', evento: 70000, seq: 1, ts: 0 },
    { tipo: 'ALTA', ref: '1', color: 'VERDE', pos: [40000, 0], ...base },
    { tipo: 'ALTA', ref: '1', color: 'VERDE', paso_start: 8, ...base },
    { tipo: 'ALTA', ref: '1', color: 'VERDE', actuaciones: ['BAILAR'], ...base },
    { tipo: 'ESTADO', ref: '1', estado: 'PERDIDO', ...base },
    { tipo: 'ALTA', ref: '1', color: 'VERDE', evento: true, seq: 1, ts: 0 },
  ])('no codifica %o', (m) => expect(() => codificar(m)).toThrow(ErrorCodec))

  it('rechaza mensajes que no caben en un paquete', () => {
    expect(() => codificar({ tipo: 'ACK_APP', ...base, seqs: Array.from({ length: MAX_CARGA }, (_, i) => i) }))
      .toThrow(ErrorCodec)
  })

  it('no corta un caracter por la mitad en el texto de alarma', () => {
    expect(decodificar(codificar({ tipo: 'ALARMA', ...base, texto: 'ñ'.repeat(30) })).texto).toBe('ñ'.repeat(20))
  })

  it('clave de idempotencia', () => {
    const m = decodificar(codificar({ tipo: 'ALTA', ref: '1', color: 'VERDE', ...base }))
    expect(claveIdempotencia(805725393, m)).toBe('805725393:1:1')
  })
})

describe('posicion', () => {
  it('ida y vuelta en metros', () => {
    const [lat0, lon0] = [40.4168, -3.7038]
    const [dx, dy] = posicionAMetros(40.418, -3.701, lat0, lon0)
    expect(Math.abs(dy - 133)).toBeLessThanOrEqual(1)
    expect(Math.abs(dx - 237)).toBeLessThanOrEqual(1)
    const [lat, lon] = metrosAPosicion(dx, dy, lat0, lon0)
    expect(posicionAMetros(lat, lon, lat0, lon0)).toEqual([dx, dy])
  })
  it('lejos se recorta', () => expect(posicionAMetros(41.5, -3.7038, 40.4168, -3.7038)[1]).toBe(32766))
})
