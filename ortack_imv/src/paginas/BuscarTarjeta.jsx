import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useSesion } from '../sesion'
import { ESTADO, colorDe } from '../tarjeta/constantes'
import LectorCodigo, { lectorDisponible } from '../componentes/LectorCodigo'

export default function BuscarTarjeta() {
  const { sesion } = useSesion()
  const navegar = useNavigate()
  const [num, setNum] = useState('')
  const [camara, setCamara] = useState(false)
  const [error, setError] = useState('')
  const [tarjetas, setTarjetas] = useState([])

  useEffect(() => {
    api(`eventos/${sesion.evento.id}/tarjetas/?activas=1`).then(setTarjetas).catch(() => {})
  }, [sesion.evento.id])

  const buscar = useCallback(async (valor) => {
    setError('')
    try {
      const t = await api(`tarjetas/buscar/?evento=${sesion.evento.id}&num_t=${encodeURIComponent(valor.trim().toUpperCase())}`)
      navegar(`/tarjeta/${t.id}`)
    } catch (e) {
      setError(e.status === 404 ? 'No existe esa tarjeta en este evento' : e.message)
    }
  }, [sesion.evento.id, navegar])

  const leido = useCallback((codigo) => { setCamara(false); setNum(codigo); buscar(codigo) }, [buscar])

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
      <h2>Víctimas activas ({filtradas.length})</h2>
      <ul className="lista-tarjetas">
        {filtradas.map((t) => {
          const c = colorDe(t.triaje)
          return (
            <li key={t.id}>
              <Link to={`/tarjeta/${t.id}`}>
                <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}</span>
                <strong>{t.num_t}</strong>
                <small>{ESTADO[t.estado_traslado]}</small>
              </Link>
            </li>
          )
        })}
      </ul>
    </div>
  )
}
