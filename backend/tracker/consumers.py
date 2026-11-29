import json
from urllib.parse import parse_qs
from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from .models import UserToken

@database_sync_to_async
def get_user_from_token(token_key):
    try:
        return UserToken.objects.select_related("user").get(key=token_key).user
    except UserToken.DoesNotExist:
        return None

class PulseConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        query_string = self.scope.get("query_string", b"").decode()
        params = parse_qs(query_string)
        token_key = params.get("token", [None])[0]  # <-- Add [0] here!

        user = await get_user_from_token(token_key) if token_key else None
        if user is None:
            await self.close(code=4001)
            return

        self.group_name = f"user_{user.id}"
        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()


    async def disconnect(self, close_code):
        if hasattr(self, "group_name"):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def entry_changed(self, event):
        await self.send(text_data=json.dumps({
            "event": event["action"],
            "entry_id": event.get("entry_id"),
        }))
