from unittest.mock import patch
from django.test import TestCase
from django.contrib.auth import get_user_model
from .models import Monitor, Notification
from .engine import run_check

class AlertTests(TestCase):
    def test_down_recovery_no_duplicates(self):
        user=get_user_model().objects.create_user(username='tester')
        m=Monitor.objects.create(owner=user,name='Example',url='https://example.com')
        with patch('monitors.engine.probe',side_effect=[503,503,503,200,200]):
            run_check(m)
            self.assertEqual(Notification.objects.count(),0)
            run_check(m); run_check(m); run_check(m); run_check(m)
        self.assertEqual(list(Notification.objects.order_by('id').values_list('kind',flat=True)),['down','recovery'])
