// Grupo de botones grandes para elegir una opcion (pensado para guantes y pantallas tactiles).
export default function Opciones({ opciones, valor, onChange, multiple = false }) {
  const activo = (c) => (multiple ? valor.includes(c) : valor === c)
  return (
    <div className="opciones">
      {opciones.map((o) => (
        <button
          type="button"
          key={o.codigo}
          className={`opcion ${activo(o.codigo) ? 'activa' : ''}`}
          style={o.fondo && activo(o.codigo) ? { background: o.fondo, color: o.texto, borderColor: o.fondo } : undefined}
          onClick={() => onChange(o.codigo)}
        >
          {o.nombre}
          {o.prioridad && <small>{o.prioridad}</small>}
        </button>
      ))}
    </div>
  )
}
