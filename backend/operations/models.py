from django.db import models
from django.db.models import Q

class Device(models.Model):
    STATUS_CHOICES = [('online', 'Online'), ('offline', 'Offline')]
    device_id = models.CharField(max_length=80, unique=True)
    name = models.CharField(max_length=120)
    location = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='offline')
    last_seen = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.device_id

class Event(models.Model):
    event_id = models.CharField(max_length=100, unique=True)
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='events')
    event_type = models.CharField(max_length=80)
    device_timestamp = models.DateTimeField()
    received_at = models.DateTimeField(auto_now_add=True)
    payload = models.JSONField(default=dict)
    processed = models.BooleanField(default=False)
    def __str__(self): return self.event_id

class Rule(models.Model):
    name = models.CharField(max_length=120)
    event_type = models.CharField(max_length=80)
    field = models.CharField(max_length=80, default='temperature')
    operator = models.CharField(max_length=20, choices=[('gt','Greater than'),('gte','Greater or equal'),('lt','Less than'),('eq','Equal')], default='gt')
    threshold = models.FloatField(default=50)
    enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name

class Incident(models.Model):
    STATUS_CHOICES = [('open','Open'), ('acknowledged','Acknowledged'), ('resolved','Resolved')]
    device = models.ForeignKey(Device, on_delete=models.CASCADE, related_name='incidents')
    rule = models.ForeignKey(Rule, on_delete=models.SET_NULL, null=True, related_name='incidents')
    event = models.ForeignKey(Event, on_delete=models.SET_NULL, null=True, related_name='incidents')
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['device','rule'], condition=Q(status__in=['open','acknowledged']) & Q(rule__isnull=False), name='one_active_incident_per_device_rule')]
