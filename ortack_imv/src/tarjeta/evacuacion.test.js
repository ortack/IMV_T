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

describe('llegada al PSA', () => {
  it('solo las que tienen el 1er triage', async () => {
    const { avisoPsa, pendienteDePsa } = await import('./evacuacion')
    expect(pendienteDePsa({ estado_traslado: 'TRIADO' })).toBe(true)
    expect(avisoPsa({ estado_traslado: 'TRIADO' })).toBeNull()
    expect(avisoPsa({ estado_traslado: 'EN_PSA' })).toBe('Esta víctima ya entró en el PSA')
    expect(avisoPsa({ estado_traslado: 'EVACUADO' })).toBe('Esta víctima ya entró en el PSA')
    expect(avisoPsa({ estado_traslado: 'EXITUS' })).toBe('Esta víctima no puede entrar en el PSA')
  })
})

describe('fases del traslado', () => {
  it('salida solo con ambulancia asignada o en camino', async () => {
    const { pendienteDeSalida, avisoSalida } = await import('./evacuacion')
    const base = { estado_traslado: 'PENDIENTE_EVACUACION', traslada_a: 3, traslada_por: 'UVI 1' }
    expect(pendienteDeSalida({ ...base, fase_evacuacion: 'AMBULANCIA_EN_CAMINO' })).toBe(true)
    expect(pendienteDeSalida({ ...base, fase_evacuacion: 'AMBULANCIA_ASIGNADA' })).toBe(true)
    expect(pendienteDeSalida({ ...base, traslada_por: '', fase_evacuacion: 'HOSPITAL_ASIGNADO' })).toBe(false)
    expect(avisoSalida({ estado_traslado: 'PENDIENTE_EVACUACION', fase_evacuacion: 'HOSPITAL_ASIGNADO', traslada_a: 3 }))
      .toBe('Esta tarjeta aún no tiene ambulancia asignada')
  })
  it('solicitar traslado y recurso sugerido', async () => {
    const { puedeSolicitarTraslado, recursoSugerido } = await import('./evacuacion')
    expect(puedeSolicitarTraslado({ estado_traslado: 'EN_PSA', fase_evacuacion: '' })).toBe(true)
    expect(puedeSolicitarTraslado({ estado_traslado: 'PENDIENTE_EVACUACION', fase_evacuacion: 'HOSPITAL_ASIGNADO' })).toBe(false)
    expect(puedeSolicitarTraslado({ estado_traslado: 'TRIADO', fase_evacuacion: '' })).toBe(false)
    expect([recursoSugerido('ROJO'), recursoSugerido('AZUL'), recursoSugerido('AMARILLO'), recursoSugerido('VERDE')])
      .toEqual(['SVA', 'SVA', 'SVB', null])
  })
})
