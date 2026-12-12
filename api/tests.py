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
        # Asignar no la saca del PSA: sigue pendiente hasta que se confirma la salida
        self.assertEqual(r.data['estado_traslado'], 'PENDIENTE_EVACUACION')
        self.assertIsNone(r.data['psa_out'])
        self.assertEqual(r.data['traslada_a_nombre'], 'H. 12 de Octubre')
        r = self.client.post(f'/api/tarjetas/{t}/salida/', {'traslada_por': 'UVI 14'}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data['estado_traslado'], 'EVACUADO')
        self.assertIsNotNone(r.data['psa_out'])
        self.assertEqual(r.data['traslada_por'], 'UVI 14')
        r = self.client.post(f'/api/tarjetas/{t}/llegada-hospital/')
        self.assertEqual(r.data['estado_traslado'], 'EN_HOSPITAL')
        acciones = list(Historial.objects.filter(tarjeta=t).values_list('accion', flat=True))
        self.assertEqual(acciones, ['ALTA', 'RETRIAJE', 'PSA_IN', 'SEGUNDO_TRIAJE', 'ASIGNAR_EVACUACION', 'PSA_OUT',
                                    'LLEGADA_HOSPITAL'])
        self.assertEqual(len(self.client.get(f'/api/tarjetas/{t}/historial/').data), 7)

    def test_salida_solo_desde_pendiente_con_evacuacion_asignada(self):
        t = self.alta().data['id']
        self.assertEqual(self.client.post(f'/api/tarjetas/{t}/salida/').status_code, 409)  # TRIADO
        self.client.post(f'/api/tarjetas/{t}/psa-in/', {'psa': self.psa.id}, format='json')
        self.assertEqual(self.client.post(f'/api/tarjetas/{t}/salida/').status_code, 409)  # EN_PSA
        self.client.post(f'/api/tarjetas/{t}/segundo-triaje/', {'prioridad_evacuacion': 'T1'}, format='json')
        r = self.client.post(f'/api/tarjetas/{t}/salida/')  # pendiente pero sin hospital ni equipo
        self.assertEqual(r.status_code, 409)
        self.assertIn('asignada', r.data['detail'])
        lista = self.client.get(f'/api/eventos/{self.evento.id}/tarjetas/?estado=PENDIENTE_EVACUACION&asignadas=1')
        self.assertEqual(lista.data, [])
        self.client.post(f'/api/tarjetas/{t}/evacuacion/', {
            'traslada_a': self.hospital.id, 'traslada_por': 'SVB 3', 'tipo_recurso': 'SVB'}, format='json')
        lista = self.client.get(f'/api/eventos/{self.evento.id}/tarjetas/?estado=PENDIENTE_EVACUACION&asignadas=1')
        self.assertEqual([x['id'] for x in lista.data], [t])
        self.assertEqual(self.client.post(f'/api/tarjetas/{t}/salida/').data['estado_traslado'], 'EVACUADO')
        self.assertEqual(self.client.post(f'/api/tarjetas/{t}/salida/').status_code, 409)  # ya salio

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


