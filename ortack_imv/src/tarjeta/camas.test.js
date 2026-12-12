import { describe, expect, it } from 'vitest'
import { etiquetaHospital, ocupacion, ocupacionPsa, tieneGps } from './camas'

describe('camas', () => {
  it('ocupacion del PSA', () => {
    expect(ocupacionPsa(16, 20)).toBe('16/20 camas')
    expect(ocupacionPsa(3, null)).toBe('3 víctimas')
  })
  it('camas libres del hospital', () => {
    expect(etiquetaHospital({ lugar: 'H. A', camas: 30, camas_uvi: 6, recibidos: 4, graves: 2 })).toBe('H. A · 26/30 camas · 4/6 UVI libres')
    expect(etiquetaHospital({ lugar: 'H. A', camas: 2, camas_uvi: 1, recibidos: 5, graves: 3 })).toBe('H. A · 0/2 camas · 0/1 UVI libres')
    expect(etiquetaHospital({ lugar: 'H. B', camas: null, camas_uvi: null })).toBe('H. B')
  })
  it('gps', () => {
    expect(tieneGps({ latitud: 40, longitud: -3 })).toBe(true)
    expect(tieneGps({ latitud: null, longitud: -3 })).toBe(false)
  })
  it('ocupacion en tiempo real', () => {
    const ts = [
      { psa: 1, estado_traslado: 'EN_PSA', triaje: 'ROJO' },
      { psa: 1, estado_traslado: 'PENDIENTE_EVACUACION', triaje: 'AMARILLO' },
      { psa: 1, estado_traslado: 'EVACUADO', triaje: 'ROJO', traslada_a: 7 },
      { psa: 1, estado_traslado: 'EN_HOSPITAL', triaje: 'AMARILLO', traslada_a: 7 },
      { psa: null, estado_traslado: 'TRIADO', triaje: 'VERDE' },
    ]
    const r = ocupacion([{ id: 1, camas: 20 }], [{ id: 7, lugar: 'H' }], ts)
    expect(r.psas[0].ocupadas).toBe(2)
    expect(r.destinos[0]).toMatchObject({ recibidos: 2, graves: 1 })
  })
})
