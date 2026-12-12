import { useCallback, useEffect, useState } from 'react'
import { api, urlWebSocket } from '../api'
import { useSesion } from '../sesion'
import Opciones from '../componentes/Opciones'
import { TIPO_RECURSO, colorDe } from '../tarjeta/constantes'
import { ESTADO_AMBULANCIA, fusionarAmbulancia } from '../tarjeta/noria'
import { useAlarma } from '../componentes/Alarma'

const hora = (iso) => (iso ? new Date(iso).toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' }) : '')

// Responsable de Noria: da entrada a las ambulancias que llegan, avisa a la asignada de la tarjeta que
// tiene que llevarse y la manda al PSA. Las ambulancias en noria son las que se pueden asignar.
export default function Noria() {
  const { sesion } = useSesion()
  const eventoId = sesion.evento.id
  const [ambulancias, setAmbulancias] = useState([])
  const [indicativo, setIndicativo] = useState('')
  const [tipo, setTipo] = useState('SVB')
  const [error, setError] = useState('')
  const [ok, setOk] = useState('')
  const [vivo, setVivo] = useState(false)

  const cargar = useCallback(() => {
    api(`eventos/${eventoId}/ambulancias/`).then(setAmbulancias).catch((e) => setError(e.message))
  }, [eventoId])

  useEffect(() => {
    cargar()
    let ws
    let reintento
    let cerrado = false
    const conectar = () => {
      ws = new WebSocket(urlWebSocket(eventoId))
      ws.onopen = () => { setVivo(true); cargar() }
      ws.onmessage = (m) => {
        const d = JSON.parse(m.data)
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

  const accion = async (fn, mensaje) => {
    setError('')
    setOk('')
    try {
      const a = await fn()
      setAmbulancias((l) => fusionarAmbulancia(l, a))
      setOk(mensaje(a))
    } catch (e) {
      setError(e.message)
    }
  }

  const entrada = (e) => {
    e.preventDefault()
    if (!indicativo.trim()) return
    accion(() => api(`eventos/${eventoId}/ambulancias/`, { metodo: 'POST', datos: { indicativo, tipo_recurso: tipo } }),
      (a) => { setIndicativo(''); return `${a.indicativo} en la noria` })
  }

  const de = (estado) => ambulancias.filter((a) => a.estado === estado)
  const asignadas = de('ASIGNADA')
  const alarma = useAlarma(asignadas.map((a) => a.id))
  const enNoria = de('EN_NORIA')

  return (
    <div className="tarjeta-form noria">
      <div className="fila">
        <h1>Noria de ambulancias</h1>
        <span className={`conexion ${vivo ? 'on' : 'off'}`}>{vivo ? 'Tiempo real' : 'Reconectando…'}</span>
      </div>

      <form onSubmit={entrada} className="noria-entrada">
        <h2>Entrada de ambulancia</h2>
        <Opciones opciones={TIPO_RECURSO} valor={tipo} onChange={setTipo} />
        <div className="fila">
          <input value={indicativo} onChange={(e) => setIndicativo(e.target.value)} placeholder="Indicativo (p. ej. UVI 12)" aria-label="Indicativo" />
          <button className="principal" disabled={!indicativo.trim()}>Entra en noria</button>
        </div>
      </form>
      {error && <p className="error">{error}</p>}
      {ok && <p className="ok">{ok}</p>}

      {alarma.aviso}
      <h2>Avisar y enviar al PSA ({asignadas.length})</h2>
      {!asignadas.length && <p className="nota">Ninguna ambulancia asignada pendiente de avisar.</p>}
      <ul className="lista-tarjetas">
        {asignadas.map((a) => {
          const c = colorDe(a.tarjeta_triaje)
          return (
            <li key={a.id} className={`noria-asignada ${alarma.esNuevo(a.id) ? 'nuevo' : ''}`}>
              <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span>
              <div>
                <strong>{a.indicativo}</strong> lleva la <strong>{a.tarjeta_num}</strong>
                <small>{[a.psa_nombre, a.pos_psa && `posición ${a.pos_psa}`, a.hospital && `→ ${a.hospital}`].filter(Boolean).join(' · ')}</small>
              </div>
              <button className="principal" onClick={() => accion(() => api(`ambulancias/${a.id}/hacia-psa/`, { metodo: 'POST' }),
                (x) => `${x.indicativo} se dirige al PSA a por la ${x.tarjeta_num}`)}>Informada · enviada al PSA</button>
            </li>
          )
        })}
      </ul>

      <h2>En noria ({enNoria.length})</h2>
      {TIPO_RECURSO.filter((t) => enNoria.some((a) => a.tipo_recurso === t.codigo)).map((t) => (
        <p key={t.codigo}><strong>{t.nombre}:</strong> {enNoria.filter((a) => a.tipo_recurso === t.codigo)
          .map((a) => `${a.indicativo} (${hora(a.hora_llegada_noria)}${a.traslados ? ` · ${a.traslados} ${a.traslados === 1 ? 'traslado' : 'traslados'}` : ''})`).join(', ')}</p>
      ))}
      {!enNoria.length && <p className="nota">No hay ambulancias libres en la noria.</p>}

      <h2>{ESTADO_AMBULANCIA.HACIA_PSA} ({de('HACIA_PSA').length})</h2>
      <ul className="lista-tarjetas">
        {de('HACIA_PSA').map((a) => (
          <li key={a.id}><div><strong>{a.indicativo}</strong> · {a.tarjeta_num}<small>desde las {hora(a.hora_hacia_psa)}{a.hospital ? ` · → ${a.hospital}` : ''}</small></div></li>
        ))}
      </ul>

      <h2>{ESTADO_AMBULANCIA.TRASLADANDO} ({de('TRASLADANDO').length})</h2>
      <ul className="lista-tarjetas">
        {de('TRASLADANDO').map((a) => (
          <li key={a.id}>
            <div><strong>{a.indicativo}</strong> · {a.tarjeta_num}<small>salió {hora(a.hora_salida)}{a.hospital ? ` hacia ${a.hospital}` : ''}</small></div>
            <button className="secundario" onClick={() => accion(() => api(`ambulancias/${a.id}/vuelve-noria/`, { metodo: 'POST' }),
              (x) => `${x.indicativo} de vuelta en la noria`)}>Vuelve a noria</button>
          </li>
        ))}
      </ul>
    </div>
  )
}
