import { TRIAJE } from '../tarjeta/constantes'

export default function SelectorColor({ valor, onChange }) {
  return (
    <div className="colores">
      {TRIAJE.map((t) => (
        <button
          type="button"
          key={t.codigo}
          className={`color ${valor === t.codigo ? 'activo' : ''}`}
          style={{ background: t.fondo, color: t.texto }}
          onClick={() => onChange(t.codigo)}
        >
          {t.nombre}
          <small>{t.prioridad}</small>
        </button>
      ))}
    </div>
  )
}
