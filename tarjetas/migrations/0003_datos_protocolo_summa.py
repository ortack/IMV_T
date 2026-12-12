from django.db import migrations

# Roles de las tarjetas de funcion del procedimiento IMV del SUMMA 112
ROLES = [
    ('JEFE_DISPOSITIVO', 'Jefe del Dispositivo Sanitario'),
    ('MANDO_TRIAGE', 'Mando de Triage'),
    ('RESPONSABLE_RECURSOS', 'Responsable de Recursos'),
    ('MANDO_ASISTENCIAL', 'Mando Medico del Area Asistencial'),
    ('REGISTRO_FILIACION', 'Registro y Filiacion'),
    ('RESPONSABLE_EVACUACION', 'Responsable de Evacuacion'),
    ('EGI_SCU', 'Equipo Gestor del Incidente (SCU)'),
]

# Estados antiguos -> recorrido del protocolo
ESTADOS = {
    'SOLICITADO': 'PENDIENTE_EVACUACION',
    'GESTIONADO': 'PENDIENTE_EVACUACION',
    'SALIDA_PSA': 'EVACUADO',
    'SALIDO_PSA': 'EVACUADO',
    'REALIZADO': 'EN_HOSPITAL',
    'ALTA LUGAR': 'ALTA_IN_SITU',
}


def adelante(apps, schema_editor):
    Tarjeta = apps.get_model('tarjetas', 'Tarjeta')
    Roll = apps.get_model('tarjetas', 'Roll')

    Tarjeta.objects.filter(triaje='MORADO').update(triaje='AZUL')
    Tarjeta.objects.filter(triaje_ini='MORADO').update(triaje_ini='AZUL')

    for viejo, nuevo in ESTADOS.items():
        Tarjeta.objects.filter(estado_traslado=viejo).update(estado_traslado=nuevo)
    pendientes = Tarjeta.objects.filter(estado_traslado__in=['PENDIENTE', ''])
    pendientes.filter(psa_in__isnull=False).update(estado_traslado='EN_PSA')
    pendientes.filter(psa_in__isnull=True).update(estado_traslado='TRIADO')

    for codigo, nombre in ROLES:
        if not Roll.objects.filter(codigo=codigo).exists():
            Roll.objects.create(codigo=codigo, nombre=nombre)


def atras(apps, schema_editor):
    Tarjeta = apps.get_model('tarjetas', 'Tarjeta')
    Tarjeta.objects.filter(triaje='AZUL').update(triaje='MORADO')
    Tarjeta.objects.filter(triaje_ini='AZUL').update(triaje_ini='MORADO')


class Migration(migrations.Migration):

    dependencies = [
        ('tarjetas', '0002_protocolo_summa'),
    ]

    operations = [
        migrations.RunPython(adelante, atras),
    ]
