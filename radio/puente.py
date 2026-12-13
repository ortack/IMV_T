"""Puente LoRa del puesto de mando (fase F3): une el nodo Meshtastic del puesto de mando con Django.

    nodo de mando (RAK4631 del Keepteen D5) <-USB serie-> puente <-HTTP 127.0.0.1-> Django /api/radio/

- Subida: cada paquete del puerto PRIVATE_APP (256) que oye el nodo se entrega a POST /api/radio/entrada/.
  Con lo que responde Django se arma un ACK_SERV por movil y evento, agrupando varios resultados en un
  solo paquete para gastar menos tiempo de aire.
- Bajada: cada pocos segundos pide GET /api/radio/salida/ y envia lo pendiente por orden de prioridad,
  sin pasarse del 10 % de ocupacion del canal por hora (limite legal de la banda 869,4-869,65 MHz).
  Los reintentos de lo que no confirma el movil los decide Django (vuelve a ofrecerlo tras 60 s).
- Telemetria: cada minuto manda a POST /api/radio/nodos/ los nodos oidos hace poco (bateria, SNR).

Si Django no responde, lo recibido se guarda en memoria y se reintenta: no se pierde nada de campo
mientras el puente siga vivo. Si se desconecta el USB, el transporte se vuelve a abrir solo.

Este modulo no importa Django (solo la libreria estandar y, para la radio real, `meshtastic`), asi que
se puede probar y ejecutar aparte. Uso normal en la Raspberry: `python manage.py puente_lora`.
Compatible con Python 3.9 (Raspberry Pi OS).
"""
import collections
import json
import logging
import math
import queue
import random
import threading
import time
import urllib.error
import urllib.request

from .codec import PUERTO_MESHTASTIC, ErrorCodec, codificar, decodificar

logger = logging.getLogger('radio.puente')

DIFUSION = 0xFFFFFFFF  # BROADCAST_NUM de Meshtastic


# --- Tiempo de aire --------------------------------------------------------------------------------

# Presets de Meshtastic: (factor de expansion SF, ancho de banda en Hz, tasa de codificacion 4/x)
PRESETS = {
    'SHORT_TURBO': (7, 500000, 5),
    'SHORT_FAST': (7, 250000, 5),
    'SHORT_SLOW': (8, 250000, 5),
    'MEDIUM_FAST': (9, 250000, 5),
    'MEDIUM_SLOW': (10, 250000, 5),
    'LONG_FAST': (11, 250000, 5),
    'LONG_MODERATE': (11, 125000, 8),
    'LONG_SLOW': (12, 125000, 8),
}
CABECERA_MESHTASTIC = 22  # bytes que anade Meshtastic a nuestra carga (cabecera + protobuf Data), aprox.
PREAMBULO = 16            # simbolos de preambulo que usa Meshtastic


def tiempo_aire(bytes_carga, preset='MEDIUM_FAST'):
    """Segundos en el aire de un paquete Meshtastic con `bytes_carga` bytes nuestros (formula de Semtech)."""
    sf, bw, cr = PRESETS[preset]
    t_simbolo = (2 ** sf) / bw
    de = 1 if t_simbolo > 0.016 else 0  # optimizacion de baja tasa (SF11-12 a 125 kHz)
    pl = bytes_carga + CABECERA_MESHTASTIC
    n = math.ceil((8 * pl - 4 * sf + 28 + 16) / (4 * (sf - 2 * de)))
    simbolos = 8 + max(n * cr, 0)
    return (PREAMBULO + 4.25) * t_simbolo + simbolos * t_simbolo


