"""API interna del puente LoRa (/api/radio/...) y alarmas por radio desde el puesto de mando.

El puente (comando puente_lora en la Raspberry) se autentica con la cabecera X-Radio-Token,
que debe coincidir con RADIO_TOKEN de config.py. Sin RADIO_TOKEN estas rutas quedan cerradas.
"""
import hmac
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import BasePermission
from rest_framework.response import Response

from tarjetas.models import Evento, MensajeRadioSaliente

from . import avisos, servicio
from .codec import FUNCIONES

ESPERA_ACK = timedelta(seconds=60)


class TokenRadio(BasePermission):
    def has_permission(self, request, view):
        token = getattr(settings, 'RADIO_TOKEN', '')
        return bool(token) and hmac.compare_digest(request.headers.get('X-Radio-Token', ''), token)


def _puente(vista):
    return authentication_classes([])(permission_classes([TokenRadio])(vista))


@api_view(['POST'])
@_puente
def entrada(request):
    """Un paquete recibido por el nodo del puesto de mando: {nodo, carga (hex), snr?, rssi?}."""
    try:
        nodo = int(request.data['nodo'])
        carga = bytes.fromhex(request.data['carga'])
    except (KeyError, TypeError, ValueError):
        return Response({'detail': 'Se esperan nodo (entero) y carga (hex).'}, status=status.HTTP_400_BAD_REQUEST)
    return Response(servicio.procesar(nodo, carga, request.data.get('snr'), request.data.get('rssi')))


def _salida_json(m):
    return {'id': m.id, 'tipo': m.tipo, 'destino': m.destino, 'seq': m.seq, 'carga': bytes(m.carga).hex(),
            'prioridad': m.prioridad, 'quiere_ack': m.quiere_ack, 'intentos': m.intentos}


@api_view(['GET'])
@_puente
def salida(request):
    """Mensajes por enviar, el mas urgente primero: pendientes y enviados sin confirmar tras ESPERA_ACK."""
    limite = timezone.now() - ESPERA_ACK
    with transaction.atomic():
        caducados = MensajeRadioSaliente.objects.filter(estado='ENVIADO', quiere_ack=True, enviado__lt=limite)
        for m in caducados.select_for_update():
            if m.intentos >= m.max_intentos:
                m.estado = 'FALLIDO'
                m.save(update_fields=['estado'])
    pendientes = MensajeRadioSaliente.objects.filter(estado='PENDIENTE') | MensajeRadioSaliente.objects.filter(
        estado='ENVIADO', quiere_ack=True, enviado__lt=limite)
    return Response([_salida_json(m) for m in pendientes.order_by('prioridad', 'id')[:20]])


@api_view(['POST'])
@_puente
def salida_estado(request, mensaje_id):
    """El puente informa: {estado: ENVIADO | FALLIDO}."""
    estado = request.data.get('estado')
    if estado not in ('ENVIADO', 'FALLIDO'):
        return Response({'estado': ['ENVIADO o FALLIDO']}, status=status.HTTP_400_BAD_REQUEST)
    with transaction.atomic():
        m = MensajeRadioSaliente.objects.select_for_update().filter(id=mensaje_id).first()
        if m is None:
            return Response(status=status.HTTP_404_NOT_FOUND)
        if m.estado == 'CONFIRMADO':
            return Response(_salida_json(m))
        if estado == 'ENVIADO':
            m.intentos += 1
            m.enviado = timezone.now()
        m.estado = estado
        m.save()
    return Response(_salida_json(m))


@api_view(['POST'])
@_puente
def nodos(request):
    """Telemetria de la malla que ve el nodo de mando: {mando?: num, nodos: [{num, nombre_corto, nombre,
    bateria, snr, rssi}]}."""
    mando = request.data.get('mando')
    vistos = 0
    for n in request.data.get('nodos', []):
        try:
            num = int(n['num'])
        except (KeyError, TypeError, ValueError):
            continue
        servicio.actualizar_nodo(num, nombre_corto=n.get('nombre_corto'), nombre=n.get('nombre'),
                                 bateria=n.get('bateria'), snr=n.get('snr'), rssi=n.get('rssi'),
                                 es_mando=(num == mando) if mando else None)
        vistos += 1
    if mando:
        servicio.actualizar_nodo(int(mando), es_mando=True)
    return Response({'actualizados': vistos})


@api_view(['POST'])
@transaction.atomic
def alarma(request):
    """Puesto de mando: alarma por radio. {funciones: [...], texto, codigo?, evento?, nodo?}."""
    funciones = request.data.get('funciones') or []
    texto = (request.data.get('texto') or '').strip()
    desconocidas = [f for f in funciones if f not in FUNCIONES]
    if not texto or desconocidas or not (funciones or request.data.get('nodo')):
        return Response({'detail': 'Indica texto y funciones validas (o un nodo).', 'desconocidas': desconocidas},
                        status=status.HTTP_400_BAD_REQUEST)
    evento = request.data.get('evento') or getattr(Evento.activo_actual(), 'id', None)
    if not evento:
        return Response({'detail': 'No hay evento activo.'}, status=status.HTTP_400_BAD_REQUEST)
    m = avisos.alarma(int(evento), funciones, texto, int(request.data.get('codigo') or 0), request.data.get('nodo'))
    return Response(_salida_json(m), status=status.HTTP_201_CREATED)
