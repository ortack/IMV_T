"""Avisos en tiempo real a los clientes conectados a un evento (Django Channels)."""
import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

logger = logging.getLogger(__name__)


def grupo_evento(evento_id):
    return f'evento_{evento_id}'


def notificar_tarjeta(tarjeta_data):
    """Envia la tarjeta actualizada a todos los clientes del evento. Nunca rompe la peticion."""
    evento_id = tarjeta_data.get('evento')
    if not evento_id:
        return
    try:
        capa = get_channel_layer()
        if capa is None:
            return
        async_to_sync(capa.group_send)(grupo_evento(evento_id), {
            'type': 'tarjeta.actualizada',
            'tarjeta': tarjeta_data,
        })
    except Exception as e:  # Redis caido, etc.: la peticion sigue siendo valida
        logger.warning('No se pudo notificar en tiempo real: %s', e)
