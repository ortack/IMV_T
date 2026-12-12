import { describe, expect, it } from 'vitest'
import { ambulanciaSugerida, ambulanciasElegibles, contarAmbulancias, fusionarAmbulancia } from './noria'

const noria = [
  { id: 1, indicativo: 'SVB 61', tipo_recurso: 'SVB', estado: 'EN_NORIA' },
  { id: 2, indicativo: 'UVI 51', tipo_recurso: 'SVA', estado: 'EN_NORIA' },
  { id: 3, indicativo: 'UVI 52', tipo_recurso: 'SVA', estado: 'EN_NORIA' },
]

describe('noria', () => {
  it('elige la ambulancia libre del tipo que mas lleva esperando', () => {
    expect(ambulanciaSugerida(noria, 'SVA')).toBe(2)
    expect(ambulanciaSugerida(noria, 'SVB')).toBe(1)
    expect(ambulanciaSugerida(noria, 'HELICOPTERO')).toBeNull()
  })
  it('la ya asignada a la victima sigue siendo elegible', () => {
    const actual = { id: 9, indicativo: 'UVI 9', tipo_recurso: 'SVA', estado: 'ASIGNADA' }
    expect(ambulanciasElegibles(noria, 'SVA', actual).map((a) => a.id)).toEqual([9, 2, 3])
    expect(ambulanciaSugerida(noria, 'SVB', actual)).toBe(1)
  })
  it('tiempo real y recuento', () => {
    const l = fusionarAmbulancia(noria, { ...noria[0], estado: 'ASIGNADA' })
    expect(l[0].estado).toBe('ASIGNADA')
    expect(fusionarAmbulancia(noria, { id: 4, estado: 'EN_NORIA' })).toHaveLength(4)
    expect(contarAmbulancias(l)).toEqual({ EN_NORIA: 2, ASIGNADA: 1, HACIA_PSA: 0, TRASLADANDO: 0 })
  })
})
