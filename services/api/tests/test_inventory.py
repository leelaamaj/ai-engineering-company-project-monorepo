"""Set TRACKFLOW_TEST_DATABASE_URL to an empty disposable PostgreSQL database."""

import os
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session

from main import create_app
from models import StockEntry
from security import AuthSettings
from seed_inventory import seed_inventory


@unittest.skipUnless(os.getenv("TRACKFLOW_TEST_DATABASE_URL"), "Requires disposable PostgreSQL")
class InventoryTests(unittest.TestCase):
    def test_warehouse_stock_lifecycle(self):
        with TemporaryDirectory() as temporary, patch.dict(os.environ, {
            "DATABASE_URL": os.environ["TRACKFLOW_TEST_DATABASE_URL"],
        }):
            directory = Path(temporary)
            app = create_app(directory / "suppliers.json", auth_settings=AuthSettings(
                "synthetic-test-secret-" * 3, 30, directory / "accounts.json"
            ))
            with TestClient(app) as client:
                self.assertEqual(client.get("/inventory/products").status_code, 401)
                user = client.post("/users", json={"email": "warehouse@example.com", "password": "Synthetic-1234"})
                self.assertEqual(user.status_code, 201, user.text)
                user_id = user.json()["id"]
                login = client.post("/auth/login", data={
                    "username": "warehouse@example.com", "password": "Synthetic-1234",
                })
                client.headers["Authorization"] = f"Bearer {login.json()['access_token']}"
                with Session(app.state.inventory_engine) as db:
                    self.assertTrue(seed_inventory(db, user_id))
                    self.assertFalse(seed_inventory(db, user_id))
                seeded = client.get("/inventory/products")
                self.assertEqual(seeded.status_code, 200, seeded.text)
                self.assertEqual({x["sku"]: x["current_stock"] for x in seeded.json()}, {
                    "CLT-SNK-W-42": 35, "CLT-SNK-W-42-Z": 15, "TEC-EAR-001": 7,
                    "CSM-SRM-030": 0, "CLT-CHN-N-32": 0, "TEC-CHG-065": 0,
                })
                history = client.get("/inventory/orders").json()
                self.assertEqual(sum(x["order_type"] == "inbound" for x in history), 4)
                self.assertEqual(sum(x["order_type"] == "outbound" for x in history), 3)
                self.assertTrue(all(x["sku"]["name"] and x["user_uuid"] == user_id for x in history))

                def make_sku(warehouse, **extra):
                    return client.post("/inventory/products", json={
                        "name": "Test Cable", "sku": "TEST-CABLE", "client_name": "Synthetic",
                        "category": "electronics", "warehouse": warehouse, **extra,
                    })

                self.assertEqual(make_sku("LA", current_stock=999).status_code, 422)
                la = make_sku("LA").json()
                zgz = make_sku("ZGZ").json()
                self.assertEqual(make_sku("LA").status_code, 409)
                self.assertEqual(la["current_stock"], 0)
                receipt = {"sku_id": la["id"], "warehouse": "LA", "quantity": 10, "reference": "TEST-RECEIPT"}
                self.assertEqual(client.post("/inventory/orders/inbound", json={**receipt, "warehouse": "ZGZ"}).status_code, 400)
                self.assertEqual(client.post("/inventory/orders/inbound", json={**receipt, "user_uuid": "forged"}).status_code, 422)
                self.assertEqual(client.post("/inventory/orders/inbound", json=receipt).json()["user_uuid"], user_id)
                with Session(app.state.inventory_engine) as db:
                    db.add(StockEntry(**{**receipt, "warehouse": "ZGZ"}, user_uuid=user_id))
                    with self.assertRaises(IntegrityError):
                        db.flush()

                movement = {"sku_id": la["id"], "warehouse": "LA", "quantity": 6}
                exit_url = "/inventory/orders/outbound"
                self.assertEqual(client.post(exit_url, json={**movement, "exit_type": "dispatch"}).status_code, 422)
                self.assertEqual(client.post(exit_url, json={
                    **movement, "exit_type": "loss", "tracking_number": "FORBIDDEN",
                }).status_code, 422)
                with ThreadPoolExecutor(max_workers=2) as pool:
                    results = list(pool.map(lambda _: client.post(exit_url, json={**movement, "exit_type": "loss"}), range(2)))
                self.assertEqual(sorted(result.status_code for result in results), [201, 400])
                rejected = next(result for result in results if result.status_code == 400)
                self.assertEqual(rejected.json()["detail"], "Insufficient stock for SKU 'TEST-CABLE'. Available: 4, requested: 6.")
                self.assertEqual(client.get(f"/inventory/products/{la['id']}").json()["current_stock"], 4)
                self.assertEqual(client.get(f"/inventory/products/{zgz['id']}").json()["current_stock"], 0)
                self.assertEqual(len(client.get("/inventory/orders").json()), 9)
