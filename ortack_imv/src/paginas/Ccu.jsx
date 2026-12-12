import { useCallback, useEffect, useState } from 'react'
import { api } from '../api'
import { useSesion } from '../sesion'
import Opciones from '../componentes/Opciones'
import { useAlarma } from '../componentes/Alarma'
import { useEnVivo } from '../componentes/enVivo'
import { colorDe } from '../tarjeta/constantes'
import { etiquetaHospital, evacuacionPorDefecto } from '../tarjeta/camas'

// Ventana del CCU para elegir el hospital (propone el de mas UVI libres para rojo/azul y mas camas para amarillo)
function AsignarHospital({ tarjeta, destinos, onCancelar, onHecho }) {
  const [hospital, setHospital] = useState(() => evacuacionPorDefecto(tarjeta.triaje, destinos).traslada_a ?? null)
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)
  const c = colorDe(tarjeta.triaje)

  const confirmar = async () => {
    setEnviando(true)
    setError('')
    try {
      onHecho(await api(`tarjetas/${tarjeta.id}/asignar-hospital/`, { metodo: 'POST', datos: { traslada_a: hospital } }))
    } catch (e) {
      setError(e.message)
      setEnviando(false)
    }
  }

  return (
    <div className="modal-fondo" role="dialog" aria-modal="true">
      <div className="modal">
        <h2>Asignar hospital</h2>
        <p className="modal-tarjeta">
          <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span>
          <strong>{tarjeta.num_t}</strong>
          {tarjeta.tipo_recurso && <small>Pide {tarjeta.tipo_recurso}</small>}
        </p>
        {tarjeta.patologia_nombre && <p>{tarjeta.patologia_nombre}</p>}
        <Opciones opciones={destinos.map((d) => ({ codigo: d.id, nombre: etiquetaHospital(d) }))} valor={hospital} onChange={setHospital} />
        {error && <p className="error">{error}</p>}
        <button className="principal" disabled={enviando || !hospital} onClick={confirmar}>{enviando ? 'Guardando…' : 'Asignar hospital'}</button>
        <button className="secundario" disabled={enviando} onClick={onCancelar}>Cancelar</button>
      </div>
    </div>
  )
}

// CCU: solicitudes de traslado pendientes de hospital
export default function Ccu() {
  const { sesion } = useSesion()
  const eventoId = sesion.evento.id
  const [solicitudes, setSolicitudes] = useState([])
  const [destinos, setDestinos] = useState([])
  const [abierta, setAbierta] = useState(null)
  const [ok, setOk] = useState('')

  const cargar = useCallback(() => {
    api(`eventos/${eventoId}/tarjetas/?fase=SOLICITADO`).then((l) => setSolicitudes([...l].reverse())).catch(() => {})
    api(`destinos/?evento=${eventoId}`).then(setDestinos).catch(() => {})
  }, [eventoId])
  useEffect(() => { cargar() }, [cargar])
  const vivo = useEnVivo(eventoId, (d) => { if (d.tarjeta) cargar() }, cargar)
  const alarma = useAlarma(solicitudes.map((t) => t.id))

  const abrir = (t) => { alarma.visto(t.id); setAbierta(t) }

  return (
    <div className="tarjeta-form">
      <div className="fila">
        <h1>CCU · Solicitudes de traslado ({solicitudes.length})</h1>
        <span className={`conexion ${vivo ? 'on' : 'off'}`}>{vivo ? 'Tiempo real' : 'Reconectando…'}</span>
      </div>
      {alarma.aviso}
      {ok && <p className="ok">{ok}</p>}
      {!solicitudes.length && <p className="nota">No hay solicitudes de traslado pendientes.</p>}
      <ul className="lista-tarjetas">
        {solicitudes.map((t) => {
          const c = colorDe(t.triaje)
          return (
            <li key={t.id} className={alarma.esNuevo(t.id) ? 'nuevo' : ''}>
              <a href={`/tarjeta/${t.id}`} onClick={(e) => { e.preventDefault(); abrir(t) }}>
                <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span>
                <strong>{t.num_t}</strong>
                <small>{[t.psa_nombre, t.pos_psa, t.tipo_recurso && `pide ${t.tipo_recurso}`, t.prioridad_evacuacion].filter(Boolean).join(' · ')}</small>
              </a>
            </li>
          )
        })}
      </ul>
      {abierta && <AsignarHospital tarjeta={abierta} destinos={destinos} onCancelar={() => setAbierta(null)}
        onHecho={(t) => { setAbierta(null); setOk(`${t.num_t}: hospital ${t.traslada_a_nombre} asignado`); cargar() }} />}
    </div>
  )
}
