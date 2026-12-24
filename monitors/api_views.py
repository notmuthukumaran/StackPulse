from urllib.parse import urlsplit
from rest_framework import serializers, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from .models import Monitor, Check, Application, Incident, Notification

class MonitorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Monitor
        fields = ('id','name','url','interval','expected_status','active','last_checked')
        read_only_fields = ('id','last_checked')

    def validate_url(self, value):
        try:
            u = urlsplit(value)
            if (u.scheme not in ('http','https') or not u.hostname or u.username or u.password or u.fragment or u.port not in (None, 443 if u.scheme == 'https' else 80)):
                raise ValueError()
        except ValueError:
            raise serializers.ValidationError('Use HTTP(S), standard ports, no credentials or fragments.')
        return value

class CheckSerializer(serializers.ModelSerializer):
    class Meta:
        model = Check
        fields = ('id','monitor','checked_at','status_code','response_ms','success','error')

class ApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ('id','name')

class IncidentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Incident
        fields = ('id','monitor','started','recovered','reason')

class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ('id','monitor','kind','message','created','read','email_status','telegram_status')

class MonitorViewSet(viewsets.ModelViewSet):
    serializer_class = MonitorSerializer
    queryset = Monitor.objects.none()
    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return Monitor.objects.none()
        return Monitor.objects.filter(owner=self.request.user).order_by('id')
    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)
    @extend_schema(responses=CheckSerializer(many=True))
    @action(detail=True, methods=['get'])
    def checks(self, request, pk=None):
        qs = self.get_object().checks.order_by('-checked_at','-id')
        page = self.paginate_queryset(qs)
        if page is not None:
            return self.get_paginated_response(CheckSerializer(page,many=True).data)
        return Response(CheckSerializer(qs,many=True).data)

class OwnedReadOnly(viewsets.ReadOnlyModelViewSet):
    owner_lookup = 'monitor__owner'
    def get_queryset(self):
        if not self.request.user.is_authenticated:
            return self.queryset.none()
        return self.queryset.filter(**{self.owner_lookup:self.request.user})

class ApplicationViewSet(OwnedReadOnly):
    queryset = Application.objects.order_by('id')
    serializer_class = ApplicationSerializer
    owner_lookup = 'owner'

class IncidentViewSet(OwnedReadOnly):
    queryset = Incident.objects.order_by('-started','-id')
    serializer_class = IncidentSerializer

class NotificationViewSet(OwnedReadOnly):
    queryset = Notification.objects.order_by('-id')
    serializer_class = NotificationSerializer
