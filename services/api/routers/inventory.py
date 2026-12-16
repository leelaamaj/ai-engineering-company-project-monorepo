"""Authentication, stock projections, and warehouse movement transactions."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, func, select

from database import get_db
from models import SKU, StockEntry, StockExit
from schemas import (
    SKUCreate, SKUIdentity, SKUResponse, StockEntryCreate, StockEntryResponse, StockEntryWithSKU,
    StockExitCreate, StockExitResponse, StockExitWithSKU, Warehouse,
)
from security import CurrentUser, get_current_user


router = APIRouter(prefix="/inventory", tags=["Inventory"], dependencies=[Depends(get_current_user)])
Database = Annotated[Session, Depends(get_db)]


def totals(model: type[StockEntry] | type[StockExit]):
    return select(
        model.sku_id, model.warehouse, func.sum(model.quantity).label("total")
    ).group_by(model.sku_id, model.warehouse).subquery()


def stock_query():
    entries, exits = totals(StockEntry), totals(StockExit)
    stock = func.coalesce(entries.c.total, 0) - func.coalesce(exits.c.total, 0)
    return (
        select(SKU, stock)
        .outerjoin(entries, (SKU.id == entries.c.sku_id) & (SKU.warehouse == entries.c.warehouse))
        .outerjoin(exits, (SKU.id == exits.c.sku_id) & (SKU.warehouse == exits.c.warehouse))
    )


def sku_response(sku: SKU, stock: int) -> SKUResponse:
    return SKUResponse(**sku.model_dump(), current_stock=stock)


@router.get("/products", response_model=list[SKUResponse])
def list_skus(db: Database):
    return [sku_response(sku, stock) for sku, stock in db.exec(stock_query().order_by(SKU.name, SKU.warehouse, SKU.id))]


@router.get("/products/{sku_id}", response_model=SKUResponse)
def read_sku(sku_id: int, db: Database):
    row = db.exec(stock_query().where(SKU.id == sku_id)).one_or_none()
    if row is None:
        raise HTTPException(404, "SKU not found.")
    return sku_response(*row)


@router.post("/products", response_model=SKUResponse, status_code=201)
def create_sku(payload: SKUCreate, db: Database):
    sku = SKU(**payload.model_dump())
    db.add(sku)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        if getattr(getattr(error.orig, "diag", None), "constraint_name", None) != "uq_sku_code_warehouse":
            raise
        raise HTTPException(409, "This SKU code already exists at the selected warehouse.") from None
    result = sku_response(sku, 0)
    db.commit()
    return result


def locked_sku(db: Session, sku_id: int, warehouse: Warehouse) -> SKU:
    # Hold the SKU row lock through commit to serialize movements for this warehouse.
    sku = db.exec(select(SKU).where(SKU.id == sku_id).with_for_update()).one_or_none()
    if sku is None:
        raise HTTPException(404, "SKU not found.")
    if sku.warehouse != warehouse:
        raise HTTPException(400, "The warehouse must match the selected SKU.")
    return sku


@router.post("/orders/inbound", response_model=StockEntryResponse, status_code=201)
def create_entry(payload: StockEntryCreate, user: CurrentUser, db: Database):
    locked_sku(db, payload.sku_id, payload.warehouse)
    entry = StockEntry(**payload.model_dump(), user_uuid=str(user.id))
    db.add(entry)
    db.flush()
    result = StockEntryResponse.model_validate(entry)
    db.commit()
    return result


@router.post("/orders/outbound", response_model=StockExitResponse, status_code=201)
def create_exit(payload: StockExitCreate, user: CurrentUser, db: Database):
    sku = locked_sku(db, payload.sku_id, payload.warehouse)
    _, available = db.exec(stock_query().where(SKU.id == sku.id)).one()
    if payload.quantity > available:
        raise HTTPException(
            400, f"Insufficient stock for SKU '{sku.sku}'. Available: {available}, requested: {payload.quantity}."
        )
    exit_record = StockExit(**payload.model_dump(), user_uuid=str(user.id))
    db.add(exit_record)
    db.flush()
    result = StockExitResponse.model_validate(exit_record)
    db.commit()
    return result


@router.get("/orders", response_model=list[StockEntryWithSKU | StockExitWithSKU])
def list_orders(db: Database):
    entries = db.exec(select(StockEntry, SKU).join(SKU)).all()
    exits = db.exec(select(StockExit, SKU).join(SKU)).all()
    orders = [
        StockEntryWithSKU(**entry.model_dump(), sku=SKUIdentity.model_validate(sku))
        for entry, sku in entries
    ] + [
        StockExitWithSKU(**exit_record.model_dump(), sku=SKUIdentity.model_validate(sku))
        for exit_record, sku in exits
    ]
    return sorted(orders, key=lambda order: (order.created_at, order.id, order.order_type), reverse=True)
