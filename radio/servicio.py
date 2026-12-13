"""Procesa lo que llega por radio: decodifica, evita duplicados y aplica la operacion
con las mismas reglas que la API HTTP (api/acciones.py)."""
import datetime
import logging

from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from api import acciones
from api.acciones import Contexto, ErrorAccion
from tarjetas.models import Evento, Historial, MensajeRadioSaliente, NodoRadio, OperacionRecibida, Roll, Tarjeta

from .codec import ErrorCodec, TIPOS, decodificar, metros_a_posicion

logger = logging.getLogger(__name__)

APLICADA, DUPLICADA, RECHAZADA = 'APLICADA', 'DUPLICADA', 'RECHAZADA'


def _resultado(resultado, motivo=0, detalle='', tarjeta=None, responder=True, mensaje=None):
    return {'resultado': resultado, 'motivo': motivo, 'detalle': detalle,
            'tarjeta': tarjeta.id if tarjeta else None, 'responder': responder,
            'tipo': mensaje and mensaje['tipo'], 'seq': mensaje and mensaje['seq'],
            'evento': mensaje and mensaje['evento']}


def actualizar_nodo(num, **campos):
    nodo, _ = NodoRadio.objects.get_or_create(num=num)
    for k, v in campos.items():
        if v is not None:
            setattr(nodo, k, v)
    nodo.visto = timezone.now()
    nodo.save()
    return nodo


def procesar(nodo_num, carga, snr=None, rssi=None):
    """Aplica un paquete recibido del nodo `nodo_num`. Devuelve el resultado para el ACK de radio."""
    nodo = actualizar_nodo(nodo_num, snr=snr, rssi=rssi)
    try:
        m = decodificar(carga)
    except ErrorCodec as e:
        logger.warning('Paquete de radio no valido del nodo %s: %s', nodo_num, e)
        return _resultado(RECHAZADA, acciones.MOTIVO_FORMATO, str(e), responder=False)

    if TIPOS[m['tipo']] >= 16:  # mensaje de bajada: no deberia llegar al puesto de mando
        return _resultado(RECHAZADA, acciones.MOTIVO_TIPO, 'Mensaje de bajada', responder=False, mensaje=m)
    if m['tipo'] == 'ACK_APP':
        return _confirmar_salientes(nodo, m)
    if m['tipo'] == 'HOLA':
        return _hola(nodo, m)

    clave = f"lora:{nodo_num}:{m['evento']}:{m['seq']}"
    with transaction.atomic():
        previa = OperacionRecibida.objects.select_for_update().filter(clave=clave).first()
        if previa:
            if previa.resultado == APLICADA:
                return _resultado(DUPLICADA, tarjeta=previa.tarjeta, mensaje=m)
            return _resultado(RECHAZADA, previa.motivo, 'Ya rechazada', previa.tarjeta, mensaje=m)
        tarjeta, motivo, detalle = None, 0, ''
        try:
            with transaction.atomic():
                tarjeta = _aplicar(nodo, m)
        except ErrorAccion as e:
            motivo, detalle = e.motivo, str(e.cuerpo)
        except ValidationError as e:
            datos = e.detail if isinstance(e.detail, dict) else {}
            motivo = acciones.MOTIVO_NUMERO_REPETIDO if 'num_t' in datos else acciones.MOTIVO_DATOS
            detalle = str(e.detail)
        if tarjeta is None and not motivo:
            motivo = acciones.MOTIVO_DATOS
        if motivo and tarjeta is None and 'ref' in m:
            tarjeta = Tarjeta.objects.filter(evento=m['evento'], num_t=m['ref']).first()
        resultado = RECHAZADA if motivo else APLICADA
        OperacionRecibida.objects.create(clave=clave, canal='LORA', tipo=m['tipo'], tarjeta=tarjeta,
                                         resultado=resultado, motivo=motivo, nodo=nodo_num)
        if resultado == APLICADA:
            acciones.notificar(tarjeta)
        else:
            logger.info('Radio %s rechazada (%s): %s', clave, motivo, detalle)
    return _resultado(resultado, motivo, detalle, tarjeta, mensaje=m)


