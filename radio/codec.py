"""Formato compacto de los mensajes de radio LoRa/Meshtastic de IMV_T (version 1).

Cada mensaje viaja como carga de un paquete Meshtastic por el puerto PRIVATE_APP (256).
Este modulo y ortack_imv/src/radio/codec.js deben producir exactamente los mismos bytes:
los dos se prueban contra radio/vectores_codec.json.

Especificacion: docs/FORMATO_RADIO.md. Las tablas de codigos solo pueden crecer por el
final; cambiar el orden rompe la compatibilidad con los nodos que ya esten en uso.

Uso:
    datos = codificar({'tipo': 'ALTA', 'evento': 7, 'seq': 12, 'ts': 1765620000, 'ref': 'TASSICA-2-0153', ...})
    mensaje = decodificar(datos)
"""
import math
import struct

VERSION = 1
PUERTO_MESHTASTIC = 256          # PortNum.PRIVATE_APP
MAX_CARGA = 233                  # bytes utiles de un paquete Meshtastic
MAX_REF = 32                     # longitud maxima del numero de tarjeta
MAX_TEXTO_ALARMA = 40            # bytes UTF-8
SIN_POSICION = 0x7FFF            # valor de dx/dy cuando no hay posicion
LIMITE_POS = 32766               # metros (+-) respecto al centro del evento
CABECERA = struct.Struct('>BHHI')  # ver|tipo, evento, seq, ts

# --- Tablas de codigos (solo crecer por el final) ------------------------------
COLORES = ('VERDE', 'AMARILLO', 'ROJO', 'AZUL', 'NEGRO')
SEXOS = ('NSNC', 'HOMBRE', 'MUJER')
GRUPOS_EDAD = ('', 'BEBE', 'NINO', 'ADULTO', 'ANCIANO')
ACTUACIONES = ('CONTROL_HEMORRAGIAS', 'APERTURA_VIA_AEREA', 'INSUFLACIONES_NINO', 'GUEDEL', 'ANALGESIA')
ESTADOS = ('TRIADO', 'EN_PSA', 'PENDIENTE_EVACUACION', 'EVACUADO', 'EN_HOSPITAL', 'ALTA_IN_SITU', 'EXITUS')
PRIORIDADES_TRATAMIENTO = ('', 'P1', 'P2', 'P3')
PRIORIDADES_EVACUACION = ('', 'T1', 'T2', 'T3', 'EXPECTANTE')
RECURSOS = ('', 'SVA', 'SVB', 'HELICOPTERO', 'OTRO')
FUNCIONES = ('JEFE_DISPOSITIVO', 'MANDO_TRIAGE', 'RESPONSABLE_RECURSOS', 'MANDO_ASISTENCIAL',
             'REGISTRO_FILIACION', 'RESPONSABLE_EVACUACION', 'EGI_SCU', 'ENTRADA_PSA', 'RESPONSABLE_NORIA')
RESULTADOS = ('APLICADA', 'DUPLICADA', 'RECHAZADA')
ESTADOS_RESUMEN = ('EN_PSA', 'PENDIENTE_EVACUACION', 'EVACUADO', 'ALTA_IN_SITU', 'EXITUS')

# Tipos de mensaje: 1-15 subida (campo -> mando), 16-31 bajada (mando -> campo)
TIPOS = {
    'ALTA': 1, 'RETRIAJE': 2, 'ESTADO': 3, 'SOLICITUD_TRASLADO': 4, 'SEGUNDO_TRIAJE_MIN': 5,
    'ACK_APP': 6, 'HOLA': 7,
    'ACK_SERV': 16, 'HOSPITAL_ASIGNADO': 17, 'AMBULANCIA_ASIGNADA': 18, 'ALARMA': 19,
    'RESUMEN': 20, 'CATALOGO_VER': 21,
}
NOMBRES_TIPO = {v: k for k, v in TIPOS.items()}


class ErrorCodec(ValueError):
    """Mensaje que no se puede codificar o bytes que no son un mensaje valido."""


# --- Utilidades ------------------------------------------------------------------

def _indice(tabla, valor, campo):
    try:
        return tabla.index(valor)
    except ValueError:
        raise ErrorCodec(f'{campo}: valor desconocido {valor!r}')


def _de_tabla(tabla, i, campo):
    if i >= len(tabla):
        raise ErrorCodec(f'{campo}: codigo desconocido {i}')
    return tabla[i]


def _uint(valor, bits, campo):
    if not isinstance(valor, int) or isinstance(valor, bool) or not 0 <= valor < (1 << bits):
        raise ErrorCodec(f'{campo}: debe ser un entero entre 0 y {(1 << bits) - 1}')
    return valor


