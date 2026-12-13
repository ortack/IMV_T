"""Mensajes del puesto de mando hacia los moviles: se dejan en la bandeja de salida
(MensajeRadioSaliente) y el puente LoRa de la Raspberry los envia."""
import logging
import time
from datetime import timedelta

from django.conf import settings
from django.db.models import Count
from django.utils import timezone

from tarjetas.models import MensajeRadioSaliente, NodoRadio, Tarjeta

from .codec import ESTADOS_RESUMEN, ErrorCodec, codificar

logger = logging.getLogger(__name__)

PRIORIDAD_ALARMA = 0
PRIORIDAD_ASIGNACION = 1
PRIORIDAD_RESUMEN = 5


def radio_activa():
    """Hay radio en uso si algun nodo de campo se ha oido hace poco. Si no, no se encola nada."""
    ventana = timedelta(minutes=getattr(settings, 'RADIO_VENTANA_MINUTOS', 120))
    return NodoRadio.objects.filter(es_mando=False, visto__gte=timezone.now() - ventana).exists()


def encolar(evento_id, tipo, datos, destino=None, prioridad=PRIORIDAD_ASIGNACION, tarjeta=None, quiere_ack=True):
    """Codifica el mensaje y lo deja pendiente. Devuelve el MensajeRadioSaliente o None si no se puede codificar."""
    mensaje = MensajeRadioSaliente.objects.create(evento_id=evento_id, tipo=tipo, destino=destino,
                                                  prioridad=prioridad, tarjeta=tarjeta, quiere_ack=quiere_ack)
    mensaje.seq = mensaje.id & 0xFFFF
    try:
        mensaje.carga = codificar({'tipo': tipo, 'evento': evento_id, 'seq': mensaje.seq, 'ts': int(time.time()),
                                   **datos})
    except ErrorCodec as e:
        logger.warning('No se envia %s por radio: %s', tipo, e)
        mensaje.delete()
        return None
    mensaje.save(update_fields=['seq', 'carga'])
    return mensaje


def _ref_valida(tarjeta):
    return tarjeta.evento_id and tarjeta.num_t.isascii() and len(tarjeta.num_t) <= 32


def hospital_asignado(tarjeta):
    if not radio_activa() or not _ref_valida(tarjeta) or not tarjeta.traslada_a_id or tarjeta.traslada_a_id > 255:
        return None
    return encolar(tarjeta.evento_id, 'HOSPITAL_ASIGNADO',
                   {'ref': tarjeta.num_t, 'hospital': tarjeta.traslada_a_id,
                    'prioridad_evacuacion': tarjeta.prioridad_evacuacion or ''}, tarjeta=tarjeta)


def ambulancia_asignada(tarjeta, ambulancia):
    if not radio_activa() or not _ref_valida(tarjeta):
        return None
    if ambulancia.id > 255:  # sin indice corto: va como alarma de texto
        return alarma(tarjeta.evento_id, ['RESPONSABLE_EVACUACION', 'MANDO_ASISTENCIAL'],
                      f'{tarjeta.num_t}: {ambulancia.indicativo}', codigo=2)
    return encolar(tarjeta.evento_id, 'AMBULANCIA_ASIGNADA',
                   {'ref': tarjeta.num_t, 'ambulancia': ambulancia.id, 'recurso': ambulancia.tipo_recurso or ''},
                   tarjeta=tarjeta)


def alarma(evento_id, funciones, texto, codigo=0, destino=None):
    """Alarma u orden a unas funciones (difusion) o a un nodo concreto."""
    return encolar(evento_id, 'ALARMA', {'funciones': list(funciones), 'codigo': codigo, 'texto': texto},
                   destino=destino, prioridad=PRIORIDAD_ALARMA)


def resumen(evento_id):
    tarjetas = Tarjeta.objects.filter(evento=evento_id)
    colores = dict(tarjetas.values_list('triaje').annotate(n=Count('id')))
    estados = dict(tarjetas.values_list('estado_traslado').annotate(n=Count('id')))
    return encolar(evento_id, 'RESUMEN', {'colores': colores, 'estados': {e: estados.get(e, 0) for e in ESTADOS_RESUMEN}},
                   prioridad=PRIORIDAD_RESUMEN, quiere_ack=False)
