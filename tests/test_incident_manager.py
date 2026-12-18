import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from incident_manager import IncidentStore
from scripts.seed_incidents import seed_csv
from services.api.main import create_app
from security import AuthSettings

FIXTURE = Path(__file__).resolve().parents[1] / 'scripts' / 'incidents-trackflow.csv'
BASE = '/api/incidents'
PAYLOAD = {'title': 'Synthetic report', 'description': 'Carrier did not arrive', 'category': 'carrier_issue',
           'origin': 'branch', 'branch': 'la_warehouse', 'status': 'open'}


class IncidentTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.db = self.folder / 'incidents.json'
        app = create_app(self.folder / 'suppliers.json', incident_db_path=self.db,
                         auth_settings=AuthSettings('test-secret-' * 4, 30, self.folder / 'accounts.json'))
        self.client = self.enterContext(TestClient(app, raise_server_exceptions=False))
        self.assertEqual(self.client.get(BASE).status_code, 401)
        self.client.post('/users', json={'email': 'review@example.com', 'password': 'test-password'})
        result = self.client.post('/auth/login', data={'username': 'review@example.com', 'password': 'test-password'})
        self.assertEqual(result.status_code, 200, result.text)
        self.client.headers['Authorization'] = f'Bearer {result.json()["access_token"]}'
        self.app = app

    def test_api_lifecycle(self):
        self.assertEqual(self.client.get(BASE).json(), [])
        summary = self.client.get(BASE + '/summary').json()
        self.assertEqual(summary['total'], 0)
        self.assertTrue(all(value == 0 for value in summary['by_status'].values()))
        for field in PAYLOAD:
            response = self.client.post(BASE, json={**PAYLOAD, field: ''})
            self.assertEqual(response.status_code, 400, response.text)
            self.assertEqual(response.json()['field'], field)
        response = self.client.post(BASE, json=PAYLOAD)
        self.assertEqual(response.status_code, 201, response.text)
        record = response.json(); url = BASE + '/' + record['id']
        self.assertEqual(self.client.get(url).json(), record)
        self.assertEqual(self.client.get(BASE, params={'origin': 'branch', 'category': 'carrier_issue', 'status': 'open', 'branch': 'la_warehouse'}).json(), [record])
        self.assertEqual(self.client.get(BASE, params={'branch':'central'}).json(), [])
        self.assertEqual(self.client.get(BASE, params={'category':'unknown'}).status_code, 400)
        self.assertEqual(self.client.get(BASE + '/' + str(uuid4())).status_code, 404)
        self.assertEqual(self.client.patch(url+'/status', json={'status':'resolved'}).status_code, 400)
        changed = self.client.patch(url+'/status', json={'status':'in_progress'}).json()
        self.assertEqual(changed['status'], 'in_progress')
        self.assertEqual(changed['created_at'], record['created_at'])
        self.assertGreaterEqual(changed['updated_at'], record['updated_at'])
        self.assertEqual(self.client.patch(url+'/status', json={'status':'resolved'}).status_code, 200)
        self.assertEqual(self.client.patch(url+'/status', json={'status':'discarded'}).status_code, 400)
        self.assertEqual(self.client.get(BASE+'/summary').json()['by_status']['resolved'], 1)
        with patch.object(self.app.state.incident_store, 'list', side_effect=RuntimeError('private stack trace')):
            error = self.client.get(BASE)
            self.assertEqual(error.status_code, 500)
            self.assertNotIn('private', error.text)

    def test_seed_counts_and_idempotency(self):
        with IncidentStore(self.folder / 'seed.json') as store:
            added, skipped, rejected = seed_csv(FIXTURE, store)
            self.assertEqual((added, skipped, len(rejected)), (95, 0, 5))
            self.assertEqual(seed_csv(FIXTURE, store)[:2], (0, 95))
            summary = store.summary()
            self.assertEqual(summary['by_status'], {'open':29,'resolved':52,'discarded':14,'in_progress':0})
            self.assertEqual({k:v for k,v in summary['by_category'].items() if v}, {'lost_parcel':14,'carrier_issue':45,'delivery_failure':19,'returns_issue':17})
            self.assertEqual(summary['by_origin']['customer'],95)
            self.assertEqual(summary['by_branch']['la_office'],50)
            self.assertEqual(summary['by_branch']['zaragoza_office'],45)
            self.assertEqual(len(store.list()), 95)
            first = store.list()[0]
            self.assertEqual(first.created_at, first.updated_at)
            self.assertEqual(first.created_at.hour, 0)
