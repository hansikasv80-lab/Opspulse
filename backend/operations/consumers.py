import json
from channels.generic.websocket import AsyncWebsocketConsumer
class OperationsConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        await self.channel_layer.group_add('operations', self.channel_name)
        await self.accept()
    async def disconnect(self, close_code):
        await self.channel_layer.group_discard('operations', self.channel_name)
    async def operations_message(self, event):
        await self.send(text_data=json.dumps(event['message']))
