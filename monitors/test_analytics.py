from unittest import TestCase
from types import SimpleNamespace
from .analytics import explain, health_score
class AnalyticsTests(TestCase):
    def test_empty(self): self.assertIsNone(health_score([]))
    def test_failure(self): self.assertEqual(health_score([SimpleNamespace(success=False,response_ms=100)]),0)
    def test_success(self): self.assertEqual(health_score([SimpleNamespace(success=True,response_ms=0)]),100)
    def test_ssl(self): self.assertIn('TLS',explain('certificate verify failed'))
