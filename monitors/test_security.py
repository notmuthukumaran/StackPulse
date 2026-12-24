from unittest.mock import Mock, patch
import socket

from django.contrib.auth import get_user_model
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from .engine import probe, run_check
from .forms import MonitorForm
from .models import Application, Check, Incident, Monitor, Notification
from .security import parse_target, public_address, resolve_target, connected_socket

GOOD = 'https://example.com/status'
# Documentation-only network addresses are intentionally blocked. Public example
# IP here is used solely in mocked resolver results, with no live requests.
PUBLIC = '93.184.216.34'


@override_settings(MONITOR_RESTRICT_HOSTS=False)
class TargetPolicyTests(SimpleTestCase):
    def test_public_urls_and_standard_ports(self):
        for value in [GOOD, 'http://example.com:80/', 'https://example.com:443/']:
            with self.subTest(value=value):
                self.assertEqual(parse_target(value)[1], 'example.com')

    def test_block_unsafe_urls(self):
        for value in [
            'http://localhost/', 'http://127.0.0.1/', 'http://10.0.0.1/',
            'http://192.168.0.1/', 'http://169.254.169.254/', 'http://[::1]/',
            'http://[::ffff:127.0.0.1]/', 'http://printer.local/',
            'file:///etc/passwd', 'ftp://example.com/', 'https://name:pass@example.com/',
            'https://example.com:8443/', 'http://example.com:0/', 'https://example.com/#fragment',
        ]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_target(value)

    def test_special_addresses(self):
        for value in ['224.0.0.1', '100.64.0.1', '192.0.2.1', '::', 'ff02::1', 'fe80::1', '64:ff9b::a00:1']:
            self.assertFalse(public_address(value), value)

    @override_settings(MONITOR_RESTRICT_HOSTS=True, MONITOR_ALLOWED_HOSTS={'example.com'})
    def test_production_allowlist(self):
        self.assertEqual(parse_target(GOOD)[1], 'example.com')
        for value in ['https://other.example.com', 'https://example.com.invalid']:
            with self.assertRaises(ValueError):
                parse_target(value)

    @override_settings(MONITOR_RESTRICT_HOSTS=True, MONITOR_ALLOWED_HOSTS=set())
    def test_empty_allowlist_denies_checks(self):
        with self.assertRaises(ValueError):
            parse_target(GOOD)

    @patch('monitors.security.socket.getaddrinfo')
    def test_dns_private_or_mixed_answers_rejected(self, dns):
        dns.return_value = [
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', (PUBLIC, 443)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, '', ('10.1.2.3', 443)),
        ]
        with self.assertRaises(ValueError):
            resolve_target(GOOD)

    @patch('monitors.security.socket.getaddrinfo')
    def test_public_dns_resolves_to_pinned_address(self, dns):
        address = (socket.AF_INET, socket.SOCK_STREAM, 6, '', (PUBLIC, 443))
        dns.return_value = [address]
        self.assertEqual(resolve_target(GOOD)[3], address)
        dns.assert_called_once()

    @patch('monitors.security.socket.socket')
    def test_connect_uses_numeric_socket_address(self, socket_factory):
        address = (socket.AF_INET, socket.SOCK_STREAM, 6, '', (PUBLIC, 443))
        sock = socket_factory.return_value
        self.assertIs(connected_socket(address, 8), sock)
        sock.connect.assert_called_once_with((PUBLIC, 443))
        sock.settimeout.assert_called_once_with(8)

    @patch('monitors.engine.http.client.HTTPSConnection')
    @patch('monitors.engine.resolve_target')
    def test_probe_does_not_follow_redirects(self, resolve, https):
        address = (socket.AF_INET, socket.SOCK_STREAM, 6, '', (PUBLIC, 443))
        from urllib.parse import urlsplit
        resolve.return_value = (urlsplit(GOOD), 'example.com', 443, address)
        conn = https.return_value
        conn.getresponse.return_value.status = 302
        self.assertEqual(probe(GOOD), 302)
        resolve.assert_called_once_with(GOOD)
        conn.request.assert_called_once_with('GET', '/status', headers={'User-Agent':'StackPulse/1.0'})
        conn.getresponse.return_value.read.assert_not_called()
        conn.close.assert_called_once()
        self.assertEqual(https.call_args.args[:2], ('example.com', 443))
        self.assertTrue(https.call_args.kwargs['context'].check_hostname)

    @patch('monitors.engine.http.client.HTTPSConnection')
    @patch('monitors.security.socket.getaddrinfo')
    def test_blocked_dns_prevents_connection(self, dns, https):
        dns.return_value = [(socket.AF_INET, socket.SOCK_STREAM, 6, '', ('127.0.0.1', 443))]
        with self.assertRaises(ValueError):
            probe(GOOD)
        https.assert_not_called()


