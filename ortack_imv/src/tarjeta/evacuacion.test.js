import { describe, expect, it } from 'vitest'
import { avisoSalida, esEvacuacion, pendienteDeSalida } from './evacuacion'

const asignada = { estado_traslado: 'PENDIENTE_EVACUACION', traslada_a: 3, traslada_por: 'UVI 12' }

describe('salida hacia el hospital', () => {
  it('solo se confirma con hospital y equipo asignados', () => {
    expect(pendienteDeSalida(asignada)).toBe(true)
    expect(avisoSalida(asignada)).toBeNull()
    expect(pendienteDeSalida({ ...asignada, traslada_a: null })).toBe(false)
    expect(avisoSalida({ ...asignada, traslada_por: '' })).toBe('Esta tarjeta no tiene evacuación asignada')
    expect(avisoSalida({ estado_traslado: 'EN_PSA' })).toBe('Esta tarjeta no tiene evacuación asignada')
  })
  it('avisa si ya salio', () => {
    expect(avisoSalida({ ...asignada, estado_traslado: 'EVACUADO' })).toBe('Esta tarjeta ya salió hacia el hospital')
    expect(avisoSalida({ ...asignada, estado_traslado: 'EN_HOSPITAL' })).toBe('Esta tarjeta ya salió hacia el hospital')
  })
  it('modo evacuacion solo para el Responsable de Evacuacion', () => {
    expect(esEvacuacion({ codigo: 'RESPONSABLE_EVACUACION' })).toBe(true)
    expect(esEvacuacion({ codigo: 'MANDO_TRIAGE' })).toBe(false)
  })
})
