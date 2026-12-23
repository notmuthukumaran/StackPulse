from django.contrib import admin
from .models import Monitor, Check, Incident
admin.site.register([Monitor,Check,Incident])
