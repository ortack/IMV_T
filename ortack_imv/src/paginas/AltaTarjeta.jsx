import { useCallback, useEffect, useReducer, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, cola, esErrorDeRed } from '../api'
import { useSesion } from '../sesion'
import { ACTUACIONES, GRUPO_EDAD, SEXO, colorDe } from '../tarjeta/constantes'
import { VACIO, aPeticion, faltan, reducir } from '../tarjeta/formulario'
import Opciones from '../componentes/Opciones'
import SelectorColor from '../componentes/SelectorColor'
import AsistenteStart from '../componentes/AsistenteStart'
import LectorCodigo, { lectorDisponible } from '../componentes/LectorCodigo'
import Dictado from '../componentes/Dictado'

const ROLES_MEDICOS = ['JEFE_DISPOSITIVO', 'MANDO_ASISTENCIAL']

export default function AltaTarjeta() {
  const { sesion } = useSesion()
  const [f, despachar] = useReducer(reducir, VACIO)
  const aplicar = useCallback((campos) => despachar({ tipo: 'aplicar', campos }), [])
  // Por defecto se elige el color directamente; el START guiado es opcional
  const [modoStart, setModoStart] = useState(false)
  const [camara, setCamara] = useState(false)
  const [mensaje, setMensaje] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const esMedico = ROLES_MEDICOS.includes(sesion.rol?.codigo)

  // Posicion GPS de la victima (la del dispositivo al hacer el triage)
  useEffect(() => {
    if (!navigator.geolocation || f.latitud !== null) return
    navigator.geolocation.getCurrentPosition(
      (p) => aplicar({ latitud: +p.coords.latitude.toFixed(6), longitud: +p.coords.longitude.toFixed(6) }),
      () => {}, { enableHighAccuracy: true, timeout: 10000 })
  }, [f.latitud, aplicar])

  const leido = useCallback((codigo) => { aplicar({ num_t: codigo }); setCamara(false) }, [aplicar])

  const guardar = async (e) => {
    e.preventDefault()
    const f2 = faltan(f)
    if (f2.length) { setMensaje({ tipo: 'error', texto: `Falta: ${f2.join(', ')}` }); return }
    const peticion = aPeticion(f, sesion.evento.id)
    setEnviando(true)
    try {
      const t = await api('tarjetas/', { metodo: 'POST', datos: peticion })
      setMensaje({ tipo: 'ok', texto: `Tarjeta ${t.num_t} registrada`, id: t.id })
      despachar({ tipo: 'reiniciar' })
      setModoStart(false)
    } catch (err) {
      if (esErrorDeRed(err)) {
        cola.anadir(peticion)
        window.dispatchEvent(new Event('imv-cola'))
        setMensaje({ tipo: 'aviso', texto: `Sin conexión: tarjeta ${peticion.num_t} guardada en el dispositivo, se enviará sola.` })
        despachar({ tipo: 'reiniciar' })
        setModoStart(false)
      } else {
        setMensaje({ tipo: 'error', texto: err.message })
      }
    } finally {
      setEnviando(false)
      window.scrollTo(0, 0)
    }
  }

  const c = colorDe(f.triaje_ini)

  return (
    <form className="tarjeta-form" onSubmit={guardar}>
      {mensaje && (
        <p className={mensaje.tipo}>
          {mensaje.texto} {mensaje.id && <Link to={`/tarjeta/${mensaje.id}`}>Ver</Link>}
        </p>
      )}

      <Dictado onResultado={({ campos, actuaciones }) => {
        aplicar(campos)
        actuaciones.filter((a) => !f.actuaciones.includes(a)).forEach((codigo) => despachar({ tipo: 'alternarActuacion', codigo }))
        if (campos.triaje_ini) setModoStart(false)
      }} />

      <label>Número de tarjeta
        <div className="fila">
          <input value={f.num_t} onChange={(e) => aplicar({ num_t: e.target.value })} placeholder="TASSICA-2-0000" autoCapitalize="characters" />
          {lectorDisponible() && <button type="button" className="secundario" onClick={() => setCamara(true)}>Escanear</button>}
        </div>
      </label>
      {camara && <LectorCodigo onLeido={leido} onCerrar={() => setCamara(false)} />}

      <h2>1er triage {f.triaje_ini && <span className="chip" style={{ background: c.fondo, color: c.texto }}>{c.nombre}{f.paso_start ? ` · paso ${f.paso_start}` : ''}</span>}</h2>
      <div className="pestanas">
        <button type="button" className={!modoStart ? 'activa' : ''} onClick={() => setModoStart(false)}>Elegir color</button>
        <button type="button" className={modoStart ? 'activa' : ''} onClick={() => setModoStart(true)}>Guiado START</button>
      </div>
      {modoStart
        ? <AsistenteStart key={f.num_t ? 'a' : 'b'} esMedico={esMedico} onResultado={({ paso, color }) => aplicar({ triaje_ini: color, paso_start: paso })} />
        : <SelectorColor valor={f.triaje_ini} onChange={(color) => aplicar({ triaje_ini: color, paso_start: null })} />}

      <h2>Actuaciones inmediatas</h2>
      <Opciones multiple opciones={ACTUACIONES} valor={f.actuaciones} onChange={(codigo) => despachar({ tipo: 'alternarActuacion', codigo })} />

      <h2>Víctima</h2>
      <Opciones opciones={SEXO} valor={f.sexo} onChange={(sexo) => aplicar({ sexo })} />
      <Opciones opciones={GRUPO_EDAD} valor={f.grupo_edad} onChange={(grupo_edad) => aplicar({ grupo_edad })} />
      <div className="fila">
        <label className="check"><input type="checkbox" checked={f.gestante} onChange={(e) => aplicar({ gestante: e.target.checked })} /> Gestante</label>
        <label>Edad aprox.<input type="number" inputMode="numeric" min="0" max="120" value={f.edad} onChange={(e) => aplicar({ edad: e.target.value })} /></label>
      </div>
      <p className="nota">{f.latitud !== null ? `GPS: ${f.latitud}, ${f.longitud}` : 'Obteniendo posición GPS…'}</p>

      <button className="principal" disabled={enviando}>{enviando ? 'Guardando…' : 'Registrar tarjeta'}</button>
    </form>
  )
}
