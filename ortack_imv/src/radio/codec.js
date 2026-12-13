// Formato compacto de los mensajes de radio LoRa/Meshtastic de IMV_T (version 1).
// Debe producir exactamente los mismos bytes que radio/codec.py: los dos se prueban
// contra radio/vectores_codec.json. Especificacion: docs/FORMATO_RADIO.md.
// Las tablas de codigos solo pueden crecer por el final.

export const VERSION = 1
export const PUERTO_MESHTASTIC = 256 // PortNum.PRIVATE_APP
export const MAX_CARGA = 233
export const MAX_REF = 32
export const MAX_TEXTO_ALARMA = 40
const SIN_POSICION = 0x7fff
const LIMITE_POS = 32766
const TAM_CABECERA = 9

export const COLORES = ['VERDE', 'AMARILLO', 'ROJO', 'AZUL', 'NEGRO']
export const SEXOS = ['NSNC', 'HOMBRE', 'MUJER']
export const GRUPOS_EDAD = ['', 'BEBE', 'NINO', 'ADULTO', 'ANCIANO']
export const ACTUACIONES = ['CONTROL_HEMORRAGIAS', 'APERTURA_VIA_AEREA', 'INSUFLACIONES_NINO', 'GUEDEL', 'ANALGESIA']
export const ESTADOS = ['TRIADO', 'EN_PSA', 'PENDIENTE_EVACUACION', 'EVACUADO', 'EN_HOSPITAL', 'ALTA_IN_SITU', 'EXITUS']
export const PRIORIDADES_TRATAMIENTO = ['', 'P1', 'P2', 'P3']
export const PRIORIDADES_EVACUACION = ['', 'T1', 'T2', 'T3', 'EXPECTANTE']
export const RECURSOS = ['', 'SVA', 'SVB', 'HELICOPTERO', 'OTRO']
export const FUNCIONES = ['JEFE_DISPOSITIVO', 'MANDO_TRIAGE', 'RESPONSABLE_RECURSOS', 'MANDO_ASISTENCIAL',
  'REGISTRO_FILIACION', 'RESPONSABLE_EVACUACION', 'EGI_SCU', 'ENTRADA_PSA', 'RESPONSABLE_NORIA']
export const RESULTADOS = ['APLICADA', 'DUPLICADA', 'RECHAZADA']
export const ESTADOS_RESUMEN = ['EN_PSA', 'PENDIENTE_EVACUACION', 'EVACUADO', 'ALTA_IN_SITU', 'EXITUS']

export const TIPOS = {
  ALTA: 1, RETRIAJE: 2, ESTADO: 3, SOLICITUD_TRASLADO: 4, SEGUNDO_TRIAJE_MIN: 5, ACK_APP: 6, HOLA: 7,
  ACK_SERV: 16, HOSPITAL_ASIGNADO: 17, AMBULANCIA_ASIGNADA: 18, ALARMA: 19, RESUMEN: 20, CATALOGO_VER: 21,
}
const NOMBRES_TIPO = Object.fromEntries(Object.entries(TIPOS).map(([k, v]) => [v, k]))

export class ErrorCodec extends Error {}

// --- Utilidades ------------------------------------------------------------------

function indice(tabla, valor, campo) {
  const i = tabla.indexOf(valor)
  if (i < 0) throw new ErrorCodec(`${campo}: valor desconocido ${JSON.stringify(valor)}`)
  return i
}

function deTabla(tabla, i, campo) {
  if (i >= tabla.length) throw new ErrorCodec(`${campo}: codigo desconocido ${i}`)
  return tabla[i]
}

function uint(valor, bits, campo) {
  if (!Number.isInteger(valor) || valor < 0 || valor > 2 ** bits - 1) {
    throw new ErrorCodec(`${campo}: debe ser un entero entre 0 y ${2 ** bits - 1}`)
  }
  return valor
}

function mascara(tabla, valores, campo) {
  return (valores || []).reduce((m, v) => m | (1 << indice(tabla, v, campo)), 0)
}

function deMascara(tabla, m, campo) {
  if (m >> tabla.length) throw new ErrorCodec(`${campo}: bits desconocidos`)
  return tabla.filter((_, i) => m & (1 << i))
}

const R_TIERRA = 6371000
const rad = (g) => (g * Math.PI) / 180
const grados = (r) => (r * 180) / Math.PI
const recorta = (v) => Math.max(-LIMITE_POS, Math.min(LIMITE_POS, Math.round(v)))

