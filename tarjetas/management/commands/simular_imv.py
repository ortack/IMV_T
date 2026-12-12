"""Rellena el evento de demo con victimas en distintos puntos del recorrido.

    python manage.py simular_imv --settings=IMV_T.settings_demo            # 40 victimas
    python manage.py simular_imv --victimas 80 --reset --confirmar-borrado --settings=IMV_T.settings_demo
"""
import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from tarjetas.models import Destino, Evento, Historial, Patologia, Roll, Tarjeta, mover_victima

# Reparto habitual tras un 1er triage START (aprox.)
REPARTO = [('VERDE', 1, 50), ('AMARILLO', 7, 25), ('ROJO', None, 15), ('AZUL', 3, 3), ('NEGRO', 2, 7)]
NOMBRES = ['Lucia', 'Hugo', 'Martina', 'Mateo', 'Sofia', 'Leo', 'Julia', 'Daniel', 'Paula', 'Alvaro', 'Carmen',
           'Pablo', 'Elena', 'Javier', 'Marta', 'Diego', 'Laura', 'Adrian', 'Sara', 'Manuel']
APELLIDOS = ['Garcia', 'Rodriguez', 'Gonzalez', 'Fernandez', 'Lopez', 'Martinez', 'Sanchez', 'Perez', 'Gomez',
             'Martin', 'Jimenez', 'Ruiz', 'Hernandez', 'Diaz', 'Moreno', 'Alvarez']


