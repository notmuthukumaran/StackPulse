import os
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import DatabaseError
from django.test import TestCase, override_settings


@override_settings(ROOT_URLCONF="config.production_urls")
class HealthTests(TestCase):
    def test_health_returns_only_status(self):
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})
        self.assertIn("no-cache", response.headers["Cache-Control"])

    @patch("config.production_urls.connection.cursor", side_effect=DatabaseError("private error"))
    def test_database_failure_is_generic(self, cursor):
        response = self.client.get("/healthz/")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})
        self.assertNotContains(response, "private error", status_code=503)

    def test_health_post_rejected(self):
        self.assertEqual(self.client.post("/healthz/").status_code, 405)


class BootstrapTests(TestCase):
    def test_create_operator_and_do_not_reset(self):
        User = get_user_model()
        output = StringIO()
        with patch.dict(os.environ, {
            "STACKPULSE_OPERATOR_USERNAME": "trusted-operator",
            "STACKPULSE_OPERATOR_PASSWORD": "G7#unique-demo-operator!2026",
        }):
            call_command("bootstrap_operator", stdout=output)
        user = User.objects.get(username="trusted-operator")
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.check_password("G7#unique-demo-operator!2026"))
        with patch.dict(os.environ, {
            "STACKPULSE_OPERATOR_USERNAME": "trusted-operator",
            "STACKPULSE_OPERATOR_PASSWORD": "H8#different-operator!2026",
        }):
            call_command("bootstrap_operator", stdout=output)
        user.refresh_from_db()
        self.assertTrue(user.check_password("G7#unique-demo-operator!2026"))
        self.assertNotIn("G7#unique-demo-operator!2026", output.getvalue())

    def test_existing_normal_account_not_promoted(self):
        User = get_user_model()
        user = User.objects.create_user(username="ordinary-user")
        with patch.dict(os.environ, {
            "STACKPULSE_OPERATOR_USERNAME": "ordinary-user",
            "STACKPULSE_OPERATOR_PASSWORD": "G7#unique-demo-operator!2026",
        }), self.assertRaises(CommandError):
            call_command("bootstrap_operator", stdout=StringIO())
        user.refresh_from_db()
        self.assertFalse(user.is_superuser)

    def test_bootstrap_disabled_without_credentials(self):
        with patch.dict(os.environ, {
            "STACKPULSE_OPERATOR_USERNAME": "",
            "STACKPULSE_OPERATOR_PASSWORD": "",
        }):
            call_command("bootstrap_operator", stdout=StringIO())
        self.assertFalse(get_user_model().objects.exists())