// Desplazamiento [este, norte] en metros respecto al centro del evento, recortado a +-32766
export function posicionAMetros(lat, lon, lat0, lon0) {
  return [recorta(rad(lon - lon0) * R_TIERRA * Math.cos(rad(lat0))), recorta(rad(lat - lat0) * R_TIERRA)]
}

export function metrosAPosicion(dx, dy, lat0, lon0) {
  return [lat0 + grados(dy / R_TIERRA), lon0 + grados(dx / (R_TIERRA * Math.cos(rad(lat0))))]
}

function recortaUtf8(texto, maxBytes) {
  const datos = new TextEncoder().encode(texto || '').slice(0, maxBytes)
  // Quita un caracter multibyte cortado al final
  return new TextEncoder().encode(new TextDecoder('utf-8', { fatal: false }).decode(datos).replace(/�$/, ''))
}

class Escritor {
  constructor() { this.b = [] }
  u8(v, campo) { this.b.push(uint(v, 8, campo)) }
  u16(v, campo) { uint(v, 16, campo); this.b.push(v >> 8, v & 0xff) }
  u32(v, campo) { uint(v, 32, campo); this.b.push((v >>> 24) & 0xff, (v >>> 16) & 0xff, (v >>> 8) & 0xff, v & 0xff) }
  i16(v) { const u = v & 0xffff; this.b.push(u >> 8, u & 0xff) }
  bytes(datos) { for (const x of datos) this.b.push(x) }
  ref(ref) {
    if (typeof ref !== 'string' || !ref) throw new ErrorCodec('ref: numero de tarjeta vacio')
    if (!/^[\x00-\x7f]*$/.test(ref)) throw new ErrorCodec('ref: solo caracteres ASCII')
    if (ref.length > MAX_REF) throw new ErrorCodec(`ref: mas de ${MAX_REF} caracteres`)
    this.b.push(ref.length)
    for (let i = 0; i < ref.length; i++) this.b.push(ref.charCodeAt(i))
  }
  pos(pos) {
    if (pos == null) { this.i16(SIN_POSICION); this.i16(SIN_POSICION); return }
    for (const v of pos) {
      if (!Number.isInteger(v) || v < -LIMITE_POS || v > LIMITE_POS) {
        throw new ErrorCodec(`pos: metros fuera de rango (+-${LIMITE_POS})`)
      }
    }
    this.i16(pos[0]); this.i16(pos[1])
  }
}

class Lector {
  constructor(datos, inicio) { this.d = datos; this.i = inicio }
  toma(n) {
    if (this.i + n > this.d.length) throw new ErrorCodec('mensaje incompleto')
    const t = this.d.subarray(this.i, this.i + n)
    this.i += n
    return t
  }
  u8() { return this.toma(1)[0] }
  u16() { const t = this.toma(2); return (t[0] << 8) | t[1] }
  i16() { const v = this.u16(); return v & 0x8000 ? v - 0x10000 : v }
  ref() {
    const n = this.u8()
    if (n === 0 || n > MAX_REF) throw new ErrorCodec('ref: longitud no valida')
    const t = this.toma(n)
    if (t.some((x) => x > 0x7f)) throw new ErrorCodec('ref: no es ASCII')
    return String.fromCharCode(...t)
  }
  pos() {
    const dx = this.i16(), dy = this.i16()
    return dx === SIN_POSICION && dy === SIN_POSICION ? null : [dx, dy]
  }
  resto() { return this.d.subarray(this.i) }
  fin() { if (this.i !== this.d.length) throw new ErrorCodec('bytes sobrantes al final del mensaje') }
}

const o0 = (v) => v || 0

// --- Codificar -----------------------------------------------------------------

