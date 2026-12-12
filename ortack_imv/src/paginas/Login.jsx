import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { useSesion } from '../sesion'
import { datosSesion, marcarEntrada, rutaInicial } from '../tarjeta/entrada'

export default function Login() {
  const { actualizar } = useSesion()
  const navegar = useNavigate()
  const [usuario, setUsuario] = useState('')
  const [clave, setClave] = useState('')
  const [error, setError] = useState('')
  const [enviando, setEnviando] = useState(false)

  const entrar = async (e) => {
    e.preventDefault()
    setEnviando(true)
    setError('')
    try {
      const r = await api('login/', { metodo: 'POST', datos: { username: usuario, password: clave }, token: '' })
      // Evento activo y funcion del usuario: se entra directamente, sin elegir nada
      const me = await api('me/', { token: r.token })
      const datos = datosSesion(me)
      actualizar({ token: r.token, usuario: r.username, ...datos })
      marcarEntrada()
      navegar(datos.evento && datos.rol ? rutaInicial(datos.rol) : '/', { replace: true })
    } catch (err) {
      setError(err.status === 400 ? 'Usuario o contraseña incorrectos' : `No se pudo conectar: ${err.message}`)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <form className="tarjeta-form login" onSubmit={entrar}>
      <h1>IMV · SUMMA 112</h1>
      <label>Usuario<input value={usuario} onChange={(e) => setUsuario(e.target.value)} autoCapitalize="none" autoComplete="username" required /></label>
      <label>Contraseña<input type="password" value={clave} onChange={(e) => setClave(e.target.value)} autoComplete="current-password" required /></label>
      {error && <p className="error">{error}</p>}
      <button className="principal" disabled={enviando}>{enviando ? 'Entrando…' : 'Entrar'}</button>
    </form>
  )
}
