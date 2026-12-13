"""Pruebas de la radio con Django: API del puente, idempotencia y bandeja de salida.
    python manage.py test radio --settings=IMV_T.settings_demo
"""
import time
import uuid
from datetime import timedelta

from django.contrib.auth.models import User
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from tarjetas.models import (Destino, Evento, Historial, MensajeRadioSaliente, NodoRadio, OperacionRecibida,
                             PerfilUsuario, Psa, Roll, Tarjeta)

from .codec import codificar, decodificar

TOKEN = 'token-de-prueba'
NODO = 805725393


@override_settings(RADIO_TOKEN=TOKEN)
class RadioTests(APITestCase):
    def setUp(self):
        self.evento = Evento.objects.create(nombre='Simulacro', latitud=40.4168, longitud=-3.7038, codigo='SIM1')
        self.psa = Psa.objects.create(nombre='PSA 1', latitud=40.417, longitud=-3.703, codigo='P1', evento=self.evento)
        self.hospital = Destino.objects.create(lugar='H. 12 de Octubre', latitud=40.375, longitud=-3.698)
        self.triador = User.objects.create_user('triage', password='x')
        self.ccu = User.objects.create_user('ccu', password='x')
        self.seq = 0

    # --- utilidades ---
    def enviar(self, tipo, nodo=NODO, seq=None, ts=None, **campos):
        if seq is None:
            self.seq += 1
            seq = self.seq
        carga = codificar({'tipo': tipo, 'evento': self.evento.id, 'seq': seq, 'ts': ts or int(time.time()),
                           **campos})
        return self.client.post('/api/radio/entrada/', {'nodo': nodo, 'carga': carga.hex(), 'snr': 9.5, 'rssi': -40},
                                format='json', HTTP_X_RADIO_TOKEN=TOKEN)

    def alta(self, ref='TASSICA-2-0153', **kw):
        datos = {'ref': ref, 'color': 'ROJO', 'sexo': 'MUJER', 'grupo_edad': 'ADULTO', 'edad': 34, 'paso_start': 4,
                 'actuaciones': ['CONTROL_HEMORRAGIAS'], 'pos': [100, 200]}
        datos.update(kw)
        return self.enviar('ALTA', **datos)

    # --- seguridad ---
    def test_sin_token_no_entra(self):
        r = self.client.post('/api/radio/entrada/', {'nodo': 1, 'carga': '00'}, format='json')
        self.assertIn(r.status_code, (401, 403))
        r = self.client.get('/api/radio/salida/', HTTP_X_RADIO_TOKEN='otro')
        self.assertIn(r.status_code, (401, 403))

    @override_settings(RADIO_TOKEN='')
    def test_sin_token_configurado_queda_cerrado(self):
        r = self.client.get('/api/radio/salida/', HTTP_X_RADIO_TOKEN='')
        self.assertIn(r.status_code, (401, 403))

    # --- subida ---
    def test_alta_por_radio(self):
        r = self.alta()
        self.assertEqual(r.status_code, 200)
        self.assertEqual((r.data['resultado'], r.data['responder'], r.data['seq']), ('APLICADA', True, 1))
        t = Tarjeta.objects.get()
        self.assertEqual((t.num_t, t.triaje, t.estado_traslado, t.sexo, t.edad), ('TASSICA-2-0153', 'ROJO', 'TRIADO',
                                                                                 'MUJER', 34))
        self.assertAlmostEqual(t.latitud, 40.4168 + 200 / 111195, places=4)
        h = Historial.objects.get(accion='ALTA')
        self.assertEqual((h.canal, h.nodo), ('LORA', NODO))
        nodo = NodoRadio.objects.get(num=NODO)
        self.assertEqual((nodo.snr, nodo.rssi), (9.5, -40))

    def test_reintento_no_duplica(self):
        self.alta(seq=7)
        r = self.alta(seq=7)
        self.assertEqual(r.data['resultado'], 'DUPLICADA')
        self.assertEqual(Tarjeta.objects.count(), 1)
        self.assertEqual(Historial.objects.filter(accion='ALTA').count(), 1)

    def test_otro_nodo_con_misma_seq_es_otra_operacion(self):
        self.alta(seq=7)
        r = self.alta(seq=7, nodo=NODO + 1, ref='TASSICA-2-0154')
        self.assertEqual(r.data['resultado'], 'APLICADA')

    def test_numero_repetido(self):
        self.alta()
        r = self.alta()
        self.assertEqual((r.data['resultado'], r.data['motivo']), ('RECHAZADA', 6))
        r2 = self.alta(seq=r.data['seq'])  # el reintento da el mismo resultado
        self.assertEqual((r2.data['resultado'], r2.data['motivo']), ('RECHAZADA', 6))

    def test_tarjeta_inexistente_y_evento_inexistente(self):
        r = self.enviar('RETRIAJE', ref='NO-EXISTE', color='VERDE')
        self.assertEqual((r.data['resultado'], r.data['motivo']), ('RECHAZADA', 1))
        carga = codificar({'tipo': 'ALTA', 'evento': 999, 'seq': 50, 'ts': 0, 'ref': 'X', 'color': 'VERDE'})
        r = self.client.post('/api/radio/entrada/', {'nodo': NODO, 'carga': carga.hex()}, format='json',
                             HTTP_X_RADIO_TOKEN=TOKEN)
        self.assertEqual((r.data['resultado'], r.data['motivo']), ('RECHAZADA', 5))

    def test_paquete_corrupto_no_se_responde(self):
        r = self.client.post('/api/radio/entrada/', {'nodo': NODO, 'carga': 'ffff'}, format='json',
                             HTTP_X_RADIO_TOKEN=TOKEN)
        self.assertEqual((r.data['resultado'], r.data['motivo'], r.data['responder']), ('RECHAZADA', 9, False))

    def test_retriaje_y_retriaje_obsoleto(self):
        self.alta()
        r = self.enviar('RETRIAJE', ref='TASSICA-2-0153', color='AMARILLO')
        self.assertEqual(r.data['resultado'], 'APLICADA')
        r = self.enviar('RETRIAJE', ref='TASSICA-2-0153', color='VERDE', ts=int(time.time()) - 3600)
        self.assertEqual((r.data['resultado'], r.data['motivo']), ('RECHAZADA', 7))
        self.assertEqual(Tarjeta.objects.get().triaje, 'AMARILLO')

    def test_estados(self):
        self.alta()
        r = self.enviar('ESTADO', ref='TASSICA-2-0153', estado='EN_PSA', psa=self.psa.id)
        self.assertEqual(r.data['resultado'], 'APLICADA')
        t = Tarjeta.objects.get()
        self.assertEqual((t.estado_traslado, t.psa_id, t.latitud), ('EN_PSA', self.psa.id, self.psa.latitud))
        r = self.enviar('ESTADO', ref='TASSICA-2-0153', estado='EN_HOSPITAL')
        self.assertEqual((r.data['resultado'], r.data['motivo']), ('RECHAZADA', 2))
        r = self.enviar('ESTADO', ref='TASSICA-2-0153', estado='EXITUS')
        self.assertEqual(Tarjeta.objects.get().estado_traslado, 'EXITUS')

    def test_hola_liga_usuario_y_funcion(self):
        roll, _ = Roll.objects.get_or_create(codigo='MANDO_TRIAGE', defaults={'nombre': 'Mando de Triage'})
        r = self.enviar('HOLA', funcion='MANDO_TRIAGE', usuario=self.triador.id, bateria=80)
        self.assertEqual(r.data['resultado'], 'APLICADA')
        nodo = NodoRadio.objects.get(num=NODO)
        self.assertEqual((nodo.usuario, nodo.roll, nodo.bateria), (self.triador, roll, 80))
        self.alta()
        self.assertEqual(Historial.objects.get(accion='ALTA').usuario, self.triador)

    # --- bajada ---
    def preparar_traslado(self):
        self.alta()
        self.enviar('ESTADO', ref='TASSICA-2-0153', estado='EN_PSA', psa=self.psa.id)
        r = self.enviar('SOLICITUD_TRASLADO', ref='TASSICA-2-0153', prioridad_evacuacion='T1', recurso='SVA')
        self.assertEqual(r.data['resultado'], 'APLICADA')
        t = Tarjeta.objects.get()
        self.assertEqual((t.fase_evacuacion, t.tipo_recurso, t.prioridad_evacuacion), ('SOLICITADO', 'SVA', 'T1'))
        return t

    def test_hospital_asignado_se_envia_por_radio_y_se_confirma(self):
        t = self.preparar_traslado()
        self.client.force_authenticate(self.ccu)
        r = self.client.post(f'/api/tarjetas/{t.id}/asignar-hospital/', {'traslada_a': self.hospital.id}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.client.force_authenticate(None)

        r = self.client.get('/api/radio/salida/', HTTP_X_RADIO_TOKEN=TOKEN)
        self.assertEqual(len(r.data), 1)
        m = r.data[0]
        self.assertEqual(decodificar(bytes.fromhex(m['carga']))['hospital'], self.hospital.id)
        self.assertIsNone(m['destino'])

        self.client.post(f"/api/radio/salida/{m['id']}/estado/", {'estado': 'ENVIADO'}, format='json',
                         HTTP_X_RADIO_TOKEN=TOKEN)
        self.assertEqual(self.client.get('/api/radio/salida/', HTTP_X_RADIO_TOKEN=TOKEN).data, [])
        r = self.enviar('ACK_APP', seqs=[m['seq']])
        self.assertFalse(r.data['responder'])
        self.assertEqual(MensajeRadioSaliente.objects.get().estado, 'CONFIRMADO')

    def test_sin_radio_activa_no_se_encola(self):
        t = self.preparar_traslado()
        NodoRadio.objects.update(visto=timezone.now() - timedelta(days=1))
        self.client.force_authenticate(self.ccu)
        self.client.post(f'/api/tarjetas/{t.id}/asignar-hospital/', {'traslada_a': self.hospital.id}, format='json')
        self.assertFalse(MensajeRadioSaliente.objects.exists())

    def test_reintentos_y_fallido(self):
        t = self.preparar_traslado()
        self.client.force_authenticate(self.ccu)
        self.client.post(f'/api/tarjetas/{t.id}/asignar-hospital/', {'traslada_a': self.hospital.id}, format='json')
        m = MensajeRadioSaliente.objects.get()
        m.estado, m.intentos, m.enviado = 'ENVIADO', 1, timezone.now() - timedelta(minutes=2)
        m.save()
        self.assertEqual(len(self.client.get('/api/radio/salida/', HTTP_X_RADIO_TOKEN=TOKEN).data), 1)
        m.intentos = 3
        m.save()
        self.assertEqual(self.client.get('/api/radio/salida/', HTTP_X_RADIO_TOKEN=TOKEN).data, [])
        self.assertEqual(MensajeRadioSaliente.objects.get().estado, 'FALLIDO')

    def test_alarma_desde_el_puesto_de_mando(self):
        self.client.force_authenticate(self.ccu)
        r = self.client.post('/api/radio/alarma/', {'funciones': ['RESPONSABLE_EVACUACION'], 'texto': 'Salida SVA-3',
                                                    'evento': self.evento.id}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        m = decodificar(bytes(MensajeRadioSaliente.objects.get().carga))
        self.assertEqual((m['tipo'], m['funciones'], m['texto']), ('ALARMA', ['RESPONSABLE_EVACUACION'], 'Salida SVA-3'))
        r = self.client.post('/api/radio/alarma/', {'funciones': ['INVENTADA'], 'texto': 'x'}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_telemetria_de_nodos(self):
        r = self.client.post('/api/radio/nodos/', {'mando': 2608698980, 'nodos': [
            {'num': NODO, 'nombre_corto': 'T1', 'bateria': 77, 'snr': 10.75},
            {'num': 2608698980, 'nombre_corto': 'MAND'}]}, format='json', HTTP_X_RADIO_TOKEN=TOKEN)
        self.assertEqual(r.data['actualizados'], 2)
        self.assertTrue(NodoRadio.objects.get(num=2608698980).es_mando)
        self.assertEqual(NodoRadio.objects.get(num=NODO).nombre_corto, 'T1')


class IdempotenciaHttpTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('tes1', password='x')
        self.evento = Evento.objects.create(nombre='Simulacro', latitud=40.4, longitud=-3.7, codigo='SIM1')
        self.client.force_authenticate(self.user)

    def alta(self, **extra):
        datos = {'evento': self.evento.id, 'num_t': 'TASSICA-2-0001', 'triaje_ini': 'ROJO', 'sexo': 'HOMBRE'}
        datos.update(extra)
        return self.client.post('/api/tarjetas/', datos, format='json')

    def test_alta_repetida_con_mismo_id_cliente(self):
        idc = str(uuid.uuid4())
        self.assertEqual(self.alta(id_cliente=idc).status_code, 201)
        r = self.alta(id_cliente=idc)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['X-IMV-Duplicada'], '1')
        self.assertEqual(Tarjeta.objects.count(), 1)

    def test_retriaje_repetido_se_aplica_una_vez(self):
        t = self.alta().data['id']
        idc = str(uuid.uuid4())
        for _ in range(2):
            r = self.client.post(f'/api/tarjetas/{t}/retriaje/', {'triaje': 'AMARILLO', 'id_cliente': idc},
                                 format='json')
            self.assertEqual(r.status_code, 200)
        self.assertEqual(Historial.objects.filter(accion='RETRIAJE').count(), 1)

    def test_id_cliente_no_valido(self):
        self.assertEqual(self.alta(id_cliente='no-es-uuid').status_code, 400)

    def test_completar_alta_que_llego_por_radio(self):
        t = Tarjeta.objects.create(evento=self.evento, num_t='TASSICA-2-0001', triaje_ini='ROJO', triaje='ROJO',
                                   sexo='NSNC')
        OperacionRecibida.objects.create(clave=f'lora:{NODO}:{self.evento.id}:5', canal='LORA', tipo='ALTA', tarjeta=t,
                                         resultado='APLICADA')
        r = self.alta(clave_radio=f'{NODO}:{self.evento.id}:5', sexo='HOMBRE', filiacion='Juan Perez',
                      telefono_familia='600000000')
        self.assertEqual(r.status_code, 200, r.data)
        t.refresh_from_db()
        self.assertEqual((t.filiacion, t.sexo, Tarjeta.objects.count()), ('Juan Perez', 'HOMBRE', 1))
        self.assertEqual(Historial.objects.get(tarjeta=t).accion, 'EDICION')
