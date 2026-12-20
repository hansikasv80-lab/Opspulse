from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

def broadcast(message_type, data):
    layer = get_channel_layer()
    async_to_sync(layer.group_send)('operations', {'type': 'operations.message', 'message': {'type': message_type, 'data': data}})
