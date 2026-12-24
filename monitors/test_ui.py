from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.contrib.staticfiles import finders
from .models import Monitor, Check, Application, Incident, Notification
from django.utils import timezone

class DashboardUITests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='dashboard-user', password='test-password')
        other = User.objects.create_user(username='other-user')
        self.monitor = Monitor.objects.create(owner=self.user, name='Owned monitor', url='https://example.com')
        second = Monitor.objects.create(owner=other, name='Not mine', url='https://example.org')
        Check.objects.create(monitor=self.monitor, status_code=200, response_ms=123, success=True)
        Check.objects.create(monitor=second, status_code=503, response_ms=20, success=False)
        self.application = Application.objects.create(owner=self.user, name='Own application')
        self.client.force_login(self.user)
    def test_dashboard_context_and_isolation(self):
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['counts']['healthy'], 1)
        self.assertEqual(response.context['total_monitors'], 1)
        self.assertEqual(response.context['success_rate'], 100)
        self.assertContains(response, 'Owned monitor')
        self.assertNotContains(response, 'Not mine')
        self.assertContains(response, 'monitor-search')
    def test_authenticated_pages_render(self):
        for name, args in [('detail',[self.monitor.pk]),('add',[]),('edit',[self.monitor.pk]),('applications',[]),('application_detail',[self.application.pk]),('notifications',[]),('preferences',[])]:
            with self.subTest(name=name):
                response = self.client.get(reverse(name,args=args))
                self.assertEqual(response.status_code,200)
                self.assertContains(response,'StackPulse')
    def test_guest_pages_render(self):
        self.client.logout()
        for name in ['login','signup']:
            self.assertEqual(self.client.get(reverse(name)).status_code,200)
    def test_local_assets(self):
        for name in ['style.css','app.js','theme.js']:
            self.assertTrue(finders.find('stackpulse/'+name))
