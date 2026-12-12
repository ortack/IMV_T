// Ayudas de los formularios de la pagina de administracion

export const NIVELES = [
  { valor: 0, nombre: 'Nivel 0 (hasta 10 víctimas)' },
  { valor: 1, nombre: 'Nivel 1 (10 - 100 víctimas)' },
  { valor: 2, nombre: 'Nivel 2 (100 - 500, varios focos o NBQ)' },
  { valor: 3, nombre: 'Nivel 3 (más de 500 víctimas)' },
]

// Valores iniciales del formulario a partir del registro (la clave nunca viene del servidor)
export function inicial(campos, valores = {}) {
  return Object.fromEntries(campos.map((c) => [c.campo, c.tipo === 'clave' ? '' : valores?.[c.campo] ?? (c.tipo === 'check' ? false : '')]))
}

// Datos a enviar: numeros como numero, selects vacios como null y la clave solo si se ha escrito al editar
export function aDatos(campos, v, editando) {
  const datos = {}
  for (const c of campos) {
    let valor = v[c.campo]
    if (c.tipo === 'clave') { if (!valor && editando) continue }
    else if (c.tipo === 'numero') valor = valor === '' || valor === null ? null : Number(valor)
    else if (c.tipo === 'select') valor = valor === '' || valor === null ? null : c.numero ? Number(valor) : valor
    else if (c.tipo === 'fecha') valor = valor || null
    datos[c.campo] = valor
  }
  return datos
}

export const esAdmin = (sesion) => Boolean(sesion?.es_admin)
