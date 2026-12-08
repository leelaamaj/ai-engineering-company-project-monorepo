"""Exercise protected endpoints with independent clients and real multipart bodies."""

import io
import tempfile
from pathlib import Path
import unittest

from fastapi.testclient import TestClient

from packages.incident_analysis import analyze, write_csv
from services.api.main import create_app
from security import AuthSettings

FIXTURE = Path(__file__).resolve().parents[1] / "scripts" / "incidents-trackflow.csv"


class ApiTests(unittest.TestCase):
    def setUp(self):
        temporary = self.enterContext(tempfile.TemporaryDirectory())
        path = Path(temporary)
        settings = AuthSettings("incident-test-key" * 3, 30, path / "accounts.json")
        self.app = create_app(path / "suppliers.json", auth_settings=settings)

    def sign_in(self, client, name):
        email = f"{name}@example.com"
        password = "test-incident-password"
        self.assertEqual(client.post("/users", json={"email": email, "password": password}).status_code, 201)
        login = client.post("/auth/login", data={"username": email, "password": password})
        self.assertEqual(login.status_code, 200)
        client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"

    def test_upload_and_export_match_shared_analysis(self):
        contents = FIXTURE.read_bytes()
        summary = analyze(io.StringIO(contents.decode()))
        output = io.StringIO()
        write_csv(output, summary)

        with TestClient(self.app) as client, TestClient(self.app) as other:
            self.sign_in(client, "analyst")
            self.sign_in(other, "second-analyst")
            export = "/api/incidents/results/export"
            self.assertEqual(client.get(export).status_code, 404)
            analysis = client.post("/api/incidents/analyze", files={"file": ("sample.csv", contents)})
            self.assertEqual(analysis.status_code, 200)
            self.assertEqual(analysis.json(), summary)
            self.assertIn("httponly", analysis.headers["set-cookie"].lower())

            response = client.get(export)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.headers["content-type"].startswith("text/csv"))
            self.assertEqual(response.headers["content-disposition"], 'attachment; filename="results.csv"')
            self.assertEqual(response.text, output.getvalue())
            self.assertEqual(other.get(export).status_code, 404)
            other.cookies.update(client.cookies)
            self.assertEqual(other.get(export).status_code, 403)

            for bad_file, detail in [(b"", "empty"), (b"wrong,header", "header"), (b"\xff", "UTF-8")]:
                bad = client.post("/api/incidents/analyze", files={"file": ("bad.csv", bad_file)})
                self.assertEqual(bad.status_code, 400)
                self.assertIn(detail, bad.json()["detail"])
                self.assertEqual(client.get(export).text, output.getvalue())

    def test_home_serves_backoffice_from_same_origin(self):
        with TestClient(self.app) as client:
            response = client.get("/")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.url.path, "/backoffice/")
            self.assertIn('aria-label="Backoffice menu"', response.text)
            self.assertIn('href="/backoffice/incidents/"', response.text)
            self.assertIn('href="/backoffice/suppliers/"', response.text)
            self.assertIn('Analyze CSV', client.get('/backoffice/incidents/').text)
            self.assertIn('Supplier Directory', client.get('/backoffice/suppliers/').text)
            self.assertEqual(client.get('/suppliers').status_code, 401)
            self.sign_in(client, "backoffice-review")
            self.assertEqual(len(client.get('/suppliers').json()), 15)


if __name__ == "__main__":
    unittest.main()
