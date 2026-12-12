import { describe, expect, it } from 'vitest'
import { aDatos, esAdmin, inicial } from './administracion'

const campos = [
  { campo: 'username' }, { campo: 'password', tipo: 'clave' },
  { campo: 'rol', tipo: 'select', numero: true }, { campo: 'latitud', tipo: 'numero' },
  { campo: 'is_active', tipo: 'check' }, { campo: 'fecha', tipo: 'fecha' },
]

describe('formularios de administracion', () => {
  it('valores iniciales sin clave', () => {
    expect(inicial(campos, { username: 'ana', password: 'x', rol: 4, is_active: true }))
      .toEqual({ username: 'ana', password: '', rol: 4, latitud: '', is_active: true, fecha: '' })
    expect(inicial(campos).is_active).toBe(false)
  })
  it('convierte tipos y no manda la clave vacia al editar', () => {
    const v = { username: 'ana', password: '', rol: '4', latitud: '40.4', is_active: true, fecha: '' }
    expect(aDatos(campos, v, true)).toEqual({ username: 'ana', rol: 4, latitud: 40.4, is_active: true, fecha: null })
    expect(aDatos(campos, { ...v, rol: '', password: 'nueva' }, true)).toMatchObject({ rol: null, password: 'nueva' })
    expect(aDatos(campos, v, false)).toHaveProperty('password', '')
  })
  it('solo los administradores', () => {
    expect(esAdmin({ es_admin: true })).toBe(true)
    expect(esAdmin({ es_admin: false })).toBe(false)
    expect(esAdmin(null)).toBe(false)
  })
})
