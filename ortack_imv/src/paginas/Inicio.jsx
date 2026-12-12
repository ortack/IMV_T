import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useSesion } from '../sesion'
import { colorDe, TRIAJE } from '../tarjeta/constantes'

export default function Inicio() {
  const { sesion, actualizar } = useSesion()
  const [eventos, setEventos] = useState([])
  const [roles, setRoles] = useState([])
  const [resumen, setResumen] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([api('eventos/'), api('roles/')])
      .then(([e, r]) => { setEventos(e); setRoles(r.filter((x) => x.codigo)) })
      .catch((e) => setError(e.message))
  }, [])

  useEffect(() => {
    if (sesion?.evento) api(`eventos/${sesion.evento.id}/resumen/`).then(setResumen).catch(() => {})
  }, [sesion?.evento])

  if (!sesion.evento || !sesion.rol) {
    return (
      <div className="tarjeta-form">
        <h2>Evento</h2>
        {error && <p className="error">{error}</p>}
        <div className="lista">
          {eventos.filter((e) => e.activo).map((e) => (
            <button key={e.id} className={`opcion ${sesion.evento?.id === e.id ? 'activa' : ''}`}
              onClick={() => actualizar({ evento: { id: e.id, nombre: e.nombre } })}>
              {e.nombre} <small>{e.lugar || ''}</small>
            </button>
          ))}
        </div>
        <h2>Mi función</h2>
        <div className="lista">
          {roles.map((r) => (
            <button key={r.id} className={`opcion ${sesion.rol?.id === r.id ? 'activa' : ''}`}
              disabled={!sesion.evento} onClick={() => actualizar({ rol: r })}>
              {r.nombre}
            </button>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="tarjeta-form">
      <Link to="/alta" className="principal boton">Nueva tarjeta (1er triage)</Link>
      <Link to="/buscar" className="secundario boton">Buscar tarjeta</Link>
      <Link to="/mando" className="secundario boton">Puesto de mando</Link>
      {resumen && (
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
      )}
      <button className="enlace" onClick={() => actualizar({ evento: null, rol: null })}>Cambiar evento o función</button>
    </div>
  )
}
