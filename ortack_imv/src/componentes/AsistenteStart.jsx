import { useState } from 'react'
import { evaluarStart } from '../tarjeta/start'
import { colorDe } from '../tarjeta/constantes'

// Guia el 1er triage START pregunta a pregunta y devuelve { paso, color }.
export default function AsistenteStart({ onResultado, esMedico }) {
  const [respuestas, setRespuestas] = useState({})
  const r = evaluarStart(respuestas, esMedico)

  const responder = (paso, si) => {
    const nuevas = { ...respuestas, [paso]: si }
    setRespuestas(nuevas)
    const res = evaluarStart(nuevas, esMedico)
    if (!res.siguiente) onResultado(res)
  }

  if (!r.siguiente) {
    const c = colorDe(r.color)
    return (
      <div className="start">
        <p>Paso {r.paso}: <strong style={{ background: c.fondo, color: c.texto }} className="chip">{c.nombre}</strong></p>
        <button type="button" className="enlace" onClick={() => setRespuestas({})}>Repetir START</button>
      </div>
    )
  }
  return (
    <div className="start">
      <p className="pregunta"><span>Paso {r.siguiente.paso}</span> {r.siguiente.pregunta}</p>
      <div className="opciones">
        <button type="button" className="opcion grande" onClick={() => responder(r.siguiente.paso, true)}>Sí</button>
        <button type="button" className="opcion grande" onClick={() => responder(r.siguiente.paso, false)}>No</button>
      </div>
    </div>
  )
}
