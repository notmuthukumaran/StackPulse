from django.contrib import admin
from django.urls import path,include
from monitors import views
urlpatterns=[path('admin/',admin.site.urls),path('accounts/',include('django.contrib.auth.urls')),path('signup/',views.signup,name='signup'),path('',views.dashboard,name='dashboard'),path('monitors/add/',views.edit,name='add'),path('monitors/<int:pk>/',views.detail,name='detail'),path('monitors/<int:pk>/edit/',views.edit,name='edit'),path('monitors/<int:pk>/delete/',views.delete,name='delete'),path('monitors/<int:pk>/report/',views.report,name='report'),path('api/monitors/',views.api,name='api')]

from monitors import application_views
urlpatterns += [path('applications/',application_views.applications,name='applications'),path('applications/<int:pk>/',application_views.application_detail,name='application_detail')]

from monitors import notification_views as nv
urlpatterns += [path('notifications/',nv.notifications,name='notifications'),path('notifications/read/',nv.mark_read,name='mark_read'),path('notifications/preferences/',nv.preferences,name='preferences')]
