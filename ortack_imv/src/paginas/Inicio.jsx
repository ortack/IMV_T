import { useEffect, useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { api } from '../api'
import { useSesion } from '../sesion'
import { colorDe, TRIAJE } from '../tarjeta/constantes'
import { datosSesion, entradaPendiente, marcarEntrada, rutaInicial } from '../tarjeta/entrada'
import BuscarTarjeta from './BuscarTarjeta'

export default function Inicio() {
  const { sesion, actualizar } = useSesion()
  const [resumen, setResumen] = useState(null)
  const [comprobado, setComprobado] = useState(false)
  const [error, setError] = useState('')

  // El evento activo y la funcion los decide el servidor: se refrescan al entrar
  useEffect(() => {
    api('me/')
      .then((me) => {
        const d = datosSesion(me)
        if (d.evento?.id !== sesion.evento?.id || d.rol?.id !== sesion.rol?.id || d.psa?.id !== sesion.psa?.id || d.psa?.camas !== sesion.psa?.camas
          || d.es_admin !== Boolean(sesion.es_admin)) actualizar(d)
      })
      .catch((e) => setError(e.message))
      .finally(() => setComprobado(true))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (sesion?.evento) api(`eventos/${sesion.evento.id}/resumen/`).then(setResumen).catch(() => {})
  }, [sesion?.evento])

  if (!comprobado && !(sesion.evento && sesion.rol)) return <div className="tarjeta-form"><p>Cargando…</p></div>

  if (!sesion.evento || !sesion.rol) {
    return (
      <div className="tarjeta-form">
        {error && <p className="error">{error}</p>}
        {!sesion.evento && <p className="aviso">No hay ningún evento activo. El administrador debe activar uno.</p>}
        {!sesion.rol && <p className="aviso">Tu usuario no tiene ninguna función asignada. Pide al administrador que te la asigne.</p>}
        <button className="secundario" onClick={() => window.location.reload()}>Volver a comprobar</button>
      </div>
    )
  }

  // Al abrir la app, cada funcion entra directamente en su pantalla (con la funcion ya
  // comprobada en el servidor, no la guardada en el navegador, que puede ser antigua)
  if (!comprobado) return <div className="tarjeta-form"><p>Cargando…</p></div>
  if (entradaPendiente()) {
    marcarEntrada()
    const ruta = rutaInicial(sesion.rol)
    if (ruta !== '/') return <Navigate to={ruta} replace />
  }

  const totales = resumen && (
    <div className="resumen">
      {TRIAJE.map((t) => {
        const c = colorDe(t.codigo)
        return (
          <div key={t.codigo} style={{ background: c.fondo, color: c.texto }}>
            <strong>{resumen.por_triaje[t.codigo] || 0}</strong>
            <small>{c.nombre}</small>
          </div>
        )
      })}
    </div>
  )

  // Mando Medico del Area Asistencial: totales arriba y directamente las victimas de su PSA
  if (sesion.rol?.codigo === 'MANDO_ASISTENCIAL') {
    return (
      <>
        <div className="tarjeta-form">
          {totales}
          <Link to="/mando" className="secundario boton pequeno">Puesto de mando</Link>
        </div>
        <BuscarTarjeta modo="mi-psa" />
      </>
    )
  }

  return (
    <div className="tarjeta-form">
      <Link to="/alta" className="principal boton">Nueva tarjeta (1er triage)</Link>
      <Link to="/buscar" className="secundario boton">Buscar tarjeta</Link>
      <Link to="/mando" className="secundario boton">Puesto de mando</Link>
      {totales}
    </div>
  )
}