class ContadorAire:
    """Tiempo de aire transmitido en la ultima hora, para no pasar del 10 % (ciclo de trabajo de la banda).

    - Alarmas y asignaciones (prioridad < PRIORIDAD_BAJA) pueden usar hasta `margen` del limite.
    - Resumenes y demas (prioridad >= PRIORIDAD_BAJA) solo mientras se haya gastado menos de `umbral_bajo`.
    - Los ACK_SERV cuentan, pero no se frenan: sin ellos los moviles reintentan y se gasta mas.
    """
    VENTANA = 3600.0
    PRIORIDAD_BAJA = 5

    def __init__(self, preset='MEDIUM_FAST', ciclo=0.10, margen=0.9, umbral_bajo=0.5, reloj=time.monotonic):
        self.preset = preset
        self.limite = ciclo * self.VENTANA
        self.margen = margen
        self.umbral_bajo = umbral_bajo
        self.reloj = reloj
        self._envios = collections.deque()  # (hora, segundos)

    def usado(self):
        corte = self.reloj() - self.VENTANA
        while self._envios and self._envios[0][0] < corte:
            self._envios.popleft()
        return sum(s for _, s in self._envios)

    def fraccion(self):
        """Parte del limite gastada (1.0 = el 10 % de la hora entero)."""
        return self.usado() / self.limite

    def puede(self, bytes_carga, prioridad):
        usado = self.usado()
        if prioridad >= self.PRIORIDAD_BAJA and usado >= self.umbral_bajo * self.limite:
            return False
        return usado + tiempo_aire(bytes_carga, self.preset) <= self.margen * self.limite

    def anotar(self, bytes_carga):
        segundos = tiempo_aire(bytes_carga, self.preset)
        self._envios.append((self.reloj(), segundos))
        return segundos


# --- Cliente de la API interna de Django -------------------------------------------------------------

class ErrorServidor(Exception):
    """Django no responde o responde con error. `reintentar` indica si merece la pena volver a probar."""

    def __init__(self, mensaje, reintentar=True):
        super().__init__(mensaje)
        self.reintentar = reintentar


