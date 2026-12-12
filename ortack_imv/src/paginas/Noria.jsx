import { useCallback, useEffect, useState } from 'react'
import { api, urlWebSocket } from '../api'
import { useSesion } from '../sesion'
import Opciones from '../componentes/Opciones'
import { TIPO_RECURSO, colorDe } from '../tarjeta/constantes'
import { ESTADO_AMBULANCIA, fusionarAmbulancia, plazasPorTipo, porAvisar } from '../tarjeta/noria'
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
  const [plazas, setPlazas] = useState(plazasPorTipo('SVB'))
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
    accion(() => api(`eventos/${eventoId}/ambulancias/`, { metodo: 'POST', datos: { indicativo, tipo_recurso: tipo, plazas } }),
      (a) => { setIndicativo(''); return `${a.indicativo} en la noria` })
  }

  const de = (estado) => ambulancias.filter((a) => a.estado === estado)
  // Avisos: ambulancias con pacientes que aun no se le han comunicado (tambien si ya iba de camino y le han
  // anadido otro). Las plazas son un maximo: se envia aunque no vaya llena.
  const asignadas = ambulancias.filter((a) => porAvisar(a).length > 0)
  const alarma = useAlarma(asignadas.flatMap((a) => porAvisar(a).map((p) => p.id)))
  const pacientes = (a) => (a.pacientes || []).map((p) => p.num_t).join(', ')
  const enNoria = de('EN_NORIA')

  return (
    <div className="tarjeta-form noria">
      <div className="fila">
        <h1>Noria de ambulancias</h1>
        <span className={`conexion ${vivo ? 'on' : 'off'}`}>{vivo ? 'Tiempo real' : 'Reconectando…'}</span>
      </div>

      <form onSubmit={entrada} className="noria-entrada">
        <h2>Entrada de ambulancia</h2>
        <Opciones opciones={TIPO_RECURSO} valor={tipo} onChange={(t) => { setTipo(t); setPlazas(plazasPorTipo(t)) }} />
        <label className="numero">Plazas para pacientes
          <input type="number" inputMode="numeric" min="1" max="20" value={plazas}
            onChange={(e) => setPlazas(Math.max(1, Number(e.target.value) || 1))} />
        </label>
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
        {asignadas.map((a) => (
          <li key={a.id} className={`noria-asignada ${porAvisar(a).some((p) => alarma.esNuevo(p.id)) ? 'nuevo' : ''}`}>
            <div>
              <strong>{a.indicativo}</strong>{a.estado === 'HACIA_PSA' ? ' (ya va de camino: avisar del nuevo paciente)' : ''}
              <small>{a.pacientes.length}/{a.plazas} plazas ocupadas</small>
              {a.pacientes.map((p) => {
                const c = colorDe(p.triaje)
                return (
                  <span key={p.id} className="noria-paciente">
                    <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span>
                    <strong>{p.num_t}</strong>
                    <small>{[p.psa_nombre, p.pos_psa && `posición ${p.pos_psa}`, p.hospital && `→ ${p.hospital}`,
                      p.fase_evacuacion === 'AMBULANCIA_EN_CAMINO' && 'ya avisado'].filter(Boolean).join(' · ')}</small>
                  </span>
                )
              })}
            </div>
            <button className="principal" onClick={() => { porAvisar(a).forEach((p) => alarma.visto(p.id))
              accion(() => api(`ambulancias/${a.id}/hacia-psa/`, { metodo: 'POST' }),
                (x) => `${x.indicativo} se dirige al PSA a por ${pacientes(x)}`) }}>Informada · enviada al PSA</button>
          </li>
        ))}
      </ul>

      <h2>En noria ({enNoria.length})</h2>
      {TIPO_RECURSO.filter((t) => enNoria.some((a) => a.tipo_recurso === t.codigo)).map((t) => (
        <p key={t.codigo}><strong>{t.nombre}:</strong> {enNoria.filter((a) => a.tipo_recurso === t.codigo)
          .map((a) => `${a.indicativo} (${a.plazas} ${a.plazas === 1 ? 'plaza' : 'plazas'} · ${hora(a.hora_llegada_noria)}${a.viajes ? ` · ${a.viajes} ${a.viajes === 1 ? 'viaje' : 'viajes'}, ${a.traslados} ${a.traslados === 1 ? 'paciente' : 'pacientes'}` : ''})`).join(', ')}</p>
      ))}
      {!enNoria.length && <p className="nota">No hay ambulancias libres en la noria.</p>}

      <h2>{ESTADO_AMBULANCIA.HACIA_PSA} ({de('HACIA_PSA').length})</h2>
      <ul className="lista-tarjetas">
        {de('HACIA_PSA').map((a) => (
          <li key={a.id}><div><strong>{a.indicativo}</strong> · {pacientes(a)}<small>desde las {hora(a.hora_hacia_psa)} · {a.pacientes.length}/{a.plazas} plazas ocupadas</small></div></li>
        ))}
      </ul>

      <h2>{ESTADO_AMBULANCIA.TRASLADANDO} ({de('TRASLADANDO').length})</h2>
      <ul className="lista-tarjetas">
        {de('TRASLADANDO').map((a) => (
          <li key={a.id}>
            <div><strong>{a.indicativo}</strong> · {pacientes(a)}<small>salió {hora(a.hora_salida)}{[...new Set(a.pacientes.map((p) => p.hospital).filter(Boolean))].map((h) => ` → ${h}`).join('')}</small></div>
            <button className="secundario" onClick={() => accion(() => api(`ambulancias/${a.id}/vuelve-noria/`, { metodo: 'POST' }),
              (x) => `${x.indicativo} de vuelta en la noria`)}>Vuelve a noria</button>
          </li>
        ))}
      </ul>
    </div>
  )
}
