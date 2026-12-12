import logging

from django.db import IntegrityError, transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.views import ObtainAuthToken
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from IMV_T.config import DJANGO_LOGGER
from tarjetas.models import Evento, Destino, Patologia, PerfilUsuario, Psa, Roll, Tarjeta, Historial, mover_victima

from . import noria
from .administracion import es_admin
from .realtime import notificar_tarjeta
from .serializers import (
    AltaTarjetaSerializer, DestinosSerializer, EvacuacionSerializer, EventosSerializer, HistorialSerializer,
    PatologiasSerializer, PsaInSerializer, PsasSerializer, RetriajeSerializer, RollSerializer, SalidaSerializer,
    SegundoTriajeSerializer, TarjetasSerializer, SolicitudTrasladoSerializer, HospitalSerializer,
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
]

# Desde que estados se permite cada accion
TRANSICIONES = {
    'PSA_IN': ('TRIADO',),
    'SEGUNDO_TRIAJE': ('EN_PSA', 'PENDIENTE_EVACUACION'),
    'ASIGNAR_EVACUACION': ('EN_PSA', 'PENDIENTE_EVACUACION'),
    'SOLICITAR_TRASLADO': ('EN_PSA', 'PENDIENTE_EVACUACION'),
    'ASIGNAR_HOSPITAL': ('PENDIENTE_EVACUACION',),
    'ASIGNAR_AMBULANCIA': ('PENDIENTE_EVACUACION',),
    'PSA_OUT': ('PENDIENTE_EVACUACION',),
    'LLEGADA_HOSPITAL': ('EVACUADO',),
    'ALTA_IN_SITU': ('TRIADO', 'EN_PSA', 'PENDIENTE_EVACUACION'),
    'EXITUS': ('TRIADO', 'EN_PSA', 'PENDIENTE_EVACUACION'),
    'RETRIAJE': ('TRIADO', 'EN_PSA', 'PENDIENTE_EVACUACION'),
}


class Login(ObtainAuthToken):
    def post(self, request, *args, **kwargs):
        respuesta = super().post(request, *args, **kwargs)
        respuesta.data['username'] = request.data.get('username')
        return respuesta


def _funcion_de(usuario):
    """Funcion asignada al usuario (no la que diga el cliente)."""
    if not usuario.is_authenticated:
        return None
    perfil = PerfilUsuario.objects.filter(usuario=usuario).select_related('roll').first()
    return perfil.roll if perfil else None


def _registrar(request, tarjeta, accion, datos=None, observaciones='', posicion=None):
    if posicion:  # la victima se ha movido al PSA o al hospital: el historial guarda la nueva posicion
        latitud, longitud = posicion['a']
    else:
        latitud = request.data.get('latitud') if hasattr(request, 'data') else None
        longitud = request.data.get('longitud') if hasattr(request, 'data') else None
    Historial.objects.create(
        tarjeta=tarjeta,
        accion=accion,
        datos=datos or {},
        observaciones=observaciones or '',
        usuario=request.user if request.user.is_authenticated else None,
        roll=_funcion_de(request.user),
        latitud=latitud,
        longitud=longitud,
    )


def _respuesta_tarjeta(tarjeta, codigo=status.HTTP_200_OK):
    data = TarjetasSerializer(tarjeta).data
    transaction.on_commit(lambda: notificar_tarjeta(data))
    return Response(data, status=codigo)


def _comprobar_estado(tarjeta, accion):
    permitidos = TRANSICIONES[accion]
    if tarjeta.estado_traslado not in permitidos:
        return Response(
            {'detail': f'No se puede hacer {accion} con la tarjeta en estado {tarjeta.estado_traslado}.'},
            status=status.HTTP_409_CONFLICT)
    return None


def _datos_validos(serializer):
    return {k: (v.pk if hasattr(v, 'pk') else v) for k, v in serializer.validated_data.items()}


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
    tarjetas = (Tarjeta.objects.filter(evento=evento_id).select_related('psa', 'patologia', 'traslada_a')
                .prefetch_related('ambulancias').order_by('-id'))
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
def createTarjeta(request):
    serializer = AltaTarjetaSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        with transaction.atomic():
            tarjeta = serializer.save()
    except IntegrityError:  # dos altas simultaneas con el mismo numero
        return Response({'num_t': ['Ya existe una tarjeta con este numero en el evento.']},
                        status=status.HTTP_400_BAD_REQUEST)
    _registrar(request, tarjeta, 'ALTA', _datos_validos(serializer))
    if tarjeta.estado_traslado == 'EXITUS':
        _registrar(request, tarjeta, 'EXITUS')
    return _respuesta_tarjeta(tarjeta, status.HTTP_201_CREATED)


