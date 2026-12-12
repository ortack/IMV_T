"""Ajustes para probar la demo en un PC sin tocar la base de datos real.

Usa SQLite (imv_demo.sqlite3) y la capa de Channels en memoria (no hace falta Redis).
    python manage.py migrate --settings=IMV_T.settings_demo
    python manage.py cargar_demo --settings=IMV_T.settings_demo
    python manage.py runserver 0.0.0.0:8000 --settings=IMV_T.settings_demo
"""
from .settings import *  # noqa: F401,F403
from .settings import BASE_DIR

DEBUG = True
ALLOWED_HOSTS = ['*']
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / 'imv_demo.sqlite3'}}
CHANNEL_LAYERS = {'default': {'BACKEND': 'channels.layers.InMemoryChannelLayer'}}
LOGGING = {'version': 1, 'disable_existing_loggers': False,
           'handlers': {'consola': {'class': 'logging.StreamHandler'}},
           'root': {'handlers': ['consola'], 'level': 'WARNING'}}
