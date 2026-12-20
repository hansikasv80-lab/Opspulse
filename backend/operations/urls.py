from django.urls import path
from . import views
urlpatterns = [
    path('health/', views.health), path('stats/', views.stats),
    path('devices/', views.devices), path('devices/check-offline/', views.check_offline),
    path('rules/', views.rules), path('events/', views.events), path('incidents/', views.incidents),
    path('incidents/<int:incident_id>/<str:action>/', views.incident_action),
]
