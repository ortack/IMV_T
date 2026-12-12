import { Navigate, Route, Routes, Link, useNavigate } from 'react-router-dom'
import { ProveedorSesion, useSesion } from './sesion'
import Login from './paginas/Login'
import Inicio from './paginas/Inicio'
import AltaTarjeta from './paginas/AltaTarjeta'
import BuscarTarjeta from './paginas/BuscarTarjeta'
import Noria from './paginas/Noria'
import Ccu from './paginas/Ccu'
import Evacuacion from './paginas/Evacuacion'
import DetalleTarjeta from './paginas/DetalleTarjeta'
import PuestoMando from './paginas/PuestoMando'
import Administracion from './paginas/Administracion'
import { esAdmin } from './tarjeta/administracion'
import EstadoConexion from './componentes/EstadoConexion'

function Cabecera() {
  const { sesion, actualizar } = useSesion()
  const navegar = useNavigate()
  if (!sesion?.token) return null
  return (
    <header className="cabecera">
      <Link to="/" className="titulo">IMV</Link>
      <span className="contexto">{sesion.evento?.nombre}{sesion.rol ? ` · ${sesion.rol.nombre}` : ''}</span>
      <EstadoConexion />
      <button className="enlace" onClick={() => { actualizar(null); navegar('/login') }}>Salir</button>
    </header>
  )
}

function Protegida({ children, conEvento = true, soloAdmin = false }) {
  const { sesion } = useSesion()
  if (!sesion?.token) return <Navigate to="/login" replace />
  if (soloAdmin && !esAdmin(sesion)) return <Navigate to="/" replace />
  if (conEvento && !sesion.evento) return <Navigate to="/" replace />
  return children
}

export default function App() {
  return (
    <ProveedorSesion>
      <Cabecera />
      <main>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<Protegida conEvento={false}><Inicio /></Protegida>} />
          <Route path="/alta" element={<Protegida><AltaTarjeta /></Protegida>} />
          <Route path="/buscar" element={<Protegida><BuscarTarjeta /></Protegida>} />
          <Route path="/noria" element={<Protegida><Noria /></Protegida>} />
          <Route path="/ccu" element={<Protegida><Ccu /></Protegida>} />
          <Route path="/evacuacion" element={<Protegida><Evacuacion /></Protegida>} />
          <Route path="/mando" element={<Protegida><PuestoMando /></Protegida>} />
          <Route path="/administracion" element={<Protegida conEvento={false} soloAdmin><Administracion /></Protegida>} />
          <Route path="/tarjeta/:id" element={<Protegida><DetalleTarjeta /></Protegida>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </ProveedorSesion>
  )
}
