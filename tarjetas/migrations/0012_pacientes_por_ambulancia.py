# Una ambulancia puede llevar varios pacientes por viaje: la tarjeta guarda su ambulancia.

from django.db import migrations, models
import django.db.models.deletion


def copiar(apps, schema_editor):
    """Pasa la relacion Ambulancia.tarjeta a Tarjeta.ambulancia y pone plazas segun el tipo."""
    Ambulancia = apps.get_model('tarjetas', 'Ambulancia')
    Tarjeta = apps.get_model('tarjetas', 'Tarjeta')
    for a in Ambulancia.objects.all():
        if a.tarjeta_id:
            Tarjeta.objects.filter(id=a.tarjeta_id).update(ambulancia=a)
        a.plazas = 2 if a.tipo_recurso == 'SVB' else 1
        a.viajes = 1 if a.estado == 'TRASLADANDO' else 0
        a.save(update_fields=['plazas', 'viajes'])


def deshacer(apps, schema_editor):
    Ambulancia = apps.get_model('tarjetas', 'Ambulancia')
    Tarjeta = apps.get_model('tarjetas', 'Tarjeta')
    for t in Tarjeta.objects.filter(ambulancia__isnull=False, estado_traslado='PENDIENTE_EVACUACION'):
        Ambulancia.objects.filter(id=t.ambulancia_id).update(tarjeta=t)


class Migration(migrations.Migration):

    dependencies = [
        ('tarjetas', '0011_fase_evacuacion'),
    ]

    operations = [
        migrations.AddField(
            model_name='ambulancia',
            name='plazas',
            field=models.PositiveSmallIntegerField(default=1),
        ),
        migrations.AddField(
            model_name='ambulancia',
            name='viajes',
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='tarjeta',
            name='ambulancia',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='pacientes', to='tarjetas.ambulancia'),
        ),
        migrations.RunPython(copiar, deshacer),
        migrations.RemoveField(
            model_name='ambulancia',
            name='tarjeta',
        ),
    ]
