"""Crea datos de ejemplo para la demo: usuario, evento de simulacro, PSA, hospitales y patologias.

    python manage.py cargar_demo --settings=IMV_T.settings_demo
"""
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from tarjetas.models import Ambulancia, Destino, Evento, Patologia, PerfilUsuario, Psa, Roll, Tarjeta

# Usuarios de la demo con su funcion (misma clave que el usuario principal)
USUARIOS_FUNCION = [('triage', 'MANDO_TRIAGE'), ('asistencial', 'MANDO_ASISTENCIAL'),
                    ('registro', 'REGISTRO_FILIACION'), ('entrada_psa', 'ENTRADA_PSA'),
                    ('evacuacion', 'RESPONSABLE_EVACUACION'), ('noria', 'RESPONSABLE_NORIA'),
                    ('ccu', 'EGI_SCU')]
# Ambulancias esperando en la noria al cargar la demo
AMBULANCIAS_NORIA = [('UVI 51', 'SVA'), ('UVI 52', 'SVA'), ('VIR 53', 'SVA'), ('SVB 61', 'SVB'), ('SVB 62', 'SVB'),
                     ('SVB 63', 'SVB')]
# Hospitales con su posicion (aproximada) y camas disponibles para el IMV (cifras de ejemplo)
HOSPITALES = {
    'H. 12 de Octubre': (40.3752, -3.6985, 30, 6),
    'H. Gregorio Maranon': (40.4183, -3.6714, 30, 6),
    'H. La Paz': (40.4810, -3.6869, 25, 5),
    'H. Clinico San Carlos': (40.4405, -3.7195, 20, 4),
    'H. Ramon y Cajal': (40.4885, -3.6940, 20, 4),
}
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
        self._funcion(User.objects.get(username=o['usuario']), 'JEFE_DISPOSITIVO')
        for nombre, codigo in USUARIOS_FUNCION:
            if not User.objects.filter(username=nombre).exists():
                User.objects.create_user(nombre, password=o['clave'])
                self.stdout.write(f"Usuario {nombre} / {o['clave']} ({codigo})")
            self._funcion(User.objects.get(username=nombre), codigo)
        evento, creado = Evento.objects.get_or_create(
            codigo='SIM-ATO',
            defaults=dict(nombre='Simulacro Atocha', lugar='Estacion de Atocha, Madrid', latitud=40.4065,
                          longitud=-3.6895, nivel=1, fecha=timezone.now().date(), hora_declaracion=timezone.now(),
                          descripcion='Descarrilamiento de tren de cercanias. Simulacro.'))
        if creado:
            Psa.objects.create(nombre='PSA 1', lugar='Glorieta de Carlos V', latitud=40.4072, longitud=-3.6908,
                               codigo='PSA1', evento=evento, camas=20)
        Psa.objects.filter(evento=evento, camas__isnull=True).update(camas=20)
        for h, (lat, lon, camas, uvi) in HOSPITALES.items():
            d, _ = Destino.objects.get_or_create(lugar=h)
            if d.latitud is None:  # no pisa lo que se haya cambiado en la administracion
                d.latitud, d.longitud, d.camas, d.camas_uvi = lat, lon, camas, uvi
                d.save()
        for p in PATOLOGIAS:
            Patologia.objects.get_or_create(tipo=p)
        if not Evento.objects.filter(activo=True).exists():
            evento.activo = True
            evento.save()
        # El Mando Medico del Area Asistencial trabaja en el PSA del evento activo
        psa = Psa.objects.filter(evento=Evento.activo_actual(), activo=True).first()
        perfil = PerfilUsuario.objects.filter(usuario__username='asistencial', psa__isnull=True).first()
        if psa and perfil:
            perfil.psa = psa
            perfil.save()
        self._ambulancias(Evento.activo_actual())
        self.stdout.write(self.style.SUCCESS('Datos de demo listos'))

    def _funcion(self, usuario, codigo):
        """Asigna la funcion al usuario si aun no tiene ninguna."""
        roll = Roll.objects.filter(codigo=codigo).first()
        perfil, _ = PerfilUsuario.objects.get_or_create(usuario=usuario)
        if roll and perfil.roll_id is None:
            perfil.roll = roll
            perfil.save()

    def _ambulancias(self, evento):
        """Ambulancias en la noria (solo la primera vez) y, para las victimas con evacuacion asignada que aun no han
        salido y no tienen ambulancia, la suya (asignada o ya hacia el PSA), para que todo sea coherente. Si ninguna
        victima esta esperando al CCU o a evacuacion, prepara una de cada (y el aviso de plazas libres)."""
        if not evento:
            return
        ahora = timezone.now()
        if not Ambulancia.objects.filter(evento=evento).exists():
            for indicativo, tipo in AMBULANCIAS_NORIA:
                Ambulancia.objects.create(evento=evento, indicativo=indicativo, tipo_recurso=tipo,
                                          plazas=Ambulancia.PLAZAS_POR_TIPO.get(tipo, 1))
        pendientes = Tarjeta.objects.filter(evento=evento, estado_traslado='PENDIENTE_EVACUACION', ambulancia__isnull=True,
                                            traslada_a__isnull=False).exclude(traslada_por='')
        for i, t in enumerate(pendientes):
            tipo = t.tipo_recurso or 'SVB'
            t.ambulancia, _ = Ambulancia.objects.get_or_create(
                evento=evento, indicativo=t.traslada_por,
                defaults={'tipo_recurso': tipo, 'plazas': Ambulancia.PLAZAS_POR_TIPO.get(tipo, 1), 'hora_asignada': ahora,
                          'estado': 'HACIA_PSA' if i % 2 else 'ASIGNADA', 'hora_hacia_psa': ahora if i % 2 else None})
            t.fase_evacuacion = 'AMBULANCIA_EN_CAMINO' if t.ambulancia.estado == 'HACIA_PSA' else 'AMBULANCIA_ASIGNADA'
            t.save(update_fields=['ambulancia', 'fase_evacuacion'])
        esperando = Tarjeta.objects.filter(evento=evento, fase_evacuacion__in=('SOLICITADO', 'HOSPITAL_ASIGNADO'))
        sin_fase = list(Tarjeta.objects.filter(evento=evento, estado_traslado='PENDIENTE_EVACUACION', fase_evacuacion='',
                                               ambulancia__isnull=True).order_by('id'))
        if sin_fase and not esperando.exists():
            t = sin_fase.pop(0)
            t.fase_evacuacion = 'SOLICITADO'
            t.tipo_recurso = 'SVA' if t.triaje in ('ROJO', 'AZUL') else 'SVB'
            t.save(update_fields=['fase_evacuacion', 'tipo_recurso'])
            svb = next((a for a in Ambulancia.objects.filter(evento=evento, tipo_recurso='SVB', estado='ASIGNADA')
                        if a.a_bordo().count() < a.plazas and a.a_bordo().exists()), None)
            otros = sin_fase[:1] + list(Tarjeta.objects.filter(evento=evento, estado_traslado='EN_PSA',
                                                               triaje='AMARILLO').order_by('id')[:1])
            for t in otros if svb else []:
                t.estado_traslado, t.fase_evacuacion, t.tipo_recurso = 'PENDIENTE_EVACUACION', 'HOSPITAL_ASIGNADO', 'SVB'
                t.traslada_a = svb.a_bordo().first().traslada_a
                t.save(update_fields=['estado_traslado', 'fase_evacuacion', 'tipo_recurso', 'traslada_a'])
        self.stdout.write(f'Ambulancias: {Ambulancia.objects.filter(evento=evento).count()}')