class Command(BaseCommand):
    help = 'Crea victimas de ejemplo en el evento de demo'

    def add_arguments(self, parser):
        parser.add_argument('--evento', default='SIM-ATO', help='codigo del evento')
        parser.add_argument('--victimas', type=int, default=40)
        parser.add_argument('--reset', action='store_true',
                            help='borra antes las tarjetas del evento (exige --confirmar-borrado)')
        parser.add_argument('--confirmar-borrado', action='store_true',
                            help='confirma que --reset borre las tarjetas y su historial del evento')
        parser.add_argument('--semilla', type=int, default=112)

    @transaction.atomic
    def handle(self, *args, **o):
        evento = Evento.objects.filter(codigo=o['evento']).first()
        if not evento:
            raise CommandError('No existe el evento. Ejecuta antes cargar_demo.')
        psa = evento.psa_set.filter(activo=True).first()
        hospitales = list(Destino.objects.filter(activo=True))
        patologias = list(Patologia.objects.all())
        usuario = User.objects.order_by('id').first()
        roles = {r.codigo: r for r in Roll.objects.exclude(codigo='')}
        rnd = random.Random(o['semilla'])

        if o['reset'] and not o['confirmar_borrado']:
            raise CommandError(f"--reset borra todas las tarjetas del evento {o['evento']} y su historial. "
                               'Si es lo que quieres, anade --confirmar-borrado. Nunca en un evento real.')
        if o['reset']:
            Historial.objects.filter(tarjeta__evento=evento).delete()
            Tarjeta.objects.filter(evento=evento).delete()

        def hist(t, accion, hora, rol, datos=None):
            h = Historial.objects.create(tarjeta=t, accion=accion, datos=datos or {}, usuario=usuario,
                                         roll=roles.get(rol))
            Historial.objects.filter(id=h.id).update(hora=hora)

        ahora = timezone.now()
        inicio = ahora - timedelta(minutes=70)
        base = Tarjeta.objects.filter(evento=evento).count()
        colores = [c for c, _, peso in REPARTO for _ in range(peso)]
        for i in range(o['victimas']):
            color = rnd.choice(colores)
            paso = dict((c, p) for c, p, _ in REPARTO)[color] or rnd.choice([4, 5, 6])
            hora_ini = inicio + timedelta(minutes=rnd.uniform(0, 40))
            edad = rnd.choice([rnd.randint(1, 13), rnd.randint(18, 64), rnd.randint(18, 64), rnd.randint(65, 90)])
            t = Tarjeta.objects.create(
                evento=evento, num_t=f'TASSICA-2-{1000 + base + i:04d}', triaje_ini=color, triaje=color,
                paso_start=paso, sexo=rnd.choice(['HOMBRE', 'MUJER']), edad=edad,
                grupo_edad='NINO' if edad < 14 else 'ANCIANO' if edad >= 65 else 'ADULTO',
                actuaciones=['CONTROL_HEMORRAGIAS'] if color == 'ROJO' and rnd.random() < .5 else [],
                latitud=evento.latitud + rnd.uniform(-.0009, .0009), longitud=evento.longitud + rnd.uniform(-.0013, .0013),
                estado_traslado='EXITUS' if color == 'NEGRO' else 'TRIADO',
            )
            Tarjeta.objects.filter(id=t.id).update(hora_ini=hora_ini)
            hist(t, 'ALTA', hora_ini, 'MANDO_TRIAGE')
            if color == 'NEGRO' or not psa:
                continue

            # Cuanto mas grave, mas probable que ya haya avanzado en el recorrido
            avance = rnd.random() + {'ROJO': .45, 'AMARILLO': .25, 'AZUL': .1, 'VERDE': -.1}[color]
            if avance < .45:
                continue
            t.psa, t.pos_psa = psa, f'{"ABC"[i % 3]}{i % 6 + 1}'
            t.psa_in = hora_ini + timedelta(minutes=rnd.uniform(5, 15))
            t.filiacion = f'{rnd.choice(NOMBRES)} {rnd.choice(APELLIDOS)} {rnd.choice(APELLIDOS)}'
            t.estado_traslado = 'EN_PSA'
            mover_victima(t, psa)
            hist(t, 'PSA_IN', t.psa_in, 'REGISTRO_FILIACION')
            if color == 'VERDE':
                if avance > .7:
                    t.estado_traslado, t.hora_fin = 'ALTA_IN_SITU', t.psa_in + timedelta(minutes=10)
                    hist(t, 'ALTA_IN_SITU', t.hora_fin, 'MANDO_ASISTENCIAL')
                t.save()
                continue
            t.prioridad_tratamiento = {'ROJO': 'P1', 'AMARILLO': 'P2', 'AZUL': 'P3'}[color]
            t.prioridad_evacuacion = {'ROJO': 'T1', 'AMARILLO': 'T2', 'AZUL': 'EXPECTANTE'}[color]
            t.patologia = rnd.choice(patologias) if patologias else None
            t.fr, t.fc, t.spo2 = rnd.randint(14, 34), rnd.randint(60, 130), rnd.randint(85, 99)
            t.gcs_o, t.gcs_v, t.gcs_m = rnd.randint(2, 4), rnd.randint(2, 5), rnd.randint(4, 6)
            hist(t, 'SEGUNDO_TRIAJE', t.psa_in + timedelta(minutes=4), 'MANDO_ASISTENCIAL')
            if color != 'AZUL':
                t.estado_traslado = 'PENDIENTE_EVACUACION'
            if avance > .6 and color != 'AZUL' and hospitales:
                # Evacuacion asignada (hospital y equipo); la salida la confirma el Resp. de Evacuacion
                t.traslada_a = rnd.choice(hospitales)
                t.fase_evacuacion = 'AMBULANCIA_ASIGNADA'
                t.tipo_recurso = 'SVA' if color == 'ROJO' else rnd.choice(['SVA', 'SVB'])
                t.traslada_por = f'{"UVI" if t.tipo_recurso == "SVA" else "SVB"} {rnd.randint(1, 40):02d}'
                hist(t, 'ASIGNAR_EVACUACION', t.psa_in + timedelta(minutes=8), 'MANDO_ASISTENCIAL')
            if avance > .8 and t.traslada_a:
                t.psa_out = t.psa_in + timedelta(minutes=rnd.uniform(10, 25))
                t.estado_traslado, t.fase_evacuacion = 'EVACUADO', ''
                mover_victima(t, t.traslada_a)
                hist(t, 'PSA_OUT', t.psa_out, 'RESPONSABLE_EVACUACION')
                if t.psa_out + timedelta(minutes=15) < ahora and rnd.random() < .6:
                    t.dest_in = t.hora_fin = t.psa_out + timedelta(minutes=15)
                    t.estado_traslado = 'EN_HOSPITAL'
                    hist(t, 'LLEGADA_HOSPITAL', t.dest_in, 'EGI_SCU')
            t.save()

        resumen = ', '.join(f'{c}: {Tarjeta.objects.filter(evento=evento, triaje=c).count()}' for c, _, _ in REPARTO)
        self.stdout.write(self.style.SUCCESS(f'{o["victimas"]} victimas creadas en {evento.nombre} ({resumen})'))
