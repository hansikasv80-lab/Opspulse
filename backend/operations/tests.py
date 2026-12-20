from django.test import TestCase
from rest_framework.test import APIClient
from .models import Device, Rule, Event, Incident

class OperationsAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.device = Device.objects.create(device_id='DEV001', name='Sensor 1', location='Bengaluru')
        self.rule = Rule.objects.create(name='High temperature', event_type='temperature', field='temperature', operator='gt', threshold=50)

    def event(self, event_id='EVT001', temperature=80):
        return {'event_id':event_id, 'device_id':'DEV001', 'event_type':'temperature', 'timestamp':'2026-12-18T10:00:00Z', 'payload':{'temperature':temperature}}

    def test_normal_event_is_saved(self):
        response = self.client.post('/api/events/', self.event(temperature=30), format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Event.objects.count(), 1)
        self.assertEqual(Incident.objects.count(), 0)

    def test_high_temperature_creates_incident(self):
        response = self.client.post('/api/events/', self.event(), format='json')
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Incident.objects.count(), 1)

    def test_duplicate_event_is_ignored(self):
        self.client.post('/api/events/', self.event(), format='json')
        response = self.client.post('/api/events/', self.event(), format='json')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['duplicate'])
        self.assertEqual(Event.objects.count(), 1)
        self.assertEqual(Incident.objects.count(), 1)

    def test_repeated_matching_events_do_not_create_active_duplicates(self):
        self.client.post('/api/events/', self.event('EVT001'), format='json')
        self.client.post('/api/events/', self.event('EVT002'), format='json')
        self.assertEqual(Incident.objects.filter(status__in=['open','acknowledged']).count(), 1)

    def test_invalid_payload_rejected(self):
        data = self.event(); data['payload'] = 'not-an-object'
        response = self.client.post('/api/events/', data, format='json')
        self.assertEqual(response.status_code, 400)
