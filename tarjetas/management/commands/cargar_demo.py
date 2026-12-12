"""Crea datos de ejemplo para la demo: usuario, evento de simulacro, PSA, hospitales y patologias.

    python manage.py cargar_demo --settings=IMV_T.settings_demo
"""
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from tarjetas.models import Destino, Evento, Patologia, Psa

HOSPITALES = ['H. 12 de Octubre', 'H. Gregorio Maranon', 'H. La Paz', 'H. Clinico San Carlos', 'H. Ramon y Cajal']
PATOLOGIAS = ['Politraumatismo', 'TCE', 'Trauma toracico', 'Trauma abdominal', 'Quemado', 'Fractura de miembro',
              'Crisis de ansiedad', 'Inhalacion de humo']


class Command(BaseCommand):
    help = 'Carga datos de ejemplo para la demo del IMV'

    def add_arguments(self, parser):
        parser.add_argument('--usuario', default='demo')
        parser.add_argument('--clave', default='demo1234')

    def handle(self, *args, **o):
        if not User.objects.filter(username=o['usuario']).exists():
            User.objects.create_superuser(o['usuario'], password=o['clave'])
            self.stdout.write(f"Usuario {o['usuario']} / {o['clave']}")
        evento, creado = Evento.objects.get_or_create(
            codigo='SIM-ATO',
            defaults=dict(nombre='Simulacro Atocha', lugar='Estacion de Atocha, Madrid', latitud=40.4065,
                          longitud=-3.6895, nivel=1, fecha=timezone.now().date(), hora_declaracion=timezone.now(),
                          descripcion='Descarrilamiento de tren de cercanias. Simulacro.'))
        if creado:
            Psa.objects.create(nombre='PSA 1', lugar='Glorieta de Carlos V', latitud=40.4072, longitud=-3.6908,
                               codigo='PSA1', evento=evento)
        for h in HOSPITALES:
            Destino.objects.get_or_create(lugar=h)
        for p in PATOLOGIAS:
            Patologia.objects.get_or_create(tipo=p)
        self.stdout.write(self.style.SUCCESS('Datos de demo listos'))
