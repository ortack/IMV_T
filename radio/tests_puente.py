"""Pruebas del puente LoRa (radio/puente.py) sin hardware.
    python manage.py test radio --settings=IMV_T.settings_demo
"""
import datetime
import unittest
from unittest import mock

from django.test import override_settings
from rest_framework.test import APITestCase

from tarjetas.models import Evento, MensajeRadioSaliente, NodoRadio, OperacionRecibida, Tarjeta

from . import avisos
from .codec import codificar, decodificar
from .puente import (CampoSimulado, ContadorAire, ErrorServidor, Puente, TransporteSimulado, tiempo_aire)

TOKEN = 'token-de-prueba'


class Reloj:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def avanza(self, s):
        self.t += s


def carga(tipo='ALTA', evento=1, seq=1, **kw):
    datos = {'ALTA': {'ref': 'T-1', 'color': 'ROJO'}, 'RETRIAJE': {'ref': 'T-1', 'color': 'AMARILLO'}}.get(tipo, {})
    datos.update(kw)
    return codificar({'tipo': tipo, 'evento': evento, 'seq': seq, 'ts': 1765620000, **datos})


class ApiFalsa:
    """Imita /api/radio/: responde APLICADA a todo, o falla si `caida`."""

    def __init__(self):
        self.caida = False
        self.rechazo_400 = False
        self.entradas, self.estados, self.telemetria = [], [], []
        self.bandeja = []

    def entrada(self, nodo, carga, snr=None, rssi=None):
        if self.caida:
            raise ErrorServidor('caida')
        if self.rechazo_400:
            raise ErrorServidor('HTTP 400', reintentar=False)
        m = decodificar(carga)
        self.entradas.append((nodo, m['seq']))
        responder = m['tipo'] not in ('ACK_APP',)
        return {'resultado': 'APLICADA', 'motivo': 0, 'detalle': '', 'responder': responder, 'tipo': m['tipo'],
                'seq': m['seq'], 'evento': m['evento']}

    def salida(self):
        if self.caida:
            raise ErrorServidor('caida')
        return [m for m in self.bandeja if m['id'] not in dict(self.estados)]

    def estado(self, mensaje_id, estado):
        if self.caida:
            raise ErrorServidor('caida')
        self.estados.append((mensaje_id, estado))

    def nodos(self, mando, nodos):
        self.telemetria.append((mando, nodos))


class TiempoAireTests(unittest.TestCase):
    def test_coincide_con_la_tabla_del_plan(self):
        # docs/PLAN_LORA_MESHTASTIC.md, seccion 5 (milisegundos)
        casos = [('MEDIUM_FAST', 12, 140), ('MEDIUM_FAST', 32, 191), ('MEDIUM_FAST', 64, 263),
                 ('SHORT_FAST', 32, 55), ('LONG_FAST', 32, 641), ('LONG_FAST', 64, 887), ('LONG_MODERATE', 32, 2000)]
        for preset, n, ms in casos:
            with self.subTest(preset=preset, bytes=n):
                self.assertAlmostEqual(tiempo_aire(n, preset) * 1000, ms, delta=ms * 0.03)

    def test_contador_respeta_el_10_por_ciento(self):
        reloj = Reloj()
        aire = ContadorAire('LONG_FAST', reloj=reloj)
        enviados = 0
        while aire.puede(64, prioridad=0):
            aire.anotar(64)
            enviados += 1
        self.assertLessEqual(aire.usado(), 0.9 * 360)
        self.assertGreater(enviados, 300)
        self.assertFalse(aire.puede(64, prioridad=0))
        reloj.avanza(3601)  # pasada la hora, se libera
        self.assertTrue(aire.puede(64, prioridad=0))

    def test_lo_poco_urgente_se_frena_antes(self):
        reloj = Reloj()
        aire = ContadorAire('LONG_FAST', reloj=reloj)
        while aire.fraccion() < 0.5:
            aire.anotar(64)
        self.assertFalse(aire.puede(20, prioridad=5))  # resumen: esperar
        self.assertTrue(aire.puede(20, prioridad=0))   # alarma: si