def _aplicar(nodo, m):
    evento = Evento.objects.filter(id=m['evento']).first()
    if evento is None:
        raise ErrorAccion(f"El evento {m['evento']} no existe.", motivo=acciones.MOTIVO_EVENTO)
    ctx = Contexto(usuario=nodo.usuario, canal='LORA', nodo=nodo.num)
    if m.get('pos'):
        ctx.latitud, ctx.longitud = metros_a_posicion(m['pos'][0], m['pos'][1], evento.latitud, evento.longitud)
    tipo = m['tipo']

    if tipo == 'ALTA':
        return acciones.alta(ctx, {
            'evento': evento.id, 'num_t': m['ref'], 'triaje_ini': m['color'], 'paso_start': m['paso_start'],
            'actuaciones': m['actuaciones'], 'sexo': m['sexo'], 'edad': m['edad'], 'grupo_edad': m['grupo_edad'],
            'latitud': ctx.latitud, 'longitud': ctx.longitud})

    tarjeta = Tarjeta.objects.filter(evento=evento, num_t=m['ref']).first()
    if tarjeta is None:
        raise ErrorAccion(f"No existe la tarjeta {m['ref']}.", motivo=acciones.MOTIVO_NO_ENCONTRADA)

    if tipo == 'RETRIAJE':
        hora = datetime.datetime.fromtimestamp(m['ts'], tz=datetime.timezone.utc)
        if Historial.objects.filter(tarjeta=tarjeta, accion='RETRIAJE', hora__gt=hora).exists():
            raise ErrorAccion('Hay un re-triaje posterior.', motivo=acciones.MOTIVO_OBSOLETA)
        return acciones.retriaje(ctx, tarjeta.id, {'triaje': m['color']})
    if tipo == 'ESTADO':
        estado = m['estado']
        if estado == 'EN_PSA':
            return acciones.psa_in(ctx, tarjeta.id, {'psa': m['psa']})
        if estado == 'EVACUADO':
            return acciones.salida(ctx, tarjeta.id, {})
        simples = {'EN_HOSPITAL': acciones.llegada_hospital, 'ALTA_IN_SITU': acciones.alta_in_situ,
                   'EXITUS': acciones.exitus}
        if estado in simples:
            return simples[estado](ctx, tarjeta.id)
        raise ErrorAccion(f'El estado {estado} no se cambia por radio.', motivo=acciones.MOTIVO_DATOS)
    if tipo == 'SOLICITUD_TRASLADO':
        return acciones.solicitar_traslado(ctx, tarjeta.id, {'tipo_recurso': m['recurso']},
                                           m['prioridad_evacuacion'])
    if tipo == 'SEGUNDO_TRIAJE_MIN':
        datos = {k: m[k] for k in ('prioridad_tratamiento', 'prioridad_evacuacion', 'spo2', 'fc') if m[k]}
        if m['gcs']:
            ctx.observaciones = f"GCS {m['gcs']} (via radio)"
        return acciones.segundo_triaje(ctx, tarjeta.id, datos)
    raise ErrorAccion(f'Tipo {tipo} no soportado.', motivo=acciones.MOTIVO_TIPO)


def _hola(nodo, m):
    """El movil se presenta: liga el nodo a su usuario y funcion."""
    User = get_user_model()
    if m['usuario']:
        nodo.usuario = User.objects.filter(id=m['usuario']).first() or nodo.usuario
    if m['funcion']:
        nodo.roll = Roll.objects.filter(codigo=m['funcion']).first() or nodo.roll
    if m['bateria'] is not None:
        nodo.bateria = m['bateria']
    nodo.save()
    return _resultado(APLICADA, mensaje=m)


def _confirmar_salientes(nodo, m):
    """El movil confirma mensajes de bajada (directos a el o de difusion)."""
    from django.db.models import Q
    n = (MensajeRadioSaliente.objects
         .filter(evento_id=m['evento'], seq__in=m['seqs'], estado__in=('PENDIENTE', 'ENVIADO'))
         .filter(Q(destino=nodo.num) | Q(destino__isnull=True))
         .update(estado='CONFIRMADO', confirmado=timezone.now()))
    return _resultado(APLICADA, detalle=f'{n} confirmados', responder=False, mensaje=m)
