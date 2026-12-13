"""Puente LoRa del puesto de mando: nodo Meshtastic <-> Django (/api/radio/). Ver radio/puente.py.

Raspberry con el RAK4631 del Keepteen D5 por USB (servicio deploy/systemd/puente_lora.service):
    python manage.py puente_lora --puerto /dev/ttyACM0

Sin hardware, con moviles simulados contra el servidor de demo (en otra consola: runserver 8000):
    python manage.py puente_lora --simulado --campo-demo --evento-id 1 --url http://127.0.0.1:8000/api/radio/ \
        --settings=IMV_T.settings_demo

El token es RADIO_TOKEN de config.py (o la variable IMV_RADIO_TOKEN); con --token se puede dar otro.
"""
import logging

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from radio.puente import (PRESETS, ApiServidor, CampoSimulado, ContadorAire, Puente, PuenteConCampo,
                          TransporteMeshtastic, TransporteSimulado)


class Command(BaseCommand):
    help = 'Puente entre el nodo Meshtastic del puesto de mando y la API interna de radio'

    def add_arguments(self, parser):
        g = parser.add_mutually_exclusive_group()
        g.add_argument('--puerto', help='puerto serie del nodo (p. ej. /dev/ttyACM0 o COM5); sin el, se busca solo')
        g.add_argument('--host', help='nodo por TCP (p. ej. meshtasticd en 127.0.0.1)')
        g.add_argument('--simulado', action='store_true', help='radio simulada, sin hardware')
        parser.add_argument('--url', default='http://127.0.0.1:8002/api/radio/', help='API interna de Django')
        parser.add_argument('--token', default=None, help='por defecto RADIO_TOKEN de la configuracion')
        parser.add_argument('--preset', default='MEDIUM_FAST', choices=sorted(PRESETS),
                            help='preset LoRa de los nodos, para calcular el tiempo de aire')
        parser.add_argument('--canal', type=int, default=0, help='indice del canal IMV en el nodo (0 = primario)')
        parser.add_argument('--intervalo', type=float, default=2.0, help='segundos entre lecturas de la bandeja de salida')
        # Solo con --simulado
        parser.add_argument('--perdida', type=float, default=0.0, help='simulado: probabilidad de perder un paquete')
        parser.add_argument('--retardo', type=float, nargs=2, default=(0.2, 1.5), metavar=('MIN', 'MAX'),
                            help='simulado: retardo aleatorio de cada paquete, en segundos')
        parser.add_argument('--duplicados', type=float, default=0.0, help='simulado: probabilidad de duplicar un paquete')
        parser.add_argument('--campo-demo', action='store_true', help='simulado: moviles de campo que dan altas solos')
        parser.add_argument('--evento-id', type=int, help='simulado: id del evento para --campo-demo')
        parser.add_argument('--cada', type=float, default=20.0, help='simulado: segundos entre operaciones de campo')

    def handle(self, *args, **o):
        nivel = {0: logging.WARNING, 1: logging.INFO}.get(o['verbosity'], logging.DEBUG)
        logging.basicConfig(level=nivel, format='%(asctime)s %(levelname)s %(name)s: %(message)s')
        logging.getLogger('radio.puente').setLevel(min(nivel, logging.INFO))

        token = o['token'] or getattr(settings, 'RADIO_TOKEN', '')
        if not token:
            raise CommandError('Falta el token: pon RADIO_TOKEN en config.py (o IMV_RADIO_TOKEN) o usa --token.')
        api = ApiServidor(o['url'], token)
        aire = ContadorAire(preset=o['preset'])

        if o['simulado']:
            transporte = TransporteSimulado(perdida=o['perdida'], retardo=tuple(o['retardo']),
                                            duplicados=o['duplicados'])
            if o['campo_demo']:
                if not o['evento_id']:
                    raise CommandError('--campo-demo necesita --evento-id')
                campo = CampoSimulado(transporte, o['evento_id'], intervalo=o['cada'])
                puente = PuenteConCampo(transporte, api, campo, aire=aire, intervalo_salida=o['intervalo'])
            else:
                puente = Puente(transporte, api, aire=aire, intervalo_salida=o['intervalo'])
        else:
            if o['campo_demo']:
                raise CommandError('--campo-demo solo funciona con --simulado')
            transporte = TransporteMeshtastic(puerto=o['puerto'], host=o['host'], canal=o['canal'])
            puente = Puente(transporte, api, aire=aire, intervalo_salida=o['intervalo'])

        self.stdout.write(f"Puente LoRa -> {o['url']} ({'simulado' if o['simulado'] else o['host'] or o['puerto'] or 'USB'},"
                          f" {o['preset']}). Ctrl+C para parar.")
        try:
            puente.ejecutar()
        except KeyboardInterrupt:
            puente.parar()
            puente.vaciar()
            puente.transporte.cerrar()
        self.stdout.write(f'Parado. {dict(puente.estadisticas)}')
