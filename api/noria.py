"""Noria de ambulancias.

El Responsable de Noria da entrada a las ambulancias que llegan (EN_NORIA). El Mando Asistencial
asigna una de ellas al evacuar una victima (ASIGNADA). El Responsable de Noria avisa a la
ambulancia de que tarjeta debe llevarse y marca que se dirige al PSA (HACIA_PSA). Al confirmar la
salida hacia el hospital pasa a TRASLADANDO. Al volver queda de nuevo en la noria.
"""
import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import api_view
from rest_framework.response import Response

from tarjetas.models import Ambulancia, Historial, Tarjeta

from .realtime import grupo_evento, notificar_tarjeta

logger = logging.getLogger(__name__)


class AmbulanciaSerializer(serializers.ModelSerializer):
    tarjeta_num = serializers.CharField(source='tarjeta.num_t', read_only=True, default=None)
    tarjeta_triaje = serializers.CharField(source='tarjeta.triaje', read_only=True, default=None)
    hospital = serializers.CharField(source='tarjeta.traslada_a.lugar', read_only=True, default=None)
    psa_nombre = serializers.CharField(source='tarjeta.psa.nombre', read_only=True, default=None)
    pos_psa = serializers.CharField(source='tarjeta.pos_psa', read_only=True, default=None)
    traslados = serializers.SerializerMethodField()

    class Meta:
        model = Ambulancia
        fields = ['id', 'evento', 'indicativo', 'tipo_recurso', 'estado', 'tarjeta', 'tarjeta_num', 'tarjeta_triaje',
                  'hospital', 'psa_nombre', 'pos_psa', 'hora_llegada_noria', 'hora_asignada', 'hora_hacia_psa',
                  'hora_salida', 'traslados']
        read_only_fields = ['evento', 'estado', 'tarjeta', 'hora_llegada_noria', 'hora_asignada', 'hora_hacia_psa',
                            'hora_salida']
        validators = []  # el indicativo repetido se comprueba a mano con un mensaje claro

    def get_traslados(self, ambulancia):
        """Victimas que esta ambulancia ha sacado hacia el hospital en el evento (puede hacer varios viajes)."""
        if not ambulancia.pk:
            return 0
        return Historial.objects.filter(accion='PSA_OUT', tarjeta__evento=ambulancia.evento_id,
                                        datos__traslada_por=ambulancia.indicativo).count()

    def validate_indicativo(self, valor):
        valor = ' '.join(valor.upper().split())
        if not valor:
            raise serializers.ValidationError('Indica el indicativo de la ambulancia.')
        return valor


def notificar_ambulancia(ambulancia):
    """Avisa en tiempo real a los clientes del evento. Nunca rompe la peticion."""
    datos = AmbulanciaSerializer(ambulancia).data

    def enviar():
        try:
            capa = get_channel_layer()
            if capa is not None:
                async_to_sync(capa.group_send)(grupo_evento(datos['evento']),
                                               {'type': 'ambulancia.actualizada', 'ambulancia': datos})
        except Exception as e:
            logger.warning('No se pudo notificar en tiempo real: %s', e)
    transaction.on_commit(enviar)
    return datos


def asignar_ambulancia(tarjeta, ambulancia):
    """Deja la ambulancia ASIGNADA a la tarjeta y devuelve a la noria la que tuviera antes sin salir."""
    for previa in tarjeta.ambulancias.filter(estado='ASIGNADA').exclude(id=getattr(ambulancia, 'id', None)):
        devolver_a_noria(previa)
    if ambulancia and ambulancia.tarjeta_id != tarjeta.id:
        ambulancia.estado, ambulancia.tarjeta, ambulancia.hora_asignada = 'ASIGNADA', tarjeta, timezone.now()
        ambulancia.save()
        notificar_ambulancia(ambulancia)


def devolver_a_noria(ambulancia):
    ambulancia.estado, ambulancia.tarjeta = 'EN_NORIA', None
    ambulancia.hora_asignada = ambulancia.hora_hacia_psa = ambulancia.hora_salida = None
    ambulancia.save()
    notificar_ambulancia(ambulancia)


def liberar_de_tarjeta(tarjeta):
    """La victima ya no se evacua (alta in situ, exitus): la ambulancia que no ha salido vuelve a estar libre."""
    for a in tarjeta.ambulancias.filter(estado__in=('ASIGNADA', 'HACIA_PSA')):
        devolver_a_noria(a)


def salida_de_tarjeta(tarjeta):
    for a in tarjeta.ambulancias.filter(estado__in=('ASIGNADA', 'HACIA_PSA')):
        a.estado, a.hora_salida = 'TRASLADANDO', timezone.now()
        a.save()
        notificar_ambulancia(a)


