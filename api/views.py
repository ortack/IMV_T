import functools
import logging
import uuid

from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import api_view
from rest_framework.response import Response

from IMV_T.config import DJANGO_LOGGER
from tarjetas.models import Evento, Destino, OperacionRecibida, Patologia, PerfilUsuario, Psa, Roll, Tarjeta

from . import acciones
from .acciones import Contexto, ErrorAccion, TRANSICIONES  # noqa: F401  (TRANSICIONES: compatibilidad)
from .administracion import es_admin
from .serializers import (
    DestinosSerializer, EventosSerializer, HistorialSerializer, PatologiasSerializer, PsasSerializer,
    RollSerializer, TarjetasSerializer,
)

logger = logging.getLogger(DJANGO_LOGGER)

RUTAS = [
    ('POST', '/api/login/', 'Usuario y contrasena -> token'),
    ('GET', '/api/me/', 'Usuario conectado, su funcion, su PSA, el evento activo y si es administrador'),
    ('GET/POST/PATCH', '/api/admin/{eventos,psas,usuarios,destinos}/', 'Administracion (solo administradores)'),
    ('POST', '/api/admin/eventos/<id>/concluir/', 'Concluir un evento'),
    ('GET/POST', '/api/eventos/<id>/ambulancias/', 'Ambulancias de la noria (?estado=) / entrada en la noria'),
    ('POST', '/api/ambulancias/<id>/hacia-psa/', 'Ambulancia informada: se dirige al PSA'),
    ('POST', '/api/ambulancias/<id>/vuelve-noria/', 'Ambulancia de vuelta en la noria tras el traslado'),
    ('GET', '/api/eventos/', 'Eventos'),
    ('GET', '/api/eventos/<id>/', 'Un evento'),
    ('GET', '/api/eventos/<id>/tarjetas/', 'Tarjetas del evento (?estado=, ?triaje=, ?activas=1, ?asignadas=1, ?psa=, ?en_psa=1)'),
    ('GET', '/api/eventos/<id>/psas/', 'PSA del evento'),
    ('GET', '/api/eventos/<id>/resumen/', 'Contadores por color y por estado'),
    ('GET', '/api/destinos/', 'Hospitales de destino activos'),
    ('GET', '/api/patologias/', 'Patologias'),
    ('GET', '/api/roles/', 'Roles de las tarjetas de funcion'),
    ('POST', '/api/tarjetas/', '1er triage: alta de tarjeta'),
    ('GET', '/api/tarjetas/buscar/?evento=&num_t=', 'Buscar por numero (codigo de barras)'),
    ('GET/PATCH', '/api/tarjetas/<id>/', 'Ver o corregir datos de una tarjeta'),
    ('POST', '/api/tarjetas/<id>/retriaje/', 'Cambiar el color'),
    ('POST', '/api/tarjetas/<id>/solicitar-traslado/', 'Mando Asistencial: solicitar traslado (tipo de recurso)'),
    ('POST', '/api/tarjetas/<id>/asignar-hospital/', 'CCU: asignar hospital'),
    ('POST', '/api/tarjetas/<id>/asignar-ambulancia/', 'Responsable de Evacuacion: asignar ambulancia de la noria'),
    ('POST', '/api/tarjetas/<id>/psa-in/', 'Entrada en PSA (registro y filiacion)'),
    ('POST', '/api/tarjetas/<id>/segundo-triaje/', '2o triage en PSA'),
    ('POST', '/api/tarjetas/<id>/evacuacion/', 'Asignar evacuacion: hospital, recurso e indicativo'),
    ('POST', '/api/tarjetas/<id>/salida/', 'Salida hacia el hospital (Responsable de Evacuacion)'),
    ('POST', '/api/tarjetas/<id>/llegada-hospital/', 'Llegada al hospital'),
    ('POST', '/api/tarjetas/<id>/alta-in-situ/', 'Alta en el lugar'),
    ('POST', '/api/tarjetas/<id>/exitus/', 'Exitus'),
    ('GET', '/api/tarjetas/<id>/historial/', 'Historial de cambios'),
    ('WS', '/ws/eventos/<id>/?token=', 'Cambios de tarjetas en tiempo real'),
    ('POST', '/api/radio/alarma/', 'Puesto de mando: alarma por radio a unas funciones'),
    ('POST', '/api/radio/{entrada,nodos}/ GET /api/radio/salida/', 'Puente LoRa (cabecera X-Radio-Token)'),
]

# Todas las acciones POST admiten `id_cliente` (UUID): si se repite, no se aplica dos veces.

class Login(ObtainAuthToken):
    def post(self, request, *args, **kwargs):
        respuesta = super().post(request, *args, **kwargs)
        respuesta.data['username'] = request.data.get('username')
        return respuesta


def _respuesta(tarjeta, codigo=status.HTTP_200_OK):
    return Response(acciones.notificar(tarjeta), status=codigo)


