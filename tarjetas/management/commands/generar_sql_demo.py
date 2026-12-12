"""Genera los scripts SQL de la demo (deploy/demo_mysql.sql y deploy/demo_victimas_mysql.sql) a partir de una
base de datos de trabajo ya rellenada con cargar_demo y simular_imv.

Los scripts no usan ids fijos: cada clave ajena se busca por su codigo o nombre, y cada fila solo se inserta si
no existe ya (INSERT ... SELECT ... WHERE NOT EXISTS), asi se pueden ejecutar varias veces y no borran ni cambian
datos que ya existan. Las horas son relativas al momento en que se ejecuta el script.

    python manage.py generar_sql_demo --dialecto mysql --settings=<ajustes de una base de trabajo>
"""
import json
from datetime import date, datetime

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import models
from django.utils import timezone

from tarjetas.models import Ambulancia, Destino, Evento, Historial, Patologia, PerfilUsuario, Psa, Roll, Tarjeta

# Campos que identifican cada fila sin usar su id
CLAVES = {
    Evento: ['codigo'], Psa: ['evento', 'codigo'], Destino: ['lugar'], Patologia: ['tipo'], Roll: ['codigo'],
    User: ['username'], PerfilUsuario: ['usuario'], Ambulancia: ['evento', 'indicativo'],
    Tarjeta: ['evento', 'num_t'], Historial: ['tarjeta', 'accion', 'observaciones', 'latitud', 'longitud'],
}


class Command(BaseCommand):
    help = 'Genera los scripts SQL de datos de demo (MySQL/MariaDB o SQLite para probarlos)'

    def add_arguments(self, parser):
        parser.add_argument('--dialecto', choices=['mysql', 'sqlite'], default='mysql')
        parser.add_argument('--base', default='deploy/demo_mysql.sql')
        parser.add_argument('--victimas', default='deploy/demo_victimas_mysql.sql')
        parser.add_argument('--evento', default='SIM-ATO')

    def handle(self, *args, **o):
        self.d = o['dialecto']
        self.ahora = timezone.now()
        evento = Evento.objects.get(codigo=o['evento'])
        usuarios = list(User.objects.order_by('id'))
        en_noria = [a for a in Ambulancia.objects.filter(evento=evento).order_by('id') if not a.pacientes.exists()]
        base = ([evento] + list(Psa.objects.filter(evento=evento)) + list(Destino.objects.order_by('id'))
                + list(Patologia.objects.order_by('id')) + usuarios
                + list(PerfilUsuario.objects.filter(usuario__in=usuarios).order_by('id')) + en_noria)
        victimas = ([a for a in Ambulancia.objects.filter(evento=evento).order_by('id') if a not in en_noria]
                    + list(Tarjeta.objects.filter(evento=evento).order_by('id'))
                    + list(Historial.objects.filter(tarjeta__evento=evento).order_by('id')))
        self._comprobar_claves(victimas)
        cab = ('-- Datos de demo del IMV (evento %s). Generado con: python manage.py generar_sql_demo\n'
               '-- Ejecutar DESPUES de "python manage.py migrate". Idempotente: no borra ni cambia filas existentes.\n'
               % evento.codigo)
        self._escribir(o['base'], cab + '-- Base: evento, PSA, hospitales, patologias, usuarios (clave demo1234), '
                       'funciones y ambulancias en la noria.\n', base, destinos=True)
        self._escribir(o['victimas'], cab + '-- Victimas de ejemplo con su historial y las ambulancias que las llevan.'
                       ' Ejecutar despues de demo_mysql.sql.\n', victimas)

    def _comprobar_claves(self, objetos):
        vistos = set()
        for obj in objetos:
            k = (type(obj),) + tuple(self._valor(obj, obj._meta.get_field(c)) for c in CLAVES[type(obj)])
            if k in vistos:
                raise CommandError(f'Clave repetida en {type(obj).__name__}: {k}')
            vistos.add(k)

    def _escribir(self, ruta, cabecera, objetos, destinos=False):
        lineas = [cabecera]
        if self.d == 'mysql':
            lineas += ['SET NAMES utf8mb4;', 'START TRANSACTION;']
        else:
            lineas.append('BEGIN;')
        for obj in objetos:
            lineas.append(self._insert(obj))
            if destinos and isinstance(obj, Destino) and obj.latitud is not None:
                # un hospital que ya existia sin GPS ni camas recibe los de la demo (no pisa los que ya tenga)
                lineas.append(f"UPDATE tarjetas_destino SET latitud = {obj.latitud}, longitud = {obj.longitud}, "
                              f"camas = {obj.camas}, camas_uvi = {obj.camas_uvi} WHERE lugar = {self._texto(obj.lugar)} "
                              'AND latitud IS NULL;')
        lineas.append('COMMIT;\n')
        with open(ruta, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lineas))
        self.stdout.write(f'{ruta}: {len(objetos)} filas')

    def _insert(self, obj):
        campos = [f for f in obj._meta.concrete_fields if not f.primary_key]
        if isinstance(obj, User):
            campos = [f for f in campos if f.name != 'last_login']
        columnas = ', '.join(f.column for f in campos)
        valores = ', '.join(self._valor(obj, f) for f in campos)
        cond = ' AND '.join(self._igual(obj, obj._meta.get_field(c)) for c in CLAVES[type(obj)])
        tabla = obj._meta.db_table
        return (f'INSERT INTO {tabla} ({columnas}) SELECT {valores} FROM (SELECT 1 AS uno) AS fila '
                f'WHERE NOT EXISTS (SELECT 1 FROM {tabla} WHERE {cond});')

    def _igual(self, obj, f):
        v = self._valor(obj, f)
        return f'{f.column} IS NULL' if v == 'NULL' else f'{f.column} = {v}'

    def _ref(self, rel):
        """Subconsulta que encuentra el id de una fila relacionada por su clave natural."""
        cond = ' AND '.join(self._igual(rel, rel._meta.get_field(c)) for c in CLAVES[type(rel)])
        return f'(SELECT id FROM {rel._meta.db_table} WHERE {cond})'

    def _valor(self, obj, f):
        if isinstance(f, models.ForeignKey):
            rel = getattr(obj, f.name)
            return 'NULL' if rel is None else self._ref(rel)
        v = getattr(obj, f.attname)
        if v is None:
            return 'NULL'
        if isinstance(f, models.JSONField):
            return self._texto(json.dumps(v, ensure_ascii=False, sort_keys=True))
        if isinstance(v, bool):
            return '1' if v else '0'
        if isinstance(v, (int, float)):
            return repr(v)
        if isinstance(v, datetime):
            s = max(int((self.ahora - v).total_seconds()), 0)
            if self.d == 'mysql':
                return f'UTC_TIMESTAMP(6) - INTERVAL {s} SECOND'
            return f"strftime('%Y-%m-%d %H:%M:%f', 'now', '-{s} seconds')"
        if isinstance(v, date):
            return 'CURRENT_DATE'
        return self._texto(str(v))

    def _texto(self, s):
        if '\\' in s:
            raise CommandError(f'Texto con barra invertida, no portable entre MySQL y SQLite: {s!r}')
        return "'" + s.replace("'", "''") + "'"
