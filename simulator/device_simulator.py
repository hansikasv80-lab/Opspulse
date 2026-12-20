"""Simulates IoT devices, temporary disconnections, local buffering and replay."""
import argparse
import random
import time
import uuid
from collections import deque
from datetime import datetime, timezone
import requests

API_URL = 'http://127.0.0.1:8000/api'

class SimulatedDevice:
    def __init__(self, device_id, name, location):
        self.device_id = device_id
        self.name = name
        self.location = location
        self.buffer = deque()
        self.connected = True
        self.counter = 0
        self.disconnect_until = 0

    def register(self):
        response = requests.post(f'{API_URL}/devices/', json={
            'device_id': self.device_id, 'name': self.name, 'location': self.location
        }, timeout=5)
        if response.status_code not in (200, 201) and response.status_code != 400:
            response.raise_for_status()

    def create_event(self):
        self.counter += 1
        # Mostly normal readings, with occasional abnormal temperature spikes.
        temperature = random.randint(20, 39) if random.random() > 0.18 else random.randint(65, 95)
        return {
            'event_id': f'{self.device_id}-{uuid.uuid4().hex[:12]}',
            'device_id': self.device_id,
            'event_type': 'temperature',
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'payload': {'temperature': temperature, 'sequence': self.counter}
        }

    def send(self, event):
        try:
            response = requests.post(f'{API_URL}/events/', json=event, timeout=3)
            response.raise_for_status()
            print(f"sent {event['event_id']} temperature={event['payload']['temperature']}")
            return True
        except requests.RequestException as exc:
            print(f"send failed; buffering {event['event_id']}: {exc}")
            return False

    def tick(self):
        now = time.time()
        if now >= self.disconnect_until and not self.connected:
            self.connected = True
            print(f'{self.device_id} reconnected; replaying {len(self.buffer)} buffered events')
            while self.buffer:
                if not self.send(self.buffer[0]):
                    self.connected = False
                    break
                self.buffer.popleft()
        if self.connected and random.random() < 0.035:
            self.connected = False
            self.disconnect_until = now + random.randint(12, 20)
            print(f'{self.device_id} temporarily disconnected')
        event = self.create_event()
        if self.connected:
            if not self.send(event):
                self.connected = False
                self.buffer.append(event)
        else:
            self.buffer.append(event)
            print(f'{self.device_id} offline; buffered event (queue={len(self.buffer)})')

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--devices', type=int, default=3)
    parser.add_argument('--interval', type=float, default=3)
    args = parser.parse_args()
    devices = [SimulatedDevice(f'DEV{i:03}', f'Temperature Sensor {i}', f'Location {i}') for i in range(1, args.devices + 1)]
    for device in devices:
        try:
            device.register()
            print(f'registered {device.device_id}')
        except requests.RequestException as exc:
            print(f'Cannot register {device.device_id}: {exc}')
            return
    print('Simulator running. Press Ctrl+C to stop.')
    try:
        while True:
            for device in devices: device.tick()
            time.sleep(max(args.interval, 0.5))
    except KeyboardInterrupt:
        print('\nSimulator stopped.')

if __name__ == '__main__': main()
