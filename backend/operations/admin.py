from django.contrib import admin
from .models import Device, Event, Rule, Incident
admin.site.register(Device)
admin.site.register(Event)
admin.site.register(Rule)
admin.site.register(Incident)
