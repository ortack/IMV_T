import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { useSesion } from '../sesion'
import Opciones from '../componentes/Opciones'
import { useAlarma } from '../componentes/Alarma'
import { useEnVivo } from '../componentes/enVivo'
import { TIPO_RECURSO, colorDe } from '../tarjeta/constantes'
import { FASE } from '../tarjeta/evacuacion'
import { ambulanciaSugerida, ambulanciasElegibles, etiquetaAmbulancia } from '../tarjeta/noria'
import { ConfirmarSalida } from './BuscarTarjeta'

// Ventana para elegir la ambulancia (del tipo que pidio el Mando Asistencial, se puede cambiar): una libre en
// la noria o una que aun no ha salido del PSA y tiene plazas libres (lleva varios pacientes en el viaje)
function AsignarAmbulancia({ tarjeta, noria, onCancelar, onHecho }) {
  const [tipo, setTipo] = useState(tarjeta.tipo_recurso || 'SVB')
  const [ambulancia, setAmbulancia] = useState(() => ambulanciaSugerida(noria, tarjeta.tipo_recurso || 'SVB'))
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const c = colorDe(tarjeta.triaje)
  const elegibles = ambulanciasElegibles(noria, tipo)
  const cambiarTipo = (t) => { setTipo(t); setAmbulancia(ambulanciaSugerida(noria, t)) }

  const confirmar = async () => {
    setEnviando(true)
    setError('')
    try {
      onHecho(await api(`tarjetas/${tarjeta.id}/asignar-ambulancia/`, { metodo: 'POST', datos: { ambulancia } }))
    } catch (e) {
      setError(e.message)
      setEnviando(false)
    }
  }

  return (
    <div className="modal-fondo" role="dialog" aria-modal="true">
      <div className="modal">
        <h2>Asignar ambulancia</h2>
        <p className="modal-tarjeta">
          <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span>
          <strong>{tarjeta.num_t}</strong>
          {tarjeta.tipo_recurso && <small>Pide {tarjeta.tipo_recurso}</small>}
        </p>
        <p className="modal-destino">Hospital: <strong>{tarjeta.traslada_a_nombre}</strong></p>
        <Opciones opciones={TIPO_RECURSO} valor={tipo} onChange={cambiarTipo} />
        <p>Ambulancias con plaza</p>
        {elegibles.length
          ? <Opciones opciones={elegibles.map((a) => ({ codigo: a.id, nombre: etiquetaAmbulancia(a) }))} valor={ambulancia} onChange={setAmbulancia} />
          : <p className="aviso">No hay {tipo} con plazas libres.</p>}
        {error && <p className="error">{error}</p>}
        <button className="principal" disabled={enviando || !ambulancia} onClick={confirmar}>{enviando ? 'Guardando…' : 'Asignar ambulancia'}</button>
        <button className="secundario" disabled={enviando} onClick={onCancelar}>Cancelar</button>
      </div>
    </div>
  )
}

function Lista({ tarjetas, alarma, onAbrir, detalle }) {
  return (
    <ul className="lista-tarjetas">
      {tarjetas.map((t) => {
        const c = colorDe(t.triaje)
        return (
          <li key={t.id} className={alarma?.esNuevo(t.id) ? 'nuevo' : ''}>
            <a href={`/tarjeta/${t.id}`} onClick={(e) => { e.preventDefault(); onAbrir(t) }}>
              <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span>
              <strong>{t.num_t}</strong>
              <small>{detalle(t)}</small>
            </a>
          </li>
        )
      })}
    </ul>
  )
}

