import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app, settings
import app.main as main_module
from app.security import InMemoryRateLimiter, SecurityAuditLog


class ApiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.original_token = settings.joker_api_token
        cls.original_dev = settings.allow_insecure_dev
        settings.joker_api_token = "test-token"
        settings.allow_insecure_dev = False

    @classmethod
    def tearDownClass(cls):
        settings.joker_api_token = cls.original_token
        settings.allow_insecure_dev = cls.original_dev

    def test_main_health_endpoint_is_public(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["service"], "JokerGodAl")

    def test_protected_endpoint_rejects_missing_token(self):
        response = self.client.get("/api/tools")
        self.assertEqual(response.status_code, 401)

    def test_protected_endpoint_rejects_wrong_token(self):
        response = self.client.get("/api/tools", headers={"Authorization": "Bearer wrong"})
        self.assertEqual(response.status_code, 401)

    def test_protected_endpoint_allows_valid_token(self):
        response = self.client.get("/api/tools", headers={"Authorization": "Bearer test-token"})
        self.assertEqual(response.status_code, 200)

    def test_missing_server_token_fails_closed(self):
        settings.joker_api_token = ""
        settings.allow_insecure_dev = False
        response = self.client.get("/api/tools")
        self.assertEqual(response.status_code, 503)
        settings.joker_api_token = "test-token"

    def test_api_rate_limit_returns_429(self):
        previous = main_module.rate_limiter
        main_module.rate_limiter = InMemoryRateLimiter(limit=1, window_seconds=60)
        try:
            headers = {"Authorization": "Bearer test-token"}
            self.assertEqual(self.client.get("/api/tools", headers=headers).status_code, 200)
            self.assertEqual(self.client.get("/api/tools", headers=headers).status_code, 429)
        finally:
            main_module.rate_limiter = previous

    def test_predictive_health_endpoint_is_protected_and_wired(self):
        response = self.client.get("/api/predictive/health", headers={"Authorization": "Bearer test-token"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["mode"], "paper")
        self.assertFalse(response.json()["live_execution"])


class SecurityPrimitiveTests(unittest.TestCase):
    def test_sliding_window_rate_limit(self):
        limiter = InMemoryRateLimiter(limit=2, window_seconds=60)
        self.assertTrue(limiter.allow("client", now=100))
        self.assertTrue(limiter.allow("client", now=101))
        self.assertFalse(limiter.allow("client", now=102))
        self.assertTrue(limiter.allow("client", now=161))

    def test_audit_hash_chain_verifies(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = SecurityAuditLog(str(Path(tmp) / "audit.db"))
            log.append("auth", "client", "DENY", {"reason": "bad token"})
            log.append("guardian", "market-1", "DENY")
            self.assertTrue(log.verify_chain())


if __name__ == "__main__":
    unittest.main()