@api_view(['GET'])
def buscarTarjeta(request):
    tarjeta = get_object_or_404(Tarjeta, evento=request.GET.get('evento'), num_t=request.GET.get('num_t', '').strip())
    return Response(TarjetasSerializer(tarjeta).data)


@api_view(['GET', 'PATCH'])
@transaction.atomic
def tarjeta(request, tarjeta_id):
    tarjeta = get_object_or_404(Tarjeta.objects.select_for_update() if request.method == 'PATCH' else Tarjeta, id=tarjeta_id)
    if request.method == 'GET':
        return Response(TarjetasSerializer(tarjeta).data)
    serializer = TarjetasSerializer(tarjeta, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    _registrar(request, tarjeta, 'EDICION', _datos_validos(serializer))
    return _respuesta_tarjeta(tarjeta)


@api_view(['POST'])
@transaction.atomic
def retriaje(request, tarjeta_id):
    tarjeta = get_object_or_404(Tarjeta.objects.select_for_update(), id=tarjeta_id)
    error = _comprobar_estado(tarjeta, 'RETRIAJE')
    if error:
        return error
    serializer = RetriajeSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    anterior = tarjeta.triaje
    tarjeta.triaje = serializer.validated_data['triaje']
    if tarjeta.triaje == 'NEGRO':
        tarjeta.estado_traslado = 'EXITUS'
        tarjeta.hora_fin = timezone.now()
    tarjeta.save()
    _registrar(request, tarjeta, 'RETRIAJE', {'de': anterior, 'a': tarjeta.triaje},
               serializer.validated_data.get('observaciones', ''))
    return _respuesta_tarjeta(tarjeta)


def _accion_con_serializer(request, tarjeta_id, accion, serializer_class, aplicar):
    tarjeta = get_object_or_404(Tarjeta.objects.select_for_update(), id=tarjeta_id)
    error = _comprobar_estado(tarjeta, accion)
    if error:
        return error
    serializer = serializer_class(tarjeta, data=request.data, partial=False)
    serializer.is_valid(raise_exception=True)
    tarjeta = serializer.save()
    movimiento = aplicar(tarjeta)
    tarjeta.save()
    datos = _datos_validos(serializer)
    if movimiento:
        datos['posicion'] = movimiento
    _registrar(request, tarjeta, accion, datos, request.data.get('observaciones', ''), movimiento)
    return _respuesta_tarjeta(tarjeta)


@api_view(['POST'])
@transaction.atomic
def psaIn(request, tarjeta_id):
    def aplicar(t):
        t.psa_in = timezone.now()
        t.estado_traslado = 'EN_PSA'
        return mover_victima(t, t.psa)
    return _accion_con_serializer(request, tarjeta_id, 'PSA_IN', PsaInSerializer, aplicar)


@api_view(['POST'])
@transaction.atomic
def segundoTriaje(request, tarjeta_id):
    def aplicar(t):
        if t.prioridad_evacuacion and t.prioridad_evacuacion != 'EXPECTANTE':
            t.estado_traslado = 'PENDIENTE_EVACUACION'
    return _accion_con_serializer(request, tarjeta_id, 'SEGUNDO_TRIAJE', SegundoTriajeSerializer, aplicar)


@api_view(['POST'])
@transaction.atomic
def evacuacion(request, tarjeta_id):
    """Asigna hospital y recurso. La victima sigue en el PSA hasta la salida.
    Con `ambulancia` se usa una de la noria (su indicativo y tipo) y queda asignada a la victima."""
    tarjeta = get_object_or_404(Tarjeta.objects.select_for_update(), id=tarjeta_id)
    error = _comprobar_estado(tarjeta, 'ASIGNAR_EVACUACION')
    if error:
        return error
    datos = request.data.dict() if hasattr(request.data, 'dict') else dict(request.data)
    ambulancia = None
    if datos.get('ambulancia'):
        ambulancia, error = noria.ambulancia_para_evacuar(tarjeta, datos['ambulancia'])
        if error:
            return error
        datos['traslada_por'], datos['tipo_recurso'] = ambulancia.indicativo, ambulancia.tipo_recurso
    serializer = EvacuacionSerializer(tarjeta, data=datos)
    serializer.is_valid(raise_exception=True)
    tarjeta = serializer.save()
    tarjeta.estado_traslado = 'PENDIENTE_EVACUACION'
    tarjeta.fase_evacuacion = 'AMBULANCIA_ASIGNADA'
    tarjeta.save()
    noria.asignar_ambulancia(tarjeta, ambulancia)
    registro = _datos_validos(serializer)
    if ambulancia:
        registro['ambulancia'] = ambulancia.id
    _registrar(request, tarjeta, 'ASIGNAR_EVACUACION', registro, datos.get('observaciones', ''))
    return _respuesta_tarjeta(tarjeta)


def _fase(request, tarjeta_id, accion, fases, mensaje):
    """Tarjeta bloqueada si esta en una de las fases previas del traslado; si no, (None, 409)."""
    tarjeta = get_object_or_404(Tarjeta.objects.select_for_update(), id=tarjeta_id)
    error = _comprobar_estado(tarjeta, accion)
    if error:
        return None, error
    if tarjeta.fase_evacuacion not in fases:
        return None, Response({'detail': mensaje}, status=status.HTTP_409_CONFLICT)
    return tarjeta, None


@api_view(['POST'])
@transaction.atomic
def solicitarTraslado(request, tarjeta_id):
    """Mando Asistencial: solicita el traslado (tipo de recurso). Avisa al CCU."""
    tarjeta, error = _fase(request, tarjeta_id, 'SOLICITAR_TRASLADO', ('', 'SOLICITADO'),
                           'El traslado de esta victima ya esta en marcha.')
    if error:
        return error
    serializer = SolicitudTrasladoSerializer(tarjeta, data=request.data)
    serializer.is_valid(raise_exception=True)
    tarjeta = serializer.save()
    tarjeta.estado_traslado, tarjeta.fase_evacuacion = 'PENDIENTE_EVACUACION', 'SOLICITADO'
    tarjeta.save()
    _registrar(request, tarjeta, 'SOLICITAR_TRASLADO', _datos_validos(serializer), request.data.get('observaciones', ''))
    return _respuesta_tarjeta(tarjeta)


@api_view(['POST'])
@transaction.atomic
def asignarHospital(request, tarjeta_id):
    """CCU: asigna el hospital de destino. Avisa al Responsable de Evacuacion."""
    tarjeta, error = _fase(request, tarjeta_id, 'ASIGNAR_HOSPITAL', ('SOLICITADO', 'HOSPITAL_ASIGNADO'),
                           'Esta victima no tiene un traslado solicitado pendiente de hospital.')
    if error:
        return error
    serializer = HospitalSerializer(tarjeta, data=request.data)
    serializer.is_valid(raise_exception=True)
    tarjeta = serializer.save()
    tarjeta.fase_evacuacion = 'HOSPITAL_ASIGNADO'
    tarjeta.save()
    _registrar(request, tarjeta, 'ASIGNAR_HOSPITAL', _datos_validos(serializer), request.data.get('observaciones', ''))
    return _respuesta_tarjeta(tarjeta)


@api_view(['POST'])
@transaction.atomic
def asignarAmbulancia(request, tarjeta_id):
    """Responsable de Evacuacion: asigna una ambulancia de la noria. Avisa al Responsable de Noria."""
    tarjeta, error = _fase(request, tarjeta_id, 'ASIGNAR_AMBULANCIA', ('HOSPITAL_ASIGNADO', 'AMBULANCIA_ASIGNADA'),
                           'Esta victima aun no tiene hospital asignado (o la ambulancia ya va de camino).')
    if error:
        return error
    if not request.data.get('ambulancia'):
        return Response({'ambulancia': ['Elige una ambulancia de la noria.']}, status=status.HTTP_400_BAD_REQUEST)
    ambulancia, error = noria.ambulancia_para_evacuar(tarjeta, request.data['ambulancia'])
    if error:
        return error
    tarjeta.traslada_por, tarjeta.tipo_recurso = ambulancia.indicativo, ambulancia.tipo_recurso
    tarjeta.fase_evacuacion = 'AMBULANCIA_ASIGNADA'
    tarjeta.save()
    noria.asignar_ambulancia(tarjeta, ambulancia)
    _registrar(request, tarjeta, 'ASIGNAR_AMBULANCIA', {'ambulancia': ambulancia.id, 'traslada_por': ambulancia.indicativo,
                                                       'tipo_recurso': ambulancia.tipo_recurso})
    return _respuesta_tarjeta(tarjeta)


@api_view(['POST'])
@transaction.atomic
def salida(request, tarjeta_id):
    """El Responsable de Evacuacion confirma que sale hacia el hospital asignado."""
    tarjeta = get_object_or_404(Tarjeta.objects.select_for_update(), id=tarjeta_id)
    error = _comprobar_estado(tarjeta, 'PSA_OUT')
    if error:
        return error
    if (not tarjeta.traslada_a_id or not tarjeta.traslada_por
            or tarjeta.fase_evacuacion not in ('', 'AMBULANCIA_ASIGNADA', 'AMBULANCIA_EN_CAMINO')):
        return Response({'detail': 'Esta tarjeta aun no tiene evacuacion asignada (hospital y ambulancia).'},
                        status=status.HTTP_409_CONFLICT)
    serializer = SalidaSerializer(tarjeta, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    tarjeta = serializer.save()
    tarjeta.psa_out = timezone.now()
    tarjeta.estado_traslado = 'EVACUADO'
    tarjeta.fase_evacuacion = ''
    movimiento = mover_victima(tarjeta, tarjeta.traslada_a)
    tarjeta.save()
    noria.salida_de_tarjeta(tarjeta)
    datos = {'traslada_a': tarjeta.traslada_a_id, 'traslada_por': tarjeta.traslada_por,
             'tipo_recurso': tarjeta.tipo_recurso}
    if movimiento:
        datos['posicion'] = movimiento
    _registrar(request, tarjeta, 'PSA_OUT', datos, request.data.get('observaciones', ''), movimiento)
    return _respuesta_tarjeta(tarjeta)


def _accion_simple(request, tarjeta_id, accion, aplicar):
    tarjeta = get_object_or_404(Tarjeta.objects.select_for_update(), id=tarjeta_id)
    error = _comprobar_estado(tarjeta, accion)
    if error:
        return error
    aplicar(tarjeta)
    tarjeta.save()
    if tarjeta.estado_traslado in ('ALTA_IN_SITU', 'EXITUS'):
        noria.liberar_de_tarjeta(tarjeta)
        if tarjeta.fase_evacuacion:
            tarjeta.fase_evacuacion = ''
            tarjeta.save()
    _registrar(request, tarjeta, accion, observaciones=request.data.get('observaciones', ''))
    return _respuesta_tarjeta(tarjeta)


@api_view(['POST'])
@transaction.atomic
def llegadaHospital(request, tarjeta_id):
    def aplicar(t):
        t.dest_in = t.hora_fin = timezone.now()
        t.estado_traslado = 'EN_HOSPITAL'
    return _accion_simple(request, tarjeta_id, 'LLEGADA_HOSPITAL', aplicar)


@api_view(['POST'])
@transaction.atomic
def altaInSitu(request, tarjeta_id):
    def aplicar(t):
        t.hora_fin = timezone.now()
        t.estado_traslado = 'ALTA_IN_SITU'
    return _accion_simple(request, tarjeta_id, 'ALTA_IN_SITU', aplicar)


@api_view(['POST'])
@transaction.atomic
def exitus(request, tarjeta_id):
    def aplicar(t):
        t.hora_fin = timezone.now()
        t.triaje = 'NEGRO'
        t.estado_traslado = 'EXITUS'
    return _accion_simple(request, tarjeta_id, 'EXITUS', aplicar)


@api_view(['GET'])
def historial(request, tarjeta_id):
    tarjeta = get_object_or_404(Tarjeta, id=tarjeta_id)
    return Response(HistorialSerializer(tarjeta.historial_set.select_related('usuario', 'roll'), many=True).data)