class EntradaDirectaTests(APITestCase):
    def setUp(self):
        from tarjetas.models import PerfilUsuario
        self.user = User.objects.create_user('registro', password='clave-segura-123')
        self.roll = Roll.objects.get(codigo='REGISTRO_FILIACION')
        PerfilUsuario.objects.create(usuario=self.user, roll=self.roll)
        self.client.force_authenticate(self.user)

    def test_me_devuelve_funcion_y_evento_activo(self):
        Evento.objects.create(nombre='Viejo', latitud=40.4, longitud=-3.7, codigo='V1')
        nuevo = Evento.objects.create(nombre='Nuevo', latitud=40.4, longitud=-3.7, codigo='N1')
        r = self.client.get('/api/me/')
        self.assertEqual(r.data['rol']['codigo'], 'REGISTRO_FILIACION')
        self.assertEqual(r.data['evento'], {'id': nuevo.id, 'nombre': 'Nuevo'})

    def test_solo_un_evento_activo(self):
        a = Evento.objects.create(nombre='A', latitud=40.4, longitud=-3.7, codigo='A')
        b = Evento.objects.create(nombre='B', latitud=40.4, longitud=-3.7, codigo='B')
        a.refresh_from_db()
        self.assertFalse(a.activo)
        self.assertTrue(b.activo)
        b.activo = False
        b.save()
        self.assertIsNone(self.client.get('/api/me/').data['evento'])

    def test_usuario_sin_funcion(self):
        otro = User.objects.create_user('sinfuncion', password='clave-segura-123')
        self.client.force_authenticate(otro)
        self.assertIsNone(self.client.get('/api/me/').data['rol'])

    def test_historial_toma_la_funcion_del_usuario(self):
        evento = Evento.objects.create(nombre='Sim', latitud=40.4, longitud=-3.7, codigo='S')
        otro_roll = Roll.objects.get(codigo='MANDO_TRIAGE')
        r = self.client.post('/api/tarjetas/', {
            'evento': evento.id, 'num_t': 'TASSICA-2-0900', 'triaje_ini': 'VERDE', 'paso_start': 1,
            'sexo': 'MUJER', 'grupo_edad': 'ADULTO', 'roll': otro_roll.id}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(Historial.objects.get(tarjeta=r.data['id']).roll, self.roll)

    def test_funcion_entrada_psa(self):
        self.assertTrue(Roll.objects.filter(codigo='ENTRADA_PSA').exists())
        e = Evento.objects.create(nombre='Sim', latitud=40.4, longitud=-3.7, codigo='S')
        datos = {'evento': e.id, 'num_t': 'TASSICA-2-0901', 'triaje_ini': 'ROJO', 'paso_start': 4,
                 'sexo': 'HOMBRE', 'grupo_edad': 'ADULTO'}
        self.client.post('/api/tarjetas/', datos, format='json')
        r = self.client.get(f'/api/eventos/{e.id}/tarjetas/?estado=TRIADO')
        self.assertEqual([x['num_t'] for x in r.data], ['TASSICA-2-0901'])

    def test_perfil_con_psa_y_filtro_por_psa(self):
        e = Evento.objects.create(nombre='Sim', latitud=40.4, longitud=-3.7, codigo='S')
        psa1 = Psa.objects.create(nombre='PSA 1', latitud=40.4, longitud=-3.7, codigo='P1', evento=e)
        psa2 = Psa.objects.create(nombre='PSA 2', latitud=40.4, longitud=-3.7, codigo='P2', evento=e)
        perfil = self.user.perfil
        perfil.psa = psa1
        perfil.save()
        self.assertEqual(self.client.get('/api/me/').data['psa'], {'id': psa1.id, 'nombre': 'PSA 1', 'camas': None})
        for num, psa in (('TASSICA-2-0911', psa1), ('TASSICA-2-0912', psa2)):
            r = self.client.post('/api/tarjetas/', {'evento': e.id, 'num_t': num, 'triaje_ini': 'AMARILLO',
                                                    'paso_start': 7, 'sexo': 'MUJER', 'grupo_edad': 'ADULTO'},
                                 format='json')
            self.client.post(f"/api/tarjetas/{r.data['id']}/psa-in/", {'psa': psa.id}, format='json')
        r = self.client.get(f'/api/eventos/{e.id}/tarjetas/?en_psa=1&psa={psa1.id}')
        self.assertEqual([x['num_t'] for x in r.data], ['TASSICA-2-0911'])


class AdministracionTests(APITestCase):
    def setUp(self):
        from tarjetas.models import PerfilUsuario
        self.PerfilUsuario = PerfilUsuario
        self.admin = User.objects.create_user('jefe', password='clave-segura-123')
        PerfilUsuario.objects.create(usuario=self.admin, roll=Roll.objects.get(codigo='JEFE_DISPOSITIVO'))
        self.normal = User.objects.create_user('triage', password='clave-segura-123')
        PerfilUsuario.objects.create(usuario=self.normal, roll=Roll.objects.get(codigo='MANDO_TRIAGE'))
        self.client.force_authenticate(self.admin)

    def test_solo_administradores(self):
        self.assertTrue(self.client.get('/api/me/').data['es_admin'])
        self.client.force_authenticate(self.normal)
        self.assertFalse(self.client.get('/api/me/').data['es_admin'])
        for ruta in ('eventos', 'psas', 'usuarios', 'destinos'):
            self.assertEqual(self.client.get(f'/api/admin/{ruta}/').status_code, 403, ruta)
        staff = User.objects.create_user('staff', password='clave-segura-123', is_staff=True)
        self.client.force_authenticate(staff)
        self.assertEqual(self.client.get('/api/admin/usuarios/').status_code, 200)

    def test_eventos_activar_y_concluir(self):
        a = self.client.post('/api/admin/eventos/', {'nombre': 'A', 'codigo': 'A', 'latitud': 40.4,
                                                     'longitud': -3.7}, format='json').data
        b = self.client.post('/api/admin/eventos/', {'nombre': 'B', 'codigo': 'B', 'latitud': 40.4,
                                                     'longitud': -3.7, 'activo': False}, format='json').data
        self.assertTrue(Evento.objects.get(id=a['id']).activo)
        self.client.patch(f"/api/admin/eventos/{b['id']}/", {'activo': True}, format='json')
        self.assertFalse(Evento.objects.get(id=a['id']).activo)
        self.assertEqual(self.client.get('/api/me/').data['evento']['id'], b['id'])
        r = self.client.post(f"/api/admin/eventos/{b['id']}/concluir/")
        self.assertFalse(r.data['activo'])
        self.assertIsNotNone(r.data['hora_conclusion'])
        self.assertEqual(self.client.delete(f"/api/admin/eventos/{b['id']}/").status_code, 405)

    def test_crear_psa(self):
        e = Evento.objects.create(nombre='E', latitud=40.4, longitud=-3.7, codigo='E')
        r = self.client.post('/api/admin/psas/', {'nombre': 'PSA 2', 'codigo': 'PSA2', 'evento': e.id,
                                                  'latitud': 40.41, 'longitud': -3.69}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual([p['nombre'] for p in self.client.get(f'/api/admin/psas/?evento={e.id}').data], ['PSA 2'])

    def test_crear_y_editar_usuario(self):
        e = Evento.objects.create(nombre='E', latitud=40.4, longitud=-3.7, codigo='E')
        psa = Psa.objects.create(nombre='PSA 1', latitud=40.4, longitud=-3.7, codigo='P1', evento=e)
        rol = Roll.objects.get(codigo='MANDO_ASISTENCIAL')
        self.assertEqual(self.client.post('/api/admin/usuarios/', {'username': 'x'}, format='json').status_code, 400)
        r = self.client.post('/api/admin/usuarios/', {'username': 'medico1', 'first_name': 'Ana', 'password': 'clave123',
                                                      'rol': rol.id, 'psa': psa.id}, format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.data['rol_nombre'], r.data['psa_nombre']), (rol.nombre, 'PSA 1'))
        self.assertNotIn('password', r.data)
        u = User.objects.get(username='medico1')
        self.assertTrue(u.check_password('clave123'))
        self.client.patch(f'/api/admin/usuarios/{u.id}/', {'password': 'nueva-clave', 'psa': None,
                                                           'is_active': False}, format='json')
        u.refresh_from_db()
        self.assertTrue(u.check_password('nueva-clave'))
        self.assertFalse(u.is_active)
        self.assertIsNone(u.perfil.psa)
        self.assertEqual(u.perfil.roll, rol)

    def test_no_puede_desactivarse_a_si_mismo(self):
        r = self.client.patch(f'/api/admin/usuarios/{self.admin.id}/', {'is_active': False}, format='json')
        self.assertEqual(r.status_code, 400)


class PosicionYCamasTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(User.objects.create_user('u', password='clave-segura-123'))
        self.e = Evento.objects.create(nombre='E', latitud=40.4, longitud=-3.7, codigo='E')
        self.psa = Psa.objects.create(nombre='PSA 1', latitud=40.407, longitud=-3.69, codigo='P1', evento=self.e, camas=20)
        self.h = Destino.objects.create(lugar='H. A', latitud=40.375, longitud=-3.698, camas=30, camas_uvi=6)
        self.sin_gps = Destino.objects.create(lugar='H. B')

    def _tarjeta(self, num, color='ROJO'):
        r = self.client.post('/api/tarjetas/', {'evento': self.e.id, 'num_t': num, 'triaje_ini': color, 'paso_start': 7,
                                                'sexo': 'MUJER', 'grupo_edad': 'ADULTO', 'latitud': 40.401,
                                                'longitud': -3.701}, format='json')
        return r.data['id']

    def _hasta_salida(self, tid, destino, triaje='ROJO'):
        self.client.post(f'/api/tarjetas/{tid}/psa-in/', {'psa': self.psa.id}, format='json')
        self.client.post(f'/api/tarjetas/{tid}/segundo-triaje/', {'triaje': triaje}, format='json')
        self.client.post(f'/api/tarjetas/{tid}/evacuacion/', {'traslada_a': destino.id, 'traslada_por': 'UVI 1',
                                                              'tipo_recurso': 'SVA'}, format='json')
        return self.client.post(f'/api/tarjetas/{tid}/salida/', {}, format='json')

    def test_posicion_al_entrar_en_psa_y_al_salir(self):
        tid = self._tarjeta('TASSICA-2-0921')
        r = self.client.post(f'/api/tarjetas/{tid}/psa-in/', {'psa': self.psa.id}, format='json')
        self.assertEqual((r.data['latitud'], r.data['longitud']), (40.407, -3.69))
        h = Historial.objects.get(tarjeta=tid, accion='PSA_IN')
        self.assertEqual(h.datos['posicion'], {'de': [40.401, -3.701], 'a': [40.407, -3.69]})
        self.assertEqual((h.latitud, h.longitud), (40.407, -3.69))
        self.client.post(f'/api/tarjetas/{tid}/segundo-triaje/', {'triaje': 'ROJO'}, format='json')
        self.client.post(f'/api/tarjetas/{tid}/evacuacion/', {'traslada_a': self.h.id, 'traslada_por': 'UVI 1',
                                                              'tipo_recurso': 'SVA'}, format='json')
        r = self.client.post(f'/api/tarjetas/{tid}/salida/', {}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data['latitud'], r.data['longitud']), (40.375, -3.698))

    def test_sin_coordenadas_no_se_mueve(self):
        tid = self._tarjeta('TASSICA-2-0922')
        r = self._hasta_salida(tid, self.sin_gps)
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data['latitud'], r.data['longitud']), (40.407, -3.69))  # sigue en el PSA
        self.assertNotIn('posicion', Historial.objects.get(tarjeta=tid, accion='PSA_OUT').datos)

    def test_ocupacion_de_psa_y_hospitales(self):
        self._hasta_salida(self._tarjeta('TASSICA-2-0923'), self.h)
        self._hasta_salida(self._tarjeta('TASSICA-2-0924', 'AMARILLO'), self.h, 'AMARILLO')
        self.client.post(f"/api/tarjetas/{self._tarjeta('TASSICA-2-0925')}/psa-in/", {'psa': self.psa.id}, format='json')
        psa = self.client.get(f'/api/eventos/{self.e.id}/psas/').data[0]
        self.assertEqual((psa['camas'], psa['ocupadas']), (20, 1))
        h = next(d for d in self.client.get(f'/api/destinos/?evento={self.e.id}').data if d['id'] == self.h.id)
        self.assertEqual((h['camas'], h['camas_uvi'], h['recibidos'], h['graves']), (30, 6, 2, 1))


