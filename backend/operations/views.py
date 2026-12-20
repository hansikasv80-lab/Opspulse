from datetime import timedelta
from django.db import transaction, IntegrityError
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import Device, Event, Rule, Incident
from .serializers import DeviceSerializer, EventSerializer, RuleSerializer, IncidentSerializer
from .realtime import broadcast

@api_view(['GET','POST'])
def devices(request):
    if request.method == 'GET':
        return Response(DeviceSerializer(Device.objects.all().order_by('-created_at'), many=True).data)
    serializer = DeviceSerializer(data=request.data)
    if serializer.is_valid():
        device = serializer.save()
        broadcast('device', DeviceSerializer(device).data)
        return Response(DeviceSerializer(device).data, status=201)
    return Response(serializer.errors, status=400)

@api_view(['GET','POST'])
def rules(request):
    if request.method == 'GET': return Response(RuleSerializer(Rule.objects.all().order_by('-created_at'), many=True).data)
    serializer = RuleSerializer(data=request.data)
    if serializer.is_valid():
        rule = serializer.save()
        broadcast('rule', RuleSerializer(rule).data)
        return Response(RuleSerializer(rule).data, status=201)
    return Response(serializer.errors, status=400)

def matches(rule, payload):
    value = payload.get(rule.field)
    if value is None: return False
    try: value = float(value)
    except (TypeError, ValueError): return False
    return {'gt': value > rule.threshold, 'gte': value >= rule.threshold, 'lt': value < rule.threshold, 'eq': value == rule.threshold}[rule.operator]

@api_view(['GET','POST'])
def events(request):
    if request.method == 'GET':
        qs = Event.objects.select_related('device').order_by('-received_at')[:200]
        return Response(EventSerializer(qs, many=True).data)
    data = request.data
    required = ['event_id','device_id','event_type','timestamp','payload']
    missing = [key for key in required if key not in data]
    if missing: return Response({'error': 'Missing fields: ' + ', '.join(missing)}, status=400)
    if not isinstance(data['payload'], dict): return Response({'error':'payload must be a JSON object'}, status=400)
    timestamp = parse_datetime(str(data['timestamp']))
    if not timestamp: return Response({'error':'timestamp must be ISO-8601'}, status=400)
    device = get_object_or_404(Device, device_id=data['device_id'])
    try:
        with transaction.atomic():
            event = Event.objects.create(event_id=str(data['event_id']), device=device, event_type=str(data['event_type']), device_timestamp=timestamp, payload=data['payload'])
    except IntegrityError:
        return Response({'duplicate': True, 'message':'Event already received; ignored.'}, status=200)
    device.status = 'online'
    device.last_seen = timezone.now()
    device.save(update_fields=['status','last_seen'])
    created_incidents = []
    for rule in Rule.objects.filter(enabled=True, event_type=event.event_type):
        if matches(rule, event.payload):
            active = Incident.objects.filter(device=device, rule=rule, status__in=['open','acknowledged']).first()
            if not active:
                incident = Incident.objects.create(device=device, rule=rule, event=event, title=rule.name, description=f"{rule.field} value {event.payload.get(rule.field)} matched {rule.operator} {rule.threshold}.")
                created_incidents.append(IncidentSerializer(incident).data)
    event.processed = True
    event.save(update_fields=['processed'])
    event_data = EventSerializer(event).data
    broadcast('event', event_data)
    broadcast('device', DeviceSerializer(device).data)
    for incident_data in created_incidents: broadcast('incident', incident_data)
    return Response({'event':event_data, 'incidents_created':created_incidents}, status=201)

@api_view(['GET'])
def incidents(request):
    qs = Incident.objects.select_related('device','rule','event').order_by('-created_at')
    return Response(IncidentSerializer(qs[:200], many=True).data)

@api_view(['POST'])
def incident_action(request, incident_id, action):
    incident = get_object_or_404(Incident, pk=incident_id)
    if action == 'acknowledge':
        if incident.status == 'resolved': return Response({'error':'Resolved incidents cannot be acknowledged.'}, status=400)
        incident.status = 'acknowledged'; incident.acknowledged_at = timezone.now()
    elif action == 'resolve':
        incident.status = 'resolved'; incident.resolved_at = timezone.now()
    else: return Response({'error':'Unknown action'}, status=400)
    incident.save()
    data = IncidentSerializer(incident).data
    broadcast('incident', data)
    return Response(data)

@api_view(['GET'])
def stats(request):
    return Response({
        'total_devices':Device.objects.count(),
        'online_devices':Device.objects.filter(status='online').count(),
        'offline_devices':Device.objects.filter(status='offline').count(),
        'total_events':Event.objects.count(),
        'open_incidents':Incident.objects.filter(status='open').count(),
        'acknowledged_incidents':Incident.objects.filter(status='acknowledged').count(),
    })

@api_view(['POST'])
def check_offline(request):
    seconds = int(request.data.get('timeout_seconds', 30))
    cutoff = timezone.now() - timedelta(seconds=max(seconds, 1))
    changed = Device.objects.filter(status='online', last_seen__lt=cutoff).update(status='offline')
    if changed: broadcast('device_status_check', {'changed_to_offline':changed})
    return Response({'changed_to_offline':changed, 'timeout_seconds':seconds})

@api_view(['GET'])
def health(request): return Response({'status':'ok','time':timezone.now()})