class PuenteTests(unittest.TestCase):
    def setUp(self):
        self.reloj = Reloj()
        self.radio = TransporteSimulado(reloj=self.reloj, semilla=1)
        self.api = ApiFalsa()
        self.puente = Puente(self.radio, self.api, reloj=self.reloj, espera_ack=1.0)

    def acks_enviados(self):
        return [(d, decodificar(c)) for d, c, _ in self.radio.enviados if decodificar(c)['tipo'] == 'ACK_SERV']

    def test_agrupa_varios_resultados_en_un_ack(self):
        for seq in (1, 2, 3):
            self.radio.campo_envia(111, carga(seq=seq, ref=f'T-{seq}'))
        self.puente.paso()
        self.assertEqual(self.acks_enviados(), [])  # aun esperando a juntar mas
        self.reloj.avanza(1.1)
        self.puente.paso()
        acks = self.acks_enviados()
        self.assertEqual(len(acks), 1)
        destino, m = acks[0]
        self.assertEqual(destino, 111)
        self.assertEqual([r['seq'] for r in m['resultados']], [1, 2, 3])

    def test_un_ack_por_movil_y_evento(self):
        self.radio.campo_envia(111, carga(seq=1))
        self.radio.campo_envia(222, carga(seq=1))
        self.radio.campo_envia(111, carga(seq=2, evento=9))
        self.puente.paso()
        self.puente.vaciar()
        claves = sorted((d, m['evento']) for d, m in self.acks_enviados())
        self.assertEqual(claves, [(111, 1), (111, 9), (222, 1)])

    def test_reintento_del_movil_no_duplica_en_el_ack(self):
        self.radio.campo_envia(111, carga(seq=5))
        self.radio.campo_envia(111, carga(seq=5))
        self.puente.vaciar()
        (_, m), = self.acks_enviados()
        self.assertEqual([r['seq'] for r in m['resultados']], [5])

    def test_ack_app_no_se_responde(self):
        self.radio.campo_envia(111, carga('ACK_APP', seqs=[4]))
        self.puente.vaciar()
        self.assertEqual(self.acks_enviados(), [])

    def test_si_django_no_responde_se_guarda_y_se_reintenta(self):
        self.api.caida = True
        self.radio.campo_envia(111, carga(seq=1))
        self.puente.paso()
        self.assertEqual(self.api.entradas, [])
        self.api.caida = False
        self.puente.paso()  # aun dentro de la espera de 5 s
        self.assertEqual(self.api.entradas, [])
        self.reloj.avanza(6)
        self.puente.paso()
        self.assertEqual(self.api.entradas, [(111, 1)])

    def test_paquete_que_django_rechaza_con_400_se_descarta(self):
        self.api.rechazo_400 = True
        self.radio.campo_envia(111, carga(seq=1))
        self.puente.paso()
        self.assertEqual(self.puente.estadisticas['descartados'], 1)
        self.assertEqual(len(self.puente._por_entregar), 0)

    def test_bandeja_de_salida_y_estado(self):
        self.api.bandeja = [{'id': 7, 'tipo': 'ALARMA', 'destino': None, 'seq': 7, 'prioridad': 0,
                             'carga': carga('ALARMA', seq=7, funciones=['MANDO_TRIAGE'], texto='hola').hex()},
                            {'id': 8, 'tipo': 'HOSPITAL_ASIGNADO', 'destino': 111, 'seq': 8, 'prioridad': 1,
                             'carga': carga('HOSPITAL_ASIGNADO', seq=8, ref='T-1', hospital=3).hex()}]
        self.puente.paso()
        self.assertEqual([(d, a) for d, _, a in self.radio.enviados], [(None, False), (111, True)])
        self.assertEqual(self.api.estados, [(7, 'ENVIADO'), (8, 'ENVIADO')])

    def test_estado_no_comunicado_se_reintenta_sin_reenviar(self):
        self.api.bandeja = [{'id': 7, 'tipo': 'ALARMA', 'destino': None, 'seq': 7, 'prioridad': 0,
                             'carga': carga('ALARMA', seq=7, texto='x').hex()}]
        original = self.api.estado
        self.api.estado = lambda *a: (_ for _ in ()).throw(ErrorServidor('caida'))
        self.puente.paso()
        self.api.estado = original
        self.reloj.avanza(3)
        self.puente.paso()
        self.assertEqual(len(self.radio.enviados), 1)  # no se manda dos veces
        self.assertEqual(self.api.estados, [(7, 'ENVIADO')])

    def test_sin_tiempo_de_aire_se_retiene_el_resumen(self):
        while self.puente.aire.fraccion() < 0.6:
            self.puente.aire.anotar(64)
        self.api.bandeja = [{'id': 9, 'tipo': 'RESUMEN', 'destino': None, 'seq': 9, 'prioridad': 5,
                             'carga': carga('RESUMEN', seq=9).hex()}]
        self.puente.paso()
        self.assertEqual(self.radio.enviados, [])
        self.assertEqual(self.api.estados, [])
        self.assertEqual(self.puente.estadisticas['retenidos_por_aire'], 1)

    def test_telemetria(self):
        self.radio.campo_envia(111, carga(seq=1), nombre_corto='T1', bateria=80)
        self.puente.paso()  # la telemetria sale en la primera vuelta, antes de oir al nodo
        self.reloj.avanza(61)
        self.puente.paso()
        mando, nodos = self.api.telemetria[-1]
        self.assertEqual(mando, self.radio.nodo_local())
        self.assertEqual([(n['num'], n['nombre_corto'], n['bateria']) for n in nodos], [(111, 'T1', 80)])