def _mascara(tabla, valores, campo):
    m = 0
    for v in valores:
        m |= 1 << _indice(tabla, v, campo)
    return m


def _de_mascara(tabla, m, campo):
    if m >> len(tabla):
        raise ErrorCodec(f'{campo}: bits desconocidos')
    return [v for i, v in enumerate(tabla) if m & (1 << i)]


def posicion_a_metros(lat, lon, lat0, lon0):
    """Desplazamiento (este, norte) en metros respecto al centro del evento, recortado a +-32766."""
    r = 6371000.0
    dx = math.radians(lon - lon0) * r * math.cos(math.radians(lat0))
    dy = math.radians(lat - lat0) * r
    recorta = lambda v: max(-LIMITE_POS, min(LIMITE_POS, int(round(v))))
    return recorta(dx), recorta(dy)


def metros_a_posicion(dx, dy, lat0, lon0):
    r = 6371000.0
    lat = lat0 + math.degrees(dy / r)
    lon = lon0 + math.degrees(dx / (r * math.cos(math.radians(lat0))))
    return lat, lon


class _Escritor:
    def __init__(self):
        self.b = bytearray()

    def u8(self, v, campo):
        self.b.append(_uint(v, 8, campo))

    def u16(self, v, campo):
        self.b += struct.pack('>H', _uint(v, 16, campo))

    def ref(self, ref):
        if not isinstance(ref, str) or not ref:
            raise ErrorCodec('ref: numero de tarjeta vacio')
        try:
            datos = ref.encode('ascii')
        except UnicodeEncodeError:
            raise ErrorCodec('ref: solo caracteres ASCII')
        if len(datos) > MAX_REF:
            raise ErrorCodec(f'ref: mas de {MAX_REF} caracteres')
        self.b.append(len(datos))
        self.b += datos

    def pos(self, pos):
        if pos is None:
            self.b += struct.pack('>hh', SIN_POSICION, SIN_POSICION)
            return
        dx, dy = pos
        for v in (dx, dy):
            if not isinstance(v, int) or not -LIMITE_POS <= v <= LIMITE_POS:
                raise ErrorCodec(f'pos: metros fuera de rango (+-{LIMITE_POS})')
        self.b += struct.pack('>hh', dx, dy)


class _Lector:
    def __init__(self, datos, inicio):
        self.d = datos
        self.i = inicio

    def _toma(self, n):
        if self.i + n > len(self.d):
            raise ErrorCodec('mensaje incompleto')
        trozo = self.d[self.i:self.i + n]
        self.i += n
        return trozo

    def u8(self):
        return self._toma(1)[0]

    def u16(self):
        return struct.unpack('>H', self._toma(2))[0]

    def ref(self):
        n = self.u8()
        if not 0 < n <= MAX_REF:
            raise ErrorCodec('ref: longitud no valida')
        try:
            return self._toma(n).decode('ascii')
        except UnicodeDecodeError:
            raise ErrorCodec('ref: no es ASCII')

    def pos(self):
        dx, dy = struct.unpack('>hh', self._toma(4))
        return None if (dx, dy) == (SIN_POSICION, SIN_POSICION) else [dx, dy]

    def resto(self):
        return self.d[self.i:]

    def fin(self):
        if self.i != len(self.d):
            raise ErrorCodec('bytes sobrantes al final del mensaje')


def _recorta_utf8(texto, max_bytes):
    datos = texto.encode('utf-8')[:max_bytes]
    return datos.decode('utf-8', errors='ignore').encode('utf-8')


# --- Codificar -----------------------------------------------------------------

