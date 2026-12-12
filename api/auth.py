from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth.models import AnonymousUser


@database_sync_to_async
def _usuario_por_token(clave):
    from rest_framework.authtoken.models import Token
    try:
        return Token.objects.select_related('user').get(key=clave).user
    except Token.DoesNotExist:
        return AnonymousUser()


class TokenAuthMiddleware(BaseMiddleware):
    """Permite autenticar el WebSocket con ?token=<token DRF> (los navegadores no envian cabeceras)."""

    async def __call__(self, scope, receive, send):
        token = parse_qs(scope.get('query_string', b'').decode()).get('token')
        if token:
            scope['user'] = await _usuario_por_token(token[0])
        return await super().__call__(scope, receive, send)
