import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api, urlWebSocket } from '../api'
import { useSesion } from '../sesion'
import { ESTADO, TIPO_RECURSO, colorDe } from '../tarjeta/constantes'
import { FASE, avisoPsa, avisoSalida, esEvacuacion } from '../tarjeta/evacuacion'
import LectorCodigo, { lectorDisponible } from '../componentes/LectorCodigo'
import Opciones from '../componentes/Opciones'
import { ocupacionPsa } from '../tarjeta/camas'
import { candidatosParaLlenar } from '../tarjeta/noria'

const hora = (iso) => (iso ? new Date(iso).toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' }) : '')

// Ventana para que el Responsable de Evacuacion confirme quien lo evacua y que sale
// companeros: otros pacientes de la misma ambulancia que aun no han salido (salen todos juntos por defecto)
// ambulancia + esperando: si le quedan plazas, propone subir victimas que esperan ambulancia para el mismo hospital
export function ConfirmarSalida({ tarjeta, onCancelar, onHecho, companeros = [], ambulancia = null, esperando = [] }) {
  const [todos, setTodos] = useState(true)
  const { libres, candidatos } = candidatosParaLlenar(tarjeta, ambulancia, esperando)
  const [anadir, setAnadir] = useState(() => candidatos.slice(0, libres).map((t) => t.id))
  const cambiarAnadir = (id, si) => setAnadir((l) => (si ? (l.length < libres ? [...l, id] : l) : l.filter((x) => x !== id)))
  const [recurso, setRecurso] = useState(tarjeta.tipo_recurso || '')
  const [indicativo, setIndicativo] = useState(tarjeta.traslada_por || '')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const c = colorDe(tarjeta.triaje)

  // Esc cierra sin cambiar nada
  useEffect(() => {
    const tecla = (e) => { if (e.key === 'Escape' && !enviando) onCancelar() }
    window.addEventListener('keydown', tecla)
    return () => window.removeEventListener('keydown', tecla)
  }, [enviando, onCancelar])

  const confirmar = async (anadir) => {
    setEnviando(true)
    setError('')
    try {
      const datos = { tipo_recurso: recurso, traslada_por: indicativo.trim() }
      // primero se suben a la ambulancia las victimas propuestas y despues salen todos
      for (const id of anadir) await api(`tarjetas/${id}/asignar-ambulancia/`, { metodo: 'POST', datos: { ambulancia: ambulancia.id } })
      for (const id of [...(todos ? companeros.map((c) => c.id) : []), ...anadir]) {
        await api(`tarjetas/${id}/salida/`, { metodo: 'POST', datos })
      }
      onHecho(await api(`tarjetas/${tarjeta.id}/salida/`, { metodo: 'POST', datos }))
    } catch (e) {
      setError(e.message)
      setEnviando(false)
    }
  }

  return (
    <div className="modal-fondo" role="dialog" aria-modal="true" aria-labelledby="titulo-salida"
      onClick={(e) => { if (e.target === e.currentTarget && !enviando) onCancelar() }}>
      <div className="modal">
        <div className="fila">
          <h2 id="titulo-salida">Salida hacia el hospital</h2>
          <button className="cerrar" aria-label="Cerrar sin cambios" disabled={enviando} onClick={onCancelar}>✕</button>
        </div>
        <p className="modal-tarjeta">
          <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span>
          <strong>{tarjeta.num_t}</strong>
          {tarjeta.prioridad_evacuacion && <small>{tarjeta.prioridad_evacuacion}</small>}
        </p>
        {tarjeta.filiacion && <p>{tarjeta.filiacion}</p>}
        {companeros.length > 0 && (
          <label className="check"><input type="checkbox" checked={todos} onChange={(e) => setTodos(e.target.checked)} />
            Salen también los otros pacientes de {tarjeta.traslada_por}: {companeros.map((c) => `${c.num_t} → ${c.traslada_a_nombre}`).join(', ')}</label>
        )}
        <p className="modal-destino">Hospital: <strong>{tarjeta.traslada_a_nombre}</strong></p>
        {candidatos.length > 0 && (
          <div className="aviso">
            <p>Quedan {libres} {libres === 1 ? 'plaza libre' : 'plazas libres'} en {ambulancia.indicativo} y hay víctimas
              esperando ambulancia para {tarjeta.traslada_a_nombre}. ¿Las añades a este viaje?</p>
            {candidatos.map((t) => {
              const ct = colorDe(t.triaje)
              return (
                <label key={t.id} className="check">
                  <input type="checkbox" checked={anadir.includes(t.id)} disabled={!anadir.includes(t.id) && anadir.length >= libres}
                    onChange={(e) => cambiarAnadir(t.id, e.target.checked)} />
                  <span className="chip" style={{ background: ct.fondo, color: ct.texto }}>{ct.nombre}</span> {t.num_t}
                  {t.tipo_recurso && t.tipo_recurso !== ambulancia.tipo_recurso && <small> (pidió {t.tipo_recurso})</small>}
                </label>
              )
            })}
          </div>
        )}
        <p>¿Quién lo evacua?</p>
        <Opciones opciones={TIPO_RECURSO} valor={recurso} onChange={setRecurso} />
        <label>Indicativo<input value={indicativo} onChange={(e) => setIndicativo(e.target.value)} placeholder="UVI 12" /></label>
        {error && <p className="error">{error}</p>}
        <button className="principal" disabled={enviando || !recurso || !indicativo.trim()} onClick={() => confirmar(anadir)}>
          {(() => {
            const n = 1 + (todos ? companeros.length : 0) + anadir.length
            return enviando ? 'Guardando…' : anadir.length ? `Añadir ${anadir.length} y confirmar salida (${n} pacientes)`
              : n > 1 ? `Confirmar salida de los ${n} pacientes` : 'Confirmar salida hacia el hospital'
          })()}
        </button>
        {anadir.length > 0 && (
          <button className="secundario" disabled={enviando || !recurso || !indicativo.trim()} onClick={() => confirmar([])}>Confirmar salida sin añadirlos</button>
        )}
        <button className="secundario cancelar" disabled={enviando} onClick={onCancelar}>Cancelar (no cambia nada)</button>
      </div>
    </div>
  )
}

// modo="mi-psa": victimas que siguen en el PSA del usuario (Mando Medico del Area Asistencial)
export default function BuscarTarjeta({ modo } = {}) {
  const { sesion } = useSesion()
  const navegar = useNavigate()
  const [params] = useSearchParams()
  // ?accion=psa-in: "Llegada al PSA", solo victimas con el 1er triage; al elegir una se abre su entrada al PSA
  const miPsa = modo === 'mi-psa'
  const llegadaPsa = !miPsa && params.get('accion') === 'psa-in'
  const evacuacion = !miPsa && !llegadaPsa && esEvacuacion(sesion.rol)
  const [num, setNum] = useState('')
  const [camara, setCamara] = useState(false)
  const [error, setError] = useState('')
  const [ok, setOk] = useState('')
  const [tarjetas, setTarjetas] = useState([])
  const [confirmando, setConfirmando] = useState(null)

  // El Responsable de Evacuacion solo ve las que ya tienen hospital y equipo asignados
  const ruta = miPsa
    ? `eventos/${sesion.evento.id}/tarjetas/?en_psa=1${sesion.psa ? `&psa=${sesion.psa.id}` : ''}`
    : llegadaPsa
    ? `eventos/${sesion.evento.id}/tarjetas/?estado=TRIADO`
    : evacuacion
      ? `eventos/${sesion.evento.id}/tarjetas/?estado=PENDIENTE_EVACUACION&asignadas=1`
      : `eventos/${sesion.evento.id}/tarjetas/?activas=1`
  const cargar = useCallback(() => { api(ruta).then(setTarjetas).catch(() => {}) }, [ruta])
  useEffect(() => { cargar() }, [cargar])

  // Estas listas cambian cuando otros equipos registran victimas o asignan traslados: se refrescan solas
  const tiempoReal = evacuacion || llegadaPsa || miPsa
  useEffect(() => {
    if (!tiempoReal) return undefined
    let ws
    try {
      ws = new WebSocket(urlWebSocket(sesion.evento.id))
      ws.onmessage = () => cargar()
    } catch { /* sin tiempo real */ }
    return () => ws?.close()
  }, [tiempoReal, sesion.evento.id, cargar])

  const abrir = useCallback((t) => {
    if (llegadaPsa) {
      const aviso = avisoPsa(t)
      if (aviso) setError(`${t.num_t}: ${aviso}`)
      else navegar(`/tarjeta/${t.id}?accion=psa-in`)
      return
    }
    if (!evacuacion) { navegar(`/tarjeta/${t.id}`); return }
    const aviso = avisoSalida(t)
    if (aviso) { setError(`${t.num_t}: ${aviso}`); return }
    setOk('')
    setConfirmando(t)
  }, [llegadaPsa, evacuacion, navegar])

  const buscar = useCallback(async (valor) => {
    setError('')
    try {
      abrir(await api(`tarjetas/buscar/?evento=${sesion.evento.id}&num_t=${encodeURIComponent(valor.trim().toUpperCase())}`))
    } catch (e) {
      setError(e.status === 404 ? 'No existe esa tarjeta en este evento' : e.message)
    }
  }, [sesion.evento.id, abrir])

  const leido = useCallback((codigo) => { setCamara(false); setNum(codigo); buscar(codigo) }, [buscar])

  const salio = (t) => {
    setConfirmando(null)
    setNum('')
    setOk(`${t.num_t} ha salido hacia ${t.traslada_a_nombre} (${t.traslada_por})`)
    setTarjetas((lista) => lista.filter((x) => x.id !== t.id))
  }

  const filtradas = tarjetas.filter((t) => t.num_t.includes(num.trim().toUpperCase()))

  return (
    <div className="tarjeta-form">
      <form className="fila" onSubmit={(e) => { e.preventDefault(); buscar(num) }}>
        <input value={num} onChange={(e) => setNum(e.target.value)} placeholder="Número de tarjeta" autoCapitalize="characters" />
        <button className="principal">Buscar</button>
        {lectorDisponible() && <button type="button" className="secundario" onClick={() => setCamara(true)}>Escanear</button>}
      </form>
      {camara && <LectorCodigo onLeido={leido} onCerrar={() => setCamara(false)} />}
      {error && <p className="error">{error}</p>}
      {ok && <p className="ok">{ok}</p>}
      {miPsa && !sesion.psa && <p className="aviso">No tienes PSA asignado: se muestran todos. Pide al administrador que te asigne un PSA.</p>}
      <h2>{miPsa ? `${sesion.psa?.nombre || 'Todos los PSA'} · ${ocupacionPsa(tarjetas.length, sesion.psa?.camas)}`
        : llegadaPsa ? `Llegada al PSA (${filtradas.length})`
        : evacuacion ? `Pendientes de salida (${filtradas.length})` : `Víctimas activas (${filtradas.length})`}</h2>
      {miPsa && filtradas.length === 0 && <p className="nota">No hay víctimas en el PSA.</p>}
      {llegadaPsa && filtradas.length === 0 && <p className="nota">No hay víctimas pendientes de entrar en el PSA.</p>}
      {evacuacion && filtradas.length === 0 && <p className="nota">No hay víctimas con evacuación asignada.</p>}
      <ul className="lista-tarjetas">
        {filtradas.map((t) => {
          const c = colorDe(t.triaje)
          const contenido = <>
            <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span>
            <strong>{t.num_t}</strong>
            <small>{evacuacion ? `${t.traslada_a_nombre} · ${t.traslada_por}${t.ambulancia?.estado === 'HACIA_PSA' ? ' · en camino al PSA' : t.ambulancia?.estado === 'ASIGNADA' ? ' · avisando en noria' : ''}`
              : llegadaPsa ? `1er triage ${hora(t.hora_ini)}`
                : miPsa ? [t.pos_psa, FASE[t.fase_evacuacion] || ESTADO[t.estado_traslado]].filter(Boolean).join(' · ') : ESTADO[t.estado_traslado]}</small>
          </>
          return (
            <li key={t.id}>
              {evacuacion
                ? <a href={`/tarjeta/${t.id}`} onClick={(e) => { e.preventDefault(); abrir(t) }}>{contenido}</a>
                : <Link to={llegadaPsa ? `/tarjeta/${t.id}?accion=psa-in` : `/tarjeta/${t.id}`}>{contenido}</Link>}
            </li>
          )
        })}
      </ul>
      {confirmando && <ConfirmarSalida tarjeta={confirmando} onCancelar={() => setConfirmando(null)} onHecho={salio} />}
    </div>
  )
}
