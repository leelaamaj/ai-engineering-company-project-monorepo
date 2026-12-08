"""Password recovery tests with temporary accounts and a simulated Resend transport."""

import json
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

from fastapi.testclient import TestClient
from jose import jwt

from main import create_app
from password_reset import RESET_CONFIRMATION, signing_key, token_digest
from security import AuthSettings

EMAIL = "recovery@example.com"
OLD_PASSWORD = "synthetic-original-password"
NEW_PASSWORD = "synthetic-replacement-password"


class PasswordResetTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.settings = AuthSettings(
            "test-signing-key" * 4, 5, directory / "accounts.json",
            resend_api_key="mock-test-key",
            resend_from_email="Test Sender <sender@example.com>",
            web_origin="https://trackflow.example.com",
        )
        app = create_app(directory / "suppliers.json", auth_settings=self.settings)
        self.client = self.enterContext(TestClient(app))
        self.accounts = app.state.accounts
        self.assertEqual(self.client.post("/users", json={"email": EMAIL, "password": OLD_PASSWORD}).status_code, 201)

    def login(self, password):
        return self.client.post("/auth/login", data={"username": EMAIL, "password": password})

    def request_reset(self):
        with patch("password_reset.HTTPSConnection") as transport:
            connection = transport.return_value
            connection.getresponse.return_value.status = 202
            known = self.client.post("/auth/forgot-password", json={"email": EMAIL})
            missing = self.client.post("/auth/forgot-password", json={"email": "missing@example.com"})
            self.assertEqual(known.status_code, 200)
            self.assertEqual(missing.status_code, 200)
            self.assertEqual(known.json(), {"message": RESET_CONFIRMATION})
            self.assertEqual(missing.json(), known.json())
            transport.assert_called_once_with("api.resend.com", timeout=8)
            connection.request.assert_called_once()
            connection.close.assert_called_once()
        args, kwargs = connection.request.call_args
        self.assertEqual(args, ("POST", "/emails"))
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer mock-test-key")
        message = json.loads(kwargs["body"])
        self.assertEqual(message["to"], [EMAIL])
        link = urlsplit(message["text"].splitlines()[2])
        self.assertEqual((link.scheme, link.netloc, link.path), ("https", "trackflow.example.com", "/reset-password"))
        return parse_qs(link.query)["token"][0]

    def redeem(self, token, password=NEW_PASSWORD):
        return self.client.post("/auth/reset-password", json={"token": token, "new_password": password})

    def test_resend_contract_digest_and_one_time_redemption(self):
        token = self.request_reset()
        raw = self.settings.account_path.read_text()
        self.assertIn(token_digest(token), raw)
        self.assertNotIn(token, raw)
        self.assertEqual(self.client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code, 401)
        self.assertEqual(self.redeem(token).status_code, 200)
        self.assertEqual(self.redeem(token).status_code, 400)
        self.assertEqual(self.login(OLD_PASSWORD).status_code, 401)
        self.assertEqual(self.login(NEW_PASSWORD).status_code, 200)

    def test_rejects_wrong_signature_expiry_and_access_token(self):
        user = self.accounts.get_by_email(EMAIL)
        expired_claims = {
            "sub": str(user.id),
            "jti": str(uuid4()),
            "exp": datetime.now(UTC) - timedelta(seconds=1),
        }
        expired = jwt.encode(expired_claims, signing_key(self.settings.secret), algorithm="HS256")
        self.accounts.save_reset_request(user, token_digest(expired))
        access_token = self.login(OLD_PASSWORD).json()["access_token"]
        for token in (expired, "invalid", access_token):
            with self.subTest(token_type=type(token).__name__):
                self.assertEqual(self.redeem(token).status_code, 400)
        self.assertEqual(self.login(OLD_PASSWORD).status_code, 200)

    def test_new_request_supersedes_the_previous_link(self):
        first = self.request_reset()
        second = self.request_reset()
        self.assertEqual(self.redeem(first).status_code, 400)
        self.assertEqual(self.redeem(second).status_code, 200)

    def test_only_one_simultaneous_request_can_consume_the_token(self):
        token = self.request_reset()
        with ThreadPoolExecutor(max_workers=2) as pool:
            codes = list(pool.map(lambda _: self.redeem(token).status_code, range(2)))
        self.assertEqual(sorted(codes), [200, 400])

    def test_commit_failure_leaves_the_password_and_reset_token_intact(self):
        token = self.request_reset()
        with patch.object(self.accounts.db.storage, "_replace", side_effect=OSError("test write failure")):
            with self.assertRaises(OSError):
                self.redeem(token)
        self.assertEqual(self.login(OLD_PASSWORD).status_code, 200)
        self.assertEqual(self.redeem(token).status_code, 200)

    def test_change_requires_bearer_and_current_password_and_invalidates_reset(self):
        token = self.request_reset()
        headers = {"Authorization": "Bearer " + self.login(OLD_PASSWORD).json()["access_token"]}
        payload = {"current_password": OLD_PASSWORD, "new_password": NEW_PASSWORD}
        endpoint = "/auth/change-password"
        self.assertEqual(self.client.post(endpoint, json=payload).status_code, 401)
        self.assertEqual(self.client.post(endpoint, headers=headers, json=payload | {"current_password": "wrong"}).status_code, 400)
        self.assertEqual(self.client.post(endpoint, headers=headers, json=payload).status_code, 200)
        self.assertEqual(self.redeem(token).status_code, 400)
        self.assertEqual(self.login(OLD_PASSWORD).status_code, 401)
        self.assertEqual(self.login(NEW_PASSWORD).status_code, 200)
