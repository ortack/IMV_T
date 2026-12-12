// Mismos codigos que tarjetas/models.py (tarjeta Tassica / SUMMA 112)
export const TRIAJE = [
  { codigo: 'VERDE', nombre: 'Verde', prioridad: 'Prioridad III', fondo: '#2e7d32', texto: '#fff' },
  { codigo: 'AMARILLO', nombre: 'Amarillo', prioridad: 'Prioridad II', fondo: '#fbc02d', texto: '#000' },
  { codigo: 'ROJO', nombre: 'Rojo', prioridad: 'Prioridad I', fondo: '#c62828', texto: '#fff' },
  { codigo: 'AZUL', nombre: 'Azul', prioridad: 'Prioridad 0', fondo: '#1565c0', texto: '#fff' },
  { codigo: 'NEGRO', nombre: 'Negro', prioridad: 'Exitus', fondo: '#111', texto: '#fff' },
]
export const colorDe = (codigo) => TRIAJE.find((t) => t.codigo === codigo) || { fondo: '#999', texto: '#fff', nombre: codigo }

export const SEXO = [
  { codigo: 'HOMBRE', nombre: 'Hombre' },
  { codigo: 'MUJER', nombre: 'Mujer' },
  { codigo: 'NSNC', nombre: 'NS/NC' },
]

export const GRUPO_EDAD = [
  { codigo: 'BEBE', nombre: 'Bebé' },
  { codigo: 'NINO', nombre: 'Niño' },
  { codigo: 'ADULTO', nombre: 'Adulto' },
  { codigo: 'ANCIANO', nombre: 'Anciano' },
]

export const ACTUACIONES = [
  { codigo: 'CONTROL_HEMORRAGIAS', nombre: 'Control de hemorragias externas' },
  { codigo: 'APERTURA_VIA_AEREA', nombre: 'Apertura de vía aérea' },
  { codigo: 'INSUFLACIONES_NINO', nombre: 'Niño: 5 insuflaciones y reevaluar' },
  { codigo: 'GUEDEL', nombre: 'Guedel si inconsciente' },
  { codigo: 'ANALGESIA', nombre: 'Valorar analgesia compasiva' },
]

export const ESTADO = {
  TRIADO: 'Triado',
  EN_PSA: 'En PSA',
  PENDIENTE_EVACUACION: 'Pendiente de evacuación',
  EVACUADO: 'Evacuado',
  EN_HOSPITAL: 'En hospital',
  ALTA_IN_SITU: 'Alta in situ',
  EXITUS: 'Exitus',
}

export const PRIORIDAD_TRATAMIENTO = ['P1', 'P2', 'P3']
export const PRIORIDAD_EVACUACION = [
  { codigo: 'T1', nombre: 'T1 inmediato' },
  { codigo: 'T2', nombre: 'T2 diferido' },
  { codigo: 'T3', nombre: 'T3 demorable' },
  { codigo: 'EXPECTANTE', nombre: 'Expectante' },
]
export const TIPO_RECURSO = [
  { codigo: 'SVA', nombre: 'SVA (UVI/VIR)' },
  { codigo: 'SVB', nombre: 'SVB' },
  { codigo: 'HELICOPTERO', nombre: 'Helicóptero' },
  { codigo: 'OTRO', nombre: 'Otro' },
]