// Convierte un mensaje (objeto) en los bytes (Uint8Array) que se envian por radio
export function codificar(m) {
  const tipo = m.tipo
  if (!(tipo in TIPOS)) throw new ErrorCodec(`tipo desconocido ${JSON.stringify(tipo)}`)
  const w = new Escritor()
  w.u8((VERSION << 5) | TIPOS[tipo], 'tipo')
  w.u16(m.evento, 'evento')
  w.u16(m.seq, 'seq')
  w.u32(m.ts, 'ts')

  switch (tipo) {
    case 'ALTA':
      w.ref(m.ref)
      w.u8((indice(COLORES, m.color, 'color') << 5)
        | (indice(SEXOS, m.sexo ?? 'NSNC', 'sexo') << 3)
        | indice(GRUPOS_EDAD, m.grupo_edad ?? '', 'grupo_edad'), 'datos')
      w.u8(m.edad == null ? 0 : Math.min(uint(m.edad, 16, 'edad'), 255), 'edad')
      w.u8((uint(o0(m.paso_start), 3, 'paso_start') << 5) | mascara(ACTUACIONES, m.actuaciones, 'actuaciones'), 'start')
      w.pos(m.pos)
      break
    case 'RETRIAJE':
      w.ref(m.ref)
      w.u8(indice(COLORES, m.color, 'color'), 'color')
      w.pos(m.pos)
      break
    case 'ESTADO':
      w.ref(m.ref)
      w.u8(indice(ESTADOS, m.estado, 'estado'), 'estado')
      w.u8(o0(m.psa), 'psa')
      break
    case 'SOLICITUD_TRASLADO':
      w.ref(m.ref)
      w.u8((indice(PRIORIDADES_EVACUACION, m.prioridad_evacuacion ?? '', 'prioridad_evacuacion') << 4)
        | indice(RECURSOS, m.recurso ?? '', 'recurso'), 'traslado')
      break
    case 'SEGUNDO_TRIAJE_MIN':
      w.ref(m.ref)
      w.u8((indice(PRIORIDADES_TRATAMIENTO, m.prioridad_tratamiento ?? '', 'prioridad_tratamiento') << 4)
        | indice(PRIORIDADES_EVACUACION, m.prioridad_evacuacion ?? '', 'prioridad_evacuacion'), 'prioridades')
      for (const campo of ['gcs', 'spo2', 'fc']) w.u8(o0(m[campo]), campo)
      break
    case 'ACK_APP':
      for (const s of m.seqs || []) w.u16(s, 'seqs')
      break
    case 'HOLA':
      w.u8(m.funcion ? indice(FUNCIONES, m.funcion, 'funcion') + 1 : 0, 'funcion')
      w.u16(o0(m.usuario), 'usuario')
      w.u8(m.bateria == null ? 255 : m.bateria, 'bateria')
      break
    case 'ACK_SERV':
      for (const r of m.resultados || []) {
        w.u16(r.seq, 'seq')
        w.u8(indice(RESULTADOS, r.resultado, 'resultado'), 'resultado')
        w.u8(o0(r.motivo), 'motivo')
      }
      break
    case 'HOSPITAL_ASIGNADO':
      w.ref(m.ref)
      w.u8(m.hospital, 'hospital')
      w.u8(indice(PRIORIDADES_EVACUACION, m.prioridad_evacuacion ?? '', 'prioridad_evacuacion'), 'prioridad')
      break
    case 'AMBULANCIA_ASIGNADA':
      w.ref(m.ref)
      w.u8(m.ambulancia, 'ambulancia')
      w.u8(indice(RECURSOS, m.recurso ?? '', 'recurso'), 'recurso')
      break
    case 'ALARMA':
      w.u16(mascara(FUNCIONES, m.funciones, 'funciones'), 'funciones')
      w.u8(o0(m.codigo), 'codigo')
      w.bytes(recortaUtf8(m.texto, MAX_TEXTO_ALARMA))
      break
    case 'RESUMEN':
      for (const c of COLORES) w.u8(Math.min(uint(o0(m.colores?.[c]), 16, 'colores'), 255), 'colores')
      for (const e of ESTADOS_RESUMEN) w.u8(Math.min(uint(o0(m.estados?.[e]), 16, 'estados'), 255), 'estados')
      break
    case 'CATALOGO_VER':
      w.u8(m.version, 'version')
      break
  }
  if (w.b.length > MAX_CARGA) throw new ErrorCodec(`mensaje de ${w.b.length} bytes; el maximo es ${MAX_CARGA}`)
  return Uint8Array.from(w.b)
}

// --- Decodificar ---------------------------------------------------------------

