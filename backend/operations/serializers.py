from rest_framework import serializers
from .models import Device, Event, Rule, Incident

class DeviceSerializer(serializers.ModelSerializer):
    class Meta: model = Device; fields = '__all__'
class EventSerializer(serializers.ModelSerializer):
    device_id = serializers.CharField(source='device.device_id', read_only=True)
    class Meta: model = Event; fields = ['id','event_id','device_id','event_type','device_timestamp','received_at','payload','processed']
class RuleSerializer(serializers.ModelSerializer):
    class Meta: model = Rule; fields = '__all__'
class IncidentSerializer(serializers.ModelSerializer):
    device_id = serializers.CharField(source='device.device_id', read_only=True)
    rule_name = serializers.CharField(source='rule.name', read_only=True, allow_null=True)
    event_payload = serializers.JSONField(source='event.payload', read_only=True, allow_null=True)
    class Meta: model = Incident; fields = ['id','device_id','rule','rule_name','event','event_payload','title','description','status','created_at','acknowledged_at','resolved_at']
