import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useSesion } from '../sesion'
import { datosSesion } from '../tarjeta/entrada'
import { NIVELES, aDatos, inicial } from '../tarjeta/administracion'

// Ventana con el formulario de un registro (nuevo o existente)
function Formulario({ titulo, campos, valores, onGuardar, onCerrar }) {
  const [v, setV] = useState(() => inicial(campos, valores))
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const cambiar = (campo, valor) => setV((x) => ({ ...x, [campo]: valor }))

  const guardar = async (e) => {
    e.preventDefault()
    setEnviando(true)
    setError('')
    try {
      await onGuardar(aDatos(campos, v, Boolean(valores?.id)))
    } catch (err) {
      setError(err.message)
      setEnviando(false)
    }
  }

  return (
    <div className="modal-fondo" role="dialog" aria-modal="true">
      <form className="modal" onSubmit={guardar}>
        <h2>{titulo}</h2>
        {campos.map((c) => (
          c.tipo === 'check'
            ? <label key={c.campo} className="check"><input type="checkbox" checked={Boolean(v[c.campo])}
                onChange={(e) => cambiar(c.campo, e.target.checked)} /> {c.etiqueta}</label>
            : <label key={c.campo}>{c.etiqueta}
              {c.tipo === 'select'
                ? <select value={v[c.campo] ?? ''} onChange={(e) => cambiar(c.campo, e.target.value)}>
                    <option value="">—</option>
                    {c.opciones.map((o) => <option key={o.valor} value={o.valor}>{o.nombre}</option>)}
                  </select>
                : <input type={c.tipo === 'clave' ? 'password' : c.tipo === 'numero' ? 'number' : c.tipo === 'fecha' ? 'date' : 'text'}
                    step={c.tipo === 'numero' ? 'any' : undefined} value={v[c.campo] ?? ''}
                    placeholder={c.tipo === 'clave' && valores?.id ? 'Dejar vacío para no cambiarla' : ''}
                    autoComplete={c.tipo === 'clave' ? 'new-password' : 'off'}
                    onChange={(e) => cambiar(c.campo, e.target.value)} />}
            </label>
        ))}
        {error && <p className="error">{error}</p>}
        <button className="principal" disabled={enviando}>{enviando ? 'Guardando…' : 'Guardar'}</button>
        <button type="button" className="secundario" disabled={enviando} onClick={onCerrar}>Cancelar</button>
      </form>
    </div>
  )
}

