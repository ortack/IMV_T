from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from tarjetas.models import Evento, Psa, Destino, Patologia, Tarjeta, Historial, Roll


class FlujoTarjetaTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user('tes1', password='clave-segura-123')
        self.evento = Evento.objects.create(nombre='Simulacro', latitud=40.4, longitud=-3.7, codigo='SIM1')
        self.psa = Psa.objects.create(nombre='PSA 1', latitud=40.4, longitud=-3.7, codigo='P1', evento=self.evento)
        self.hospital = Destino.objects.create(lugar='H. 12 de Octubre')
        self.patologia = Patologia.objects.create(tipo='Politrauma')
        self.client.force_authenticate(self.user)

    def alta(self, **extra):
        datos = {'evento': self.evento.id, 'num_t': 'TASSICA-2-0001', 'triaje_ini': 'ROJO', 'paso_start': 4,
                 'actuaciones': ['CONTROL_HEMORRAGIAS'], 'sexo': 'HOMBRE', 'grupo_edad': 'ADULTO',
                 'latitud': 40.41, 'longitud': -3.71}
        datos.update(extra)
        return self.client.post('/api/tarjetas/', datos, format='json')

    def test_requiere_autenticacion(self):
        self.client.force_authenticate(None)
        self.assertIn(self.client.get('/api/eventos/').status_code, (401, 403))

    def test_login_devuelve_token(self):
        self.client.force_authenticate(None)
        r = self.client.post('/api/login/', {'username': 'tes1', 'password': 'clave-segura-123'})
        self.assertEqual(r.status_code, 200)
        self.assertIn('token', r.data)

    def test_alta_primer_triage(self):
        r = self.alta()
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data['triaje'], 'ROJO')
        self.assertEqual(r.data['estado_traslado'], 'TRIADO')
        h = Historial.objects.get()
        self.assertEqual((h.accion, h.usuario), ('ALTA', self.user))

    def test_numero_unico_por_evento(self):
        self.alta()
        r = self.alta()
        self.assertEqual(r.status_code, 400)
        self.assertIn('num_t', r.data)

    def test_actuacion_desconocida(self):
        r = self.alta(actuaciones=['INVENTADA'])
        self.assertEqual(r.status_code, 400)

    def test_alta_negro_es_exitus(self):
        r = self.alta(triaje_ini='NEGRO', paso_start=2)
        self.assertEqual(r.data['estado_traslado'], 'EXITUS')

    def test_recorrido_completo(self):
        t = self.alta().data['id']
        r = self.client.post(f'/api/tarjetas/{t}/retriaje/', {'triaje': 'AMARILLO'}, format='json')
        self.assertEqual(r.data['triaje'], 'AMARILLO')
        r = self.client.post(f'/api/tarjetas/{t}/psa-in/', {'psa': self.psa.id, 'pos_psa': 'C3',
                                                            'filiacion': 'Juan Perez'}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data['estado_traslado'], 'EN_PSA')
        self.assertIsNotNone(r.data['psa_in'])
        r = self.client.post(f'/api/tarjetas/{t}/segundo-triaje/', {
            'prioridad_tratamiento': 'P1', 'prioridad_evacuacion': 'T1', 'fr': 32, 'gcs_o': 3, 'gcs_v': 4,
            'gcs_m': 6, 'patologia': self.patologia.id}, format='json')
        self.assertEqual(r.data['estado_traslado'], 'PENDIENTE_EVACUACION')
        self.assertEqual(r.data['gcs'], 13)
        r = self.client.post(f'/api/tarjetas/{t}/evacuacion/', {
            'traslada_a': self.hospital.id, 'traslada_por': 'UVI 12', 'tipo_recurso': 'SVA'}, format='json')
        self.assertEqual(r.data['estado_traslado'], 'EVACUADO')
        self.assertEqual(r.data['traslada_a_nombre'], 'H. 12 de Octubre')
        r = self.client.post(f'/api/tarjetas/{t}/llegada-hospital/')
        self.assertEqual(r.data['estado_traslado'], 'EN_HOSPITAL')
        acciones = list(Historial.objects.filter(tarjeta=t).values_list('accion', flat=True))
        self.assertEqual(acciones, ['ALTA', 'RETRIAJE', 'PSA_IN', 'SEGUNDO_TRIAJE', 'PSA_OUT', 'LLEGADA_HOSPITAL'])
        self.assertEqual(len(self.client.get(f'/api/tarjetas/{t}/historial/').data), 6)

    def test_transicion_no_permitida(self):
        t = self.alta().data['id']
        r = self.client.post(f'/api/tarjetas/{t}/llegada-hospital/')
        self.assertEqual(r.status_code, 409)

    def test_evacuacion_exige_hospital_y_recurso(self):
        t = self.alta().data['id']
        self.client.post(f'/api/tarjetas/{t}/psa-in/', {'psa': self.psa.id}, format='json')
        r = self.client.post(f'/api/tarjetas/{t}/evacuacion/', {}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('traslada_a', r.data)

    def test_buscar_por_numero_y_resumen(self):
        self.alta()
        self.alta(num_t='TASSICA-2-0002', triaje_ini='VERDE', paso_start=1)
        r = self.client.get('/api/tarjetas/buscar/', {'evento': self.evento.id, 'num_t': 'TASSICA-2-0002'})
        self.assertEqual(r.data['triaje'], 'VERDE')
        r = self.client.get(f'/api/eventos/{self.evento.id}/resumen/')
        self.assertEqual(r.data['total'], 2)
        self.assertEqual(r.data['por_triaje']['ROJO'], 1)
        self.assertEqual(r.data['por_triaje']['AZUL'], 0)

    def test_roles_del_protocolo(self):
        codigos = set(Roll.objects.values_list('codigo', flat=True))
        self.assertIn('RESPONSABLE_EVACUACION', codigos)


class TiempoRealTests(APITestCase):
    def test_websocket_recibe_cambios(self):
        from asgiref.sync import async_to_sync
        from channels.testing import WebsocketCommunicator
        from rest_framework.authtoken.models import Token
        from IMV_T.asgi import application
        from api.realtime import notificar_tarjeta

        user = User.objects.create_user('jefe', password='x')
        token = Token.objects.create(user=user)

        async def prueba():
            com = WebsocketCommunicator(application, f'/ws/eventos/7/?token={token.key}',
                                        headers=[(b'host', b'localhost'), (b'origin', b'http://localhost:3000')])
            conectado, _ = await com.connect()
            assert conectado
            from asgiref.sync import sync_to_async
            await sync_to_async(notificar_tarjeta)({'id': 1, 'evento': 7, 'triaje': 'ROJO'})
            msg = await com.receive_json_from(timeout=2)
            await com.disconnect()
            return msg

        msg = async_to_sync(prueba)()
        self.assertEqual(msg['tarjeta']['triaje'], 'ROJO')

    def test_websocket_sin_token_se_rechaza(self):
        from asgiref.sync import async_to_sync
        from channels.testing import WebsocketCommunicator
        from IMV_T.asgi import application

        async def prueba():
            com = WebsocketCommunicator(application, '/ws/eventos/7/', headers=[(b'host', b'localhost')])
            conectado, _ = await com.connect()
            return conectado

        self.assertFalse(async_to_sync(prueba)())
