import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, urlWebSocket } from '../api'
import { useSesion } from '../sesion'
import { ESTADO, TIPO_RECURSO, colorDe } from '../tarjeta/constantes'
import { avisoSalida, esEvacuacion } from '../tarjeta/evacuacion'
import LectorCodigo, { lectorDisponible } from '../componentes/LectorCodigo'
import Opciones from '../componentes/Opciones'

// Ventana para que el Responsable de Evacuacion confirme quien lo evacua y que sale
function ConfirmarSalida({ tarjeta, onCancelar, onHecho }) {
  const [recurso, setRecurso] = useState(tarjeta.tipo_recurso || '')
  const [indicativo, setIndicativo] = useState(tarjeta.traslada_por || '')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const c = colorDe(tarjeta.triaje)

  const confirmar = async () => {
    setEnviando(true)
    setError('')
    try {
      onHecho(await api(`tarjetas/${tarjeta.id}/salida/`, {
        metodo: 'POST', datos: { tipo_recurso: recurso, traslada_por: indicativo.trim() },
      }))
    } catch (e) {
      setError(e.message)
      setEnviando(false)
    }
  }

  return (
    <div className="modal-fondo" role="dialog" aria-modal="true" aria-labelledby="titulo-salida">
      <div className="modal">
        <h2 id="titulo-salida">Salida hacia el hospital</h2>
        <p className="modal-tarjeta">
          <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span>
          <strong>{tarjeta.num_t}</strong>
          {tarjeta.prioridad_evacuacion && <small>{tarjeta.prioridad_evacuacion}</small>}
        </p>
        {tarjeta.filiacion && <p>{tarjeta.filiacion}</p>}
        <p className="modal-destino">Hospital: <strong>{tarjeta.traslada_a_nombre}</strong></p>
        <p>¿Quién lo evacua?</p>
        <Opciones opciones={TIPO_RECURSO} valor={recurso} onChange={setRecurso} />
        <label>Indicativo<input value={indicativo} onChange={(e) => setIndicativo(e.target.value)} placeholder="UVI 12" /></label>
        {error && <p className="error">{error}</p>}
        <button className="principal" disabled={enviando || !recurso || !indicativo.trim()} onClick={confirmar}>
          {enviando ? 'Guardando…' : 'Confirmar salida hacia el hospital'}
        </button>
        <button className="secundario" disabled={enviando} onClick={onCancelar}>Cancelar</button>
      </div>
    </div>
  )
}

export default function BuscarTarjeta() {
  const { sesion } = useSesion()
  const navegar = useNavigate()
  const evacuacion = esEvacuacion(sesion.rol)
  const [num, setNum] = useState('')
  const [camara, setCamara] = useState(false)
  const [error, setError] = useState('')
  const [ok, setOk] = useState('')
  const [tarjetas, setTarjetas] = useState([])
  const [confirmando, setConfirmando] = useState(null)

  // El Responsable de Evacuacion solo ve las que ya tienen hospital y equipo asignados
  const ruta = evacuacion
    ? `eventos/${sesion.evento.id}/tarjetas/?estado=PENDIENTE_EVACUACION&asignadas=1`
    : `eventos/${sesion.evento.id}/tarjetas/?activas=1`
  const cargar = useCallback(() => { api(ruta).then(setTarjetas).catch(() => {}) }, [ruta])
  useEffect(() => { cargar() }, [cargar])

  // En evacuacion la lista cambia cuando otro equipo asigna un traslado: se refresca sola
  useEffect(() => {
    if (!evacuacion) return undefined
    let ws
    try {
      ws = new WebSocket(urlWebSocket(sesion.evento.id))
      ws.onmessage = () => cargar()
    } catch { /* sin tiempo real */ }
    return () => ws?.close()
  }, [evacuacion, sesion.evento.id, cargar])

  const abrir = useCallback((t) => {
    if (!evacuacion) { navegar(`/tarjeta/${t.id}`); return }
    const aviso = avisoSalida(t)
    if (aviso) { setError(`${t.num_t}: ${aviso}`); return }
    setOk('')
    setConfirmando(t)
  }, [evacuacion, navegar])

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
      <h2>{evacuacion ? `Pendientes de salida (${filtradas.length})` : `Víctimas activas (${filtradas.length})`}</h2>
      {evacuacion && filtradas.length === 0 && <p className="nota">No hay víctimas con evacuación asignada.</p>}
      <ul className="lista-tarjetas">
        {filtradas.map((t) => {
          const c = colorDe(t.triaje)
          const contenido = <>
            <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span>
            <strong>{t.num_t}</strong>
            <small>{evacuacion ? `${t.traslada_a_nombre} · ${t.traslada_por}` : ESTADO[t.estado_traslado]}</small>
          </>
          return (
            <li key={t.id}>
              {evacuacion
                ? <a href={`/tarjeta/${t.id}`} onClick={(e) => { e.preventDefault(); abrir(t) }}>{contenido}</a>
                : <Link to={`/tarjeta/${t.id}`}>{contenido}</Link>}
            </li>
          )
        })}
      </ul>
      {confirmando && <ConfirmarSalida tarjeta={confirmando} onCancelar={() => setConfirmando(null)} onHecho={salio} />}
    </div>
  )
}
