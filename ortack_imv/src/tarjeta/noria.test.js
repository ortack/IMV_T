import { describe, expect, it } from 'vitest'
import {
  ambulanciaSugerida, ambulanciasElegibles, contarAmbulancias, etiquetaAmbulancia, fusionarAmbulancia, plazasPorTipo, porAvisar,
} from './noria'

const p = (id, fase = 'AMBULANCIA_EN_CAMINO') => ({ id, num_t: `T-${id}`, fase_evacuacion: fase })
const lista = [
  { id: 1, indicativo: 'SVB 61', tipo_recurso: 'SVB', plazas: 2, estado: 'ASIGNADA', pacientes: [p(10, 'AMBULANCIA_ASIGNADA')] },
  { id: 2, indicativo: 'UVI 51', tipo_recurso: 'SVA', plazas: 1, estado: 'EN_NORIA', pacientes: [] },
  { id: 3, indicativo: 'UVI 52', tipo_recurso: 'SVA', plazas: 1, estado: 'HACIA_PSA', pacientes: [p(11)] },
  { id: 4, indicativo: 'SVB 62', tipo_recurso: 'SVB', plazas: 2, estado: 'EN_NORIA', pacientes: [] },
  { id: 5, indicativo: 'SVB 63', tipo_recurso: 'SVB', plazas: 2, estado: 'TRASLADANDO', pacientes: [] },
]

describe('noria', () => {
  it('plazas por defecto', () => {
    expect([plazasPorTipo('SVB'), plazasPorTipo('SVA'), plazasPorTipo('HELICOPTERO')]).toEqual([2, 1, 1])
  })
  it('elegibles: con plaza y sin salir; primero las libres en noria', () => {
    expect(ambulanciasElegibles(lista, 'SVB').map((a) => a.id)).toEqual([4, 1])
    expect(ambulanciasElegibles(lista, 'SVA').map((a) => a.id)).toEqual([2])  // UVI 52 llena
    expect(ambulanciaSugerida(lista, 'SVB')).toBe(4)
    expect(ambulanciaSugerida(lista, 'HELICOPTERO')).toBeNull()
  })
  it('la que ya lleva a esta victima sigue siendo elegible aunque este llena', () => {
    expect(ambulanciasElegibles(lista, 'SVA', lista[2]).map((a) => a.id)).toEqual([2, 3])
  })
  it('etiqueta con plazas ocupadas', () => {
    expect(etiquetaAmbulancia(lista[0])).toBe('SVB 61 · 1/2 plazas ocupadas')
    expect(etiquetaAmbulancia(lista[3])).toBe('SVB 62 · 2 plazas')
    expect(etiquetaAmbulancia(lista[2])).toBe('UVI 52 · 1/1 plazas ocupadas · en camino')
  })
  it('pacientes por avisar, tiempo real y recuento', () => {
    expect(porAvisar(lista[0]).map((x) => x.id)).toEqual([10])
    expect(porAvisar(lista[2])).toEqual([])
    const l = fusionarAmbulancia(lista, { ...lista[1], estado: 'ASIGNADA' })
    expect(l[1].estado).toBe('ASIGNADA')
    expect(fusionarAmbulancia(lista, { id: 9, estado: 'EN_NORIA' })).toHaveLength(6)
    expect(contarAmbulancias(lista)).toEqual({ EN_NORIA: 2, ASIGNADA: 1, HACIA_PSA: 1, TRASLADANDO: 1 })
  })
})