// Responsable de Evacuacion: asigna ambulancia a las victimas con hospital y confirma la salida
// cuando la ambulancia llega al PSA
export default function Evacuacion() {
  const { sesion } = useSesion()
  const eventoId = sesion.evento.id
  const [porAsignar, setPorAsignar] = useState([])
  const [porSalir, setPorSalir] = useState([])
  const [noria, setNoria] = useState([])
  const [abierta, setAbierta] = useState(null)
  const [ok, setOk] = useState('')

  const cargar = useCallback(() => {
    const viejas = (l) => [...l].reverse()
    api(`eventos/${eventoId}/tarjetas/?fase=HOSPITAL_ASIGNADO`).then((l) => setPorAsignar(viejas(l))).catch(() => {})
    api(`eventos/${eventoId}/tarjetas/?fase=AMBULANCIA_ASIGNADA,AMBULANCIA_EN_CAMINO`).then((l) => setPorSalir(viejas(l))).catch(() => {})
    api(`eventos/${eventoId}/ambulancias/?estado=EN_NORIA,ASIGNADA,HACIA_PSA`).then(setNoria).catch(() => {})
  }, [eventoId])
  useEffect(() => { cargar() }, [cargar])
  const vivo = useEnVivo(eventoId, (d) => { if (d.tarjeta || d.ambulancia) cargar() }, cargar)
  // Avisa cuando el CCU asigna hospital (hay que buscar ambulancia) y cuando una ambulancia sale hacia el PSA
  const enCamino = porSalir.filter((t) => t.fase_evacuacion === 'AMBULANCIA_EN_CAMINO')
  const alarma = useAlarma([...porAsignar, ...enCamino].map((t) => t.id))

  const abrir = (modo) => (t) => { alarma.visto(t.id); setAbierta({ modo, t }) }
  const hecho = (mensaje) => (t) => { setAbierta(null); setOk(mensaje(t)); cargar() }

  return (
    <div className="tarjeta-form">
      <div className="fila">
        <h1>Evacuación</h1>
        <span className={`conexion ${vivo ? 'on' : 'off'}`}>{vivo ? 'Tiempo real' : 'Reconectando…'}</span>
      </div>
      {alarma.aviso}
      {ok && <p className="ok">{ok}</p>}

      <h2>Asignar ambulancia ({porAsignar.length})</h2>
      <p className="nota">{noria.filter((a) => a.estado === 'EN_NORIA').length} ambulancias libres en la noria</p>
      {!porAsignar.length && <p className="nota">Ninguna víctima con hospital asignado esperando ambulancia.</p>}
      <Lista tarjetas={porAsignar} alarma={alarma} onAbrir={abrir('ambulancia')}
        detalle={(t) => [t.traslada_a_nombre, t.tipo_recurso && `pide ${t.tipo_recurso}`, t.psa_nombre].filter(Boolean).join(' · ')} />

      <h2>Pendientes de salida ({porSalir.length})</h2>
      {!porSalir.length && <p className="nota">Ninguna ambulancia asignada todavía.</p>}
      <Lista tarjetas={porSalir} alarma={alarma} onAbrir={abrir('salida')}
        detalle={(t) => `${t.traslada_a_nombre} · ${t.traslada_por} · ${FASE[t.fase_evacuacion] || ''}`} />

      <Link to="/buscar" className="secundario boton pequeno">Buscar cualquier tarjeta</Link>

      {abierta?.modo === 'ambulancia' && <AsignarAmbulancia tarjeta={abierta.t} noria={noria} onCancelar={() => setAbierta(null)}
        onHecho={hecho((t) => `${t.traslada_por} asignada a ${t.num_t}: avisado el Responsable de Noria`)} />}
      {abierta?.modo === 'salida' && <ConfirmarSalida tarjeta={abierta.t} onCancelar={() => setAbierta(null)}
        companeros={abierta.t.ambulancia ? porSalir.filter((x) => x.id !== abierta.t.id && x.ambulancia?.id === abierta.t.ambulancia.id) : []}
        ambulancia={noria.find((a) => a.id === abierta.t.ambulancia?.id) || null} esperando={porAsignar}
        onHecho={hecho((t) => `${t.traslada_por} ha salido hacia el hospital`)} />}
    </div>
  )
}