class ApiServidor:
    """POST/GET a /api/radio/ con la cabecera X-Radio-Token."""

    def __init__(self, url_base, token, timeout=10):
        self.url_base = url_base.rstrip('/') + '/'
        self.token = token
        self.timeout = timeout

    def _peticion(self, metodo, ruta, datos=None):
        cuerpo = json.dumps(datos).encode() if datos is not None else None
        req = urllib.request.Request(self.url_base + ruta, data=cuerpo, method=metodo, headers={
            'X-Radio-Token': self.token, 'Content-Type': 'application/json', 'Accept': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                texto = r.read().decode() or 'null'
        except urllib.error.HTTPError as e:
            # 5xx: fallo pasajero del servidor; 4xx: la peticion no vale y repetirla no arregla nada
            raise ErrorServidor(f'{metodo} {ruta}: HTTP {e.code}', reintentar=e.code >= 500) from e
        except (urllib.error.URLError, OSError) as e:
            raise ErrorServidor(f'{metodo} {ruta}: {e}') from e
        return json.loads(texto)

    def entrada(self, nodo, carga, snr=None, rssi=None):
        return self._peticion('POST', 'entrada/', {'nodo': nodo, 'carga': carga.hex(), 'snr': snr, 'rssi': rssi})

    def salida(self):
        return self._peticion('GET', 'salida/')

    def estado(self, mensaje_id, estado):
        return self._peticion('POST', f'salida/{mensaje_id}/estado/', {'estado': estado})

    def nodos(self, mando, nodos):
        return self._peticion('POST', 'nodos/', {'mando': mando, 'nodos': nodos})


# --- Transportes ------------------------------------------------------------------------------------

class Paquete:
    """Un paquete del puerto 256 recibido por el nodo de mando."""
    __slots__ = ('origen', 'carga', 'snr', 'rssi')

    def __init__(self, origen, carga, snr=None, rssi=None):
        self.origen, self.carga, self.snr, self.rssi = origen, bytes(carga), snr, rssi


class Transporte:
    """Interfaz comun. `recibidos` es una cola de Paquete que llena el transporte (desde su propio hilo)."""

    def __init__(self):
        self.recibidos = queue.Queue()

    def abrir(self):
        """Conecta. Lanza una excepcion si no puede."""

    def conectado(self):
        return True

    def nodo_local(self):
        """Numero de nodo del puesto de mando (o None si no se sabe)."""
        return None

    def enviar(self, carga, destino=None, quiere_ack=False):
        """Envia `carga` al nodo `destino` (None = difusion en el canal)."""
        raise NotImplementedError

    def nodos(self, max_minutos=15):
        """Nodos oidos en los ultimos `max_minutos`: [{num, nombre_corto, nombre, bateria, snr}]."""
        return []

    def tick(self):
        """Lo llama el bucle del puente en cada vuelta (el simulado lo usa para sus retardos)."""

    def cerrar(self):
        pass


class TransporteMeshtastic(Transporte):
    """Nodo Meshtastic real por USB serie (`puerto`, p. ej. /dev/ttyACM0) o por TCP (`host`, p. ej. meshtasticd)."""

    def __init__(self, puerto=None, host=None, canal=0):
        super().__init__()
        self.puerto, self.host, self.canal = puerto, host, canal
        self.interfaz = None
        self._perdida = threading.Event()

    def abrir(self):
        from pubsub import pub  # viene con la libreria meshtastic
        if self.host:
            from meshtastic.tcp_interface import TCPInterface
            self.interfaz = TCPInterface(hostname=self.host)
        else:
            from meshtastic.serial_interface import SerialInterface
            self.interfaz = SerialInterface(devPath=self.puerto)
        self._perdida.clear()
        pub.subscribe(self._al_recibir, 'meshtastic.receive')
        pub.subscribe(self._al_perder, 'meshtastic.connection.lost')
        logger.info('Conectado al nodo %s por %s', self._id(self.nodo_local()), self.host or self.puerto or 'USB')

    @staticmethod
    def _id(num):
        return f'!{num:08x}' if isinstance(num, int) else '?'

    def _al_recibir(self, packet, interface=None):
        if interface is not None and interface is not self.interfaz:
            return
        decoded = packet.get('decoded') or {}
        if decoded.get('portnum') not in ('PRIVATE_APP', PUERTO_MESHTASTIC):
            return
        origen = packet.get('from')
        if origen is None or origen == self.nodo_local():
            return
        self.recibidos.put(Paquete(origen, decoded.get('payload') or b'', packet.get('rxSnr'), packet.get('rxRssi')))

    def _al_perder(self, interface=None):
        if interface is None or interface is self.interfaz:
            logger.warning('Se ha perdido la conexion con el nodo')
            self._perdida.set()

    def conectado(self):
        return self.interfaz is not None and not self._perdida.is_set()

    def nodo_local(self):
        try:
            return self.interfaz.myInfo.my_node_num
        except AttributeError:
            return None

    def enviar(self, carga, destino=None, quiere_ack=False):
        self.interfaz.sendData(bytes(carga), destinationId=DIFUSION if destino is None else int(destino),
                               portNum=PUERTO_MESHTASTIC, wantAck=quiere_ack, channelIndex=self.canal)

    def nodos(self, max_minutos=15):
        limite = time.time() - max_minutos * 60
        propios = self.nodo_local()
        lista = []
        for n in list((getattr(self.interfaz, 'nodesByNum', None) or {}).values()):
            num = n.get('num')
            if num is None or num == propios or (n.get('lastHeard') or 0) < limite:
                continue
            usuario = n.get('user') or {}
            lista.append({'num': num, 'nombre_corto': (usuario.get('shortName') or '')[:8],
                          'nombre': (usuario.get('longName') or '')[:40],
                          'bateria': (n.get('deviceMetrics') or {}).get('batteryLevel'), 'snr': n.get('snr')})
        return lista

    def cerrar(self):
        try:
            from pubsub import pub
            pub.unsubscribe(self._al_recibir, 'meshtastic.receive')
            pub.unsubscribe(self._al_perder, 'meshtastic.connection.lost')
        except Exception:  # noqa: BLE001 - cerrar nunca debe fallar
            pass
        if self.interfaz is not None:
            try:
                self.interfaz.close()
            except Exception:  # noqa: BLE001
                pass
        self.interfaz = None


class TransporteSimulado(Transporte):
    """Radio de mentira para probar sin hardware: perdidas, retardo, duplicados y desorden configurables.

    - `campo_envia(nodo, carga)`: un movil de campo transmite hacia el puesto de mando.
    - `al_llegar_a_campo(funcion)`: se llama con (destino, carga) cuando un envio del puente llega a campo.
    - `enviados`: todo lo que ha transmitido el puente, [(destino, carga, quiere_ack)].
    """

    def __init__(self, perdida=0.0, retardo=(0.0, 0.0), duplicados=0.0, nodo_mando=0x4D414E44, semilla=None,
                 reloj=time.monotonic):
        super().__init__()
        self.perdida, self.retardo, self.duplicados = perdida, retardo, duplicados
        self.mando = nodo_mando
        self.azar = random.Random(semilla)
        self.reloj = reloj
        self.enviados = []
        self._en_vuelo = []  # (hora de llegada, orden, funcion)
        self._orden = 0
        self._a_campo = None
        self._nodos = {}
        self._bloqueo = threading.Lock()

    def nodo_local(self):
        return self.mando

    def al_llegar_a_campo(self, funcion):
        self._a_campo = funcion

    def _programar(self, accion):
        """Aplica perdida, duplicado y retardo (el retardo aleatorio ya desordena los paquetes)."""
        copias = 0 if self.azar.random() < self.perdida else 1
        if copias and self.azar.random() < self.duplicados:
            copias = 2
        with self._bloqueo:
            for _ in range(copias):
                self._orden += 1
                llegada = self.reloj() + self.azar.uniform(*self.retardo)
                self._en_vuelo.append((llegada, self._orden, accion))

    def campo_envia(self, nodo, carga, snr=8.0, rssi=-60, nombre_corto='', bateria=None):
        n = self._nodos.setdefault(nodo, {'num': nodo, 'nombre_corto': '', 'nombre': '', 'bateria': None})
        n.update({'snr': snr, 'visto': time.time()})
        if nombre_corto:
            n['nombre_corto'] = nombre_corto
        if bateria is not None:
            n['bateria'] = bateria
        self._programar(lambda: self.recibidos.put(Paquete(nodo, carga, snr, rssi)))

    def enviar(self, carga, destino=None, quiere_ack=False):
        self.enviados.append((destino, bytes(carga), quiere_ack))
        if self._a_campo:
            funcion = self._a_campo
            self._programar(lambda: funcion(destino, bytes(carga)))

    def tick(self):
        ahora = self.reloj()
        with self._bloqueo:
            listos = sorted(p for p in self._en_vuelo if p[0] <= ahora)
            self._en_vuelo = [p for p in self._en_vuelo if p[0] > ahora]
        for _, _, accion in listos:
            accion()

    def pendientes(self):
        return len(self._en_vuelo)

    def nodos(self, max_minutos=15):
        limite = time.time() - max_minutos * 60
        return [{k: v for k, v in n.items() if k != 'visto'} for n in self._nodos.values() if n['visto'] >= limite]


# --- Puente -----------------------------------------------------------------------------------------

class Puente:
    """Bucle principal. `paso()` hace una vuelta; `ejecutar()` repite hasta `parar()`."""

    def __init__(self, transporte, api, aire=None, intervalo_salida=2.0, intervalo_nodos=60.0,
                 espera_ack=1.0, max_ack=16, reloj=time.monotonic):
        self.transporte = transporte
        self.api = api
        self.reloj = reloj
        self.aire = aire or ContadorAire(reloj=reloj)
        self.intervalo_salida = intervalo_salida
        self.intervalo_nodos = intervalo_nodos
        self.espera_ack = espera_ack   # segundos que se espera para juntar varios resultados en un ACK_SERV
        self.max_ack = max_ack         # resultados por ACK_SERV como mucho (cabe hasta 56)
        self._por_entregar = collections.deque()  # paquetes que Django aun no ha aceptado
        self._acks = collections.OrderedDict()    # (nodo, evento) -> {'desde': hora, 'resultados': [..]}
        self._estados = {}                        # id de mensaje -> estado que falta comunicar a Django
        self._proxima_salida = 0.0
        self._proximos_nodos = 0.0
        self._reintento_entrega = 0.0
        self._parar = threading.Event()
        self.estadisticas = collections.Counter()

    # Subida ---------------------------------------------------------------------------------------
    def _recoger(self):
        while True:
            try:
                self._por_entregar.append(self.transporte.recibidos.get_nowait())
            except queue.Empty:
                return

    def _entregar(self):
        if self.reloj() < self._reintento_entrega:
            return
        while self._por_entregar:
            p = self._por_entregar[0]
            try:
                r = self.api.entrada(p.origen, p.carga, p.snr, p.rssi)
            except ErrorServidor as e:
                if e.reintentar:
                    logger.warning('Django no acepta el paquete de !%08x, se reintenta: %s', p.origen, e)
                    self._reintento_entrega = self.reloj() + 5
                    return
                logger.error('Paquete de !%08x descartado: %s', p.origen, e)
                self._por_entregar.popleft()
                self.estadisticas['descartados'] += 1
                continue
            self._por_entregar.popleft()
            self.estadisticas['recibidos'] += 1
            self.estadisticas[(r or {}).get('resultado', 'SIN_RESULTADO')] += 1
            logger.info('!%08x %s seq=%s -> %s%s', p.origen, r.get('tipo'), r.get('seq'), r.get('resultado'),
                        f" ({r.get('detalle')})" if r.get('detalle') else '')
            if r.get('responder') and r.get('seq') is not None and r.get('evento') is not None:
                self._anotar_ack(p.origen, r)

    def _anotar_ack(self, nodo, r):
        clave = (nodo, r['evento'])
        grupo = self._acks.setdefault(clave, {'desde': self.reloj(), 'resultados': []})
        # Si el movil repite una operacion antes de recibir el ACK, no se duplica en el mismo paquete
        grupo['resultados'] = [x for x in grupo['resultados'] if x['seq'] != r['seq']]
        grupo['resultados'].append({'seq': r['seq'], 'resultado': r['resultado'], 'motivo': r.get('motivo') or 0})

    def _enviar_acks(self, forzar=False):
        ahora = self.reloj()
        for clave in list(self._acks):
            grupo = self._acks[clave]
            if not forzar and ahora - grupo['desde'] < self.espera_ack and len(grupo['resultados']) < self.max_ack:
                continue
            nodo, evento = clave
            resultados = grupo['resultados']
            while resultados:
                lote, resultados = resultados[:self.max_ack], resultados[self.max_ack:]
                # seq 0: el ACK_SERV no se confirma; la app identifica lo confirmado por la lista de seq
                carga = codificar({'tipo': 'ACK_SERV', 'evento': evento, 'seq': 0, 'ts': int(time.time()),
                                   'resultados': lote})
                try:
                    self.transporte.enviar(carga, destino=nodo, quiere_ack=False)
                except Exception as e:  # noqa: BLE001 - sin radio: el movil reintentara y se responde entonces
                    logger.warning('No se pudo enviar ACK_SERV a !%08x: %s', nodo, e)
                    break
                self.aire.anotar(len(carga))
                self.estadisticas['acks'] += 1
            del self._acks[clave]

    # Bajada ---------------------------------------------------------------------------------------
    def _comunicar_estados(self):
        for mensaje_id, estado in list(self._estados.items()):
            try:
                self.api.estado(mensaje_id, estado)
            except ErrorServidor as e:
                if e.reintentar:
                    return
                logger.error('Estado del mensaje %s no aceptado: %s', mensaje_id, e)
            del self._estados[mensaje_id]

    def _salida(self):
        self._comunicar_estados()
        try:
            mensajes = self.api.salida()
        except ErrorServidor as e:
            logger.warning('No se pudo leer la bandeja de salida: %s', e)
            return
        for m in mensajes:
            if m['id'] in self._estados:  # ya enviado; falta decirselo a Django
                continue
            try:
                carga = bytes.fromhex(m['carga'])
            except (TypeError, ValueError):
                self._estados[m['id']] = 'FALLIDO'
                continue
            if not self.aire.puede(len(carga), m.get('prioridad', 5)):
                self.estadisticas['retenidos_por_aire'] += 1
                logger.info('Tiempo de aire al %.0f %%: se retrasa %s #%s', self.aire.fraccion() * 100,
                            m.get('tipo'), m.get('seq'))
                continue
            try:
                self.transporte.enviar(carga, destino=m.get('destino'), quiere_ack=m.get('destino') is not None)
            except Exception as e:  # noqa: BLE001
                logger.warning('No se pudo enviar el mensaje %s: %s', m['id'], e)
                return
            self.aire.anotar(len(carga))
            self.estadisticas['enviados'] += 1
            logger.info('Enviado %s #%s a %s (intento %s)', m.get('tipo'), m.get('seq'),
                        f"!{m['destino']:08x}" if m.get('destino') is not None else 'todos', m.get('intentos', 0) + 1)
            self._estados[m['id']] = 'ENVIADO'
        self._comunicar_estados()

    # Telemetria -----------------------------------------------------------------------------------
    def _telemetria(self):
        try:
            self.api.nodos(self.transporte.nodo_local(), self.transporte.nodos())
        except ErrorServidor as e:
            logger.warning('No se pudo enviar la telemetria: %s', e)

    # Bucle ----------------------------------------------------------------------------------------
    def paso(self):
        self.transporte.tick()
        self._recoger()
        self._entregar()
        self._enviar_acks()
        ahora = self.reloj()
        if ahora >= self._proxima_salida:
            self._proxima_salida = ahora + self.intervalo_salida
            self._salida()
        if ahora >= self._proximos_nodos:
            self._proximos_nodos = ahora + self.intervalo_nodos
            self._telemetria()

    def vaciar(self):
        """Entrega y responde todo lo pendiente sin esperar (para pruebas y al parar)."""
        self.transporte.tick()
        self._recoger()
        self._entregar()
        self._enviar_acks(forzar=True)

    def parar(self):
        self._parar.set()

    def ejecutar(self, pausa=0.2, reintento_conexion=10.0):
        """Bucle del servicio. Si el nodo se desconecta (USB), lo vuelve a abrir cada `reintento_conexion` s."""
        abierto = False
        while not self._parar.is_set():
            if not abierto or not self.transporte.conectado():
                if abierto:
                    self.transporte.cerrar()
                try:
                    self.transporte.abrir()
                    abierto = True
                except Exception as e:  # noqa: BLE001 - sin nodo: esperar y reintentar
                    abierto = False
                    logger.error('No se pudo abrir el nodo de radio: %s. Reintento en %.0f s', e, reintento_conexion)
                    self._parar.wait(reintento_conexion)
                    continue
            try:
                self.paso()
            except Exception:  # noqa: BLE001 - el servicio no debe caerse por un paquete raro
                logger.exception('Error en el bucle del puente')
            self._parar.wait(pausa)
        try:
            self.vaciar()
        finally:
            self.transporte.cerrar()


# --- Moviles de campo simulados (para la demo y las pruebas sin hardware) ----------------------------

class CampoSimulado:
    """Moviles de campo de mentira sobre un TransporteSimulado: dan altas y re-triajes cada cierto tiempo,
    reintentan lo que no se confirma (como hara la app) y responden ACK_APP a lo que reciben."""

    COLORES = ('VERDE', 'VERDE', 'AMARILLO', 'AMARILLO', 'ROJO', 'NEGRO')

    def __init__(self, transporte, evento, nodos=(0x7A110001, 0x7A110002, 0x7A110003), prefijo='RADIO',
                 intervalo=20.0, reintento=30.0, semilla=None, reloj=time.monotonic):
        self.t = transporte
        self.evento = evento
        self.nodos = list(nodos)
        self.prefijo = prefijo
        self.intervalo = intervalo
        self.reintento = reintento
        self.azar = random.Random(semilla)
        self.reloj = reloj
        self.seq = {n: 0 for n in self.nodos}
        self.pendientes = {}  # (nodo, seq) -> [carga, hora del ultimo envio, intentos]
        self.confirmadas = {}
        self.recibidas = []   # mensajes de bajada recibidos: (nodo, mensaje)
        self.tarjetas = []
        self._proxima = 0.0
        transporte.al_llegar_a_campo(self._recibir)

    def _enviar(self, nodo, mensaje):
        self.seq[nodo] = (self.seq[nodo] + 1) & 0xFFFF or 1
        mensaje.update({'evento': self.evento, 'seq': self.seq[nodo], 'ts': int(time.time())})
        carga = codificar(mensaje)
        self.pendientes[(nodo, self.seq[nodo])] = [carga, self.reloj(), 1]
        self.t.campo_envia(nodo, carga, nombre_corto=f'S{self.nodos.index(nodo) + 1}', bateria=90)
        return self.seq[nodo]

    def alta(self, nodo=None):
        nodo = nodo or self.azar.choice(self.nodos)
        ref = f'{self.prefijo}-{len(self.tarjetas) + 1:04d}'
        self.tarjetas.append(ref)
        return self._enviar(nodo, {'tipo': 'ALTA', 'ref': ref, 'color': self.azar.choice(self.COLORES),
                                   'sexo': self.azar.choice(('HOMBRE', 'MUJER')), 'grupo_edad': 'ADULTO',
                                   'edad': self.azar.randint(18, 90), 'paso_start': 1, 'actuaciones': [],
                                   'pos': [self.azar.randint(-300, 300), self.azar.randint(-300, 300)]})

    def retriaje(self, nodo=None):
        nodo = nodo or self.azar.choice(self.nodos)
        return self._enviar(nodo, {'tipo': 'RETRIAJE', 'ref': self.azar.choice(self.tarjetas),
                                   'color': self.azar.choice(('AMARILLO', 'ROJO')), 'pos': None})

    def _recibir(self, destino, carga):
        try:
            m = decodificar(carga)
        except ErrorCodec:
            return
        nodos = self.nodos if destino is None else [destino] if destino in self.nodos else []
        for nodo in nodos:
            self.recibidas.append((nodo, m))
            if m['tipo'] == 'ACK_SERV':
                for r in m['resultados']:
                    if self.pendientes.pop((nodo, r['seq']), None) is not None:
                        self.confirmadas[(nodo, r['seq'])] = r['resultado']
            elif m['tipo'] != 'RESUMEN':
                ack = codificar({'tipo': 'ACK_APP', 'evento': m['evento'], 'seq': 0, 'ts': int(time.time()),
                                 'seqs': [m['seq']]})
                self.t.campo_envia(nodo, ack)

    def paso(self):
        ahora = self.reloj()
        for (nodo, _seq), p in list(self.pendientes.items()):
            if ahora - p[1] >= self.reintento * 2 ** (p[2] - 1) and p[2] < 5:
                p[1], p[2] = ahora, p[2] + 1
                self.t.campo_envia(nodo, p[0])
        if self.intervalo and ahora >= self._proxima:
            self._proxima = ahora + self.intervalo
            if self.tarjetas and self.azar.random() < 0.3:
                self.retriaje()
            else:
                self.alta()


class PuenteConCampo(Puente):
    """Puente cuyo bucle tambien mueve los moviles simulados (modo demo sin hardware)."""

    def __init__(self, transporte, api, campo, **kw):
        super().__init__(transporte, api, **kw)
        self.campo = campo

    def paso(self):
        self.campo.paso()
        super().paso()
