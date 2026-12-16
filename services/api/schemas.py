"""Inventory request and response contracts."""

from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


Warehouse = Literal["LA", "ZGZ"]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Quantity = Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)]
SKUId = Annotated[int, Field(strict=True, gt=0, le=2_147_483_647)]


class InventorySchema(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)


class SKUCreate(InventorySchema):
    name: Text
    sku: Text
    client_name: Text
    category: Literal["fashion", "electronics", "cosmetics"]
    warehouse: Warehouse


class SKUResponse(SKUCreate):
    id: int
    current_stock: int


class StockMovementCreate(InventorySchema):
    sku_id: SKUId
    quantity: Quantity
    warehouse: Warehouse


class StockEntryCreate(StockMovementCreate):
    reference: Text


class StockExitCreate(StockMovementCreate):
    exit_type: Literal["dispatch", "loss"]
    tracking_number: Text | None = None

    @model_validator(mode="after")
    def validate_tracking(self) -> Self:
        if self.exit_type == "dispatch" and self.tracking_number is None:
            raise ValueError("A tracking number is required for a dispatch.")
        if self.exit_type == "loss" and self.tracking_number is not None:
            raise ValueError("A loss must have a null tracking number.")
        return self


class MovementRecord(InventorySchema):
    id: int
    created_at: datetime
    user_uuid: str


class StockEntryResponse(StockEntryCreate, MovementRecord):
    order_type: Literal["inbound"] = "inbound"


class StockExitResponse(StockExitCreate, MovementRecord):
    order_type: Literal["outbound"] = "outbound"


class SKUIdentity(InventorySchema):
    id: int
    name: str
    sku: str
    warehouse: Warehouse


class StockEntryWithSKU(StockEntryResponse):
    sku: SKUIdentity


class StockExitWithSKU(StockExitResponse):
    sku: SKUIdentity