def accion(vista):
    """Traduce ErrorAccion en la respuesta HTTP y hace la accion idempotente con `id_cliente`:
    si ese UUID ya se aplico, devuelve la tarjeta tal como esta sin repetir nada."""
    @functools.wraps(vista)
    def envoltura(request, *args, **kwargs):
        id_cliente = request.data.get('id_cliente') if hasattr(request.data, 'get') else None
        clave = None
        if id_cliente:
            try:
                clave = f'uuid:{uuid.UUID(str(id_cliente))}'
            except ValueError:
                return Response({'id_cliente': ['No es un UUID valido.']}, status=status.HTTP_400_BAD_REQUEST)
            previa = OperacionRecibida.objects.filter(clave=clave).select_related('tarjeta').first()
            if previa and previa.tarjeta:
                respuesta = Response(TarjetasSerializer(previa.tarjeta).data)
                respuesta['X-IMV-Duplicada'] = '1'
                return respuesta
        try:
            respuesta = vista(request, *args, **kwargs)
        except ErrorAccion as e:
            return Response(e.cuerpo, status=e.estado_http)
        if clave and 200 <= respuesta.status_code < 300 and isinstance(respuesta.data, dict) and respuesta.data.get('id'):
            OperacionRecibida.objects.create(clave=clave, canal='HTTP', tipo=vista.__name__,
                                             tarjeta_id=respuesta.data['id'], resultado='APLICADA')
        return respuesta
    return envoltura


@api_view(['GET'])
def getRoutes(request):
    return Response([{'method': m, 'endpoint': e, 'description': d} for m, e, d in RUTAS])


@api_view(['GET'])
def me(request):
    """Usuario conectado, su funcion asignada y el evento activo (la app entra directamente en el)."""
    perfil = PerfilUsuario.objects.filter(usuario=request.user).select_related('roll', 'psa').first()
    evento = Evento.activo_actual()
    return Response({'id': request.user.id, 'username': request.user.username,
                     'nombre': request.user.get_full_name(), 'is_staff': request.user.is_staff,
                     'es_admin': es_admin(request.user),
                     'rol': RollSerializer(perfil.roll).data if perfil and perfil.roll else None,
                     'psa': ({'id': perfil.psa.id, 'nombre': perfil.psa.nombre, 'camas': perfil.psa.camas}
                             if perfil and perfil.psa else None),
                     'evento': {'id': evento.id, 'nombre': evento.nombre} if evento else None})


@api_view(['GET'])
def getEventos(request):
    eventos = Evento.objects.all().order_by('-activo', '-id')
    return Response(EventosSerializer(eventos, many=True).data)


@api_view(['GET'])
def getEvento(request, evento_id):
    return Response(EventosSerializer(get_object_or_404(Evento, id=evento_id)).data)


@api_view(['GET'])
def getDestinos(request):
    """Hospitales activos con su ocupacion en el evento activo (o ?evento=): victimas recibidas
    (evacuadas o ya en el hospital) y, de ellas, las graves (rojo o azul), que previsiblemente usan UVI."""
    evento = request.GET.get('evento') or getattr(Evento.activo_actual(), 'id', None)
    enviadas = Tarjeta.objects.filter(evento=evento, estado_traslado__in=('EVACUADO', 'EN_HOSPITAL'))
    recibidos = dict(enviadas.values_list('traslada_a').annotate(n=Count('id')))
    graves = dict(enviadas.filter(triaje__in=('ROJO', 'AZUL')).values_list('traslada_a').annotate(n=Count('id')))
    datos = DestinosSerializer(Destino.objects.filter(activo=True), many=True).data
    for d in datos:
        d['recibidos'] = recibidos.get(d['id'], 0)
        d['graves'] = graves.get(d['id'], 0)
    return Response(datos)


@api_view(['GET'])
def getPatologias(request):
    return Response(PatologiasSerializer(Patologia.objects.all(), many=True).data)


@api_view(['GET'])
def getRoles(request):
    return Response(RollSerializer(Roll.objects.all(), many=True).data)


@api_view(['GET'])
def getTarjetas(request, evento_id):
    tarjetas = (Tarjeta.objects.filter(evento=evento_id).select_related('psa', 'patologia', 'traslada_a', 'ambulancia')
                .order_by('-id'))
    if request.GET.get('estado'):
        tarjetas = tarjetas.filter(estado_traslado__in=request.GET['estado'].split(','))
    if request.GET.get('triaje'):
        tarjetas = tarjetas.filter(triaje__in=request.GET['triaje'].split(','))
    if request.GET.get('psa'):
        tarjetas = tarjetas.filter(psa=request.GET['psa'])
    if request.GET.get('fase'):
        tarjetas = tarjetas.filter(fase_evacuacion__in=request.GET['fase'].split(','))
    if request.GET.get('en_psa') == '1':  # siguen fisicamente en el PSA
        tarjetas = tarjetas.filter(estado_traslado__in=('EN_PSA', 'PENDIENTE_EVACUACION'))
    if request.GET.get('asignadas') == '1':  # con hospital y equipo de evacuacion asignados
        tarjetas = tarjetas.filter(traslada_a__isnull=False).exclude(traslada_por='')
    if request.GET.get('activas') == '1':
        tarjetas = tarjetas.exclude(estado_traslado__in=Tarjeta.ESTADOS_FINALES)
    return Response(TarjetasSerializer(tarjetas, many=True).data)


