from django.urls import path

from . import consumers

websocket_urlpatterns = [
    path('ws/eventos/<int:evento_id>/', consumers.EventoConsumer.as_asgi()),
]