class NoriaTests(APITestCase):
    def setUp(self):
        self.client.force_authenticate(User.objects.create_user('noria', password='clave-segura-123'))
        self.e = Evento.objects.create(nombre='E', latitud=40.4, longitud=-3.7, codigo='E')
        self.psa = Psa.objects.create(nombre='PSA 1', latitud=40.407, longitud=-3.69, codigo='P1', evento=self.e)
        self.h = Destino.objects.create(lugar='H. A')

    def _en_psa(self, num):
        r = self.client.post('/api/tarjetas/', {'evento': self.e.id, 'num_t': num, 'triaje_ini': 'ROJO', 'paso_start': 7,
                                                'sexo': 'MUJER', 'grupo_edad': 'ADULTO'}, format='json')
        self.client.post(f"/api/tarjetas/{r.data['id']}/psa-in/", {'psa': self.psa.id}, format='json')
        return r.data['id']

    def _entrada(self, indicativo, tipo='SVA'):
        return self.client.post(f'/api/eventos/{self.e.id}/ambulancias/', {'indicativo': indicativo, 'tipo_recurso': tipo},
                                format='json')

    def test_funcion_noria(self):
        self.assertTrue(Roll.objects.filter(codigo='RESPONSABLE_NORIA', nombre='Responsable de Noria').exists())

    def test_recorrido_completo(self):
        r = self._entrada(' uvi  7 ')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual((r.data['indicativo'], r.data['estado']), ('UVI 7', 'EN_NORIA'))
        self.assertEqual(self._entrada('UVI 7').status_code, 400)  # ya esta en la noria
        amb = r.data['id']
        tid = self._en_psa('TASSICA-2-0931')
        r = self.client.post(f'/api/tarjetas/{tid}/evacuacion/', {'traslada_a': self.h.id, 'ambulancia': amb}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual((r.data['traslada_por'], r.data['tipo_recurso']), ('UVI 7', 'SVA'))
        self.assertEqual(r.data['ambulancia']['estado'], 'ASIGNADA')
        a = self.client.get(f'/api/eventos/{self.e.id}/ambulancias/?estado=ASIGNADA').data
        self.assertEqual([(p['num_t'], p['hospital']) for p in a[0]['pacientes']], [('TASSICA-2-0931', 'H. A')])
        # una SVA tiene 1 plaza: no cabe otra victima en este viaje
        otra = self._en_psa('TASSICA-2-0932')
        r = self.client.post(f'/api/tarjetas/{otra}/evacuacion/', {'traslada_a': self.h.id, 'ambulancia': amb}, format='json')
        self.assertEqual(r.status_code, 409)
        self.assertIn('plazas', r.data['detail'])
        self.assertEqual(self.client.post(f'/api/ambulancias/{amb}/vuelve-noria/').status_code, 409)
        r = self.client.post(f'/api/ambulancias/{amb}/hacia-psa/')
        self.assertEqual(r.data['estado'], 'HACIA_PSA')
        self.assertEqual(self.client.post(f'/api/ambulancias/{amb}/hacia-psa/').status_code, 409)
        self.assertTrue(Historial.objects.filter(tarjeta=tid, accion='AMBULANCIA_A_PSA').exists())
        r = self.client.post(f'/api/tarjetas/{tid}/salida/', {}, format='json')
        self.assertEqual(r.data['ambulancia']['estado'], 'TRASLADANDO')
        r = self.client.post(f'/api/ambulancias/{amb}/vuelve-noria/')
        self.assertEqual((r.data['estado'], r.data['pacientes'], r.data['viajes']), ('EN_NORIA', [], 1))
        # la misma ambulancia recoge otra victima en el mismo evento; la primera conserva quien la llevo
        r = self.client.post(f'/api/tarjetas/{otra}/evacuacion/', {'traslada_a': self.h.id, 'ambulancia': amb}, format='json')
        self.assertEqual((r.status_code, r.data['traslada_por']), (200, 'UVI 7'))
        self.assertEqual(self.client.get(f'/api/tarjetas/{tid}/').data['traslada_por'], 'UVI 7')
        lista = self.client.get(f'/api/eventos/{self.e.id}/ambulancias/').data
        self.assertEqual((len(lista), lista[0]['traslados']), (1, 1))

    def _evacuar(self, tid, amb):
        return self.client.post(f'/api/tarjetas/{tid}/evacuacion/', {'traslada_a': self.h.id, 'ambulancia': amb},
                                format='json')

    def _ambulancia(self, amb):
        return next(a for a in self.client.get(f'/api/eventos/{self.e.id}/ambulancias/').data if a['id'] == amb)

    def test_varios_pacientes_en_un_viaje(self):
        r = self._entrada('SVB 9', 'SVB')
        self.assertEqual(r.data['plazas'], 2)  # por defecto, 2 plazas en una SVB
        amb = r.data['id']
        t1, t2, t3 = self._en_psa('TASSICA-2-0951'), self._en_psa('TASSICA-2-0952'), self._en_psa('TASSICA-2-0953')
        self.assertEqual(self._evacuar(t1, amb).status_code, 200)
        self.client.post(f'/api/ambulancias/{amb}/hacia-psa/')  # va de camino con un paciente
        # aun no ha salido: se le puede anadir otro paciente y noria debe avisarla otra vez
        r = self._evacuar(t2, amb)
        self.assertEqual((r.status_code, r.data['fase_evacuacion']), (200, 'AMBULANCIA_ASIGNADA'))
        self.assertEqual(self._evacuar(t3, amb).status_code, 409)  # sin plazas libres
        self.assertEqual(len(self._ambulancia(amb)['pacientes']), 2)
        r = self.client.post(f'/api/ambulancias/{amb}/hacia-psa/')
        self.assertEqual({p['fase_evacuacion'] for p in r.data['pacientes']}, {'AMBULANCIA_EN_CAMINO'})
        # sale uno: la ambulancia sigue en el PSA hasta que salen todos sus pacientes
        self.client.post(f'/api/tarjetas/{t1}/salida/', {}, format='json')
        self.assertEqual(self._ambulancia(amb)['estado'], 'HACIA_PSA')
        r = self.client.post(f'/api/tarjetas/{t2}/salida/', {}, format='json')
        self.assertEqual(r.data['ambulancia']['estado'], 'TRASLADANDO')
        a = self._ambulancia(amb)
        self.assertEqual((len(a['pacientes']), a['viajes'], a['traslados']), (2, 1, 2))

    def test_viaje_con_plazas_libres(self):
        amb = self._entrada('SVB 8', 'SVB').data['id']  # 2 plazas, sale con un solo paciente
        t = self._en_psa('TASSICA-2-0961')
        self._evacuar(t, amb)
        self.assertEqual(self.client.post(f'/api/ambulancias/{amb}/hacia-psa/').status_code, 200)
        r = self.client.post(f'/api/tarjetas/{t}/salida/', {}, format='json')
        self.assertEqual(r.data['ambulancia']['estado'], 'TRASLADANDO')

    def test_plazas_al_dar_entrada(self):
        r = self.client.post(f'/api/eventos/{self.e.id}/ambulancias/', {'indicativo': 'SVB 7', 'tipo_recurso': 'SVB',
                                                                         'plazas': 3}, format='json')
        self.assertEqual(r.data['plazas'], 3)
        r = self.client.post(f'/api/eventos/{self.e.id}/ambulancias/', {'indicativo': 'SVB 6', 'tipo_recurso': 'SVB',
                                                                         'plazas': 0}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_exitus_libera_solo_su_plaza(self):
        amb = self._entrada('SVB 5', 'SVB').data['id']
        t1, t2 = self._en_psa('TASSICA-2-0971'), self._en_psa('TASSICA-2-0972')
        self._evacuar(t1, amb)
        self._evacuar(t2, amb)
        self.client.post(f'/api/tarjetas/{t1}/exitus/', {}, format='json')
        a = self._ambulancia(amb)
        self.assertEqual((a['estado'], [p['num_t'] for p in a['pacientes']]), ('ASIGNADA', ['TASSICA-2-0972']))
        self.client.post(f'/api/tarjetas/{t2}/alta-in-situ/', {}, format='json')
        self.assertEqual(self._ambulancia(amb)['estado'], 'EN_NORIA')

    def test_cambiar_de_ambulancia_y_exitus_la_liberan(self):
        a1, a2 = self._entrada('SVB 1', 'SVB').data['id'], self._entrada('SVB 2', 'SVB').data['id']
        tid = self._en_psa('TASSICA-2-0933')
        self.client.post(f'/api/tarjetas/{tid}/evacuacion/', {'traslada_a': self.h.id, 'ambulancia': a1}, format='json')
        self.client.post(f'/api/tarjetas/{tid}/evacuacion/', {'traslada_a': self.h.id, 'ambulancia': a2}, format='json')
        estados = {x['indicativo']: x['estado'] for x in self.client.get(f'/api/eventos/{self.e.id}/ambulancias/').data}
        self.assertEqual(estados, {'SVB 1': 'EN_NORIA', 'SVB 2': 'ASIGNADA'})
        self.client.post(f'/api/tarjetas/{tid}/exitus/', {}, format='json')
        self.assertEqual(len(self.client.get(f'/api/eventos/{self.e.id}/ambulancias/?estado=EN_NORIA').data), 2)


class FlujoTrasladoTests(APITestCase):
    """Mando Asistencial solicita -> CCU hospital -> Evacuacion ambulancia -> Noria la envia -> Evacuacion salida."""

    def setUp(self):
        self.client.force_authenticate(User.objects.create_user('u', password='clave-segura-123'))
        self.e = Evento.objects.create(nombre='E', latitud=40.4, longitud=-3.7, codigo='E')
        self.psa = Psa.objects.create(nombre='PSA 1', latitud=40.407, longitud=-3.69, codigo='P1', evento=self.e)
        self.h = Destino.objects.create(lugar='H. A', latitud=40.375, longitud=-3.698)
        r = self.client.post('/api/tarjetas/', {'evento': self.e.id, 'num_t': 'TASSICA-2-0941', 'triaje_ini': 'ROJO',
                                                'paso_start': 7, 'sexo': 'MUJER', 'grupo_edad': 'ADULTO'}, format='json')
        self.t = r.data['id']
        self.client.post(f'/api/tarjetas/{self.t}/psa-in/', {'psa': self.psa.id}, format='json')
        self.amb = self.client.post(f'/api/eventos/{self.e.id}/ambulancias/', {'indicativo': 'UVI 1', 'tipo_recurso': 'SVA'},
                                    format='json').data['id']

    def post(self, ruta, datos=None):
        return self.client.post(f'/api/tarjetas/{self.t}/{ruta}/', datos or {}, format='json')

    def fases(self, fase):
        return [x['num_t'] for x in self.client.get(f'/api/eventos/{self.e.id}/tarjetas/?fase={fase}').data]

    def test_recorrido_y_saltos_invalidos(self):
        # sin solicitud no se puede asignar hospital, ambulancia ni dar la salida
        self.assertEqual(self.post('asignar-hospital', {'traslada_a': self.h.id}).status_code, 409)
        self.assertEqual(self.post('asignar-ambulancia', {'ambulancia': self.amb}).status_code, 409)
        self.assertEqual(self.post('salida').status_code, 409)

        r = self.post('solicitar-traslado', {'tipo_recurso': 'SVA', 'observaciones': 'Neumotorax'})
        self.assertEqual((r.data['estado_traslado'], r.data['fase_evacuacion']), ('PENDIENTE_EVACUACION', 'SOLICITADO'))
        self.assertEqual(self.fases('SOLICITADO'), ['TASSICA-2-0941'])
        self.assertEqual(self.post('asignar-ambulancia', {'ambulancia': self.amb}).status_code, 409)

        r = self.post('asignar-hospital', {'traslada_a': self.h.id})
        self.assertEqual(r.data['fase_evacuacion'], 'HOSPITAL_ASIGNADO')
        self.assertEqual(self.post('salida').status_code, 409)
        self.assertEqual(self.post('solicitar-traslado', {'tipo_recurso': 'SVA'}).status_code, 409)

        r = self.post('asignar-ambulancia', {'ambulancia': self.amb})
        self.assertEqual((r.data['fase_evacuacion'], r.data['traslada_por'], r.data['ambulancia']['estado']),
                         ('AMBULANCIA_ASIGNADA', 'UVI 1', 'ASIGNADA'))

        r = self.client.post(f'/api/ambulancias/{self.amb}/hacia-psa/')
        self.assertEqual(r.data['estado'], 'HACIA_PSA')
        self.assertEqual(self.client.get(f'/api/tarjetas/{self.t}/').data['fase_evacuacion'], 'AMBULANCIA_EN_CAMINO')

        r = self.post('salida')
        self.assertEqual((r.data['estado_traslado'], r.data['fase_evacuacion']), ('EVACUADO', ''))
        self.assertEqual(r.data['ambulancia']['estado'], 'TRASLADANDO')
        acciones = list(Historial.objects.filter(tarjeta=self.t).order_by('id').values_list('accion', flat=True))
        self.assertEqual(acciones[-5:], ['SOLICITAR_TRASLADO', 'ASIGNAR_HOSPITAL', 'ASIGNAR_AMBULANCIA',
                                         'AMBULANCIA_A_PSA', 'PSA_OUT'])

    def test_solicitud_necesita_recurso(self):
        self.assertEqual(self.post('solicitar-traslado').status_code, 400)

    def test_anadir_en_la_salida_a_pacientes_del_mismo_hospital(self):
        """Evacuacion, al confirmar la salida, sube a la ambulancia otra victima que esperaba ambulancia."""
        amb = self.client.post(f'/api/eventos/{self.e.id}/ambulancias/', {'indicativo': 'SVB 4', 'tipo_recurso': 'SVB'},
                               format='json').data['id']
        otra = self.client.post('/api/tarjetas/', {'evento': self.e.id, 'num_t': 'TASSICA-2-0942', 'triaje_ini': 'AMARILLO',
                                                   'paso_start': 7, 'sexo': 'HOMBRE', 'grupo_edad': 'ADULTO'},
                                format='json').data['id']
        for tid in (self.t, otra):
            self.client.post(f'/api/tarjetas/{tid}/psa-in/', {'psa': self.psa.id}, format='json')
            self.client.post(f'/api/tarjetas/{tid}/solicitar-traslado/', {'tipo_recurso': 'SVB'}, format='json')
            self.client.post(f'/api/tarjetas/{tid}/asignar-hospital/', {'traslada_a': self.h.id}, format='json')
        self.post('asignar-ambulancia', {'ambulancia': amb})
        self.client.post(f'/api/ambulancias/{amb}/hacia-psa/')
        # la otra (hospital asignado, sin ambulancia) se sube y salen juntas
        r = self.client.post(f'/api/tarjetas/{otra}/asignar-ambulancia/', {'ambulancia': amb}, format='json')
        self.assertEqual((r.status_code, r.data['traslada_por']), (200, 'SVB 4'))
        self.client.post(f'/api/tarjetas/{otra}/salida/', {}, format='json')
        r = self.post('salida')
        self.assertEqual(r.data['ambulancia']['estado'], 'TRASLADANDO')
        acciones = list(Historial.objects.filter(tarjeta=otra).order_by('id').values_list('accion', flat=True))
        self.assertEqual(acciones[-2:], ['ASIGNAR_AMBULANCIA', 'PSA_OUT'])