def codificar(m):
    """Convierte un mensaje (dict) en los bytes que se envian por radio."""
    tipo = m.get('tipo')
    if tipo not in TIPOS:
        raise ErrorCodec(f'tipo desconocido {tipo!r}')
    w = _Escritor()
    w.b += CABECERA.pack((VERSION << 5) | TIPOS[tipo], _uint(m.get('evento'), 16, 'evento'),
                         _uint(m.get('seq'), 16, 'seq'), _uint(m.get('ts'), 32, 'ts'))

    if tipo == 'ALTA':
        w.ref(m['ref'])
        w.u8((_indice(COLORES, m['color'], 'color') << 5)
             | (_indice(SEXOS, m.get('sexo', 'NSNC'), 'sexo') << 3)
             | _indice(GRUPOS_EDAD, m.get('grupo_edad', ''), 'grupo_edad'), 'datos')
        edad = m.get('edad')
        w.u8(0 if edad is None else min(_uint(edad, 16, 'edad'), 255), 'edad')
        paso = m.get('paso_start') or 0
        w.u8((_uint(paso, 3, 'paso_start') << 5)
             | _mascara(ACTUACIONES, m.get('actuaciones', []), 'actuaciones'), 'start')
        w.pos(m.get('pos'))
    elif tipo == 'RETRIAJE':
        w.ref(m['ref'])
        w.u8(_indice(COLORES, m['color'], 'color'), 'color')
        w.pos(m.get('pos'))
    elif tipo == 'ESTADO':
        w.ref(m['ref'])
        w.u8(_indice(ESTADOS, m['estado'], 'estado'), 'estado')
        w.u8(m.get('psa') or 0, 'psa')
    elif tipo == 'SOLICITUD_TRASLADO':
        w.ref(m['ref'])
        w.u8((_indice(PRIORIDADES_EVACUACION, m.get('prioridad_evacuacion', ''), 'prioridad_evacuacion') << 4)
             | _indice(RECURSOS, m.get('recurso', ''), 'recurso'), 'traslado')
    elif tipo == 'SEGUNDO_TRIAJE_MIN':
        w.ref(m['ref'])
        w.u8((_indice(PRIORIDADES_TRATAMIENTO, m.get('prioridad_tratamiento', ''), 'prioridad_tratamiento') << 4)
             | _indice(PRIORIDADES_EVACUACION, m.get('prioridad_evacuacion', ''), 'prioridad_evacuacion'), 'prioridades')
        for campo in ('gcs', 'spo2', 'fc'):
            w.u8(m.get(campo) or 0, campo)
    elif tipo == 'ACK_APP':
        for s in m.get('seqs', []):
            w.u16(s, 'seqs')
    elif tipo == 'HOLA':
        w.u8(_indice(FUNCIONES, m['funcion'], 'funcion') + 1 if m.get('funcion') else 0, 'funcion')
        w.u16(m.get('usuario') or 0, 'usuario')
        bateria = m.get('bateria')
        w.u8(255 if bateria is None else bateria, 'bateria')
    elif tipo == 'ACK_SERV':
        for r in m.get('resultados', []):
            w.u16(r['seq'], 'seq')
            w.u8(_indice(RESULTADOS, r['resultado'], 'resultado'), 'resultado')
            w.u8(r.get('motivo') or 0, 'motivo')
    elif tipo == 'HOSPITAL_ASIGNADO':
        w.ref(m['ref'])
        w.u8(m['hospital'], 'hospital')
        w.u8(_indice(PRIORIDADES_EVACUACION, m.get('prioridad_evacuacion', ''), 'prioridad_evacuacion'), 'prioridad')
    elif tipo == 'AMBULANCIA_ASIGNADA':
        w.ref(m['ref'])
        w.u8(m['ambulancia'], 'ambulancia')
        w.u8(_indice(RECURSOS, m.get('recurso', ''), 'recurso'), 'recurso')
    elif tipo == 'ALARMA':
        w.u16(_mascara(FUNCIONES, m.get('funciones', []), 'funciones'), 'funciones')
        w.u8(m.get('codigo') or 0, 'codigo')
        w.b += _recorta_utf8(m.get('texto', ''), MAX_TEXTO_ALARMA)
    elif tipo == 'RESUMEN':
        colores, estados = m.get('colores', {}), m.get('estados', {})
        for c in COLORES:
            w.u8(min(_uint(colores.get(c, 0), 16, 'colores'), 255), 'colores')
        for e in ESTADOS_RESUMEN:
            w.u8(min(_uint(estados.get(e, 0), 16, 'estados'), 255), 'estados')
    elif tipo == 'CATALOGO_VER':
        w.u8(m['version'], 'version')

    if len(w.b) > MAX_CARGA:
        raise ErrorCodec(f'mensaje de {len(w.b)} bytes; el maximo es {MAX_CARGA}')
    return bytes(w.b)


# --- Decodificar ---------------------------------------------------------------

