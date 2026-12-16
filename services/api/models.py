from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator
from sqlalchemy import CheckConstraint, DateTime, ForeignKeyConstraint, UniqueConstraint
from sqlmodel import Field as SQLField, SQLModel


class Country(StrEnum):
    USA = "USA"
    SPAIN = "Spain"


class Currency(StrEnum):
    USD = "USD"
    EUR = "EUR"


class Category(StrEnum):
    LAST_MILE = "carrier_last_mile"
    INTERNATIONAL = "carrier_international"
    WAREHOUSE = "warehouse_supplies"
    PACKAGING = "packaging_materials"
    RETURNS = "reverse_logistics"
    FLEET = "fleet_maintenance"
    SOFTWARE = "it_and_wms_software"
    FACILITIES = "cleaning_and_facilities"


class Status(StrEnum):
    ACTIVE = "active"
    SUSPENDED = "suspended"


CURRENCY_BY_COUNTRY = {Country.USA: Currency.USD, Country.SPAIN: Currency.EUR}
Rate = Annotated[float, Field(strict=True, gt=0, allow_inf_nan=False)]


class SupplierRateUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rate_per_shipment: Rate


class SupplierStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Status


class SupplierCreate(SupplierRateUpdate, SupplierStatusUpdate):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    country: Country
    categories: Annotated[list[Category], Field(min_length=1)]
    currency: Currency
    service_zone: str | None = None
    contact_email: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_contract_currency(self):
        if self.currency != CURRENCY_BY_COUNTRY[self.country]:
            raise ValueError(f"{self.country} suppliers must use {CURRENCY_BY_COUNTRY[self.country]}.")
        return self


class Supplier(SupplierCreate):
    id: int
    updated_at: datetime


INVENTORY_SCHEMA = "trackflow_inventory"


class SKU(SQLModel, table=True):
    __tablename__ = "skus"
    __table_args__ = (
        UniqueConstraint("sku", "warehouse", name="uq_sku_code_warehouse"),
        UniqueConstraint("id", "warehouse", name="uq_sku_id_warehouse"),
        CheckConstraint("warehouse IN ('LA', 'ZGZ')", name="ck_sku_warehouse"),
        CheckConstraint("category IN ('fashion', 'electronics', 'cosmetics')", name="ck_sku_category"),
        {"schema": INVENTORY_SCHEMA},
    )

    id: int | None = SQLField(default=None, primary_key=True)
    name: str
    sku: str
    client_name: str
    category: str
    warehouse: str


class StockMovement(SQLModel):
    id: int | None = SQLField(default=None, primary_key=True)
    sku_id: int = SQLField(index=True)
    quantity: int
    warehouse: str
    created_at: datetime = SQLField(
        default_factory=lambda: datetime.now(UTC), sa_type=DateTime(timezone=True)
    )
    user_uuid: str


class StockEntry(StockMovement, table=True):
    __tablename__ = "stock_entries"
    __table_args__ = (
        ForeignKeyConstraint(["sku_id", "warehouse"], [f"{INVENTORY_SCHEMA}.skus.id", f"{INVENTORY_SCHEMA}.skus.warehouse"]),
        CheckConstraint("quantity > 0", name="ck_stock_entry_quantity"),
        {"schema": INVENTORY_SCHEMA},
    )

    reference: str


class StockExit(StockMovement, table=True):
    __tablename__ = "stock_exits"
    __table_args__ = (
        ForeignKeyConstraint(["sku_id", "warehouse"], [f"{INVENTORY_SCHEMA}.skus.id", f"{INVENTORY_SCHEMA}.skus.warehouse"]),
        CheckConstraint("quantity > 0", name="ck_stock_exit_quantity"),
        CheckConstraint(
            "(exit_type = 'dispatch' AND tracking_number IS NOT NULL AND length(trim(tracking_number)) > 0)"
            " OR (exit_type = 'loss' AND tracking_number IS NULL)",
            name="ck_stock_exit_tracking",
        ),
        {"schema": INVENTORY_SCHEMA},
    )

    exit_type: str
    tracking_number: str | None = None
