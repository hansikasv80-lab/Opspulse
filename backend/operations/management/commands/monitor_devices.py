import time
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from operations.models import Device
from operations.realtime import broadcast
from operations.serializers import DeviceSerializer

class Command(BaseCommand):
    help = 'Mark devices offline when their last event is older than the timeout.'
    def add_arguments(self, parser): parser.add_argument('--timeout', type=int, default=10); parser.add_argument('--interval', type=int, default=5)
    def handle(self, *args, **opts):
        self.stdout.write('Device monitor started. Press Ctrl+C to stop.')
        while True:
            cutoff = timezone.now() - timedelta(seconds=opts['timeout'])
            qs = Device.objects.filter(status='online').filter(last_seen__lt=cutoff)
            for device in qs:
                device.status = 'offline'; device.save(update_fields=['status'])
                broadcast('device', DeviceSerializer(device).data)
                self.stdout.write(f'{device.device_id} marked offline')
            time.sleep(max(opts['interval'], 1))
