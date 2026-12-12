from django.db import migrations


def adelante(apps, schema_editor):
    Roll = apps.get_model('tarjetas', 'Roll')
    if not Roll.objects.filter(codigo='RESPONSABLE_NORIA').exists():
        Roll.objects.create(codigo='RESPONSABLE_NORIA', nombre='Responsable de Noria')


def atras(apps, schema_editor):
    apps.get_model('tarjetas', 'Roll').objects.filter(codigo='RESPONSABLE_NORIA').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('tarjetas', '0009_ambulancias'),
    ]

    operations = [
        migrations.RunPython(adelante, atras),
    ]