@api_view(['GET'])
def getPsas(request, evento_id):
    """PSA del evento con su ocupacion: victimas que siguen en el (en PSA o pendientes de evacuacion)."""
    ocupadas = dict(Tarjeta.objects.filter(evento=evento_id, estado_traslado__in=('EN_PSA', 'PENDIENTE_EVACUACION'))
                    .values_list('psa').annotate(n=Count('id')))
    datos = PsasSerializer(Psa.objects.filter(evento=evento_id), many=True).data
    for p in datos:
        p['ocupadas'] = ocupadas.get(p['id'], 0)
    return Response(datos)


@api_view(['GET'])
def getResumen(request, evento_id):
    tarjetas = Tarjeta.objects.filter(evento=evento_id)
    por_triaje = {c: 0 for c, _ in Tarjeta.TRIAJE}
    por_triaje.update({f['triaje']: f['n'] for f in tarjetas.values('triaje').annotate(n=Count('id'))})
    por_estado = {c: 0 for c, _ in Tarjeta.ESTADO}
    por_estado.update({f['estado_traslado']: f['n'] for f in tarjetas.values('estado_traslado').annotate(n=Count('id'))})
    return Response({'total': tarjetas.count(), 'por_triaje': por_triaje, 'por_estado': por_estado})


@api_view(['POST'])
@transaction.atomic
@accion
def createTarjeta(request):
    """1er triage. Con `clave_radio` (nodo:evento:seq) completa la tarjeta que ya llego por radio."""
    ctx = Contexto.de_request(request)
    clave_radio = request.data.get('clave_radio')
    if clave_radio:
        previa = OperacionRecibida.objects.filter(clave=f'lora:{clave_radio}', tarjeta__isnull=False).first()
        if previa:
            extra = {k: v for k, v in request.data.items()
                     if k not in ('id', 'evento', 'num_t', 'triaje_ini', 'id_cliente', 'clave_radio')}
            tarjeta = acciones.editar(ctx, previa.tarjeta_id, extra, 'Completada tras el alta por radio')
            return _respuesta(tarjeta)
    return _respuesta(acciones.alta(ctx, request.data), status.HTTP_201_CREATED)


@api_view(['GET'])
def buscarTarjeta(request):
    tarjeta = get_object_or_404(Tarjeta, evento=request.GET.get('evento'), num_t=request.GET.get('num_t', '').strip())
    return Response(TarjetasSerializer(tarjeta).data)


@api_view(['GET', 'PATCH'])
@transaction.atomic
@accion
def tarjeta(request, tarjeta_id):
    if request.method == 'GET':
        return Response(TarjetasSerializer(get_object_or_404(Tarjeta, id=tarjeta_id)).data)
    return _respuesta(acciones.editar(Contexto.de_request(request), tarjeta_id, request.data, ''))


def _vista(funcion, con_datos=True):
    @api_view(['POST'])
    @transaction.atomic
    @accion
    def vista(request, tarjeta_id):
        ctx = Contexto.de_request(request)
        tarjeta = funcion(ctx, tarjeta_id, request.data) if con_datos else funcion(ctx, tarjeta_id)
        return _respuesta(tarjeta)
    vista.__name__ = funcion.__name__
    return vista


retriaje = _vista(acciones.retriaje)
psaIn = _vista(acciones.psa_in)
segundoTriaje = _vista(acciones.segundo_triaje)
evacuacion = _vista(acciones.evacuacion)
solicitarTraslado = _vista(acciones.solicitar_traslado)
asignarHospital = _vista(acciones.asignar_hospital)
salida = _vista(acciones.salida)
llegadaHospital = _vista(acciones.llegada_hospital, con_datos=False)
altaInSitu = _vista(acciones.alta_in_situ, con_datos=False)
exitus = _vista(acciones.exitus, con_datos=False)


@api_view(['POST'])
@transaction.atomic
@accion
def asignarAmbulancia(request, tarjeta_id):
    ctx = Contexto.de_request(request)
    return _respuesta(acciones.asignar_ambulancia(ctx, tarjeta_id, request.data.get('ambulancia')))


@api_view(['GET'])
def historial(request, tarjeta_id):
    tarjeta = get_object_or_404(Tarjeta, id=tarjeta_id)
    return Response(HistorialSerializer(tarjeta.historial_set.select_related('usuario', 'roll'), many=True).data)
