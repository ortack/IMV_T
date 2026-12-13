"""Noria de ambulancias.

El Responsable de Noria da entrada a las ambulancias que llegan (EN_NORIA), con sus plazas. El
Responsable de Evacuacion les asigna pacientes (ASIGNADA; una ambulancia puede llevar varios en el
mismo viaje). El Responsable de Noria avisa a la ambulancia de los pacientes que recoge y la envia al
PSA (HACIA_PSA). Cuando han salido todos sus pacientes hacia el hospital pasa a TRASLADANDO. Al
volver queda de nuevo en la noria para otro viaje.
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
    plazas = serializers.IntegerField(min_value=1, max_value=20, required=False)
    pacientes = serializers.SerializerMethodField()
    traslados = serializers.SerializerMethodField()

    class Meta:
        model = Ambulancia
        fields = ['id', 'evento', 'indicativo', 'tipo_recurso', 'plazas', 'estado', 'pacientes', 'viajes', 'traslados',
                  'hora_llegada_noria', 'hora_asignada', 'hora_hacia_psa', 'hora_salida']
        read_only_fields = ['evento', 'estado', 'viajes', 'hora_llegada_noria', 'hora_asignada', 'hora_hacia_psa',
                            'hora_salida']
        validators = []  # el indicativo repetido se comprueba a mano con un mensaje claro

    def get_pacientes(self, ambulancia):
        """Pacientes del viaje actual (a bordo o por recoger; si esta trasladando, los que lleva al hospital)."""
        if not ambulancia.pk or ambulancia.estado == 'EN_NORIA':
            return []
        lista = ambulancia.pacientes.select_related('traslada_a', 'psa').order_by('id')
        if ambulancia.estado == 'TRASLADANDO':
            if not ambulancia.hora_asignada:
                return []
            lista = lista.filter(estado_traslado__in=('EVACUADO', 'EN_HOSPITAL'), psa_out__gte=ambulancia.hora_asignada)
        else:
            lista = lista.filter(estado_traslado='PENDIENTE_EVACUACION')
        return [{'id': t.id, 'num_t': t.num_t, 'triaje': t.triaje, 'fase_evacuacion': t.fase_evacuacion,
                 'hospital': t.traslada_a.lugar if t.traslada_a else None,
                 'psa_nombre': t.psa.nombre if t.psa else None, 'pos_psa': t.pos_psa} for t in lista]

    def get_traslados(self, ambulancia):
        """Pacientes que esta ambulancia ha sacado hacia el hospital en el evento (en uno o varios viajes)."""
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


def plazas_libres(ambulancia):
    return ambulancia.plazas - ambulancia.a_bordo().count()


def asignar_ambulancia(tarjeta, ambulancia):
    """Sube la victima a la ambulancia (que puede llevar ya otros pacientes de este viaje).
    Si la victima tenia otra ambulancia sin salir, deja libre su plaza."""
    previa = tarjeta.ambulancia if tarjeta.ambulancia_id and tarjeta.ambulancia_id != getattr(ambulancia, 'id', None) else None
    tarjeta.ambulancia = ambulancia
    tarjeta.save()
    if previa:
        _soltar(previa)
    if ambulancia:
        if ambulancia.estado == 'EN_NORIA':
            ambulancia.estado, ambulancia.hora_asignada = 'ASIGNADA', timezone.now()
            ambulancia.save()
        notificar_ambulancia(ambulancia)


def _soltar(ambulancia):
    """Un paciente deja el viaje: si la ambulancia se queda sin pacientes y no ha salido, vuelve a la noria."""
    if ambulancia.estado in ('ASIGNADA', 'HACIA_PSA') and not ambulancia.a_bordo().exists():
        devolver_a_noria(ambulancia)
    else:
        notificar_ambulancia(ambulancia)


def devolver_a_noria(ambulancia):
    ambulancia.estado = 'EN_NORIA'
    ambulancia.hora_asignada = ambulancia.hora_hacia_psa = ambulancia.hora_salida = None
    ambulancia.save()
    notificar_ambulancia(ambulancia)


def liberar_de_tarjeta(tarjeta):
    """La victima ya no se evacua (alta in situ, exitus): libera su plaza en la ambulancia que no ha salido."""
    ambulancia = tarjeta.ambulancia
    if ambulancia and ambulancia.estado in ('ASIGNADA', 'HACIA_PSA'):
        tarjeta.ambulancia = None
        tarjeta.save()
        _soltar(ambulancia)


def salida_de_tarjeta(tarjeta):
    """La victima sale hacia el hospital. La ambulancia pasa a TRASLADANDO cuando han salido todos sus pacientes."""
    ambulancia = tarjeta.ambulancia
    if ambulancia and ambulancia.estado in ('ASIGNADA', 'HACIA_PSA'):
        if not ambulancia.a_bordo().exists():
            ambulancia.estado, ambulancia.hora_salida = 'TRASLADANDO', timezone.now()
            ambulancia.viajes += 1
            ambulancia.save()
        notificar_ambulancia(ambulancia)


@api_view(['GET', 'POST'])
@transaction.atomic
def ambulancias(request, evento_id):
    """GET: ambulancias del evento (?estado=EN_NORIA,ASIGNADA). POST: entrada en la noria (indicativo, tipo_recurso)."""
    if request.method == 'GET':
        lista = Ambulancia.objects.filter(evento=evento_id)
        if request.GET.get('estado'):
            lista = lista.filter(estado__in=request.GET['estado'].split(','))
        return Response(AmbulanciaSerializer(lista, many=True).data)
    serializer = AmbulanciaSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    indicativo = serializer.validated_data['indicativo']
    existente = Ambulancia.objects.select_for_update().filter(evento=evento_id, indicativo=indicativo).first()
    if existente and existente.estado != 'TRASLADANDO':
        return Response({'indicativo': [f'{indicativo} ya esta en la noria o en un traslado.']},
                        status=status.HTTP_400_BAD_REQUEST)
    tipo = serializer.validated_data['tipo_recurso']
    plazas = serializer.validated_data.get('plazas') or Ambulancia.PLAZAS_POR_TIPO.get(tipo, 1)
    if existente:  # vuelve a la noria tras un traslado (una ambulancia hace varios viajes en el evento)
        existente.tipo_recurso, existente.plazas = tipo, plazas
        existente.hora_llegada_noria = timezone.now()
        devolver_a_noria(existente)
        return Response(AmbulanciaSerializer(existente).data, status=status.HTTP_201_CREATED)
    ambulancia = serializer.save(evento_id=evento_id, plazas=plazas)
    return Response(notificar_ambulancia(ambulancia), status=status.HTTP_201_CREATED)


@api_view(['POST'])
@transaction.atomic
def hacia_psa(request, ambulancia_id):
    """El Responsable de Noria ha informado a la ambulancia de los pacientes que recoge y la envia al PSA.
    Tambien vale para avisar de un paciente anadido a una ambulancia que ya iba de camino."""
    ambulancia = get_object_or_404(Ambulancia.objects.select_for_update(), id=ambulancia_id)
    por_avisar = list(ambulancia.a_bordo().select_for_update().filter(fase_evacuacion='AMBULANCIA_ASIGNADA'))
    if ambulancia.estado not in ('ASIGNADA', 'HACIA_PSA') or not por_avisar:
        return Response({'detail': 'Esta ambulancia no tiene pacientes pendientes de avisar.'},
                        status=status.HTTP_409_CONFLICT)
    ambulancia.estado = 'HACIA_PSA'
    ambulancia.hora_hacia_psa = ambulancia.hora_hacia_psa or timezone.now()
    ambulancia.save()
    from .serializers import TarjetasSerializer
    from .acciones import funcion_de as _funcion_de  # evita la importacion circular
    for tarjeta in por_avisar:
        tarjeta.fase_evacuacion = 'AMBULANCIA_EN_CAMINO'
        tarjeta.save()
        Historial.objects.create(tarjeta=tarjeta, accion='AMBULANCIA_A_PSA',
                                 datos={'ambulancia': ambulancia.indicativo, 'tipo_recurso': ambulancia.tipo_recurso},
                                 usuario=request.user, roll=_funcion_de(request.user))
        datos_tarjeta = TarjetasSerializer(tarjeta).data
        transaction.on_commit(lambda d=datos_tarjeta: notificar_tarjeta(d))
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
    """Ambulancia elegida para la victima: libre en la noria o, si aun no ha salido del PSA, con plazas libres
    (puede llevar varios pacientes en el viaje). Devuelve (ambulancia, respuesta_de_error)."""
    ambulancia = Ambulancia.objects.select_for_update().filter(id=ambulancia_id, evento=tarjeta.evento_id).first()
    if not ambulancia or ambulancia.estado not in ('EN_NORIA', 'ASIGNADA', 'HACIA_PSA'):
        return None, Response({'detail': 'Esa ambulancia ya no esta disponible.'}, status=status.HTTP_409_CONFLICT)
    if tarjeta.ambulancia_id != ambulancia.id and plazas_libres(ambulancia) <= 0:
        return None, Response({'detail': f'{ambulancia.indicativo} no tiene plazas libres.'},
                              status=status.HTTP_409_CONFLICT)
    return ambulancia, None
