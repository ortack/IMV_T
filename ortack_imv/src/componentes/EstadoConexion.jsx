import { useEffect, useState } from 'react'
import { cola, enviarCola } from '../api'

// Muestra si hay red y cuantas altas esperan en el dispositivo; reintenta al recuperar la red.
export default function EstadoConexion() {
  const [online, setOnline] = useState(navigator.onLine)
  const [pendientes, setPendientes] = useState(cola.leer().length)

  useEffect(() => {
    const sincronizar = async () => {
      if (cola.leer().length && navigator.onLine) await enviarCola()
      setPendientes(cola.leer().length)
    }
    const on = () => { setOnline(true); sincronizar() }
    const off = () => setOnline(false)
    window.addEventListener('online', on)
    window.addEventListener('offline', off)
    window.addEventListener('imv-cola', sincronizar)
    const t = setInterval(sincronizar, 15000)
    sincronizar()
    return () => {
      window.removeEventListener('online', on)
      window.removeEventListener('offline', off)
      window.removeEventListener('imv-cola', sincronizar)
      clearInterval(t)
    }
  }, [])

  return (
    <span className={`conexion ${online ? 'on' : 'off'}`}>
      {online ? 'En línea' : 'Sin conexión'}{pendientes ? ` · ${pendientes} por enviar` : ''}
    </span>
  )
}
