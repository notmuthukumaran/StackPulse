from django.contrib import admin
from django.urls import path,include
from monitors import views
urlpatterns=[path('admin/',admin.site.urls),path('accounts/',include('django.contrib.auth.urls')),path('signup/',views.signup,name='signup'),path('',views.dashboard,name='dashboard'),path('monitors/add/',views.edit,name='add'),path('monitors/<int:pk>/',views.detail,name='detail'),path('monitors/<int:pk>/edit/',views.edit,name='edit'),path('monitors/<int:pk>/delete/',views.delete,name='delete'),path('monitors/<int:pk>/report/',views.report,name='report')]

from monitors import application_views
urlpatterns += [path('applications/',application_views.applications,name='applications'),path('applications/<int:pk>/',application_views.application_detail,name='application_detail')]

from monitors import notification_views as nv
urlpatterns += [path('notifications/',nv.notifications,name='notifications'),path('notifications/read/',nv.mark_read,name='mark_read'),path('notifications/preferences/',nv.preferences,name='preferences')]

from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from monitors import api_views
router = DefaultRouter()
router.register('monitors', api_views.MonitorViewSet, basename='monitor')
router.register('applications', api_views.ApplicationViewSet, basename='application')
router.register('incidents', api_views.IncidentViewSet, basename='incident')
router.register('notifications', api_views.NotificationViewSet, basename='notification')
urlpatterns += [
    path('api/schema/', SpectacularAPIView.as_view(), name='api-schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='api-schema'), name='api-docs'),
    path('api/auth/', include('rest_framework.urls')),
    path('api/', include(router.urls)),
]