// Tabla de un tipo de registro con alta y edicion
function Tabla({ titulo, ruta, consulta = '', columnas, campos, nuevo = {}, acciones, recargar }) {
  const [filas, setFilas] = useState([])
  const [editando, setEditando] = useState(null)
  const [error, setError] = useState('')

  const cargar = useCallback(() => {
    api(`admin/${ruta}/${consulta}`).then(setFilas).catch((e) => setError(e.message))
  }, [ruta, consulta])
  useEffect(() => { cargar() }, [cargar, recargar])

  const guardar = async (datos) => {
    if (editando.id) await api(`admin/${ruta}/${editando.id}/`, { metodo: 'PATCH', datos })
    else await api(`admin/${ruta}/`, { metodo: 'POST', datos: { ...nuevo, ...datos } })
    setEditando(null)
    cargar()
  }
  const accion = async (fn) => {
    setError('')
    try { await fn(); cargar() } catch (e) { setError(e.message) }
  }

  return (
    <section className="admin-seccion">
      <div className="fila">
        <h2>{titulo} ({filas.length})</h2>
        <button className="principal" onClick={() => setEditando({ ...nuevo })}>Nuevo</button>
      </div>
      {error && <p className="error">{error}</p>}
      <div className="tabla-scroll">
        <table className="tabla-admin">
          <thead><tr>{columnas.map((c) => <th key={c.etiqueta}>{c.etiqueta}</th>)}<th /></tr></thead>
          <tbody>
            {filas.map((f) => (
              <tr key={f.id} className={f.activo === false || f.is_active === false ? 'inactivo' : ''}>
                {columnas.map((c) => <td key={c.etiqueta}>{c.valor(f)}</td>)}
                <td className="acciones">
                  <button className="enlace" onClick={() => setEditando(f)}>Editar</button>
                  {acciones?.(f, accion)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {editando && <Formulario titulo={editando.id ? `Editar ${titulo.toLowerCase()}` : `Nuevo: ${titulo.toLowerCase()}`}
        campos={campos} valores={editando} onGuardar={guardar} onCerrar={() => setEditando(null)} />}
    </section>
  )
}

const si = (x) => (x ? 'Sí' : 'No')
const PESTANAS = ['Eventos', 'PSA', 'Usuarios', 'Hospitales', 'Ambulancias']
const TIPOS_RECURSO = [{ valor: 'SVA', nombre: 'SVA (UVI/VIR)' }, { valor: 'SVB', nombre: 'SVB' },
  { valor: 'HELICOPTERO', nombre: 'Helicóptero' }, { valor: 'OTRO', nombre: 'Otro' }]

export default function Administracion() {
  const { sesion, actualizar } = useSesion()
  const [pestana, setPestana] = useState('Eventos')
  const [eventos, setEventos] = useState([])
  const [eventoPsa, setEventoPsa] = useState(sesion.evento?.id || '')
  const [roles, setRoles] = useState([])
  const [psas, setPsas] = useState([])
  const [version, setVersion] = useState(0)

  useEffect(() => {
    api('admin/eventos/').then(setEventos).catch(() => {})
    api('roles/').then((r) => setRoles(r.filter((x) => x.codigo))).catch(() => {})
    api('admin/psas/').then(setPsas).catch(() => {})
  }, [version])

  // Si cambia el evento activo, la sesion propia se actualiza (las demas lo hacen al consultar /api/me/)
  const refrescarSesion = () => api('me/').then((me) => actualizar(datosSesion(me))).catch(() => {})
  const tras = (fn) => async () => { await fn(); setVersion((v) => v + 1); refrescarSesion() }

  const evento = eventos.find((e) => String(e.id) === String(eventoPsa))
  const nombreEvento = Object.fromEntries(eventos.map((e) => [e.id, e.nombre]))

  return (
    <div className="tarjeta-form admin">
      <div className="fila admin-cabecera">
        <h1>Administración</h1>
        <Link to="/mando" className="boton secundario pequeno">Volver al mapa</Link>
      </div>
      <div className="pestanas">
        {PESTANAS.map((p) => <button key={p} type="button" className={pestana === p ? 'activa' : ''} onClick={() => setPestana(p)}>{p}</button>)}
      </div>

      {pestana === 'Eventos' && (
        <Tabla titulo="Eventos" ruta="eventos" recargar={version}
          nuevo={{ activo: true, nivel: 1, latitud: 40.4168, longitud: -3.7038 }}
          columnas={[
            { etiqueta: 'Nombre', valor: (e) => e.nombre },
            { etiqueta: 'Código', valor: (e) => e.codigo },
            { etiqueta: 'Lugar', valor: (e) => e.lugar },
            { etiqueta: 'Nivel', valor: (e) => e.nivel },
            { etiqueta: 'Estado', valor: (e) => (e.activo ? <strong>Activo</strong> : e.hora_conclusion ? 'Concluido' : 'Inactivo') },
          ]}
          campos={[
            { campo: 'nombre', etiqueta: 'Nombre' }, { campo: 'codigo', etiqueta: 'Código' },
            { campo: 'descripcion', etiqueta: 'Descripción' }, { campo: 'lugar', etiqueta: 'Lugar' },
            { campo: 'fecha', etiqueta: 'Fecha', tipo: 'fecha' },
            { campo: 'nivel', etiqueta: 'Nivel', tipo: 'select', opciones: NIVELES, numero: true },
            { campo: 'latitud', etiqueta: 'Latitud', tipo: 'numero' }, { campo: 'longitud', etiqueta: 'Longitud', tipo: 'numero' },
            { campo: 'activo', etiqueta: 'Activo (al activarlo se desactivan los demás)', tipo: 'check' },
          ]}
          acciones={(e, accion) => <>
            {!e.activo && <button className="enlace" onClick={() => accion(tras(() => api(`admin/eventos/${e.id}/`, { metodo: 'PATCH', datos: { activo: true } })))}>Activar</button>}
            {e.activo && <button className="enlace" onClick={() => window.confirm(`¿Concluir el evento ${e.nombre}?`) && accion(tras(() => api(`admin/eventos/${e.id}/concluir/`, { metodo: 'POST' })))}>Concluir</button>}
          </>}
        />
      )}

      {pestana === 'PSA' && <>
        <label>Evento
          <select value={eventoPsa} onChange={(e) => setEventoPsa(e.target.value)}>
            {eventos.map((e) => <option key={e.id} value={e.id}>{e.nombre}{e.activo ? ' (activo)' : ''}</option>)}
          </select>
        </label>
        {evento && <Tabla titulo="PSA" ruta="psas" consulta={`?evento=${evento.id}`}
          nuevo={{ evento: evento.id, activo: true, latitud: evento.latitud, longitud: evento.longitud }}
          columnas={[
            { etiqueta: 'Nombre', valor: (p) => p.nombre }, { etiqueta: 'Código', valor: (p) => p.codigo },
            { etiqueta: 'Lugar', valor: (p) => p.lugar }, { etiqueta: 'Camas', valor: (p) => p.camas ?? '' },
            { etiqueta: 'GPS', valor: (p) => `${p.latitud}, ${p.longitud}` }, { etiqueta: 'Activo', valor: (p) => si(p.activo) },
          ]}
          campos={[
            { campo: 'nombre', etiqueta: 'Nombre' }, { campo: 'codigo', etiqueta: 'Código' },
            { campo: 'lugar', etiqueta: 'Lugar' }, { campo: 'descripcion', etiqueta: 'Descripción' },
            { campo: 'latitud', etiqueta: 'Latitud', tipo: 'numero' }, { campo: 'longitud', etiqueta: 'Longitud', tipo: 'numero' },
            { campo: 'camas', etiqueta: 'Camas', tipo: 'numero' },
            { campo: 'activo', etiqueta: 'Activo', tipo: 'check' },
          ]}
        />}
      </>}

      {pestana === 'Usuarios' && (
        <Tabla titulo="Usuarios" ruta="usuarios" recargar={version} nuevo={{ is_active: true }}
          columnas={[
            { etiqueta: 'Usuario', valor: (u) => u.username },
            { etiqueta: 'Nombre', valor: (u) => [u.first_name, u.last_name].filter(Boolean).join(' ') },
            { etiqueta: 'Función', valor: (u) => u.rol_nombre || <em>Sin función</em> },
            { etiqueta: 'PSA', valor: (u) => u.psa_nombre || '' },
            { etiqueta: 'Activo', valor: (u) => si(u.is_active) },
            { etiqueta: 'Admin', valor: (u) => si(u.is_staff) },
          ]}
          campos={[
            { campo: 'username', etiqueta: 'Usuario' }, { campo: 'first_name', etiqueta: 'Nombre' },
            { campo: 'last_name', etiqueta: 'Apellidos' }, { campo: 'password', etiqueta: 'Clave', tipo: 'clave' },
            { campo: 'rol', etiqueta: 'Función', tipo: 'select', opciones: roles.map((r) => ({ valor: r.id, nombre: r.nombre })), numero: true },
            { campo: 'psa', etiqueta: 'PSA', tipo: 'select', numero: true,
              opciones: psas.map((p) => ({ valor: p.id, nombre: `${p.nombre} · ${nombreEvento[p.evento] || ''}` })) },
            { campo: 'is_active', etiqueta: 'Activo', tipo: 'check' },
            { campo: 'is_staff', etiqueta: 'Administrador', tipo: 'check' },
          ]}
        />
      )}

      {pestana === 'Ambulancias' && (sesion.evento
        ? <Tabla titulo="Ambulancias" ruta="ambulancias" consulta={`?evento=${sesion.evento.id}`} nuevo={{ evento: sesion.evento.id }}
            columnas={[
              { etiqueta: 'Indicativo', valor: (a) => a.indicativo }, { etiqueta: 'Tipo', valor: (a) => a.tipo_recurso },
              { etiqueta: 'Estado', valor: (a) => a.estado }, { etiqueta: 'Tarjeta', valor: (a) => a.tarjeta_num || '' },
            ]}
            campos={[{ campo: 'indicativo', etiqueta: 'Indicativo' },
              { campo: 'tipo_recurso', etiqueta: 'Tipo', tipo: 'select', opciones: TIPOS_RECURSO }]}
          />
        : <p className="aviso">No hay evento activo.</p>)}

      {pestana === 'Hospitales' && (
        <Tabla titulo="Hospitales" ruta="destinos" nuevo={{ activo: true }}
          columnas={[
            { etiqueta: 'Hospital', valor: (d) => d.lugar }, { etiqueta: 'Camas', valor: (d) => d.camas ?? '' },
            { etiqueta: 'Camas UVI', valor: (d) => d.camas_uvi ?? '' },
            { etiqueta: 'GPS', valor: (d) => (d.latitud != null ? `${d.latitud}, ${d.longitud}` : <em>Sin GPS</em>) },
            { etiqueta: 'Activo', valor: (d) => si(d.activo) },
          ]}
          campos={[
            { campo: 'lugar', etiqueta: 'Hospital' },
            { campo: 'latitud', etiqueta: 'Latitud', tipo: 'numero' }, { campo: 'longitud', etiqueta: 'Longitud', tipo: 'numero' },
            { campo: 'camas', etiqueta: 'Camas', tipo: 'numero' }, { campo: 'camas_uvi', etiqueta: 'Camas UVI', tipo: 'numero' },
            { campo: 'activo', etiqueta: 'Activo', tipo: 'check' },
          ]}
        />
      )}
    </div>
  )
}