class ApiCliente:
    """La API del puente sobre el cliente de pruebas de Django (sin red)."""

    def __init__(self, client):
        self.c = client

    def _r(self, r):
        if r.status_code >= 300:
            raise ErrorServidor(f'HTTP {r.status_code}', reintentar=r.status_code >= 500)
        return r.json()

    def entrada(self, nodo, carga, snr=None, rssi=None):
        return self._r(self.c.post('/api/radio/entrada/', {'nodo': nodo, 'carga': carga.hex(), 'snr': snr,
                                                            'rssi': rssi}, format='json', HTTP_X_RADIO_TOKEN=TOKEN))

    def salida(self):
        return self._r(self.c.get('/api/radio/salida/', HTTP_X_RADIO_TOKEN=TOKEN))

    def estado(self, mensaje_id, estado):
        return self._r(self.c.post(f'/api/radio/salida/{mensaje_id}/estado/', {'estado': estado}, format='json',
                                   HTTP_X_RADIO_TOKEN=TOKEN))

    def nodos(self, mando, nodos):
        return self._r(self.c.post('/api/radio/nodos/', {'mando': mando, 'nodos': nodos}, format='json',
                                   HTTP_X_RADIO_TOKEN=TOKEN))


@override_settings(RADIO_TOKEN=TOKEN)
class PuenteConDjangoTests(APITestCase):
    """De punta a punta: moviles simulados -> radio con perdidas -> puente -> Django, y vuelta."""

    def setUp(self):
        self.evento = Evento.objects.create(nombre='Simulacro', latitud=40.4168, longitud=-3.7038, codigo='SIM1')
        self.reloj = Reloj()
        self.radio = TransporteSimulado(perdida=0.3, duplicados=0.2, retardo=(0.1, 3.0), semilla=7, reloj=self.reloj)
        self.campo = CampoSimulado(self.radio, self.evento.id, intervalo=0, reintento=30, semilla=3, reloj=self.reloj)
        self.puente = Puente(self.radio, ApiCliente(self.client), reloj=self.reloj)
        # Django mide los 60 s de espera del ACK con su reloj: que avance con el de la prueba
        inicio = datetime.datetime.now(datetime.timezone.utc)
        parche = mock.patch('django.utils.timezone.now',
                            side_effect=lambda: inicio + datetime.timedelta(seconds=self.reloj.t - 1000))
        parche.start()
        self.addCleanup(parche.stop)

    def correr(self, segundos, paso=0.5):
        fin = self.reloj.t + segundos
        while self.reloj.t < fin:
            self.campo.paso()
            self.puente.paso()
            self.reloj.avanza(paso)

    def test_altas_con_perdidas_llegan_una_vez_y_se_confirman(self):
        for _ in range(12):
            self.campo.alta()
        self.correr(600)
        self.assertEqual(self.campo.pendientes, {})
        self.assertEqual(Tarjeta.objects.filter(evento=self.evento).count(), 12)
        self.assertEqual(sorted(Tarjeta.objects.values_list('num_t', flat=True)), sorted(self.campo.tarjetas))
        self.assertEqual(OperacionRecibida.objects.filter(canal='LORA', resultado='APLICADA').count(), 12)
        self.assertTrue(set(self.campo.confirmadas.values()) <= {'APLICADA', 'DUPLICADA'})
        self.assertEqual(NodoRadio.objects.filter(es_mando=False).count(), len({n for n, _ in self.campo.confirmadas}))
        self.assertTrue(NodoRadio.objects.get(num=self.radio.nodo_local()).es_mando)

    def test_alarma_del_puesto_de_mando_llega_y_se_confirma(self):
        nodo = self.campo.nodos[0]
        self.campo.alta(nodo)
        self.correr(5)
        m = avisos.alarma(self.evento.id, [], 'Evacuar zona norte', codigo=1, destino=nodo)
        self.correr(300)
        m.refresh_from_db()
        self.assertEqual(m.estado, 'CONFIRMADO')
        recibidas = [x for n, x in self.campo.recibidas if x['tipo'] == 'ALARMA']
        self.assertTrue(recibidas)
        self.assertEqual(recibidas[0]['texto'], 'Evacuar zona norte')

    def test_alarma_sin_confirmar_acaba_fallida(self):
        m = avisos.alarma(self.evento.id, ['MANDO_TRIAGE'], 'Nadie escucha', destino=0x12345678)
        self.correr(400, paso=2)
        m.refresh_from_db()
        self.assertEqual((m.estado, m.intentos), ('FALLIDO', 3))
        self.assertEqual(MensajeRadioSaliente.objects.filter(estado='PENDIENTE').count(), 0)
