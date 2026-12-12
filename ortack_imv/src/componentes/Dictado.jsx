import { useEffect, useRef, useState } from 'react'
import { disponibilidad, escuchar, instalarLocal } from '../voz/motor'
import { interpretar } from '../voz/interpretar'

const TEXTO_MODO = {
  nativo: 'Voz del dispositivo (sin conexión)',
  local: 'Voz en el dispositivo (sin conexión)',
  'local-descargable': 'Voz en línea · se puede descargar para usar sin conexión',
  'en-linea': 'Voz en línea (necesita internet)',
  ninguno: 'Este navegador no tiene dictado: escribe la frase',
}

// Rellena el formulario hablando: "tarjeta 125, rojo, varón, 40 años, hemorragia"
export default function Dictado({ onResultado }) {
  const [modo, setModo] = useState(null)
  const [escuchando, setEscuchando] = useState(false)
  const [texto, setTexto] = useState('')
  const [entendido, setEntendido] = useState(null)
  const [error, setError] = useState('')
  const parar = useRef(null)

  useEffect(() => { disponibilidad().then(setModo) }, [])
  useEffect(() => () => parar.current?.(), [])

  const procesar = (frase) => {
    setTexto(frase)
    const r = interpretar(frase)
    setEntendido(r.entendido)
    if (r.entendido.length) onResultado(r)
  }

  const hablar = () => {
    if (escuchando) { parar.current?.(); return }
    setError('')
    setEntendido(null)
    setEscuchando(true)
    parar.current = escuchar({
      modo: modo === 'local-descargable' ? 'en-linea' : modo,
      onTexto: procesar,
      onError: setError,
      onFin: () => setEscuchando(false),
    })
  }

  const descargar = async () => {
    setError('')
    const ok = await instalarLocal().catch(() => false)
    if (ok) setModo('local'); else setError('No se pudo descargar el paquete de voz')
  }

  return (
    <div className="dictado">
      {modo && modo !== 'ninguno' && (
        <button type="button" className={`microfono ${escuchando ? 'activo' : ''}`} onClick={hablar}>
          {escuchando ? '■ Escuchando… (toca para parar)' : '🎤 Dictar'}
        </button>
      )}
      {/* div y no form: va dentro del formulario de alta */}
      <div className="fila">
        <input value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="tarjeta 125, rojo, varón, 40 años"
          onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); procesar(texto) } }} />
        <button type="button" className="secundario" onClick={() => procesar(texto)}>Aplicar</button>
      </div>
      <p className="nota">{modo ? TEXTO_MODO[modo] : 'Comprobando dictado…'}
        {modo === 'local-descargable' && <> · <button type="button" className="enlace" onClick={descargar}>Descargar</button></>}
      </p>
      {entendido && (entendido.length
        ? <p className="ok">Entendido: {entendido.join(' · ')}</p>
        : <p className="aviso">No he entendido nada útil. Prueba: «tarjeta 125, rojo, varón, 40 años».</p>)}
      {error && <p className="error">{error}</p>}
    </div>
  )
}
