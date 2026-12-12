import { describe, expect, it } from 'vitest'
import { evaluarStart } from './start'

describe('START de la tarjeta', () => {
  it('camina -> verde (paso 1)', () => expect(evaluarStart({ 1: true })).toEqual({ paso: 1, color: 'VERDE' }))
  it('no respira -> negro (paso 2)', () => expect(evaluarStart({ 1: false, 2: true })).toEqual({ paso: 2, color: 'NEGRO' }))
  it('personal no medico salta el paso 3', () => expect(evaluarStart({ 1: false, 2: false }).siguiente.paso).toBe(4))
  it('medico pregunta el paso 3 -> azul', () => {
    expect(evaluarStart({ 1: false, 2: false }, true).siguiente.paso).toBe(3)
    expect(evaluarStart({ 1: false, 2: false, 3: true }, true)).toEqual({ paso: 3, color: 'AZUL' })
  })
  it('FR > 30 -> rojo (paso 4)', () => expect(evaluarStart({ 1: false, 2: false, 4: true }).color).toBe('ROJO'))
  it('no obedece -> rojo (paso 6)', () => expect(evaluarStart({ 1: false, 2: false, 4: false, 5: false, 6: true })).toEqual({ paso: 6, color: 'ROJO' }))
  it('resto -> amarillo (paso 7)', () => expect(evaluarStart({ 1: false, 2: false, 4: false, 5: false, 6: false })).toEqual({ paso: 7, color: 'AMARILLO' }))
})