@override_settings(MONITOR_RESTRICT_HOSTS=False)
class AccessSecurityTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username='security-owner', password='test-password')
        self.other = User.objects.create_user(username='security-other', password='test-password')
        self.monitor = Monitor.objects.create(owner=self.other, name='Private monitor', url='https://example.org')
        self.application = Application.objects.create(owner=self.other, name='Private application')
        self.note = Notification.objects.create(monitor=self.monitor, kind='down', message='Other notification')
        self.client.force_login(self.owner)

    def test_form_rejects_local_url(self):
        form = MonitorForm(data={'name':'Unsafe', 'url':'http://127.0.0.1/', 'interval':5, 'expected_status':200, 'active':True})
        self.assertFalse(form.is_valid())
        self.assertIn('url', form.errors)

    def test_api_rejects_local_url(self):
        client = APIClient()
        client.force_authenticate(self.owner)
        response = client.post(reverse('monitor-list'), {'name':'Unsafe','url':'http://127.0.0.1/'}, format='json')
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Monitor.objects.filter(owner=self.owner, name='Unsafe').exists())

    def test_other_users_pages_and_mutations_are_denied(self):
        for name in ['detail','edit','report']:
            self.assertEqual(self.client.get(reverse(name, args=[self.monitor.pk])).status_code,404)
        self.assertEqual(self.client.post(reverse('delete', args=[self.monitor.pk])).status_code,404)
        self.assertEqual(self.client.get(reverse('application_detail', args=[self.application.pk])).status_code,404)
        self.assertTrue(Monitor.objects.filter(pk=self.monitor.pk).exists())

    def test_mark_read_is_scoped_to_owner(self):
        self.client.post(reverse('mark_read'))
        self.note.refresh_from_db()
        self.assertFalse(self.note.read)

    def test_delete_get_is_not_allowed(self):
        own = Monitor.objects.create(owner=self.owner,name='Own',url=GOOD)
        self.assertEqual(self.client.get(reverse('delete',args=[own.pk])).status_code,405)
        self.assertTrue(Monitor.objects.filter(pk=own.pk).exists())

    def test_csrf_is_required_for_delete(self):
        own = Monitor.objects.create(owner=self.owner,name='Owned',url=GOOD)
        strict = Client(enforce_csrf_checks=True)
        strict.force_login(self.owner)
        self.assertEqual(strict.post(reverse('delete',args=[own.pk])).status_code,403)
        self.assertTrue(Monitor.objects.filter(pk=own.pk).exists())

    @override_settings(ALLOW_PUBLIC_SIGNUP=False)
    def test_registration_can_be_disabled(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('signup')).status_code,403)
        self.assertNotContains(self.client.get(reverse('login')), 'Create account')

    def test_anonymous_api_schema_blocked(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('api-schema')).status_code,403)

    @patch('monitors.engine.probe')
    def test_concurrent_url_edit_discards_stale_result(self, check):
        m = Monitor.objects.create(owner=self.owner, name='Own', url=GOOD)
        def changed(*args):
            Monitor.objects.filter(pk=m.pk).update(url='https://example.org/')
            return 200
        check.side_effect = changed
        self.assertIsNone(run_check(m))
        self.assertFalse(Check.objects.filter(monitor=m).exists())

    @patch('monitors.engine.probe', return_value=503)
    def test_failed_check_still_records_incident(self, check):
        m = Monitor.objects.create(owner=self.owner, name='Own', url=GOOD)
        result = run_check(m)
        self.assertEqual(result.status_code,503)
        self.assertTrue(Incident.objects.filter(monitor=m,recovered__isnull=True).exists())
