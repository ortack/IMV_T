import { useEffect, useRef, useState } from 'react'
import { nuevos, silenciada, silenciar, sonar } from '../tarjeta/alarma'

// Vigila una cola de trabajo: cuando entra un elemento nuevo suena, vibra y lo marca como nuevo hasta abrirlo.
export function useAlarma(ids) {
  const anteriores = useRef(null)
  const [pendientes, setPendientes] = useState([])
  const [mudo, setMudo] = useState(silenciada)
  const clave = ids.join(',')

  useEffect(() => {
    const actuales = clave ? clave.split(',').map(Number) : []
    const entran = nuevos(anteriores.current, actuales)
    anteriores.current = actuales
    setPendientes((p) => [...p.filter((id) => actuales.includes(id)), ...entran])
    if (entran.length && !silenciada()) sonar()
  }, [clave])

  return {
    esNuevo: (id) => pendientes.includes(id),
    visto: (id) => setPendientes((p) => p.filter((x) => x !== id)),
    aviso: (
      <div className={`alarma ${pendientes.length ? 'activa' : ''}`}>
        {pendientes.length > 0 && <strong>{pendientes.length === 1 ? '1 aviso nuevo' : `${pendientes.length} avisos nuevos`}</strong>}
        <button type="button" className="enlace" onClick={() => { silenciar(!mudo); setMudo(!mudo) }}>
          {mudo ? '🔇 Sonido apagado' : '🔔 Sonido activado'}
        </button>
      </div>
    ),
  }
}
