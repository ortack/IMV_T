import { describe, expect, it } from 'vitest'
import { nuevos } from './alarma'

describe('alarma', () => {
  it('la primera carga no avisa', () => {
    expect(nuevos(null, [1, 2])).toEqual([])
  })
  it('avisa solo de lo que entra', () => {
    expect(nuevos([1, 2], [2, 3, 4])).toEqual([3, 4])
    expect(nuevos([1, 2], [1])).toEqual([])
  })
})
