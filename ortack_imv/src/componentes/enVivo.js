import { useEffect, useRef, useState } from 'react'
import { urlWebSocket } from '../api'

// Conexion en tiempo real con el evento (reconecta sola). Devuelve si esta conectada.
export function useEnVivo(eventoId, onMensaje, onConectado) {
  const [vivo, setVivo] = useState(false)
  const mensaje = useRef(onMensaje)
  const conectado = useRef(onConectado)
  mensaje.current = onMensaje
  conectado.current = onConectado

  useEffect(() => {
    let ws
    let reintento
    let cerrado = false
    const conectar = () => {
      ws = new WebSocket(urlWebSocket(eventoId))
      ws.onopen = () => { setVivo(true); conectado.current?.() }
      ws.onmessage = (m) => mensaje.current?.(JSON.parse(m.data))
      ws.onclose = () => {
        setVivo(false)
        if (!cerrado) reintento = setTimeout(conectar, 3000)
      }
    }
    conectar()
    return () => { cerrado = true; clearTimeout(reintento); ws?.close() }
  }, [eventoId])

  return vivo
}
