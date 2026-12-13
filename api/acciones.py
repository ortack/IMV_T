"""Acciones sobre las tarjetas, comunes a la API HTTP y a la radio LoRa.

Las vistas de api/views.py y el servicio de radio (radio/servicio.py) llaman a estas funciones,
asi que las dos vias aplican exactamente las mismas reglas (maquina de estados, noria, historial).
Deben llamarse dentro de una transaccion (bloquean la tarjeta con select_for_update).
"""
from dataclasses import dataclass
from typing import Any, Optional

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status

from tarjetas.models import Historial, PerfilUsuario, Tarjeta, mover_victima

from . import noria
from .realtime import notificar_tarjeta
from .serializers import (
    AltaTarjetaSerializer, EvacuacionSerializer, HospitalSerializer, PsaInSerializer, RetriajeSerializer,
    SalidaSerializer, SegundoTriajeSerializer, SolicitudTrasladoSerializer, TarjetasSerializer,
)

# Motivos de rechazo que viajan en el ACK de radio (ACK_SERV.motivo)
MOTIVO_NO_ENCONTRADA = 1
MOTIVO_ESTADO = 2
MOTIVO_DATOS = 3
MOTIVO_EVENTO = 5
MOTIVO_NUMERO_REPETIDO = 6
MOTIVO_OBSOLETA = 7
MOTIVO_TIPO = 8
MOTIVO_FORMATO = 9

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


class ErrorAccion(Exception):
    """La accion no se puede aplicar. `cuerpo` es la respuesta HTTP; `motivo`, el codigo para la radio."""

    def __init__(self, cuerpo, estado_http=status.HTTP_409_CONFLICT, motivo=MOTIVO_ESTADO):
        super().__init__(cuerpo)
        self.cuerpo = cuerpo if isinstance(cuerpo, dict) else {'detail': cuerpo}
        self.estado_http = estado_http
        self.motivo = motivo


@dataclass
class Contexto:
    """Quien hace la accion, desde donde y por que canal."""
    usuario: Any = None
    latitud: Optional[float] = None
    longitud: Optional[float] = None
    observaciones: str = ''
    canal: str = 'HTTP'
    nodo: Optional[int] = None

    @classmethod
    def de_request(cls, request):
        datos = getattr(request, 'data', {}) or {}
        return cls(usuario=request.user if request.user.is_authenticated else None,
                   latitud=datos.get('latitud'), longitud=datos.get('longitud'),
                   observaciones=datos.get('observaciones', '') or '')


def funcion_de(usuario):
    """Funcion asignada al usuario (no la que diga el cliente)."""
    if usuario is None or not usuario.is_authenticated:
        return None
    perfil = PerfilUsuario.objects.filter(usuario=usuario).select_related('roll').first()
    return perfil.roll if perfil else None


def registrar(ctx, tarjeta, accion, datos=None, posicion=None, observaciones=None):
    if posicion:  # la victima se ha movido al PSA o al hospital: el historial guarda la nueva posicion
        latitud, longitud = posicion['a']
    else:
        latitud, longitud = ctx.latitud, ctx.longitud
    Historial.objects.create(
        tarjeta=tarjeta, accion=accion, datos=datos or {},
        observaciones=(ctx.observaciones if observaciones is None else observaciones or '')[:150],
        usuario=ctx.usuario, roll=funcion_de(ctx.usuario), latitud=latitud, longitud=longitud,
        canal=ctx.canal, nodo=ctx.nodo,
    )


def notificar(tarjeta):
    """Aviso en tiempo real a los clientes del evento cuando la transaccion se confirme. Devuelve los datos."""
    data = TarjetasSerializer(tarjeta).data
    transaction.on_commit(lambda: notificar_tarjeta(data))
    return data


def _tarjeta(tarjeta_id):
    tarjeta = Tarjeta.objects.select_for_update().filter(id=tarjeta_id).first()
    if tarjeta is None:
        raise ErrorAccion({'detail': 'No encontrado.'}, status.HTTP_404_NOT_FOUND, MOTIVO_NO_ENCONTRADA)
    return tarjeta


def comprobar_estado(tarjeta, accion):
    if tarjeta.estado_traslado not in TRANSICIONES[accion]:
        raise ErrorAccion(f'No se puede hacer {accion} con la tarjeta en estado {tarjeta.estado_traslado}.')


def _datos_validos(serializer):
    return {k: (v.pk if hasattr(v, 'pk') else v) for k, v in serializer.validated_data.items()}


def _de_respuesta(error):
    """Convierte la Response de error de noria.py en ErrorAccion."""
    return ErrorAccion(error.data, error.status_code, MOTIVO_ESTADO if error.status_code == 409 else MOTIVO_DATOS)


# --- Acciones -------------------------------------------------------------------

def alta(ctx, datos):
    serializer = AltaTarjetaSerializer(data=datos)
    serializer.is_valid(raise_exception=True)
    try:
        with transaction.atomic():
            tarjeta = serializer.save()
    except IntegrityError:  # dos altas simultaneas con el mismo numero
        raise ErrorAccion({'num_t': ['Ya existe una tarjeta con este numero en el evento.']},
                          status.HTTP_400_BAD_REQUEST, MOTIVO_NUMERO_REPETIDO)
    registrar(ctx, tarjeta, 'ALTA', _datos_validos(serializer), observaciones='')
    if tarjeta.estado_traslado == 'EXITUS':
        registrar(ctx, tarjeta, 'EXITUS', observaciones='')
    return tarjeta


