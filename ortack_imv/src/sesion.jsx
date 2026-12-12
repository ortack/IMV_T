import { createContext, useContext, useState } from 'react'
import { sesion as almacen } from './api'

const Ctx = createContext(null)

export function ProveedorSesion({ children }) {
  const [s, setS] = useState(() => almacen.leer())
  const actualizar = (cambios) => {
    const nueva = cambios === null ? null : { ...(s || {}), ...cambios }
    nueva ? almacen.guardar(nueva) : almacen.borrar()
    setS(nueva)
  }
  return <Ctx.Provider value={{ sesion: s, actualizar }}>{children}</Ctx.Provider>
}

export const useSesion = () => useContext(Ctx)
