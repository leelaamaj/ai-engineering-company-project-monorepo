"""Load the official synthetic TrackFlow inventory against a development database."""

import argparse

from sqlmodel import Session, func, select

from accounts import Accounts
from database import create_inventory_schema, inventory_engine
from models import SKU, StockEntry, StockExit
from schemas import SKUCreate, StockEntryCreate, StockExitCreate
from security import AuthSettings


SEED_SKUS = (
    ("Classic White Sneaker - Size 42", "CLT-SNK-W-42", "PureStep Footwear", "fashion", "LA"),
    ("Classic White Sneaker - Size 42", "CLT-SNK-W-42-Z", "PureStep Footwear", "fashion", "ZGZ"),
    ("Wireless Earbuds Pro", "TEC-EAR-001", "SoundWave Electronics", "electronics", "LA"),
    ("Hydrating Face Serum 30ml", "CSM-SRM-030", "GlowLab Cosmetics", "cosmetics", "ZGZ"),
    ("Slim Fit Chino - Navy 32/32", "CLT-CHN-N-32", "UrbanThread", "fashion", "LA"),
    ("USB-C Fast Charger 65W", "TEC-CHG-065", "SoundWave Electronics", "electronics", "ZGZ"),
)
SEED_ENTRIES = (
    (0, 30, "PO-2024-0098"),
    (0, 12, "GR-LA-0234"),
    (1, 23, "GR-ZGZ-0115"),
    (2, 10, "GR-LA-0235"),
)
SEED_EXITS = (
    (0, 7, "dispatch", "1Z999AA10123456784"),
    (1, 8, "dispatch", "1Z999AA10123456785"),
    (2, 3, "loss", None),
)


def seed_inventory(db: Session, user_uuid: str) -> bool:
    # Concurrent runs of the fixture command share one PostgreSQL transaction lock.
    db.exec(select(func.pg_advisory_xact_lock(5010341))).one()
    existing = db.exec(select(SKU).where(SKU.sku.in_([row[1] for row in SEED_SKUS]))).all()
    if existing:
        if len(existing) == len(SEED_SKUS):
            refs = db.exec(select(StockEntry.reference).where(
                StockEntry.reference.in_([row[2] for row in SEED_ENTRIES])
            )).all()
            if set(refs) == {row[2] for row in SEED_ENTRIES}:
                return False
        raise ValueError("Fixture SKU codes already exist. Use an unused development database.")

    skus = [
        SKU(**SKUCreate(name=name, sku=sku, client_name=client, category=category, warehouse=warehouse).model_dump())
        for name, sku, client, category, warehouse in SEED_SKUS
    ]
    db.add_all(skus)
    db.flush()
    for index, quantity, reference in SEED_ENTRIES:
        sku = skus[index]
        payload = StockEntryCreate(sku_id=sku.id, warehouse=sku.warehouse, quantity=quantity, reference=reference)
        db.add(StockEntry(**payload.model_dump(), user_uuid=user_uuid))
    for index, quantity, exit_type, tracking in SEED_EXITS:
        sku = skus[index]
        payload = StockExitCreate(
            sku_id=sku.id, warehouse=sku.warehouse, quantity=quantity,
            exit_type=exit_type, tracking_number=tracking,
        )
        db.add(StockExit(**payload.model_dump(), user_uuid=user_uuid))
    db.commit()
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("email", help="Email of an existing synthetic TinyDB account")
    args = parser.parse_args()
    engine = inventory_engine()
    if engine is None:
        parser.error("Set DATABASE_URL for the inventory development database.")
    accounts = Accounts(AuthSettings.load().account_path)
    try:
        user = accounts.get_by_email(args.email)
        if user is None or not user.is_active:
            parser.error("An active synthetic TinyDB account with that email is required.")
        create_inventory_schema(engine)
        with Session(engine) as db:
            seeded = seed_inventory(db, str(user.id))
        print("Loaded six SKUs, four stock entries, and three stock exits." if seeded else "Fixtures are already loaded.")
    finally:
        accounts.db.close()
        engine.dispose()


if __name__ == "__main__":
    main()