def editar(ctx, tarjeta_id, datos, observaciones=None):
    tarjeta = _tarjeta(tarjeta_id)
    serializer = TarjetasSerializer(tarjeta, data=datos, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()
    registrar(ctx, tarjeta, 'EDICION', _datos_validos(serializer), observaciones=observaciones)
    return tarjeta


def retriaje(ctx, tarjeta_id, datos):
    tarjeta = _tarjeta(tarjeta_id)
    comprobar_estado(tarjeta, 'RETRIAJE')
    serializer = RetriajeSerializer(data=datos)
    serializer.is_valid(raise_exception=True)
    anterior = tarjeta.triaje
    tarjeta.triaje = serializer.validated_data['triaje']
    if tarjeta.triaje == 'NEGRO':
        tarjeta.estado_traslado = 'EXITUS'
        tarjeta.hora_fin = timezone.now()
    tarjeta.save()
    registrar(ctx, tarjeta, 'RETRIAJE', {'de': anterior, 'a': tarjeta.triaje},
              serializer.validated_data.get('observaciones', ctx.observaciones))
    return tarjeta


def _con_serializer(ctx, tarjeta_id, accion, serializer_class, datos, aplicar):
    tarjeta = _tarjeta(tarjeta_id)
    comprobar_estado(tarjeta, accion)
    serializer = serializer_class(tarjeta, data=datos, partial=False)
    serializer.is_valid(raise_exception=True)
    tarjeta = serializer.save()
    movimiento = aplicar(tarjeta)
    tarjeta.save()
    registro = _datos_validos(serializer)
    if movimiento:
        registro['posicion'] = movimiento
    registrar(ctx, tarjeta, accion, registro, movimiento)
    return tarjeta


def psa_in(ctx, tarjeta_id, datos):
    def aplicar(t):
        t.psa_in = timezone.now()
        t.estado_traslado = 'EN_PSA'
        return mover_victima(t, t.psa)
    return _con_serializer(ctx, tarjeta_id, 'PSA_IN', PsaInSerializer, datos, aplicar)


def segundo_triaje(ctx, tarjeta_id, datos):
    def aplicar(t):
        if t.prioridad_evacuacion and t.prioridad_evacuacion != 'EXPECTANTE':
            t.estado_traslado = 'PENDIENTE_EVACUACION'
    return _con_serializer(ctx, tarjeta_id, 'SEGUNDO_TRIAJE', SegundoTriajeSerializer, datos, aplicar)


def evacuacion(ctx, tarjeta_id, datos):
    """Asigna hospital y recurso. La victima sigue en el PSA hasta la salida.
    Con `ambulancia` se usa una de la noria (su indicativo y tipo) y queda asignada a la victima."""
    tarjeta = _tarjeta(tarjeta_id)
    comprobar_estado(tarjeta, 'ASIGNAR_EVACUACION')
    datos = dict(datos)
    ambulancia = None
    if datos.get('ambulancia'):
        ambulancia, error = noria.ambulancia_para_evacuar(tarjeta, datos['ambulancia'])
        if error:
            raise _de_respuesta(error)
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
    registrar(ctx, tarjeta, 'ASIGNAR_EVACUACION', registro)
    return tarjeta


def _fase(tarjeta_id, accion, fases, mensaje):
    """Tarjeta bloqueada si esta en una de las fases previas del traslado."""
    tarjeta = _tarjeta(tarjeta_id)
    comprobar_estado(tarjeta, accion)
    if tarjeta.fase_evacuacion not in fases:
        raise ErrorAccion(mensaje)
    return tarjeta


def solicitar_traslado(ctx, tarjeta_id, datos, prioridad_evacuacion=''):
    """Mando Asistencial: solicita el traslado (tipo de recurso). Avisa al CCU."""
    tarjeta = _fase(tarjeta_id, 'SOLICITAR_TRASLADO', ('', 'SOLICITADO'),
                    'El traslado de esta victima ya esta en marcha.')
    serializer = SolicitudTrasladoSerializer(tarjeta, data=datos)
    serializer.is_valid(raise_exception=True)
    tarjeta = serializer.save()
    tarjeta.estado_traslado, tarjeta.fase_evacuacion = 'PENDIENTE_EVACUACION', 'SOLICITADO'
    if prioridad_evacuacion:
        tarjeta.prioridad_evacuacion = prioridad_evacuacion
    tarjeta.save()
    registro = _datos_validos(serializer)
    if prioridad_evacuacion:
        registro['prioridad_evacuacion'] = prioridad_evacuacion
    registrar(ctx, tarjeta, 'SOLICITAR_TRASLADO', registro)
    return tarjeta


def asignar_hospital(ctx, tarjeta_id, datos):
    """CCU: asigna el hospital de destino. Avisa al Responsable de Evacuacion (tambien por radio)."""
    tarjeta = _fase(tarjeta_id, 'ASIGNAR_HOSPITAL', ('SOLICITADO', 'HOSPITAL_ASIGNADO'),
                    'Esta victima no tiene un traslado solicitado pendiente de hospital.')
    serializer = HospitalSerializer(tarjeta, data=datos)
    serializer.is_valid(raise_exception=True)
    tarjeta = serializer.save()
    tarjeta.fase_evacuacion = 'HOSPITAL_ASIGNADO'
    tarjeta.save()
    registrar(ctx, tarjeta, 'ASIGNAR_HOSPITAL', _datos_validos(serializer))
    from radio import avisos
    avisos.hospital_asignado(tarjeta)
    return tarjeta


def asignar_ambulancia(ctx, tarjeta_id, ambulancia_id):
    """Responsable de Evacuacion: asigna una ambulancia de la noria. Avisa al Responsable de Noria."""
    tarjeta = _fase(tarjeta_id, 'ASIGNAR_AMBULANCIA', ('HOSPITAL_ASIGNADO', 'AMBULANCIA_ASIGNADA'),
                    'Esta victima aun no tiene hospital asignado (o la ambulancia ya va de camino).')
    if not ambulancia_id:
        raise ErrorAccion({'ambulancia': ['Elige una ambulancia de la noria.']}, status.HTTP_400_BAD_REQUEST,
                          MOTIVO_DATOS)
    ambulancia, error = noria.ambulancia_para_evacuar(tarjeta, ambulancia_id)
    if error:
        raise _de_respuesta(error)
    tarjeta.traslada_por, tarjeta.tipo_recurso = ambulancia.indicativo, ambulancia.tipo_recurso
    tarjeta.fase_evacuacion = 'AMBULANCIA_ASIGNADA'
    tarjeta.save()
    noria.asignar_ambulancia(tarjeta, ambulancia)
    registrar(ctx, tarjeta, 'ASIGNAR_AMBULANCIA', {'ambulancia': ambulancia.id, 'traslada_por': ambulancia.indicativo,
                                                  'tipo_recurso': ambulancia.tipo_recurso}, observaciones='')
    from radio import avisos
    avisos.ambulancia_asignada(tarjeta, ambulancia)
    return tarjeta


def salida(ctx, tarjeta_id, datos):
    """El Responsable de Evacuacion confirma que sale hacia el hospital asignado."""
    tarjeta = _tarjeta(tarjeta_id)
    comprobar_estado(tarjeta, 'PSA_OUT')
    if (not tarjeta.traslada_a_id or not tarjeta.traslada_por
            or tarjeta.fase_evacuacion not in ('', 'AMBULANCIA_ASIGNADA', 'AMBULANCIA_EN_CAMINO')):
        raise ErrorAccion('Esta tarjeta aun no tiene evacuacion asignada (hospital y ambulancia).')
    serializer = SalidaSerializer(tarjeta, data=datos, partial=True)
    serializer.is_valid(raise_exception=True)
    tarjeta = serializer.save()
    tarjeta.psa_out = timezone.now()
    tarjeta.estado_traslado = 'EVACUADO'
    tarjeta.fase_evacuacion = ''
    movimiento = mover_victima(tarjeta, tarjeta.traslada_a)
    tarjeta.save()
    noria.salida_de_tarjeta(tarjeta)
    registro = {'traslada_a': tarjeta.traslada_a_id, 'traslada_por': tarjeta.traslada_por,
                'tipo_recurso': tarjeta.tipo_recurso}
    if movimiento:
        registro['posicion'] = movimiento
    registrar(ctx, tarjeta, 'PSA_OUT', registro, movimiento)
    return tarjeta


def _simple(ctx, tarjeta_id, accion, aplicar):
    tarjeta = _tarjeta(tarjeta_id)
    comprobar_estado(tarjeta, accion)
    aplicar(tarjeta)
    tarjeta.save()
    if tarjeta.estado_traslado in ('ALTA_IN_SITU', 'EXITUS'):
        noria.liberar_de_tarjeta(tarjeta)
        if tarjeta.fase_evacuacion:
            tarjeta.fase_evacuacion = ''
            tarjeta.save()
    registrar(ctx, tarjeta, accion)
    return tarjeta


def llegada_hospital(ctx, tarjeta_id):
    def aplicar(t):
        t.dest_in = t.hora_fin = timezone.now()
        t.estado_traslado = 'EN_HOSPITAL'
    return _simple(ctx, tarjeta_id, 'LLEGADA_HOSPITAL', aplicar)


def alta_in_situ(ctx, tarjeta_id):
    def aplicar(t):
        t.hora_fin = timezone.now()
        t.estado_traslado = 'ALTA_IN_SITU'
    return _simple(ctx, tarjeta_id, 'ALTA_IN_SITU', aplicar)


def exitus(ctx, tarjeta_id):
    def aplicar(t):
        t.hora_fin = timezone.now()
        t.triaje = 'NEGRO'
        t.estado_traslado = 'EXITUS'
    return _simple(ctx, tarjeta_id, 'EXITUS', aplicar)
