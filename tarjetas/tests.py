from django.core.management import CommandError, call_command
from django.test import TestCase

from tarjetas.models import Historial, Tarjeta


class ComandosDemoTests(TestCase):
    def test_cargar_y_simular(self):
        call_command('cargar_demo', verbosity=0)
        call_command('simular_imv', victimas=30, verbosity=0)
        self.assertEqual(Tarjeta.objects.count(), 30)
        self.assertTrue(Historial.objects.filter(accion='ALTA').count() == 30)
        with self.assertRaises(CommandError):  # --reset sin confirmar no borra nada
            call_command('simular_imv', victimas=10, reset=True, verbosity=0)
        self.assertEqual(Tarjeta.objects.count(), 30)
        call_command('simular_imv', victimas=10, reset=True, confirmar_borrado=True, verbosity=0)
        self.assertEqual(Tarjeta.objects.count(), 10)

    def test_generar_sql_demo(self):
        import os, tempfile
        call_command('cargar_demo', verbosity=0)
        call_command('simular_imv', victimas=10, verbosity=0)
        call_command('cargar_demo', verbosity=0)
        with tempfile.TemporaryDirectory() as d:
            base, vic = os.path.join(d, 'b.sql'), os.path.join(d, 'v.sql')
            call_command('generar_sql_demo', base=base, victimas=vic, verbosity=0, stdout=open(os.devnull, 'w'))
            texto = open(base, encoding='utf-8').read() + open(vic, encoding='utf-8').read()
        self.assertIn("WHERE NOT EXISTS (SELECT 1 FROM auth_user WHERE username = 'noria')", texto)
        self.assertIn('UTC_TIMESTAMP(6) - INTERVAL', texto)
        self.assertNotIn('DELETE', texto.upper())
