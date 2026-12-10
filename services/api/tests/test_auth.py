"""Authentication contract checks against a disposable TinyDB."""

import json
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

from fastapi.testclient import TestClient
from jose import jwt

from accounts import Role, UserUpdate
from main import create_app
from security import AuthSettings


PASSWORD = "synthetic-test-password"
REPLACEMENT = "replacement-test-password"


class AuthTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.settings = AuthSettings("test-signing-key" * 4, 5, directory / "accounts.json")
        self.app = create_app(directory / "suppliers.json", auth_settings=self.settings)
        self.client = self.enterContext(TestClient(self.app))

    def register(self, email, **fields):
        result = self.client.post("/users", json={"email": email, "password": PASSWORD, **fields})
        self.assertEqual(result.status_code, 201, result.text)
        return result.json()

    def login(self, email, password=PASSWORD):
        return self.client.post("/auth/login", data={"username": email, "password": password})

    def headers(self, email):
        result = self.login(email)
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual(result.json()["token_type"], "bearer")
        self.assertEqual(result.headers["Cache-Control"], "no-store")
        return {"Authorization": f"Bearer {result.json()['access_token']}"}

    def test_registration_storage_login_and_own_profile(self):
        user = self.register("Analyst@example.com", name="QA Analyst", phone="555-0100")
        self.assertEqual(user["role"], "user")
        self.assertNotIn("hashed_password", user)
        self.assertNotIn("name", user)
        self.assertEqual(self.client.post(
            "/users", json={"email": "analyst@example.com", "password": PASSWORD}
        ).status_code, 409)
        self.assertEqual(self.login("analyst@example.com", REPLACEMENT).status_code, 401)
        self.assertEqual(self.login("missing@example.com").status_code, 401)
        headers = self.headers("ANALYST@example.com")
        claims = jwt.decode(
            headers["Authorization"].split()[1], self.settings.secret, algorithms=["HS256"]
        )
        self.assertEqual(claims["sub"], user["id"])
        self.assertEqual(claims["exp"] - claims["iat"], 300)
        profile = self.client.get("/profiles/me", headers=headers).json()
        self.assertEqual(profile["user_id"], user["id"])
        self.assertEqual(profile["name"], "QA Analyst")
        current = self.client.get("/auth/me", headers=headers).json()
        self.assertEqual(current, user | {"profile": profile})
        self.assertEqual(self.client.put(
            "/profiles/me", headers=headers, json={"phone": None, "address": "Test address"}
        ).json(), profile | {"phone": None, "address": "Test address"})
        self.assertEqual(self.client.put(
            "/profiles/me", headers=headers, json={"user_id": user["id"]}
        ).status_code, 422)
        raw = self.settings.account_path.read_text()
        self.assertNotIn(PASSWORD, raw)
        stored = json.loads(raw)
        self.assertTrue(next(iter(stored["users"].values()))["hashed_password"].startswith("$2"))
        self.assertNotIn("name", next(iter(stored["users"].values())))
        self.assertEqual(len(stored["profiles"]), 1)

    def test_owner_admin_and_password_update(self):
        first = self.register("first@example.com")
        second = self.register("second@example.com", name="Second account")
        first_headers = self.headers(first["email"])
        second_headers = self.headers(second["email"])
        first_path = f"/users/{first['id']}"
        second_path = f"/users/{second['id']}"
        self.assertEqual(self.client.get(first_path, headers=first_headers).json(), first)
        for method in ("GET", "PUT", "DELETE"):
            payload = {"json": {"email": "third@example.com"}} if method == "PUT" else {}
            self.assertEqual(self.client.request(method, second_path, headers=first_headers, **payload).status_code, 403)
        self.assertEqual(self.client.get("/users", headers=first_headers).status_code, 403)
        self.assertEqual(self.client.put(first_path, headers=first_headers, json={"role": "admin"}).status_code, 403)
        self.assertEqual(self.client.put(first_path, headers=first_headers, json={"email": second["email"]}).status_code, 409)
        self.assertEqual(self.client.put(
            first_path, headers=first_headers, json={"email": "edited@example.com", "password": REPLACEMENT}
        ).status_code, 200)
        self.assertEqual(self.login("edited@example.com").status_code, 401)
        self.assertEqual(self.login("edited@example.com", REPLACEMENT).status_code, 200)

        self.app.state.accounts.update(UUID(first["id"]), UserUpdate(role=Role.ADMIN))
        self.assertEqual(len(self.client.get("/users", headers=first_headers).json()), 2)
        self.assertEqual(self.client.put(
            second_path, headers=first_headers, json={"role": "manager"}
        ).json()["role"], "manager")
        self.assertEqual(self.client.put(
            second_path, headers=first_headers, json={"role": "unsupported"}
        ).status_code, 422)
        self.assertEqual(self.client.get("/auth/me", headers=second_headers).json()["role"], "manager")
        self.assertEqual(self.client.delete(second_path, headers=first_headers).status_code, 204)
        self.assertEqual(self.client.get("/auth/me", headers=second_headers).status_code, 401)
        self.assertIsNone(self.app.state.accounts.profile(UUID(second["id"])))

    def test_missing_invalid_and_inactive_authentication(self):
        user = self.register("qa@example.com")
        protected = [
            ("GET", "/auth/me"),
            ("GET", "/users"),
            ("GET", f"/users/{user['id']}"),
            ("PUT", f"/users/{user['id']}"),
            ("DELETE", f"/users/{user['id']}"),
            ("GET", "/profiles/me"),
            ("PUT", "/profiles/me"),
            ("GET", "/suppliers"),
            ("POST", "/suppliers"),
            ("GET", "/suppliers/1"),
            ("PATCH", "/suppliers/1/rate"),
            ("PATCH", "/suppliers/1/status"),
            ("DELETE", "/suppliers/1"),
            ("POST", "/api/incidents/analyze"),
            ("GET", "/api/incidents/results/export"),
        ]
        for method, path in protected:
            with self.subTest(method=method, path=path):
                response = self.client.request(method, path)
                self.assertEqual(response.status_code, 401)
                self.assertEqual(response.headers["WWW-Authenticate"], "Bearer")

        claims = {"sub": user["id"], "exp": datetime.now(UTC) - timedelta(seconds=5)}
        invalid = [
            "malformed",
            jwt.encode(claims, self.settings.secret, algorithm="HS256"),
            jwt.encode({"sub": user["id"]}, self.settings.secret, algorithm="HS256"),
            jwt.encode(
                claims | {"exp": datetime.now(UTC) + timedelta(minutes=1)},
                "different-test-key", algorithm="HS256"
            ),
        ]
        for token in invalid:
            self.assertEqual(self.client.get(
                "/auth/me", headers={"Authorization": f"Bearer {token}"}
            ).status_code, 401)
        valid_headers = self.headers(user["email"])
        self.app.state.accounts.users.update({"is_active": False})
        self.assertEqual(self.client.get("/auth/me", headers=valid_headers).status_code, 401)
        self.assertEqual(self.login(user["email"]).status_code, 401)

    def test_registration_is_atomic_when_profile_write_fails(self):
        self.register("existing@example.com")
        before = self.settings.account_path.read_bytes()
        failure = OSError("private database location")
        with patch.object(self.app.state.accounts.profiles, "insert", side_effect=failure):
            with self.assertLogs("main", level="ERROR") as logs:
                response = self.client.post("/users", json={"email": "retry@example.com", "password": PASSWORD})
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.json(), {"detail": "The service could not complete the request."})
        self.assertNotIn(str(failure), " ".join(logs.output))
        self.assertEqual(self.settings.account_path.read_bytes(), before)
        self.register("retry@example.com")
        self.assertEqual(self.client.get(
            "/profiles/me", headers=self.headers("retry@example.com")
        ).status_code, 200)

    def test_registration_rejects_privileged_role_and_invalid_password(self):
        for payload in (
            {"role": "admin", "password": PASSWORD},
            {"private_field_name": "private_field_value", "password": PASSWORD},
            {"password": "short"},
            {"password": "é" * 37},
            {"password": "safe-length\x00"},
        ):
            result = self.client.post("/users", json={"email": "qa@example.com", **payload})
            self.assertEqual(result.status_code, 422)
            self.assertNotIn(payload["password"], result.text)
            self.assertNotIn("private_field_name", result.text)
            self.assertNotIn("private_field_value", result.text)
        self.assertFalse(self.settings.account_path.exists())
