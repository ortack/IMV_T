from django.db import migrations


def adelante(apps, schema_editor):
    Roll = apps.get_model('tarjetas', 'Roll')
    if not Roll.objects.filter(codigo='ENTRADA_PSA').exists():
        Roll.objects.create(codigo='ENTRADA_PSA', nombre='Entrada al PSA')


def atras(apps, schema_editor):
    apps.get_model('tarjetas', 'Roll').objects.filter(codigo='ENTRADA_PSA').delete()


class Migration(migrations.Migration):
    """Funcion para quien registra la llegada al PSA de las victimas con el 1er triage hecho."""

    dependencies = [
        ('tarjetas', '0005_acciones_evacuacion'),
    ]

    operations = [
        migrations.RunPython(adelante, atras),
    ]