@api_view(['GET', 'POST'])
@transaction.atomic
def ambulancias(request, evento_id):
    """GET: ambulancias del evento (?estado=EN_NORIA,ASIGNADA). POST: entrada en la noria (indicativo, tipo_recurso)."""
    if request.method == 'GET':
        lista = Ambulancia.objects.filter(evento=evento_id).select_related('tarjeta__traslada_a', 'tarjeta__psa')
        if request.GET.get('estado'):
            lista = lista.filter(estado__in=request.GET['estado'].split(','))
        return Response(AmbulanciaSerializer(lista, many=True).data)
    serializer = AmbulanciaSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    indicativo = serializer.validated_data['indicativo']
    existente = Ambulancia.objects.select_for_update().filter(evento=evento_id, indicativo=indicativo).first()
    if existente and existente.estado != 'TRASLADANDO':
        return Response({'indicativo': [f'{indicativo} ya esta en la noria o asignada.']},
                        status=status.HTTP_400_BAD_REQUEST)
    if existente:  # vuelve a la noria tras un traslado
        existente.tipo_recurso = serializer.validated_data['tipo_recurso']
        existente.hora_llegada_noria = timezone.now()
        devolver_a_noria(existente)
        return Response(AmbulanciaSerializer(existente).data, status=status.HTTP_201_CREATED)
    ambulancia = serializer.save(evento_id=evento_id)
    return Response(notificar_ambulancia(ambulancia), status=status.HTTP_201_CREATED)


@api_view(['POST'])
@transaction.atomic
def hacia_psa(request, ambulancia_id):
    """El Responsable de Noria ha informado a la ambulancia de la tarjeta que lleva y la envia al PSA."""
    ambulancia = get_object_or_404(Ambulancia.objects.select_for_update(), id=ambulancia_id)
    if ambulancia.estado != 'ASIGNADA' or not ambulancia.tarjeta_id:
        return Response({'detail': 'Esta ambulancia no tiene una victima asignada pendiente de avisar.'},
                        status=status.HTTP_409_CONFLICT)
    ambulancia.estado, ambulancia.hora_hacia_psa = 'HACIA_PSA', timezone.now()
    ambulancia.save()
    tarjeta = Tarjeta.objects.select_for_update().get(id=ambulancia.tarjeta_id)
    if tarjeta.fase_evacuacion == 'AMBULANCIA_ASIGNADA':
        tarjeta.fase_evacuacion = 'AMBULANCIA_EN_CAMINO'
        tarjeta.save()
        from .serializers import TarjetasSerializer
        datos_tarjeta = TarjetasSerializer(tarjeta).data
        transaction.on_commit(lambda: notificar_tarjeta(datos_tarjeta))
    from .views import _funcion_de  # evita la importacion circular
    Historial.objects.create(tarjeta=ambulancia.tarjeta, accion='AMBULANCIA_A_PSA',
                             datos={'ambulancia': ambulancia.indicativo, 'tipo_recurso': ambulancia.tipo_recurso},
                             usuario=request.user, roll=_funcion_de(request.user))
    return Response(notificar_ambulancia(ambulancia))


@api_view(['POST'])
@transaction.atomic
def vuelve_a_noria(request, ambulancia_id):
    """La ambulancia ha dejado a la victima en el hospital y vuelve a estar disponible en la noria."""
    ambulancia = get_object_or_404(Ambulancia.objects.select_for_update(), id=ambulancia_id)
    if ambulancia.estado != 'TRASLADANDO':
        return Response({'detail': 'Solo vuelve a la noria una ambulancia que ha hecho un traslado.'},
                        status=status.HTTP_409_CONFLICT)
    ambulancia.hora_llegada_noria = timezone.now()
    devolver_a_noria(ambulancia)
    return Response(AmbulanciaSerializer(ambulancia).data)


def ambulancia_para_evacuar(tarjeta, ambulancia_id):
    """Ambulancia elegida al asignar la evacuacion: debe estar libre en la noria del evento
    (o ser la que ya tenia asignada esta victima). Devuelve (ambulancia, respuesta_de_error)."""
    ambulancia = Ambulancia.objects.select_for_update().filter(id=ambulancia_id, evento=tarjeta.evento_id).first()
    if ambulancia and (ambulancia.estado == 'EN_NORIA' or ambulancia.tarjeta_id == tarjeta.id):
        return ambulancia, None
    return None, Response({'detail': 'Esa ambulancia ya no esta disponible en la noria.'},
                          status=status.HTTP_409_CONFLICT)

