import { useEffect, useRef, useState } from 'react'
import { useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { api, urlWebSocket } from '../api'
import { useSesion } from '../sesion'
import {
  ESTADO, PRIORIDAD_EVACUACION, PRIORIDAD_TRATAMIENTO, TIPO_RECURSO, colorDe, ACTUACIONES, GRUPO_EDAD,
} from '../tarjeta/constantes'
import Opciones from '../componentes/Opciones'
import SelectorColor from '../componentes/SelectorColor'
import { FASE, avisoPsa, pendienteDeSalida, puedeSolicitarTraslado, recursoSugerido } from '../tarjeta/evacuacion'
import { etiquetaHospital, evacuacionPorDefecto } from '../tarjeta/camas'
import { ambulanciaSugerida, ambulanciasElegibles } from '../tarjeta/noria'

const ACCIONES_POR_ESTADO = {
  TRIADO: ['retriaje', 'psa-in', 'alta-in-situ', 'exitus'],
  EN_PSA: ['retriaje', 'segundo-triaje', 'solicitar-traslado', 'alta-in-situ', 'exitus'],
  PENDIENTE_EVACUACION: ['retriaje', 'segundo-triaje', 'solicitar-traslado', 'salida', 'alta-in-situ', 'exitus'],
  EVACUADO: ['llegada-hospital'],
}
const NOMBRE_ACCION = {
  retriaje: 'Re-triaje', 'psa-in': 'Entrada en PSA', 'segundo-triaje': '2º triage', evacuacion: 'Asignar evacuación', 'solicitar-traslado': 'Solicitar traslado', salida: 'Salida hacia hospital',
  'llegada-hospital': 'Llegada al hospital', 'alta-in-situ': 'Alta in situ', exitus: 'Exitus',
}
const NOMBRE_HISTORIAL = {
  ALTA: 'Alta (1er triage)', RETRIAJE: 'Re-triaje', PSA_IN: 'Entrada PSA', SEGUNDO_TRIAJE: '2º triage',
  ASIGNAR_EVACUACION: 'Evacuación asignada', SOLICITAR_TRASLADO: 'Traslado solicitado', ASIGNAR_HOSPITAL: 'Hospital asignado (CCU)',
  ASIGNAR_AMBULANCIA: 'Ambulancia asignada', AMBULANCIA_A_PSA: 'Ambulancia hacia el PSA', PSA_OUT: 'Salida hacia hospital', LLEGADA_HOSPITAL: 'Llegada hospital', ALTA_IN_SITU: 'Alta in situ', EXITUS: 'Exitus', EDICION: 'Edición',
}
const hora = (iso) => (iso ? new Date(iso).toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' }) : '')
const nombreDe = (lista, codigo) => lista.find((x) => x.codigo === codigo)?.nombre || codigo

function Numero({ etiqueta, valor, onChange, min, max }) {
  return (
    <label className="numero">{etiqueta}
      <input type="number" inputMode="numeric" min={min} max={max} value={valor ?? ''}
        onChange={(e) => onChange(e.target.value === '' ? null : Number(e.target.value))} />
    </label>
  )
}

function FormularioAccion({ accion, tarjeta, catalogos, onHecho }) {
  const [d, setD] = useState(() => ({
    triaje: tarjeta.triaje,
    ...(accion === 'solicitar-traslado' ? { tipo_recurso: tarjeta.tipo_recurso || recursoSugerido(tarjeta.triaje) || undefined } : {}),
    // Asignar o confirmar la evacuacion parte de lo que ya estuviera asignado
    ...(['evacuacion', 'salida'].includes(accion)
      ? { traslada_a: tarjeta.traslada_a, tipo_recurso: tarjeta.tipo_recurso || undefined, traslada_por: tarjeta.traslada_por || undefined,
          ...(accion === 'evacuacion' && tarjeta.ambulancia?.estado === 'ASIGNADA' ? { ambulancia: tarjeta.ambulancia.id } : {}) }
      : {}),
  }))
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const cambiar = (c) => setD((x) => ({ ...x, ...c }))

  // Asignar evacuacion sin nada asignado: propone hospital y recurso segun el color (ver evacuacionPorDefecto)
  const propuesta = useRef(false)
  useEffect(() => {
    if (accion !== 'evacuacion' || tarjeta.traslada_a || propuesta.current || !catalogos.destinos.length) return
    propuesta.current = true
    setD((x) => {
      const p = { ...x, ...evacuacionPorDefecto(tarjeta.triaje, catalogos.destinos) }
      return { ...p, ambulancia: ambulanciaSugerida(catalogos.noria, p.tipo_recurso) }
    })
  }, [accion, tarjeta, catalogos.destinos, catalogos.noria])

  // Solo se asignan ambulancias que estan en la noria (o la que ya tenia esta victima sin salir)
  const actual = tarjeta.ambulancia?.estado === 'ASIGNADA' ? tarjeta.ambulancia : null
  const elegibles = ambulanciasElegibles(catalogos.noria, d.tipo_recurso, actual)
  const cambiarTipo = (tipo_recurso) => cambiar({ tipo_recurso, ambulancia: ambulanciaSugerida(catalogos.noria, tipo_recurso, actual) })

  // Con un solo PSA activo no hace falta elegirlo
  const psaUnico = accion === 'psa-in' && catalogos.psas.length === 1 ? catalogos.psas[0].id : null
  useEffect(() => { if (psaUnico) setD((x) => (x.psa ? x : { ...x, psa: psaUnico })) }, [psaUnico])

  const enviar = async (e) => {
    e.preventDefault()
    setEnviando(true)
    setError('')
    try {
      const t = await api(`tarjetas/${tarjeta.id}/${accion}/`, { metodo: 'POST', datos: d })
      onHecho(t)
    } catch (err) {
      setError(err.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form className="accion" onSubmit={enviar}>
      <h3>{NOMBRE_ACCION[accion]}</h3>
      {['retriaje', 'segundo-triaje'].includes(accion) && <SelectorColor valor={d.triaje} onChange={(triaje) => cambiar({ triaje })} />}
      {accion === 'psa-in' && <>
        <Opciones opciones={catalogos.psas.map((p) => ({ codigo: p.id, nombre: p.nombre }))} valor={d.psa} onChange={(psa) => cambiar({ psa })} />
        <label>Posición en PSA<input value={d.pos_psa || ''} onChange={(e) => cambiar({ pos_psa: e.target.value })} /></label>
        <label>Filiación (nombre)<input value={d.filiacion || tarjeta.filiacion || ''} onChange={(e) => cambiar({ filiacion: e.target.value })} /></label>
        <label>Teléfono familia<input type="tel" value={d.telefono_familia || ''} onChange={(e) => cambiar({ telefono_familia: e.target.value })} /></label>
      </>}
      {accion === 'segundo-triaje' && <>
        <p>Prioridad de tratamiento</p>
        <Opciones opciones={PRIORIDAD_TRATAMIENTO.map((p) => ({ codigo: p, nombre: p }))} valor={d.prioridad_tratamiento} onChange={(v) => cambiar({ prioridad_tratamiento: v })} />
        <p>Prioridad de evacuación</p>
        <Opciones opciones={PRIORIDAD_EVACUACION} valor={d.prioridad_evacuacion} onChange={(v) => cambiar({ prioridad_evacuacion: v })} />
        <div className="constantes">
          <Numero etiqueta="FR" valor={d.fr} onChange={(fr) => cambiar({ fr })} min={0} max={80} />
          <Numero etiqueta="SpO2" valor={d.spo2} onChange={(spo2) => cambiar({ spo2 })} min={0} max={100} />
          <Numero etiqueta="FC" valor={d.fc} onChange={(fc) => cambiar({ fc })} min={0} max={250} />
          <Numero etiqueta="TAS" valor={d.tas} onChange={(tas) => cambiar({ tas })} min={0} max={300} />
          <Numero etiqueta="TAD" valor={d.tad} onChange={(tad) => cambiar({ tad })} min={0} max={200} />
          <Numero etiqueta="GCS O" valor={d.gcs_o} onChange={(gcs_o) => cambiar({ gcs_o })} min={1} max={4} />
          <Numero etiqueta="GCS V" valor={d.gcs_v} onChange={(gcs_v) => cambiar({ gcs_v })} min={1} max={5} />
          <Numero etiqueta="GCS M" valor={d.gcs_m} onChange={(gcs_m) => cambiar({ gcs_m })} min={1} max={6} />
        </div>
        <label>Patología
          <select value={d.patologia || ''} onChange={(e) => cambiar({ patologia: e.target.value ? Number(e.target.value) : null })}>
            <option value="">—</option>
            {catalogos.patologias.map((p) => <option key={p.id} value={p.id}>{p.tipo}</option>)}
          </select>
        </label>
        <label>Diagnóstico<textarea rows="2" value={d.diagnostico || ''} onChange={(e) => cambiar({ diagnostico: e.target.value })} /></label>
        <label>Tratamiento<textarea rows="2" value={d.tratamiento || ''} onChange={(e) => cambiar({ tratamiento: e.target.value })} /></label>
        <label>Advertencias<input value={d.advertencias || ''} onChange={(e) => cambiar({ advertencias: e.target.value })} /></label>
      </>}
      {accion === 'solicitar-traslado' && <>
        <p>Recurso que necesita</p>
        <Opciones opciones={TIPO_RECURSO} valor={d.tipo_recurso} onChange={(tipo_recurso) => cambiar({ tipo_recurso })} />
        <label>Observaciones para el CCU<input value={d.observaciones || ''} onChange={(e) => cambiar({ observaciones: e.target.value })} maxLength={150} /></label>
        <p className="nota">El CCU asignará el hospital y el Responsable de Evacuación la ambulancia.</p>
      </>}
      {accion === 'salida' && <>
        <p className="modal-destino">Hospital: <strong>{tarjeta.traslada_a_nombre}</strong></p>
        <p>¿Quién lo evacua?</p>
        <Opciones opciones={TIPO_RECURSO} valor={d.tipo_recurso} onChange={(tipo_recurso) => cambiar({ tipo_recurso })} />
        <label>Indicativo<input value={d.traslada_por || ''} onChange={(e) => cambiar({ traslada_por: e.target.value })} /></label>
      </>}
      {accion === 'evacuacion' && <>
        <p>Hospital de destino</p>
        <Opciones opciones={catalogos.destinos.map((x) => ({ codigo: x.id, nombre: etiquetaHospital(x) }))} valor={d.traslada_a} onChange={(traslada_a) => cambiar({ traslada_a })} />
        <p>Recurso</p>
        <Opciones opciones={TIPO_RECURSO} valor={d.tipo_recurso} onChange={cambiarTipo} />
        <p>Ambulancia de la noria</p>
        {elegibles.length
          ? <Opciones opciones={elegibles.map((a) => ({ codigo: a.id, nombre: a.indicativo }))} valor={d.ambulancia} onChange={(ambulancia) => cambiar({ ambulancia })} />
          : <p className="aviso">{d.tipo_recurso ? `No hay ${d.tipo_recurso} libres en la noria.` : 'Elige el tipo de recurso.'}</p>}
      </>}
      {['alta-in-situ', 'exitus', 'llegada-hospital', 'retriaje'].includes(accion) && (
        <label>Observaciones<input value={d.observaciones || ''} onChange={(e) => cambiar({ observaciones: e.target.value })} maxLength={150} /></label>
      )}
      {error && <p className="error">{error}</p>}
      <button className="principal" disabled={enviando || (accion === 'evacuacion' && (!d.traslada_a || !d.ambulancia))
        || (accion === 'solicitar-traslado' && !d.tipo_recurso)}>
        {enviando ? 'Guardando…' : accion === 'salida' ? 'Confirmar salida hacia el hospital' : 'Confirmar'}
      </button>
    </form>
  )
}

export default function DetalleTarjeta() {
  const { id } = useParams()
  const { sesion } = useSesion()
  const navegar = useNavigate()
  const [params] = useSearchParams()
  // ?accion=psa-in: se llega desde "Llegada al PSA" y se abre directamente ese formulario
  const accionPedida = params.get('accion')
  const accionAbierta = useRef(false)
  const [t, setT] = useState(null)
  const [historial, setHistorial] = useState([])
  const [accion, setAccion] = useState(null)
  const [catalogos, setCatalogos] = useState({ psas: [], destinos: [], patologias: [], noria: [] })
  const [error, setError] = useState('')

  const cargar = () => Promise.all([api(`tarjetas/${id}/`), api(`tarjetas/${id}/historial/`)])
    .then(([tar, h]) => { setT(tar); setHistorial(h) })
    .catch((e) => setError(e.message))

  useEffect(() => { cargar() }, [id]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    Promise.all([api(`eventos/${sesion.evento.id}/psas/`), api('destinos/'), api('patologias/'),
      api(`eventos/${sesion.evento.id}/ambulancias/?estado=EN_NORIA`).catch(() => [])])
      .then(([psas, destinos, patologias, noria]) => setCatalogos({ psas: psas.filter((p) => p.activo), destinos, patologias, noria }))
      .catch(() => {})
  }, [sesion.evento.id])

  // Si otro equipo cambia esta tarjeta, se actualiza sola
  useEffect(() => {
    let ws
    try {
      ws = new WebSocket(urlWebSocket(sesion.evento.id))
      ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.tarjeta?.id === Number(id)) cargar() }
    } catch { /* sin tiempo real */ }
    return () => ws?.close()
  }, [id, sesion.evento.id]) // eslint-disable-line react-hooks/exhaustive-deps

  // La salida solo se ofrece cuando ya hay hospital y equipo asignados
  const acciones = t ? (ACCIONES_POR_ESTADO[t.estado_traslado] || [])
    .filter((a) => (a !== 'salida' || pendienteDeSalida(t)) && (a !== 'solicitar-traslado' || puedeSolicitarTraslado(t))) : []
  const accionPermitida = Boolean(accionPedida) && acciones.includes(accionPedida)

  useEffect(() => {
    if (t && !accionAbierta.current) {
      accionAbierta.current = true
      if (accionPermitida) setAccion(accionPedida)
    }
  }, [t, accionPermitida, accionPedida])

  const hecho = (nueva) => {
    if (accionPedida === 'psa-in' && accion === 'psa-in') {
      navegar('/buscar?accion=psa-in', { replace: true })  // siguiente victima
      return
    }
    // El Mando Asistencial, tras el alta in situ, vuelve a la lista de victimas de su PSA (su inicio)
    if (accion === 'alta-in-situ' && sesion.rol?.codigo === 'MANDO_ASISTENCIAL') {
      navegar('/', { replace: true })
      return
    }
    setT(nueva); setAccion(null); cargar()
  }

  if (error) return <p className="error">{error}</p>
  if (!t) return <p>Cargando…</p>
  const c = colorDe(t.triaje)

  return (
    <div className="tarjeta-form">
      {accionPedida === 'psa-in' && !acciones.includes('psa-in') && (
        <p className="aviso">{avisoPsa(t)}</p>
      )}
      <div className="ficha" style={{ borderColor: c.fondo }}>
        <div className="ficha-cabecera" style={{ background: c.fondo, color: c.texto }}>
          <strong>{t.num_t}</strong><span>{c.nombre} · {ESTADO[t.estado_traslado]}</span>
        </div>
        <dl>
          <dt>1er triage</dt><dd>{colorDe(t.triaje_ini).nombre}{t.paso_start ? ` (paso ${t.paso_start})` : ''} · {hora(t.hora_ini)}</dd>
          <dt>Víctima</dt><dd>{[t.sexo, nombreDe(GRUPO_EDAD, t.grupo_edad), t.edad && `${t.edad} años`, t.gestante && 'gestante'].filter(Boolean).join(' · ')}</dd>
          {t.actuaciones?.length > 0 && <><dt>Actuaciones</dt><dd>{t.actuaciones.map((a) => nombreDe(ACTUACIONES, a)).join(', ')}</dd></>}
          {t.filiacion && <><dt>Filiación</dt><dd>{t.filiacion}</dd></>}
          {t.psa_nombre && <><dt>PSA</dt><dd>{t.psa_nombre} {t.pos_psa} · {hora(t.psa_in)}</dd></>}
          {t.prioridad_tratamiento && <><dt>2º triage</dt><dd>{t.prioridad_tratamiento} / {t.prioridad_evacuacion}{t.gcs ? ` · GCS ${t.gcs}` : ''}</dd></>}
          {t.fase_evacuacion && <><dt>Traslado</dt><dd><span className="fase">{FASE[t.fase_evacuacion]}</span></dd></>}
          {t.traslada_a_nombre && <><dt>{t.fase_evacuacion ? 'Destino' : 'Traslado'}</dt><dd>{t.traslada_a_nombre} · {t.tipo_recurso} {t.traslada_por} · {hora(t.psa_out)}</dd></>}
        </dl>
      </div>

      {acciones.length > 0 && (
        <div className="opciones">
          {acciones.map((a) => (
            <button key={a} className={`opcion ${accion === a ? 'activa' : ''}`} onClick={() => setAccion(accion === a ? null : a)}>{NOMBRE_ACCION[a]}</button>
          ))}
        </div>
      )}
      {accion && <FormularioAccion key={accion} accion={accion} tarjeta={t} catalogos={catalogos}
        onHecho={hecho} />}

      <h2>Historial</h2>
      <ol className="historial">
        {historial.map((h) => (
          <li key={h.id}><time>{hora(h.hora)}</time> {NOMBRE_HISTORIAL[h.accion] || h.accion}
            {h.datos?.de && ` ${h.datos.de} → ${h.datos.a}`} <small>{h.usuario}{h.roll ? ` (${h.roll})` : ''}</small>
            {h.observaciones && <em> {h.observaciones}</em>}</li>
        ))}
      </ol>
    </div>
  )
}
