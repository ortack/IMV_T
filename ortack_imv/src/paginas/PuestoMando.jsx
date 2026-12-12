import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, urlWebSocket } from '../api'
import { useSesion } from '../sesion'
import { ESTADO, TRIAJE, colorDe } from '../tarjeta/constantes'
import { contar, fusionar, minutosDesde, pendientes, porHospital } from '../tarjeta/mando'
import Mapa from '../componentes/Mapa'
import { ocupacion } from '../tarjeta/camas'
import { ESTADO_AMBULANCIA, contarAmbulancias, fusionarAmbulancia } from '../tarjeta/noria'
import { FASE } from '../tarjeta/evacuacion'

const hora = (iso) => (iso ? new Date(iso).toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' }) : '')

// Vista para el PC del puesto de mando: todo el evento de un vistazo y en tiempo real.
export default function PuestoMando() {
  const { sesion } = useSesion()
  const navegar = useNavigate()
  const eventoId = sesion.evento.id
  const [evento, setEvento] = useState(null)
  const [tarjetas, setTarjetas] = useState([])
  const [psas, setPsas] = useState([])
  const [destinos, setDestinos] = useState([])
  const [ambulancias, setAmbulancias] = useState([])
  const [vivo, setVivo] = useState(false)
  const [filtro, setFiltro] = useState(null)
  const [, setReloj] = useState(0)

  const cargar = useCallback(() => {
    api(`eventos/${eventoId}/tarjetas/`).then(setTarjetas).catch(() => {})
  }, [eventoId])

  useEffect(() => {
    api(`eventos/${eventoId}/`).then(setEvento).catch(() => {})
    api(`eventos/${eventoId}/psas/`).then(setPsas).catch(() => {})
    api(`destinos/?evento=${eventoId}`).then(setDestinos).catch(() => {})
    api(`eventos/${eventoId}/ambulancias/`).then(setAmbulancias).catch(() => {})
    cargar()
    const t = setInterval(() => setReloj((x) => x + 1), 30000) // refresca los minutos de espera
    return () => clearInterval(t)
  }, [eventoId, cargar])

  // Tiempo real con reconexion automatica
  useEffect(() => {
    let ws
    let reintento
    let cerrado = false
    const conectar = () => {
      ws = new WebSocket(urlWebSocket(eventoId))
      ws.onopen = () => { setVivo(true); cargar() }
      ws.onmessage = (m) => {
        const d = JSON.parse(m.data)
        if (d.tarjeta) setTarjetas((ts) => fusionar(ts, d.tarjeta))
        if (d.ambulancia) setAmbulancias((l) => fusionarAmbulancia(l, d.ambulancia))
      }
      ws.onclose = () => {
        setVivo(false)
        if (!cerrado) reintento = setTimeout(conectar, 3000)
      }
    }
    conectar()
    return () => { cerrado = true; clearTimeout(reintento); ws?.close() }
  }, [eventoId, cargar])

  const porTriaje = useMemo(() => contar(tarjetas, 'triaje'), [tarjetas])
  const enMapa = useMemo(() => ocupacion(psas, destinos, tarjetas), [psas, destinos, tarjetas])
  const porEstado = useMemo(() => contar(tarjetas, 'estado_traslado'), [tarjetas])
  const enLugar = useMemo(() => pendientes(tarjetas), [tarjetas])
  const hospitales = useMemo(() => porHospital(tarjetas), [tarjetas])
  const lista = filtro ? enLugar.filter((t) => t.triaje === filtro) : enLugar
  const seleccionar = useCallback((t) => navegar(`/tarjeta/${t.id}`), [navegar])

  return (
    <div className="mando">
      <div className="mando-cabecera">
        <h1>{evento?.nombre || sesion.evento.nombre}</h1>
        <span>{evento?.lugar}{evento ? ` · Nivel ${evento.nivel}` : ''}</span>
        <span className={`conexion ${vivo ? 'on' : 'off'}`}>{vivo ? 'Tiempo real' : 'Reconectando…'}</span>
        {sesion.es_admin && <Link to="/administracion" className="boton secundario pequeno mando-admin">Admin</Link>}
      </div>

      <div className="mando-contadores">
        <div className="total"><strong>{tarjetas.length}</strong><small>Víctimas</small></div>
        {TRIAJE.map((t) => (
          <button key={t.codigo} className={`contador ${filtro === t.codigo ? 'activo' : ''}`}
            style={{ background: t.fondo, color: t.texto }} onClick={() => setFiltro(filtro === t.codigo ? null : t.codigo)}>
            <strong>{porTriaje[t.codigo] || 0}</strong><small>{t.nombre} · {t.prioridad}</small>
          </button>
        ))}
      </div>
      <p className="mando-noria">Traslados: {Object.entries(FASE).map(([f, nombre]) => `${nombre} ${tarjetas.filter((t) => t.fase_evacuacion === f).length}`).join(' · ')}
        {` · Evacuados ${tarjetas.filter((t) => ['EVACUADO', 'EN_HOSPITAL'].includes(t.estado_traslado)).length}`}</p>
      <p className="mando-noria">Ambulancias: {Object.entries(contarAmbulancias(ambulancias))
        .map(([e, n]) => `${ESTADO_AMBULANCIA[e].replace(': avisar', '')} ${n}`).join(' · ')}
        {(() => {
          const enUso = ambulancias.filter((a) => ['ASIGNADA', 'HACIA_PSA'].includes(a.estado))
          return enUso.length ? ` · Plazas ocupadas ${enUso.reduce((n, a) => n + (a.pacientes?.length || 0), 0)}/${enUso.reduce((n, a) => n + a.plazas, 0)}` : ''
        })()}</p>
      <div className="mando-estados">
        {Object.entries(ESTADO).map(([codigo, nombre]) => (
          <span key={codigo}><strong>{porEstado[codigo] || 0}</strong> {nombre}</span>
        ))}
      </div>

      <div className="mando-cuerpo">
        <Mapa centro={evento} tarjetas={tarjetas.filter((t) => !['EVACUADO', 'EN_HOSPITAL'].includes(t.estado_traslado))}
          psas={enMapa.psas} hospitales={enMapa.destinos} onSeleccionar={seleccionar} />

        <section>
          <h2>En el lugar ({lista.length}){filtro && <button className="enlace" onClick={() => setFiltro(null)}>ver todos</button>}</h2>
          <table className="tabla">
            <thead><tr><th>Tarjeta</th><th>Color</th><th>Estado</th><th>Prior.</th><th>Espera</th></tr></thead>
            <tbody>
              {lista.map((t) => {
                const c = colorDe(t.triaje)
                const min = minutosDesde(t.hora_ini)
                return (
                  <tr key={t.id} onClick={() => seleccionar(t)}>
                    <td><Link to={`/tarjeta/${t.id}`}>{t.num_t}</Link></td>
                    <td><span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span></td>
                    <td>{ESTADO[t.estado_traslado]}{t.psa_nombre ? ` · ${t.psa_nombre}` : ''}</td>
                    <td>{t.prioridad_evacuacion || ''}</td>
                    <td className={min > 30 && ['ROJO', 'AMARILLO'].includes(t.triaje) ? 'alerta' : ''}>{min} min</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </section>
      </div>

      <div className="mando-cuerpo">
        <section>
          <h2>Hospitales</h2>
          <table className="tabla">
            <thead><tr><th>Hospital</th><th>Total</th>{TRIAJE.slice(0, 4).map((t) => <th key={t.codigo}>{t.nombre}</th>)}</tr></thead>
            <tbody>
              {hospitales.map((h) => (
                <tr key={h.hospital}><td>{h.hospital}</td><td><strong>{h.total}</strong></td>
                  {TRIAJE.slice(0, 4).map((t) => <td key={t.codigo}>{h.porTriaje[t.codigo] || ''}</td>)}</tr>
              ))}
              {!hospitales.length && <tr><td colSpan="6">Sin evacuaciones todavía</td></tr>}
            </tbody>
          </table>
        </section>
        <section>
          <h2>Últimas evacuaciones</h2>
          <table className="tabla">
            <thead><tr><th>Hora</th><th>Tarjeta</th><th>Color</th><th>Destino</th><th>Recurso</th></tr></thead>
            <tbody>
              {tarjetas.filter((t) => t.psa_out).sort((a, b) => new Date(b.psa_out) - new Date(a.psa_out)).slice(0, 15).map((t) => {
                const c = colorDe(t.triaje)
                return (
                  <tr key={t.id} onClick={() => seleccionar(t)}>
                    <td>{hora(t.psa_out)}</td><td>{t.num_t}</td>
                    <td><span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span></td>
                    <td>{t.traslada_a_nombre}{t.estado_traslado === 'EN_HOSPITAL' ? ' ✓' : ''}</td>
                    <td>{t.tipo_recurso} {t.traslada_por}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </section>
      </div>
    </div>
  )
}
