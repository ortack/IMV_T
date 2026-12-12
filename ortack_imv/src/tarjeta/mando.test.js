import { describe, expect, it } from 'vitest'
import { contar, fusionar, pendientes, porHospital } from './mando'

const T = [
  { id: 1, triaje: 'VERDE', estado_traslado: 'TRIADO', hora_ini: '2026-01-01T10:00:00Z' },
  { id: 2, triaje: 'ROJO', estado_traslado: 'EN_PSA', hora_ini: '2026-01-01T10:05:00Z' },
  { id: 3, triaje: 'ROJO', estado_traslado: 'TRIADO', hora_ini: '2026-01-01T10:01:00Z' },
  { id: 4, triaje: 'AMARILLO', estado_traslado: 'EVACUADO', traslada_a_nombre: 'H. La Paz', hora_ini: '2026-01-01T10:02:00Z' },
  { id: 5, triaje: 'ROJO', estado_traslado: 'EN_HOSPITAL', traslada_a_nombre: 'H. La Paz', hora_ini: '2026-01-01T10:02:00Z' },
]

describe('puesto de mando', () => {
  it('cuenta por color', () => expect(contar(T, 'triaje')).toEqual({ VERDE: 1, ROJO: 3, AMARILLO: 1 }))
  it('pendientes ordenados por prioridad y antiguedad', () => expect(pendientes(T).map((t) => t.id)).toEqual([3, 2, 1]))
  it('reparto por hospital', () => expect(porHospital(T)).toEqual([{ hospital: 'H. La Paz', total: 2, porTriaje: { AMARILLO: 1, ROJO: 1 } }]))
  it('fusiona actualizaciones', () => {
    expect(fusionar(T, { id: 1, triaje: 'ROJO' })[0].triaje).toBe('ROJO')
    expect(fusionar(T, { id: 9 })).toHaveLength(6)
  })
})
