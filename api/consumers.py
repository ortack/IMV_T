from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .realtime import grupo_evento


class EventoConsumer(AsyncJsonWebsocketConsumer):
    """ws/eventos/<evento_id>/ : recibe cada cambio de tarjeta del evento."""

    async def connect(self):
        if not self.scope.get('user') or not self.scope['user'].is_authenticated:
            await self.close(code=4401)
            return
        self.grupo = grupo_evento(self.scope['url_route']['kwargs']['evento_id'])
        await self.channel_layer.group_add(self.grupo, self.channel_name)
        await self.accept()

    async def disconnect(self, code):
        if hasattr(self, 'grupo'):
            await self.channel_layer.group_discard(self.grupo, self.channel_name)

    async def tarjeta_actualizada(self, evento):
        await self.send_json({'tipo': 'tarjeta', 'tarjeta': evento['tarjeta']})

    async def ambulancia_actualizada(self, evento):
        await self.send_json({'tipo': 'ambulancia', 'ambulancia': evento['ambulancia']})