def decodificar(datos):
    """Convierte los bytes recibidos por radio en un mensaje (dict) con todos sus campos."""
    datos = bytes(datos)
    if len(datos) < CABECERA.size:
        raise ErrorCodec('mensaje incompleto')
    vt, evento, seq, ts = CABECERA.unpack_from(datos)
    if vt >> 5 != VERSION:
        raise ErrorCodec(f'version {vt >> 5} no soportada')
    tipo = NOMBRES_TIPO.get(vt & 0x1F)
    if tipo is None:
        raise ErrorCodec(f'tipo {vt & 0x1F} desconocido')
    m = {'tipo': tipo, 'evento': evento, 'seq': seq, 'ts': ts}
    r = _Lector(datos, CABECERA.size)

    if tipo == 'ALTA':
        m['ref'] = r.ref()
        b = r.u8()
        m['color'] = _de_tabla(COLORES, b >> 5, 'color')
        m['sexo'] = _de_tabla(SEXOS, (b >> 3) & 0x3, 'sexo')
        m['grupo_edad'] = _de_tabla(GRUPOS_EDAD, b & 0x7, 'grupo_edad')
        edad = r.u8()
        m['edad'] = edad or None
        b = r.u8()
        m['paso_start'] = (b >> 5) or None
        m['actuaciones'] = _de_mascara(ACTUACIONES, b & 0x1F, 'actuaciones')
        m['pos'] = r.pos()
    elif tipo == 'RETRIAJE':
        m['ref'] = r.ref()
        m['color'] = _de_tabla(COLORES, r.u8(), 'color')
        m['pos'] = r.pos()
    elif tipo == 'ESTADO':
        m['ref'] = r.ref()
        m['estado'] = _de_tabla(ESTADOS, r.u8(), 'estado')
        m['psa'] = r.u8() or None
    elif tipo == 'SOLICITUD_TRASLADO':
        m['ref'] = r.ref()
        b = r.u8()
        m['prioridad_evacuacion'] = _de_tabla(PRIORIDADES_EVACUACION, b >> 4, 'prioridad_evacuacion')
        m['recurso'] = _de_tabla(RECURSOS, b & 0xF, 'recurso')
    elif tipo == 'SEGUNDO_TRIAJE_MIN':
        m['ref'] = r.ref()
        b = r.u8()
        m['prioridad_tratamiento'] = _de_tabla(PRIORIDADES_TRATAMIENTO, b >> 4, 'prioridad_tratamiento')
        m['prioridad_evacuacion'] = _de_tabla(PRIORIDADES_EVACUACION, b & 0xF, 'prioridad_evacuacion')
        for campo in ('gcs', 'spo2', 'fc'):
            m[campo] = r.u8() or None
    elif tipo == 'ACK_APP':
        if len(r.resto()) % 2:
            raise ErrorCodec('ACK_APP: longitud no valida')
        m['seqs'] = [r.u16() for _ in range(len(r.resto()) // 2)]
    elif tipo == 'HOLA':
        f = r.u8()
        m['funcion'] = _de_tabla(FUNCIONES, f - 1, 'funcion') if f else None
        m['usuario'] = r.u16() or None
        bateria = r.u8()
        m['bateria'] = None if bateria == 255 else bateria
    elif tipo == 'ACK_SERV':
        if len(r.resto()) % 4:
            raise ErrorCodec('ACK_SERV: longitud no valida')
        m['resultados'] = []
        for _ in range(len(r.resto()) // 4):
            s = r.u16()
            m['resultados'].append({'seq': s, 'resultado': _de_tabla(RESULTADOS, r.u8(), 'resultado'),
                                    'motivo': r.u8()})
    elif tipo == 'HOSPITAL_ASIGNADO':
        m['ref'] = r.ref()
        m['hospital'] = r.u8()
        m['prioridad_evacuacion'] = _de_tabla(PRIORIDADES_EVACUACION, r.u8(), 'prioridad_evacuacion')
    elif tipo == 'AMBULANCIA_ASIGNADA':
        m['ref'] = r.ref()
        m['ambulancia'] = r.u8()
        m['recurso'] = _de_tabla(RECURSOS, r.u8(), 'recurso')
    elif tipo == 'ALARMA':
        m['funciones'] = _de_mascara(FUNCIONES, r.u16(), 'funciones')
        m['codigo'] = r.u8()
        texto = r.resto()
        if len(texto) > MAX_TEXTO_ALARMA:
            raise ErrorCodec('ALARMA: texto demasiado largo')
        try:
            m['texto'] = texto.decode('utf-8')
        except UnicodeDecodeError:
            raise ErrorCodec('ALARMA: texto no es UTF-8')
        r.i = len(datos)
    elif tipo == 'RESUMEN':
        m['colores'] = {c: r.u8() for c in COLORES}
        m['estados'] = {e: r.u8() for e in ESTADOS_RESUMEN}
    elif tipo == 'CATALOGO_VER':
        m['version'] = r.u8()
    r.fin()
    return m


def clave_idempotencia(nodo_origen, mensaje):
    """Clave unica de una operacion recibida por radio: nodo emisor + evento + secuencia."""
    return f"{nodo_origen}:{mensaje['evento']}:{mensaje['seq']}"