// Convierte los bytes recibidos por radio en un mensaje con todos sus campos
export function decodificar(datos) {
  const d = datos instanceof Uint8Array ? datos : Uint8Array.from(datos)
  if (d.length < TAM_CABECERA) throw new ErrorCodec('mensaje incompleto')
  const vt = d[0]
  if (vt >> 5 !== VERSION) throw new ErrorCodec(`version ${vt >> 5} no soportada`)
  const tipo = NOMBRES_TIPO[vt & 0x1f]
  if (!tipo) throw new ErrorCodec(`tipo ${vt & 0x1f} desconocido`)
  const r = new Lector(d, 1)
  const m = { tipo, evento: r.u16(), seq: r.u16(), ts: ((r.u16() << 16) >>> 0) + r.u16() }
  let b

  switch (tipo) {
    case 'ALTA':
      m.ref = r.ref()
      b = r.u8()
      m.color = deTabla(COLORES, b >> 5, 'color')
      m.sexo = deTabla(SEXOS, (b >> 3) & 0x3, 'sexo')
      m.grupo_edad = deTabla(GRUPOS_EDAD, b & 0x7, 'grupo_edad')
      m.edad = r.u8() || null
      b = r.u8()
      m.paso_start = b >> 5 || null
      m.actuaciones = deMascara(ACTUACIONES, b & 0x1f, 'actuaciones')
      m.pos = r.pos()
      break
    case 'RETRIAJE':
      m.ref = r.ref()
      m.color = deTabla(COLORES, r.u8(), 'color')
      m.pos = r.pos()
      break
    case 'ESTADO':
      m.ref = r.ref()
      m.estado = deTabla(ESTADOS, r.u8(), 'estado')
      m.psa = r.u8() || null
      break
    case 'SOLICITUD_TRASLADO':
      m.ref = r.ref()
      b = r.u8()
      m.prioridad_evacuacion = deTabla(PRIORIDADES_EVACUACION, b >> 4, 'prioridad_evacuacion')
      m.recurso = deTabla(RECURSOS, b & 0xf, 'recurso')
      break
    case 'SEGUNDO_TRIAJE_MIN':
      m.ref = r.ref()
      b = r.u8()
      m.prioridad_tratamiento = deTabla(PRIORIDADES_TRATAMIENTO, b >> 4, 'prioridad_tratamiento')
      m.prioridad_evacuacion = deTabla(PRIORIDADES_EVACUACION, b & 0xf, 'prioridad_evacuacion')
      for (const campo of ['gcs', 'spo2', 'fc']) m[campo] = r.u8() || null
      break
    case 'ACK_APP':
      if (r.resto().length % 2) throw new ErrorCodec('ACK_APP: longitud no valida')
      m.seqs = []
      while (r.resto().length) m.seqs.push(r.u16())
      break
    case 'HOLA': {
      const f = r.u8()
      m.funcion = f ? deTabla(FUNCIONES, f - 1, 'funcion') : null
      m.usuario = r.u16() || null
      const bateria = r.u8()
      m.bateria = bateria === 255 ? null : bateria
      break
    }
    case 'ACK_SERV':
      if (r.resto().length % 4) throw new ErrorCodec('ACK_SERV: longitud no valida')
      m.resultados = []
      while (r.resto().length) {
        const seq = r.u16()
        m.resultados.push({ seq, resultado: deTabla(RESULTADOS, r.u8(), 'resultado'), motivo: r.u8() })
      }
      break
    case 'HOSPITAL_ASIGNADO':
      m.ref = r.ref()
      m.hospital = r.u8()
      m.prioridad_evacuacion = deTabla(PRIORIDADES_EVACUACION, r.u8(), 'prioridad_evacuacion')
      break
    case 'AMBULANCIA_ASIGNADA':
      m.ref = r.ref()
      m.ambulancia = r.u8()
      m.recurso = deTabla(RECURSOS, r.u8(), 'recurso')
      break
    case 'ALARMA': {
      m.funciones = deMascara(FUNCIONES, r.u16(), 'funciones')
      m.codigo = r.u8()
      const texto = r.toma(r.resto().length)
      if (texto.length > MAX_TEXTO_ALARMA) throw new ErrorCodec('ALARMA: texto demasiado largo')
      try {
        m.texto = new TextDecoder('utf-8', { fatal: true }).decode(texto)
      } catch {
        throw new ErrorCodec('ALARMA: texto no es UTF-8')
      }
      break
    }
    case 'RESUMEN':
      m.colores = Object.fromEntries(COLORES.map((c) => [c, r.u8()]))
      m.estados = Object.fromEntries(ESTADOS_RESUMEN.map((e) => [e, r.u8()]))
      break
    case 'CATALOGO_VER':
      m.version = r.u8()
      break
  }
  r.fin()
  return m
}

export const claveIdempotencia = (nodoOrigen, m) => `${nodoOrigen}:${m.evento}:${m.seq}`

export const aHex = (datos) => Array.from(datos, (x) => x.toString(16).padStart(2, '0')).join('')
export const deHex = (hex) => Uint8Array.from(hex.match(/../g) || [], (x) => parseInt(x, 16))
