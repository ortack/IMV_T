import { useEffect, useRef, useState } from 'react'

// Lee el codigo de barras de la tarjeta con la camara (BarcodeDetector: Chrome Android).
// Donde no existe (iPhone, Firefox) se oculta y se escribe el numero a mano.
// Con Capacitor se podra cambiar por un plugin nativo sin tocar el formulario.
export const lectorDisponible = () => typeof window !== 'undefined' && 'BarcodeDetector' in window

export default function LectorCodigo({ onLeido, onCerrar }) {
  const video = useRef(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let flujo
    let activo = true
    const detector = new window.BarcodeDetector()
    ;(async () => {
      try {
        flujo = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } })
        video.current.srcObject = flujo
        await video.current.play()
        while (activo) {
          const codigos = await detector.detect(video.current).catch(() => [])
          if (codigos.length) {
            onLeido(codigos[0].rawValue)
            return
          }
          await new Promise((r) => setTimeout(r, 250))
        }
      } catch (e) {
        setError('No se pudo abrir la cámara: ' + e.message)
      }
    })()
    return () => {
      activo = false
      flujo?.getTracks().forEach((t) => t.stop())
    }
  }, [onLeido])

  return (
    <div className="lector">
      <video ref={video} playsInline muted />
      {error && <p className="error">{error}</p>}
      <button type="button" className="secundario" onClick={onCerrar}>Cerrar cámara</button>
    </div>
  )
}
