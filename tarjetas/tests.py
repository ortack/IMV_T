from django.core.management import call_command
from django.test import TestCase

from tarjetas.models import Historial, Tarjeta


class ComandosDemoTests(TestCase):
    def test_cargar_y_simular(self):
        call_command('cargar_demo', verbosity=0)
        call_command('simular_imv', victimas=30, verbosity=0)
        self.assertEqual(Tarjeta.objects.count(), 30)
        self.assertTrue(Historial.objects.filter(accion='ALTA').count() == 30)
        call_command('simular_imv', victimas=10, reset=True, verbosity=0)
        self.assertEqual(Tarjeta.objects.count(), 10)
