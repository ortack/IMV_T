// Pantalla en la que entra cada funcion al abrir la app.
const RUTA_POR_FUNCION = {
  MANDO_TRIAGE: '/alta',
  ENTRADA_PSA: '/buscar?accion=psa-in',
  REGISTRO_FILIACION: '/alta',
  RESPONSABLE_EVACUACION: '/evacuacion',
  EGI_SCU: '/ccu',
  RESPONSABLE_NORIA: '/noria',
}

export function rutaInicial(rol) {
  return RUTA_POR_FUNCION[rol?.codigo] || '/'
}

// Datos de /api/me/ que guarda la sesion
export function datosSesion(me) {
  return { evento: me?.evento || null, rol: me?.rol || null, psa: me?.psa || null, es_admin: Boolean(me?.es_admin) }
}

// Al abrir la app (o tras el login) se salta una vez a la pantalla de la funcion;
// despues "IMV" en la cabecera lleva al menu de inicio normalmente.
let entradaHecha = false
export const entradaPendiente = () => !entradaHecha
export const marcarEntrada = () => { entradaHecha = true }
